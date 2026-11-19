"""Search Poly Haven's CC0 model library and fetch a textured glTF asset."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile
from urllib.request import Request, urlopen


def request(url):
    return urlopen(Request(url, headers={"User-Agent": "Yuskills-Blender/1.0"}), timeout=45)


def api(path):
    with request("https://api.polyhaven.com/" + path) as response:
        return json.load(response)


def search(models, query, limit):
    words = query.casefold().split()
    matches = []
    for key, item in models.items():
        name = (item["name"] + " " + key.replace("_", " ")).casefold()
        tags = " ".join(item.get("tags") or []).casefold()
        fields = name + " " + tags + " " + (item.get("description") or "").casefold()
        if all(w in fields for w in words):
            score = sum(3 * (w in name) + (w in tags) for w in words)
            matches.append((-score, item["name"], key))
    for _, name, key in sorted(matches)[:limit]:
        print(f"{key} | {name} | CC0 | https://polyhaven.com/a/{key}")
    if not matches:
        print("No matches. Try a shorter object name or create the model from the brief.")


def download(entry, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    digest = hashlib.md5()
    with request(entry["url"]) as response, target.open("xb") as out:
        for block in iter(lambda: response.read(1024 * 1024), b""):
            out.write(block)
            digest.update(block)
    if target.stat().st_size != entry["size"] or digest.hexdigest() != entry["md5"]:
        raise ValueError(f"Incomplete or corrupt download: {target.name}")


def fetch(models, key, resolution, destination):
    if key not in models or not re.fullmatch(r"[A-Za-z0-9_-]+", key):
        raise ValueError(f"Unknown Poly Haven model: {key}")
    if destination.exists():
        raise ValueError(f"Choose a new asset directory: {destination}")
    formats = api("files/" + key).get("gltf", {})
    entry = formats.get(resolution, {}).get("gltf")
    if not entry:
        raise ValueError(f"No glTF at {resolution}. Available: {', '.join(formats) or 'none'}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as temp:
        stage = Path(temp) / "asset"
        stage.mkdir()
        download(entry, stage / "model.gltf")
        for name, dependency in entry.get("include", {}).items():
            if any(p in ("", ".", "..") or ":" in p or "\\" in p for p in name.split("/")):
                raise ValueError(f"Invalid asset dependency path: {name}")
            download(dependency, stage / name)
        item = models[key]
        credit = dict(title=item["name"], authors=item.get("authors"), provider="Poly Haven",
                      page="https://polyhaven.com/a/" + key, license="CC0",
                      terms="https://polyhaven.com/license", resolution=resolution)
        (stage / "credit.json").write_text(json.dumps(credit, indent=2, ensure_ascii=False), encoding="utf8")
        stage.rename(destination)
    print((destination / "model.gltf").resolve())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    find = commands.add_parser("search")
    find.add_argument("query")
    find.add_argument("--limit", type=int, default=10, choices=range(1, 51))
    get = commands.add_parser("fetch")
    get.add_argument("id")
    get.add_argument("--resolution", default="1k")
    get.add_argument("--dir", type=Path, required=True)
    args = parser.parse_args()
    models = api("assets?t=models")
    if args.action == "search":
        search(models, args.query, args.limit)
    else:
        fetch(models, args.id, args.resolution, args.dir)


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(str(error))
