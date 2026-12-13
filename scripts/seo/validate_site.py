#!/usr/bin/env python3
"""Technical SEO validation of the built site (run before every deploy and in CI).

Critical issues (exit 1) block a release:
  sitemap invalid / out of date / listing non-indexable pages, robots.txt blocking the
  site or missing the sitemap, a real product or SEO page that is not indexable
  (accidental noindex, wrong canonical), soft-404 text on an indexable page, missing
  <title>, invalid JSON-LD, duplicate canonicals, missing page-data JSON, missing
  product pages or images, redirect loops / broken redirect targets, missing app scripts.
Warnings are reported but never block: missing descriptions, duplicate titles or
descriptions, missing structured data or social image, broken internal links,
images without alt text, pages that are indexable but missing from the sitemap.

Usage: python3 scripts/seo/validate_site.py [--json out.json] [--md out.md]
       [--baseline previous-page-state.json] [--quiet]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nkseo  # noqa: E402
import build_sitemap  # noqa: E402

NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


def validate(root: Path = nkseo.ROOT, baseline: dict | None = None) -> dict:
    issues: list[dict] = []
    def add(sev, code, where, detail=""):
        issues.append({"severity": sev, "code": code, "where": where, "detail": detail})

    pages = nkseo.scan_pages(root)
    redirects = nkseo.redirect_rules(root)
    indexable = {p: pg for p, pg in pages.items() if pg["indexable"]}

    # ── sitemap ───────────────────────────────────────────────────────
    locs: list[str] = []
    try:
        tree = ET.parse(root / "sitemap.xml")
        locs = [(e.text or "").strip() for e in tree.getroot().iter(NS + "loc")]
    except Exception as e:
        add("critical", "sitemap-invalid", "sitemap.xml", str(e))
    seen = set()
    by_url = {pg["url"]: (p, pg) for p, pg in pages.items()}
    for loc in locs:
        if loc in seen:
            add("critical", "sitemap-duplicate", loc)
        seen.add(loc)
        if loc not in by_url:
            add("critical", "sitemap-missing-page", loc, "listed in sitemap but no page file")
        elif not by_url[loc][1]["indexable"]:
            add("critical", "sitemap-non-indexable", loc, by_url[loc][1]["reason"])
    for p, pg in indexable.items():
        if pg["url"] not in seen:
            add("warning", "not-in-sitemap", p)
    if locs:
        try:
            r = build_sitemap.build(root, write=False)
            if r["out_of_date"]:
                add("critical", "sitemap-out-of-date", "sitemap.xml", ", ".join(r["out_of_date"]) +
                    " — run python3 scripts/generate_static_route_html.py")
        except SystemExit as e:
            add("critical", "sitemap-build-failed", "sitemap.xml", str(e))

    # ── robots.txt ────────────────────────────────────────────────────
    rob = root / "robots.txt"
    if not rob.exists():
        add("critical", "robots-missing", "robots.txt")
    else:
        agent = None
        for line in rob.read_text(encoding="utf-8").splitlines():
            k, _, v = line.partition(":")
            k, v = k.strip().lower(), v.strip()
            if k == "user-agent":
                agent = v.lower()
            elif k == "disallow" and v == "/" and agent in ("*", "googlebot", "bingbot", "oai-searchbot", "claudebot"):
                add("critical", "robots-blocks-site", "robots.txt", f"Disallow: / for {agent}")
        if f"Sitemap: {nkseo.BASE_URL}/sitemap.xml" not in rob.read_text(encoding="utf-8"):
            add("critical", "robots-no-sitemap", "robots.txt")

    # ── legitimate pages must be indexable ───────────────────────────
    must = {"/"}
    for prod in nkseo.load_json(root / "data" / "products.json", []):
        must.add("/rentals/" + prod["slug"])
    seo_pages = nkseo.load_json(root / "data" / "seoPages.json", [])
    for sp in seo_pages:
        must.add("/" + sp["slug"])
    for p in sorted(must):
        if p not in pages:
            add("critical", "missing-page", p, "page in site data has no built HTML")
        elif not pages[p]["indexable"] and p not in redirects:
            add("critical", "page-not-indexable", p, pages[p]["reason"])
    if baseline:
        for url in baseline:
            path = url[len(nkseo.BASE_URL):] or "/"
            pg = pages.get(path)
            if pg and pg["reason"] in ("noindex", "canonical-elsewhere", "no-canonical"):
                add("critical", "became-non-indexable", path, pg["reason"])

    # ── per page checks ──────────────────────────────────────────────
    titles, descs, canon = defaultdict(list), defaultdict(list), defaultdict(list)
    for p, pg in indexable.items():
        d = pg["parsed"]
        if not d["title"]:
            add("critical", "missing-title", p)
        titles[d["title"]].append(p)
        if not d["description"]:
            add("warning", "missing-description", p)
        else:
            descs[d["description"]].append(p)
        canon[d["canonical"].rstrip("/")].append(p)
        if not d["jsonld"]:
            add("warning", "no-structured-data", p)
        for block in d["jsonld"]:
            try:
                json.loads(block)
            except Exception as e:
                add("critical", "invalid-json-ld", p, str(e)[:120])
        if not d["og_image"]:
            add("warning", "no-og-image", p)
        if re.search(r"That page was not found|Page Not Found", d["title"] + " " + d["text"][:2000], re.I):
            add("critical", "soft-404", p)
        if 'name="viewport"' not in pg["html"]:
            add("warning", "no-viewport", p)
    for t, ps in titles.items():
        if t and len(ps) > 1:
            add("warning", "duplicate-title", ps[0], f"{len(ps)} pages: {', '.join(ps[:4])}")
    for t, ps in descs.items():
        if len(ps) > 1:
            add("warning", "duplicate-description", ps[0], f"{len(ps)} pages")
    for c, ps in canon.items():
        if len(ps) > 1:
            add("critical", "duplicate-canonical", c, ", ".join(ps))

    # ── page data + app files ────────────────────────────────────────
    for sp in seo_pages:
        f = root / "data" / "seo" / f"{sp['slug']}.json"
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            data = data[0] if isinstance(data, list) else data
            if data.get("slug") != sp["slug"]:
                add("critical", "seo-data-mismatch", str(f.relative_to(root)))
        except FileNotFoundError:
            add("critical", "seo-data-missing", str(f.relative_to(root)))
        except Exception as e:
            add("critical", "seo-data-invalid", str(f.relative_to(root)), str(e)[:100])
    for prod in nkseo.load_json(root / "data" / "products.json", []):
        img = prod.get("image", "")
        if img.startswith("/") and not (root / img.lstrip("/")).exists():
            add("critical", "product-image-missing", "/rentals/" + prod["slug"], img)
    idx = (root / "index.html").read_text(encoding="utf-8") if (root / "index.html").exists() else ""
    for src in re.findall(r'(?:src|href)="(/assets/[^"?]+)', idx):
        if not (root / src.lstrip("/")).exists():
            add("critical", "app-file-missing", src)
    if not (root / "assets" / "route-data.mjs").exists():
        add("warning", "route-data-missing", "assets/route-data.mjs")

    # ── redirects ────────────────────────────────────────────────────
    def resolves(target: str) -> bool:
        t = re.sub(r"^https?://(www\.)?novakingdomrentals\.com", "", target).split("?")[0].split("#")[0] or "/"
        if t.startswith("http"):
            return True
        return t.rstrip("/") in pages or t == "/" or (root / t.lstrip("/")).exists() or t.rstrip("/") in redirects
    for src, dst in redirects.items():
        chain, cur = [src], dst
        while True:
            cur_p = re.sub(r"^https?://(www\.)?novakingdomrentals\.com", "", cur).rstrip("/") or "/"
            if cur_p in chain:
                add("critical", "redirect-loop", src, " -> ".join(chain + [cur_p]))
                break
            if cur_p in redirects:
                chain.append(cur_p)
                cur = redirects[cur_p]
                continue
            if not resolves(cur):
                add("critical", "redirect-broken", src, f"-> {dst} (no such page)")
            elif len(chain) > 1:
                add("warning", "redirect-chain", src, " -> ".join(chain + [cur_p]))
            break

    # ── internal links + images ──────────────────────────────────────
    broken = defaultdict(list)
    no_alt = 0
    missing_img = set()
    for p, pg in indexable.items():
        for href in pg["parsed"]["links"]:
            if not href.startswith("/") or href.startswith("//"):
                continue
            h = href.split("#")[0].split("?")[0]
            if not h:
                continue
            hp = h.rstrip("/") or "/"
            if hp in pages or hp in redirects or (root / h.lstrip("/")).exists():
                continue
            broken[hp].append(p)
        for src, alt in pg["parsed"]["imgs"]:
            if alt is None or not alt.strip():
                no_alt += 1
            if src.startswith("/") and not (root / src.split("?")[0].lstrip("/")).exists():
                missing_img.add(src)
    for target, sources in sorted(broken.items()):
        add("warning", "broken-internal-link", target, f"linked from {len(sources)} page(s), e.g. {sources[0]}")
    for src in sorted(missing_img):
        add("warning", "image-missing", src)
    if no_alt:
        add("warning", "images-without-alt", "site", f"{no_alt} <img> tags in built HTML")

    crit = [i for i in issues if i["severity"] == "critical"]
    return {"pages_scanned": len(pages), "indexable": len(indexable), "sitemap_urls": len(locs),
            "critical": len(crit), "warnings": len(issues) - len(crit), "issues": issues}


def to_markdown(r: dict) -> str:
    out = [f"### Technical SEO validation (local build)\n",
           f"- Pages scanned: **{r['pages_scanned']}**, indexable: **{r['indexable']}**, in sitemap: **{r['sitemap_urls']}**",
           f"- Critical: **{r['critical']}**, warnings: **{r['warnings']}**\n"]
    by = defaultdict(list)
    for i in r["issues"]:
        by[(i["severity"], i["code"])].append(i)
    for (sev, code), items in sorted(by.items(), key=lambda x: (x[0][0] != "critical", x[0][1])):
        out.append(f"- {'🔴' if sev == 'critical' else '🟡'} **{code}** × {len(items)}: " +
                   "; ".join(f"`{i['where']}` {i['detail']}".strip() for i in items[:5]) + (" …" if len(items) > 5 else ""))
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    ap.add_argument("--md")
    ap.add_argument("--baseline", help="previous page-state.json; pages that drop out due to noindex are critical")
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args()
    base = nkseo.load_json(Path(a.baseline), None) if a.baseline else None
    r = validate(baseline=base)
    md = to_markdown(r)
    if a.json:
        nkseo.write_json(Path(a.json), r)
    if a.md:
        Path(a.md).write_text(md, encoding="utf-8")
    if not a.quiet or r["critical"]:
        print(md)
    else:
        print(f"SEO validation: 0 critical, {r['warnings']} warnings.")
    sys.exit(1 if r["critical"] else 0)


if __name__ == "__main__":
    main()
