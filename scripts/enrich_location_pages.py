#!/usr/bin/env python3
"""Strengthen programmatic location pages (data/seoPages.json) with real, town-specific
content and internal links so Google stops treating them as near-duplicates:

  1. a local fact sentence for the town (taken from that town's party-rentals page)
  2. "nearby" links to 3-5 same-service pages for neighbouring towns (cityLinks)
  3. links to the same town's other service pages + the service hub (links)
  4. town-named FAQs: nearby communities, how far ahead to book (30% deposit)
  5. hub pages link down to every town page of their service (cityLinks)

Idempotent: safe to re-run after adding towns. Never changes slugs, titles or prices.
Run from the repo root, then run scripts/generate_static_route_html.py.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEO = ROOT / "data" / "seoPages.json"

# family prefix -> (service label, hub href)
FAMILIES = {
    "bouncy-castle-rentals": ("Bouncy castle rentals", "/rentals"),
    "inflatable-rentals": ("Inflatable rentals", "/rentals"),
    "water-slide-rentals": ("Water slide rentals", "/water-slide-rentals-nova-scotia"),
    "kids-foam-party": ("Kids foam parties", "/foam-party"),
    "foam-machine-rental": ("Foam machine rental", "/foam-party"),
    "lawn-game-rentals": ("Lawn game rentals", "/lawn-games"),
    "360-video-booth-rental": ("360 Video Booth rental", "/photo-video-booths"),
    "photo-booth-rental": ("Photo booth rental", "/photo-video-booths"),
    "table-and-chair-rentals": ("Table and chair rentals", "/tables-and-chairs"),
    "table-rentals": ("Table rentals", "/table-rentals"),
    "chair-rentals": ("Chair rentals", "/chair-rentals"),
    "tent-rentals": ("Tent rentals", "/tent-rentals"),
    "led-dance-floor-rental": ("LED dance floor rental", "/rentals/led-dance-floor"),
    "party-rentals": ("Party rentals", "/all-rentals"),
}
# hub seo page -> list of (family prefix, provinces) whose town pages it should link to
HUBS = {
    "foam-party": [("kids-foam-party", None)],
    "tables-and-chairs": [("table-and-chair-rentals", None)],
    "table-rentals": [("table-rentals", None)],
    "chair-rentals": [("chair-rentals", None)],
    "water-slide-rentals-nova-scotia": [("water-slide-rentals", None)],
    "lawn-game-rentals-nova-scotia": [("lawn-game-rentals", None)],
    "360-video-booth-rental-nova-scotia": [("360-video-booth-rental", {"ns"})],
    "360-video-booth-rental-new-brunswick": [("360-video-booth-rental", {"nb", "pei"})],
    "photo-booth-rentals-maritimes": [("photo-booth-rental", None)],
    "photo-video-booths": [("photo-booth-rental", None)],
    "inflatable-rentals-atlantic-canada": [("inflatable-rentals", None)],
    "event-rentals-atlantic-canada": [("bouncy-castle-rentals", None)],
    "community-event-rentals-nova-scotia": [("party-rentals", {"ns"})],
    "festival-inflatable-rentals-atlantic-canada": [("foam-machine-rental", None)],
}
PROV_ORDER = {"ns": 0, "nb": 1, "pei": 2, "pe": 2}


def lc(label):
    """'Table rentals' -> 'table rentals', but keep '360 Video Booth rental' / 'LED ...' as is."""
    return label if label[0].isdigit() or label.startswith("LED") else label[0].lower() + label[1:]


def split_slug(slug):
    for fam in sorted(FAMILIES, key=len, reverse=True):
        m = re.match(r"^" + re.escape(fam) + r"-(.+)-(ns|nb|pei|pe)$", slug)
        if m:
            return fam, m.group(1), m.group(2)
    return None


def town_name(page):
    h1 = page.get("h1", "")
    name = re.sub(r"^.*?\bin\s+", "", h1) if " in " in h1 else h1
    return re.sub(r"\s+(NS|NB|PEI|PE)$", "", name).strip()


def local_fact(party, town):
    if not party:
        return ""
    intro = re.sub(r"\b(St|Ste|Mt)\.", r"\1§", party.get("intro", ""))
    tkey = re.sub(r"\b(St|Ste|Mt)\.", r"\1§", town)
    m = re.search(r"brings party rentals to " + re.escape(tkey) + r", (an? [^.]{15,200})\.", intro)
    if m:
        return f"{town} is {m.group(1)}.".replace("§", ".")
    text = intro + " " + re.sub(r"\b(St|Ste|Mt)\.", r"\1§", party.get("heroText", ""))
    for sent in re.split(r"(?<=[.!?])\s+", text):
        sent = sent.strip()
        if sent.startswith(tkey) and 40 < len(sent) < 260 and not re.search(
                r"close to our|service area|base|Nova Kingdom|request a quote|delivery|rental|inflatable|bounc|party|booking", sent, re.I):
            return sent.replace("§", ".")
    m = re.search(r"—\s*(.+?)\s*—", party.get("heroText", ""))
    if m and len(m.group(1)) > 20:
        return f"{town} is {m.group(1).rstrip('.')}."
    return ""


def main():
    raw = SEO.read_text(encoding="utf-8")
    pages = json.loads(raw)
    by_slug = {p["slug"]: p for p in pages}
    party = {}
    towns = {}  # (tslug, prov) -> {family: slug}
    for p in pages:
        s = split_slug(p["slug"])
        if not s:
            continue
        fam, t, prov = s
        towns.setdefault((t, prov), {})[fam] = p["slug"]
        if fam == "party-rentals":
            party[(t, prov)] = p

    stats = {"fact": 0, "nearby": 0, "siblings": 0, "faq": 0}
    for p in pages:
        s = split_slug(p["slug"])
        if not s:
            continue
        fam, t, prov = s
        label, hub = FAMILIES[fam]
        town = town_name(p)
        pp = party.get((t, prov))

        # 1. local fact
        fact = local_fact(pp, town)
        has_local = re.search(r"(^|[.!?]\s+)" + re.escape(town) + r"(’s|'s)? (is|sits|has|was|offers|lies)\b", p.get("intro", ""))
        if fact and fact[:40] not in p.get("intro", "") and not has_local:
            p["intro"] = p.get("intro", "").rstrip() + " " + fact
            stats["fact"] += 1

        # nearby towns from the party page's nearby list
        near = []
        for c in (pp or {}).get("cityLinks", []):
            m = re.match(r"^/party-rentals-(.+)-(ns|nb|pei|pe)$", c.get("href", ""))
            if m:
                near.append((m.group(1), m.group(2), c["label"]))

        # widen to neighbours-of-neighbours when the town has fewer than 3 nearby towns
        if len(near) < 3:
            seen = {(t, prov)} | {(a, b) for a, b, _ in near}
            for nt, np_, _ in list(near):
                for c in (party.get((nt, np_)) or {}).get("cityLinks", []):
                    m = re.match(r"^/party-rentals-(.+)-(ns|nb|pei|pe)$", c.get("href", ""))
                    if m and (m.group(1), m.group(2)) not in seen:
                        seen.add((m.group(1), m.group(2)))
                        near.append((m.group(1), m.group(2), c["label"]))

        # 2. nearby same-service links
        if not p.get("cityLinks") and fam != "party-rentals":
            links = []
            for nt, np_, nl in near:
                target = towns.get((nt, np_), {}).get(fam) or towns.get((nt, np_), {}).get("party-rentals")
                if target and target != p["slug"]:
                    links.append({"label": nl, "href": "/" + target})
                if len(links) >= 5:
                    break
            if links:
                p["cityLinks"] = links
                p["cityLinksTitle"] = f"{label} near {town}"
                stats["nearby"] += 1

        # 3. same-town sibling pages + hub
        existing = {l.get("href") for l in p.get("links", [])}
        sibling_hrefs = {"/" + o for o in towns.get((t, prov), {}).values()}
        have = sum(1 for h in existing if h in sibling_hrefs)
        add = []
        for ofam, oslug in sorted(towns.get((t, prov), {}).items()):
            if oslug == p["slug"] or "/" + oslug in existing:
                continue
            add.append({"label": f"{FAMILIES[ofam][0]} in {town}", "href": "/" + oslug})
        add = add[:max(0, 6 - have)]
        if hub not in existing and not any(l["href"] == hub for l in add):
            add.append({"label": f"All {lc(label)}", "href": hub})
        if add:
            p.setdefault("links", []).extend(add)
            stats["siblings"] += 1

        # 4. town-named FAQs
        faq = p.setdefault("faq", [])
        qs = " ".join(f.get("question", "").lower() for f in faq)
        added = False
        if near and "near" not in qs:
            names = [n for _, _, n in near][:5]
            faq.append({"question": f"Which communities near {town} do you serve?",
                        "answer": f"Along with {town}, we serve nearby communities including {', '.join(names[:-1]) + ' and ' + names[-1] if len(names) > 1 else names[0]}. Delivery is quoted based on your event address."})
            added = True
        if "advance" not in qs and "how far ahead" not in qs and "how early" not in qs:
            faq.append({"question": f"How far ahead should I book {lc(label)} in {town}?",
                        "answer": "As early as you can. Summer weekends, school fun days and graduation season fill up first. "
                                  "A 30% non-refundable deposit and a signed rental agreement reserve your date."})
            added = True
        if added:
            stats["faq"] += 1

    # 5. hubs link down to their town pages
    hubs_done = 0
    for hub_slug, fams in HUBS.items():
        hp = by_slug.get(hub_slug)
        if not hp:
            continue
        items = []
        for fam, provs in fams:
            for (t, prov), fm in towns.items():
                if fam in fm and (provs is None or prov in provs):
                    items.append((PROV_ORDER.get(prov, 9), town_name(by_slug[fm[fam]]), prov, fm[fam]))
        items.sort()
        if items:
            hp["cityLinks"] = [{"label": f"{n} {pr.upper()}", "href": "/" + s} for _, n, pr, s in items]
            hp["cityLinksTitle"] = "Towns we serve"
            hubs_done += 1

    SEO.write_text(json.dumps(pages, indent=1, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""), encoding="utf-8")
    print(stats, "hubs:", hubs_done)


if __name__ == "__main__":
    main()
