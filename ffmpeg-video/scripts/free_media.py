"""Search reusable stock media and download one chosen asset with its credit."""

import argparse
import html
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

from render_workspace import render_workspace


KINDS = ("video", "image", "music")
LIMIT_BYTES = 256 * 1024 * 1024


def request(url, headers=None):
    if urlsplit(url).scheme not in ("http", "https"):
        raise ValueError("Expected a public HTTP(S) URL")
    return urlopen(Request(url, headers={"User-Agent": "Yuskills-StockMedia/1.0", **(headers or {})}), timeout=30)


def api(url, **params):
    with request(url + "?" + urlencode(params)) as response:
        return json.load(response)


def commons(kind, query, limit, public_domain_only=False):
    filetype = {"video": "video", "image": "bitmap", "music": "audio"}[kind]
    data = api("https://commons.wikimedia.org/w/api.php", action="query", format="json", formatversion=2,
               generator="search", gsrsearch=query + " filetype:" + filetype, gsrnamespace=6,
               gsrlimit=limit, prop="imageinfo", iiprop="url|mime|extmetadata|size")
    if "error" in data:
        raise ValueError(data["error"]["info"])
    for page in sorted(data.get("query", {}).get("pages", []), key=lambda p: p.get("index", 0)):
        if not page.get("imageinfo"):
            continue
        info = page["imageinfo"][0]
        def field(key):
            raw = info.get("extmetadata", {}).get(key, {}).get("value", "")
            return html.unescape(re.sub(r"<[^>]+>", " ", raw)).strip()
        license_name = field("LicenseShortName")
        public_domain = re.fullmatch(r"Public domain|CC0(?: 1\.0)?", license_name, re.I)
        attribution_license = re.fullmatch(r"CC BY [\d.]+", license_name, re.I)
        if not (public_domain or (attribution_license and not public_domain_only)):
            continue
        if info.get("size", 0) > LIMIT_BYTES:
            continue
        yield dict(kind=kind, provider="Wikimedia Commons", title=page["title"][5:], creator=field("Artist"),
                   page=info["descriptionurl"], url=info["url"], license=license_name,
                   terms=field("LicenseUrl") or info["descriptionurl"], attribution=field("Attribution"))


def openverse(kind, query, limit, public_domain_only=False):
    endpoint = {"image": "images", "music": "audio"}[kind]
    licenses = ("cc0", "pdm") if public_domain_only else ("cc0", "pdm", "by")
    params = {"q": query, "license": ",".join(licenses), "page_size": limit}
    if kind == "music":
        params["category"] = "music"
    data = api(f"https://api.openverse.org/v1/{endpoint}/", **params)
    for row in data["results"]:
        if row.get("license") in licenses:
            yield dict(kind=kind, title=row["title"], provider=row["source"], creator=row.get("creator"),
                       page=row["foreign_landing_url"], url=row["url"], terms=row["license_url"],
                       license=" ".join(filter(None, (row["license"], row.get("license_version")))),
                       attribution=row.get("attribution"))


def pexels(kind, query, limit):
    endpoint = "videos/search" if kind == "video" else "v1/search"
    url = "https://api.pexels.com/" + endpoint + "?" + urlencode({"query": query, "per_page": limit})
    with request(url, {"Authorization": os.environ["PEXELS_API_KEY"]}) as response:
        data = json.load(response)
    for row in data["videos" if kind == "video" else "photos"]:
        if kind == "video":
            variants = [v for v in row["video_files"] if v.get("file_type") == "video/mp4" and v.get("width")]
            if not variants:
                continue
            url = min(variants, key=lambda v: abs(v["width"] - 1280))["link"]
            author = row["user"]["name"]
        else:
            url, author = row["src"]["large2x"], row["photographer"]
        yield dict(kind=kind, provider="Pexels", title=row.get("alt") or f"Pexels {kind} {row['id']}",
                   creator=author, page=row["url"], url=url, license="Pexels License",
                   terms="https://www.pexels.com/license/")


