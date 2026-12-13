"""Scenario tests for the SEO automation (stdlib unittest, no network).

A tiny fake site is built in a temp directory; a fake "production" serves whatever was
last "deployed" from it; a fake IndexNow endpoint records submissions.

Run: python3 -m unittest discover -s scripts/seo/tests -v
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import nkseo  # noqa: E402
import build_sitemap  # noqa: E402
import validate_site  # noqa: E402
import indexnow  # noqa: E402

B = nkseo.BASE_URL


def page_html(path, title, body, noindex=False, canonical=None):
    canon = canonical if canonical is not None else (B + ("/" if path == "/" else path))
    robots = '<meta name="robots" content="noindex, follow" />' if noindex else ""
    return (f'<!doctype html><html><head><meta charset="utf-8" /><meta name="viewport" content="width=device-width" />'
            f'<title>{title}</title><meta name="description" content="{title} description" />{robots}'
            f'<link rel="canonical" href="{canon}" /><meta property="og:image" content="{B}/x.jpg" />'
            f'<script type="application/ld+json">{{"@type":"WebPage","name":"{title}"}}</script>'
            f'<script src="/assets/app.js?v=1"></script></head>'
            f'<body><div id="root"><h1>{title}</h1><p>{body}</p></div></body></html>')


class Site:
    def __init__(self):
        self.root = Path(tempfile.mkdtemp())
        r = self.root
        (r / "assets").mkdir()
        (r / "assets" / "app.js").write_text("//")
        (r / "assets" / "route-data.mjs").write_text("//")
        (r / "robots.txt").write_text(f"User-agent: *\nAllow: /\n\nSitemap: {B}/sitemap.xml\n")
        (r / ".htaccess").write_text("RewriteEngine On\n")
        (r / "scripts" / "seo").mkdir(parents=True)
        (r / "scripts" / "seo" / "indexnow.json").write_text(json.dumps(
            {"key": "k" * 32, "keyLocation": f"{B}/{'k'*32}.txt", "host": "novakingdomrentals.com", "endpoint": "https://api.indexnow.org/indexnow"}))
        (r / ("k" * 32 + ".txt")).write_text("k" * 32)
        (r / "data" / "seo").mkdir(parents=True)
        self.products = [{"slug": "crown-dash", "name": "Crown Dash", "price": "$349", "image": "/images/dash.jpg"}]
        self.seo = [{"slug": "party-rentals-lunenburg-ns", "h1": "Party Rentals in Lunenburg NS"}]
        (r / "images").mkdir()
        (r / "images" / "dash.jpg").write_text("x")
        self.write_data()
        self.put("/", "Home", "Welcome")
        self.put("/rentals/crown-dash", "Crown Dash $349", "Price $349")
        self.put("/party-rentals-lunenburg-ns", "Party Rentals in Lunenburg NS", "Lunenburg town page")

    def write_data(self):
        (self.root / "data" / "products.json").write_text(json.dumps(self.products))
        (self.root / "data" / "seoPages.json").write_text(json.dumps(self.seo))
        for p in self.seo:
            (self.root / "data" / "seo" / f"{p['slug']}.json").write_text(json.dumps(p))

    def put(self, path, title, body, **kw):
        f = nkseo.file_for_path(self.root, path)
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(page_html(path, title, body, **kw))

    def rm(self, path):
        shutil.rmtree(nkseo.file_for_path(self.root, path).parent)

    def build(self, day):
        os.environ["NK_TODAY"] = day
        return build_sitemap.build(self.root, write=True)


class FakeHttp:
    """Production = files copied at the last deploy(). IndexNow responses are scripted."""

    def __init__(self, site: Site):
        self.site = site
        self.live = None
        self.posts = []
        self.post_codes = []

    def deploy(self):
        self.live = Path(tempfile.mkdtemp())
        shutil.copytree(self.site.root, self.live, dirs_exist_ok=True)

    def get(self, url, follow=False):
        path = url.replace(B, "").split("?")[0] or "/"
        if self.live is None:
            return 404, {}, ""
        rules = nkseo.redirect_rules(self.live)
        if path.rstrip("/") in rules and not follow:
            return 301, {"Location": rules[path.rstrip("/")]}, ""
        f = self.live / path.lstrip("/")
        if f.is_dir():
            f = f / "index.html"
        if f.exists():
            return 200, {}, f.read_text()
        return 404, {}, "Not found"

    def post_json(self, url, payload):
        code = self.post_codes.pop(0) if self.post_codes else 200
        self.posts.append((code, list(payload["urlList"])))
        return code, ""


def submitted(http):
    return [u for code, urls in http.posts if code in (200, 202) for u in urls]


class Scenarios(unittest.TestCase):
    def setUp(self):
        self.site = Site()
        self.site.build("2026-12-01")
        self.http = FakeHttp(self.site)
        self.state = indexnow.State(Path(tempfile.mkdtemp()))
        # baseline: everything already announced once
        indexnow.plan(self.site.root, self.state)
        self.state.submitted = {u: s["fp"] for u, s in nkseo.load_json(self.site.root / "scripts/seo/state/page-state.json", {}).items()}
        self.state.pending = {}
        self.http.deploy()

    def run_indexnow(self, timeout=0):
        return indexnow.run(self.site.root, self.state, http=self.http, timeout=timeout, interval=0)

    def lastmod(self, path):
        return nkseo.load_json(self.site.root / "scripts/seo/state/page-state.json", {})[B + path]["lastmod"]

    # 1. a new inflatable product is added
    def test_01_new_product(self):
        self.site.products.append({"slug": "crown-safari", "name": "Crown Safari", "price": "$449", "image": "/images/dash.jpg"})
        self.site.write_data()
        self.site.put("/rentals/crown-safari", "Crown Safari $449", "Price $449")
        r = self.site.build("2026-12-05")
        self.assertIn(B + "/rentals/crown-safari", r["added"])
        self.assertEqual(self.lastmod("/rentals/crown-safari"), "2026-12-05")
        self.assertEqual(self.lastmod("/rentals/crown-dash"), "2026-12-01")  # unchanged page keeps date
        self.http.deploy()
        self.run_indexnow()
        self.assertEqual(submitted(self.http), [B + "/rentals/crown-safari"])

    # 2. an existing product price changes
    def test_02_price_change(self):
        self.site.put("/rentals/crown-dash", "Crown Dash $369", "Price $369")
        r = self.site.build("2026-12-06")
        self.assertEqual(r["updated"], [B + "/rentals/crown-dash"])
        self.assertEqual(self.lastmod("/rentals/crown-dash"), "2026-12-06")
        self.http.deploy()
        self.run_indexnow()
        self.assertEqual(submitted(self.http), [B + "/rentals/crown-dash"])

    # 3. a new city page is published
    def test_03_new_city_page(self):
        self.site.seo.append({"slug": "party-rentals-chester-ns", "h1": "Party Rentals in Chester NS"})
        self.site.write_data()
        self.site.put("/party-rentals-chester-ns", "Party Rentals in Chester NS", "Chester page")
        self.site.build("2026-12-07")
        self.http.deploy()
        self.run_indexnow()
        self.assertEqual(submitted(self.http), [B + "/party-rentals-chester-ns"])

    # 4. an existing city page changes
    def test_04_city_page_changes(self):
        self.site.put("/party-rentals-lunenburg-ns", "Party Rentals in Lunenburg NS", "New local details")
        self.site.build("2026-12-08")
        self.http.deploy()
        self.run_indexnow()
        self.assertEqual(submitted(self.http), [B + "/party-rentals-lunenburg-ns"])

    # 5. a page is removed
    def test_05_page_removed(self):
        self.site.seo = []
        self.site.write_data()
        (self.site.root / "data/seo/party-rentals-lunenburg-ns.json").unlink()
        self.site.rm("/party-rentals-lunenburg-ns")
        r = self.site.build("2026-12-09")
        self.assertIn(B + "/party-rentals-lunenburg-ns", r["removed"])
        self.assertNotIn("party-rentals-lunenburg-ns", (self.site.root / "sitemap.xml").read_text())
        self.http.deploy()
        self.run_indexnow()
        self.assertEqual(submitted(self.http), [B + "/party-rentals-lunenburg-ns"])  # announced as gone (404)
        self.assertEqual(self.state.submitted[B + "/party-rentals-lunenburg-ns"], "removed")

    # 6. a page becomes redirected
    def test_06_page_redirected(self):
        self.site.seo = []
        self.site.write_data()
        (self.site.root / "data/seo/party-rentals-lunenburg-ns.json").unlink()
        (self.site.root / ".htaccess").write_text("RewriteEngine On\n  RewriteRule ^party-rentals-lunenburg-ns/?$ /rentals/crown-dash [R=301,L]\n")
        r = self.site.build("2026-12-09")
        self.assertIn(B + "/party-rentals-lunenburg-ns", r["removed"])      # redirected URLs leave the sitemap
        self.assertEqual(r["excluded"].get("/party-rentals-lunenburg-ns"), "redirected")
        self.http.deploy()
        self.run_indexnow()
        self.assertEqual(submitted(self.http), [B + "/party-rentals-lunenburg-ns"])

    # 7. README-only change -> nothing submitted, no dates change
    def test_07_readme_only(self):
        (self.site.root / "README.md").write_text("docs")
        r = self.site.build("2026-12-10")
        self.assertEqual((r["added"], r["updated"], r["removed"]), ([], [], []))
        self.assertEqual(self.lastmod("/"), "2026-12-01")
        self.http.deploy()
        res = self.run_indexnow()
        self.assertEqual(res["status"], "nothing-to-submit")
        self.assertEqual(self.http.posts, [])

    # 8. deployment fails / not live -> nothing submitted, change kept for retry
    def test_08_deployment_fails(self):
        self.site.put("/rentals/crown-dash", "Crown Dash $379", "Price $379")
        self.site.build("2026-12-11")
        res = self.run_indexnow()  # no deploy() -> production still has the old build marker
        self.assertEqual(res["status"], "deployment-not-live")
        self.assertEqual(self.http.posts, [])
        self.assertIn(B + "/rentals/crown-dash", self.state.pending)
        self.http.deploy()  # later the deploy lands; the retry submits it
        res = self.run_indexnow()
        self.assertEqual(submitted(self.http), [B + "/rentals/crown-dash"])
        self.assertEqual(self.state.pending, {})

    # 9. IndexNow request fails -> retried, then kept pending; next run succeeds
    def test_09_indexnow_fails(self):
        self.site.put("/rentals/crown-dash", "Crown Dash $389", "Price $389")
        self.site.build("2026-12-12")
        self.http.deploy()
        self.http.post_codes = [500, 503, 429, 500]
        indexnow.time.sleep = lambda s: None
        res = self.run_indexnow()
        self.assertEqual(res["status"], "submission-errors")
        self.assertEqual(len(self.http.posts), 4)  # retried with backoff
        self.assertIn(B + "/rentals/crown-dash", self.state.pending)
        self.http.post_codes = [202]
        res = self.run_indexnow()
        self.assertEqual(res["status"], "ok")
        self.assertEqual(self.state.pending, {})

    # 10. a deployment introduces an accidental noindex -> critical, blocked
    def test_10_accidental_noindex(self):
        self.site.put("/party-rentals-lunenburg-ns", "Party Rentals in Lunenburg NS", "Lunenburg town page", noindex=True)
        self.site.build("2026-12-12")
        r = validate_site.validate(self.site.root)
        codes = {i["code"] for i in r["issues"] if i["severity"] == "critical"}
        self.assertIn("page-not-indexable", codes)
        # and a stale noindexed page live is never submitted as updated
        self.http.deploy()
        self.run_indexnow()
        self.assertNotIn(B + "/party-rentals-lunenburg-ns", [u for u in submitted(self.http) if self.state.submitted.get(u) != "removed"])

    # 11. the sitemap becomes invalid -> critical
    def test_11_sitemap_invalid(self):
        (self.site.root / "sitemap.xml").write_text("<urlset><url><loc>broken")
        r = validate_site.validate(self.site.root)
        self.assertIn("sitemap-invalid", {i["code"] for i in r["issues"] if i["severity"] == "critical"})

    # 12. website data fails to load -> missing page data is critical; production check
    #     never submits a page whose live copy is broken (no fp / 404)
    def test_12_data_fails(self):
        (self.site.root / "data/seo/party-rentals-lunenburg-ns.json").unlink()
        r = validate_site.validate(self.site.root)
        self.assertIn("seo-data-missing", {i["code"] for i in r["issues"] if i["severity"] == "critical"})
        self.site.put("/party-rentals-lunenburg-ns", "Party Rentals in Lunenburg NS", "updated text")
        self.site.build("2026-12-13")
        self.http.deploy()
        (self.http.live / "party-rentals-lunenburg-ns" / "index.html").unlink()  # live page broken
        res = self.run_indexnow()
        self.assertEqual(submitted(self.http), [])
        self.assertIn(B + "/party-rentals-lunenburg-ns", self.state.pending)

    def test_new_key_awaiting_verification(self):
        self.site.put("/rentals/crown-dash", "Crown Dash $399", "Price $399")
        self.site.build("2026-12-14")
        self.http.deploy()
        orig = self.http.post_json
        self.http.post_json = lambda url, payload: (403, '{"errorCode":"SiteVerificationNotCompleted"}')
        res = self.run_indexnow()
        self.assertEqual(res["status"], "awaiting-key-verification")
        self.assertIn(B + "/rentals/crown-dash", self.state.pending)
        self.http.post_json = orig
        self.assertEqual(self.run_indexnow()["status"], "ok")

    def test_idempotent_rebuild(self):
        before = (self.site.root / "sitemap.xml").read_text()
        r = self.site.build("2026-12-20")
        self.assertEqual(r["out_of_date"], [])
        self.assertEqual((self.site.root / "sitemap.xml").read_text(), before)


if __name__ == "__main__":
    unittest.main()
