#!/usr/bin/env python3
"""Decide whether an automatic SEO repair may merge without the owner.

Compares the working tree / HEAD with a base ref and returns
  {"auto_merge": bool, "risk": "low"|"high", "reasons": [...], "stats": {...}}
A change is LOW risk only if every rule passes:
  * the repair category is listed in autofix-policy.json → auto_merge.categories
  * no file deleted or renamed; no protected path touched (.htaccess redirects, robots.txt,
    workflows, the automation itself, agents, policy pages, product/price data, verification files…)
  * no price / fee / tax / policy / tracking / booking-endpoint text added or removed
  * no page changes its canonical to another URL and no page gains noindex
  * no major rewrite: visible-text similarity per page ≥ min_text_similarity, total words
    changed ≤ max_words_changed, page files changed ≤ max_page_files_changed
Anything else → the PR is labelled needs-approval and waits for the owner.

Usage: python3 scripts/seo/pr_risk.py --base origin/main --category titles-meta [--json out.json] [--md out.md]
"""
from __future__ import annotations

import argparse
from collections import Counter
import fnmatch
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nkseo  # noqa: E402
from issue_tracker import load_policy  # noqa: E402


def git(*args, root: Path = nkseo.ROOT) -> str:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False).stdout


def changed_files(base: str, root: Path) -> list[tuple[str, str]]:
    out = []
    for line in git("diff", "--name-status", "-M", base, "--", ".", root=root).splitlines():
        parts = line.split("\t")
        if parts and parts[0]:
            out.append((parts[0][0], parts[-1]))
    for f in git("ls-files", "--others", "--exclude-standard", root=root).splitlines():
        out.append(("A", f))
    return out


def old_text(base: str, path: str, root: Path) -> str:
    return subprocess.run(["git", "show", f"{base}:{path}"], cwd=root, capture_output=True, text=True).stdout


SEG = re.compile(r'[.!?<>\n"]')


def sensitive(p: re.Pattern, text: str) -> list[str]:
    text = re.sub(r'<meta name="nk-fp"[^>]*>', "", text)
    return sorted(seg.strip() for seg in SEG.split(text) if p.search(seg))


def word_similarity(a: list[str], b: list[str]) -> float:
    """Multiset overlap of words (linear time; 1.0 = same words)."""
    if not a and not b:
        return 1.0
    ca, cb = Counter(a), Counter(b)
    return 2 * sum((ca & cb).values()) / (len(a) + len(b))


def classify(base: str, category: str, root: Path = nkseo.ROOT, policy: dict | None = None) -> dict:
    policy = policy or load_policy()
    am = policy.get("auto_merge", {})
    ar = policy.get("approval_required", {})
    reasons: list[str] = []
    if not am.get("enabled", False):
        reasons.append("auto-merge is disabled in autofix-policy.json")
    if category not in am.get("categories", []):
        reasons.append(f"category '{category}' is not approved for auto-merge")
    files = changed_files(base, root)
    if not files:
        return {"auto_merge": False, "risk": "none", "reasons": ["no changes"], "stats": {"files": 0}}
    pats = [re.compile(p, re.I) for p in ar.get("sensitive_patterns", [])]
    generated = set(ar.get("allowed_generated", []))
    pages_changed, words_changed = 0, 0
    for status, f in files:
        if status in ("D", "R"):
            reasons.append(f"{'deletes' if status == 'D' else 'renames'} {f}")
            continue
        if f in generated:
            continue
        if any(fnmatch.fnmatch(f, g) for g in ar.get("protected_paths", [])):
            reasons.append(f"touches protected file {f}")
        new = (root / f).read_text(encoding="utf-8", errors="replace") if (root / f).is_file() else ""
        old = old_text(base, f, root) if status != "A" else ""
        # compare the sentences that contain price / policy / tracking text (line-independent,
        # so a title edit on a minified one-line page is not mistaken for a price edit)
        hits = sorted(p.pattern for p in pats if sensitive(p, old) != sensitive(p, new))
        if hits:
            reasons.append(f"{f}: changes sensitive text ({', '.join(sorted(hits))[:120]})")
        if f.endswith(".html"):
            pages_changed += 1
            if pages_changed > am.get("max_page_files_changed", 40):
                continue  # already too big to auto-merge; skip the per-page comparison
            a, b = nkseo.parse_page(old) if old else None, nkseo.parse_page(new)
            if a:
                if a["canonical"] and b["canonical"] and a["canonical"].rstrip("/") != b["canonical"].rstrip("/"):
                    reasons.append(f"{f}: canonical changes {a['canonical']} → {b['canonical']}")
                if b["noindex"] and not a["noindex"]:
                    reasons.append(f"{f}: adds noindex")
                wa, wb = a["text"].split(), b["text"].split()
                sim = word_similarity(wa, wb)
                words_changed += abs(len(wb) - len(wa)) + int((1 - sim) * max(len(wa), len(wb)))
                if sim < am.get("min_text_similarity", 0.8):
                    reasons.append(f"{f}: major text rewrite (similarity {sim:.2f})")
            elif b["noindex"]:
                reasons.append(f"{f}: new page with noindex")
        elif f.endswith(".json") and f.startswith("data/") and old:
            sim = word_similarity(old.split(), new.split())
            words_changed += int((1 - sim) * len(new.split()))
            if sim < am.get("min_text_similarity", 0.8):
                reasons.append(f"{f}: major data rewrite (similarity {sim:.2f})")
    if pages_changed > am.get("max_page_files_changed", 40):
        reasons.append(f"{pages_changed} page files changed (limit {am.get('max_page_files_changed', 40)})")
    if words_changed > am.get("max_words_changed", 400):
        reasons.append(f"about {words_changed} words of visible content changed (limit {am.get('max_words_changed', 400)})")
    ok = not reasons
    return {"auto_merge": ok, "risk": "low" if ok else "high", "reasons": reasons,
            "stats": {"files": len(files), "page_files": pages_changed, "words_changed": words_changed}}


def to_markdown(r: dict) -> str:
    o = [f"**Risk: {r['risk'].upper()}** — " + ("eligible for automatic merge (all checks passed)." if r["auto_merge"]
                                               else "needs the owner's approval before merging.")]
    o.append(f"\nFiles changed: {r['stats'].get('files', 0)} (pages {r['stats'].get('page_files', 0)}, ~{r['stats'].get('words_changed', 0)} words of visible text).")
    if r["reasons"]:
        o.append("\nWhy approval is needed:")
        o += [f"- {x}" for x in r["reasons"][:30]]
    return "\n".join(o) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="origin/main")
    ap.add_argument("--category", required=True)
    ap.add_argument("--json"); ap.add_argument("--md")
    a = ap.parse_args()
    r = classify(a.base, a.category)
    if a.json:
        nkseo.write_json(Path(a.json), r)
    if a.md:
        Path(a.md).write_text(to_markdown(r), encoding="utf-8")
    print(to_markdown(r))


if __name__ == "__main__":
    main()
