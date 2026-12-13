#!/usr/bin/env python3
"""Deployment-aware IndexNow submissions for novakingdomrentals.com (free; Bing,
Yandex, Seznam, Naver… share submissions through api.indexnow.org).

Flow (run by .github/workflows/seo-deploy-indexnow.yml after every push to main, and
retried by the daily workflow):
  1. plan   – compare each page's content fingerprint (scripts/seo/state/page-state.json,
              built with the site) with the last *successfully submitted* fingerprint
              (state branch). Only new, changed or removed URLs become pending.
              A README/script-only commit changes no fingerprints -> nothing to submit.
  2. wait   – poll https://novakingdomrentals.com/nk-build.json (cache-busted) until it
              shows this build's fingerprint, i.e. Hostinger has actually deployed it.
  3. verify – the live sitemap lists the new URLs; each changed page is live with the
              expected <meta name="nk-fp"> (robust to compression/minification) and no
              noindex; removed pages answer 404/410 or redirect; the key file is live.
  4. submit – only verified URLs, batches of <=1,000, 200/202 = success, retries with
              backoff on 429/5xx/network errors. Failures stay pending for the next run.
  5. record – submitted.json / pending.json / log.jsonl in the state directory.

Usage:
  python3 scripts/seo/indexnow.py --state DIR plan
  python3 scripts/seo/indexnow.py --state DIR run [--timeout 1800] [--dry-run]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nkseo  # noqa: E402

UA = "NovaKingdomRentals-SEO-Automation/1.0 (+https://novakingdomrentals.com)"
BATCH = 1000
PACE = float(os.environ.get("NK_VERIFY_PACE", "0.3"))


class Http:
    """Tiny urllib wrapper (swappable in tests)."""

    def get(self, url: str, follow: bool = False):
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        opener = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Cache-Control": "no-cache", "Accept-Encoding": "identity"})
        try:
            with opener.open(req, timeout=30) as r:
                return r.status, dict(r.headers), r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers or {}), (e.read() or b"").decode("utf-8", "replace")
        except Exception as e:  # network error
            return 0, {}, str(e)

    def post_json(self, url: str, payload: dict):
        req = urllib.request.Request(url, data=json.dumps(payload).encode(), method="POST",
                                     headers={"User-Agent": UA, "Content-Type": "application/json; charset=utf-8"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.status, r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as e:
            return e.code, (e.read() or b"").decode("utf-8", "replace")
        except Exception as e:
            return 0, str(e)


def bust(url: str) -> str:
    return url + ("&" if "?" in url else "?") + "nkcheck=" + str(int(time.time()))


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class State:
    def __init__(self, d: Path):
        self.dir = d
        d.mkdir(parents=True, exist_ok=True)
        self.initialised = (d / "submitted.json").exists()
        self.submitted: dict = nkseo.load_json(d / "submitted.json", {})
        self.pending: dict = nkseo.load_json(d / "pending.json", {})

    def save(self):
        nkseo.write_json(self.dir / "submitted.json", self.submitted)
        nkseo.write_json(self.dir / "pending.json", self.pending)

    def log(self, **entry):
        entry.setdefault("time", now())
        with open(self.dir / "log.jsonl", "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def initial_selection(current: dict, recent_days: int = 30) -> set[str]:
    """First run: announce core pages + pages changed in the last `recent_days`, not every
    historical URL (the rest is recorded as the baseline)."""
    cutoff = (dt.date.fromisoformat(nkseo.today()) - dt.timedelta(days=recent_days)).isoformat()
    sel = set()
    for url, s in current.items():
        path = url[len(nkseo.BASE_URL):] or "/"
        location = path.endswith(("-ns", "-nb", "-pei"))
        if not location or s.get("lastmod", "") >= cutoff:
            sel.add(url)
    return sel


def plan(root: Path, st: State) -> dict:
    current = nkseo.load_json(root / "scripts" / "seo" / "state" / "page-state.json", {})
    if not st.initialised:
        sel = initial_selection(current)
        st.submitted = {u: s["fp"] for u, s in current.items() if u not in sel}
        for u in sel:
            st.pending[u] = {"fp": current[u]["fp"], "kind": "initial", "since": now(), "attempts": 0}
        st.initialised = True
    for u, s in current.items():
        if st.submitted.get(u) != s["fp"]:
            kind = "update" if u in st.submitted and st.submitted[u] != "removed" else "add"
            prev = st.pending.get(u, {})
            st.pending[u] = {"fp": s["fp"], "kind": prev.get("kind", kind), "since": prev.get("since", now()),
                             "attempts": prev.get("attempts", 0)}
        elif u in st.pending:
            del st.pending[u]
    for u, fp in list(st.submitted.items()):
        if u not in current and fp != "removed":
            prev = st.pending.get(u, {})
            st.pending[u] = {"fp": "removed", "kind": "remove", "since": prev.get("since", now()),
                             "attempts": prev.get("attempts", 0)}
    for u in list(st.pending):  # a removed page that came back, etc.
        if u not in current and st.pending[u]["fp"] != "removed":
            del st.pending[u]
    return st.pending


def wait_for_deploy(http, expected: str, timeout: int, interval: int = 45) -> bool:
    deadline = time.time() + timeout
    while True:
        code, _, body = http.get(bust(nkseo.BASE_URL + "/nk-build.json"), follow=True)
        try:
            if code == 200 and json.loads(body).get("build") == expected:
                return True
        except Exception:
            pass
        if time.time() >= deadline:
            return False
        time.sleep(interval)


def live_sitemap(http) -> set[str] | None:
    code, _, body = http.get(bust(nkseo.BASE_URL + "/sitemap.xml"), follow=True)
    if code != 200:
        return None
    try:
        return {(e.text or "").strip() for e in ET.fromstring(body.encode()).iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
    except Exception:
        return None


def verify_url(http, url: str, item: dict) -> tuple[bool, str]:
    code, headers, body = http.get(bust(url))
    if item["fp"] == "removed":
        if code in (404, 410, 301, 308):
            return True, f"gone ({code})"
        return False, f"still answers {code}"
    if code != 200:
        loc = headers.get("Location") or headers.get("location") or ""
        return False, f"HTTP {code}" + (f" -> {loc}" if loc else "")
    if "noindex" in (headers.get("X-Robots-Tag", "") + headers.get("x-robots-tag", "")).lower():
        return False, "X-Robots-Tag noindex"
    p = nkseo.parse_page(body)
    if p["noindex"]:
        return False, "meta noindex"
    if p["fp_meta"] != item["fp"]:
        return False, f"old version live (fp {p['fp_meta'] or 'none'})"
    return True, "live"


def submit(http, cfg: dict, urls: list[str], tries: int = 4) -> tuple[list[str], list[tuple[str, str]]]:
    ok, failed = [], []
    for i in range(0, len(urls), BATCH):
        batch = urls[i:i + BATCH]
        payload = {"host": cfg["host"], "key": cfg["key"], "keyLocation": cfg["keyLocation"], "urlList": batch}
        delay = 5
        for attempt in range(1, tries + 1):
            code, body = http.post_json(cfg["endpoint"], payload)
            if code in (200, 202):
                ok += batch
                break
            retryable = code in (0, 429) or code >= 500
            if not retryable or attempt == tries:
                failed += [(u, f"HTTP {code} {body[:120]}".strip()) for u in batch]
                break
            time.sleep(delay)
            delay *= 3
    return ok, failed


def run(root: Path, st: State, http=None, timeout: int = 1800, dry_run: bool = False, interval: int = 45) -> dict:
    http = http or Http()
    cfg = nkseo.load_json(root / "scripts" / "seo" / "indexnow.json", None)
    pending = plan(root, st)
    res = {"pending": len(pending), "submitted": [], "failed": [], "unverified": [], "deployed": None, "status": "ok"}
    if not pending:
        res["status"] = "nothing-to-submit"
        st.save()
        return res
    marker = nkseo.load_json(root / "nk-build.json", {}).get("build")
    if dry_run:
        res["status"] = "dry-run"
        res["would_submit"] = sorted(pending)
        return res
    res["deployed"] = wait_for_deploy(http, marker, timeout, interval)
    if not res["deployed"]:
        res["status"] = "deployment-not-live"
        st.log(event="deploy-not-detected", build=marker, pending=len(pending))
        for it in pending.values():
            it["attempts"] = it.get("attempts", 0) + 1
            it["last_error"] = "deployment not live yet"
        st.save()
        return res
    code, _, body = http.get(bust(cfg["keyLocation"]), follow=True)
    if code != 200 or body.strip() != cfg["key"]:
        res["status"] = "key-file-not-live"
        st.log(event="key-not-live", code=code)
        st.save()
        return res
    smap = live_sitemap(http) or set()
    checks = {}
    def check(u):
        time.sleep(PACE)  # be gentle with shared hosting (bursts get throttled)
        it = pending[u]
        if it["fp"] != "removed" and u not in smap:
            return u, (False, "not in live sitemap yet")
        return u, verify_url(http, u, it)
    with ThreadPoolExecutor(max_workers=4) as ex:
        for u, r in ex.map(check, sorted(pending)):
            checks[u] = r
    ready = [u for u, (good, _) in checks.items() if good]
    for u, (good, why) in checks.items():
        if not good:
            pending[u]["attempts"] = pending[u].get("attempts", 0) + 1
            pending[u]["last_error"] = why
            res["unverified"].append((u, why))
    ok, failed = submit(http, cfg, ready) if ready else ([], [])
    for u in ok:
        st.submitted[u] = pending[u]["fp"]
        del pending[u]
    for u, why in failed:
        pending[u]["attempts"] = pending[u].get("attempts", 0) + 1
        pending[u]["last_error"] = why
    res["submitted"], res["failed"] = ok, failed
    if failed and all("SiteVerificationNotCompleted" in why for _, why in failed):
        # brand-new key: IndexNow is still verifying the key file -> just retry later
        res["status"] = "awaiting-key-verification"
    elif failed:
        res["status"] = "submission-errors"
    st.log(event="run", build=marker, submitted=len(ok), failed=len(failed), unverified=len(res["unverified"]),
           still_pending=len(pending), sample=ok[:20])
    st.save()
    return res


def summary_md(res: dict, st: State) -> str:
    o = ["### IndexNow (deployment-aware)\n", f"- Status: **{res['status']}**",
         f"- Changed URLs this run: **{res['pending']}**",
         f"- Submitted (HTTP 200/202): **{len(res['submitted'])}**",
         f"- Waiting (not live yet / unverified): **{len(res['unverified'])}**",
         f"- Failed submissions (kept for retry): **{len(res['failed'])}**",
         f"- Still pending after this run: **{len(st.pending)}**"]
    for u in res["submitted"][:15]:
        o.append(f"  - ✅ {u}")
    for u, why in (res["unverified"] + res["failed"])[:15]:
        o.append(f"  - ⏳ {u} — {why}")
    return "\n".join(o) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--state", required=True, help="directory holding submitted.json / pending.json")
    ap.add_argument("cmd", choices=["plan", "run", "deploy-check"])
    ap.add_argument("--timeout", type=int, default=1800, help="seconds to wait for the deployment")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    st = State(Path(a.state))
    if a.cmd == "plan":
        p = plan(nkseo.ROOT, st)
        print(json.dumps({"pending": len(p), "sample": sorted(p)[:25]}, indent=1))
        return
    if a.cmd == "deploy-check":
        # exit 0 only when the live /nk-build.json matches this commit's build
        marker = nkseo.load_json(nkseo.ROOT / "nk-build.json", {}).get("build")
        live = wait_for_deploy(Http(), marker, a.timeout, 20)
        print("deployment live" if live else "deployment NOT live")
        sys.exit(0 if live else 2)
    res = run(nkseo.ROOT, st, timeout=a.timeout, dry_run=a.dry_run)
    md = summary_md(res, st)
    print(md)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(md)
    nkseo.write_json(Path(a.state) / "last-run.json", {**res, "time": now()})
    sys.exit({"ok": 0, "nothing-to-submit": 0, "dry-run": 0, "awaiting-key-verification": 0, "submission-errors": 1,
              "deployment-not-live": 2, "key-file-not-live": 3}.get(res["status"], 1))


if __name__ == "__main__":
    main()
