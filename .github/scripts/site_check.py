#!/usr/bin/env python3
"""Static checks for toriihealth.org pull requests.

Checks SEO tags, sitemap.xml, the Education list (education.html), Previous/Next
links between articles, internal links and assets, structured data (JSON-LD) and
broken HTML tags. Optionally checks external links in the changed pages.

Usage (in the repository root):
  python3 .github/scripts/site_check.py --changed changed-files.tsv --out report.md [--external]
  python3 .github/scripts/site_check.py --all --out report.md

changed-files.tsv has one "status<TAB>path" line per file in the pull request
(status as GitHub reports it: added, modified, removed, renamed ...).

The script only reads files and never fails the job: it writes a Markdown report.
Standard library only (Python 3.8+).
"""

import argparse
import concurrent.futures
import datetime
import html
import json
import os
import re
import struct
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from xml.etree import ElementTree as ET

SITE = "https://toriihealth.org"
SITE_HOSTS = {"toriihealth.org", "www.toriihealth.org"}
CLINIC_TEL = {"+817091607242", "07091607242", "+81-70-9160-7242", "070-9160-7242"}
PATIENT_ONLY_PAGES = {"/ebinamammogram", "/sleepstudy"}  # pages for current patients: no links from public pages
TITLE_SUFFIX_RE = re.compile(r"\s*(?:—|\||-)\s*Torii Health\s*$")
TITLE_MAX = 65          # title without the " — Torii Health" suffix
DESC_MIN, DESC_MAX = 70, 165
IGNORED_DIRS = ("Claude outputs", "partials", "node_modules", ".github", ".git")
EXT_LINK_LIMIT = 80
# schema.org Product and its subtypes. Google validates every node of these types as a
# "Product snippets" item, and one without offers/review/aggregateRating is a critical issue
# in Search Console (2026-12-29: "Drug" in the `about` of five articles). Use MedicalEntity or Thing.
PRODUCT_TYPES = {
    "Product", "Drug", "DietarySupplement", "IndividualProduct", "ProductCollection",
    "ProductGroup", "ProductModel", "SomeProducts", "Vehicle", "Car", "BusOrCoach",
    "Motorcycle", "MotorizedBicycle",
}

# ----------------------------------------------------------------------------
# Issues
# ----------------------------------------------------------------------------

ERROR, WARN = "error", "warning"


class Issue:
    def __init__(self, level, file, line, msg, related=()):
        self.level, self.file, self.line, self.msg = level, file, line, msg
        self.related = set(related)  # other files this issue belongs to (e.g. the new article)

    def where(self):
        return f"`{self.file}:{self.line}`" if self.line else f"`{self.file}`"


class Report:
    def __init__(self):
        self.issues = []
        self.unverified_external = []
        self.ok_external = 0
        self.new_articles = []  # rows for the summary table

    def add(self, level, file, line, msg, related=()):
        key = (level, file, line, msg)
        if any((i.level, i.file, i.line, i.msg) == key for i in self.issues):
            return
        self.issues.append(Issue(level, file, line, msg, related))


# ----------------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------------

def norm_text(s):
    s = html.unescape(s or "")
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = s.replace("–", "-").replace("—", "-").replace(" ", " ")
    return re.sub(r"\s+", " ", s).strip()


def exists_exact(root, rel):
    """True if rel exists with exactly this letter case (Netlify is case-sensitive, macOS is not)."""
    if rel in ("", "."):
        return True
    cur = root
    for part in rel.split("/"):
        if part in ("", "."):
            continue
        try:
            names = os.listdir(cur)
        except (NotADirectoryError, FileNotFoundError, PermissionError):
            return False
        if part not in names:
            return False
        cur = os.path.join(cur, part)
    return True


def is_file_exact(root, rel):
    return exists_exact(root, rel) and os.path.isfile(os.path.join(root, rel))


def page_url_path(rel):
    """education/foo.html -> /education/foo ; index.html -> /"""
    if rel == "index.html":
        return "/"
    p = "/" + rel
    p = re.sub(r"\.html?$", "", p)
    if p.endswith("/index"):
        p = p[: -len("index")]
    return p


def blank_out(text, pattern):
    """Replace regions matching pattern with spaces, keeping newlines (so offsets/lines stay valid)."""
    return re.sub(pattern, lambda m: re.sub(r"[^\n]", " ", m.group(0)), text, flags=re.S | re.I)


def line_of(text, offset):
    return text.count("\n", 0, offset) + 1


def image_size(path):
    """(width, height) of a JPEG/PNG/WebP file, or None."""
    try:
        with open(path, "rb") as f:
            data = f.read(512 * 1024)
    except OSError:
        return None
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        chunk = data[12:16]
        if chunk == b"VP8X":
            w = int.from_bytes(data[24:27], "little") + 1
            h = int.from_bytes(data[27:30], "little") + 1
            return (w, h)
        if chunk == b"VP8 ":
            w, h = struct.unpack("<HH", data[26:30])
            return (w & 0x3FFF, h & 0x3FFF)
        if chunk == b"VP8L":
            b = data[21:25]
            w = 1 + (((b[1] & 0x3F) << 8) | b[0])
            h = 1 + (((b[3] & 0xF) << 10) | (b[2] << 2) | ((b[1] & 0xC0) >> 6))
            return (w, h)
    if data[:2] == b"\xff\xd8":
        i = 2
        while i < len(data) - 9:
            if data[i] != 0xFF:
                i += 1
                continue
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return (w, h)
            if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            seg = struct.unpack(">H", data[i + 2:i + 4])[0]
            i += 2 + seg
    return None


# ----------------------------------------------------------------------------
# Netlify _redirects
# ----------------------------------------------------------------------------

class Redirects:
    def __init__(self, root):
        self.rules = []
        path = os.path.join(root, "_redirects")
        if not os.path.exists(path):
            return
        with open(path, encoding="utf-8") as f:
            for line in f:
                line = line.split("#", 1)[0].strip()
                if not line:
                    continue
                parts = line.split()
                if len(parts) < 2:
                    continue
                status = parts[2] if len(parts) > 2 else "301"
                self.rules.append((parts[0], parts[1], status))

    def match(self, path):
        """Return (target, status) if a rule matches the path."""
        low = path.lower().rstrip("/") or "/"
        for src, dst, status in self.rules:
            s = src.lower().rstrip("/") or "/"
            if s.endswith("/*"):
                if low == s[:-2] or low.startswith(s[:-1]):
                    return dst, status
            elif low == s:
                return dst, status
        return None


