#!/usr/bin/env python3
"""ตรวจ SEO พื้นฐานของหน้าเว็บ — ไม่ต้องติดตั้งอะไรเพิ่ม (Python 3.8+)

วิธีใช้:
    python seo_check.py <เป้าหมาย> [<เป้าหมาย> ...] [ตัวเลือก]

เป้าหมายเป็นได้ 3 แบบ:
    โฟลเดอร์      ตรวจทุกไฟล์ .html ข้างใน  เช่น  python seo_check.py ./site
    ไฟล์ .html    ตรวจไฟล์เดียว              เช่น  python seo_check.py index.html
    URL           ตรวจหน้าที่เรนเดอร์แล้ว    เช่น  python seo_check.py https://example.com --crawl 20

เว็บ PHP หรือเว็บที่สร้างหน้าจากเซิร์ฟเวอร์ ให้ตรวจผ่าน URL (เว็บจริงหรือเซิร์ฟเวอร์ในเครื่อง)
เพราะไฟล์ต้นฉบับยังไม่ใช่ HTML ที่ Google เห็น

ตัวเลือก:
    --crawl N        ไล่ตามลิงก์ภายในเว็บเดียวกันต่ออีกไม่เกิน N หน้า (เฉพาะเป้าหมายที่เป็น URL)
    --sitemap N      หยิบ N หน้าจาก sitemap ของเว็บมาตรวจด้วย (กระจายทั่ว sitemap)
                     เหมาะกับเว็บใหญ่ที่หน้ามาจากฐานข้อมูล จะได้เห็นหน้าทุกชนิด ไม่ใช่แค่หน้าที่เมนูลิงก์ถึง
    --site-root DIR  โฟลเดอร์รากของเว็บ ใช้แปลงลิงก์ที่ขึ้นต้นด้วย / (ค่าเริ่มต้น: โฟลเดอร์เป้าหมาย)
    --url-list FILE  ตรวจ URL จากไฟล์ UTF-8 หนึ่ง URL ต่อบรรทัด ใช้รายการเดิมตรวจซ้ำหลังแก้
    --out FILE       บันทึกรายงาน UTF-8 เป็น Markdown หรือ JSON เมื่อใช้ --json
    --json           พิมพ์ผลเป็น JSON แทนรายงาน

รหัสออก: 0 = ไม่มีข้อ "ต้องแก้"   1 = มีข้อ "ต้องแก้"   2 = ใช้คำสั่งผิดหรือเปิดเป้าหมายไม่ได้

สิ่งที่สคริปต์นี้ตรวจไม่ได้และต้องดูเอง: คุณภาพเนื้อหา ความตรงกับสิ่งที่คนค้นหา
ความเร็วบนเครื่องจริง และข้อมูลจาก Google Search Console
"""

import json
import os
import random
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser
from html.parser import HTMLParser

ERROR, WARN, INFO = "ต้องแก้", "ควรแก้", "แนะนำ"
USER_AGENT = "Mozilla/5.0 (compatible; seo-check/1.0)"
SKIP_DIRS = {"node_modules", ".git", "vendor", "dist", "build", "__pycache__"}
NON_PAGE_EXT = (
    ".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif", ".svg", ".ico", ".pdf", ".zip", ".rar",
    ".mp4", ".mp3", ".css", ".js", ".json", ".xml", ".txt", ".doc", ".docx", ".xls", ".xlsx",
)
PLACEHOLDERS = ("lorem ipsum", "ชื่อธุรกิจ", "ชื่อแบรนด์", "000-000-0000", "your-line-id", "example.com")
GENERIC_ANCHORS = {"คลิกที่นี่", "คลิก", "ที่นี่", "อ่านต่อ", "ดูเพิ่มเติม", "click here", "here", "read more", "more"}
BIG_IMAGE_BYTES = 300 * 1024

TITLE_MAX = 60
DESC_MAX = 160
THIN_TEXT_CHARS = 300


def display_len(text):
    """ความยาวที่ตาเห็น: ไม่นับสระบน–ล่างและวรรณยุกต์ไทย ซึ่งไม่กินความกว้างบรรทัด"""
    return sum(1 for ch in text if unicodedata.category(ch) not in ("Mn", "Me", "Cf"))


def clean(text):
    return re.sub(r"\s+", " ", text or "").strip()


