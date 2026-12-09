#!/usr/bin/env python3
"""Create / refresh 'LED Dance Floor Rental <Town>' pages for every town that has a
party-rentals-<town>-<prov> page, add them to sitemap.xml, and link each party page
to its LED page. Safe to re-run (replaces only led-dance-floor-rental-* pages).

Run from the repo root, then run scripts/generate_static_route_html.py.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEO = ROOT / "data" / "seoPages.json"
SITEMAP = ROOT / "sitemap.xml"
PREFIX = "led-dance-floor-rental-"
PROV = {"ns": ("NS", "Nova Scotia"), "nb": ("NB", "New Brunswick"), "pei": ("PEI", "Prince Edward Island"), "pe": ("PEI", "Prince Edward Island")}
TODAY = "2026-12-10"

FEATURES = ("customizable RGB LED lighting, interactive motion-reactive lighting, dynamic 3D visual effects, "
            "magnetic modular panels and a heavy-duty, non-slip surface")


def town_of(page, prov_short):
    name = re.sub(r"^.*?\bin\s+", "", page["h1"]).strip() if " in " in page["h1"] else re.sub(r"^Party Rentals\s+", "", page["h1"]).strip()
    return re.sub(r"\s+(NS|NB|PEI|PE)$", "", name).strip()


def build(page, slug_town, prov_key, town, led_slugs):
    short, full = PROV[prov_key]
    slug = PREFIX + slug_town + "-" + prov_key
    where = f"{town} {short}"
    if prov_key == "ns":
        area = (f"{where} is part of our Nova Scotia service area from our Bridgewater base. Delivery, setup and takedown "
                "are quoted based on your address and event. Availability and final pricing are confirmed before your booking is finalized.")
    else:
        area = (f"Nova Kingdom Rentals is based in Bridgewater, Nova Scotia, and welcomes {full} bookings. Travel, delivery, "
                "setup and takedown are quoted based on your event address. Availability and final pricing are confirmed before your booking is finalized.")
    nearby = [c["label"] for c in page.get("cityLinks", [])][:6]
    city_links = []
    for c in page.get("cityLinks", []):
        m = re.match(r"^/party-rentals-(.+)$", c.get("href", ""))
        if m and (PREFIX + m.group(1)) in led_slugs:
            city_links.append({"label": c["label"], "href": "/" + PREFIX + m.group(1)})
    faq = [
        {"question": f"How much does an LED dance floor rental cost in {where}?",
         "answer": f"Our 12 × 12 ft LED dance floor starts at $1,099 per event in {where}. Delivery, setup and takedown fees apply and are quoted based on your event address. Final pricing is confirmed before booking."},
        {"question": "How big is the LED dance floor?",
         "answer": "The LED dance floor is 12 × 12 ft (144 sq. ft.), built from magnetic modular panels with a heavy-duty, non-slip surface."},
        {"question": f"What events is the LED dance floor good for in {where}?",
         "answer": "It is a great fit for weddings and receptions, corporate events, birthday celebrations, school dances and proms, holiday parties and private celebrations."},
        {"question": "What do I need for the LED dance floor?",
         "answer": "A flat, level installation surface. Our team handles professional setup and takedown. Advance booking is recommended, especially for wedding and prom season."},
        {"question": f"How do I book an LED dance floor in {where}?",
         "answer": f"Tap Request a Quote and send your event date, venue or address in {where}, event type and guest count. We confirm availability, delivery, setup and takedown, then send your quote."},
    ]
    if nearby:
        faq.insert(4, {"question": f"Do you deliver the LED dance floor near {town}?",
                       "answer": f"Yes. We also serve communities near {town}, including {', '.join(nearby)}. Delivery is quoted based on your event address."})
    local = ""
    intro_txt = re.sub(r"\b(St|Ste|Mt)\.", r"\1§", page.get("intro", ""))
    mb = re.search(r"brings party rentals to " + re.escape(re.sub(r"\b(St|Ste|Mt)\.", r"\1§", town)) + r", (an? [^.]{15,200})\.", intro_txt)
    if mb:
        local = f" {town} is {mb.group(1)}.".replace("§", ".")
    for sent in ([] if local else re.split(r"(?<!St\.)(?<!Ste\.)(?<!Mt\.)(?<=[.!?])\s+", page.get("intro", "") + " " + page.get("heroText", ""))):
        sent = sent.strip()
        if (sent.startswith(town + " ") or sent.startswith(town + "'") or sent.startswith(town + "’")) and not re.search(
                r"close to our|service area|base|Nova Kingdom|request a quote|delivery|rental|inflatable|bounc|party|booking", sent, re.I) and 40 < len(sent) < 260:
            local = " " + sent
            break
    hero = page.get("heroText", "")
    m = re.search(r"—\s*(.+?)\s*—", hero)
    if not local and m and len(m.group(1)) > 20:
        local = f" {town} is {m.group(1).rstrip('.')}."
        local = local.replace(f" {town} is a ", f" {town} is a ").replace(f" {town} is {town} ", f" {town} is ")
    return {
        "slug": slug,
        "regionType": page.get("regionType", "local"),
        "title": f"LED Dance Floor Rental {where} | Nova Kingdom Rentals",
        "metaTitle": f"LED Dance Floor Rental {where} | From $1,099 | Nova Kingdom Rentals",
        "metaDescription": f"Rent a 12 x 12 ft LED dance floor in {where} from $1,099. Colour-changing, motion-reactive lights and 3D effects for weddings, proms and corporate events.",
        "h1": f"LED Dance Floor Rental in {where}",
        "heroText": f"Light up your {town} event with our 12 × 12 ft LED dance floor — colour-changing lights and 3D visual effects, from $1,099.",
        "intro": (f"Nova Kingdom Rentals offers LED dance floor rentals in {town}, {full}. Our 12 × 12 ft (144 sq. ft.) LED dance floor "
                  f"brings your celebration to life with vibrant colour-changing lighting and stunning 3D visual effects, featuring {FEATURES}. "
                  f"Prices start at $1,099 per event, with delivery, setup and takedown fees quoted based on your address.{local} "
                  "It is a great fit for weddings, receptions, proms, corporate events and private celebrations."),
        "serviceAreaText": area,
        "bestFor": ["Weddings and receptions", "Corporate events", "Birthday celebrations", "School dances and proms", "Holiday parties", "Private celebrations"],
        "featuredProductIds": ["led-dance-floor"],
        "images": [{"src": "/images/led-dance-floor.jpg", "alt": f"LED dance floor rental in {where}",
                    "caption": "LED Dance Floor — 12 × 12 ft · from $1,099", "href": "/rentals/led-dance-floor"}],
        "links": [
            {"label": "LED Dance Floor", "href": "/rentals/led-dance-floor"},
            {"label": "Event Essentials", "href": "/tables-and-chairs"},
            {"label": f"Party rentals in {town}", "href": "/" + page["slug"]},
            {"label": "Tent Rentals", "href": "/tent-rentals"},
        ],
        "faq": faq,
        "ctaHeading": f"Request a quote for an LED dance floor in {where}",
        "ctaText": f"Send your event date, venue or address in {where}, event type and guest count. We will confirm availability, delivery, setup and takedown, and send your quote.",
        **({"cityLinks": city_links, "cityLinksTitle": "LED dance floor rentals nearby"} if city_links else {}),
    }


def main():
    raw = SEO.read_text(encoding="utf-8")
    pages = json.loads(raw)
    pages = [p for p in pages if not p["slug"].startswith(PREFIX)]
    party = []
    for p in pages:
        m = re.match(r"^party-rentals-(.+)-(ns|nb|pei|pe)$", p["slug"])
        if m:
            party.append((p, m.group(1), m.group(2)))
    led_slugs = {PREFIX + t + "-" + k for _, t, k in party}
    new = [build(p, t, k, town_of(p, k), led_slugs) for p, t, k in party]
    # link each party page to its LED page
    for p, t, k in party:
        href = "/" + PREFIX + t + "-" + k
        links = p.setdefault("links", [])
        links[:] = [l for l in links if l.get("href") != href]
        links.append({"label": f"LED dance floor rental in {town_of(p, k)}", "href": href})
    pages.extend(new)
    SEO.write_text(json.dumps(pages, indent=1, ensure_ascii=False) + ("\n" if raw.endswith("\n") else ""), encoding="utf-8")

    sm = SITEMAP.read_text(encoding="utf-8")
    sm = re.sub(r"\s*<url>\s*<loc>https://novakingdomrentals\.com/" + PREFIX + r"[^<]*</loc>.*?</url>", "", sm, flags=re.S)
    entries = "".join(
        f"\n  <url>\n    <loc>https://novakingdomrentals.com/{n['slug']}</loc>\n    <lastmod>{TODAY}</lastmod>\n"
        f"    <changefreq>monthly</changefreq>\n    <priority>0.6</priority>\n  </url>" for n in new)
    sm = sm.replace("\n</urlset>", entries + "\n</urlset>")
    SITEMAP.write_text(sm, encoding="utf-8")
    print(f"{len(new)} LED dance floor city pages")


if __name__ == "__main__":
    main()
