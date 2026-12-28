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


# Category pages ("See All" targets). The catalogue grid itself is rendered by
# assets/all-rentals.mjs from data/products.json, so prices always match.
CATEGORIES = [
    {"slug": "bouncy-castle-rentals", "h1": "Bounce House & Combo Rentals",
     "slugs": ["crown-island-combo", "crown-dino-combo", "crown-ice-palace-combo", "crown-island-combo-with-pool", "crown-pirate-adventure", "crown-play-palace"],
     "what": "bounce houses and bounce-and-slide combos", "fee": "Setup and takedown is $150 to $299 per inflatable, and each extra item is $25 less."},
    {"slug": "obstacle-course-rentals", "h1": "Obstacle Course Rentals",
     "slugs": ["crown-dash", "crown-quest", "crown-safari", "nova-reef-runner", "crown-rush-42", "72-ft-obstacle-course"],
     "what": "inflatable obstacle courses", "fee": "Setup and takedown is $150 to $299 per item, and each extra item is $25 less."},
    {"slug": "interactive-game-rentals", "h1": "Interactive Game Rentals",
     "slugs": ["crown-axe-challenge", "crown-kick-darts", "nova-hoops-challenge", "crown-climber", "meltdown-challenge"],
     "what": "interactive inflatable games", "fee": "Setup and takedown is $100 per game ($150 for Crown Climber, $299 for Meltdown Challenge), and each extra item is $25 less."},
    {"slug": "water-slide-rentals", "h1": "Water Slide Rentals",
     "slugs": ["crown-cascade", "nova-surf-slide"],
     "what": "inflatable water slides", "fee": "Setup and takedown is $150 to $199 per slide, and each extra item is $25 less."},
    {"slug": "foam-party-rentals", "h1": "Foam Party Rentals",
     "slugs": ["kids-foam-party", "inflatable-foam-pit"],
     "what": "foam parties and the inflatable foam pit", "fee": "Hosted foam parties include setup by our team; the Inflatable Foam Pit has a $150 setup and takedown fee."},
    {"slug": "photo-booth-rentals", "h1": "Photo & Video Booth Rentals",
     "slugs": ["360-video-booth", "mirror-photo-booth"],
     "what": "360 video booth and mirror photo booth rentals", "fee": "An operator or attendant, setup and takedown are included with both booths."},
    {"slug": "table-and-chair-rentals", "h1": "Table & Chair Rentals",
     "slugs": [], "tables_chairs": True,
     "what": "tables and chairs", "fee": "Chairs and tables are priced each; delivery is quoted with your order. Standalone table and chair orders have a minimum order."},
    {"slug": "lawn-game-rentals", "h1": "Lawn Game Rentals", "slugs": [], "lawn": True,
     "what": "giant lawn games", "fee": "Individual games are $30 (Cornhole and Giant Connect 4 $45), or choose 5 games $175, 10 games $250 or all 12 games $280."},
    {"slug": "party-packages", "h1": "Party Packages", "slugs": [], "packages": True,
     "what": "party packages", "fee": "Each package lists its own setup and takedown fee."},
]


def category_pages(products):
    out = []
    for c in CATEGORIES:
        items = [products[s] for s in c["slugs"] if s in products]
        parts = [f"{p['name']} {money(p)}" + (" (coming soon)" if "Coming Soon" in p.get("status", "") else "") for p in items]
        if c.get("tables_chairs"):
            parts += [f"{i['name']} {i['price'].split(' ·')[0]}" for i in TC if not re.search(r"tent|dance floor", i["name"], re.I)]
        if c.get("lawn"):
            parts += [g["name"] for g in LAWN]
        if c.get("packages"):
            parts += [f"{p['name']} {p['price']}" for p in PACKAGES]
        prices = ", ".join(parts)
        out.append({
            "slug": c["slug"],
            "regionType": "local",
            "eyebrow": "Explore Nova Kingdom Rentals",
            "title": f"{c['h1']} | Nova Kingdom Rentals",
            "metaTitle": f"{c['h1']} Nova Scotia | Prices | Nova Kingdom Rentals",
            "metaDescription": f"All our {c['what']} with prices, delivered from Bridgewater across Nova Scotia, New Brunswick and PEI. Add to your quote in one tap.",
            "h1": c["h1"],
            "heroText": f"Every one of our {c['what']}, with prices. Tap Add to Quote on as many as you like.",
            "intro": f"Nova Kingdom Rentals delivers {c['what']} from Bridgewater across Nova Scotia, New Brunswick and PEI. Prices: {prices}. {c['fee']} Delivery is quoted based on your address.",
            "serviceAreaText": "Our team delivers, sets up and takes down every rental. Delivery is quoted based on your address, and availability and final pricing are confirmed before booking.",
            "bestFor": ["Birthday parties", "School events", "Community festivals", "Corporate events"],
            "featuredProductIds": [],
            "faq": [
                {"question": f"How much are {c['what']} to rent?", "answer": f"{prices}. {c['fee']} Delivery is quoted based on your address."},
                {"question": "How do I book?", "answer": "Tap Add to Quote on the items you want, then send your quote with your event date and address. We confirm availability and the final price, and a 50% deposit reserves your date."},
            ],
            "ctaHeading": "Ready to plan your event?",
            "ctaText": "Add the items you want to your quote, or send your event date and address and we will recommend the best setup.",
            "hideServiceCards": True,
            "links": [{"label": "All Rentals & Prices", "href": "/all-rentals"}, {"label": "Packages", "href": "/packages"}],
        })
    return out


