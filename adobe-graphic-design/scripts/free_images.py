"""Find candidates, then download a selected design asset with its credit record."""

import argparse
import html
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen


def get(url, limit, headers=None):
    if urlsplit(url).scheme not in ("http", "https"):
        raise ValueError("Use an HTTP(S) image or API URL.")
    request = Request(url, headers={"User-Agent": "Yuskills-Design/1.0", **(headers or {})})
    with urlopen(request, timeout=30) as response:
        data = response.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Response exceeds the download limit.")
    return data


def api(base, params, headers=None):
    return json.loads(get(base + "?" + urlencode(params), 4_000_000, headers))


def openverse(query, limit):
    body = api("https://api.openverse.org/v1/images/", {
        "q": query, "license": "cc0,pdm,by", "page_size": limit,
        "extension": "jpg,jpeg,png",
    })
    for r in body["results"]:
        if r.get("license") not in ("cc0", "pdm", "by"):
            continue
        yield dict(provider=r["source"], title=r["title"], creator=r.get("creator"),
                   page=r["foreign_landing_url"], image=r["url"], preview=r.get("thumbnail"),
                   license=(r["license"] + " " + (r.get("license_version") or "")).strip(),
                   terms=r["license_url"], attribution=r.get("attribution"))


def artic(query, limit):
    body = api("https://api.artic.edu/api/v1/artworks/search", {
        "q": query, "limit": limit, "query[term][is_public_domain]": "true",
        "fields": "id,title,artist_display,image_id,is_public_domain",
    })
    for r in body["data"]:
        if not r.get("is_public_domain") or not r.get("image_id"):
            continue
        base = body["config"]["iiif_url"] + "/" + r["image_id"] + "/full/"
        yield dict(provider="Art Institute of Chicago", title=r["title"], creator=r.get("artist_display"),
                   page="https://www.artic.edu/artworks/" + str(r["id"]),
                   image=base + "1686,/0/default.jpg", preview=base + "400,/0/default.jpg",
                   license="CC0", terms="https://www.artic.edu/open-access/open-access-images")


def commons(query, limit):
    body = api("https://commons.wikimedia.org/w/api.php", {
        "action": "query", "format": "json", "formatversion": 2, "generator": "search",
        "gsrsearch": query + " filetype:bitmap", "gsrnamespace": 6, "gsrlimit": limit,
        "prop": "imageinfo", "iiprop": "url|extmetadata|mime", "iiurlwidth": 960,
    })
    if "error" in body:
        raise ValueError(body["error"].get("info", "Commons API error"))
    for page in sorted(body.get("query", {}).get("pages", []), key=lambda p: p.get("index", 0)):
        if not page.get("imageinfo"):
            continue
        info = page["imageinfo"][0]
        if info.get("mime") not in ("image/jpeg", "image/png"):
            continue
        meta = info.get("extmetadata", {})
        def field(key):
            return html.unescape(re.sub("<[^>]+>", "", meta.get(key, {}).get("value", ""))).strip()
        license_name = field("LicenseShortName")
        if not re.fullmatch(r"Public domain|CC0(?: 1\.0)?|CC BY [0-9.]+", license_name, re.I):
            continue
        terms = field("LicenseUrl") or info["descriptionurl"]
        yield dict(provider="Wikimedia Commons", title=page["title"][5:], creator=field("Artist"),
                   page=info["descriptionurl"], image=info["url"], preview=info.get("thumburl"),
                   license=license_name, terms=terms, attribution=field("Attribution"))


def pexels(query, limit):
    key = os.environ.get("PEXELS_API_KEY")
    if not key:
        raise ValueError("Set PEXELS_API_KEY to search Pexels via API.")
    body = api("https://api.pexels.com/v1/search", {"query": query, "per_page": limit}, {"Authorization": key})
    for r in body["photos"]:
        yield dict(provider="Pexels", title=r.get("alt") or str(r["id"]), creator=r["photographer"],
                   page=r["url"], image=r["src"]["large2x"], preview=r["src"]["medium"],
                   license="Pexels License", terms="https://www.pexels.com/license/")