# ----------------------------------------------------------------------------
# HTML parsing
# ----------------------------------------------------------------------------

class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = None
        self._in_title = False
        self.metas = []          # (attrs, line)
        self.links = []          # (attrs, line)  <link>
        self.scripts = []        # (src, line)
        self.jsonld = []         # (text, line)
        self._jsonld_buf = None
        self.h1 = []             # (text, line)
        self._h1_buf = None
        self.anchors = []        # dict(href, cls, text, line, in_pagination)
        self._a_stack = []
        self.imgs = []           # (attrs, line, tag)
        self.ids = set()
        self.times = []          # (datetime, cls, line)
        self.data_src = []       # (id, value, line)
        self.html_lang = None
        self._nav_depth = 0      # inside <nav class="th-pagination">
        self._pag_label = None
        # education.html cards
        self.cards = []          # dict(href, date, title, line)
        self._in_card = False
        self._card_title_buf = None
        self._depth_tags = []

    # -- helpers
    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        line = self.getpos()[0]
        if "id" in a:
            self.ids.add(a["id"])
        if "name" in a and tag == "a":
            self.ids.add(a["name"])
        if tag == "html":
            self.html_lang = a.get("lang")
        elif tag == "title" and self.title is None:
            self._in_title, self.title = True, ""
        elif tag == "meta":
            self.metas.append((a, line))
        elif tag == "link":
            self.links.append((a, line))
        elif tag == "script":
            if a.get("type", "").lower() == "application/ld+json":
                self._jsonld_buf = ["", line]
            elif a.get("src"):
                self.scripts.append((a["src"], line))
        elif tag == "h1":
            self._h1_buf = ["", line]
        elif tag == "nav" and "th-pagination" in a.get("class", ""):
            self._nav_depth = 1
        elif tag == "nav" and self._nav_depth:
            self._nav_depth += 1
        elif tag == "a":
            rec = {"href": a.get("href"), "cls": a.get("class", ""), "text": "", "line": line,
                   "pagination": bool(self._nav_depth), "label": None}
            self.anchors.append(rec)
            self._a_stack.append(rec)
            if "blog-item-link" in a.get("class", ""):
                self.cards.append({"href": a.get("href"), "date": None, "title": None, "line": line})
        elif tag in ("img", "source"):
            self.imgs.append((a, line, tag))
        elif tag == "time":
            self.times.append((a.get("datetime"), a.get("class", ""), line))
            if "blog-date" in a.get("class", "") and self.cards and self.cards[-1]["date"] is None:
                self.cards[-1]["date"] = a.get("datetime")
        elif tag == "h2" and "blog-title" in a.get("class", "") and self.cards:
            self._card_title_buf = ""
        elif tag == "span" and "th-pagination__label" in a.get("class", ""):
            self._pag_label = ""
        if "data-src" in a and a.get("id") in ("site-header", "site-footer"):
            self.data_src.append((a.get("id"), a["data-src"], line))

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag == "a" and self._a_stack:
            self._a_stack.pop()

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "script" and self._jsonld_buf is not None:
            self.jsonld.append(tuple(self._jsonld_buf))
            self._jsonld_buf = None
        elif tag == "h1" and self._h1_buf is not None:
            self.h1.append((norm_text(self._h1_buf[0]), self._h1_buf[1]))
            self._h1_buf = None
        elif tag == "nav" and self._nav_depth:
            self._nav_depth -= 1
        elif tag == "a" and self._a_stack:
            rec = self._a_stack.pop()
            rec["text"] = norm_text(rec["text"])
        elif tag == "h2" and self._card_title_buf is not None:
            self.cards[-1]["title"] = norm_text(self._card_title_buf)
            self._card_title_buf = None
        elif tag == "span" and self._pag_label is not None:
            if self._a_stack:
                self._a_stack[-1]["label"] = norm_text(self._pag_label)
            self._pag_label = None

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._jsonld_buf is not None:
            self._jsonld_buf[0] += data
        if self._h1_buf is not None:
            self._h1_buf[0] += data
        if self._card_title_buf is not None:
            self._card_title_buf += data
        if self._pag_label is not None:
            self._pag_label += data
        elif self._a_stack:
            self._a_stack[-1]["text"] += data

    # -- accessors
    def meta(self, key):
        for a, line in self.metas:
            if a.get("name") == key or a.get("property") == key:
                return a.get("content"), line
        return None, None

    def metas_all(self, key):
        return [(a.get("content"), line) for a, line in self.metas if a.get("name") == key or a.get("property") == key]

    def link_rel(self, rel):
        for a, line in self.links:
            if rel in a.get("rel", "").split():
                return a.get("href"), line
        return None, None


class Page:
    def __init__(self, root, rel):
        self.rel = rel
        self.path = os.path.join(root, rel)
        with open(self.path, encoding="utf-8", errors="replace") as f:
            self.text = f.read()
        self.url_path = page_url_path(rel)
        self.canonical_expected = SITE + self.url_path.lower()
        self.new_style = "assets/css/base.css" in self.text or "th-page" in self.text or "th-article" in self.text
        self.is_article = rel.startswith("education/") and "th-article-header" in self.text
        self.p = PageParser()
        try:
            self.p.feed(self.text)
            self.p.close()
        except Exception as e:  # pragma: no cover - parser is very lenient
            self.parse_error = str(e)
        else:
            self.parse_error = None

    @property
    def h1(self):
        return self.p.h1[0][0] if self.p.h1 else None

    def article_date(self):
        for dt, cls, line in self.p.times:
            if dt and re.match(r"\d{4}-\d{2}-\d{2}", dt):
                return dt[:10], line
        return None, None


# ----------------------------------------------------------------------------
# The checker
# ----------------------------------------------------------------------------