def normalize(url):
    """ตัด #ส่วนท้าย และถือว่า https://a.com กับ https://a.com/ เป็นที่อยู่เดียวกัน"""
    parts = urllib.parse.urlsplit(urllib.parse.urldefrag(url)[0])
    if parts.scheme in ("http", "https") and not parts.path:
        parts = parts._replace(path="/")
    return urllib.parse.urlunsplit(parts)


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = None
        self.titles = []
        self.metas = []
        self.link_tags = []
        self.anchors = []
        self.images = []
        self.headings = []
        self.jsonld = []
        self.resources = []          # (tag, url) ของ script src / link href / img src
        self.text_chars = 0
        self.text_sample = []
        self._in_title = False
        self._title_buf = []
        self._svg_depth = 0
        self._skip_depth = 0         # script / style / noscript / template
        self._jsonld_buf = None
        self._anchor = None
        self._heading = None
        self._in_body = False

    def handle_starttag(self, tag, attrs):
        a = {k.lower(): (v if v is not None else "") for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang")
        elif tag == "body":
            self._in_body = True
        elif tag == "svg":
            self._svg_depth += 1
        elif tag == "title" and self._svg_depth == 0:
            self._in_title = True
            self._title_buf = []
        elif tag == "meta":
            self.metas.append(a)
        elif tag == "link":
            self.link_tags.append(a)
            if a.get("href"):
                self.resources.append(("link", a["href"]))
        elif tag in ("script", "style", "noscript", "template"):
            self._skip_depth += 1
            if tag == "script":
                if a.get("type", "").lower() == "application/ld+json":
                    self._jsonld_buf = []
                if a.get("src"):
                    self.resources.append(("script", a["src"]))
        elif tag == "a":
            self._anchor = {"href": a.get("href"), "text": [], "label": a.get("aria-label") or a.get("title") or "",
                            "has_img": False, "rel": a.get("rel", "")}
        elif tag == "img":
            self.images.append(a)
            if a.get("src"):
                self.resources.append(("img", a["src"]))
            if self._anchor is not None:
                self._anchor["has_img"] = True
                if a.get("alt"):
                    self._anchor["text"].append(a["alt"])
        elif re.fullmatch(r"h[1-6]", tag):
            self._heading = {"level": int(tag[1]), "text": []}

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in ("script", "style", "noscript", "template", "svg", "a", "title") or re.fullmatch(r"h[1-6]", tag):
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == "svg" and self._svg_depth:
            self._svg_depth -= 1
        elif tag == "title" and self._in_title:
            self._in_title = False
            self.titles.append(clean("".join(self._title_buf)))
        elif tag in ("script", "style", "noscript", "template"):
            if self._skip_depth:
                self._skip_depth -= 1
            if tag == "script" and self._jsonld_buf is not None:
                self.jsonld.append("".join(self._jsonld_buf))
                self._jsonld_buf = None
        elif tag == "a" and self._anchor is not None:
            self._anchor["text"] = clean(" ".join(self._anchor["text"]))
            self.anchors.append(self._anchor)
            self._anchor = None
        elif re.fullmatch(r"h[1-6]", tag) and self._heading is not None:
            self._heading["text"] = clean(" ".join(self._heading["text"]))
            self.headings.append(self._heading)
            self._heading = None

    def handle_data(self, data):
        if self._jsonld_buf is not None:
            self._jsonld_buf.append(data)
            return
        if self._in_title:
            self._title_buf.append(data)
            return
        if self._skip_depth or self._svg_depth:
            return
        if self._anchor is not None:
            self._anchor["text"].append(data)
        if self._heading is not None:
            self._heading["text"].append(data)
        if self._in_body:
            stripped = clean(data)
            if stripped:
                self.text_chars += len(stripped)
                if len(self.text_sample) < 400:
                    self.text_sample.append(stripped)


def meta_content(parser, **match):
    key, value = next(iter(match.items()))
    for m in parser.metas:
        if m.get(key, "").lower() == value:
            return m.get("content", "")
    return None


def check_page(html, page_id, base_url=None, file_path=None, site_root=None):
    """คืน dict: {id, title, description, h1, issues:[(level, message)]}"""
    issues = []
    add = lambda level, message: issues.append((level, message))
    parser = PageParser()
    try:
        parser.feed(html)
        parser.close()
    except Exception as err:  # html.parser แทบไม่โยน error แต่กันไว้
        add(WARN, f"อ่าน HTML ได้ไม่ครบ: {err}")

    # --- พื้นฐานของเอกสาร ---
    if not parser.lang:
        add(WARN, 'ไม่มี <html lang="…"> — ใส่ lang="th" สำหรับหน้าภาษาไทย')
    if meta_content(parser, name="viewport") is None:
        add(ERROR, "ไม่มี <meta name=\"viewport\"> — หน้าจะแสดงผลบนมือถือไม่ถูก")

    robots = (meta_content(parser, name="robots") or "") + " " + (meta_content(parser, name="googlebot") or "")
    if "noindex" in robots.lower():
        add(ERROR, "หน้านี้ตั้ง noindex — Google จะไม่เก็บหน้านี้ (ถ้าตั้งใจ เช่น หน้าหลังบ้าน ข้ามข้อนี้ได้)")

    # --- title ---
    title = parser.titles[0] if parser.titles else ""
    if not parser.titles or not title:
        add(ERROR, "ไม่มี <title>")
    else:
        n = display_len(title)
        if len(parser.titles) > 1:
            add(WARN, f"มี <title> {len(parser.titles)} อัน ควรมีอันเดียว")
        if n > TITLE_MAX:
            add(INFO, f"title ยาว {n} ตัวอักษร ส่วนท้ายอาจถูกตัดตามความกว้างหน้าจอ")

    # --- meta description ---
    desc = meta_content(parser, name="description")
    if sum(m.get("name", "").lower() == "description" for m in parser.metas) > 1:
        add(WARN, "มี meta description หลายแท็ก — ตรวจทั้งเทมเพลตและค่าของหน้านี้ให้เหลือคำอธิบายเดียว")
    if desc is None or not clean(desc):
        add(WARN, "ไม่มี meta description — Google จะหยิบข้อความในหน้ามาแสดงเอง ซึ่งมักไม่ชวนคลิก")
        desc = ""
    else:
        desc = clean(desc)
        n = display_len(desc)
        if n > DESC_MAX:
            add(INFO, f"meta description ยาว {n} ตัวอักษร ส่วนท้ายอาจถูกตัด (ประมาณ {DESC_MAX})")

    # --- หัวข้อ ---
    h1s = [h["text"] for h in parser.headings if h["level"] == 1]
    if not h1s:
        add(ERROR, "ไม่มี <h1> — ทุกหน้าควรมีหัวข้อหลักหนึ่งอัน")
    elif len(h1s) > 1:
        add(INFO, f"มี <h1> {len(h1s)} อัน — ตรวจว่าผู้อ่านแยกหัวเรื่องหลักของหน้าได้ชัดเจน")
    if any(not h["text"] for h in parser.headings):
        add(WARN, "มีแท็กหัวข้อที่ไม่มีข้อความ")
    previous = 0
    for h in parser.headings:
        if previous and h["level"] > previous + 1:
            add(INFO, f"หัวข้อข้ามระดับ h{previous} → h{h['level']} (\"{h['text'][:40]}\")")
            break
        previous = h["level"]

    # --- รูป ---
    no_alt = [i.get("src", "") for i in parser.images if "alt" not in i]
    if no_alt:
        sample = ", ".join(os.path.basename(s.split("?")[0]) or s[:30] for s in no_alt[:3])
        add(WARN, f"รูป {len(no_alt)} รูปไม่มี alt (เช่น {sample}) — ใส่คำอธิบายรูป หรือ alt=\"\" ถ้าเป็นรูปตกแต่ง")
    no_size = [i for i in parser.images if not (i.get("width") and i.get("height"))]
    if no_size:
        add(INFO, f"รูป {len(no_size)} รูปไม่มี width/height — หน้าอาจกระตุกตอนรูปโหลด (CLS)")

    # --- canonical ---
    canonicals = [l.get("href", "") for l in parser.link_tags if "canonical" in l.get("rel", "").lower()]
    if not canonicals:
        add(INFO, "ไม่มี <link rel=\"canonical\"> — ควรมีเมื่อหน้าเดียวกันเปิดได้หลาย URL")
    elif len(canonicals) > 1:
        add(ERROR, f"มี canonical {len(canonicals)} อัน Google จะไม่เชื่ออันไหนเลย")
    elif canonicals[0] and not canonicals[0].startswith(("http://", "https://")):
        add(WARN, "canonical ควรเป็น URL เต็ม (ขึ้นต้นด้วย https://)")
    canonical = ""
    if len(canonicals) == 1 and canonicals[0]:
        canonical = normalize(urllib.parse.urljoin(base_url, canonicals[0]) if base_url else canonicals[0])

    # --- Open Graph (ตัวอย่างลิงก์ตอนแชร์ใน LINE / Facebook) ---
    og = {m.get("property", "").lower(): m.get("content", "") for m in parser.metas if m.get("property")}
    missing = [k for k in ("og:title", "og:description", "og:image") if not og.get(k)]
    if missing:
        add(WARN, f"ขาด {', '.join(missing)} — แชร์ลิงก์ใน LINE/Facebook แล้วจะไม่มีรูปหรือข้อความสวย ๆ")
    elif not og["og:image"].startswith(("http://", "https://")):
        add(WARN, "og:image ต้องเป็น URL เต็ม ไม่อย่างนั้นรูปจะไม่ขึ้นตอนแชร์")

    if not any("icon" in l.get("rel", "").lower() for l in parser.link_tags):
        add(INFO, "ไม่มี favicon")

    # --- structured data ---
    schema_types = []
    for raw in parser.jsonld:
        try:
            data = json.loads(raw)
        except ValueError as err:
            add(ERROR, f"JSON-LD เขียนผิดรูปแบบ อ่านไม่ได้: {err}")
            continue
        stack = [data]
        while stack:
            node = stack.pop()
            if isinstance(node, list):
                stack.extend(node)
            elif isinstance(node, dict):
                t = node.get("@type")
                if t:
                    schema_types.extend(t if isinstance(t, list) else [t])
                stack.extend(v for v in node.values() if isinstance(v, (dict, list)))
    if not parser.jsonld:
        add(INFO, "ไม่มี structured data (JSON-LD) — เพิ่มชนิดที่ตรงกับหน้า เช่น LocalBusiness, Product, Article")

    # --- ลิงก์ ---
    dead = [a for a in parser.anchors if a["href"] is None or a["href"].strip() in ("", "#") or a["href"].strip().lower().startswith("javascript:")]
    if dead:
        add(WARN, f"ลิงก์ {len(dead)} อันยังไม่พาไปไหน (href ว่าง, # หรือ javascript:)")
    unnamed = [a for a in parser.anchors if a["href"] and not a["text"] and not a["label"]]
    if unnamed:
        add(WARN, f"ลิงก์ {len(unnamed)} อันไม่มีข้อความ — Google และโปรแกรมอ่านจอไม่รู้ว่าลิงก์ไปไหน")
    generic = [a for a in parser.anchors if a["text"].lower() in GENERIC_ANCHORS]
    if generic:
        add(INFO, f"ลิงก์ {len(generic)} อันใช้คำกว้าง ๆ (เช่น \"{generic[0]['text']}\") — เปลี่ยนเป็นคำที่บอกปลายทาง")

    # --- เนื้อหา ---
    if parser.text_chars < THIN_TEXT_CHARS:
        add(INFO, f"ข้อความในหน้ามีน้อย (~{parser.text_chars} ตัวอักษร) — หน้าที่อยากให้ติดอันดับต้องมีเนื้อหาตอบคำถามคนค้น")
    haystack = " ".join([title, desc] + parser.text_sample + [a["href"] or "" for a in parser.anchors]).lower()
    found = [p for p in PLACEHOLDERS if p in haystack]
    if found:
        add(WARN, f"ยังมีข้อความตัวอย่างค้างอยู่: {', '.join(found)}")

    # --- https / mixed content (เฉพาะ URL) ---
    if base_url:
        if base_url.startswith("http://") and not re.match(r"http://(localhost|127\.0\.0\.1|\[::1\])", base_url):
            add(WARN, "หน้านี้เปิดผ่าน http — ควรใช้ https และตั้งให้ http เด้งไป https")
        if base_url.startswith("https://"):
            insecure = [u for _, u in parser.resources if u.startswith("http://")]
            if insecure:
                add(WARN, f"โหลดไฟล์ {len(insecure)} ไฟล์ผ่าน http บนหน้า https (เช่น {insecure[0][:60]})")

    # --- ไฟล์ในเครื่อง: ลิงก์และไฟล์ที่อ้างถึงมีอยู่จริงไหม รูปใหญ่ไปไหม ---
    if file_path:
        folder = os.path.dirname(file_path)
        root = site_root or folder

        def resolve(url):
            url = url.split("#")[0].split("?")[0]
            if not url or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", url) or url.startswith("//"):
                return None
            url = urllib.parse.unquote(url)
            target = os.path.join(root, url.lstrip("/")) if url.startswith("/") else os.path.join(folder, url)
            if url.endswith("/") or os.path.isdir(target):
                for name in ("index.html", "index.htm", "index.php"):
                    if os.path.isfile(os.path.join(target, name)):
                        return os.path.join(target, name)
            return target

        broken = []
        for a in parser.anchors:
            target = resolve(a["href"] or "")
            if target and not os.path.exists(target):
                broken.append(a["href"])
        if broken:
            add(ERROR, f"ลิงก์ภายในเสีย {len(broken)} อัน: {', '.join(sorted(set(broken))[:5])}")

        missing_files, big_images = [], []
        for tag, url in parser.resources:
            target = resolve(url)
            if not target:
                continue
            if not os.path.exists(target):
                missing_files.append(url)
            elif tag == "img" and os.path.getsize(target) > BIG_IMAGE_BYTES:
                big_images.append(f"{os.path.basename(target)} ({os.path.getsize(target) // 1024} KB)")
        og_image = og.get("og:image", "")
        if og_image:
            target = resolve(og_image)
            if target and not os.path.exists(target):
                missing_files.append(og_image)
        if missing_files:
            add(ERROR, f"อ้างถึงไฟล์ที่ไม่มีอยู่จริง {len(missing_files)} ไฟล์: {', '.join(sorted(set(missing_files))[:5])}")
        if big_images:
            add(WARN, f"รูปใหญ่เกิน 300 KB: {', '.join(sorted(set(big_images))[:5])} — ย่อและแปลงเป็น WebP")

    return {
        "id": page_id,
        "title": title,
        "description": desc,
        "h1": h1s[0] if h1s else "",
        "canonical": canonical,
        "titles": parser.titles,
        "schema": sorted(set(str(t) for t in schema_types)),
        "issues": issues,
        "_links": [a["href"] for a in parser.anchors if a["href"]],
    }


# ---------------------------------------------------------------- เปิดเป้าหมาย

def fetch(url, timeout=15):
    """คืน (status, final_url, content_type, text) — status 0 เมื่อเชื่อมต่อไม่ได้"""
    try:
        url = urllib.parse.quote(url, safe=":/?#[]@!$&'()*+,;=%")
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,*/*"})
        with urllib.request.urlopen(request, timeout=timeout) as response:
            raw = response.read(3_000_000)
            content_type = response.headers.get("Content-Type", "")
            charset = response.headers.get_content_charset() or "utf-8"
            try:
                text = raw.decode(charset, errors="replace")
            except LookupError:
                text = raw.decode("utf-8", errors="replace")
            return response.status, response.geturl(), content_type, text
    except urllib.error.HTTPError as err:
        return err.code, url, "", ""
    except Exception as err:
        return 0, url, "", str(err)


def load_robots(origin):
    """อ่าน robots.txt ของเว็บ เพื่อไม่ไล่เข้าไปในส่วนที่เจ้าของกันบอตไว้"""
    status, _, _, text = fetch(origin + "/robots.txt")
    rules = urllib.robotparser.RobotFileParser()
    rules.parse(text.splitlines() if status == 200 else [])
    return rules


def crawl(start_urls, extra_pages):
    pages, site_issues, seen, queue = [], [], set(), list(dict.fromkeys(map(normalize, start_urls)))
    hosts = {urllib.parse.urlsplit(u).netloc for u in start_urls}
    limit = len(queue) + extra_pages
    robots, skipped = {}, set()
    while queue and len(pages) < limit:
        url = normalize(queue.pop(0))
        if url in seen:
            continue
        seen.add(url)
        parts = urllib.parse.urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        if origin not in robots:
            robots[origin] = load_robots(origin)
        if not robots[origin].can_fetch(USER_AGENT, url):
            skipped.add(url)
            continue
        status, final_url, content_type, text = fetch(url)
        if status == 0:
            site_issues.append((ERROR, f"เปิดไม่ได้: {url} ({text[:80]})"))
            continue
        if status >= 400:
            site_issues.append((ERROR, f"หน้าเสีย HTTP {status}: {url}"))
            continue
        if "html" not in content_type.lower():
            site_issues.append((INFO, f"ข้าม {url} เพราะชนิดเนื้อหาเป็น {content_type or 'ชนิดที่ไม่ทราบ'}"))
            continue
        final_url = normalize(final_url)
        if final_url != url:
            site_issues.append((INFO, f"{url} ส่งต่อไป {final_url}"))
            if any(p["id"] == final_url for p in pages):
                continue
        seen.add(final_url)
        page = check_page(text, final_url, base_url=final_url)
        if final_url.rstrip("/") != url.rstrip("/"):
            page["issues"].append((INFO, f"ถูกส่งต่อมาจาก {url}"))
        pages.append(page)
        if not extra_pages:
            if queue:
                time.sleep(0.3)
            continue
        for href in page["_links"]:
            link = normalize(urllib.parse.urljoin(final_url, href))
            parts = urllib.parse.urlsplit(link)
            if parts.scheme in ("http", "https") and parts.netloc in hosts \
                    and not parts.path.lower().endswith(NON_PAGE_EXT) and link not in seen:
                queue.append(link)
        if queue:
            time.sleep(0.3)
    if skipped:
        site_issues.extend((INFO, f"ไม่ได้ตรวจ {url} ตามกฎ robots.txt") for url in sorted(skipped))
    if queue and len(pages) >= limit:
        site_issues.append((INFO, f"ตรวจถึงจำนวนหน้าที่กำหนดแล้ว ยังเหลือลิงก์อีกอย่างน้อย {len(set(queue) - seen)} ลิงก์ — เพิ่มค่า --crawl เพื่อตรวจต่อ"))
    return pages, site_issues


def find_sitemap(origin):
    """คืน (url, เนื้อหา) ของ sitemap หลัก — เนื้อหาเป็น "" ถ้าไม่พบ"""
    status, _, _, robots = fetch(origin + "/robots.txt")
    listed = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", robots) if status == 200 else []
    url = listed[0] if listed else origin + "/sitemap.xml"
    status, _, _, text = fetch(url)
    return url, (text if status == 200 and "<" in text else "")


def sitemap_sample(start_url, wanted):
    """หยิบ URL จาก sitemap ให้กระจายทั่วทั้งไฟล์ เพื่อให้ได้หน้าหลายชนิด"""
    parts = urllib.parse.urlsplit(start_url)
    _, text = find_sitemap(f"{parts.scheme}://{parts.netloc}")
    locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", text)
    if "<sitemapindex" in text:          # sitemap ที่ชี้ไปไฟล์ย่อย: เปิดไฟล์ย่อยไม่เกิน 5 ไฟล์
        children, locs = locs[:5], []
        for child in children:
            status, _, _, child_text = fetch(child.replace("&amp;", "&"))
            if status == 200:
                locs += re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", child_text)
    locs = [u.replace("&amp;", "&") for u in locs if u.startswith(("http://", "https://"))]
    if len(locs) <= wanted:
        return locs
    step = len(locs) / wanted
    return [locs[int(i * step)] for i in range(wanted)]


def check_redirects(parts):
    """ที่อยู่เดียวต่อหนึ่งหน้า: http→https, www/ไม่มี www และหน้าที่ไม่มีจริงต้องตอบ 404"""
    issues = []
    host = parts.netloc
    if re.match(r"^(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$", host):
        return issues
    origin = f"{parts.scheme}://{host}"
    if parts.scheme == "https":
        status, final_url, _, _ = fetch(f"http://{host}/")
        if status == 200 and not final_url.startswith("https://"):
            issues.append((WARN, f"http://{host}/ เปิดได้โดยไม่เด้งไป https — ตั้ง redirect 301"))
    other = host[4:] if host.startswith("www.") else "www." + host
    status, final_url, _, _ = fetch(f"{parts.scheme}://{other}/")
    if status == 200 and urllib.parse.urlsplit(final_url).netloc == other:
        issues.append((WARN, f"เว็บเปิดได้ทั้ง {host} และ {other} โดยไม่เด้งเข้าหากัน — เลือกแบบเดียวแล้ว redirect 301 อีกแบบ"))
    status, _, _, _ = fetch(f"{origin}/seo-check-missing-page-{random.randrange(10**8)}")
    if status == 200:
        issues.append((WARN, "หน้าที่ไม่มีอยู่จริงตอบสถานะ 200 แทน 404 — Google อาจเก็บหน้าเปล่าจำนวนมาก (soft 404)"))
    return issues


def check_site_files_remote(start_url):
    issues = []
    parts = urllib.parse.urlsplit(start_url)
    origin = f"{parts.scheme}://{parts.netloc}"
    issues += check_redirects(parts)
    status, _, _, robots = fetch(origin + "/robots.txt")
    sitemaps = []
    if status != 200:
        issues.append((WARN, "ไม่มี robots.txt"))
    else:
        issues.extend(check_robots_text(robots))
        sitemaps = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", robots)
    sitemap_url, sitemap = find_sitemap(origin)
    if not sitemap:
        issues.append((WARN, f"ไม่พบ sitemap ที่ {sitemap_url}"))
    else:
        count = len(re.findall(r"<loc>", sitemap))
        if "<sitemapindex" in sitemap:
            issues.append((INFO, f"sitemap เป็นแบบรวมไฟล์ ชี้ไป sitemap ย่อย {count} ไฟล์ ({sitemap_url})"))
        else:
            issues.append((INFO, f"sitemap มี {count} รายการ ({sitemap_url})"))
        if not sitemaps:
            issues.append((INFO, "เพิ่มบรรทัด Sitemap: … ใน robots.txt เพื่อบอกตำแหน่ง sitemap"))
    return issues


def check_robots_text(text):
    # กลุ่มกฎ = บรรทัด User-agent ที่ติดกัน ตามด้วยกฎ Allow/Disallow จนกว่าจะเจอ User-agent ชุดใหม่
    issues, agents, in_rules, blocked = [], [], False, False
    for line in text.splitlines():
        line = line.split("#")[0].strip()
        if ":" not in line:
            continue
        key, value = (part.strip() for part in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if in_rules:
                agents, in_rules = [], False
            agents.append(value)
        elif key in ("allow", "disallow"):
            in_rules = True
            if key == "disallow" and value == "/" and "*" in agents:
                blocked = True
    if blocked:
        issues.append((ERROR, "robots.txt มี Disallow: / สำหรับทุกบอต — ทั้งเว็บถูกกันไม่ให้ Google เข้า"))
    return issues


def scan_folder(folder, site_root):
    pages, php_count = [], 0
    for current, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith((".", "_"))]
        for name in sorted(files):
            path = os.path.join(current, name)
            if name.lower().endswith((".html", ".htm")):
                with open(path, encoding="utf-8", errors="replace") as handle:
                    pages.append(check_page(handle.read(), os.path.relpath(path, folder).replace("\\", "/"),
                                            file_path=path, site_root=site_root or folder))
            elif name.lower().endswith(".php"):
                php_count += 1
    site_issues = []
    root = site_root or folder
    robots_path = os.path.join(root, "robots.txt")
    if os.path.isfile(robots_path):
        with open(robots_path, encoding="utf-8", errors="replace") as handle:
            site_issues.extend(check_robots_text(handle.read()))
    else:
        site_issues.append((WARN, "ไม่มี robots.txt ในโฟลเดอร์รากของเว็บ"))
    if not os.path.isfile(os.path.join(root, "sitemap.xml")):
        site_issues.append((WARN, "ไม่มี sitemap.xml ในโฟลเดอร์รากของเว็บ"))
    if php_count:
        site_issues.append((INFO, f"มีไฟล์ .php {php_count} ไฟล์ที่ไม่ได้ตรวจ — ตรวจหน้าเหล่านั้นผ่าน URL แทน"))
    return pages, site_issues


def find_duplicates(pages):
    issues = []
    # รวมกลุ่ม canonical ก่อนเปรียบเทียบข้อความระหว่างหน้าหลัก
    unique = {}
    for page in pages:
        canonical = page.get("canonical") or page["id"]
        unique.setdefault(canonical, []).append(page)
        page["related"] = []
    for siblings in unique.values():
        if len(siblings) > 1:
            for page in siblings:
                peer = siblings[0] if page is not siblings[0] else siblings[1]
                page["related"].append(f"ใช้ canonical เดียวกับ {peer['id']} — ตรวจว่าเป็นเนื้อหาเดียวกันจริง")
    pointing_away = [p["id"] for p in pages if p.get("canonical") and p["id"].startswith("http")
                     and p["canonical"] != normalize(p["id"])]
    if pointing_away:
        issues.append((INFO, f"{len(pointing_away)} หน้าตั้ง canonical ชี้ไปหน้าอื่น Google จะไม่เก็บหน้าเหล่านี้แยก "
                             f"(เช่น {pointing_away[0]}) — ถูกต้องถ้าเป็นหน้าซ้ำ แต่ถ้าเป็นหน้าที่อยากให้ติดอันดับเองต้องแก้"))
    for field, label in (("title", "title"), ("description", "meta description")):
        groups = {}
        for siblings in unique.values():
            page = siblings[0]
            if page[field]:
                groups.setdefault(page[field], []).append(siblings)
        for value, matches in groups.items():
            if len(matches) > 1:
                ids = [siblings[0]["id"] for siblings in matches]
                for siblings in matches:
                    peer = ids[0] if siblings is not matches[0] else ids[1]
                    for page in siblings:
                        if page[field] == value:
                            page["related"].append(f"{label} ซ้ำกับ {peer} — เขียนให้สื่อเนื้อหาเฉพาะของหน้านี้")
                issues.append((WARN, f"{label} ซ้ำกัน {len(ids)} หน้า (\"{value[:50]}\"): {', '.join(ids[:4])}"
                                     " — ถ้าเป็นหน้าเดียวกันที่เปิดได้หลาย URL ให้ใส่ canonical ชี้ไป URL หลัก"))
    return issues


# ---------------------------------------------------------------- รายงาน

def build_report(pages, site_issues):
    everything = list(site_issues) + [issue for page in pages for issue in page["issues"]]
    count = lambda level: sum(1 for lv, _ in everything if lv == level)
    lines = ["# รายงานตรวจ SEO", "",
             f"ตรวจ {len(pages)} หน้า · {ERROR} {count(ERROR)} · {WARN} {count(WARN)} · {INFO} {count(INFO)}", ""]
    order = {ERROR: 0, WARN: 1, INFO: 2}
    if site_issues:
        lines += ["## ทั้งเว็บ", ""]
        lines += [f"- **[{lv}]** {msg}" for lv, msg in sorted(site_issues, key=lambda i: order[i[0]])]
        lines.append("")
    for page in pages:
        lines += [f"## {page['id']}", "",
                  f"- title ({display_len(page['title'])}): {page['title'] or '—'}",
                  f"- description ({display_len(page['description'])}): {page['description'] or '—'}",
                  f"- h1: {page['h1'] or '—'}",
                  f"- canonical: {page.get('canonical') or '—'}",
                  f"- structured data: {', '.join(page['schema']) or '—'}"]
        if len(page.get("titles", [])) > 1:
            lines.append("- title ทั้งหมดที่พบ: " + " ‖ ".join(page["titles"]))
        lines.extend(f"- **[เทียบกับหน้าอื่น]** {msg}" for msg in page.get("related", []))
        if page["issues"]:
            lines += [f"- **[{lv}]** {msg}" for lv, msg in sorted(page["issues"], key=lambda i: order[i[0]])]
        elif not page.get("related"):
            lines.append("- ไม่พบปัญหาจากการตรวจอัตโนมัติ")
        lines.append("")
    lines += ["---", "ตรวจอัตโนมัติได้เฉพาะโครงสร้างหน้า ยังต้องดูเอง: เนื้อหาตอบสิ่งที่คนค้นหาหรือไม่, "
              "ความเร็วบนมือถือจริง (PageSpeed Insights), และข้อมูลใน Google Search Console"]
    return "\n".join(lines)


def main(argv):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    targets, extra, sample, site_root, out_file, as_json = [], 0, 0, None, None, False
    args = list(argv)
    while args:
        arg = args.pop(0)
        if arg == "--crawl" and args:
            extra = int(args.pop(0))
        elif arg == "--sitemap" and args:
            sample = int(args.pop(0))
        elif arg == "--site-root" and args:
            site_root = args.pop(0)
        elif arg == "--url-list":
            if not args:
                print("ระบุชื่อไฟล์หลัง --url-list", file=sys.stderr)
                return 2
            list_path = args.pop(0)
            try:
                with open(list_path, encoding="utf-8-sig") as handle:
                    for number, line in enumerate(handle, 1):
                        url = line.strip()
                        if not url or url.startswith("#"):
                            continue
                        parts = urllib.parse.urlsplit(url)
                        if parts.scheme not in ("http", "https") or not parts.hostname or any(c.isspace() for c in url):
                            raise ValueError(f"URL บรรทัดที่ {number} ไม่ถูกต้อง")
                        targets.append(normalize(url))
            except (OSError, ValueError) as err:
                print(f"{list_path}: {err}", file=sys.stderr)
                return 2
        elif arg == "--out" and args:
            out_file = args.pop(0)
        elif arg == "--json":
            as_json = True
        elif arg in ("-h", "--help"):
            print(__doc__)
            return 0
        else:
            targets.append(arg)
    if not targets:
        print(__doc__)
        return 2

    pages, site_issues = [], []
    urls = [t for t in targets if t.startswith(("http://", "https://"))]
    if urls:
        if sample:
            given = {normalize(u) for u in urls}
            picked = [u for u in sitemap_sample(urls[0], sample) if normalize(u) not in given]
            if not picked:
                site_issues.append((INFO, "ขอหยิบหน้าจาก sitemap แต่ไม่พบ sitemap หรือไม่มีรายการ"))
            urls = urls + picked
        crawled, issues = crawl(urls, extra)
        pages += crawled
        site_issues += issues
        if crawled:   # เปิดเว็บไม่ได้เลยก็ไม่ต้องไปถามหา robots.txt ต่อ
            site_issues += check_site_files_remote(urls[0])
    for target in (t for t in targets if not t.startswith(("http://", "https://"))):
        if os.path.isdir(target):
            found, issues = scan_folder(target, site_root)
            pages += found
            site_issues += issues
        elif os.path.isfile(target):
            with open(target, encoding="utf-8", errors="replace") as handle:
                pages.append(check_page(handle.read(), os.path.basename(target), file_path=os.path.abspath(target),
                                        site_root=site_root or os.path.dirname(os.path.abspath(target))))
        else:
            print(f"ไม่พบเป้าหมาย: {target}")
            return 2
    if not pages:
        site_issues.append((ERROR, "ไม่มีหน้า HTML ที่ตรวจได้ — ดู URL ชนิดเนื้อหา และสิทธิ์การเข้าถึง"))

    site_issues += find_duplicates(pages)
    for page in pages:
        page.pop("_links", None)

    if as_json:
        report = json.dumps({"pages": pages, "site": site_issues}, ensure_ascii=False, indent=2)
    else:
        report = build_report(pages, site_issues)
    print(report)
    if out_file:
        with open(out_file, "w", encoding="utf-8") as handle:
            handle.write(report + "\n")
        print(f"\nบันทึกรายงานที่ {out_file}", file=sys.stderr)

    if not pages:
        return 2
    has_error = any(lv == ERROR for lv, _ in site_issues) or any(lv == ERROR for p in pages for lv, _ in p["issues"])
    return 1 if has_error else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
