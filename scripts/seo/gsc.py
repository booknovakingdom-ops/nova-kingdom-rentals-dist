#!/usr/bin/env python3
"""Google Search Console automation using only Google's official, supported APIs.

  sitemaps     list submitted sitemaps (status, errors, warnings); submit sitemap.xml only
               when its URL list changed since the last submission (never resubmits an
               unchanged sitemap, at most once a day).
  performance  clicks / impressions / CTR / position: last 28 days vs previous 28 days,
               totals, top queries, top pages, declining pages, emerging opportunities.
  inspect      URL Inspection API (quota aware, history kept on the seo-state branch):
                 --mode daily   new + modified pages, pages with a problem, pages fixed and
                                awaiting Google's recrawl, then a rotating sample (--inspect N)
                 --mode weekly  every sitemap URL, within the 2,000/day property quota
                 --mode fixed   only URLs whose fix was just verified live (after a deploy)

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
import time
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
    kind = "owner sign-in token" if type(creds).__module__.endswith("oauth2.credentials") else "service account / keyless"
    print(f"Search Console: authenticated with {kind}.")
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


def sitemap_hash(page_state: dict) -> str:
    """Changes only when a URL is added/removed or a meaningful lastmod changes."""
    return hashlib.sha256("\n".join(f"{u} {v.get('lastmod', '')}" for u, v in sorted(page_state.items())).encode()).hexdigest()[:16]


def should_submit_sitemap(listed: bool, gs: dict, h: str) -> bool:
    return (not listed or gs.get("sitemap_url_set") != h) and gs.get("sitemap_submitted_on") != nkseo.today()


QUOTA_PER_DAY = 2000      # URL Inspection API: 2,000 queries/day and 600/minute per property
QUOTA_RESERVE = 60
PACE = float(os.environ.get("NK_INSPECT_PACE", "0.12"))


def use(st: Path, kind: str, n: int = 1) -> None:
    """Count API calls per day in seo-state/api-usage.json (reported daily / weekly)."""
    f = st / "api-usage.json"
    u = nkseo.load_json(f, {})
    d = u.setdefault(nkseo.today(), {})
    d[kind] = d.get(kind, 0) + n
    for old in sorted(u)[:-120]:
        del u[old]
    nkseo.write_json(f, u)


def used_today(st: Path, kind: str) -> int:
    return nkseo.load_json(st / "api-usage.json", {}).get(nkseo.today(), {}).get(kind, 0)


def plan_inspections(mode: str, page_state: dict, history: dict, issues: dict, gs: dict,
                     budget: int, rotate: int = 20) -> list[str]:
    """Which URLs to inspect, most important first, never more than `budget`."""
    urls = sorted(page_state)
    fixed = [i["url"] for i in issues.values() if i.get("url") in page_state and
             i.get("status") == "technically-resolved" and i.get("deployed_live")]
    if mode == "fixed":
        return fixed[:budget]
    if mode == "weekly":
        # oldest inspection first so a partly-finished full pass resumes where it stopped
        return sorted(urls, key=lambda u: (history.get(u, {}).get("inspected", ""), u))[:budget]
    out: list[str] = []
    def add(lst):
        for u in lst:
            if u not in out and len(out) < budget:
                out.append(u)
    add(fixed)
    add(u for u in urls if u not in history or page_state[u].get("lastmod", "") > history[u].get("inspected", ""))
    add(u for u in urls if u in history and (history[u].get("verdict") != "PASS" or history[u].get("problems")))
    add(i["url"] for i in issues.values() if i.get("url") in page_state and i.get("status") in ("open", "fix-proposed", "needs-human"))
    # rotation: priority (non-location) pages first, then location pages
    prio = [u for u in urls if not u.endswith(("-ns", "-nb", "-pei"))] + [u for u in urls if u.endswith(("-ns", "-nb", "-pei"))]
    start = gs.get("inspect_cursor", 0) % max(1, len(prio))
    rot = (prio + prio)[start:start + rotate]
    gs["inspect_cursor"] = start + rotate
    add(rot)
    return out


def parse_inspection(u: str, data: dict) -> dict:
    res = data.get("inspectionResult", {})
    ir = res.get("indexStatusResult", {})
    rr = res.get("richResultsResult", {})
    rec = {"url": u, "inspected": nkseo.today(), "verdict": ir.get("verdict"), "coverageState": ir.get("coverageState"),
           "indexingState": ir.get("indexingState"), "robotsTxtState": ir.get("robotsTxtState"),
           "pageFetchState": ir.get("pageFetchState"), "googleCanonical": ir.get("googleCanonical"),
           "userCanonical": ir.get("userCanonical"), "lastCrawlTime": ir.get("lastCrawlTime"),
           "crawledAs": ir.get("crawledAs"), "sitemaps": ir.get("sitemap", []),
           "richResultsVerdict": rr.get("verdict"),
           "richResultsIssues": sorted({i.get("issueMessage", "") for d in rr.get("detectedItems", [])
                                        for it in d.get("items", []) for i in it.get("issues", [])
                                        if i.get("severity") == "ERROR"}),
           "link": res.get("inspectionResultLink")}
    from issue_tracker import inspection_problems
    rec["problems"] = [c for c, _ in inspection_problems(rec)]
    return rec


def sitemaps(s, site: str, st: Path) -> dict:
    enc = quote(site, safe="")
    r = s.get(f"{API}/sites/{enc}/sitemaps")
    r.raise_for_status()
    listed = r.json().get("sitemap", [])
    ps = nkseo.load_json(nkseo.ROOT / "scripts" / "seo" / "state" / "page-state.json", {})
    url_set_hash = sitemap_hash(ps)
    gs = nkseo.load_json(st / "gsc-state.json", {})
    submitted = None
    known = {x.get("path"): x for x in listed}
    last = gs.get("sitemap_submitted_on", "")
    use(st, "sitemaps")
    if should_submit_sitemap(SITEMAP in known, gs, url_set_hash):
        resp = s.put(f"{API}/sites/{enc}/sitemaps/{quote(SITEMAP, safe='')}")
        use(st, "sitemaps")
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
    return {"sitemaps": out, "submitted_now": submitted, "url_set": url_set_hash,
            "last_submitted_by_automation": gs.get("sitemap_submitted_on")}


def _query(s, site, start, end, dims, limit=250):
    body = {"startDate": start, "endDate": end, "dimensions": dims, "rowLimit": limit, "dataState": "final"}
    r = s.post(f"{API}/sites/{quote(site, safe='')}/searchAnalytics/query", json=body)
    if _query.state:
        use(_query.state, "searchAnalytics")
    r.raise_for_status()
    return r.json().get("rows", [])


_query.state = None


def performance(s, site: str, st: Path | None = None) -> dict:
    _query.state = st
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
    tc, tp = totals(cur), totals(prev)
    if st:
        hist = nkseo.load_json(st / "performance-history.json", {})
        hist[nkseo.today()] = {"range": [f(cur[0]), f(cur[1])], **tc}
        for old in sorted(hist)[:-400]:
            del hist[old]
        nkseo.write_json(st / "performance-history.json", hist)
    return {"range": [f(cur[0]), f(cur[1])], "previous_range": [f(prev[0]), f(prev[1])],
            "totals": tc, "totals_previous": tp, "top_queries": top_q, "top_pages": top_p,
            "declining_pages": sorted(declining, key=lambda x: x["impressions_now"] - x["impressions_prev"])[:15],
            "opportunities": sorted(opportunities, key=lambda x: -x["impressions"])[:20]}


def inspect(s, site: str, st: Path, per_run: int = 20, mode: str = "daily", daily_max: int = 250) -> dict:
    page_state = nkseo.load_json(nkseo.ROOT / "scripts" / "seo" / "state" / "page-state.json", {})
    history = nkseo.load_json(st / "inspections.json", {})
    issues = nkseo.load_json(st / "issues.json", {}).get("issues", {})
    gs = nkseo.load_json(st / "gsc-state.json", {})
    left = QUOTA_PER_DAY - QUOTA_RESERVE - used_today(st, "urlInspection")
    budget = max(0, min(left, daily_max if mode != "weekly" else left))
    batch = plan_inspections(mode, page_state, history, issues, gs, budget, per_run)
    changes, errors, done = [], 0, []
    for u in batch:
        r = s.post(INSPECT, json={"inspectionUrl": u, "siteUrl": site})
        use(st, "urlInspection")
        time.sleep(PACE)
        if r.status_code == 429:
            errors += 1
            break  # quota exhausted — the rest waits for tomorrow
        if r.status_code != 200:
            errors += 1
            continue
        rec = parse_inspection(u, r.json())
        old = history.get(u, {})
        diff = {k: [old.get(k), rec.get(k)] for k in ("verdict", "coverageState", "indexingState", "pageFetchState",
                                                       "googleCanonical", "problems") if old.get(k) != rec.get(k)}
        if diff:
            changes.append({"url": u, "date": rec["inspected"], "changes": diff})
        history[u] = rec
        done.append(u)
    for u in [u for u in history if u not in page_state]:
        del history[u]  # page left the sitemap
    nkseo.write_json(st / "inspections.json", history)
    if changes:
        with (st / "inspection-changes.jsonl").open("a", encoding="utf-8") as f:
            for c in changes:
                f.write(json.dumps(c, sort_keys=True) + "\n")
    nkseo.write_json(st / "gsc-state.json", gs)
    return {"mode": mode, "planned": len(batch), "urls": done, "errors": errors, "changes": changes,
            "quota_left_today": QUOTA_PER_DAY - used_today(st, "urlInspection"),
            "inspected": [history[u] for u in done][:50]}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sitemaps", "performance", "inspect", "all"])
    ap.add_argument("--state", required=True)
    ap.add_argument("--out", default=".")
    ap.add_argument("--inspect", type=int, default=20, help="rotating sample size added to the daily plan")
    ap.add_argument("--mode", choices=["daily", "weekly", "fixed"], default="daily")
    ap.add_argument("--daily-max", type=int, default=250)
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
            result["performance"] = performance(s, site, st)
        if a.cmd in ("inspect", "all"):
            result["inspection"] = inspect(s, site, st, a.inspect, a.mode, a.daily_max)
    else:
        print(f"Search Console API not configured: {why}. Skipping (see docs/SEO-AUTOMATION.md).")
    nkseo.write_json(out / "gsc.json", result)


if __name__ == "__main__":
    main()