def check_media(path, kind):
    raw = subprocess.check_output(["ffprobe", "-v", "error", "-protocol_whitelist", "file",
                                   "-show_format", "-show_streams", "-of", "json", str(path)])
    data = json.loads(raw)
    types = {s["codec_type"] for s in data["streams"] if not s.get("disposition", {}).get("attached_pic")}
    formats = data["format"]["format_name"].split(",")
    still = any(f.endswith("_pipe") or f == "image2" for f in formats)
    valid = {"image": still and "video" in types, "video": not still and "video" in types,
             "music": "audio" in types}
    if not valid[kind]:
        raise ValueError(f"Downloaded file is not a supported {kind} asset")


def fetch(row, destination, local_file=None):
    for key in (("page", "terms") if local_file else ("url", "page", "terms")):
        if urlsplit(row.get(key) or "").scheme not in ("http", "https"):
            raise ValueError("Missing source URL: " + key)
    if not row.get("title") or not row.get("license") or row.get("kind") not in KINDS:
        raise ValueError("Missing media title, type or license")
    if destination.exists():
        raise ValueError("Choose a new destination folder.")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with render_workspace(destination.parent) as work:
        stage = work / "asset"
        stage.mkdir()
        source_path = local_file or Path(urlsplit(row["url"]).path)
        suffix = source_path.suffix.lower()
        name = "media" + (suffix if re.fullmatch(r"\.[a-z0-9]{1,5}", suffix) else ".bin")
        path = stage / name
        source = local_file.open("rb") if local_file else request(row["url"])
        with source as response, path.open("xb") as handle:
            total = 0
            for block in iter(lambda: response.read(1024 * 1024), b""):
                total += len(block)
                if total > LIMIT_BYTES:
                    raise ValueError("Choose a smaller source file (limit 256 MiB per asset).")
                handle.write(block)
        check_media(path, row["kind"])
        (stage / "credit.json").write_text(json.dumps(dict(row, file=name), ensure_ascii=False, indent=2), encoding="utf8")
        stage.rename(destination)
    print(destination / name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    search = sub.add_parser("search")
    search.add_argument("kind", choices=KINDS)
    search.add_argument("query")
    search.add_argument("--public-domain-only", action="store_true",
                        help="Only return candidates marked CC0 or public domain by the source")
    search.add_argument("--limit", type=int, choices=range(1, 31), default=8)
    search.add_argument("--out", type=Path, required=True)
    select = sub.add_parser("fetch")
    select.add_argument("catalog", type=Path)
    select.add_argument("number", type=int)
    select.add_argument("--dir", type=Path, required=True)
    for command in ("import-url", "import-file"):
        direct = sub.add_parser(command)
        direct.add_argument("kind", choices=KINDS)
        for key in ("title", "creator", "page", "license", "terms", "provider"):
            direct.add_argument("--" + key, required=True)
        direct.add_argument("--attribution", help="Exact credit requested by the source")
        if command == "import-url":
            direct.add_argument("--url", required=True)
        else:
            direct.add_argument("--file", type=Path, required=True, help="File downloaded from the source page")
        direct.add_argument("--dir", type=Path, required=True)
    args = parser.parse_args()
    if args.action == "search":
        rows = []
        catalog_options = {"public_domain_only": args.public_domain_only}
        sources = [(commons, catalog_options)]
        if args.kind != "video":
            sources.append((openverse, catalog_options))
        if not args.public_domain_only and args.kind != "music" and os.environ.get("PEXELS_API_KEY"):
            sources.append((pexels, {}))
        for source, options in sources:
            try:
                rows.extend(source(args.kind, args.query, args.limit, **options))
            except (OSError, ValueError, KeyError) as err:
                print(f"{source.__name__}: {err}", file=sys.stderr)
        if not rows:
            raise ValueError("No licensed candidates. Try a different query or an authorized source URL.")
        with args.out.open("x", encoding="utf8") as handle:
            json.dump(rows, handle, ensure_ascii=False, indent=2)
        for index, row in enumerate(rows, 1):
            print(index, row["title"], "|", row["provider"], "|", row["license"])
    elif args.action == "fetch":
        rows = json.loads(args.catalog.read_text(encoding="utf-8-sig"))
        if not 1 <= args.number <= len(rows):
            raise ValueError("Invalid candidate number.")
        fetch(rows[args.number - 1], args.dir)
    else:
        row = {k: v for k, v in vars(args).items() if k not in ("dir", "action", "file") and v is not None}
        fetch(row, args.dir, getattr(args, "file", None))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        sys.exit(str(error))
