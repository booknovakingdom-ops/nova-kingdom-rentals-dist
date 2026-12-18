#!/usr/bin/env python3
"""Owner decision (Dec 2026): show prices WITH setup & takedown included.

New price = old rental price + that item's setup & takedown fee (exact sum), for every item
that has a setup fee, and for packages (price + package setup fee). The fee itself is still
shown ("includes $125 setup & takedown"). The quote cart keeps the $25-per-extra-item discount.

Rewrites data/products.json, data/packages.json, data/seoPages.json and data/seo/*.json.
Prices are only replaced next to their own product name, so swapped values (e.g. Safari's new
$549 = Rush's old $549) can never be confused. Idempotent: guarded by "setupIncluded".
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# name → (old rental price, setup fee)
ITEMS = {
    "72 ft Obstacle Course": (699, 150), "Meltdown Challenge": (1100, 149), "Crown Play Palace": (699, 125),
    "Crown Rush 42": (549, 125), "Crown Pirate Adventure": (499, 75), "Crown Safari": (449, 100),
    "Nova Surf Slide": (449, 100), "Nova Reef Runner": (449, 100), "Crown Island Combo with Pool": (399, 75),
    "Crown Cascade": (379, 75), "Crown Quest": (369, 75), "Crown Island Combo": (349, 75),
    "Crown Climber": (349, 75), "Crown Dino Combo": (349, 75), "Crown Ice Palace Combo": (349, 75),
    "Crown Dash": (349, 75), "Crown Axe Challenge": (199, 35), "Crown Kick Darts": (199, 35),
    "Nova Hoops Challenge": (199, 35), "Football Darts": (199, 35),
}
PACKAGES = {
    "Family Kingdom": (824, 135), "Adventure Kingdom": (950, 160), "Rush Party": (1024, 185),
    "Royal Fun": (1754, 220), "Royal Kingdom": (2369, 345), "Full Kingdom Takeover": (4344, 620),
}
ALL = {**ITEMS, **PACKAGES}


def money(n: int) -> str:
    return f"${n:,}"


def old_re(n: int) -> str:
    # $1,024 or $1024
    s = f"{n:,}"
    return r"\$" + (re.escape(s) + "|" + str(n) if "," in s else str(n)).join(["(?:", ")"]) + r"(?!\d|,\d)"


def anchored(text: str) -> str:
    """Replace '<Name> … $old' with the new price when the price follows the name closely."""
    # longest names first so "Crown Island Combo with Pool" wins over "Crown Island Combo"
    for name in sorted(ALL, key=len, reverse=True):
        old, fee = ALL[name]
        new = money(old + fee)
        pat = re.compile(r"(" + re.escape(name) + r"[^$\n.;]{0,45}?)" + old_re(old))
        if name == "Crown Island Combo":
            pat = re.compile(r"(Crown Island Combo(?! with Pool)[^$\n.;]{0,45}?)" + old_re(old))
        text = pat.sub(lambda m: m.group(1) + new, text)
    return text


SETUP_PHRASES = [
    # "Setup and takedown: $125" / "Setup & takedown $35" → "Includes $125 setup & takedown"
    (re.compile(r"[Ss]etup (?:and|&) takedown:? \$(\d+)(?: per unit)?"), lambda m: f"Includes ${m.group(1)} setup & takedown"),
]


def fix_setup_phrases(text: str) -> str:
    for pat, fn in SETUP_PHRASES:
        text = pat.sub(fn, text)
    return text


def dump_like(raw: str, data) -> str:
    """Serialise exactly like the original file was written (indent / ascii / separators / newline)."""
    orig = json.loads(raw)
    for ea in (False, True):
        for indent in (1, 2, None):
            for sep in ((", ", ": "), (",", ":"), (",", ": ")):
                if indent is not None and sep == (", ", ": "):
                    sep = (",", ": ")
                txt = json.dumps(orig, ensure_ascii=ea, indent=indent, separators=sep)
                for nl in ("", "\n"):
                    if txt + nl == raw:
                        return json.dumps(data, ensure_ascii=ea, indent=indent, separators=sep) + nl
    return json.dumps(data, ensure_ascii=False, indent=1)


def walk(obj, fn):
    if isinstance(obj, str):
        return fn(obj)
    if isinstance(obj, list):
        return [walk(x, fn) for x in obj]
    if isinstance(obj, dict):
        return {k: walk(v, fn) for k, v in obj.items()}
    return obj


# advance/regular pairs and sums the generic pass cannot know
POST_FIXES = [
    # Meltdown: owner set a flat $1,249 incl. $149 setup (Dec 18, 2026) — no advance/regular pair
    ("advance (regular $849)", "advance (regular $999)"), ("advance price of $849 (regular $849)", "advance price of $849 (regular $999)"),
    ("to pre-book (regular $849)", "to pre-book (regular $999)"),
    ("wet $499", "wet $599"), ("Wet / with pool $499", "Wet / with pool $599"),
    ("combined). $549.", "combined). $674."), ("separately = $748.", "separately = $898."),
    ("Save $199 vs renting both separately", "Save $224 vs renting both separately"),
    ("With Pool — $399 (wet use)", "With Pool — $474 (wet use)"), ("Without Pool — $349 (dry use)", "Without Pool — $424 (dry use)"),
    ("or $399 with pool", "or $474 with pool"), ("Inflatable Foam Pit From $349/hr", "Inflatable Foam Pit From $424 1st hr"),
    ("start at $349 for combos", "start at $424 for combos"),
    ("$549 for Crown Rush 42", "$674 for Crown Rush 42"), ("$699 pre-book for the 72 ft", "$849 pre-book for the 72 ft"),
    ("It is $699 to pre-book (regular $999)", "It is $849 to pre-book (regular $999)"),
    ("Wet with pool $499", "Wet with pool $599"),
    ("Setup and takedown fees: ", "Setup and takedown is included in our prices: "),
    ("Booking more than one item? The highest fee is charged in full and each extra item is $25 less.",
     "Booking more than one item? You save $25 on setup for each extra item."),
    ("Setup and takedown fees", "Setup and takedown included"),
    ("Setup and takedown is extra ($75 to $150 per inflatable, $25 less for each extra item)",
     "Prices include setup and takedown ($35 to $150 per item), and you save $25 on setup for each extra item"),
    ("From $349/hour: up to 30 kids $349/hr, 31–80 kids $599/hr, 80+ kids from $800/hr.",
     "Up to 30 kids $424 for the first hour, then $349/hr; 31–80 kids $674 first hour, then $599/hr; 80+ kids from $875 first hour, "
     "then $800/hr. Includes $75 setup & takedown."),
]
GENERIC = [
    # "packages start from $824" / "packages from $824" / "party packages — from $824"
    (re.compile(r"(packages?\b[^$.\n]{0,60}?)\$824(?!\d)"), r"\1$959"),
    # "bouncy castles (and combos) start from/at $349", "bouncy castles from $349"
    (re.compile(r"((?:[Bb]ouncy castles|combos)[^$.\n]{0,30}?(?:from|at) )\$349(?!\d)"), r"\1$424"),
    # "plus $150 setup and takedown" → included
    (re.compile(r"plus \$(\d+) setup (and|&) takedown"), r"including $\1 setup \2 takedown"),
]


def post_fix(text: str) -> str:
    for a, b in POST_FIXES:
        text = text.replace(a, b)
    for pat, rep in GENERIC:
        text = pat.sub(rep, text)
    return text


def products() -> None:
    p = ROOT / "data" / "products.json"
    raw = p.read_text(encoding="utf-8")
    data = json.loads(raw)
    for prod in data:
        fee = prod.get("setupFee")
        if not fee or prod.get("setupIncluded"):
            continue
        name = prod["name"]
        m = re.search(r"\$([\d,]+)", prod["price"])
        old = int(m.group(1).replace(",", ""))
        new = old + int(fee)
        if prod["slug"] == "inflatable-foam-pit":
            prod["price"] = f"From {money(new)} 1st hr"
        else:
            prod["price"] = prod["price"].replace(m.group(0), money(new))
        for k in [k for k in prod if k not in ("price", "setupFee", "id", "slug", "name", "image", "category", "status")]:
            if k in prod:
                v = walk(prod[k], anchored)
                v = walk(v, fix_setup_phrases)
                # remaining bare own-price mentions inside this product's own text
                v = walk(v, lambda t: re.sub(old_re(old), money(new), t) if name not in ("Crown Rush 42", "Inflatable Foam Pit") else t)
                prod[k] = walk(v, post_fix)
        prod["setupIncluded"] = True
    # foam pit: hourly wording
    for prod in data:
        if prod["slug"] == "inflatable-foam-pit" and "1st hr" in prod["price"] and "Includes $75 setup & takedown" not in prod["specs"]:
            prod["fullDescription"] = prod["fullDescription"].replace(
                "Foam Pit pricing (per hour, by guest count): up to 30 kids $349/hour · 31–80 kids $599/hour · 80+ kids from $800/hour.",
                "Foam Pit pricing (by guest count): up to 30 kids $424 for the first hour, then $349/hour · 31–80 kids $674 first hour, "
                "then $599/hour · 80+ kids from $875 first hour, then from $800/hour. First-hour prices include $75 setup & takedown.")
            prod["specs"] = [s.replace("Up to 30 kids: $349/hour + delivery", "Up to 30 kids: $424 1st hour, then $349/hour + delivery")
                              .replace("31–80 kids: $599/hour + delivery", "31–80 kids: $674 1st hour, then $599/hour + delivery")
                              .replace("80+ kids: from $800/hour + delivery", "80+ kids: from $875 1st hour, then $800/hour + delivery")
                             for s in prod["specs"]] + ["Includes $75 setup & takedown"]
    p.write_text(dump_like(raw, data), encoding="utf-8")


def packages() -> None:
    p = ROOT / "data" / "packages.json"
    raw = p.read_text(encoding="utf-8")
    data = json.loads(raw)
    for pkg in data:
        if pkg.get("setupIncluded") or pkg["name"] not in PACKAGES:
            continue
        old, fee = PACKAGES[pkg["name"]]
        pkg["price"] = money(old + fee)
        pkg["setupIncluded"] = True
        for k, v in list(pkg.items()):
            if k not in ("price", "setupFee", "id", "slug", "name", "setupIncluded"):
                pkg[k] = walk(walk(walk(v, anchored), fix_setup_phrases), post_fix)
    p.write_text(dump_like(raw, data), encoding="utf-8")


def seo_pages() -> None:
    files = [ROOT / "data" / n for n in ("seoPages.json", "faqs.json", "homepage.json")] + sorted((ROOT / "data" / "seo").glob("*.json"))
    for f in files:
        raw = f.read_text(encoding="utf-8")
        if '"setupIncludedPrices": true' in raw:
            continue
        data = json.loads(raw)
        new = walk(walk(walk(data, anchored), fix_setup_phrases), post_fix)
        if new != data:
            f.write_text(dump_like(raw, new), encoding="utf-8")


if __name__ == "__main__":
    products()
    packages()
    seo_pages()
    print("done")