class Checker:
    def __init__(self, root, changed, all_mode, today):
        self.root = root
        self.changed = changed            # {path: status}
        self.all_mode = all_mode
        self.today = today
        self.r = Report()
        self.redirects = Redirects(root)
        self.pages = {}
        self.external_links = {}          # url -> [(file, line)]
        for rel in self.all_page_files():
            try:
                self.pages[rel] = Page(root, rel)
            except OSError:
                pass

    # -- discovery
    def all_page_files(self):
        out = []
        for name in sorted(os.listdir(self.root)):
            if name.lower().endswith((".html", ".htm")) and os.path.isfile(os.path.join(self.root, name)):
                out.append(name)
        edu = os.path.join(self.root, "education")
        if os.path.isdir(edu):
            for name in sorted(os.listdir(edu)):
                if name.lower().endswith((".html", ".htm")) and os.path.isfile(os.path.join(edu, name)):
                    out.append("education/" + name)
        return out

    def is_redirected_page(self, rel):
        return self.redirects.match(page_url_path(rel)) is not None

    def public_pages(self):
        return [rel for rel in self.pages if not self.is_redirected_page(rel) and not rel.startswith("404")]

    def articles(self):
        return {rel: pg for rel, pg in self.pages.items() if pg.is_article and not self.is_redirected_page(rel)}

    # -- link resolution
    def resolve(self, href, from_rel):
        """Classify a link. Returns (kind, info).

        kind: skip | external | ok | broken | redirect | blocked
        info: for ok -> repo-relative file; redirect -> (target, status); broken -> path; external -> url
        """
        if not href:
            return "skip", None
        href = href.strip()
        low = href.lower()
        if low.startswith(("mailto:", "tel:", "javascript:", "data:", "sms:", "whatsapp:")):
            return "skip", None
        if href.startswith("#"):
            return "anchor", href[1:]
        parsed = urllib.parse.urlsplit(href)
        if parsed.scheme in ("http", "https") or href.startswith("//"):
            host = (parsed.netloc or "").lower()
            if host not in SITE_HOSTS:
                return "external", href
            path = parsed.path or "/"
        elif parsed.scheme:
            return "skip", None
        else:
            base = "/" + os.path.dirname(from_rel)
            path = urllib.parse.urljoin(base.rstrip("/") + "/", parsed.path) if not parsed.path.startswith("/") else parsed.path
            if not parsed.path:
                return "anchor", parsed.fragment
        path = urllib.parse.unquote(path)
        rd = self.redirects.match(path)
        if rd:
            target, status = rd
            if status.startswith("404"):
                return "blocked", path
            return "redirect", (target, status)
        rel = path.lstrip("/")
        candidates = []
        if rel == "" or path.endswith("/"):
            candidates = [rel + "index.html"]
        else:
            candidates = [rel, rel + ".html", rel + ".htm", rel + "/index.html"]
        for c in candidates:
            if is_file_exact(self.root, c):
                return "ok", c
        # Netlify lowercases page URLs: try a case-insensitive match for pages only
        for c in candidates[1:]:
            d, b = os.path.split(c)
            dpath = os.path.join(self.root, d)
            if os.path.isdir(dpath):
                for n in os.listdir(dpath):
                    if n.lower() == b.lower():
                        return "case", (d + "/" + n).lstrip("/")
        return "broken", path

    # -- checks
    def check_link(self, page, href, line, what="link", related=()):
        kind, info = self.resolve(href, page.rel)
        f = page.rel
        if kind == "external":
            self.external_links.setdefault(info, []).append((f, line))
        elif kind == "broken":
            self.r.add(ERROR, f, line, f"Broken {what}: `{href}` (no file for `{info}`)", related)
        elif kind == "case":
            self.r.add(ERROR, f, line, f"{what.capitalize()} `{href}` only matches `{info}` with different letter case", related)
        elif kind == "blocked":
            self.r.add(ERROR, f, line, f"{what.capitalize()} `{href}` points to a path blocked in `_redirects` (404)", related)
        elif kind == "redirect":
            target, status = info
            self.r.add(WARN, f, line, f"{what.capitalize()} `{href}` goes through a {status} redirect; link to `{target}` directly", related)
        elif kind == "ok" and what == "link":
            u = urllib.parse.urlsplit(href)
            if u.netloc.lower() == "www.toriihealth.org":
                self.r.add(WARN, f, line, f"Link uses `www.` (`{href}`); the canonical host is `toriihealth.org`", related)
            if re.search(r"\.html?$", u.path) and info.endswith((".html", ".htm")) and not href.startswith(("./", "../")) and "/" in href:
                if u.netloc or href.startswith("/"):
                    self.r.add(WARN, f, line, f"Link includes the file extension (`{href}`); use the extensionless URL", related)
        elif kind == "anchor" and info:
            if info not in page.p.ids and info not in ("main-content", "top"):
                self.r.add(WARN, f, line, f"Anchor `#{info}` has no matching id on this page", related)
        # anchor into another page
        if kind in ("ok",) and "#" in href and info.endswith((".html", ".htm")):
            frag = urllib.parse.urlsplit(href).fragment
            target = self.pages.get(info)
            if frag and target is not None and frag not in target.p.ids:
                self.r.add(WARN, f, line, f"`{href}`: `#{frag}` not found as an id in `{info}`", related)
        return kind, info

    def check_malformed_tags(self, page, related=()):
        text = blank_out(page.text, r"<!--.*?-->")
        text = blank_out(text, r"<script\b[^>]*>.*?</script\s*>")
        text = blank_out(text, r"<style\b[^>]*>.*?</style\s*>")
        for m in re.finditer(r"<(/?)([a-zA-Z][a-zA-Z0-9-]*)\b([^<>]*)<", text):
            if m.group(1) == "" and re.search(r"=\s*\"[^\"]*$", m.group(3)):
                continue  # '<' inside an attribute value that is still open
            snippet = norm_text(page.text[m.start():m.start() + 40])
            self.r.add(ERROR, page.rel, line_of(text, m.start()),
                       f"Broken HTML tag: `<{m.group(1)}{m.group(2)}` is not closed with `>` before the next tag (`{snippet}…`)", related)
        if page.new_style or page.rel == "education.html":
            for tag in ("div", "section", "article", "main", "nav", "ul", "ol", "a", "aside", "header", "footer"):
                opens = len(re.findall(rf"<{tag}\b[^>]*?(?<!/)>", text, re.I))
                closes = len(re.findall(rf"</{tag}\s*>", text, re.I))
                if opens != closes:
                    self.r.add(ERROR if tag in ("div", "a", "section", "article") else WARN, page.rel, None,
                               f"Unbalanced `<{tag}>`: {opens} opening vs {closes} closing tags", related)

    def check_page_seo(self, page):
        f, p = page.rel, page.p
        rel_set = {f}
        # robots
        robots, rl = p.meta("robots")
        if robots and "noindex" in robots.lower() and not self.is_redirected_page(f):
            self.r.add(ERROR, f, rl, "`<meta name=\"robots\">` contains noindex")
        if not p.html_lang:
            self.r.add(WARN, f, None, "`<html>` has no `lang` attribute")
        # title
        if not p.title or not norm_text(p.title):
            self.r.add(ERROR, f, None, "Missing `<title>`")
        else:
            t = norm_text(p.title)
            main = TITLE_SUFFIX_RE.sub("", t)
            if len(main) > TITLE_MAX:
                self.r.add(WARN, f, None, f"Title is {len(main)} characters before the site name (Google usually shows ~60): \"{main}\"")
        # description
        desc, dl = p.meta("description")
        if not desc:
            self.r.add(ERROR, f, None, "Missing meta description")
        else:
            n = len(norm_text(desc))
            if n < DESC_MIN or n > DESC_MAX:
                self.r.add(WARN, f, dl, f"Meta description is {n} characters (aim for {DESC_MIN}–{DESC_MAX})")
        # canonical
        canon, cl = p.link_rel("canonical")
        if not canon:
            self.r.add(ERROR, f, None, "Missing `<link rel=\"canonical\">`")
        else:
            if canon != page.canonical_expected:
                self.r.add(ERROR, f, cl, f"Canonical is `{canon}`; expected `{page.canonical_expected}` (apex domain, lowercase, no extension)")
        # Open Graph / Twitter
        ogurl, ol = p.meta("og:url")
        if canon and ogurl and ogurl != canon:
            self.r.add(ERROR, f, ol, f"`og:url` (`{ogurl}`) differs from canonical (`{canon}`)")
        for key in ("og:title", "og:description", "og:image"):
            v, _ = p.meta(key)
            if not v:
                self.r.add(WARN if page.rel in ("contact.html",) else ERROR, f, None, f"Missing `{key}`")
        ogimg, il = p.meta("og:image")
        if ogimg:
            self.check_og_image(page, ogimg, il)
        tw_img, twl = p.meta("twitter:image")
        if tw_img and ogimg and tw_img != ogimg:
            self.r.add(WARN, f, twl, "`twitter:image` differs from `og:image`")
        twu, twul = p.meta("twitter:url")
        if twu and canon and twu != canon:
            self.r.add(ERROR, f, twul, f"`twitter:url` (`{twu}`) differs from canonical")
        # h1
        if len(p.h1) == 0:
            self.r.add(ERROR, f, None, "No `<h1>` on the page")
        elif len(p.h1) > 1:
            self.r.add(WARN, f, p.h1[1][1], f"{len(p.h1)} `<h1>` elements (use one)")
        # analytics + partials
        if not any("assets/js/analytics.js" in s for s, _ in p.scripts):
            self.r.add(ERROR, f, None, "`assets/js/analytics.js` is not loaded (GA4 would not count this page)")
        head = page.text.split("</head>", 1)[0]
        if "gtag/js?id=" in head or "googletagmanager.com/gtag" in head:
            self.r.add(WARN, f, None, "A direct gtag snippet is in the page; GA4 should only come from `analytics.js` (double counting)")
        ids = {i for i, _, _ in p.data_src}
        if "site-header" not in ids or "site-footer" not in ids:
            self.r.add(ERROR, f, None, "Shared header/footer placeholders (`#site-header` / `#site-footer` with `data-src`) are missing")
        if not any("include-partials.js" in s for s, _ in p.scripts):
            self.r.add(ERROR, f, None, "`include-partials.js` is not loaded (header/footer will not appear)")
        for pid, val, line in p.data_src:
            self.check_link(page, val, line, "partial")
        # CSS order (new-style pages)
        if page.new_style:
            css = [a.get("href", "") for a, _ in p.links if "stylesheet" in a.get("rel", "")]
            order = [next((i for i, h in enumerate(css) if h.endswith(n)), None) for n in ("base.css", "styles.css")]
            if None not in order and order[0] > order[1]:
                self.r.add(WARN, f, None, "CSS order should be base.css → styles.css → page CSS")
            if "squarespace-cdn.com" in head or "static1.squarespace.com" in head:
                self.r.add(WARN, f, None, "The `<head>` still loads something from Squarespace's CDN (it will disappear when the contract ends)")
        # JSON-LD
        self.check_jsonld(page)

    def check_og_image(self, page, url, line):
        f = page.rel
        u = urllib.parse.urlsplit(url)
        if u.scheme != "https" or u.netloc.lower() != "toriihealth.org":
            if u.netloc.lower() in SITE_HOSTS:
                self.r.add(WARN, f, line, f"`og:image` should use `https://toriihealth.org` (`{url}`)")
            elif "squarespace" in u.netloc:
                self.r.add(WARN, f, line, "`og:image` is hosted on Squarespace's CDN")
                return
            else:
                return
        rel = urllib.parse.unquote(u.path).lstrip("/")
        if not is_file_exact(self.root, rel):
            self.r.add(ERROR, f, line, f"`og:image` file does not exist: `{rel}`")
            return
        w, _ = page.p.meta("og:image:width")
        h, _ = page.p.meta("og:image:height")
        size = image_size(os.path.join(self.root, rel))
        if size and w and h and (str(size[0]), str(size[1])) != (w, h):
            self.r.add(WARN, f, line, f"`og:image` is {size[0]}×{size[1]} but `og:image:width/height` say {w}×{h}")
        elif size and size != (1200, 630) and page.is_article:
            self.r.add(WARN, f, line, f"`og:image` is {size[0]}×{size[1]} (article OG images are 1200×630)")

    def check_product_type(self, f, line, n):
        t = n.get("@type")
        hit = [x for x in (t if isinstance(t, list) else [t]) if x in PRODUCT_TYPES]
        if hit and not any(k in n for k in ("offers", "review", "aggregateRating")):
            name = n.get("name") or "?"
            self.r.add(ERROR, f, line,
                       f"JSON-LD uses `{hit[0]}` for \"{name}\": Google treats it as a product and reports "
                       "\"Either offers, review, or aggregateRating should be specified\" (Product snippets). "
                       "Use `MedicalEntity` or `Thing` instead")

    def check_jsonld(self, page):
        f, p = page.rel, page.p
        nodes = []
        for text, line in p.jsonld:
            try:
                data = json.loads(text)
            except ValueError as e:
                self.r.add(ERROR, f, line, f"JSON-LD is not valid JSON ({e})")
                continue
            stack = [data]
            while stack:
                x = stack.pop()
                if isinstance(x, list):
                    stack.extend(x)
                elif isinstance(x, dict):
                    nodes.append(x)
                    self.check_product_type(f, line, x)
                    for v in x.values():
                        if isinstance(v, (list, dict)):
                            stack.append(v)
        if not page.is_article:
            return
        if not p.jsonld:
            self.r.add(ERROR, f, None, "Article has no JSON-LD structured data")
            return
        canon, _ = p.link_rel("canonical")

        def types(n):
            t = n.get("@type")
            return t if isinstance(t, list) else [t]

        main = [n for n in nodes if any(t in ("Article", "MedicalWebPage", "BlogPosting", "NewsArticle", "WebPage") for t in types(n)) and ("headline" in n or "name" in n)]
        if not main:
            self.r.add(WARN, f, None, "JSON-LD has no Article/MedicalWebPage node")
        else:
            n = main[0]
            for key in ("url", "mainEntityOfPage"):
                v = n.get(key)
                if isinstance(v, dict):
                    v = v.get("@id")
                if v and canon and v != canon:
                    self.r.add(ERROR, f, None, f"JSON-LD `{key}` is `{v}`; canonical is `{canon}`")
            headline = norm_text(n.get("headline") or n.get("name") or "")
            if page.h1 and headline and headline != page.h1:
                self.r.add(WARN, f, None, f"JSON-LD headline differs from the H1 (\"{headline}\" vs \"{page.h1}\")")
            pub = (n.get("datePublished") or "")[:10]
            d, dl = page.article_date()
            if pub and d and pub != d:
                self.r.add(WARN, f, dl, f"Date on the page ({d}) differs from JSON-LD datePublished ({pub})")
        crumbs = [n for n in nodes if "BreadcrumbList" in types(n)]
        if not crumbs:
            self.r.add(WARN, f, None, "No BreadcrumbList in JSON-LD")
        else:
            items = crumbs[0].get("itemListElement") or []
            if items and page.h1 and norm_text(items[-1].get("name", "")) != page.h1:
                self.r.add(WARN, f, None, "Last breadcrumb name differs from the H1")

    def check_article(self, page):
        f, p = page.rel, page.p
        og_title, ogl = p.meta("og:title")
        if og_title and page.h1 and norm_text(og_title) != page.h1:
            self.r.add(WARN, f, ogl, f"`og:title` differs from the H1 (\"{norm_text(og_title)}\" vs \"{page.h1}\")")
        tw_title, twl = p.meta("twitter:title")
        if tw_title and og_title and norm_text(tw_title) != norm_text(og_title):
            self.r.add(WARN, f, twl, "`twitter:title` differs from `og:title`")
        d, dl = page.article_date()
        pt, ptl = p.meta("article:published_time")
        if d and pt and pt[:10] != d:
            self.r.add(WARN, f, ptl, f"`article:published_time` ({pt[:10]}) differs from the date on the page ({d})")
        if d and d > self.today.isoformat():
            self.r.add(WARN, f, dl, f"Article date {d} is in the future")
        if not any(urllib.parse.urlsplit(a["href"] or "").path.rstrip("/") == "/appointments" for a in p.anchors):
            self.r.add(WARN, f, None, "No booking link to `/appointments` in the article (CTA)")
        if re.search(r"[A-Z_]", os.path.basename(f)) or " " in f:
            self.r.add(ERROR, f, None, "File name should be lowercase with hyphens (Netlify lowercases URLs)")

    def check_links_in_page(self, page, related=()):
        p = page.p
        for a in p.anchors:
            href = a["href"]
            if href is None:
                continue
            low = href.lower().strip()
            if low.startswith("tel:"):
                num = re.sub(r"[^\d+]", "", href[4:])
                if num not in {re.sub(r"[^\d+]", "", n) for n in CLINIC_TEL}:
                    self.r.add(WARN, page.rel, a["line"],
                               f"`{href}` is not the clinic's number; outside numbers should not be `tel:` links (GA4 `phone_click` tracks calls to the clinic)", related)
                continue
            kind, info = self.check_link(page, href, a["line"], "link", related)
            if kind == "ok" and page.url_path not in PATIENT_ONLY_PAGES:
                target = page_url_path(info)
                if target in PATIENT_ONLY_PAGES:
                    self.r.add(WARN, page.rel, a["line"],
                               f"Link to `{target}` (a page for current patients only; public pages should not link to it)", related)
        for attrs, line, tag in p.imgs:
            srcs = []
            if attrs.get("src"):
                srcs.append(attrs["src"])
            for key in ("srcset", "data-srcset"):
                if attrs.get(key):
                    srcs += [s.strip().split()[0] for s in attrs[key].split(",") if s.strip()]
            for s in srcs:
                self.check_link(page, s, line, "image", related)
            if tag == "img" and "alt" not in attrs:
                self.r.add(WARN, page.rel, line, "`<img>` without `alt`", related)
        for attrs, line in p.links:
            rels = attrs.get("rel", "").split()
            if set(rels) & {"stylesheet", "preload", "icon", "apple-touch-icon", "manifest"} and attrs.get("href"):
                self.check_link(page, attrs["href"], line, "asset", related)
            if attrs.get("imagesrcset"):
                for s in attrs["imagesrcset"].split(","):
                    if s.strip():
                        self.check_link(page, s.strip().split()[0], line, "asset", related)
        for src, line in p.scripts:
            self.check_link(page, src, line, "script", related)

    # -- site-wide structures
    def load_sitemap(self):
        path = os.path.join(self.root, "sitemap.xml")
        entries = []
        if not os.path.exists(path):
            self.r.add(ERROR, "sitemap.xml", None, "sitemap.xml is missing")
            return entries
        with open(path, encoding="utf-8") as fh:
            raw = fh.read()
        try:
            tree = ET.fromstring(raw.encode("utf-8"))
        except ET.ParseError as e:
            self.r.add(ERROR, "sitemap.xml", getattr(e, "position", (None,))[0], f"sitemap.xml is not valid XML ({e})")
            return entries
        ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
        lines = raw.split("\n")
        for url in tree.findall("s:url", ns):
            loc = (url.findtext("s:loc", default="", namespaces=ns) or "").strip()
            lastmod = (url.findtext("s:lastmod", default="", namespaces=ns) or "").strip()
            ln = next((i + 1 for i, l in enumerate(lines) if f"<loc>{loc}</loc>" in l), None)
            entries.append((loc, lastmod, ln))
        return entries

    def check_sitemap(self, entries, new_articles):
        locs = {}
        for loc, lastmod, ln in entries:
            if loc in locs:
                self.r.add(ERROR, "sitemap.xml", ln, f"Duplicate entry `{loc}`")
            locs[loc] = (lastmod, ln)
            u = urllib.parse.urlsplit(loc)
            if u.scheme != "https" or u.netloc != "toriihealth.org":
                self.r.add(ERROR, "sitemap.xml", ln, f"`{loc}` should start with `https://toriihealth.org`")
            if loc != loc.lower() or re.search(r"\.html?$", u.path) or (u.path.endswith("/") and u.path != "/"):
                self.r.add(ERROR, "sitemap.xml", ln, f"`{loc}` should be lowercase, extensionless, without a trailing slash")
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", lastmod or ""):
                self.r.add(ERROR, "sitemap.xml", ln, f"`{loc}`: lastmod `{lastmod}` is not YYYY-MM-DD")
            elif lastmod > (self.today + datetime.timedelta(days=1)).isoformat():
                self.r.add(WARN, "sitemap.xml", ln, f"`{loc}`: lastmod {lastmod} is in the future")
            kind, info = self.resolve(u.path or "/", "sitemap.xml")
            if kind == "redirect":
                self.r.add(ERROR, "sitemap.xml", ln, f"`{loc}` redirects ({info[1]}) to `{info[0]}`; list the final URL only")
            elif kind in ("broken", "blocked", "case"):
                self.r.add(ERROR, "sitemap.xml", ln, f"`{loc}` does not match any page file")
        # every public page should be listed
        for rel in self.public_pages():
            pg = self.pages[rel]
            if SITE + pg.url_path.lower() not in locs and pg.url_path != "/404":
                self.r.add(ERROR if rel in new_articles else WARN, rel, None,
                           f"Not in sitemap.xml (`{SITE + pg.url_path.lower()}`)", {"sitemap.xml"})
        # new articles: lastmod should not be older than the article date
        for rel in new_articles:
            pg = self.pages.get(rel)
            if not pg:
                continue
            d, _ = pg.article_date()
            entry = locs.get(SITE + pg.url_path.lower())
            if d and entry and entry[0] and entry[0] < d:
                self.r.add(WARN, "sitemap.xml", entry[1], f"lastmod {entry[0]} of the new article is older than its date ({d})", {rel})
        # /education lastmod >= newest article
        dates = [pg.article_date()[0] for pg in self.articles().values() if pg.article_date()[0]]
        edu = locs.get(SITE + "/education")
        if dates and edu and edu[0] and edu[0] < max(dates):
            self.r.add(WARN, "sitemap.xml", edu[1], f"`/education` lastmod ({edu[0]}) is older than the newest article ({max(dates)})")
        return locs

    def check_education_list(self, new_articles):
        page = self.pages.get("education.html")
        if not page:
            return
        cards = page.p.cards
        seen = {}
        listed = set()
        prev_date = None
        for c in cards:
            href, ln = c["href"], c["line"]
            kind, info = self.check_link(page, href, ln, "card link")
            if href in seen:
                self.r.add(WARN, "education.html", ln, f"Duplicate card for `{href}` (also line {seen[href]})")
            seen[href] = ln
            if kind == "ok":
                listed.add(info)
                target = self.pages.get(info)
                if target and target.is_article:
                    d, _ = target.article_date()
                    rel_set = {info}
                    if c["date"] and d and c["date"][:10] != d:
                        self.r.add(WARN, "education.html", ln, f"Card date {c['date'][:10]} differs from the article date {d} (`{info}`)", rel_set)
                    if c["title"] and target.h1 and c["title"] != target.h1:
                        self.r.add(WARN, "education.html", ln, f"Card title differs from the article H1: \"{c['title']}\" vs \"{target.h1}\"", rel_set)
            d = (c["date"] or "")[:10]
            if d and prev_date and d > prev_date:
                self.r.add(WARN, "education.html", ln, f"Cards are not newest-first: {d} comes after {prev_date}")
            if d:
                prev_date = d
        for rel in self.public_pages():
            if rel.startswith("education/") and rel not in listed:
                self.r.add(ERROR if rel in new_articles else WARN, rel, None, "No card for this article in education.html", {"education.html"})

    def check_pagination(self, new_articles):
        arts = self.articles()
        links = {}
        for rel, pg in arts.items():
            prev = nxt = back = None
            for a in pg.p.anchors:
                if not a["pagination"]:
                    continue
                kind, info = self.resolve(a["href"], rel)
                label = (a.get("label") or "").lower()
                if kind == "redirect":
                    self.r.add(ERROR, rel, a["line"], f"{a.get('label') or 'Pagination'} link `{a['href']}` points to a redirected URL ({info[1]} → `{info[0]}`)")
                    continue
                if kind != "ok":
                    self.r.add(ERROR, rel, a["line"], f"{a.get('label') or 'Pagination'} link `{a['href']}` is broken")
                    continue
                if info == "education.html":
                    back = a
                elif label.startswith("prev"):
                    prev = (info, a)
                elif label.startswith("next"):
                    nxt = (info, a)
                else:
                    self.r.add(WARN, rel, a["line"], f"Pagination link with an unexpected label `{a.get('label')}`")
                    continue
                target = self.pages.get(info)
                if target is not None and info != "education.html" and target.h1:
                    text = a["text"]
                    if a.get("label") and text.lower().startswith(a["label"].lower()):
                        text = text[len(a["label"]):].strip()
                    if text and text != target.h1:
                        self.r.add(WARN, rel, a["line"], f"{a['label']} link text \"{text}\" differs from the target's H1 \"{target.h1}\"")
            links[rel] = (prev, nxt, back)
            if not prev and not nxt and not back:
                self.r.add(ERROR if rel in new_articles else WARN, rel, None, "Article has no Previous/Next links")
        # reciprocity
        for rel, (prev, nxt, back) in links.items():
            if nxt:
                t = nxt[0]
                if t in links:
                    tprev = links[t][0]
                    if not tprev or tprev[0] != rel:
                        self.r.add(ERROR, t, tprev[1]["line"] if tprev else None,
                                   f"Previous link should point back to `{page_url_path(rel)}` (that article's Next points here)", {rel})
            if prev:
                t = prev[0]
                if t in links:
                    tnext = links[t][1]
                    if not tnext or tnext[0] != rel:
                        got = f"`{page_url_path(tnext[0])}`" if tnext else ("Back to Education" if links[t][2] else "nothing")
                        self.r.add(ERROR, t, (tnext[1]["line"] if tnext else (links[t][2]["line"] if links[t][2] else None)),
                                   f"Next link should be `{page_url_path(rel)}` (that article's Previous points here), but it is {got}", {rel})
        tails = [rel for rel, (prev, nxt, back) in links.items() if back and not nxt]
        if len(tails) > 1:
            tails.sort()
            self.r.add(WARN, tails[0], links[tails[0]][2]["line"],
                       f"{len(tails)} articles end the chain with \"Back to Education\": {', '.join('`' + page_url_path(t) + '`' for t in tails)}",
                       set(tails[1:]))
        dated = sorted(((pg.article_date()[0] or "", rel) for rel, pg in arts.items()), reverse=True)
        if dated and tails and dated[0][1] not in tails:
            newest = dated[0][1]
            if not any(arts[newest].article_date()[0] == arts[t].article_date()[0] for t in tails):
                self.r.add(WARN, newest, None, "Newest article is not at the end of the Previous/Next chain", set(tails))
        # every new article must be reachable
        for rel in new_articles:
            if rel in links and not any(v[1] and v[1][0] == rel for v in links.values()) and not any(v[0] and v[0][0] == rel for v in links.values()):
                self.r.add(ERROR, rel, None, "No other article links to this one with Previous/Next")

    # -- external links
    def check_external(self, files):
        urls = {}
        for u, refs in self.external_links.items():
            refs = [r for r in refs if r[0] in files]
            if refs:
                urls[u] = refs
        items = list(urls.items())[:EXT_LINK_LIMIT]
        if len(urls) > EXT_LINK_LIMIT:
            self.r.unverified_external.append((f"(only the first {EXT_LINK_LIMIT} of {len(urls)} external links were checked)", "", []))

        def fetch(url):
            headers = {"User-Agent": "Mozilla/5.0 (compatible; toriihealth-site-check/1.0; +https://toriihealth.org)",
                       "Accept": "text/html,application/pdf,*/*;q=0.8"}
            for method in ("HEAD", "GET"):
                try:
                    req = urllib.request.Request(url, headers=headers, method=method)
                    with urllib.request.urlopen(req, timeout=15) as resp:
                        return resp.status, None
                except urllib.error.HTTPError as e:
                    if method == "HEAD" and e.code in (403, 405, 400, 429, 500, 501, 503):
                        continue
                    return e.code, None
                except Exception as e:  # network errors, TLS, timeouts
                    if method == "HEAD":
                        continue
                    return None, type(e).__name__ + (f": {e.reason}" if hasattr(e, "reason") else "")
            return None, "no response"

        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            results = dict(zip([u for u, _ in items], ex.map(lambda it: fetch(it[0]), items)))
        for url, refs in items:
            status, err = results[url]
            if status in (404, 410):
                for f, line in refs:
                    self.r.add(ERROR, f, line, f"External link returns {status}: {url}")
            elif status is None or status >= 400:
                self.r.unverified_external.append((url, f"HTTP {status}" if status else err, refs))
            else:
                self.r.ok_external += 1

    # -- run
    def run(self, external=False):
        changed_files = set(self.changed)
        added = {p for p, s in self.changed.items() if s == "added"}
        new_articles = {p for p in added if p in self.pages and self.pages[p].is_article}
        if self.all_mode:
            targets = [rel for rel in self.pages if not self.is_redirected_page(rel)]
        else:
            targets = [p for p in self.changed if p in self.pages and self.changed[p] != "removed"]
        partials = [p for p in self.changed if p.startswith("partials/") and p.endswith(".html")]

        for rel in targets:
            pg = self.pages[rel]
            if self.is_redirected_page(rel):
                continue
            if pg.new_style or rel == "education.html":
                self.check_malformed_tags(pg)
                self.check_page_seo(pg)
                self.check_links_in_page(pg)
                if pg.is_article:
                    self.check_article(pg)
            else:
                # Saved Squarespace page: only the essentials (the file is huge and full of Squarespace markup)
                canon, cl = pg.p.link_rel("canonical")
                if canon and canon != pg.canonical_expected:
                    self.r.add(ERROR, rel, cl, f"Canonical is `{canon}`; expected `{pg.canonical_expected}`")
                for a in pg.p.anchors:
                    href = a["href"] or ""
                    path = urllib.parse.urlsplit(href).path
                    host = urllib.parse.urlsplit(href).netloc.lower()
                    if (host in SITE_HOSTS or href.startswith("/")) and (path.startswith("/education") or path in ("/", "/appointments", "/billing", "/team", "/faq")):
                        self.check_link(pg, href, a["line"], "link")
        for rel in partials:
            # partial snippets: links only
            class _P:  # minimal page-like wrapper
                pass
            text = open(os.path.join(self.root, rel), encoding="utf-8", errors="replace").read()
            pp = PageParser()
            pp.feed(text)
            wrapper = _P()
            wrapper.rel, wrapper.p, wrapper.url_path, wrapper.text, wrapper.new_style = rel, pp, "/partials", text, True
            self.check_malformed_tags(wrapper)
            for a in pp.anchors:
                if a["href"] and not a["href"].lower().startswith("tel:"):
                    self.check_link(wrapper, a["href"], a["line"], "link")

        entries = self.load_sitemap()
        self.check_sitemap(entries, new_articles)
        self.check_education_list(new_articles)
        self.check_pagination(new_articles)

        if external:
            self.check_external(set(targets) | set(partials))

        # summary rows for new articles
        locs = {loc: lm for loc, lm, _ in entries}
        edu = self.pages.get("education.html")
        card_hrefs = set()
        if edu:
            for c in edu.p.cards:
                k, info = self.resolve(c["href"], "education.html")
                if k == "ok":
                    card_hrefs.add(info)
        for rel in sorted(new_articles):
            pg = self.pages[rel]
            t = TITLE_SUFFIX_RE.sub("", norm_text(pg.p.title or ""))
            desc = norm_text(pg.p.meta("description")[0] or "")
            canon = pg.p.link_rel("canonical")[0] or "—"
            og = pg.p.meta("og:image")[0] or ""
            og_ok = bool(og) and is_file_exact(self.root, urllib.parse.unquote(urllib.parse.urlsplit(og).path).lstrip("/"))
            in_sitemap = SITE + pg.url_path.lower() in locs
            self.r.new_articles.append({
                "file": rel, "h1": pg.h1 or "—", "title": t, "title_len": len(t), "desc_len": len(desc),
                "canonical": canon, "og": "✅" if og_ok else "❌", "sitemap": "✅" if in_sitemap else "❌",
                "card": "✅" if rel in card_hrefs else "❌",
            })
        return changed_files, new_articles


