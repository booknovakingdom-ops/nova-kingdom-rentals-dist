"""Shared helpers for Nova Kingdom Rentals SEO automation (stdlib only).

Used by build_sitemap.py, validate_site.py, content_report.py, indexnow.py,
live_check.py and weekly_report.py. Everything works on the *built* site files in
the repository (the same files Hostinger serves), so what we check is what ships.
"""
from __future__ import annotations

import datetime as _dt
import hashlib
import json
import os
import re
from html import unescape
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_URL = "https://novakingdomrentals.com"
STATE_DIR = ROOT / "scripts" / "seo" / "state"
PAGE_STATE = STATE_DIR / "page-state.json"
BUILD_MARKER = ROOT / "nk-build.json"          # deployment marker served at /nk-build.json
INDEXNOW_CONFIG = ROOT / "scripts" / "seo" / "indexnow.json"

# Top-level folders that never contain public pages.
NON_PAGE_DIRS = {
    ".git", ".github", "assets", "images", "videos", "data", "scripts", "node_modules",
    "cloudflare-worker", "google-apps-script", "agents", "api", "reports",
    "prototype-inflatables",
}
FP_META_RE = re.compile(r'\s*<meta name="nk-fp" content="[0-9a-f]+"\s*/?>')


def today() -> str:
    """UTC date used for lastmod (override with NK_TODAY=YYYY-MM-DD for tests)."""
    return os.environ.get("NK_TODAY") or _dt.datetime.now(_dt.timezone.utc).date().isoformat()


def url_for(path: str) -> str:
    return BASE_URL + ("/" if path == "/" else path)


def path_for_file(root: Path, file: Path) -> str:
    rel = file.relative_to(root).parent.as_posix()
    return "/" if rel == "." else "/" + rel


def file_for_path(root: Path, path: str) -> Path:
    return root / "index.html" if path == "/" else root / path.strip("/") / "index.html"


def discover_html(root: Path = ROOT) -> list[Path]:
    """Every candidate page file: /index.html and */index.html outside non-page dirs."""
    out = [root / "index.html"] if (root / "index.html").exists() else []
    for f in root.rglob("index.html"):
        rel = f.relative_to(root).parts
        if len(rel) == 1 or rel[0] in NON_PAGE_DIRS or rel[0].startswith("."):
            continue
        out.append(f)
    return sorted(set(out))


class _Collector(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._in_title = False
        self.meta: dict[str, str] = {}
        self.canonical = ""
        self.h1: list[str] = []
        self._h1 = False
        self.links: list[str] = []
        self.imgs: list[tuple[str, str | None]] = []
        self.jsonld: list[str] = []
        self._ld = False
        self._skip = 0
        self._noscript = 0
        self.text: list[str] = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self._in_title = True
        elif tag == "meta":
            key = (a.get("name") or a.get("property") or "").lower()
            if key:
                self.meta[key] = a.get("content") or ""
        elif tag == "link" and (a.get("rel") or "").lower() == "canonical":
            self.canonical = a.get("href") or ""
        elif tag == "h1":
            self._h1 = True
            self.h1.append("")
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])
        elif tag == "img" and not self._noscript:  # skip tracking pixels in <noscript>
            self.imgs.append((a.get("src") or "", a.get("alt")))
        elif tag == "script":
            if (a.get("type") or "") == "application/ld+json":
                self._ld = True
                self.jsonld.append("")
            else:
                self._skip += 1
        elif tag in ("style", "noscript"):
            self._skip += 1
            if tag == "noscript":
                self._noscript += 1

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "h1":
            self._h1 = False
        elif tag == "script":
            if self._ld:
                self._ld = False
            elif self._skip:
                self._skip -= 1
        elif tag in ("style", "noscript") and self._skip:
            self._skip -= 1
            if tag == "noscript" and self._noscript:
                self._noscript -= 1

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._ld:
            self.jsonld[-1] += data
            return
        if self._h1:
            self.h1[-1] += data
        if not self._skip and data.strip():
            self.text.append(data.strip())


