#!/usr/bin/env python3
"""Keep an auto-generated rental catalogue section at the end of /llms.txt in sync with
data/products.json and data/packages.json (names, prices, status, URLs). Only the text
between the markers is rewritten; the hand-written part of llms.txt is never touched.
Called by scripts/generate_static_route_html.py.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import nkseo  # noqa: E402

START = "## Rental catalogue (auto-updated from the website data)"
END = "## End of auto-updated catalogue"

CATEGORY_PAGES = [
    ("All rentals & prices", "/all-rentals"), ("Bounce houses & combos", "/bouncy-castle-rentals"),
    ("Obstacle courses", "/obstacle-course-rentals"), ("Water slides", "/water-slide-rentals"),
    ("Interactive games", "/interactive-game-rentals"), ("Foam parties", "/foam-party-rentals"),
    ("Photo & video booths", "/photo-booth-rentals"), ("Tents", "/tent-rentals"),
    ("Tables & chairs", "/table-and-chair-rentals"), ("Lawn games", "/lawn-game-rentals"),
    ("Party packages", "/party-packages"),
]


def section(root: Path) -> str:
    prods = nkseo.load_json(root / "data" / "products.json", [])
    pkgs = nkseo.load_json(root / "data" / "packages.json", [])
    lines = [START, "", "Prices are in CAD. Delivery is quoted by address. Setup and takedown fees are listed on each item page.", ""]
    for p in prods:
        fee = f"; setup & takedown ${p['setupFee']}" if p.get("setupFee") else ""
        lines.append(f"- {p['name']} — {p['price']}{fee} — {p.get('status', '')} — {nkseo.BASE_URL}/rentals/{p['slug']}")
    if pkgs:
        lines.append("")
        for p in pkgs:
            fee = f"; setup & takedown {p['setupFee']}" if p.get("setupFee") else ""
            lines.append(f"- Package: {p['name']} — {p['price']}{fee} — {nkseo.BASE_URL}/packages")
    lines += ["", "Category pages:"]
    for name, path in CATEGORY_PAGES:
        if nkseo.file_for_path(root, path).exists():
            lines.append(f"- {name}: {nkseo.BASE_URL}{path}")
    lines += ["", END]
    return "\n".join(lines)


def update(root: Path = nkseo.ROOT) -> bool:
    f = root / "llms.txt"
    if not f.exists():
        return False
    txt = f.read_text(encoding="utf-8")
    new_sec = section(root)
    if START in txt and END in txt:
        new = txt[:txt.index(START)] + new_sec + txt[txt.index(END) + len(END):]
    else:
        new = txt.rstrip("\n") + "\n\n" + new_sec + "\n"
    if new != txt:
        f.write_text(new, encoding="utf-8")
        return True
    return False


if __name__ == "__main__":
    print("llms.txt updated" if update() else "llms.txt already up to date")