# ----------------------------------------------------------------------------
# Report
# ----------------------------------------------------------------------------

def issue_key(level, file, msg):
    return "|".join((level, file, re.sub(r"line \d+", "line N", msg)))


def render(checker, changed_files, new_articles, external, baseline=None):
    r = checker.r
    in_pr, elsewhere = [], []
    scope = set(changed_files)
    for i in r.issues:
        pre_existing = baseline is not None and issue_key(i.level, i.file, i.msg) in baseline
        if not pre_existing and (checker.all_mode or i.file in scope or (i.related & scope)):
            in_pr.append(i)
        else:
            elsewhere.append(i)
    errors = [i for i in in_pr if i.level == ERROR]
    warns = [i for i in in_pr if i.level == WARN]
    out = []
    out.append("## Automated site checks")
    scope_txt = "the whole site" if checker.all_mode else f"{len(changed_files)} changed file(s), {len(new_articles)} new article(s)"
    out.append(f"Checked {scope_txt}: SEO tags, sitemap.xml, the Education list, Previous/Next links, internal links and files, JSON-LD and broken HTML tags"
               + (", and external links in the changed pages." if external else "."))
    out.append("")
    if not errors and not warns:
        out.append("**✅ No problems found" + (" on the site.**" if checker.all_mode else " in this pull request.**"))
    else:
        where = "on the site" if checker.all_mode else "in this pull request"
        out.append(f"**{'❌' if errors else '⚠️'} {len(errors)} error(s), {len(warns)} warning(s) {where}.**")
    out.append("")
    if errors:
        out.append(f"### ❌ Errors ({len(errors)})")
        out += [f"- {i.where()} {i.msg}" for i in errors]
        out.append("")
    if warns:
        out.append(f"### ⚠️ Warnings ({len(warns)})")
        out += [f"- {i.where()} {i.msg}" for i in warns]
        out.append("")
    if r.new_articles:
        out.append("### New articles")
        out.append("| File | Title tag (chars) | Description | OG image | sitemap | Education card |")
        out.append("|---|---|---|---|---|---|")
        for a in r.new_articles:
            out.append(f"| `{a['file']}` | {a['title']} ({a['title_len']}) | {a['desc_len']} chars | {a['og']} | {a['sitemap']} | {a['card']} |")
        out.append("")
    if external:
        out.append(f"External links: {r.ok_external} OK" + (f", {len(r.unverified_external)} could not be verified automatically (the site may block bots; open them by hand if they matter):" if r.unverified_external else "."))
        for url, why, refs in r.unverified_external:
            where = ", ".join(f"`{f}:{l}`" for f, l in refs[:3])
            out.append(f"- {url} — {why}" + (f" ({where})" if where else ""))
        out.append("")
    if elsewhere:
        out.append("<details><summary>Problems that were already there before this pull request, or are in files it does not change "
                   f"({len(elsewhere)})</summary>")
        out.append("")
        out += [f"- {'❌' if i.level == ERROR else '⚠️'} {i.where()} {i.msg}" for i in elsewhere]
        out.append("")
        out.append("</details>")
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=".")
    ap.add_argument("--changed", help="TSV of 'status<TAB>path' lines for the files in the pull request")
    ap.add_argument("--all", action="store_true", help="check every page")
    ap.add_argument("--external", action="store_true", help="also request external links in the checked pages")
    ap.add_argument("--out", help="write the Markdown report here (default: stdout)")
    ap.add_argument("--today", help="YYYY-MM-DD (default: today in Japan)")
    ap.add_argument("--json-out", help="also write every issue as JSON (use the base branch's file as --baseline)")
    ap.add_argument("--baseline", help="JSON from a --json-out run on the base branch: issues found there count as pre-existing")
    args = ap.parse_args()

    root = os.path.abspath(args.root)
    today = (datetime.date.fromisoformat(args.today) if args.today
             else (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).date())
    changed = {}
    if args.changed:
        with open(args.changed, encoding="utf-8") as f:
            for line in f:
                line = line.rstrip("\n")
                if not line.strip():
                    continue
                status, _, path = line.partition("\t")
                changed[path.strip()] = status.strip()
    if not args.all and not changed:
        print("Nothing to check: pass --changed FILE or --all", file=sys.stderr)
    checker = Checker(root, changed, args.all, today)
    changed_files, new_articles = checker.run(external=args.external)
    baseline = None
    if args.baseline:
        try:
            with open(args.baseline, encoding="utf-8") as f:
                baseline = {issue_key(i["level"], i["file"], i["msg"]) for i in json.load(f)}
        except (OSError, ValueError) as e:
            print(f"site_check: baseline not used ({e})", file=sys.stderr)
    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as f:
            json.dump([{"level": i.level, "file": i.file, "line": i.line, "msg": i.msg} for i in checker.r.issues], f, ensure_ascii=False, indent=1)
    report = render(checker, changed_files, new_articles, args.external, baseline)
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(report)
    else:
        sys.stdout.write(report)
    errs = sum(1 for i in checker.r.issues if i.level == ERROR)
    print(f"site_check: {len(checker.r.issues)} issue(s), {errs} error(s) in total", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
