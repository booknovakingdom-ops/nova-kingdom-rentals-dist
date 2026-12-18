#!/usr/bin/env python3
"""Owner price review, Dec 18 2026 (prices shown with setup & takedown included).

  72 ft Obstacle Course 699+149 = $848 flat · Crown Play Palace 649+125 = $774 · Crown Rush 42 499+125 = $624
  Crown Pirate Adventure 499+99 = $598 · Crown Quest 349+75 = $424 · Crown Island Combo with Pool 375+99 = $474
  Axe Challenge / Kick Darts / Hoops 199+49 = $248 · packages change by the items inside them.
Runs over products, packages, FAQs, seoPages and data/seo/*.json. Idempotent (guard: "priceReview": "2026-12-18").
"""
from __future__ import annotations

import glob
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from price_setup_included import dump_like, walk  # noqa: E402

# name -> (current all-in, new all-in)
ANCHORED = {
    "Crown Rush 42": ("674", "624"), "Crown Play Palace": ("824", "774"), "Crown Pirate Adventure": ("574", "598"),
    "Crown Quest": ("444", "424"), "Crown Axe Challenge": ("234", "248"), "Crown Kick Darts": ("234", "248"),
    "Nova Hoops Challenge": ("234", "248"), "Football Darts": ("234", "248"),
    "Family Kingdom": ("959", "973"), "Adventure Kingdom": ("1,110", "1,124"), "Rush Party": ("1,209", "1,173"),
    "Royal Fun": ("1,974", "2,026"), "Royal Kingdom": ("2,714", "2,666"), "Full Kingdom Takeover": ("4,964", "4,916"),
}
PKG_SETUP_NEW = {"Family Kingdom": 149, "Adventure Kingdom": 174, "Rush Party": 199, "Royal Fun": 272,
                 "Royal Kingdom": 397, "Full Kingdom Takeover": 672}

FIXED = [
    # 72 ft: flat price, $149 setup
    ("Pre-book now: $849 advance (regular $999).", "Pre-book now: $848, setup & takedown included."),
    ("pre-book your date now at the advance price of $849 (regular $999).", "pre-book your date now for $848, including $149 setup & takedown."),
    ("$849 pre-book for the 72 ft Obstacle Course", "$848 for the 72 ft Obstacle Course"),
    ("72 ft Obstacle Course $849", "72 ft Obstacle Course $848"),
    ("is $849 to pre-book (regular $999)", "is $848"), ("It is $849 to pre-book (regular $999), including $150 setup and takedown",
                                                       "It is $848, including $149 setup and takedown"),
    # Rush 42 value maths: Quest $424 + Cascade $454 = $878 vs Rush $624
    ("separately = $898.", "separately = $878."), ("Save $224 vs renting both separately", "Save $254 vs renting both separately"),
    # setup amounts lists
    ("72 ft Obstacle Course $150, Meltdown Challenge $149", "72 ft Obstacle Course $149, Meltdown Challenge $149"),
    ("Nova Reef Runner $100; Crown Pirate Adventure, Crown Island Combo, Crown Island Combo with Pool, Crown Cascade,",
     "Nova Reef Runner $100; Crown Pirate Adventure and Crown Island Combo with Pool $99; Crown Island Combo, Crown Cascade,"),
    ("Crown Axe Challenge, Crown Kick Darts and Nova Hoops Challenge $35 each", "Crown Axe Challenge, Crown Kick Darts and Nova Hoops Challenge $49 each"),
    ("($35 per game, $75 for Crown Climber, $149 for Meltdown Challenge)", "($49 per game, $75 for Crown Climber, $149 for Meltdown Challenge)"),
    ("($35 to $150 per item)", "($49 to $149 per item)"),
    ("$674 for Crown Rush 42", "$624 for Crown Rush 42"), ("combined). $674.", "combined). $624."),
    ("with water slide and pool is $849 to pre-book.", "with water slide and pool is $848."),
]
GENERIC = [
    (re.compile(r"(packages?\b[^$.\n]{0,60}?)\$959(?!\d)"), r"\g<1>$973"),
]


