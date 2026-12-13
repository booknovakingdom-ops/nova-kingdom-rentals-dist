#!/usr/bin/env python3
"""Weekly SEO report (Markdown) combining:
  * Google Search Console data (clearly labelled; only if the API is configured)
  * local technical audit (validate_site.py), content report (content_report.py)
  * live production crawl (live_check.py --mode weekly)
  * sitemap changes since last week + IndexNow results (state branch)

Usage: python3 scripts/seo/weekly_report.py --in REPORT_DIR --state STATE_DIR --out report.md
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nkseo  # noqa: E402
import validate_site  # noqa: E402
import content_report  # noqa: E402
import live_check  # noqa: E402


def pct(a, b):
    return "n/a" if not b else f"{(a - b) / b * 100:+.0f}%"


def build(rep: Path, st: Path) -> str:
    v = nkseo.load_json(rep / "validate.json", None)
    c = nkseo.load_json(rep / "content.json", None)
    live = nkseo.load_json(rep / "live.json", None)
    g = nkseo.load_json(rep / "gsc.json", {})
    cur = nkseo.load_json(nkseo.ROOT / "scripts" / "seo" / "state" / "page-state.json", {})
    last = nkseo.load_json(st / "weekly-snapshot.json", {})
    added = sorted(set(cur) - set(last)) if last else []
    removed = sorted(set(last) - set(cur)) if last else []
    updated = sorted(u for u in cur if u in last and last[u]["fp"] != cur[u]["fp"]) if last else []
    since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=7)).strftime("%Y-%m-%d")
    log = []
    if (st / "log.jsonl").exists():
        for line in (st / "log.jsonl").read_text(encoding="utf-8").splitlines():
            try:
                e = json.loads(line)
                if e.get("time", "") >= since:
                    log.append(e)
            except Exception:
                pass
    sub = sum(e.get("submitted", 0) for e in log if e.get("event") == "run")
    fail = sum(e.get("failed", 0) for e in log if e.get("event") == "run")
    deploy_fail = sum(1 for e in log if e.get("event") == "deploy-not-detected")
    pending = nkseo.load_json(st / "pending.json", {})

    o = [f"# Nova Kingdom Rentals — weekly SEO report ({nkseo.today()})\n"]
    o.append("## 1. Google Search Console (actual Google data)\n")
    perf = g.get("performance")
    if not g.get("available"):
        o.append(f"_Not connected yet: {g.get('reason', 'no credentials')}. See docs/SEO-AUTOMATION.md → “Connect Search Console”._\n")
    elif perf:
        t, p = perf["totals"], perf["totals_previous"]
        o.append(f"Period {perf['range'][0]} → {perf['range'][1]} (vs previous 28 days)\n")
        o.append("| Metric | Last 28 days | Previous | Change |\n|---|---|---|---|")
        o.append(f"| Clicks | {t['clicks']:.0f} | {p['clicks']:.0f} | {pct(t['clicks'], p['clicks'])} |")
        o.append(f"| Impressions | {t['impressions']:.0f} | {p['impressions']:.0f} | {pct(t['impressions'], p['impressions'])} |")
        o.append(f"| CTR | {t['ctr']*100:.1f}% | {p['ctr']*100:.1f}% | |")
        o.append(f"| Avg position | {t['position']:.1f} | {p['position']:.1f} | |\n")
        o.append("**Top queries:** " + "; ".join(f"{q['query']} ({q['clicks']:.0f} clicks, {q['impressions']:.0f} impr, pos {q['position']})" for q in perf["top_queries"][:8]) + "\n")
        o.append("**Top pages:** " + "; ".join(f"{x['page'].replace(nkseo.BASE_URL, '') or '/'} ({x['clicks']:.0f}/{x['impressions']:.0f})" for x in perf["top_pages"][:8]) + "\n")
        o.append("**Declining pages:** " + ("; ".join(f"{d['page'].replace(nkseo.BASE_URL, '')} {d['impressions_prev']:.0f}→{d['impressions_now']:.0f} impr" for d in perf["declining_pages"][:8]) or "none") + "\n")
        o.append("**Opportunities (page 1–2 queries / low CTR):** " + ("; ".join(f"{q['query']} (pos {q['position']}, {q['impressions']:.0f} impr)" for q in perf["opportunities"][:10]) or "none") + "\n")
    sm = (g.get("sitemaps") or {}).get("sitemaps", [])
    for x in sm:
        o.append(f"- Sitemap `{x['path']}`: submitted {x['submitted']}, indexed {x['indexed']}, errors {x['errors']}, warnings {x['warnings']}, last read {x['lastDownloaded']}")
    insp = (g.get("inspection") or {}).get("inspected", [])
    if insp:
        bad = [i for i in insp if i.get("verdict") not in ("PASS", None)]
        o.append(f"- URL Inspection sample: {len(insp)} URLs, {len(insp) - len(bad)} indexed/OK" +
                 ("".join(f"\n  - {i['url'].replace(nkseo.BASE_URL, '')}: {i.get('coverageState')}" for i in bad[:10])))
    o.append("\n## 2. Website & sitemap (local repository)\n")
    o.append(f"- Indexable pages / sitemap URLs: **{len(cur)}**")
    if last:
        o.append(f"- New pages this week: **{len(added)}** {' '.join('`'+u.replace(nkseo.BASE_URL,'')+'`' for u in added[:10])}")
        o.append(f"- Updated pages: **{len(updated)}**; removed pages: **{len(removed)}** {' '.join('`'+u.replace(nkseo.BASE_URL,'')+'`' for u in removed[:10])}")
    else:
        o.append("- First weekly report: change tracking starts from this snapshot.")
    o.append(f"\n## 3. IndexNow & deployments (last 7 days)\n\n- URLs submitted: **{sub}**, failed: **{fail}**, still pending: **{len(pending)}**, deployments not detected: **{deploy_fail}**\n")
    o.append("## 4. Live production audit\n")
    o.append(live_check.to_markdown(live) if live else "_live crawl did not run_\n")
    o.append("## 5. Technical audit (local build)\n")
    o.append(validate_site.to_markdown(v) if v else "_validation did not run_\n")
    o.append("## 6. Content quality\n")
    o.append(content_report.to_markdown(c) if c else "_content report did not run_\n")
    o.append("## 7. Recommended next steps\n")
    recs = []
    if v and v["critical"]:
        recs.append("Fix the critical technical issues above first (they can stop pages from being indexed).")
    if live and live["critical"]:
        recs.append("Production has critical problems (see live audit) — check the latest Hostinger deployment.")
    if pending:
        recs.append(f"{len(pending)} changed URLs are still waiting to be confirmed live / submitted to IndexNow.")
    if c and c["near_duplicates"]:
        recs.append(f"{len(c['near_duplicates'])} pairs of city pages are ≥85% identical: add real local detail or consolidate the weakest service/town pages (owner approval).")
    if c and c["cannibalisation"]:
        recs.append(f"{len(c['cannibalisation'])} titles/H1s are shared by two URLs (e.g. 360 booth vs photo booth city pages) — give each a distinct target.")
    if c and c["orphans"]:
        recs.append(f"{len(c['orphans'])} indexable pages have no static internal links — link them from hub pages.")
    if perf and perf["opportunities"]:
        recs.append("Queries ranking on page 1–2 with impressions are listed above — improve those pages' titles/content.")
    if not g.get("available"):
        recs.append("Connect the Search Console API to add clicks, impressions, CTR and rankings to this report.")
    o += [f"{i}. {r}" for i, r in enumerate(recs, 1)] or ["No action needed."]
    o.append("\n_Section 1 is Google Search Console data. Sections 2–6 are this automation's own checks._")
    return "\n".join(o) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True)
    ap.add_argument("--state", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--snapshot", action="store_true", help="store this week's page list for next week's comparison")
    a = ap.parse_args()
    md = build(Path(a.inp), Path(a.state))
    Path(a.out).write_text(md, encoding="utf-8")
    print(md)
    if a.snapshot:
        nkseo.write_json(Path(a.state) / "weekly-snapshot.json",
                         nkseo.load_json(nkseo.ROOT / "scripts" / "seo" / "state" / "page-state.json", {}))


if __name__ == "__main__":
    main()
