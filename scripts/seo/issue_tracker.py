#!/usr/bin/env python3
"""Persistent SEO issue tracker (state lives on the never-deployed `seo-state` branch).

Every problem found by the local audit (validate_site), the live crawl (live_check), Google's
URL Inspection API (gsc.py), the content report and Search Console performance becomes one
tracked issue with a stable id, so the same problem is never alerted or repaired twice.

Statuses
  open                  actionable technical problem, eligible for an automatic repair attempt
  fix-proposed          a repair PR is open (waiting for checks / auto-merge / the owner)
  needs-approval        content / canonical-consolidation / ranking problem: proposal only, owner decides
  needs-human           automatic repair attempts used up, repair PR rejected, or it came back after a fix
  technically-resolved  no longer detected by our own checks (deployed_live tells if verified on production)
  google-confirmed      Google re-crawled the URL after the fix and its inspection shows no problem
Absence only counts when the check that found the issue actually ran (a skipped Search
Console run never "resolves" anything).

Usage (all commands take --state DIR, the seo-state checkout):
  update   --validate v.json --live l.json --gsc g.json --content c.json   detect / resolve / confirm
  select   --out repair-request.json [--open-prs N] [--mode fix|proposals] choose work for Claude (guards)
  record   --ids a,b --outcome pr-opened|merged|failed|no-change [--pr N] [--cost USD]
  sync-prs PRS.json                                                       PR merged / closed by the owner
  deployed                                                                deploy verified live
  verify   --request R --validate v.json [--content c.json]              exit 1 if a targeted issue remains
  alert-gate --key K --message M                                          exit 0 = send, 1 = duplicate
  summary  [--json]                                                       counts per status
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nkseo  # noqa: E402

POLICY = Path(__file__).resolve().parent / "autofix-policy.json"
ACTIVE = {"open", "fix-proposed", "needs-approval", "needs-human"}
RESOLVED = {"technically-resolved", "google-confirmed"}
CONFIRM_DROP_DAYS = 60


def load_policy(path: Path = POLICY) -> dict:
    return nkseo.load_json(path, {})


def category_of(code: str, policy: dict) -> tuple[str, str]:
    for name, c in policy.get("categories", {}).items():
        if code in c.get("codes", []):
            return name, c.get("action", "monitor")
    return "other", "monitor"


def days_between(a: str, b: str) -> int:
    return (dt.date.fromisoformat(b) - dt.date.fromisoformat(a)).days


def url_of(where: str) -> str | None:
    if where.startswith("http"):
        return where
    if where.startswith("/") and not re.search(r"\.(json|mjs|js|xml|txt|png|jpe?g|webp|svg|mp4)$", where):
        return nkseo.url_for(where)
    return None


# ── detection: turn every report into normalised findings ──────────────
def from_validate(v: dict) -> list[dict]:
    return [{"code": i["code"], "where": i["where"], "severity": i["severity"], "detail": i.get("detail", ""),
             "source": "local"} for i in (v or {}).get("issues", [])]


def live_code(where: str, detail: str) -> str:
    d = detail.lower()
    if where == "/robots.txt":
        return "live-robots"
    if where == "/sitemap.xml":
        return "live-sitemap"
    if where.startswith("/data/seo/"):
        return "live-page-data"
    if where == "IndexNow key file":
        return "indexnow-key"
    if where in ("deployment",) or "deploy pending" in d:
        return "live-deploy"
    if d == "noindex":
        return "live-noindex"
    if d.startswith("canonical"):
        return "live-canonical"
    if d == "no title":
        return "live-no-title"
    if d.startswith("http 30"):
        return "live-redirect"
    if d.startswith("http"):
        return "live-http-error"
    return "live-other"


def from_live(live: dict) -> list[dict]:
    out = []
    for i in (live or {}).get("issues", []):
        code = live_code(i["where"], i.get("detail", ""))
        where = i["where"]
        if where.startswith(nkseo.BASE_URL):
            where = where[len(nkseo.BASE_URL):] or "/"
        out.append({"code": code, "where": where, "severity": i["severity"], "detail": i.get("detail", ""), "source": "live"})
    return out


def inspection_problems(rec: dict) -> list[tuple[str, str]]:
    """Map one URL Inspection result to tracked problem codes (Google's own data)."""
    p = []
    idx = rec.get("indexingState") or ""
    fetch = rec.get("pageFetchState") or ""
    if rec.get("robotsTxtState") == "DISALLOWED":
        p.append(("gsc-robots-blocked", "robots.txt blocks Googlebot"))
    if idx in ("BLOCKED_BY_META_TAG", "BLOCKED_BY_HTTP_HEADER"):
        p.append(("gsc-noindex", idx))
    if fetch == "SOFT_404":
        p.append(("gsc-soft-404", "Google sees a soft 404"))
    elif fetch == "NOT_FOUND":
        p.append(("gsc-not-found", "Google got 404"))
    elif fetch == "REDIRECT_ERROR":
        p.append(("gsc-redirect-error", "redirect error"))
    elif fetch in ("SERVER_ERROR", "ACCESS_DENIED", "ACCESS_FORBIDDEN", "BLOCKED_4XX", "INTERNAL_CRAWL_ERROR", "INVALID_URL"):
        p.append(("gsc-fetch-error", fetch))
    gc, uc = rec.get("googleCanonical"), rec.get("userCanonical")
    if gc and uc and gc.rstrip("/") != uc.rstrip("/"):
        p.append(("gsc-canonical-mismatch", f"Google chose {gc} instead of {uc}"))
    if rec.get("richResultsVerdict") == "FAIL":
        p.append(("gsc-structured-data", "; ".join(rec.get("richResultsIssues", [])[:3]) or "rich result errors"))
    if not p and rec.get("verdict") not in (None, "PASS") and rec.get("coverageState"):
        p.append(("gsc-not-indexed", rec["coverageState"]))
    return p


def from_inspections(insp: dict, urls: list[str] | None = None) -> list[dict]:
    out = []
    for u, rec in insp.items():
        if urls is not None and u not in urls:
            continue
        for code, why in inspection_problems(rec):
            sev = "warning" if code in ("gsc-not-indexed", "gsc-canonical-mismatch") else "critical"
            path = u[len(nkseo.BASE_URL):] or "/"
            out.append({"code": code, "where": path, "severity": sev, "detail": why, "source": "gsc"})
    return out


def from_content(c: dict) -> list[dict]:
    """Aggregated so 10k similarity pairs become a handful of reviewable issues (never auto-fixed)."""
    if not c:
        return []
    out = []
    thin = c.get("thin", [])
    if thin:
        out.append({"code": "thin-content", "where": "site", "severity": "warning", "source": "content",
                    "detail": f"{len(thin)} thin pages, e.g. " + ", ".join("/" + t["slug"] if isinstance(t, dict) else str(t) for t in thin[:5])})
    nd = c.get("near_duplicates", [])
    if nd:
        out.append({"code": "near-duplicate-locations", "where": "site", "severity": "warning", "source": "content",
                    "detail": f"{len(nd)} near-duplicate page pairs (town name removed)"})
    for g in c.get("cannibalisation", []):
        pages = g.get("pages", []) if isinstance(g, dict) else []
        key = " vs ".join(pages[:2]) if pages else str(g)[:90]
        out.append({"code": "cannibalisation", "where": key, "severity": "warning", "source": "content",
                    "detail": ", ".join(pages[:4])})
    for o in c.get("orphans", []):
        out.append({"code": "orphan-page", "where": o, "severity": "warning", "source": "content",
                    "detail": "no internal links point to this page"})
    return out


def from_performance(perf: dict) -> list[dict]:
    out = []
    for d in (perf or {}).get("declining_pages", []):
        path = d["page"][len(nkseo.BASE_URL):] if d["page"].startswith(nkseo.BASE_URL) else d["page"]
        out.append({"code": "declining-page", "where": path or "/", "severity": "warning", "source": "perf",
                    "detail": f"impressions {d['impressions_prev']} → {d['impressions_now']}, clicks {d['clicks_prev']} → {d['clicks_now']}"})
    return out


# ── tracker ────────────────────────────────────────────────────────────
class Tracker:
    def __init__(self, state_dir: Path, policy: dict | None = None):
        self.dir = Path(state_dir)
        self.path = self.dir / "issues.json"
        self.policy = policy if policy is not None else load_policy()
        d = nkseo.load_json(self.path, {})
        self.issues: dict = d.get("issues", {})
        self.meta: dict = d.get("meta", {})
        self.events: list = []

    def save(self):
        self.dir.mkdir(parents=True, exist_ok=True)
        nkseo.write_json(self.path, {"issues": self.issues, "meta": self.meta})
        if self.events:
            with (self.dir / "issue-log.jsonl").open("a", encoding="utf-8") as f:
                for e in self.events:
                    f.write(json.dumps(e, sort_keys=True) + "\n")

    def log(self, event: str, iid: str, **kw):
        self.events.append({"date": nkseo.today(), "event": event, "id": iid, **kw})

    def _set(self, iss: dict, status: str, **kw):
        if iss["status"] != status:
            self.log("status", iss["id"], old=iss["status"], new=status)
        iss["status"] = status
        iss.update(kw)

    def update(self, findings: list[dict], sources_ran: set[str], inspections: dict | None = None,
               inspected_today: set[str] | None = None, sitemap_status: dict | None = None) -> dict:
        today = nkseo.today()
        seen = set()
        new, reopened = [], []
        for f in findings:
            cat, action = category_of(f["code"], self.policy)
            if action == "monitor" and f["severity"] != "critical":
                continue
            iid = f"{f['code']}|{f['where']}"
            seen.add(iid)
            iss = self.issues.get(iid)
            if iss is None:
                iss = {"id": iid, "code": f["code"], "where": f["where"], "url": url_of(f["where"]), "category": cat,
                       "action": action, "severity": f["severity"], "source": f["source"], "detail": f.get("detail", ""),
                       "first_seen": today, "last_seen": today, "attempts": 0, "regressions": 0,
                       "status": "needs-approval" if action == "approval" else ("open" if action == "autofix" else "needs-human")}
                self.issues[iid] = iss
                self.log("new", iid, status=iss["status"])
                new.append(iid)
                continue
            iss.update(last_seen=today, detail=f.get("detail", iss.get("detail", "")), severity=f["severity"])
            if iss["status"] in RESOLVED:
                iss["regressions"] = iss.get("regressions", 0) + 1
                # loop guard: a problem that returns after an automatic fix is handed to a human
                status = "needs-human" if iss.get("fixed_by") == "claude" else (
                    "needs-approval" if iss["action"] == "approval" else "open")
                for k in ("resolved_on", "deployed_on", "confirmed_on"):
                    iss.pop(k, None)
                iss["deployed_live"] = False
                self._set(iss, status, reopened_on=today)
                reopened.append(iid)

        resolved, confirmed = [], []
        inspected_today = inspected_today or set()
        for iid, iss in self.issues.items():
            if iid in seen:
                continue
            src = iss["source"]
            ran = src in sources_ran and (src != "gsc" or (iss.get("url") in inspected_today))
            if iss["status"] in ACTIVE and ran:
                live_src = src in ("live", "gsc")
                self._set(iss, "technically-resolved", resolved_on=today, deployed_live=live_src,
                          **({"deployed_on": today} if live_src else {}))
                resolved.append(iid)
        # Google confirmation: a crawl after the deploy that shows no problem for this URL
        for iid, iss in self.issues.items():
            if iss["status"] == "technically-resolved" and iss.get("deployed_live") and self._google_ok(iss, inspections, sitemap_status):
                self._set(iss, "google-confirmed", confirmed_on=today)
                confirmed.append(iid)
        for iid in [i for i, s in self.issues.items() if s["status"] == "google-confirmed"
                    and days_between(s.get("confirmed_on", today), today) > CONFIRM_DROP_DAYS]:
            self.log("archived", iid)
            del self.issues[iid]
        self.meta["last_update"] = today
        return {"new": new, "reopened": reopened, "resolved": resolved, "confirmed": confirmed}

    @staticmethod
    def _google_ok(iss: dict, inspections: dict | None, sitemap_status: dict | None) -> bool:
        since = iss.get("deployed_on")
        if not since:
            return False
        if iss.get("url") and inspections and iss["url"] in inspections:
            rec = inspections[iss["url"]]
            crawl = (rec.get("lastCrawlTime") or "")[:10]
            return bool(crawl and crawl >= since and rec.get("verdict") == "PASS" and not inspection_problems(rec))
        if iss["category"] in ("sitemap", "robots") and sitemap_status:
            for s in sitemap_status.get("sitemaps", []):
                if (s.get("lastDownloaded") or "")[:10] >= since and not s.get("errors"):
                    return True
        return False

    def deployed(self) -> list[str]:
        """Called after seo-deploy-indexnow has verified the new build is live on Hostinger."""
        today, out = nkseo.today(), []
        for iid, iss in self.issues.items():
            if iss["status"] == "technically-resolved" and not iss.get("deployed_live"):
                iss.update(deployed_live=True, deployed_on=today)
                self.log("deployed", iid)
                out.append(iid)
        return out

    # ── repair selection with loop / cost guards ──
    def usage(self) -> dict:
        return self.meta.setdefault("usage", {})

    def claude_spend(self, month: str) -> float:
        return sum(v.get("claude_cost_usd", 0) for d, v in self.usage().items() if d.startswith(month))

    def select(self, open_prs: int = 0, mode: str = "fix") -> dict:
        today, lim = nkseo.today(), self.policy.get("limits", {})
        if not self.policy.get("enabled", True):
            return {"run": False, "why": "self-repair disabled in autofix-policy.json"}
        if open_prs:
            return {"run": False, "why": f"{open_prs} SEO repair PR(s) still open — waiting for them first"}
        if self.claude_spend(today[:7]) >= lim.get("monthly_budget_usd", 40):
            return {"run": False, "why": "monthly Claude budget reached"}
        runs = self.usage().get(today, {}).get("claude_runs", 0)
        if mode == "fix":
            if runs >= lim.get("claude_runs_per_day", 1):
                return {"run": False, "why": "daily Claude run limit reached"}
            cands = []
            for iss in self.issues.values():
                if iss["status"] != "open" or iss["action"] != "autofix":
                    continue
                if iss["severity"] != "critical" and not lim.get("repair_warnings", True):
                    continue
                if iss["attempts"] >= lim.get("max_attempts_per_issue", 2):
                    continue
                if iss.get("last_attempt") and days_between(iss["last_attempt"], today) < lim.get("cooldown_days", 3):
                    continue
                cands.append(iss)
            if not cands:
                return {"run": False, "why": "no repairable open issues"}
            cands.sort(key=lambda i: (i["severity"] != "critical", i["first_seen"], i["id"]))
            cat = cands[0]["category"]
            chosen = [i for i in cands if i["category"] == cat][: lim.get("max_issues_per_run", 10)]
            return {"run": True, "mode": "fix", "category": cat, "issues": chosen,
                    "auto_merge_allowed": cat in self.policy.get("auto_merge", {}).get("categories", []),
                    "branch": f"seo-fix/{today}-{cat}"}
        # proposals: only when the set of approval issues changed, at most once a week
        appr = sorted(i["id"] for i in self.issues.values() if i["status"] == "needs-approval")
        if not appr:
            return {"run": False, "why": "nothing awaiting approval"}
        h = hashlib.sha256("\n".join(appr).encode()).hexdigest()[:16]
        last = self.meta.get("proposal", {})
        if last.get("hash") == h:
            return {"run": False, "why": "approval items unchanged since last proposal"}
        if last.get("date") and days_between(last["date"], today) < 7 // max(1, lim.get("proposal_runs_per_week", 1)):
            return {"run": False, "why": "weekly proposal already prepared"}
        return {"run": True, "mode": "proposals", "category": "content", "hash": h,
                "issues": [self.issues[i] for i in appr][:40], "auto_merge_allowed": False,
                "branch": f"seo-proposal/{today}"}

    def record(self, ids: list[str], outcome: str, pr: int | None = None, cost: float = 0.0, mode: str = "fix",
               proposal_hash: str | None = None):
        today = nkseo.today()
        u = self.usage().setdefault(today, {})
        u["claude_runs"] = u.get("claude_runs", 0) + 1
        u["claude_cost_usd"] = round(u.get("claude_cost_usd", 0) + cost, 4)
        if mode == "proposals":
            self.meta["proposal"] = {"hash": proposal_hash, "date": today, "pr": pr}
            for iid in ids:
                if iid in self.issues:
                    self.issues[iid]["proposal_pr"] = pr
            return
        max_att = self.policy.get("limits", {}).get("max_attempts_per_issue", 2)
        for iid in ids:
            iss = self.issues.get(iid)
            if not iss:
                continue
            iss["attempts"] += 1
            iss["last_attempt"] = today
            self.log("attempt", iid, outcome=outcome, pr=pr)
            if outcome == "pr-opened":
                self._set(iss, "fix-proposed", pr=pr)
            elif outcome == "merged":
                self._set(iss, "technically-resolved", pr=pr, fixed_by="claude", resolved_on=today, deployed_live=False)
            elif iss["attempts"] >= max_att:
                self._set(iss, "needs-human", why=f"automatic repair {outcome} after {iss['attempts']} attempt(s)")

    def sync_prs(self, prs: dict):
        """prs: {number: {"state": "open|closed", "merged": bool}} for PRs referenced by issues."""
        today = nkseo.today()
        for iss in self.issues.values():
            n = str(iss.get("pr", ""))
            if iss["status"] != "fix-proposed" or n not in prs:
                continue
            p = prs[n]
            if p.get("merged"):
                self._set(iss, "technically-resolved", fixed_by="claude", resolved_on=today, deployed_live=False)
            elif p.get("state") == "closed":
                self._set(iss, "needs-human", why=f"repair PR #{n} closed without merging")

    def alert_gate(self, key: str, message: str, days: int = 7) -> bool:
        today = nkseo.today()
        h = hashlib.sha256(re.sub(r"https?://\S+/actions/runs/\d+", "", message).encode()).hexdigest()[:16]
        a = self.meta.setdefault("alerts", {})
        prev = a.get(key)
        if prev and prev["hash"] == h and days_between(prev["date"], today) < days:
            return False
        a[key] = {"hash": h, "date": today}
        return True

    def summary(self) -> dict:
        c: dict = {}
        for iss in self.issues.values():
            c[iss["status"]] = c.get(iss["status"], 0) + 1
        return c


def verify(request: dict, validate: dict | None, content: dict | None) -> list[str]:
    """Which of the requested issues are still detectable in the patched build (local checks only;
    live / Google issues are confirmed after the deploy)."""
    found = set()
    if validate is not None:
        found |= {f"{f['code']}|{f['where']}" for f in from_validate(validate)}
    if content is not None:
        found |= {f"{f['code']}|{f['where']}" for f in from_content(content)}
    left = []
    for i in request.get("issues", []):
        if i["source"] == "local" and validate is not None and i["id"] in found:
            left.append(i["id"])
        elif i["source"] == "content" and content is not None and i["id"] in found:
            left.append(i["id"])
    return left


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["update", "select", "record", "sync-prs", "deployed", "alert-gate", "summary", "verify"])
    ap.add_argument("arg", nargs="?")
    ap.add_argument("--state", required=True)
    ap.add_argument("--validate"); ap.add_argument("--live"); ap.add_argument("--gsc"); ap.add_argument("--content")
    ap.add_argument("--out"); ap.add_argument("--open-prs", type=int, default=0); ap.add_argument("--mode", default="fix")
    ap.add_argument("--ids", default=""); ap.add_argument("--outcome"); ap.add_argument("--pr", type=int)
    ap.add_argument("--cost", type=float, default=0.0); ap.add_argument("--hash")
    ap.add_argument("--request", help="repair-request.json: take ids, mode and hash from it")
    ap.add_argument("--key"); ap.add_argument("--message"); ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    t = Tracker(Path(a.state))
    if a.cmd == "update":
        findings, ran = [], set()
        insp, inspected, sm = nkseo.load_json(Path(a.state) / "inspections.json", {}), set(), None
        if a.validate and Path(a.validate).exists():
            findings += from_validate(nkseo.load_json(Path(a.validate), {})); ran.add("local")
        if a.live and Path(a.live).exists():
            findings += from_live(nkseo.load_json(Path(a.live), {})); ran.add("live")
        if a.content and Path(a.content).exists():
            findings += from_content(nkseo.load_json(Path(a.content), {})); ran.add("content")
        if a.gsc and Path(a.gsc).exists():
            g = nkseo.load_json(Path(a.gsc), {})
            if g.get("available"):
                inspected = set(g.get("inspection", {}).get("urls", []))
                if inspected:
                    findings += from_inspections(insp, list(inspected)); ran.add("gsc")
                if g.get("performance"):
                    findings += from_performance(g["performance"]); ran.add("perf")
                sm = g.get("sitemaps")
        r = t.update(findings, ran, insp, inspected, sm)
        t.save()
        print(json.dumps({k: len(v) for k, v in r.items()} | {"sources": sorted(ran)}))
        if a.out:
            nkseo.write_json(Path(a.out), r)
    elif a.cmd == "select":
        r = t.select(a.open_prs, a.mode)
        nkseo.write_json(Path(a.out or "repair-request.json"), r)
        print(("RUN " + r["category"] + f" ({len(r['issues'])} issue(s))") if r["run"] else "SKIP: " + r["why"])
    elif a.cmd == "record":
        ids, mode, h = [i for i in a.ids.split(",") if i], a.mode, a.hash
        if a.request:
            req = nkseo.load_json(Path(a.request), {})
            ids, mode, h = [i["id"] for i in req.get("issues", [])], req.get("mode", mode), req.get("hash")
        t.record(ids, a.outcome, a.pr, a.cost, mode, h)
        t.save()
    elif a.cmd == "sync-prs":
        t.sync_prs(nkseo.load_json(Path(a.arg), {}))
        t.save()
    elif a.cmd == "deployed":
        print(f"{len(t.deployed())} fixed issue(s) now verified live")
        t.save()
    elif a.cmd == "verify":
        left = verify(nkseo.load_json(Path(a.request), {}), nkseo.load_json(Path(a.validate), {}) if a.validate else None,
                      nkseo.load_json(Path(a.content), {}) if a.content else None)
        print("all targeted issues fixed" if not left else "still present: " + ", ".join(left))
        sys.exit(1 if left else 0)
    elif a.cmd == "alert-gate":
        ok = t.alert_gate(a.key, a.message)
        t.save()
        sys.exit(0 if ok else 1)
    elif a.cmd == "summary":
        s = t.summary()
        print(json.dumps(s) if a.json else "\n".join(f"{k}: {v}" for k, v in sorted(s.items())))


if __name__ == "__main__":
    main()