def anchored(text: str) -> str:
    for name in sorted(ANCHORED, key=len, reverse=True):
        old, new = ANCHORED[name]
        pat = re.compile(r"(" + re.escape(name) + r"[^$\n.;]{0,45}?)\$" + re.escape(old) + r"(?!\d|,\d)")
        text = pat.sub(lambda m: m.group(1) + "$" + new, text)
    # "<Package> $X (+ $Y setup and takedown)" — setup is included now
    for name, fee in PKG_SETUP_NEW.items():
        text = re.sub(r"(" + re.escape(name) + r" \$[\d,]+) \(\+ \$\d+ setup and takedown\)", r"\1 (includes $" + str(fee) + " setup and takedown)", text)
    return text


def fix(text: str) -> str:
    for a, b in FIXED:
        text = text.replace(a, b)
    text = anchored(text)
    for pat, rep in GENERIC:
        text = pat.sub(rep, text)
    return text


PRODUCTS = {  # slug: (price, setupFee, old setup text, new setup text)
    "72-ft-obstacle-course": ("$848", 149, "Includes $150 setup & takedown", "Includes $149 setup & takedown"),
    "crown-play-palace": ("$774", 125, None, None),
    "crown-rush-42": ("$624", 125, None, None),
    "crown-pirate-adventure": ("$598", 99, "Includes $75 setup & takedown", "Includes $99 setup & takedown"),
    "crown-quest": ("$424", 75, None, None),
    "crown-island-combo-with-pool": ("$474", 99, "Includes $75 setup & takedown", "Includes $99 setup & takedown"),
    "crown-axe-challenge": ("$248", 49, "Includes $35 setup & takedown", "Includes $49 setup & takedown"),
    "crown-kick-darts": ("$248", 49, "Includes $35 setup & takedown", "Includes $49 setup & takedown"),
    "nova-hoops-challenge": ("$248", 49, "Includes $35 setup & takedown", "Includes $49 setup & takedown"),
}


def main() -> None:
    p = ROOT / "data" / "products.json"
    raw = p.read_text(encoding="utf-8")
    data = json.loads(raw)
    if not any(x.get("priceReview") == "2026-12-18" for x in data):
        for prod in data:
            cfg = PRODUCTS.get(prod["slug"])
            if cfg:
                old_price = prod["price"]
                prod["price"], prod["setupFee"] = cfg[0], cfg[1]
                own = lambda t, o=old_price, n=cfg[0]: re.sub(re.escape(o) + r"(?!\d|,\d)", n, t)
                for k in [k for k in prod if k not in ("price", "setupFee", "id", "slug", "name", "image", "category", "status")]:
                    v = walk(prod[k], fix)
                    if cfg[2]:
                        v = walk(v, lambda t, a=cfg[2], b=cfg[3]: t.replace(a, b))
                    if prod["slug"] not in ("crown-rush-42",):
                        v = walk(v, own)
                    prod[k] = v
                prod["priceReview"] = "2026-12-18"
            else:
                for k in [k for k in prod if k not in ("price", "setupFee", "id", "slug", "name", "image", "category", "status")]:
                    prod[k] = walk(prod[k], fix)
        p.write_text(dump_like(raw, data), encoding="utf-8")

    p = ROOT / "data" / "packages.json"
    raw = p.read_text(encoding="utf-8")
    data = json.loads(raw)
    if not any(x.get("priceReview") == "2026-12-18" for x in data):
        for pkg in data:
            if pkg["name"] in ANCHORED:
                pkg["price"] = "$" + ANCHORED[pkg["name"]][1]
                pkg["setupFee"] = "$" + str(PKG_SETUP_NEW[pkg["name"]])
                pkg["priceReview"] = "2026-12-18"
            for k in [k for k in pkg if k not in ("price", "setupFee", "id", "slug", "name", "priceReview")]:
                pkg[k] = walk(pkg[k], fix)
        p.write_text(dump_like(raw, data), encoding="utf-8")

    for f in [ROOT / "data" / n for n in ("faqs.json", "seoPages.json", "homepage.json")] + sorted((ROOT / "data" / "seo").glob("*.json")):
        raw = f.read_text(encoding="utf-8")
        d = json.loads(raw)
        nd = walk(d, fix)
        if nd != d:
            f.write_text(dump_like(raw, nd), encoding="utf-8")
    print("done")


if __name__ == "__main__":
    main()