def parse_page(html: str) -> dict:
    c = _Collector()
    try:
        c.feed(html)
    except Exception:  # malformed HTML still yields what was collected
        pass
    robots = (c.meta.get("robots", "") + " " + c.meta.get("googlebot", "")).lower()
    return {
        "title": " ".join(c.title.split()),
        "description": c.meta.get("description", ""),
        "canonical": c.canonical,
        "robots": robots.strip(),
        "noindex": "noindex" in robots,
        "og_image": c.meta.get("og:image", ""),
        "fp_meta": c.meta.get("nk-fp", ""),
        "h1": [" ".join(h.split()) for h in c.h1],
        "links": c.links,
        "imgs": c.imgs,
        "jsonld": c.jsonld,
        "text": " ".join(c.text),
    }


def fingerprint(html: str) -> str:
    """Hash of the *meaningful* page content only.

    Ignores the nk-fp stamp itself, shared template scripts/styles and ?v= cache-busting
    versions, so a deployment or a site-wide script tweak does not change every page's
    fingerprint. Changes to title, description, canonical, robots, social image,
    structured data, visible text, links or images do.
    """
    p = parse_page(FP_META_RE.sub("", html))
    ld = []
    for block in p["jsonld"]:
        try:
            ld.append(json.dumps(json.loads(block), sort_keys=True, ensure_ascii=False))
        except Exception:
            ld.append(" ".join(block.split()))
    parts = [
        p["title"], p["description"], p["canonical"], p["robots"], p["og_image"],
        "|".join(ld), p["text"],
        "|".join(re.sub(r"\?v=[^\"'&]*", "", l) for l in p["links"]),
        "|".join(s for s, _ in p["imgs"]),
    ]
    return hashlib.sha256("\n".join(parts).encode("utf-8")).hexdigest()[:16]


def stamp(html: str, fp: str) -> str:
    """Insert or update <meta name="nk-fp"> (used to verify a page is live after deploy)."""
    tag = f'<meta name="nk-fp" content="{fp}" />'
    if FP_META_RE.search(html):
        return FP_META_RE.sub("\n    " + tag, html, count=1)
    return re.sub(r"(<head[^>]*>)", r"\1\n    " + tag, html, count=1)


def redirect_rules(root: Path = ROOT) -> dict[str, str]:
    """301/302 rules from .htaccess: source path -> target path (only simple literal rules)."""
    rules: dict[str, str] = {}
    ht = root / ".htaccess"
    if not ht.exists():
        return rules
    for line in ht.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        m = re.match(r"RewriteRule\s+\^([A-Za-z0-9_./()|-]+?)/\?\$\s+(\S+)\s+\[[^\]]*R=30[12]", line)
        if m and "(" not in m.group(1):
            rules["/" + m.group(1)] = m.group(2) if m.group(2).startswith(("/", "http")) else "/" + m.group(2)
            continue
        m = re.match(r"Redirect(?:Permanent|\s+30[12])\s+(\S+)\s+(\S+)", line)
        if m:
            rules[m.group(1).rstrip("/") or "/"] = m.group(2)
    return rules


def load_json(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def scan_pages(root: Path = ROOT) -> dict[str, dict]:
    """path -> {file, html, parsed, fp, indexable, reason} for every candidate page file."""
    redirects = redirect_rules(root)
    pages: dict[str, dict] = {}
    for f in discover_html(root):
        path = path_for_file(root, f)
        html = f.read_text(encoding="utf-8", errors="replace")
        p = parse_page(html)
        url = url_for(path)
        reason = ""
        if p["noindex"]:
            reason = "noindex"
        elif path in redirects:
            reason = "redirected"
        elif not p["canonical"]:
            reason = "no-canonical"
        elif p["canonical"].rstrip("/") != url.rstrip("/"):
            reason = "canonical-elsewhere"
        pages[path] = {"file": f, "html": html, "parsed": p, "fp": fingerprint(html),
                       "url": url, "indexable": not reason, "reason": reason}
    return pages


def html_text(s: str) -> str:
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", s)).split())
