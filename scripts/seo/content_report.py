#!/usr/bin/env python3
"""Duplicate / thin content and internal-link report (report only — never deletes,
redirects or noindexes anything; consolidation is recommended for owner approval).

Reports:
  * near-duplicate location pages (same service family, 4-word shingle Jaccard)
  * duplicate service targeting / keyword cannibalisation (same title or H1 on
    different URLs, e.g. bouncy-castle-rentals-X vs inflatable-rentals-X)
  * weakly differentiated / thin pages (little text unique to the page)
  * orphan pages and pages with very few internal links pointing at them

Usage: python3 scripts/seo/content_report.py [--json out.json] [--md out.md]
"""
from __future__ import annotations

import argparse
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import nkseo  # noqa: E402

try:
    from enrich_location_pages import split_slug  # family, town, province
except Exception:  # pragma: no cover
    def split_slug(slug):
        m = re.match(r"^(.*?)-([a-z-]+)-(ns|nb|pei)$", slug)
        return (m.group(1), m.group(2), m.group(3)) if m else None


def words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9$']+", text.lower())


def shingles(ws: list[str], k: int = 4) -> set:
    return {" ".join(ws[i:i + k]) for i in range(max(0, len(ws) - k + 1))}


def page_text(p: dict) -> str:
    parts = [p.get("intro", ""), p.get("serviceAreaText", ""), p.get("heroText", "")]
    parts += [f.get("question", "") + " " + f.get("answer", "") for f in p.get("faq", [])]
    return " ".join(parts)


def report(root: Path = nkseo.ROOT) -> dict:
    seo = nkseo.load_json(root / "data" / "seoPages.json", [])
    fam: dict[str, list[dict]] = defaultdict(list)
    for p in seo:
        s = split_slug(p["slug"])
        if s:
            fam[s[0]].append(p)

    near_dupes, thin, fam_stats = [], [], {}
    for f, ps in fam.items():
        sh = {}
        for p in ps:
            town = re.sub(r"^.*? in ", "", p.get("h1", "")).rsplit(" ", 1)[0]
            ws = words(page_text(p).replace(town, "TOWN"))
            sh[p["slug"]] = (shingles(ws), len(ws))
        # how much of each page is unique within its family
        counts = defaultdict(int)
        for s_, _ in sh.values():
            for x in s_:
                counts[x] += 1
        best = {}
        slugs = sorted(sh)
        for i, a in enumerate(slugs):
            A = sh[a][0]
            for b in slugs[i + 1:]:
                B = sh[b][0]
                if not A or not B:
                    continue
                j = len(A & B) / len(A | B)
                best[a] = max(best.get(a, 0), j)
                best[b] = max(best.get(b, 0), j)
                if j >= 0.85:
                    near_dupes.append({"a": a, "b": b, "similarity": round(j, 2), "family": f})
        for s_, (A, n) in sh.items():
            uniq = sum(1 for x in A if counts[x] == 1) / max(1, len(A))
            if n < 200 or uniq < 0.05:
                thin.append({"slug": s_, "words": n, "unique_share": round(uniq, 2), "family": f})
        if sh:
            fam_stats[f] = {"pages": len(sh), "avg_max_similarity": round(sum(best.values()) / max(1, len(best)), 2)}

    # cannibalisation: identical title / H1 on different URLs
    pages = nkseo.scan_pages(root)
    by_title, by_h1 = defaultdict(list), defaultdict(list)
    for path, pg in pages.items():
        if pg["indexable"]:
            by_title[pg["parsed"]["title"].lower()].append(path)
            if pg["parsed"]["h1"]:
                by_h1[pg["parsed"]["h1"][0].lower()].append(path)
    cannibal = [{"text": t, "pages": ps} for t, ps in list(by_title.items()) + list(by_h1.items()) if t and len(ps) > 1]

    # internal links: static HTML links + data-driven links rendered by the app
    inbound = defaultdict(set)
    for path, pg in pages.items():
        for h in pg["parsed"]["links"]:
            if h.startswith("/"):
                inbound[h.split("#")[0].split("?")[0].rstrip("/") or "/"].add(path)
    for p in seo:
        for l in p.get("cityLinks", []) + p.get("links", []):
            inbound[(l.get("href") or "").rstrip("/")].add("/" + p["slug"])
    orphans, weak = [], []
    for path, pg in pages.items():
        if not pg["indexable"] or path == "/":
            continue
        n = len(inbound.get(path, set()) - {path})
        if n == 0:
            orphans.append(path)
        elif n < 2:
            weak.append(path)

    return {"families": fam_stats, "near_duplicates": sorted(near_dupes, key=lambda x: -x["similarity"]),
            "thin": thin, "cannibalisation": cannibal, "orphans": sorted(orphans), "weakly_linked": sorted(weak)}


def to_markdown(r: dict) -> str:
    o = ["### Duplicate, thin and orphan content (local analysis — report only)\n"]
    o.append(f"- Near-duplicate location pairs (≥ 85% similar after removing the town name): **{len(r['near_duplicates'])}**")
    for d in r["near_duplicates"][:8]:
        o.append(f"  - `{d['a']}` ↔ `{d['b']}` {int(d['similarity']*100)}%")
    o.append(f"- Thin / weakly differentiated pages: **{len(r['thin'])}**")
    for t in r["thin"][:8]:
        o.append(f"  - `{t['slug']}` — {t['words']} words, {int(t['unique_share']*100)}% unique")
    o.append(f"- Same title or H1 on different URLs (cannibalisation risk): **{len(r['cannibalisation'])}**")
    for c in r["cannibalisation"][:6]:
        o.append(f"  - \"{c['text'][:70]}\" → {', '.join(c['pages'][:3])}")
    o.append(f"- Orphan pages (no internal links in): **{len(r['orphans'])}** {', '.join('`'+x+'`' for x in r['orphans'][:8])}")
    o.append(f"- Pages with only one internal link in: **{len(r['weakly_linked'])}**")
    o.append("\n_Nothing is changed automatically. Consolidating similar pages needs owner approval._\n")
    return "\n".join(o)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    ap.add_argument("--md")
    a = ap.parse_args()
    r = report()
    if a.json:
        nkseo.write_json(Path(a.json), r)
    md = to_markdown(r)
    if a.md:
        Path(a.md).write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
