#!/usr/bin/env python3
"""Google Search Console automation using only Google's official, supported APIs.

  sitemaps     list submitted sitemaps (status, errors, warnings); submit sitemap.xml only
               when its URL list changed since the last submission (never resubmits an
               unchanged sitemap, at most once a day).
  performance  clicks / impressions / CTR / position: last 28 days vs previous 28 days,
               totals, top queries, top pages, declining pages, emerging opportunities.
  inspect      URL Inspection API for a small rotating set of priority URLs (quota aware).

Does NOT use the Indexing API (only allowed for JobPosting/BroadcastEvent pages) and does
not automate the "Request indexing" button.

Auth: Application Default Credentials (set up by google-github-actions/auth in the
workflow, from a service-account key secret or keyless Workload Identity Federation).
The service account's email must be added as a user on the Search Console property.
Property: env GSC_SITE (default sc-domain:novakingdomrentals.com; falls back to the
URL-prefix property if that is the one the account can see).

Usage: python3 scripts/seo/gsc.py --state DIR {sitemaps,performance,inspect,all} [--out DIR]
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nkseo  # noqa: E402

API = "https://www.googleapis.com/webmasters/v3"
INSPECT = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"
SITEMAP = nkseo.BASE_URL + "/sitemap.xml"


def session():
    try:
        import google.auth
        from google.auth.transport.requests import AuthorizedSession
    except ImportError:
        return None, "google-auth not installed"
    try:
        creds, _ = google.auth.default(scopes=["https://www.googleapis.com/auth/webmasters"])
    except Exception as e:
        return None, f"no Google credentials configured ({type(e).__name__})"
    return AuthorizedSession(creds), None


def pick_site(s) -> str:
    want = os.environ.get("GSC_SITE", "sc-domain:novakingdomrentals.com")
    r = s.get(f"{API}/sites")
    r.raise_for_status()
    have = [x["siteUrl"] for x in r.json().get("siteEntry", [])]
    for cand in [want, "sc-domain:novakingdomrentals.com", "https://novakingdomrentals.com/", "https://www.novakingdomrentals.com/"]:
        if cand in have:
            return cand
    raise SystemExit(f"Service account cannot see the property. Visible properties: {have or 'none'} — "
                     "add the service account email as a user in Search Console (Settings → Users and permissions).")


def sitemaps(s, site: str, st: Path) -> dict:
    enc = quote(site, safe="")
    r = s.get(f"{API}/sites/{enc}/sitemaps")
    r.raise_for_status()
    listed = r.json().get("sitemap", [])
    locs = sorted(nkseo.load_json(nkseo.ROOT / "scripts" / "seo" / "state" / "page-state.json", {}))
    url_set_hash = hashlib.sha256("\n".join(locs).encode()).hexdigest()[:16]
    gs = nkseo.load_json(st / "gsc-state.json", {})
    submitted = None
    known = {x.get("path"): x for x in listed}
    last = gs.get("sitemap_submitted_on", "")
    if (SITEMAP not in known or gs.get("sitemap_url_set") != url_set_hash) and last != nkseo.today():
        resp = s.put(f"{API}/sites/{enc}/sitemaps/{quote(SITEMAP, safe='')}")
        submitted = resp.status_code
        if resp.status_code in (200, 204):
            gs.update({"sitemap_url_set": url_set_hash, "sitemap_submitted_on": nkseo.today()})
            nkseo.write_json(st / "gsc-state.json", gs)
    out = []
    for x in listed:
        out.append({"path": x.get("path"), "lastSubmitted": x.get("lastSubmitted"), "lastDownloaded": x.get("lastDownloaded"),
                    "isPending": x.get("isPending"), "errors": int(x.get("errors", 0)), "warnings": int(x.get("warnings", 0)),
                    "submitted": sum(int(c.get("submitted", 0)) for c in x.get("contents", [])),
                    "indexed": sum(int(c.get("indexed", 0)) for c in x.get("contents", []))})
    return {"sitemaps": out, "submitted_now": submitted, "url_set": url_set_hash}


def _query(s, site, start, end, dims, limit=250):
    body = {"startDate": start, "endDate": end, "dimensions": dims, "rowLimit": limit, "dataState": "final"}
    r = s.post(f"{API}/sites/{quote(site, safe='')}/searchAnalytics/query", json=body)
    r.raise_for_status()
    return r.json().get("rows", [])


def performance(s, site: str) -> dict:
    end = dt.date.today() - dt.timedelta(days=3)  # final data lags ~2-3 days
    cur = (end - dt.timedelta(days=27), end)
    prev = (cur[0] - dt.timedelta(days=28), cur[0] - dt.timedelta(days=1))
    f = lambda d: d.isoformat()
    def totals(rng):
        rows = _query(s, site, f(rng[0]), f(rng[1]), [], 1)
        r = rows[0] if rows else {"clicks": 0, "impressions": 0, "ctr": 0, "position": 0}
        return {k: round(r.get(k, 0), 4) for k in ("clicks", "impressions", "ctr", "position")}
    pages_cur = {r["keys"][0]: r for r in _query(s, site, f(cur[0]), f(cur[1]), ["page"], 500)}
    pages_prev = {r["keys"][0]: r for r in _query(s, site, f(prev[0]), f(prev[1]), ["page"], 500)}
    queries = _query(s, site, f(cur[0]), f(cur[1]), ["query"], 250)
    declining = []
    for p, r in pages_prev.items():
        c = pages_cur.get(p, {"clicks": 0, "impressions": 0})
        if r["impressions"] >= 30 and c["impressions"] < r["impressions"] * 0.7:
            declining.append({"page": p, "impressions_prev": r["impressions"], "impressions_now": c["impressions"],
                              "clicks_prev": r["clicks"], "clicks_now": c["clicks"]})
    opportunities = [{"query": q["keys"][0], "impressions": q["impressions"], "clicks": q["clicks"],
                      "ctr": round(q["ctr"], 4), "position": round(q["position"], 1)}
                     for q in queries if q["impressions"] >= 15 and (8 <= q["position"] <= 20 or (q["position"] < 8 and q["ctr"] < 0.02))]
    top_q = [{"query": q["keys"][0], "clicks": q["clicks"], "impressions": q["impressions"],
              "ctr": round(q["ctr"], 4), "position": round(q["position"], 1)} for q in queries[:15]]
    top_p = sorted(({"page": p, "clicks": r["clicks"], "impressions": r["impressions"], "position": round(r["position"], 1)}
                    for p, r in pages_cur.items()), key=lambda x: (-x["clicks"], -x["impressions"]))[:15]
    return {"range": [f(cur[0]), f(cur[1])], "previous_range": [f(prev[0]), f(prev[1])],
            "totals": totals(cur), "totals_previous": totals(prev), "top_queries": top_q, "top_pages": top_p,
            "declining_pages": sorted(declining, key=lambda x: x["impressions_now"] - x["impressions_prev"])[:15],
            "opportunities": sorted(opportunities, key=lambda x: -x["impressions"])[:20]}


def inspect(s, site: str, st: Path, per_run: int = 20) -> dict:
    urls = sorted(nkseo.load_json(nkseo.ROOT / "scripts" / "seo" / "state" / "page-state.json", {}))
    prio = [u for u in urls if not u.endswith(("-ns", "-nb", "-pei"))] + [u for u in urls if u.endswith(("-ns", "-nb", "-pei"))]
    gs = nkseo.load_json(st / "gsc-state.json", {})
    start = gs.get("inspect_cursor", 0) % max(1, len(prio))
    batch = (prio + prio)[start:start + per_run]
    out = []
    for u in batch:
        r = s.post(INSPECT, json={"inspectionUrl": u, "siteUrl": site})
        if r.status_code != 200:
            out.append({"url": u, "error": r.status_code})
            continue
        ir = r.json().get("inspectionResult", {}).get("indexStatusResult", {})
        out.append({"url": u, "verdict": ir.get("verdict"), "coverageState": ir.get("coverageState"),
                    "indexingState": ir.get("indexingState"), "robotsTxtState": ir.get("robotsTxtState"),
                    "googleCanonical": ir.get("googleCanonical"), "lastCrawlTime": ir.get("lastCrawlTime")})
    gs["inspect_cursor"] = start + per_run
    nkseo.write_json(st / "gsc-state.json", gs)
    return {"inspected": out}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sitemaps", "performance", "inspect", "all"])
    ap.add_argument("--state", required=True)
    ap.add_argument("--out", default=".")
    ap.add_argument("--inspect", type=int, default=20)
    a = ap.parse_args()
    st, out = Path(a.state), Path(a.out)
    s, why = session()
    result = {"available": bool(s), "reason": why}
    if s:
        site = pick_site(s)
        result["site"] = site
        if a.cmd in ("sitemaps", "all"):
            result["sitemaps"] = sitemaps(s, site, st)
        if a.cmd in ("performance", "all"):
            result["performance"] = performance(s, site)
        if a.cmd in ("inspect", "all"):
            result["inspection"] = inspect(s, site, st, a.inspect)
    else:
        print(f"Search Console API not configured: {why}. Skipping (see docs/SEO-AUTOMATION.md).")
    nkseo.write_json(out / "gsc.json", result)


if __name__ == "__main__":
    main()