TC, LAWN, PACKAGES = [], [], []
RETIRED = {"event-essentials"}  # replaced by /tent-rentals + /table-and-chair-rentals


def main():
    products = {p["slug"]: p for p in load("products.json")}
    packages = load("packages.json")
    tc = load("tablesAndChairs.json")["items"]
    TC[:] = tc
    LAWN[:] = load("lawnGames.json")
    PACKAGES[:] = packages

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
         "answer": "Bounce houses and combos: " + line(["crown-island-combo", "crown-dino-combo", "crown-ice-palace-combo", "crown-island-combo-with-pool", "crown-pirate-adventure", "crown-play-palace"]) +
                   ". Setup and takedown is $150 to $299 per inflatable, with $25 less for each extra item."},
        {"question": "How much are obstacle course and water slide rentals?",
         "answer": "Obstacle courses: " + line(["crown-dash", "crown-quest", "crown-safari", "nova-reef-runner", "crown-rush-42", "72-ft-obstacle-course"]) +
                   ". Water slides: " + line(["crown-cascade", "nova-surf-slide"]) + ". Setup and takedown is $150 to $299 per item."},
        {"question": "How much are games, foam parties and photo booths?",
         "answer": "Interactive games: " + line(["crown-axe-challenge", "crown-kick-darts", "nova-hoops-challenge", "crown-climber", "meltdown-challenge"]) +
                   ". Foam parties: " + line(["kids-foam-party", "inflatable-foam-pit"]) +
                   ". Photo and video booths: " + line(["360-video-booth", "mirror-photo-booth"]) + "."},
        {"question": "How much are tables, chairs, tents and the LED dance floor?",
         "answer": "; ".join(f"{i['name']} {i['price']}" for i in tc) + "."},
        {"question": "What party packages do you offer?",
         "answer": "; ".join(f"{p['name']} {p['price']} (+ {p.get('setupFee', 'setup quoted')} setup and takedown)" for p in packages) + "."},
        {"question": "Is delivery included?",
         "answer": "No. Delivery is extra and quoted based on your event address. Our team delivers, sets up and takes down every item."},
        {"question": "How do I book several items at once?",
         "answer": "Tap Add to Quote on every item you want, then open your quote and send it with your event date and address. We confirm availability, delivery and the final price before booking. A 50% deposit confirms your date."},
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
    cats = category_pages(products)
    cat_slugs = {c["slug"] for c in cats}
    raw = SEO.read_text(encoding="utf-8")
    pages = [p for p in json.loads(raw) if p["slug"] != SLUG and p["slug"] not in cat_slugs and p["slug"] not in RETIRED]
    pages.append(page)
    pages.extend(cats)
    SEO.write_text(json.dumps(pages, indent=1, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""), encoding="utf-8")

    sm = SITEMAP.read_text(encoding="utf-8")
    for slug in RETIRED:
        sm = re.sub(r"\s*<url>\s*<loc>https://novakingdomrentals\.com/" + re.escape(slug) + r"</loc>.*?</url>", "", sm, flags=re.S)
    for slug in [SLUG] + sorted(cat_slugs):
        if f"/{slug}</loc>" not in sm:
            sm = sm.replace("\n</urlset>", f"\n  <url>\n    <loc>https://novakingdomrentals.com/{slug}</loc>\n    <lastmod>2026-12-11</lastmod>\n    <changefreq>weekly</changefreq>\n    <priority>0.8</priority>\n  </url>\n</urlset>")
    SITEMAP.write_text(sm, encoding="utf-8")
    print("all-rentals page refreshed;", len(faq), "FAQ answers")


if __name__ == "__main__":
    main()