def met_object(object_id):
    url = "https://collectionapi.metmuseum.org/public/collection/v1/objects/" + str(object_id)
    r = json.loads(get(url, 2_000_000))
    if not r.get("isPublicDomain") or not r.get("primaryImage"):
        raise ValueError("No public-domain download for this Met object.")
    return dict(provider="The Metropolitan Museum of Art", title=r["title"],
                creator=r.get("artistDisplayName"), page=r["objectURL"],
                image=r["primaryImage"], preview=r.get("primaryImageSmall"), license="CC0",
                terms="https://www.metmuseum.org/about-the-met/policies-and-documents/open-access")


def fetch(record, directory):
    for field in ("page", "terms", "image"):
        if urlsplit(record.get(field) or "").scheme not in ("http", "https"):
            raise ValueError("Missing or invalid URL for " + field)
    if not record.get("license") or not record.get("title"):
        raise ValueError("A title and license are required.")
    data = get(record["image"], 48 * 1024 * 1024)
    if data.startswith(b"\xff\xd8\xff"):
        suffix = ".jpg"
    elif data.startswith(b"\x89PNG\r\n\x1a\n"):
        suffix = ".png"
    else:
        raise ValueError("The download was not a JPEG or PNG. Select a compatible download from the source.")
    directory.mkdir(parents=True, exist_ok=False)
    image = directory / ("image" + suffix)
    credit = directory / "credit.json"
    try:
        image.write_bytes(data)
        credit.write_text(json.dumps(dict(record, file=image.name), ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError:
        for file in (credit, image):
            if file.exists():
                file.unlink()
        directory.rmdir()
        raise
    print(image.resolve())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    search = sub.add_parser("search")
    search.add_argument("query")
    search.add_argument("--provider", choices=("all", "openverse", "commons", "artic", "pexels"), default="all")
    search.add_argument("--limit", type=int, choices=range(1, 21), default=5)
    search.add_argument("--out", type=Path, required=True)
    select = sub.add_parser("fetch")
    select.add_argument("catalog", type=Path)
    select.add_argument("number", type=int, help="1-based index")
    select.add_argument("--dir", type=Path, required=True)
    met = sub.add_parser("met-object")
    met.add_argument("object_id", type=int)
    met.add_argument("--dir", type=Path, required=True)
    direct = sub.add_parser("import-url")
    for field in ("page", "terms", "image", "license", "title", "provider"):
        direct.add_argument("--" + field, required=True)
    direct.add_argument("--creator", default="")
    direct.add_argument("--dir", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "search":
        providers = {"openverse": openverse, "commons": commons, "artic": artic, "pexels": pexels}
        names = [args.provider] if args.provider != "all" else ["openverse", "commons", "artic"]
        if args.provider == "all" and os.environ.get("PEXELS_API_KEY"):
            names.append("pexels")
        rows = []
        for name in names:
            try:
                rows.extend(providers[name](args.query, args.limit))
            except (OSError, ValueError, KeyError) as err:
                print(f"{name}: {err}", file=sys.stderr)
        if not rows:
            raise ValueError("No eligible images found. Try another query or use import-url.")
        with args.out.open("x", encoding="utf-8") as file:
            json.dump(rows, file, ensure_ascii=False, indent=2)
        for i, row in enumerate(rows, 1):
            print(i, row["title"], "|", row["provider"], "|", row["license"])
    elif args.command == "met-object":
        fetch(met_object(args.object_id), args.dir)
    elif args.command == "fetch":
        rows = json.loads(args.catalog.read_text(encoding="utf-8-sig"))
        if not 1 <= args.number <= len(rows):
            raise ValueError("Selection outside catalog.")
        fetch(rows[args.number - 1], args.dir)
    else:
        fetch({k: v for k, v in vars(args).items() if k not in ("command", "dir")}, args.dir)


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(str(error))
