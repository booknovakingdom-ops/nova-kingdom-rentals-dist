#!/usr/bin/env python3
"""Live production health check of https://novakingdomrentals.com (runs in GitHub Actions).

  --mode daily   lightweight: homepage, robots.txt, sitemap, IndexNow key, deploy marker,
                 priority pages (products, categories, booking/contact), a random sample of
                 location pages, their page-data JSON, a real-404 probe.
  --mode weekly  controlled crawl of every sitemap URL (limited concurrency + pacing).

For each page: HTTP status, no redirect, no noindex (meta or X-Robots-Tag), canonical is
self, live content fingerprint matches the repository (detects failed/stale deploys).
Critical findings exit 1 (GitHub then emails the repo owner; the workflow also opens an issue).

Usage: python3 scripts/seo/live_check.py --mode daily [--json out.json] [--md out.md]
"""
from __future__ import annotations

import argparse
import json
import random
import sys
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nkseo  # noqa: E402
from indexnow import Http, bust  # noqa: E402

PRIORITY = ["/", "/rentals", "/all-rentals", "/packages", "/contact", "/faq", "/request-a-rental",
            "/foam-party", "/tables-and-chairs", "/tent-rentals", "/photo-video-booths", "/service-areas"]


def check_page(http, url: str, expect_fp: str | None) -> dict:
    code, headers, body = http.get(bust(url))
    r = {"url": url, "status": code, "problems": []}
    if code != 200:
        r["problems"].append(("critical", f"HTTP {code}" + (f" -> {headers.get('Location', '')}" if code in (301, 302, 307, 308) else "")))
        return r
    xr = (headers.get("X-Robots-Tag", "") + headers.get("x-robots-tag", "")).lower()
    p = nkseo.parse_page(body)
    if p["noindex"] or "noindex" in xr:
        r["problems"].append(("critical", "noindex"))
    if p["canonical"].rstrip("/") != url.rstrip("/"):
        r["problems"].append(("critical", f"canonical {p['canonical'] or 'missing'}"))
    if not p["title"]:
        r["problems"].append(("critical", "no title"))
    if expect_fp and p["fp_meta"] and p["fp_meta"] != expect_fp:
        r["problems"].append(("warning", "live page differs from repository (deploy pending or failed)"))
    return r


def run(mode: str, http=None, sample: int = 15, workers: int = 4, pace: float = 0.25) -> dict:
    http = http or Http()
    root = nkseo.ROOT
    state = nkseo.load_json(root / "scripts" / "seo" / "state" / "page-state.json", {})
    cfg = nkseo.load_json(root / "scripts" / "seo" / "indexnow.json", {})
    issues, pages = [], []
    def add(sev, what, detail=""):
        issues.append({"severity": sev, "where": what, "detail": detail})

    code, _, robots = http.get(bust(nkseo.BASE_URL + "/robots.txt"), follow=True)
    if code != 200:
        add("critical", "/robots.txt", f"HTTP {code}")
    elif "Sitemap: https://novakingdomrentals.com/sitemap.xml" not in robots:
        add("critical", "/robots.txt", "Sitemap line missing")
    elif any(l.strip().lower() == "disallow: /" for l in robots.splitlines()):
        add("critical", "/robots.txt", "contains Disallow: /")
    code, _, sm = http.get(bust(nkseo.BASE_URL + "/sitemap.xml"), follow=True)
    live_locs: list[str] = []
    if code != 200:
        add("critical", "/sitemap.xml", f"HTTP {code}")
    else:
        try:
            live_locs = [(e.text or "").strip() for e in ET.fromstring(sm.encode()).iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
            if len(live_locs) != len(state):
                add("warning", "/sitemap.xml", f"live has {len(live_locs)} URLs, repository {len(state)} (deploy pending?)")
        except Exception as e:
            add("critical", "/sitemap.xml", f"invalid XML: {e}")
    if cfg:
        code, _, body = http.get(bust(cfg["keyLocation"]), follow=True)
        if code != 200 or body.strip() != cfg["key"]:
            add("critical", "IndexNow key file", f"HTTP {code}")
    code, _, body = http.get(bust(nkseo.BASE_URL + "/nk-build.json"), follow=True)
    local_build = nkseo.load_json(root / "nk-build.json", {}).get("build")
    try:
        live_build = json.loads(body).get("build") if code == 200 else None
    except Exception:
        live_build = None
    if live_build != local_build:
        add("warning", "deployment", f"live build {live_build} ≠ repository {local_build} (deploy pending or failed)")
    # a URL that must not exist should be a real 404 (not a soft 404)
    code, _, _ = http.get(nkseo.BASE_URL + "/nk-health-probe-does-not-exist-" + str(int(time.time())))
    if code != 404:
        add("warning", "404 handling", f"missing page answered HTTP {code}")

    urls = sorted(state)
    if mode == "daily":
        prio = [nkseo.url_for(p) for p in PRIORITY if nkseo.url_for(p) in state]
        prio += [u for u in urls if "/rentals/" in u]
        rest = [u for u in urls if u not in prio]
        random.seed(nkseo.today())
        targets = prio + random.sample(rest, min(sample, len(rest)))
    else:
        targets = urls
    def one(u):
        time.sleep(pace)
        return check_page(http, u, state.get(u, {}).get("fp"))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        pages = list(ex.map(one, targets))
    for r in pages:
        for sev, why in r["problems"]:
            add(sev, r["url"], why)
    # page-specific data files for sampled location / SEO pages
    for u in targets[:200 if mode == "weekly" else 25]:
        slug = u[len(nkseo.BASE_URL) + 1:]
        if slug and "/" not in slug and (root / "data" / "seo" / f"{slug}.json").exists():
            code, _, body = http.get(bust(f"{nkseo.BASE_URL}/data/seo/{slug}.json"), follow=True)
            try:
                d = json.loads(body)
                d = d[0] if isinstance(d, list) else d
                ok = code == 200 and d.get("slug") == slug
            except Exception:
                ok = False
            if not ok:
                add("critical", f"/data/seo/{slug}.json", f"HTTP {code} / unreadable")
    crit = sum(1 for i in issues if i["severity"] == "critical")
    return {"mode": mode, "checked": len(pages), "live_sitemap_urls": len(live_locs), "live_build": live_build,
            "repo_build": local_build, "critical": crit, "warnings": len(issues) - crit, "issues": issues}


def to_markdown(r: dict) -> str:
    o = [f"### Live site health ({r['mode']}) — production\n",
         f"- Pages checked: **{r['checked']}**, live sitemap URLs: **{r['live_sitemap_urls']}**",
         f"- Live build `{r['live_build']}` / repository `{r['repo_build']}`",
         f"- Critical: **{r['critical']}**, warnings: **{r['warnings']}**"]
    for i in r["issues"][:40]:
        o.append(f"  - {'🔴' if i['severity'] == 'critical' else '🟡'} {i['where']} — {i['detail']}")
    return "\n".join(o) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["daily", "weekly"], default="daily")
    ap.add_argument("--json")
    ap.add_argument("--md")
    a = ap.parse_args()
    r = run(a.mode)
    md = to_markdown(r)
    print(md)
    if a.json:
        nkseo.write_json(Path(a.json), r)
    if a.md:
        Path(a.md).write_text(md, encoding="utf-8")
    sys.exit(1 if r["critical"] else 0)


if __name__ == "__main__":
    main()
