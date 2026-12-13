"""Tests for the self-monitoring / self-repair layer:
issue tracker lifecycle + guards, Google inspection mapping, inspection scheduling and quota,
sitemap resubmission decision, PR risk classification, reports and repair prompts."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import nkseo  # noqa: E402
import issue_tracker as it  # noqa: E402
import gsc  # noqa: E402
import pr_risk  # noqa: E402
import status_report  # noqa: E402
import repair_prompt  # noqa: E402

POLICY = it.load_policy()
U = nkseo.BASE_URL


def day(d):
    os.environ["NK_TODAY"] = d


def f(code, where, sev="critical", source="local", detail=""):
    return {"code": code, "where": where, "severity": sev, "source": source, "detail": detail}


class TrackerTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.st = Path(self.tmp.name)
        day("2026-12-01")

    def tearDown(self):
        self.tmp.cleanup()
        os.environ.pop("NK_TODAY", None)

    def t(self, policy=None):
        return it.Tracker(self.st, policy or json.loads(json.dumps(POLICY)))

    def test_full_lifecycle_to_google_confirmed(self):
        t = self.t()
        r = t.update([f("missing-title", "/a")], {"local"})
        self.assertEqual(r["new"], ["missing-title|/a"])
        iss = t.issues["missing-title|/a"]
        self.assertEqual((iss["status"], iss["category"], iss["url"]), ("open", "titles-meta", U + "/a"))
        sel = t.select()
        self.assertTrue(sel["run"]) ; self.assertTrue(sel["auto_merge_allowed"])
        t.record([iss["id"]], "pr-opened", pr=7, cost=1.25)
        self.assertEqual(iss["status"], "fix-proposed")
        t.sync_prs({"7": {"state": "closed", "merged": True}})
        self.assertEqual(iss["status"], "technically-resolved")
        self.assertFalse(iss["deployed_live"])
        day("2026-12-02")
        self.assertEqual(t.deployed(), [iss["id"]])
        # Google crawled BEFORE the deploy → not confirmed
        old = {U + "/a": {"verdict": "PASS", "lastCrawlTime": "2026-11-30T10:00:00Z"}}
        t.update([], {"local"}, old)
        self.assertEqual(iss["status"], "technically-resolved")
        day("2026-12-05")
        new = {U + "/a": {"verdict": "PASS", "lastCrawlTime": "2026-12-04T10:00:00Z"}}
        r = t.update([], {"local"}, new)
        self.assertEqual(r["confirmed"], [iss["id"]])
        self.assertEqual(iss["status"], "google-confirmed")
        t.save()
        self.assertTrue((self.st / "issues.json").exists())
        self.assertIn('"event": "attempt"', (self.st / "issue-log.jsonl").read_text())

    def test_absence_only_counts_when_source_ran(self):
        t = self.t()
        t.update([f("live-noindex", "/b", source="live")], {"live"})
        t.update([], {"local"})                      # live check did not run
        self.assertEqual(t.issues["live-noindex|/b"]["status"], "open")
        t.update([], {"live", "local"})
        self.assertEqual(t.issues["live-noindex|/b"]["status"], "technically-resolved")
        self.assertTrue(t.issues["live-noindex|/b"]["deployed_live"])   # seen fixed on production

    def test_gsc_issue_needs_reinspection_to_resolve(self):
        t = self.t()
        t.update([f("gsc-noindex", "/c", source="gsc")], {"gsc"}, inspected_today={U + "/c"})
        t.update([], {"gsc"}, inspected_today={U + "/other"})
        self.assertEqual(t.issues["gsc-noindex|/c"]["status"], "open")
        t.update([], {"gsc"}, inspected_today={U + "/c"})
        self.assertEqual(t.issues["gsc-noindex|/c"]["status"], "technically-resolved")

    def test_regression_after_claude_fix_goes_to_human(self):
        t = self.t()
        t.update([f("missing-title", "/a")], {"local"})
        t.record(["missing-title|/a"], "merged", pr=3)
        t.update([f("missing-title", "/a")], {"local"})
        iss = t.issues["missing-title|/a"]
        self.assertEqual(iss["status"], "needs-human")
        self.assertEqual(iss["regressions"], 1)
        self.assertFalse(t.select()["run"])          # never auto-repaired again (no loop)

    def test_regression_without_claude_reopens(self):
        t = self.t()
        t.update([f("missing-title", "/a")], {"local"})
        t.update([], {"local"})
        t.update([f("missing-title", "/a")], {"local"})
        self.assertEqual(t.issues["missing-title|/a"]["status"], "open")

    def test_content_problems_need_approval_and_are_never_auto_fixed(self):
        t = self.t()
        t.update(it.from_content({"thin": [{"slug": "x-ns"}], "near_duplicates": [{"a": 1}],
                                  "cannibalisation": [{"pages": ["/p1", "/p2"]}], "orphans": []}), {"content"})
        self.assertTrue(all(i["status"] == "needs-approval" for i in t.issues.values()))
        self.assertFalse(t.select()["run"])
        p = t.select(mode="proposals")
        self.assertTrue(p["run"]); self.assertFalse(p["auto_merge_allowed"])
        t.record([i["id"] for i in p["issues"]], "pr-opened", pr=9, mode="proposals", proposal_hash=p["hash"])
        self.assertFalse(t.select(mode="proposals")["run"])        # unchanged → no new Claude run

    def test_guards(self):
        t = self.t()
        t.update([f("missing-title", "/a"), f("broken-internal-link", "/z", "warning")], {"local"})
        self.assertFalse(t.select(open_prs=1)["run"])
        sel = t.select()
        self.assertEqual(sel["category"], "titles-meta")          # critical first, one category per run
        t.record([i["id"] for i in sel["issues"]], "failed")
        self.assertIn("daily", t.select()["why"])                  # 1 run per day
        day("2026-12-02")
        self.assertEqual(t.select()["category"], "broken-links")   # titles-meta in cooldown
        day("2026-12-05")
        t.record(["missing-title|/a"], "failed")                    # 2nd failed attempt
        self.assertEqual(t.issues["missing-title|/a"]["status"], "needs-human")
        day("2026-12-20")
        pol = json.loads(json.dumps(POLICY)); pol["limits"]["monthly_budget_usd"] = 1
        t2 = it.Tracker(self.st, pol); t2.issues, t2.meta = t.issues, t.meta
        t2.meta["usage"]["2026-12-19"] = {"claude_runs": 1, "claude_cost_usd": 2.0}
        self.assertIn("budget", t2.select()["why"])
        pol["enabled"] = False
        self.assertIn("disabled", t2.select()["why"])

    def test_warnings_can_be_excluded(self):
        pol = json.loads(json.dumps(POLICY)); pol["limits"]["repair_warnings"] = False
        t = self.t(pol)
        t.update([f("duplicate-title", "/a", "warning")], {"local"})
        self.assertFalse(t.select()["run"])

    def test_alert_gate_dedupes(self):
        t = self.t()
        self.assertTrue(t.alert_gate("live", "noindex on /a https://github.com/x/actions/runs/1"))
        self.assertFalse(t.alert_gate("live", "noindex on /a https://github.com/x/actions/runs/2"))
        self.assertTrue(t.alert_gate("live", "noindex on /b"))
        day("2026-12-09")
        self.assertTrue(t.alert_gate("live", "noindex on /b"))      # re-sent after a week

    def test_verify(self):
        req = {"issues": [{"id": "missing-title|/a", "source": "local"}, {"id": "orphan-page|/o", "source": "content"}]}
        self.assertEqual(it.verify(req, {"issues": []}, {"orphans": []}), [])
        left = it.verify(req, {"issues": [{"code": "missing-title", "where": "/a", "severity": "critical"}]}, {"orphans": ["/o"]})
        self.assertEqual(sorted(left), ["missing-title|/a", "orphan-page|/o"])

    def test_live_issue_codes(self):
        self.assertEqual(it.live_code(U + "/x", "noindex"), "live-noindex")
        self.assertEqual(it.live_code(U + "/x", "HTTP 301 -> /y"), "live-redirect")
        self.assertEqual(it.live_code(U + "/x", "HTTP 404"), "live-http-error")
        self.assertEqual(it.live_code("deployment", "live build x"), "live-deploy")
        self.assertEqual(it.from_live({"issues": [{"severity": "critical", "where": U + "/x", "detail": "noindex"}]})[0]["where"], "/x")


class InspectionTest(unittest.TestCase):
    def test_problem_mapping(self):
        p = lambda **k: [c for c, _ in it.inspection_problems(k)]
        self.assertEqual(p(verdict="PASS"), [])
        self.assertEqual(p(verdict="FAIL", indexingState="BLOCKED_BY_META_TAG"), ["gsc-noindex"])
        self.assertEqual(p(verdict="FAIL", pageFetchState="SOFT_404"), ["gsc-soft-404"])
        self.assertEqual(p(robotsTxtState="DISALLOWED"), ["gsc-robots-blocked"])
        self.assertEqual(p(verdict="PASS", googleCanonical=U + "/a", userCanonical=U + "/b"), ["gsc-canonical-mismatch"])
        self.assertEqual(p(verdict="NEUTRAL", coverageState="Crawled - currently not indexed"), ["gsc-not-indexed"])
        self.assertEqual(p(verdict="PASS", richResultsVerdict="FAIL"), ["gsc-structured-data"])
        found = it.from_inspections({U + "/a": {"verdict": "NEUTRAL", "coverageState": "Discovered - currently not indexed"}})
        self.assertEqual(it.category_of(found[0]["code"], POLICY), ("content", "approval"))

    def test_plan_daily_weekly_fixed(self):
        day("2026-12-10")
        ps = {U + f"/p{i}": {"lastmod": "2026-12-01"} for i in range(30)}
        ps[U + "/new"] = {"lastmod": "2026-12-09"}
        hist = {u: {"inspected": "2026-12-05", "verdict": "PASS"} for u in ps}
        del hist[U + "/new"]
        hist[U + "/p3"]["verdict"] = "NEUTRAL"
        hist[U + "/p7"]["inspected"] = "2026-11-01"
        issues = {"x": {"url": U + "/p5", "status": "technically-resolved", "deployed_live": True}}
        gs = {}
        d = gsc.plan_inspections("daily", ps, hist, issues, gs, budget=6, rotate=3)
        self.assertEqual(d[:2], [U + "/p5", U + "/new"])          # fixed first, then new
        self.assertEqual(set(d[2:4]), {U + "/p7", U + "/p3"})     # modified since inspection + problem
        self.assertEqual(len(d), 6)
        self.assertEqual(gs["inspect_cursor"], 3)
        self.assertEqual(len(gsc.plan_inspections("daily", ps, hist, issues, {}, budget=2)), 2)
        w = gsc.plan_inspections("weekly", ps, hist, issues, {}, budget=100)
        self.assertEqual(len(w), 31); self.assertEqual(w[0], U + "/new"); self.assertEqual(w[1], U + "/p7")
        self.assertEqual(gsc.plan_inspections("fixed", ps, hist, issues, {}, budget=100), [U + "/p5"])

    def test_sitemap_resubmit_decision(self):
        day("2026-12-10")
        a = {U + "/": {"lastmod": "2026-12-01"}}
        b = {U + "/": {"lastmod": "2026-12-09"}}
        self.assertNotEqual(gsc.sitemap_hash(a), gsc.sitemap_hash(b))          # lastmod change counts
        self.assertEqual(gsc.sitemap_hash(a), gsc.sitemap_hash(dict(a)))
        gs = {"sitemap_url_set": gsc.sitemap_hash(a), "sitemap_submitted_on": "2026-12-01"}
        self.assertFalse(gsc.should_submit_sitemap(True, gs, gsc.sitemap_hash(a)))  # unchanged
        self.assertTrue(gsc.should_submit_sitemap(True, gs, gsc.sitemap_hash(b)))   # changed
        self.assertTrue(gsc.should_submit_sitemap(False, gs, gsc.sitemap_hash(a)))  # not listed in GSC
        gs["sitemap_submitted_on"] = "2026-12-10"
        self.assertFalse(gsc.should_submit_sitemap(True, gs, gsc.sitemap_hash(b)))  # max once a day

    def test_inspect_history_quota_usage(self):
        day("2026-12-10")
        with tempfile.TemporaryDirectory() as d:
            st = Path(d)
            urls = sorted(nkseo.load_json(nkseo.ROOT / "scripts/seo/state/page-state.json", {}))[:3]
            nkseo.write_json(st / "inspections.json", {urls[0]: {"inspected": "2026-12-01", "verdict": "PASS", "problems": []}})

            class R:
                def __init__(s, code, data=None): s.status_code, s._d = code, data or {}
                def json(s): return s._d

            class Fake:
                def __init__(s): s.n = 0
                def post(s, url, json=None):
                    s.n += 1
                    if s.n == 3:
                        return R(429)
                    return R(200, {"inspectionResult": {"indexStatusResult": {
                        "verdict": "FAIL", "coverageState": "Excluded by ‘noindex’ tag", "indexingState": "BLOCKED_BY_META_TAG",
                        "lastCrawlTime": "2026-12-09T00:00:00Z"}}})
            gsc.PACE = 0
            res = gsc.inspect(Fake(), "sc-domain:x", st, per_run=0, mode="weekly")
            self.assertEqual(res["errors"], 1)                 # stopped at the 429
            self.assertEqual(len(res["urls"]), 2)
            hist = nkseo.load_json(st / "inspections.json", {})
            self.assertEqual(hist[res["urls"][0]]["problems"], ["gsc-noindex"])
            self.assertTrue((st / "inspection-changes.jsonl").read_text().strip())
            self.assertEqual(gsc.used_today(st, "urlInspection"), 3)
            nkseo.write_json(st / "api-usage.json", {"2026-12-10": {"urlInspection": 1990}})
            self.assertEqual(gsc.inspect(Fake(), "sc-domain:x", st, mode="weekly")["planned"], 0)  # quota respected


class RiskTest(unittest.TestCase):
    PAGE = ('<html><head><title>T</title><link rel="canonical" href="https://novakingdomrentals.com/a">'
            '<meta name="description" content="D"></head><body><h1>Bouncy castle rental</h1>'
            '<p>{body}</p></body></html>')

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        g = lambda *a: subprocess.run(["git", *a], cwd=self.root, check=True, capture_output=True)
        self.g = g
        g("init", "-q"); g("config", "user.email", "t@example.com"); g("config", "user.name", "t")
        (self.root / "a").mkdir()
        self.body = " ".join(f"word{i}" for i in range(120)) + " A 50% deposit confirms your date."
        (self.root / "a/index.html").write_text(self.PAGE.format(body=self.body))
        (self.root / ".htaccess").write_text("RewriteEngine On\n")
        (self.root / "data").mkdir()
        (self.root / "data/products.json").write_text('[{"price": 100}]')
        g("add", "-A"); g("commit", "-qm", "base")

    def tearDown(self):
        self.tmp.cleanup()

    def risk(self, cat="titles-meta"):
        return pr_risk.classify("HEAD", cat, self.root, POLICY)

    def edit(self, old, new, path="a/index.html"):
        p = self.root / path
        p.write_text(p.read_text().replace(old, new))

    def test_small_title_fix_is_low_risk(self):
        self.edit("<title>T</title>", "<title>Bouncy Castle Rental | Nova Kingdom Rentals</title>")
        r = self.risk()
        self.assertTrue(r["auto_merge"], r["reasons"])

    def test_category_not_approved(self):
        self.edit("<title>T</title>", "<title>T2</title>")
        self.assertFalse(self.risk("redirects")["auto_merge"])

    def test_price_and_policy_changes_need_approval(self):
        self.edit("50% deposit", "30% deposit")
        self.assertFalse(self.risk()["auto_merge"])
        self.edit("word5", "only $99 today")
        self.assertTrue(any("sensitive" in x for x in self.risk()["reasons"]))

    def test_protected_files_deletions_canonical_noindex_rewrite(self):
        (self.root / ".htaccess").write_text("RewriteEngine On\nRewriteRule ^x/?$ /a [R=301,L]\n")
        self.assertTrue(any(".htaccess" in x for x in self.risk()["reasons"]))
        self.g("checkout", "-q", "--", ".htaccess")
        (self.root / "data/products.json").unlink()
        self.assertTrue(any("deletes" in x for x in self.risk()["reasons"]))
        self.g("checkout", "-q", "--", "data/products.json")
        self.edit("novakingdomrentals.com/a", "novakingdomrentals.com/b")
        self.assertTrue(any("canonical" in x for x in self.risk()["reasons"]))
        self.g("checkout", "-q", "--", "a/index.html")
        self.edit("<title>T</title>", '<title>T</title><meta name="robots" content="noindex">')
        self.assertTrue(any("noindex" in x for x in self.risk()["reasons"]))
        self.g("checkout", "-q", "--", "a/index.html")
        self.edit(self.body, " ".join(f"other{i}" for i in range(120)))
        self.assertTrue(any("rewrite" in x for x in self.risk()["reasons"]))

    def test_no_changes(self):
        self.assertEqual(self.risk()["risk"], "none")


class ReportPromptTest(unittest.TestCase):
    def test_status_report_and_prompt(self):
        day("2026-12-10")
        with tempfile.TemporaryDirectory() as d:
            st = Path(d)
            t = it.Tracker(st)
            t.update([f("missing-title", "/a"), f("thin-content", "site", "warning", "content")], {"local", "content"})
            t.record(["missing-title|/a"], "merged", pr=12, cost=0.5)
            t.deployed()
            t.save()
            md = status_report.build(st, st, "daily")
            for s in ("Google index status", "New problems", "Automatic repairs", "waiting for Google",
                      "Waiting for the owner", "API usage", "Validate fix", "search-console/inspect?resource_id="):
                self.assertIn(s, md)
            self.assertIn("$0.50", md)
            req = {"mode": "fix", "category": "titles-meta", "issues": [t.issues["missing-title|/a"]]}
            p = repair_prompt.build(req, st)
            self.assertIn("ROOT CAUSE", p); self.assertIn("missing-title", p); self.assertIn("Never change prices", p)
            pp = repair_prompt.build({"mode": "proposals", "category": "content", "issues": [t.issues["thin-content|site"]]}, st)
            self.assertIn("do not change any website file", pp)
        os.environ.pop("NK_TODAY", None)


if __name__ == "__main__":
    unittest.main()
