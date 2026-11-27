"""Capture approved pages, compare screenshots, or stress Thai content."""
import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageOps
from playwright.sync_api import sync_playwright


def compare_images(reference, current, diff_path):
    with Image.open(reference) as first, Image.open(current) as second:
        size = (max(first.width, second.width), max(first.height, second.height))
        # Different fill colours also reveal missing rows or columns in white pages.
        before = Image.new("RGB", size, "black")
        after = Image.new("RGB", size, "white")
        before.paste(first.convert("RGB"))
        after.paste(second.convert("RGB"))
        delta = ImageChops.difference(before, after)
        bounds = delta.getbbox()
        if bounds or first.size != second.size:
            r, g, b = delta.split()
            mask = ImageChops.lighter(r, ImageChops.lighter(g, b)).point(lambda v: 255 if v else 0)
            marked = ImageOps.grayscale(after).convert("RGB")
            marked.paste((220, 16, 70), mask=mask)
            marked.save(diff_path)
            return {"reference_size": first.size, "actual_size": second.size, "changed_box": bounds}
        diff_path.unlink(missing_ok=True)
    return None


def stress(page, args):
    issues = []
    fields = [(args.title, "เก้าอี้ไม้สักรุ่นพิเศษสำหรับห้องรับประทานอาหาร Oak Collection XL"),
              (args.price, "฿129,999.00")]
    for selector, value in fields:
        if selector:
            locator = page.locator(selector)
            if not locator.count():
                raise ValueError(f"Selector did not match: {selector}")
            locator.evaluate_all("(els, value) => els.forEach(el => el.textContent = value)", value)
    page.evaluate("""() => {
      const elements = [...document.querySelectorAll('body, body *')];
      const sizes = elements.map(el => parseFloat(getComputedStyle(el).fontSize));
      elements.forEach((el, i) => el.style.setProperty('font-size', sizes[i]*2+'px','important'));
    }""")
    if page.evaluate("document.documentElement.scrollWidth > innerWidth + 1"):
        issues.append({"issue": "horizontal page overflow"})
    for selector, _ in fields:
        if selector:
            for el in page.locator(selector).all():
                if el.is_visible() and el.evaluate("""el => {
                  const range = document.createRange(); range.selectNodeContents(el);
                  const text = range.getBoundingClientRect();
                  for(let p = el; p; p = p.parentElement){
                    const box = p.getBoundingClientRect(), css = getComputedStyle(p);
                    if (/(hidden|clip)/.test(css.overflowX) &&
                        (text.left < box.left-1 || text.right > box.right+1)) return true;
                    if (/(hidden|clip)/.test(css.overflowY) &&
                        (text.top < box.top-1 || text.bottom > box.bottom+1)) return true;
                  } return false;
                }"""):
                    issues.append({"issue": "clipped text", "selector": selector, "box": el.bounding_box()})
    if args.action:
        actions = page.locator(args.action)
        if not actions.count():
            raise ValueError(f"Selector did not match: {args.action}")
        visible = [el for el in actions.all() if el.is_visible()]
        if not visible:
            issues.append({"issue": "action hidden", "selector": args.action})
        for el in visible:
            el.scroll_into_view_if_needed()
            if not el.evaluate("""el => {
              const r = el.getBoundingClientRect();
              return el.contains(document.elementFromPoint(r.x+r.width/2, r.y+r.height/2));
            }"""):
                issues.append({"issue": "action covered", "selector": args.action, "box": el.bounding_box()})
    page.evaluate("window.scrollTo(0,0)")
    return issues


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["baseline", "compare", "stress"])
    parser.add_argument("url")
    parser.add_argument("--out", required=True, type=Path)
    for opt in ("channel", "ready", "title", "price", "action"):
        parser.add_argument("--" + opt)
    args = parser.parse_args()
    baseline = args.out / "baseline"
    folder = args.out / args.mode
    widths = (375, 768, 1280)
    if args.mode == "compare" and not all((baseline / f"{w}.png").is_file() for w in widths):
        parser.error("Capture a complete approved baseline in this --out directory first.")
    if args.mode == "baseline" and folder.exists():
        parser.error("Choose a fresh --out directory for a new baseline.")
    folder.mkdir(parents=True, exist_ok=args.mode != "baseline")
    report = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel=args.channel)
        for width in widths:
            page = browser.new_page(viewport={"width": width, "height": 860},
                                    device_scale_factor=1, locale="th-TH", reduced_motion="reduce")
            response = page.goto(args.url, wait_until="load")
            if response and not response.ok:
                raise RuntimeError(f"{response.status} {response.url}")
            if args.ready:
                page.locator(args.ready).first.wait_for()
            page.evaluate("document.fonts.ready")
            page.evaluate("Promise.all([...document.images].filter(i=>i.loading!='lazy').map(i=>i.decode().catch(()=>{})))")
            issues = stress(page, args) if args.mode == "stress" else []
            capture = folder / f"{width}.png"
            page.screenshot(path=capture, full_page=True, animations="disabled")
            if args.mode == "compare":
                diff = compare_images(baseline / capture.name, capture, folder / f"{width}-diff.png")
                if diff:
                    issues.append(diff)
            report[width] = issues
            page.close()
        browser.close()
    (folder / "report.json").write_text(json.dumps({"url": args.url, "issues": report},
                                       indent=2, ensure_ascii=False), encoding="utf-8")
    print(folder.resolve())
    return int(any(report.values()))


if __name__ == "__main__":
    sys.exit(main())
