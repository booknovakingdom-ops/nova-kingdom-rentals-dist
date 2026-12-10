#!/usr/bin/env python3
"""Create / refresh the /all-rentals page entry in data/seoPages.json from the live
data files (products, packages, tables & chairs), so prices always match.
The visual catalogue itself is rendered by assets/all-rentals.mjs from the same data.

Run from the repo root, then run scripts/generate_static_route_html.py.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEO = ROOT / "data" / "seoPages.json"
SITEMAP = ROOT / "sitemap.xml"
SLUG = "all-rentals"


def load(name):
    return json.loads((ROOT / "data" / name).read_text(encoding="utf-8"))


def money(p):
    return p["price"].split(" (")[0]


def main():
    products = {p["slug"]: p for p in load("products.json")}
    packages = load("packages.json")
    tc = load("tablesAndChairs.json")["items"]

    def line(slugs):
        out = []
        for s in slugs:
            p = products.get(s)
            if not p:
                continue
            extra = " (coming soon)" if "Coming Soon" in p.get("status", "") else ""
            out.append(f"{p['name']} {money(p)}{extra}")
        return ", ".join(out)

    faq = [
        {"question": "How much are bouncy castle and inflatable rentals?",
         "answer": "Bouncy castles and combos: " + line(["crown-dino-combo", "crown-island-combo", "crown-ice-palace-combo", "crown-dash", "crown-climber", "crown-island-combo-with-pool", "crown-safari", "crown-pirate-adventure", "crown-play-palace"]) +
                   ". Setup and takedown is $75 to $125 per inflatable, with $25 less for each extra item."},
        {"question": "How much are obstacle course and water slide rentals?",
         "answer": "Obstacle courses and big attractions: " + line(["crown-quest", "crown-rush-42", "72-ft-obstacle-course", "nova-reef-runner", "meltdown-challenge"]) +
                   ". Water slides: " + line(["crown-cascade", "nova-surf-slide"]) + ". Setup and takedown is $75 to $150 per item."},
        {"question": "How much are games, foam parties and photo booths?",
         "answer": "Interactive games: " + line(["crown-axe-challenge", "crown-kick-darts", "nova-hoops-challenge"]) +
                   ". Foam parties: " + line(["kids-foam-party", "inflatable-foam-pit"]) +
                   ". Photo and video booths: " + line(["360-video-booth", "mirror-photo-booth"]) + "."},
        {"question": "How much are tables, chairs, tents and the LED dance floor?",
         "answer": "; ".join(f"{i['name']} {i['price']}" for i in tc) + "."},
        {"question": "What party packages do you offer?",
         "answer": "; ".join(f"{p['name']} {p['price']} (+ {p.get('setupFee', 'setup quoted')} setup and takedown)" for p in packages) + "."},
        {"question": "Is delivery included?",
         "answer": "No. Delivery is extra and quoted based on your event address. Our team delivers, sets up and takes down every item."},
        {"question": "How do I book several items at once?",
         "answer": "Tap Add to Quote on every item you want, then open your quote and send it with your event date and address. We confirm availability, delivery and the final price before booking. A 30% deposit confirms your date."},
    ]
    page = {
        "slug": SLUG,
        "regionType": "local",
        "title": "All Rentals & Prices | Nova Kingdom Rentals",
        "metaTitle": "All Party Rentals & Prices | Nova Kingdom Rentals NS",
        "metaDescription": "Every Nova Kingdom Rentals item and price in one place: bouncy castles from $349, water slides, obstacle courses, foam parties, photo booths, LED dance floor, tents, tables, chairs and packages.",
        "eyebrow": "Price list",
        "h1": "All Rentals & Prices",
        "heroText": "Everything we rent, with prices, in one place. Tap Add to Quote on as many items as you like and send one request.",
        "intro": ("Nova Kingdom Rentals is based in Bridgewater, Nova Scotia, and delivers across Nova Scotia, New Brunswick and PEI. "
                  "This page lists every rental we offer with its price: bouncy castles and combos, obstacle courses, water slides, interactive games, "
                  "foam parties, the 360 Video Booth and Mirror Photo Booth, the LED dance floor, tents, tables and chairs, lawn games and party packages. "
                  "Setup and takedown is listed with each item, and delivery is quoted based on your address."),
        "serviceAreaText": "Our team delivers, sets up and takes down every rental across Nova Scotia, New Brunswick and Prince Edward Island. Delivery is quoted based on your address. Availability and final pricing are confirmed before booking.",
        "bestFor": ["Birthday parties", "School events and proms", "Weddings and corporate events", "Community festivals"],
        "featuredProductIds": [],
        "faq": faq,
        "ctaHeading": "Ready to plan your event?",
        "ctaText": "Add the items you want to your quote, or send your event date and address and we will recommend the best setup for your crowd and budget.",
        "hideServiceCards": True,
        "links": [
            {"label": "Inflatables", "href": "/rentals"},
            {"label": "Packages", "href": "/packages"},
            {"label": "Event Essentials", "href": "/tables-and-chairs"},
            {"label": "FAQ", "href": "/faq"},
        ],
    }
    raw = SEO.read_text(encoding="utf-8")
    pages = [p for p in json.loads(raw) if p["slug"] != SLUG]
    pages.append(page)
    SEO.write_text(json.dumps(pages, indent=1, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""), encoding="utf-8")

    sm = SITEMAP.read_text(encoding="utf-8")
    if f"/{SLUG}</loc>" not in sm:
        sm = sm.replace("\n</urlset>", f"\n  <url>\n    <loc>https://novakingdomrentals.com/{SLUG}</loc>\n    <lastmod>2026-12-10</lastmod>\n    <changefreq>weekly</changefreq>\n    <priority>0.9</priority>\n  </url>\n</urlset>")
        SITEMAP.write_text(sm, encoding="utf-8")
    print("all-rentals page refreshed;", len(faq), "FAQ answers")


if __name__ == "__main__":
    main()
