"""Find licensed GitHub theme candidates for a project and application brief."""

import argparse
import json
from pathlib import Path
import re
import sys
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen


# Use framework keywords for multi-language stacks. A repository's primary
# language can be CSS, PHP or TypeScript even when it targets the same framework.
STACKS = {
    "html": "language:HTML", "php": "language:PHP", "react": "react",
    "next": "nextjs", "vue": "vue", "nuxt": "nuxt", "svelte": "svelte",
    "angular": "angular", "astro": "astro", "wordpress": "wordpress",
    "laravel": "laravel", "django": "django", "flask": "flask",
}

# Direct repository lookup has a separate GitHub quota from search.
CATALOG = {
    "html": [
        ("StartBootstrap/startbootstrap-thumbnail-gallery", {"portfolio", "gallery", "photo", "photography"}),
        ("StartBootstrap/startbootstrap-sb-admin", {"dashboard", "admin"}),
        ("StartBootstrap/startbootstrap-shop-homepage", {"shop", "store", "ecommerce"}),
    ],
    "react": [("TailAdmin/free-react-tailwind-admin-dashboard", {"dashboard", "admin"})],
    "next": [("TailAdmin/free-nextjs-admin-dashboard", {"dashboard", "admin"})],
    "vue": [("coreui/coreui-free-vue-admin-template", {"dashboard", "admin"})],
}


def github(path):
    req = Request("https://api.github.com/" + path,
                  headers={"Accept": "application/vnd.github+json", "User-Agent": "Yuskills-WebBuild"})
    with urlopen(req, timeout=12) as response:
        return json.load(response)


def manifest(root, name):
    file = root / name
    return json.loads(file.read_text(encoding="utf-8-sig")) if file.is_file() else {}


def detect(root):
    if not root.is_dir():
        raise ValueError(f"Project folder does not exist: {root}")
    if (root / "wp-includes").is_dir() or (root / "wp-config.php").is_file():
        return "wordpress"
    style = root / "style.css"
    if style.is_file() and "theme name:" in style.read_text(encoding="utf-8-sig", errors="replace")[:8192].lower():
        return "wordpress"
    if (root / "artisan").is_file() or "laravel/framework" in manifest(root, "composer.json").get("require", {}):
        return "laravel"
    pkg = manifest(root, "package.json")
    deps = set(pkg.get("dependencies", {})) | set(pkg.get("devDependencies", {}))
    for module, stack in (("next", "next"), ("nuxt", "nuxt"), ("astro", "astro"),
                          ("@angular/core", "angular"), ("svelte", "svelte"),
                          ("vue", "vue"), ("react", "react")):
        if module in deps:
            return stack
    if (root / "manage.py").is_file():
        return "django"
    for filename in ("pyproject.toml", "requirements.txt"):
        file = root / filename
        if file.is_file() and "flask" in file.read_text(encoding="utf-8", errors="replace").lower():
            return "flask"
    if (root / "composer.json").is_file() or any(root.glob("*.php")):
        return "php"
    if any(root.glob("*.html")):
        return "html"
    raise ValueError("No supported web stack found here. Select the app folder or pass --stack.")


def search(stack, app, language, limit):
    words = [app, STACKS[stack], "archived:false", "fork:false"]
    if language:
        if STACKS[stack].startswith("language:") and STACKS[stack][9:].lower() != language.lower():
            raise ValueError("Language conflicts with the selected stack.")
        if not STACKS[stack].startswith("language:"):
            words.append("language:" + language)
    query = " ".join(words)
    params = urlencode({"q": query, "per_page": min(100, limit * 6)})
    def candidate(item):
        license_id = (item.get("license") or {}).get("spdx_id")
        if license_id in (None, "NOASSERTION", "NONE", "OTHER"):
            return None
        if item.get("archived") and stack != "html":
            return None
        if language and (item.get("language") or "").lower() != language.lower():
            return None
        return dict(repo=item["full_name"], url=item["html_url"], license=license_id,
                    language=item.get("language"), description=item.get("description"),
                    demo=item.get("homepage"), branch=item["default_branch"], archived=item.get("archived", False))

    source = "github-search"
    try:
        items = github("search/repositories?" + params)["items"]
    except HTTPError as error:
        if error.code not in (403, 429):
            raise
        print(f"GitHub search returned HTTP {error.code}. Checking matching catalog entries.", file=sys.stderr)
        items = []
    candidates = list(filter(None, map(candidate, items)))[:limit]
    if not candidates:
        source = "curated-repositories"
        keywords = set(re.findall(r"[a-z0-9]+", app.lower()))
        for repo, tags in CATALOG.get(stack, []):
            if not keywords.intersection(tags):
                continue
            try:
                row = candidate(github("repos/" + repo))
            except HTTPError as error:
                print(f"{repo}: HTTP {error.code}", file=sys.stderr)
                continue
            if row:
                candidates.append(row)
            if len(candidates) == limit:
                break
    return {"stack": stack, "query": query, "source": source, "candidates": candidates}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--stack", choices=STACKS)
    parser.add_argument("--app", required=True, help="English application and theme keywords, e.g. portfolio template")
    parser.add_argument("--language", help="Optional GitHub primary language, e.g. TypeScript")
    parser.add_argument("--limit", type=int, choices=range(1, 16), default=5)
    args = parser.parse_args()
    result = search(args.stack or detect(args.project), args.app, args.language, args.limit)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except HTTPError as error:
        sys.exit(f"GitHub search returned HTTP {error.code}. Use the project's official theme directory or retry later.")
    except (ValueError, OSError) as error:
        sys.exit(str(error))
