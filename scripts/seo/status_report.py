#!/usr/bin/env python3
"""Daily / weekly SEO status report built from the persistent state on the seo-state branch.

Keeps three kinds of facts apart:
  * Google data       — URL Inspection / Search Analytics / Sitemaps API results
  * our own checks    — local audit + live production crawl
  * automation        — issues, Claude repairs, approvals, API usage and cost

Usage: python3 scripts/seo/status_report.py --state seo-state --in reports-out --mode daily|weekly --out report.md
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nkseo  # noqa: E402

REPO = os.environ.get("GITHUB_REPOSITORY", "booknovakingdom-ops/nova-kingdom-rentals-dist")


def site_id() -> str:
    return os.environ.get("GSC_SITE", "sc-domain:novakingdomrentals.com")


def inspect_link(url: str) -> str:
    return f"https://search.google.com/search-console/inspect?resource_id={quote(site_id(), safe='')}&id={quote(url, safe='')}"


def pages_report_link() -> str:
    return f"https://search.google.com/search-console/index?resource_id={quote(site_id(), safe='')}"


def read_jsonl(p: Path) -> list[dict]:
    out = []
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except Exception:
                pass
    return out


def pr_link(n) -> str:
    return f"[#{n}](https://github.com/{REPO}/pull/{n})" if n else ""


def build(st: Path, rep: Path, mode: str) -> str:
    today = nkseo.today()
    since = (dt.date.fromisoformat(today) - dt.timedelta(days=0 if mode == "daily" else 6)).isoformat()
    issues = nkseo.load_json(st / "issues.json", {}).get("issues", {})
    meta = nkseo.load_json(st / "issues.json", {}).get("meta", {})
    insp = nkseo.load_json(st / "inspections.json", {})
    usage = nkseo.load_json(st / "api-usage.json", {})
    ilog = [e for e in read_jsonl(st / "issue-log.jsonl") if e.get("date", "") >= since]
    nowlog = [e for e in read_jsonl(st / "log.jsonl") if e.get("time", "")[:10] >= since and e.get("event") == "run"]
    g = nkseo.load_json(rep / "gsc.json", {})
    live = nkseo.load_json(rep / "live.json", None)
    val = nkseo.load_json(rep / "validate.json", None)
    page_state = nkseo.load_json(nkseo.ROOT / "scripts" / "seo" / "state" / "page-state.json", {})
    by = lambda s: sorted((i for i in issues.values() if i["status"] == s), key=lambda i: i["id"])

    o = [f"# Nova Kingdom Rentals — {mode} SEO status ({today})\n"]
    counts = Counter(i["status"] for i in issues.values())
    o.append("| Open (auto-repairable) | Repair PR open | Needs approval | Needs a human | Fixed, awaiting Google | Google confirmed |")
    o.append("|---|---|---|---|---|---|")
    o.append(f"| {counts['open']} | {counts['fix-proposed']} | {counts['needs-approval']} | {counts['needs-human']} | "
             f"{counts['technically-resolved']} | {counts['google-confirmed']} |\n")

    # 1 — Google index status
    o.append("## 1. Google index status (URL Inspection API — Google's data)\n")
    if not insp:
        o.append(f"_No inspections yet ({'Search Console not connected: ' + str(g.get('reason') or 'no credentials configured') if not g.get('available') else 'first run pending'})._\n")
    else:
        cur = {u: r for u, r in insp.items() if u in page_state}
        v = Counter(r.get("verdict") for r in cur.values())
        cov = Counter(r.get("coverageState") for r in cur.values() if r.get("verdict") != "PASS")
        oldest = min((r.get("inspected", "") for r in cur.values()), default="")
        o.append(f"- Inspected {len(cur)} of {len(page_state)} sitemap URLs (oldest result {oldest}).")
        o.append(f"- **Indexed (PASS): {v.get('PASS', 0)}** · not indexed / problem: {len(cur) - v.get('PASS', 0)}")
        for c, n in cov.most_common(8):
            o.append(f"  - {c}: {n}")
        ch = [e for e in read_jsonl(st / "inspection-changes.jsonl") if e.get("date", "") >= since]
        if ch:
            o.append(f"- Changes since {'yesterday' if mode == 'daily' else 'last week'}: {len(ch)} URL(s), e.g.")
            for e in ch[:8]:
                o.append(f"  - {e['url']}: " + "; ".join(f"{k} {a} → {b}" for k, (a, b) in e["changes"].items())[:200])
        o.append("")

    # 2/3 — new + resolved
    new = [e for e in ilog if e["event"] == "new"]
    res = [e for e in ilog if e["event"] == "status" and e.get("new") == "technically-resolved"]
    conf = [e for e in ilog if e["event"] == "status" and e.get("new") == "google-confirmed"]
    reop = [e for e in ilog if e["event"] == "status" and e.get("old") in ("technically-resolved", "google-confirmed")]
    o.append("## 2. New problems\n")
    o += [f"- `{e['id']}` ({issues.get(e['id'], {}).get('severity', '')}, {issues.get(e['id'], {}).get('category', '')})" for e in new[:30]] or ["- none"]
    if reop:
        o.append(f"- **Came back after being fixed:** " + ", ".join(f"`{e['id']}`" for e in reop[:10]))
    o.append("\n## 3. Resolved problems\n")
    o.append(f"- Technically resolved (our checks no longer find them): {len(res)}")
    o.append(f"- Google confirmed (re-crawled after the fix, no problem): {len(conf)}")
    o += [f"  - `{e['id']}`" for e in (res + conf)[:20]]

    # 4 — Claude
    att = [e for e in ilog if e["event"] == "attempt"]
    o.append("\n## 4. Automatic repairs by Claude\n")
    if att:
        for e in att[:20]:
            o.append(f"- `{e['id']}` → {e.get('outcome')} {pr_link(e.get('pr'))}")
    else:
        o.append("- none in this period")
    o.append("\n## 5. Fixed, waiting for Google to re-crawl\n")
    aw = [i for i in by("technically-resolved")]
    if not aw:
        o.append("- none")
    for i in aw[:25]:
        live_s = "live on site" if i.get("deployed_live") else "waiting for deploy"
        link = f" — [inspect / request indexing]({inspect_link(i['url'])})" if i.get("url") else ""
        o.append(f"- `{i['id']}` ({live_s}, fixed {i.get('resolved_on', '')}){link}")
    o.append("\n## 6. Waiting for the owner\n")
    appr, hum = by("needs-approval"), by("needs-human")
    pend = by("fix-proposed")
    o += [f"- Repair PR {pr_link(i.get('pr'))}: `{i['id']}`" for i in pend[:15]]
    o += [f"- Approval needed: `{i['id']}` — {i.get('detail', '')[:120]}" + (f" (proposal {pr_link(i['proposal_pr'])})" if i.get("proposal_pr") else "") for i in appr[:20]]
    o += [f"- Needs a person: `{i['id']}` — {i.get('why', i.get('detail', ''))[:120]}" for i in hum[:20]]
    if not (appr or hum or pend):
        o.append("- nothing")

    # 7 — performance
    o.append("\n## 7. Search performance (Search Console — Google's data)\n")
    perf = g.get("performance")
    if perf:
        t, p = perf["totals"], perf["totals_previous"]
        ch = lambda a, b: "n/a" if not b else f"{(a - b) / b * 100:+.0f}%"
        o.append(f"- Last 28 days ({perf['range'][0]} → {perf['range'][1]}): {t['clicks']:.0f} clicks ({ch(t['clicks'], p['clicks'])}), "
                 f"{t['impressions']:.0f} impressions ({ch(t['impressions'], p['impressions'])}), CTR {t['ctr'] * 100:.1f}%, "
                 f"avg position {t['position']:.1f} (was {p['position']:.1f})")
        for d in perf.get("declining_pages", [])[:5]:
            o.append(f"  - declining: {d['page']} impressions {d['impressions_prev']} → {d['impressions_now']}")
    else:
        o.append("- not available (Search Console not connected or not fetched in this run)")

    # 8 — sitemap
    o.append("\n## 8. Sitemap\n")
    o.append(f"- Repository sitemap: {len(page_state)} URLs.")
    sm = (g.get("sitemaps") or {})
    for s in sm.get("sitemaps", []):
        o.append(f"- Google: {s['path']} — last downloaded {s.get('lastDownloaded')}, submitted {s['submitted']}, errors {s['errors']}, warnings {s['warnings']}")
    if sm.get("submitted_now"):
        o.append(f"- Resubmitted today (URL list or lastmod changed): HTTP {sm['submitted_now']}")
    if live:
        o.append(f"- Live production check: {live.get('checked')} URLs, {live.get('critical')} critical, {live.get('warnings')} warnings; "
                 f"live build {live.get('live_build')} vs repository {live.get('repo_build')}")
    if val:
        o.append(f"- Local audit: {val.get('critical')} critical, {val.get('warnings')} warnings over {val.get('pages_scanned')} pages")

    # 9 — usage / cost
    o.append("\n## 9. API usage and cost\n")
    days = [d for d in usage if d >= since]
    tot = Counter()
    for d in days:
        tot.update(usage[d])
    month = today[:7]
    cm = meta.get("usage", {})
    runs = sum(v.get("claude_runs", 0) for d, v in cm.items() if d >= since)
    cost = sum(v.get("claude_cost_usd", 0) for d, v in cm.items() if d >= since)
    mcost = sum(v.get("claude_cost_usd", 0) for d, v in cm.items() if d.startswith(month))
    budget = nkseo.load_json(Path(__file__).resolve().parent / "autofix-policy.json", {}).get("limits", {}).get("monthly_budget_usd", 0)
    o.append(f"- URL Inspection calls: {tot.get('urlInspection', 0)} (limit 2,000/day) · Search Analytics: {tot.get('searchAnalytics', 0)} · Sitemaps: {tot.get('sitemaps', 0)} — all free")
    o.append(f"- IndexNow: {sum(e.get('submitted', 0) for e in nowlog)} URLs submitted, {sum(e.get('failed', 0) for e in nowlog)} failed — free")
    o.append(f"- Claude: {runs} run(s), ${cost:.2f} this period; ${mcost:.2f} of ${budget} monthly cap")

    o.append("\n## 10. Things only you can do in Search Console (no API exists)\n")
    o.append("Google offers no API for **Validate Fix** or **Request Indexing**, and the automation does not click them for you. "
             "Search engines are told about changes through the sitemap (resubmitted automatically when it changes) and IndexNow (Bing etc.).")
    o.append(f"- Validate Fix: open [Page indexing]({pages_report_link()}) → choose the issue → **Validate fix** (only after the item above shows “live on site”).")
    o.append("- Request Indexing (optional, ~10/day): use the “inspect / request indexing” links in section 5 → **Request indexing**.")
    return "\n".join(o) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True)
    ap.add_argument("--in", dest="rep", default="reports-out")
    ap.add_argument("--mode", choices=["daily", "weekly"], default="daily")
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    md = build(Path(a.state), Path(a.rep), a.mode)
    Path(a.out).write_text(md, encoding="utf-8")


if __name__ == "__main__":
    main()
