"""Build a comparison of three real HTML pages or promote one beside its assets."""
import argparse
import os
from html import escape
from pathlib import Path
from urllib.parse import quote


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest="mode", required=True)
    compare = modes.add_parser("compare")
    compare.add_argument("pages", type=Path, nargs=3, metavar="PAGE")
    compare.add_argument("--out", type=Path, required=True)
    approve = modes.add_parser("approve")
    approve.add_argument("page", type=Path)
    approve.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    pages = args.pages if args.mode == "compare" else [args.page]
    if any(not p.is_file() or p.suffix.lower() != ".html" for p in pages):
        parser.error("Each source must be an existing HTML page.")
    if args.out.suffix.lower() != ".html":
        parser.error("Choose an HTML output file.")
    if args.mode == "approve":
        if args.page.resolve().parent != args.out.resolve().parent:
            parser.error("Keep the approved page beside its source to preserve relative asset URLs.")
        content = args.page.read_bytes()
    else:
        frames = []
        for label, path in zip("ABC", pages):
            url = quote(Path(os.path.relpath(path, args.out.parent)).as_posix())
            title = escape(f"{label} · {path.stem}")
            frames.append(f'<section><h2><a href="{url}">{title}</a></h2>'
                          f'<iframe title="{title}" src="{url}"></iframe></section>')
        content = ('''<!doctype html><html lang="th"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>เปรียบเทียบแนวทางออกแบบ</title>
<style>*{box-sizing:border-box}body{font:1rem/1.6 system-ui;margin:2vw;color:#182a26}
main{display:grid;gap:1rem;grid-template-columns:repeat(auto-fit,minmax(min(320px,100%),1fr))}
h2{font-size:1rem}iframe{width:100%;height:75vh;border:1px solid #a8b3b0}a{color:inherit}</style>
<h1>เลือกแนวทางออกแบบ</h1><main>''' + "".join(frames) + "</main></html>").encode("utf-8")
    try:
        with args.out.open("xb") as output:
            output.write(content)
    except FileExistsError:
        parser.error(f"Output already exists: {args.out}. Choose a new file.")
    print(args.out.resolve())


if __name__ == "__main__":
    main()
