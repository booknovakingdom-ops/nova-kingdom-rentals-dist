#!/usr/bin/env python3
"""Build sitemap.xml from the built site and stamp every indexable page with its
content fingerprint.

* Discovers every page file (index.html) and keeps only indexable ones:
  self-canonical, no noindex, not a .htaccess redirect source.
* Non-page resources (data, scripts, images, llms.txt, verification files…) are never listed.
* lastmod changes ONLY when a page's meaningful content fingerprint changes; unchanged
  pages keep their date. New pages get today's date. Deleted pages drop out.
* Writes scripts/seo/state/page-state.json (url -> fp, lastmod) and /nk-build.json, the
  deployment marker the IndexNow workflow polls to know the new version is live.
* Keeps the Sitemap: line in robots.txt. Validates the XML it writes.

Usage:
  python3 scripts/seo/build_sitemap.py           # write
  python3 scripts/seo/build_sitemap.py --check   # CI: fail if anything is out of date
"""
from __future__ import annotations

import argparse
import hashlib
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nkseo  # noqa: E402

NS = "http://www.sitemaps.org/schemas/sitemap/0.9"


def _old_sitemap(root: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    try:
        tree = ET.parse(root / "sitemap.xml")
    except Exception:
        return out
    for u in tree.getroot().findall(f"{{{NS}}}url"):
        loc = (u.findtext(f"{{{NS}}}loc") or "").strip()
        if loc:
            out[loc] = {k: (u.findtext(f"{{{NS}}}{k}") or "").strip() for k in ("lastmod", "changefreq", "priority")}
    return out


def _defaults(path: str) -> tuple[str, str]:
    if path == "/":
        return "weekly", "1.0"
    if path.startswith("/rentals") or path in ("/all-rentals", "/packages", "/contact"):
        return "weekly", "0.8"
    if path.endswith(("-ns", "-nb", "-pei")):
        return "monthly", "0.6"
    return "monthly", "0.7"


def build(root: Path = nkseo.ROOT, write: bool = True) -> dict:
    """Returns a summary; raises SystemExit on problems. Pure function of the files on disk
    plus the previous page-state.json (so reruns are idempotent)."""
    pages = nkseo.scan_pages(root)
    state_file = root / "scripts" / "seo" / "state" / "page-state.json"
    prev = nkseo.load_json(state_file, {})
    old = _old_sitemap(root)
    day = nkseo.today()

    state: dict[str, dict] = {}
    changed_files: list[Path] = []
    added, updated, removed = [], [], []
    for path, pg in sorted(pages.items()):
        if not pg["indexable"]:
            continue
        url, fp = pg["url"], pg["fp"]
        before = prev.get(url)
        if before is None:
            # first time we see it: keep a known date from the old sitemap, else today
            lastmod = old.get(url, {}).get("lastmod") or day
            if url not in old:
                added.append(url)
        elif before.get("fp") != fp:
            lastmod = day
            updated.append(url)
        else:
            lastmod = before.get("lastmod") or day
        state[url] = {"fp": fp, "lastmod": lastmod}
        stamped = nkseo.stamp(pg["html"], fp)
        if stamped != pg["html"]:
            changed_files.append(pg["file"])
            if write:
                pg["file"].write_text(stamped, encoding="utf-8")
    removed = sorted(set(prev) - set(state))

    # sitemap
    lines = ['<?xml version="1.0" encoding="UTF-8"?>', f'<urlset xmlns="{NS}">']
    def order(u: str):
        p = u[len(nkseo.BASE_URL):] or "/"
        return (0 if p == "/" else 1 if not p.endswith(("-ns", "-nb", "-pei")) else 2, p)
    for url in sorted(state, key=order):
        p = url[len(nkseo.BASE_URL):] or "/"
        cf, pr = _defaults(p)
        cf = old.get(url, {}).get("changefreq") or cf
        pr = old.get(url, {}).get("priority") or pr
        lines.append(f"  <url>\n    <loc>{url}</loc>\n    <lastmod>{state[url]['lastmod']}</lastmod>\n"
                     f"    <changefreq>{cf}</changefreq>\n    <priority>{pr}</priority>\n  </url>")
    lines.append("</urlset>")
    xml = "\n".join(lines) + "\n"
    ET.fromstring(xml.encode("utf-8"))  # validate
    locs = [l for l in xml.split("<loc>")[1:]]
    if len(locs) != len(set(locs)):
        raise SystemExit("Duplicate URLs in generated sitemap")

    site_fp = hashlib.sha256("\n".join(f"{u} {state[u]['fp']}" for u in sorted(state)).encode()).hexdigest()[:20]
    marker = '{"build": "%s", "pages": %d}\n' % (site_fp, len(state))

    robots = root / "robots.txt"
    rtxt = robots.read_text(encoding="utf-8") if robots.exists() else "User-agent: *\nAllow: /\n"
    sm_line = f"Sitemap: {nkseo.BASE_URL}/sitemap.xml"
    new_robots = rtxt if sm_line in rtxt else rtxt.rstrip("\n") + f"\n\n{sm_line}\n"

    out_of_date = []
    if (root / "sitemap.xml").read_text(encoding="utf-8") != xml if (root / "sitemap.xml").exists() else True:
        out_of_date.append("sitemap.xml")
    if nkseo.load_json(state_file, None) != state:
        out_of_date.append("scripts/seo/state/page-state.json")
    if not (root / "nk-build.json").exists() or (root / "nk-build.json").read_text() != marker:
        out_of_date.append("nk-build.json")
    if new_robots != rtxt:
        out_of_date.append("robots.txt")
    if changed_files:
        out_of_date.append(f"{len(changed_files)} page fingerprint stamp(s)")

    if write:
        (root / "sitemap.xml").write_text(xml, encoding="utf-8")
        nkseo.write_json(state_file, state)
        (root / "nk-build.json").write_text(marker, encoding="utf-8")
        if new_robots != rtxt:
            robots.write_text(new_robots, encoding="utf-8")

    return {"urls": len(state), "added": added, "updated": updated, "removed": removed,
            "excluded": {p: pg["reason"] for p, pg in pages.items() if not pg["indexable"]},
            "build": site_fp, "out_of_date": out_of_date}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="do not write; exit 1 if out of date")
    args = ap.parse_args()
    r = build(write=not args.check)
    print(f"sitemap: {r['urls']} indexable URLs (build {r['build']}); "
          f"new {len(r['added'])}, updated {len(r['updated'])}, removed {len(r['removed'])}, "
          f"excluded {len(r['excluded'])}")
    if args.check and r["out_of_date"]:
        print("OUT OF DATE: " + ", ".join(r["out_of_date"]) +
              "\nRun: python3 scripts/generate_static_route_html.py (it rebuilds the sitemap).")
        sys.exit(1)


if __name__ == "__main__":
    main()
