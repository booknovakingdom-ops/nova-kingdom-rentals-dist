#!/usr/bin/env python3
"""Generate static HTML entrypoints with route-specific SEO metadata.

This repository is a built Vite/React SPA. Apache falls back unknown routes to
/index.html, so crawlers that do not execute JavaScript otherwise see only the
homepage head on inner routes. This script keeps the SPA body/assets unchanged
and writes /<route>/index.html files whose initial HTML head matches the route.
"""
from __future__ import annotations

import html
import json
import re
import shutil
from urllib.parse import quote
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BASE_URL = "https://novakingdomrentals.com"
GENERAL_IMAGE = "/images/packages/kingdom-deluxe-package.jpg"
RENTALS_IMAGE = "/images/crown-island-combo.jpeg"
BOOTH_IMAGE = "/images/360-video-booth.jpg"
LAWN_IMAGE = "/images/lawn-games/cornhole.png"
LOGO_IMAGE = "/images/nova-kingdom-rentals-logo.png"

BOOTH_SLUGS = {
    "360-video-booth-rental-nova-scotia",
    "photo-booth-rental-bridgewater-ns",
    "360-video-booth-rental-new-brunswick",
    "360-video-booth-rental-pei",
    "photo-booth-rental-halifax-ns",
    "photo-booth-rental-moncton-nb",
    "photo-booth-rental-charlottetown-pei",
    "photo-booth-rentals-maritimes",
    "event-photo-booth-rental-atlantic-canada",
    "360-video-booth-event-ideas",
}
GENERATED_MARKER = "<!-- Generated static route HTML: do not edit by hand. Run scripts/generate_static_route_html.py. -->"

# Bridgewater, Nova Scotia geo coordinates
GEO_LAT = 44.3737
GEO_LNG = -64.5207


def load_json(path: str) -> Any:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def absolute_url(path: str) -> str:
    if path.startswith("http://") or path.startswith("https://"):
        return path
    if not path.startswith("/"):
        path = f"/{path}"
    return f"{BASE_URL}{quote(path, safe='/')}"


def route_url(path: str) -> str:
    return f"{BASE_URL}{quote(path, safe='/')}"


def h(value: str) -> str:
    return html.escape(value, quote=True)


def money_value(value: str | int | float | None) -> str | None:
    if value is None:
        return None
    cleaned = re.sub(r"[^0-9.]", "", str(value))
    return cleaned or None


def website_schema(site_info: dict[str, Any]) -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "@id": f"{BASE_URL}/#website",
        "url": f"{BASE_URL}/",
        "name": site_info["businessName"],
        "description": "Bouncy castle and inflatable rentals from Bridgewater, Nova Scotia. Water slides, interactive games, lawn games, 360 Video Booth, and party packages.",
        "inLanguage": "en-CA",
        "publisher": {"@id": f"{BASE_URL}/#organization"},
        "potentialAction": {
            "@type": "SearchAction",
            "target": {
                "@type": "EntryPoint",
                "urlTemplate": f"{BASE_URL}/rentals?q={{search_term_string}}",
            },
            "query-input": "required name=search_term_string",
        },
    }


GBP_URL = "https://g.page/r/CZXOs7GUjxR5EBI"
CATALOG_OFFERS: list[dict[str, Any]] = []


def build_catalog_offers(products: list[dict[str, Any]]) -> None:
    """Price list for AI/search engines: every bookable rental with its price."""
    CATALOG_OFFERS.clear()
    for p in products:
        price = re.sub(r"[^0-9.]", "", str(p.get("price", "")).split("/")[0])
        if not price:
            continue
        offer: dict[str, Any] = {
            "@type": "Offer",
            "priceCurrency": "CAD",
            "price": price,
            "url": f"{BASE_URL}/rentals/{p['slug']}",
            "itemOffered": {"@type": "Service", "name": p["name"] + " rental", "category": p.get("category"), "url": f"{BASE_URL}/rentals/{p['slug']}"},
        }
        if p.get("setupFee"):
            offer["description"] = f"Price includes ${p['setupFee']} setup and takedown; delivery quoted by address."
        CATALOG_OFFERS.append(offer)


def business_schema(site_info: dict[str, Any], *, homepage: bool = False) -> dict[str, Any]:
    schema: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": ["LocalBusiness", "EntertainmentBusiness"],
        "@id": f"{BASE_URL}/#localbusiness",
        "name": site_info["businessName"],
        "legalName": site_info.get("legalOwner"),
        "url": f"{BASE_URL}/",
        "telephone": "+1-902-990-0005",
        "email": site_info.get("email"),
        "image": absolute_url(RENTALS_IMAGE),
        "logo": {
            "@type": "ImageObject",
            "@id": f"{BASE_URL}/#logo",
            "url": absolute_url(LOGO_IMAGE),
            "contentUrl": absolute_url(LOGO_IMAGE),
            "caption": site_info["businessName"],
        },
        "priceRange": "$$",
        "currenciesAccepted": "CAD",
        "paymentAccepted": "e-Transfer, Credit card, Cheque (schools and organizations)",
        "description": "Bridgewater, Nova Scotia party rental company: bouncy castles and combos from $349, water slides, the 72 ft Obstacle Course, interactive games, foam parties, 360 Video Booth and Mirror Photo Booth, tents, tables and chairs, and party packages. Our team delivers, sets up and takes down across Nova Scotia, New Brunswick and Prince Edward Island. Setup and takedown from $35 to $150 per item; delivery quoted by address.",
        "address": {
            "@type": "PostalAddress",
            "addressLocality": "Bridgewater",
            "addressRegion": "Nova Scotia",
            "postalCode": "B4V",
            "addressCountry": "CA",
        },
        "geo": {
            "@type": "GeoCoordinates",
            "latitude": GEO_LAT,
            "longitude": GEO_LNG,
        },
        "areaServed": [
            {"@type": "City", "name": "Bridgewater", "containedInPlace": {"@type": "State", "name": "Nova Scotia"}},
            {"@type": "Place", "name": "South Shore Nova Scotia"},
            {"@type": "State", "name": "Nova Scotia"},
            {"@type": "Place", "name": "Halifax Regional Municipality"},
            {"@type": "State", "name": "New Brunswick"},
            {"@type": "State", "name": "Prince Edward Island"},
            {"@type": "Place", "name": "Maritimes"},
            {"@type": "Place", "name": "Atlantic Canada"},
        ],
        "hasMap": GBP_URL,
        "openingHoursSpecification": [{
            "@type": "OpeningHoursSpecification",
            "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
            "opens": "08:00",
            "closes": "21:00",
        }],
        "knowsAbout": [
            "bouncy castle rentals",
            "inflatable rentals",
            "water slide rentals",
            "interactive game rentals",
            "lawn game rentals",
            "360 video booth rental",
            "party packages",
            "school event rentals",
            "community event rentals",
            "festival inflatable rentals",
            "obstacle course rentals",
            "water slide rentals",
            "foam party rentals",
            "photo booth rentals",
            "tent rentals",
            "table and chair rentals",
        ],
        "hasOfferCatalog": {
            "@type": "OfferCatalog",
            "name": "Nova Kingdom Rentals — Event Rental Catalogue",
            "url": f"{BASE_URL}/rentals",
        },
    }
    schema["sameAs"] = [link["href"] for link in site_info.get("socialLinks", [])] + [GBP_URL]
    if homepage:
        schema["hasOfferCatalog"]["itemListElement"] = CATALOG_OFFERS
    return schema


def organization_schema(site_info: dict[str, Any]) -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "Organization",
        "@id": f"{BASE_URL}/#organization",
        "name": site_info["businessName"],
        "legalName": site_info.get("legalOwner"),
        "url": f"{BASE_URL}/",
        "logo": {
            "@type": "ImageObject",
            "@id": f"{BASE_URL}/#logo",
            "url": absolute_url(LOGO_IMAGE),
            "contentUrl": absolute_url(LOGO_IMAGE),
            "caption": site_info["businessName"],
        },
        "email": site_info.get("email"),
        "telephone": "+1-902-990-0005",
        "address": {
            "@type": "PostalAddress",
            "addressLocality": "Bridgewater",
            "addressRegion": "Nova Scotia",
            "addressCountry": "CA",
        },
        "sameAs": [link["href"] for link in site_info.get("socialLinks", [])] + [GBP_URL],
    }


def breadcrumb_schema(path: str, name: str) -> dict[str, Any]:
    items = [{"@type": "ListItem", "position": 1, "name": "Home", "item": f"{BASE_URL}/"}]
    if path != "/":
        items.append({"@type": "ListItem", "position": 2, "name": name, "item": route_url(path)})
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": items}


def faq_schema(faq_items: list[dict[str, str]] | list[tuple[str, str]]) -> dict[str, Any] | None:
    entities = []
    for item in faq_items:
        if isinstance(item, dict):
            question, answer = item.get("question"), item.get("answer")
        else:
            question, answer = item
        if question and answer:
            entities.append(
                {
                    "@type": "Question",
                    "name": question,
                    "acceptedAnswer": {"@type": "Answer", "text": answer},
                }
            )
    if not entities:
        return None
    return {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": entities}


def howto_schema() -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "HowTo",
        "name": "How to Book an Inflatable Rental from Nova Kingdom Rentals",
        "description": "Book a bouncy castle, inflatable, lawn game, 360 Video Booth, or party package rental from Nova Kingdom Rentals in Bridgewater, Nova Scotia.",
        "totalTime": "PT5M",
        "supply": [
            {"@type": "HowToSupply", "name": "Event date"},
            {"@type": "HowToSupply", "name": "Event address"},
            {"@type": "HowToSupply", "name": "Power access information"},
        ],
        "step": [
            {
                "@type": "HowToStep",
                "position": 1,
                "name": "Choose your rental or package",
                "text": "Browse the lineup at novakingdomrentals.com/rentals or novakingdomrentals.com/packages. Pick the inflatable, lawn games, 360 Video Booth, or package that fits your event type, crowd size, and space.",
                "url": f"{BASE_URL}/rentals",
            },
            {
                "@type": "HowToStep",
                "position": 2,
                "name": "Send your event details",
                "text": "Submit your event date, address, event type, product or package choice, number of guests, setup surface, and power or water access through the contact form at novakingdomrentals.com/contact.",
                "url": f"{BASE_URL}/contact",
            },
            {
                "@type": "HowToStep",
                "position": 3,
                "name": "Receive confirmation and pay deposit",
                "text": "Nova Kingdom Rentals will review your request, confirm availability, travel cost, and setup suitability, then send pricing and deposit details. Your booking is confirmed only after deposit is received.",
                "url": f"{BASE_URL}/contact",
            },
        ],
    }


def product_schema(product: dict[str, Any]) -> dict[str, Any]:
    availability = (
        "https://schema.org/InStock"
        if product.get("status") == "Available Now"
        else "https://schema.org/PreOrder"
    )
    offer: dict[str, Any] = {
        "@type": "Offer",
        "priceCurrency": "CAD",
        "availability": availability,
        "url": route_url(f"/rentals/{product['slug']}"),
        "seller": {"@id": f"{BASE_URL}/#organization"},
        "areaServed": [
            {"@type": "State", "name": "Nova Scotia"},
            {"@type": "Place", "name": "South Shore Nova Scotia"},
        ],
    }
    _pm = re.search(r"[0-9][0-9,]*(?:\.[0-9]+)?", str(product.get("price") or ""))
    price = _pm.group(0).replace(",", "") if _pm else None
    if price:
        offer["price"] = price

    schema: dict[str, Any] = {
        "@context": "https://schema.org",
        "@type": "Product",
        "name": product["name"],
        "image": {
            "@type": "ImageObject",
            "url": absolute_url(product["image"]),
            "contentUrl": absolute_url(product["image"]),
            "name": f"{product['name']} — Nova Kingdom Rentals",
        },
        "description": product.get("fullDescription") or product.get("shortDescription"),
        "brand": {
            "@type": "Brand",
            "name": "Nova Kingdom Rentals",
            "@id": f"{BASE_URL}/#organization",
        },
        "category": product.get("category"),
        "offers": offer,
        "isRelatedTo": {"@id": f"{BASE_URL}/#localbusiness"},
    }

    # Add dimensions if available
    if product.get("dimensions"):
        schema["depth"] = {"@type": "QuantitativeValue", "description": product["dimensions"]}

    return schema


_PROVINCE_SUFFIX = {"ns": "Nova Scotia", "nb": "New Brunswick", "pei": "Prince Edward Island"}
_REGION_NAMES = {
    "nova-scotia": "Nova Scotia",
    "atlantic-canada": "Atlantic Canada",
    "new-brunswick": "New Brunswick",
    "maritimes": "Maritimes",
    "prince-edward-island": "Prince Edward Island",
    "pei": "Prince Edward Island",
}
# Longest-first so "school-event-inflatable-rentals-" wins over "school-event-rentals-".
_SERVICE_PREFIXES = sorted(
    [
        "bouncy-castle-rentals-", "inflatable-rentals-", "water-slide-rentals-", "party-rentals-",
        "kids-foam-party-", "photo-booth-rental-", "photo-booth-rentals-", "lawn-game-rentals-",
        "school-event-inflatable-rentals-", "school-event-rentals-", "community-event-rentals-",
        "360-video-booth-rental-", "festival-inflatable-rentals-", "event-photo-booth-rental-",
        "event-rentals-", "table-and-chair-rentals-", "chair-rentals-", "table-rentals-",
        "foam-machine-rental-", "360-video-booth-rental-", "tent-rentals-",
    ],
    key=len,
    reverse=True,
)


def area_served_name(page: dict[str, Any]) -> str:
    """Derive a clean Place name (e.g. "Kentville, Nova Scotia") from the page slug.

    Avoids dumping the serviceAreaText paragraph into schema. Region and guide
    pages resolve to the region name or fall back to "Nova Scotia".
    """
    rest = page["slug"]
    for prefix in _SERVICE_PREFIXES:
        if rest.startswith(prefix):
            rest = rest[len(prefix):]
            break
    for suffix, province in _PROVINCE_SUFFIX.items():
        if rest.endswith(f"-{suffix}"):
            locality = " ".join(word.capitalize() for word in rest[: -len(suffix) - 1].split("-"))
            return f"{locality}, {province}"
    if rest in _REGION_NAMES:
        return _REGION_NAMES[rest]
    return "Nova Scotia"


def service_schema(page: dict[str, Any], site_info: dict[str, Any]) -> dict[str, Any]:
    """Service schema for SEO location/event pages."""
    return {
        "@context": "https://schema.org",
        "@type": "Service",
        "name": page["title"],
        "description": page["intro"],
        "provider": {"@id": f"{BASE_URL}/#localbusiness"},
        "serviceType": "Event Equipment Rental",
        "areaServed": {"@type": "Place", "name": area_served_name(page)},
        "url": route_url(f"/{page['slug']}"),
        "hasOfferCatalog": {
            "@type": "OfferCatalog",
            "name": f"Nova Kingdom Rentals — {page['title']}",
            "url": route_url(f"/{page['slug']}"),
        },
    }


def item_list_schema(name: str, path: str, items: list[dict[str, str]]) -> dict[str, Any]:
    return {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": name,
        "url": route_url(path),
        "itemListElement": [
            {"@type": "ListItem", "position": index + 1, "name": item["name"], "url": route_url(item["url"])}
            for index, item in enumerate(items)
        ],
    }


def flatten_faqs(faq_data: dict[str, Any]) -> list[tuple[str, str]]:
    pairs: list[tuple[str, str]] = []
    for group in faq_data.get("groups", []):
        pairs.extend((question, answer) for question, answer in group.get("items", []))
    return pairs


# ── Static fallback content ──────────────────────────────────────────────
# Server-rendered body content placed inside <div id="root"> so crawlers, AI
# tools, social scrapers, and no-JS users see readable content immediately.
# React's createRoot().render() replaces this content once the SPA mounts.

FIXED_H1 = {
    "/": "Bouncy Castles & Party Rentals in Bridgewater, Nova Scotia & Atlantic Canada",
    "/rentals": "Inflatable Rentals & Bouncy Castles",
    "/packages": "Party Rental Packages",
    "/lawn-games": "Lawn Game Rentals Bridgewater NS",
    "/tables-and-chairs": "Table and Chair Rentals Bridgewater NS",
    "/about": "About Nova Kingdom Rentals",
    "/service-areas": "Service Areas",
    "/faq": "Bouncy Castle Rental FAQ",
    "/contact": "Check Availability",
}

LAWN_GAME_PRICING = (
    "5 Lawn Games: $175. 10 Lawn Games: $250. All 12 Lawn Games (includes Cornhole): $280. "
    "Cornhole add-on available with 5 or 10 game selections for +$25."
)

HOME_FAQ_QUESTIONS = [
    "Are bookings instantly confirmed online?",
    "What is the wind limit?",
    "Is Silly String allowed?",
    "How far do you deliver?",
]


def render_paragraphs(text: str | None) -> str:
    if not text:
        return ""
    return "".join(f"<p>{h(part.strip())}</p>" for part in re.split(r"\n\s*\n", text) if part.strip())


def render_list(items: list[Any] | None) -> str:
    if not items:
        return ""
    return "<ul>" + "".join(f"<li>{h(str(item))}</li>" for item in items) + "</ul>"


def render_dl(pairs: list[tuple[str, Any]]) -> str:
    cleaned = [(key, value) for key, value in pairs if value]
    if not cleaned:
        return ""
    return "<dl>" + "".join(f"<dt>{h(key)}</dt><dd>{h(str(value))}</dd>" for key, value in cleaned) + "</dl>"


def render_section(title: str, body: str) -> str:
    if not body:
        return ""
    return f"<h2>{h(title)}</h2>{body}"


def render_faq_dl(pairs: list[tuple[str, str]], title: str = "Frequently Asked Questions") -> str:
    if not pairs:
        return ""
    items = "".join(f"<dt>{h(question)}</dt><dd>{h(answer)}</dd>" for question, answer in pairs)
    return f"<h2>{h(title)}</h2><dl>{items}</dl>"


def cta_block(text: str = "Check availability and request a quote") -> str:
    return f'<p class="static-fallback-cta"><a href="/contact">{h(text)}</a></p>'


def render_product_summary_list(products: list[dict[str, Any]]) -> str:
    items = []
    for product in products:
        use = "Wet-use" if product.get("wetUse") else "Dry-use"
        link = f'<a href="/rentals/{h(product["slug"])}">{h(product["name"])}</a>'
        meta_bits = [str(bit) for bit in (product.get("category"), product.get("price"), use) if bit]
        line = link + " - " + ", ".join(h(bit) for bit in meta_bits)
        if product.get("shortDescription"):
            line += f" - {h(product['shortDescription'])}"
        items.append(f"<li>{line}</li>")
    return "<ul>" + "".join(items) + "</ul>"


def render_product_fallback(product: dict[str, Any]) -> str:
    parts: list[str] = []
    if product.get("tagline"):
        parts.append(f"<p><em>{h(product['tagline'])}</em></p>")
    use = "Wet-use" if product.get("wetUse") else "Dry-use"
    parts.append(render_dl([
        ("Price", product.get("price")),
        ("Status", product.get("status")),
        ("Category", product.get("category")),
        ("Duration", product.get("duration")),
        ("Dimensions", product.get("dimensions")),
        ("Capacity", product.get("capacity")),
        ("Use type", use),
    ]))
    full_desc = product.get("fullDescription")
    short_desc = product.get("shortDescription")
    if full_desc:
        parts.append(render_paragraphs(full_desc))
        if short_desc and short_desc.strip() not in full_desc:
            parts.append(f"<p>{h(short_desc)}</p>")
    elif short_desc:
        parts.append(f"<p>{h(short_desc)}</p>")
    parts.append(render_section("Features", render_list(product.get("features"))))
    parts.append(render_section("Best For", render_list(product.get("bestFor"))))
    parts.append(render_section("Specs", render_list(product.get("specs"))))
    if product.get("images"):
        figs = "".join(
            f'<figure class="seo-gallery-item"><img src="{h(img["src"])}" alt="{h(img.get("alt", ""))}" loading="lazy"><figcaption>{h(img.get("caption", ""))}</figcaption></figure>'
            for img in product["images"] if img.get("src")
        )
        parts.append(f'<section class="seo-gallery"><h2>Photos</h2><div class="seo-gallery-grid">{figs}</div></section>')
    parts.append(render_section("Setup Notes", render_list(product.get("setupNotes"))))
    if product.get("category") == "Tent":
        parts.append(
            '<nav class="seo-hub-links" aria-label="Related rental pages"><ul>'
            '<li><a href="/tent-rentals">All Tent Rentals</a></li>'
            '<li><a href="/tables-and-chairs">Event Essentials Hub</a></li>'
            "</ul></nav>"
        )
    parts.append(cta_block(f"Check availability for {product['name']}"))
    return "".join(parts)


def render_homepage_fallback(
    site_info: dict[str, Any],
    products: list[dict[str, Any]],
    packages: list[dict[str, Any]],
    faqs: dict[str, Any],
    homepage: dict[str, Any],
) -> str:
    parts: list[str] = []
    intro_text = homepage.get("intro", {}).get("text")
    if intro_text:
        parts.append(render_paragraphs(intro_text))
    parts.append(render_section("Service Area", f"<p>{h(site_info['serviceArea'])}</p>"))
    parts.append(
        render_section(
            "Real Events",
            '<div class="seo-gallery-grid">'
            '<figure class="seo-gallery-item"><img src="/images/events/community-event-inflatables.jpg" alt="Nova Kingdom Rentals inflatables at a community event in Nova Scotia" loading="lazy"><figcaption>Community event day — our inflatable lineup in action</figcaption></figure>'
            '<figure class="seo-gallery-item"><img src="/images/events/backyard-obstacle-dino-setup.jpg" alt="Backyard bouncy castle and obstacle course setup near Bridgewater Nova Scotia" loading="lazy"><figcaption>Backyard party setup — obstacle course and Dino Combo</figcaption></figure>'
            '<figure class="seo-gallery-item"><img src="/images/events/360-booth-event-setup.jpg" alt="360 Video Booth set up with props at an indoor event in Nova Scotia" loading="lazy"><figcaption>360 Video Booth ready to spin — props included</figcaption></figure>'
            "</div>",
        )
    )
    parts.append(render_section("Our Lineup", render_product_summary_list(products)))
    package_items = []
    for pkg in packages:
        included = ", ".join(pkg.get("includedItems") or pkg.get("included") or [])
        save_bit = f" (save {pkg['savings']})" if pkg.get("savings") else ""
        package_items.append(f"{pkg['name']} - {pkg.get('price', '')}{save_bit}: {included}")
    parts.append(render_section("Party Rental Packages", render_list(package_items)))
    reviews = [
        "Everything was smooth from start to finish.",
        "Easy to deal with and very responsive.",
        "Polite and friendly.",
        "The kids enjoyed the structure and games very much.",
        "The value for the cost was well worth it.",
        "Great tables and chairs.",
        "Great communication and flexibility regarding delivery and pickup.",
        "Awesome and super fun.",
    ]
    reviews_html = "".join(f"<blockquote>&ldquo;{h(q)}&rdquo;</blockquote>" for q in reviews)
    parts.append(render_section("What Customers Say", reviews_html))
    safety_items = [f"{title}: {text}" for title, text in faqs.get("importantNotes", [])]
    parts.append(render_section("Safety & Booking Notes", render_list(safety_items)))
    by_question = dict(flatten_faqs(faqs))
    short_faqs = [(question, by_question[question]) for question in HOME_FAQ_QUESTIONS if question in by_question]
    parts.append(render_faq_dl(short_faqs))
    parts.append(cta_block())
    return "".join(parts)


def render_rentals_fallback(products: list[dict[str, Any]], description: str) -> str:
    parts = [f"<p>{h(description)}</p>", render_product_summary_list(products), cta_block()]
    return "".join(parts)


def render_packages_fallback(packages: list[dict[str, Any]], description: str) -> str:
    parts = [f"<p>{h(description)}</p>"]
    for pkg in packages:
        parts.append(f"<h2>{h(pkg['name'])}</h2>")
        parts.append(render_dl([
            ("Price", pkg.get("price")),
            ("Duration", pkg.get("duration")),
        ]))
        if pkg.get("description"):
            parts.append(f"<p>{h(pkg['description'])}</p>")
        parts.append(render_list(pkg.get("includedItems") or pkg.get("included")))
        if pkg.get("bookingNotes"):
            parts.append(render_list(pkg.get("bookingNotes")))
    parts.append("<p>Final availability and setup suitability are confirmed manually before booking is finalized.</p>")
    parts.append(cta_block("Check availability for a package"))
    return "".join(parts)


def render_lawn_games_fallback(lawn_games: list[dict[str, Any]], description: str) -> str:
    parts = [f"<p>{h(description)}</p>"]
    items = [f"{game['name']}: {game['description']}" for game in lawn_games]
    parts.append(render_section("12 Lawn Games", render_list(items)))
    parts.append(render_section("Lawn Game Packages", f"<p>{h(LAWN_GAME_PRICING)}</p>"))
    parts.append("<p>Lawn games can be booked standalone or added to inflatable and package rentals.</p>")
    parts.append(cta_block())
    return "".join(parts)


def render_tables_chairs_fallback(tables_chairs: dict[str, Any], description: str) -> str:
    parts = [f"<p>{h(description)}</p>"]
    items_html = []
    for item in tables_chairs.get("items", []):
        qty = f" ({item['quantity']} in stock)" if item.get("quantity") else ""
        avail = item.get("availability", "")
        avail_label = "In stock" if avail == "available" else "By request"
        items_html.append(
            f"{h(item['name'])}{h(qty)} — {h(item.get('price', ''))} — {h(avail_label)}. {h(item.get('note', ''))}"
        )
    parts.append(render_section("Available Items", render_list(items_html)))
    gallery = [
        f'<figure class="seo-gallery-item"><img src="{h(item["image"])}" alt="{h(item["name"])} for rent in Nova Scotia" loading="lazy"><figcaption>{h(item["name"])}</figcaption></figure>'
        for item in tables_chairs.get("items", [])
        if item.get("image")
    ]
    if gallery:
        parts.append(
            f'<section class="seo-gallery"><h2>Gallery</h2><div class="seo-gallery-grid">{"".join(gallery)}</div></section>'
        )
    if tables_chairs.get("addOnNote"):
        parts.append(f"<p>{h(tables_chairs['addOnNote'])}</p>")
    if tables_chairs.get("standaloneNote"):
        parts.append(f"<p>{h(tables_chairs['standaloneNote'])}</p>")
    if tables_chairs.get("confirmationNote"):
        parts.append(f"<p>{h(tables_chairs['confirmationNote'])}</p>")
    parts.append(cta_block("Contact us for table and chair availability"))
    return "".join(parts)


def render_faq_page_fallback(faqs: dict[str, Any]) -> str:
    parts: list[str] = []
    for group in faqs.get("groups", []):
        pairs = [(question, answer) for question, answer in group.get("items", [])]
        parts.append(render_faq_dl(pairs, title=group["title"]))
    parts.append(cta_block())
    return "".join(parts)


def render_contact_fallback(site_info: dict[str, Any]) -> str:
    parts = [
        "<p>Use the contact form to send your event details and request availability. "
        "Submitting a request does not confirm your booking.</p>",
        render_section(
            "What to Include",
            render_list([
                "Event date",
                "Event address",
                "Event type (birthday, school, community, festival, corporate, etc.)",
                "Product or package choice",
                "Number of guests / kids",
                "Setup surface (grass, asphalt, concrete, indoor, etc.)",
                "Power and water access",
                "Preferred contact method",
            ]),
        ),
        f"<p>{h(site_info['availabilityNote'])}</p>",
        render_dl([
            ("Phone", site_info.get("phone")),
            ("Email", site_info.get("email")),
        ]),
    ]
    return "".join(parts)


def render_about_fallback(site_info: dict[str, Any]) -> str:
    parts = [
        "<p>Nova Kingdom Rentals is a Bridgewater, Nova Scotia-based inflatable and party rental company "
        "providing bouncy castle rentals, inflatable rentals, water slides, interactive games, lawn games, "
        "a 360 Video Booth, and party rental packages for birthdays, school events, community events, "
        "festivals, corporate events, fundraisers, and family celebrations.</p>",
        f"<p>{h(site_info['serviceArea'])}</p>",
        render_dl([
            ("Insurance", site_info.get("insuranceNote")),
            ("Setup", site_info.get("setupNote")),
            ("Delivery", site_info.get("deliveryNote")),
        ]),
        f"<p>{h(site_info['availabilityNote'])}</p>",
        cta_block(),
    ]
    return "".join(parts)


def render_service_areas_fallback(site_info: dict[str, Any]) -> str:
    parts = [
        f"<p>{h(site_info['serviceArea'])}</p>",
        render_dl([
            ("Delivery", site_info.get("deliveryNote")),
            ("Insurance", site_info.get("insuranceNote")),
            ("Setup", site_info.get("setupNote")),
        ]),
        f"<p>{h(site_info['availabilityNote'])}</p>",
        cta_block("Check availability for your area"),
    ]
    return "".join(parts)


_TOWN_RING: dict[str, list[tuple[str, str]]] = {}


def other_town_links(page: dict[str, Any]) -> list[tuple[str, str]]:
    """Same service in 4 other towns (ring over each service family), so every town page
    gets several plain links from its siblings instead of depending on one hub link."""
    if not _TOWN_RING:
        try:
            import sys as _sys
            _sys.path.insert(0, str(ROOT / "scripts"))
            from enrich_location_pages import split_slug  # type: ignore
            pages = json.loads((ROOT / "data" / "seoPages.json").read_text(encoding="utf-8"))
        except Exception:
            _TOWN_RING["_"] = []
            return []
        fams: dict[str, list[dict[str, Any]]] = {}
        for sp in pages:
            r = split_slug(sp["slug"])
            if r:
                fams.setdefault(r[0], []).append(sp)
        for members in fams.values():
            members.sort(key=lambda x: x["slug"])
            n = len(members)
            if n < 3:
                continue
            for i, sp in enumerate(members):
                picks = []
                for d in (1, -1, 2, -2):
                    o = members[(i + d) % n]
                    if o["slug"] != sp["slug"] and all(o["slug"] != q for q, _ in picks):
                        picks.append((o["slug"], o.get("h1") or o["slug"]))
                _TOWN_RING[sp["slug"]] = picks
        _TOWN_RING.setdefault("_", [])
    return _TOWN_RING.get(page.get("slug", ""), [])


def refresh_auto_tables(pages, products, packages) -> None:
    """Guide tables marked {"auto": "products"|"packages", "slugs"/"names": [...]} always show the
    current name and price from the data files, so a price change never leaves an old price behind."""
    by_slug = {p["slug"]: p for p in products}
    by_name = {p["name"]: p for p in packages}
    for page in pages:
        for sec in page.get("sections", []):
            t = sec.get("table") or {}
            if t.get("auto") == "products":
                for row, slug in zip(t["rows"], t["slugs"]):
                    row[0], row[1] = by_slug[slug]["name"], by_slug[slug]["price"]
            elif t.get("auto") == "packages":
                for row, name in zip(t["rows"], t["names"]):
                    row[0], row[1] = name, by_name[name]["price"]


def render_guide_sections(page: dict[str, Any]) -> str:
    """Long-form guide sections (same content the app renders from page.sections)."""
    out = []
    for s in page.get("sections", []):
        out.append(f'<h2>{h(s["heading"])}</h2>' + "".join(f"<p>{h(p)}</p>" for p in s.get("body", [])))
        t = s.get("table")
        if t:
            out.append('<div class="seo-guide-table"><table><thead><tr>' + "".join(f'<th scope="col">{h(c)}</th>' for c in t["head"])
                       + "</tr></thead><tbody>" + "".join("<tr>" + "".join(f"<td>{h(c)}</td>" for c in r) + "</tr>" for r in t["rows"])
                       + "</tbody></table></div>")
        if s.get("list"):
            out.append(render_list(s["list"]))
        if s.get("links"):
            out.append('<p class="seo-guide-links">' + " ".join(f'<a href="{h(l["href"])}">{h(l["label"])}</a>' for l in s["links"]) + "</p>")
    if out and page.get("updated"):
        out.insert(0, f'<p class="seo-guide-updated">Updated {h(page["updated"])}</p>')
    return "".join(out)


def article_schema(page: dict[str, Any], image: str) -> dict[str, Any]:
    """Article schema for planning guides (author/publisher = the business)."""
    url = route_url(f"/{page['slug']}")
    data = {
        "@context": "https://schema.org", "@type": "Article", "headline": page["h1"][:110],
        "description": page["metaDescription"], "image": image if image.startswith("http") else BASE_URL + image,
        "author": {"@type": "Organization", "name": "Nova Kingdom Rentals", "url": BASE_URL + "/"},
        "publisher": {"@id": f"{BASE_URL}/#localbusiness"}, "mainEntityOfPage": url, "inLanguage": "en-CA",
        "dateModified": page["dateModified"],
    }
    if page.get("datePublished"):
        data["datePublished"] = page["datePublished"]
    return data


def render_seo_page_fallback(
    page: dict[str, Any],
    product_by_id: dict[str, dict[str, Any]],
    product_by_slug: dict[str, dict[str, Any]],
) -> str:
    parts = [f"<p>{h(page['intro'])}</p>"]
    if page.get("serviceAreaText"):
        parts.append(f"<p>{h(page['serviceAreaText'])}</p>")
    parts.append(render_guide_sections(page))
    towns = other_town_links(page)
    if towns:
        parts.append("<h2>Also available in other towns</h2><ul>" + "".join(
            f'<li><a href="/{h(slug)}">{h(label)}</a></li>' for slug, label in towns) + "</ul>")
    if page.get("links"):
        link_items = "".join(
            f'<li><a href="{h(l["href"])}">{h(l["label"])}</a></li>' for l in page["links"] if l.get("href")
        )
        parts.append(f'<nav class="seo-hub-links" aria-label="Related rental pages"><ul>{link_items}</ul></nav>')
    if page.get("cityLinks"):
        city_items = "".join(
            f'<li><a href="{h(l["href"])}">{h(l["label"])}</a></li>' for l in page["cityLinks"] if l.get("href")
        )
        if page.get("cityLinksTitle") == "Towns we serve":
            # main pages: fold the long town list behind one button (links stay crawlable)
            parts.append(
                f'<nav class="seo-city-links seo-city-fold" aria-label="Delivery areas"><details><summary>🚚 See towns we deliver to</summary><ul>{city_items}</ul></details></nav>'
            )
        else:
            parts.append(
                f'<nav class="seo-city-links" aria-label="Delivery areas"><h2>Delivery Areas</h2><ul>{city_items}</ul></nav>'
            )
    gallery = []
    for img in page.get("images", []):
        if not img.get("src"):
            continue
        figure = (
            f'<figure class="seo-gallery-item"><img src="{h(img["src"])}" alt="{h(img.get("alt", ""))}" loading="lazy">'
            f'<figcaption>{h(img.get("caption", ""))}</figcaption></figure>'
        )
        if img.get("href"):
            figure = f'<a href="{h(img["href"])}" class="seo-gallery-link">{figure}<span class="gallery-view-details">View Details</span></a>'
        gallery.append(figure)
    if gallery:
        parts.append(
            f'<section class="seo-gallery"><h2>Gallery</h2><div class="seo-gallery-grid">{"".join(gallery)}</div></section>'
        )
    featured = []
    for product_id in page.get("featuredProductIds", []):
        product = product_by_id.get(product_id) or product_by_slug.get(product_id)
        if product:
            featured.append(product)
    if featured or page.get("comingSoon"):
        featured_html = render_product_summary_list(featured) if featured else ""
        soon_items = "".join(
            f'<li><strong>{h(item["name"])}</strong> — Coming Soon{(" - " + h(item["description"])) if item.get("description") else ""}</li>'
            for item in page.get("comingSoon", [])
        )
        if soon_items:
            if featured_html.endswith("</ul>"):
                featured_html = featured_html[: -len("</ul>")] + soon_items + "</ul>"
            else:
                featured_html = "<ul>" + soon_items + "</ul>"
        parts.append(render_section("Featured Rentals", featured_html))
    if page.get("bestFor"):
        parts.append(render_section("Best For", render_list(page["bestFor"])))
    faq_pairs = [
        (item["question"], item["answer"])
        for item in page.get("faq", [])
        if item.get("question") and item.get("answer")
    ]
    parts.append(render_faq_dl(faq_pairs))
    parts.append(cta_block(page.get("ctaHeading") or "Check availability and request a quote"))
    return "".join(parts)


LOOKING_ELSE_BLOCK = (
    '<section class="looking-else" id="request-other-rentals">'
    "<h2>Looking for Something Else?</h2>"
    "<p>Planning something different? If you don’t see what you need, tell us what you’re looking for. "
    "Nova Kingdom Rentals is always reviewing new event rental items for future inventory.</p>"
    "<p>We already rent tents, tables and chairs, photo booths, generators, speakers and an LED dance floor. Mini golf, "
    "carnival games and other event add-ons may be available by request or added soon.</p>"
    '<p><a href="/request-a-rental">Ask About Other Rentals</a></p>'
    "<p><small>Requests do not guarantee availability. Final availability, pricing, delivery, and setup "
    "requirements are confirmed manually.</small></p>"
    "</section>"
)


# Site-wide crawlable links in every page's initial HTML (the React app replaces this
# summary once it loads, so visitors see no change). Gives search engines a plain <a href>
# path to category, regional and guide pages that otherwise are only linked from JS menus.
EXPLORE_GROUPS = [
    ("Rental categories", [
        ("/all-rentals", "All Rentals & Prices"),
        ("/bouncy-castle-rentals", None), ("/obstacle-course-rentals", None), ("/water-slide-rentals", None),
        ("/interactive-game-rentals", None), ("/foam-party-rentals", None), ("/photo-booth-rentals", None),
        ("/rentals/led-dance-floor", "LED Dance Floor"), ("/tent-rentals", "Tent Rentals"),
        ("/table-and-chair-rentals", None), ("/lawn-game-rentals", None), ("/rentals/generator", "Generator Rental"), ("/rentals/party-speaker", "Party Speaker"), ("/rentals/large-party-speaker", "Large Party Speaker"), ("/rentals/red-carpet-stanchion-set", "Red Carpet & Stanchions"),
        ("/party-packages", None),
    ]),
    ("Areas & events", [
        ("/party-rentals-nova-scotia", None), ("/party-rentals-new-brunswick", None), ("/party-rentals-pei", None),
        ("/inflatable-rentals-atlantic-canada", None), ("/event-rentals-atlantic-canada", None),
        ("/community-event-rentals-nova-scotia", None), ("/festival-inflatable-rentals-atlantic-canada", None),
        ("/school-event-rentals-atlantic-canada", None), ("/school-event-inflatable-rentals-nova-scotia", None),
        ("/school-event-rentals-kentville-ns", None), ("/school-event-rentals-new-minas-ns", None),
        ("/school-event-rentals-windsor-ns", None), ("/school-event-rentals-wolfville-ns", None),
        ("/photo-booth-rentals-maritimes", None), ("/event-photo-booth-rental-atlantic-canada", None),
        ("/360-video-booth-rental-nova-scotia", None), ("/360-video-booth-rental-new-brunswick", None),
        ("/360-video-booth-rental-pei", None), ("/lawn-game-rentals-nova-scotia", None),
        ("/service-areas", "Service Areas"),
    ]),
    ("Planning guides", [
        ("/articles", "Articles & Event Planning Guides"),
        ("/bouncy-castle-rental-cost-nova-scotia", "How Much Does It Cost to Rent a Bouncy Castle in Nova Scotia?"),
        ("/rent-or-buy-bouncy-castle", None),
        ("/table-and-chair-rental-cost-halifax", "How Much Do Table and Chair Rentals Cost in Halifax?"),
        ("/wedding-tent-rental-cost-nova-scotia", "How Much Does a Wedding Tent Rental Cost in Nova Scotia?"),
        ("/how-delivery-charges-work-party-rentals-nova-scotia", "How Delivery Charges Work for Party Rentals in Nova Scotia"),
        ("/why-party-rental-companies-charge-setup-and-takedown-fees", "Why Do Party Rental Companies Charge Setup and Takedown Fees?"),
        ("/birthday-party-inflatable-guide", None), ("/bouncy-castle-space-guide", None),
        ("/wet-vs-dry-inflatable-guide", None), ("/how-to-book-inflatable-rental", None),
        ("/school-event-inflatable-guide", None), ("/community-event-inflatable-guide", None),
        ("/festival-inflatable-planning-guide", None), ("/360-video-booth-event-ideas", None),
    ]),
]
_EXPLORE_CACHE: dict[str, str] = {}


def explore_block(current: str = "") -> str:
    if "html" not in _EXPLORE_CACHE:
        try:
            pages = {"/" + p["slug"]: p for p in json.loads((ROOT / "data" / "seoPages.json").read_text(encoding="utf-8"))}
        except Exception:
            pages = {}
        parts = ['<nav class="site-explore" aria-label="Explore Nova Kingdom Rentals"><h2>Explore Nova Kingdom Rentals</h2>']
        for title, links in EXPLORE_GROUPS:
            items = []
            for href, label in links:
                p = pages.get(href)
                if label is None:
                    if not p:
                        continue  # never link to a page that does not exist
                    label = p.get("h1") or p.get("title") or href
                elif not p and not (ROOT / href.lstrip("/") / "index.html").exists():
                    continue
                items.append(f'<li><a href="{h(href)}">{h(label)}</a></li>')
            if items:
                parts.append(f"<h3>{h(title)}</h3><ul>{''.join(items)}</ul>")
        parts.append("</nav>")
        _EXPLORE_CACHE["html"] = "".join(parts)
    return _EXPLORE_CACHE["html"]


def wrap_fallback(h1: str, body: str) -> str:
    return (f'<section class="static-fallback" aria-label="Page summary"><h1>{h(h1)}</h1>{body}'
            f'{LOOKING_ELSE_BLOCK}{explore_block()}</section>')


def route_metadata(
    *,
    site_info: dict[str, Any],
    products: list[dict[str, Any]],
    packages: list[dict[str, Any]],
    faqs: dict[str, Any],
    seo_pages: list[dict[str, Any]],
    lawn_games: list[dict[str, Any]],
    homepage: dict[str, Any],
    tables_chairs: dict[str, Any],
) -> dict[str, dict[str, Any]]:
    product_by_slug = {product["slug"]: product for product in products}
    product_by_id = {product["id"]: product for product in products}
    product_items = [{"name": p["name"], "url": f"/rentals/{p['slug']}"} for p in products]
    package_items = [{"name": p["name"], "url": "/packages"} for p in packages]
    all_faqs = flatten_faqs(faqs)

    routes: dict[str, dict[str, Any]] = {
        "/": {
            "title": "Bouncy Castle & Inflatable Rentals Bridgewater NS | Nova Kingdom Rentals",
            "description": "Bouncy castle rentals near you — Bridgewater, the South Shore, and across Nova Scotia and Atlantic Canada. Water slides, foam parties, 360 Video Booth, tents, and packages. Setup & takedown by our team.",
            "image": GENERAL_IMAGE,
            "schema": [
                website_schema(site_info),
                organization_schema(site_info),
                business_schema(site_info, homepage=True),
                item_list_schema("Nova Kingdom Rentals main rentals", "/", product_items),
                howto_schema(),
                faq_schema(all_faqs),
                breadcrumb_schema("/", "Home"),
            ],
            "fallback": wrap_fallback(
                FIXED_H1["/"],
                render_homepage_fallback(site_info, products, packages, faqs, homepage),
            ),
        },
        "/rentals": {
            "title": "Inflatable Rentals & Bouncy Castles | Nova Kingdom Rentals NS",
            "description": "Browse bouncy castles, water slides, inflatable games, and add-ons from Nova Kingdom Rentals. Setup & takedown by our team. Available from Bridgewater across the South Shore, Nova Scotia and Atlantic Canada.",
            "image": RENTALS_IMAGE,
            "schema": [
                item_list_schema("Nova Kingdom Rentals inflatable rentals", "/rentals", product_items),
                breadcrumb_schema("/rentals", "Inflatable Rentals"),
            ],
            "fallback": wrap_fallback(
                FIXED_H1["/rentals"],
                render_rentals_fallback(products, "Browse our full lineup of inflatable rentals available across the South Shore, Nova Scotia and Atlantic Canada. Our team handles setup and takedown. Setup and takedown fees: 72 ft Obstacle Course $150, Meltdown Challenge $150, Crown Play Palace $125, Crown Rush 42 $125, Crown Safari $100, Nova Surf Slide $100, Nova Reef Runner $100; Crown Pirate Adventure, Crown Island Combo, Crown Island Combo with Pool, Crown Cascade, Crown Quest, Crown Climber, Crown Dino Combo, Crown Ice Palace Combo, Crown Dash and the Inflatable Foam Pit $75 each; Crown Axe Challenge, Crown Kick Darts and Nova Hoops Challenge $35 each. Booking more than one item? The highest fee is charged in full and each extra item is $25 less. Travel quoted separately."),
            ),
        },
        "/packages": {
            "title": "Party Rental Packages from $824 | Nova Kingdom Rentals NS",
            "description": "Inflatable rental packages for birthdays, schools, and community events in Nova Scotia. Water slides, interactive games, and lawn games bundled. Packages from $824.",
            "image": GENERAL_IMAGE,
            "schema": [
                item_list_schema("Nova Kingdom Rentals party rental packages", "/packages", package_items),
                breadcrumb_schema("/packages", "Party Rental Packages"),
            ],
            "fallback": wrap_fallback(
                FIXED_H1["/packages"],
                render_packages_fallback(packages, "Bundle and save with a Nova Kingdom Rentals party package. Packages combine inflatables, lawn games, and extras for birthdays, schools, and community events. Packages from $824. Private parties up to 4 hours; events up to 3 hours. Setup and takedown priced per package. Delivery extra."),
            ),
        },
        "/lawn-games": {
            "title": "Lawn Game Rentals Bridgewater NS | 12 Games | Nova Kingdom Rentals",
            "description": "12 lawn games for rent across Nova Scotia and Atlantic Canada. Cornhole, Giant Connect 4, Giant Jenga, Ladder Toss, and more. Packages from $175. Bridgewater-based, South Shore and NS.",
            "image": LAWN_IMAGE,
            "schema": [breadcrumb_schema("/lawn-games", "Lawn Game Rentals")],
            "fallback": wrap_fallback(
                FIXED_H1["/lawn-games"],
                render_lawn_games_fallback(lawn_games, "Nova Kingdom Rentals offers 12 lawn games available for rent across the South Shore, Nova Scotia and Atlantic Canada. Games can be rented in packages of 5, 10, or all 12 — or added on to an inflatable rental."),
            ),
        },
        "/tables-and-chairs": {
            "title": "Table and Chair Rentals Bridgewater NS | Nova Kingdom Rentals",
            "description": "Table and chair rentals available as add-ons with inflatable rentals, foam parties, 360 Video Booth, lawn games, and party packages. Standalone rentals available by quote. Bridgewater, Nova Scotia.",
            "image": GENERAL_IMAGE,
            "schema": [breadcrumb_schema("/tables-and-chairs", "Table and Chair Rentals")],
            "fallback": wrap_fallback(
                FIXED_H1["/tables-and-chairs"],
                render_tables_chairs_fallback(tables_chairs, "Nova Kingdom Rentals offers tables and chairs as add-ons with inflatable rentals, foam parties, 360 Video Booth bookings, lawn games, and party packages. Standalone table and chair rentals are available by quote."),
            ),
        },
        "/about": {
            "title": "About Nova Kingdom Rentals | Bridgewater Inflatable Rentals NS",
            "description": "Nova Kingdom Rentals is a fully insured Bridgewater-based inflatable and party rental company. Serving families, schools, and community events across Nova Scotia and Atlantic Canada.",
            "image": RENTALS_IMAGE,
            "schema": [organization_schema(site_info), breadcrumb_schema("/about", "About Nova Kingdom Rentals")],
            "fallback": wrap_fallback(FIXED_H1["/about"], render_about_fallback(site_info)),
        },
        "/service-areas": {
            "title": "Service Areas | Inflatable Rentals from Bridgewater NS | Nova Kingdom Rentals",
            "description": "Nova Kingdom Rentals is based in Bridgewater, serving the South Shore, Nova Scotia and Atlantic Canada.",
            "image": RENTALS_IMAGE,
            "schema": [
                business_schema(site_info),
                breadcrumb_schema("/service-areas", "Service Areas"),
            ],
            "fallback": wrap_fallback(FIXED_H1["/service-areas"], render_service_areas_fallback(site_info)),
        },
        "/faq": {
            "title": "Bouncy Castle Rental FAQ | Nova Kingdom Rentals Bridgewater NS",
            "description": "Answers to your questions about booking, delivery, setup, weather, supervision, and safety for inflatable and bouncy castle rentals from Nova Kingdom Rentals.",
            "image": GENERAL_IMAGE,
            "schema": [breadcrumb_schema("/faq", "FAQ"), faq_schema(all_faqs)],
            "fallback": wrap_fallback(FIXED_H1["/faq"], render_faq_page_fallback(faqs)),
        },
        "/contact": {
            "title": "Check Availability | Nova Kingdom Rentals Bridgewater NS",
            "description": "Send your event date and details to request availability for inflatable rentals and party packages from Nova Kingdom Rentals in Bridgewater, Nova Scotia.",
            "image": RENTALS_IMAGE,
            "schema": [breadcrumb_schema("/contact", "Contact"), business_schema(site_info)],
            "fallback": wrap_fallback(FIXED_H1["/contact"], render_contact_fallback(site_info)),
        },
    }

    for product in products:
        path = f"/rentals/{product['slug']}"
        routes[path] = {
            "title": product.get("metaTitle") or f"{product['name']} | Nova Kingdom Rentals",
            "description": product.get("metaDescription") or product.get("shortDescription") or product.get("fullDescription") or f"{product['name']} rental from Nova Kingdom Rentals.",
            "image": product["image"],
            "schema": [breadcrumb_schema(path, product["name"]), product_schema(product)],
            "fallback": wrap_fallback(product["name"], render_product_fallback(product)),
        }
        # Coming Soon products stay indexable so they can rank before launch.

    for page in seo_pages:
        path = f"/{page['slug']}"
        first_product = None
        for product_id in page.get("featuredProductIds", []):
            first_product = product_by_id.get(product_id) or product_by_slug.get(product_id)
            if first_product:
                break
        schema = [breadcrumb_schema(path, page["h1"])]
        # Add service schema for location/event pages
        is_article = page.get("regionType") == "guide" and page.get("dateModified")
        if not is_article:
            schema.append(service_schema(page, site_info))
        page_faq = faq_schema(page.get("faq", []))
        if page_faq:
            schema.append(page_faq)
        default_image = BOOTH_IMAGE if page["slug"] in BOOTH_SLUGS else RENTALS_IMAGE
        gallery_image = next((img["src"] for img in page.get("images", []) if img.get("src")), None)
        if is_article:
            schema.append(article_schema(page, (first_product.get("image") if first_product else None) or gallery_image or default_image))
        route_entry: dict[str, Any] = {
            "title": page["metaTitle"],
            "description": page["metaDescription"],
            "image": (first_product.get("image") if first_product else None) or gallery_image or default_image,
            "schema": schema,
            "fallback": wrap_fallback(page["h1"], render_seo_page_fallback(page, product_by_id, product_by_slug)),
        }
        if page.get("robots"):
            route_entry["robots"] = page["robots"]
        routes[path] = route_entry

    return routes


def render_head(meta: dict[str, Any], path: str) -> str:
    canonical = route_url(path)
    image = absolute_url(meta["image"])
    title = meta["title"]
    description = meta["description"]
    schema_items = [item for item in meta.get("schema", []) if item]
    schema = {"@context": "https://schema.org", "@graph": schema_items}
    robots_tag = ""
    if meta.get("robots"):
        robots_tag = f'\n    <meta name="robots" content="{h(meta["robots"])}" />'
    return f'''{GENERATED_MARKER}{robots_tag}
    <meta name="description" content="{h(description)}" />
    <meta property="og:title" content="{h(title)}" />
    <meta property="og:description" content="{h(description)}" />
    <meta property="og:image" content="{h(image)}" />
    <meta property="og:url" content="{h(canonical)}" />
    <meta property="og:type" content="website" />
    <meta name="twitter:card" content="summary_large_image" />
    <meta name="twitter:title" content="{h(title)}" />
    <meta name="twitter:description" content="{h(description)}" />
    <meta name="twitter:image" content="{h(image)}" />
    <link rel="canonical" href="{h(canonical)}" />
    <link rel="alternate" type="text/plain" title="LLMs.txt" href="/llms.txt" />
    <title>{h(title)}</title>
    <script type="application/ld+json">
      {json.dumps(schema, ensure_ascii=False, indent=6)}
    </script>'''


def split_template(template: str) -> tuple[str, str]:
    if GENERATED_MARKER in template:
        head_start = template.index(GENERATED_MARKER)
    else:
        head_start = template.index('    <meta\n      name="description"')
    assets_start = template.index('    <script type="module" crossorigin src="/assets/index-')
    suffix = template[assets_start:]
    # Normalize root div in case a previous run already injected fallback content.
    suffix = re.sub(
        r'<div id="root">.*?</section>\s*</div>',
        '<div id="root"></div>',
        suffix,
        count=1,
        flags=re.DOTALL,
    )
    return template[:head_start], suffix


def output_path_for_route(path: str) -> Path:
    if path == "/":
        return ROOT / "index.html"
    return ROOT / path.strip("/") / "index.html"


def remove_previous_generated_routes(routes: dict[str, dict[str, Any]]) -> None:
    for route in routes:
        if route == "/":
            continue
        route_dir = ROOT / route.strip("/")
        html_file = route_dir / "index.html"
        if html_file.exists() and GENERATED_MARKER in html_file.read_text(encoding="utf-8"):
            shutil.rmtree(route_dir)


def validate_images(routes: dict[str, dict[str, Any]]) -> None:
    missing = []
    for route, meta in routes.items():
        image = meta["image"]
        if not image.startswith("http") and not (ROOT / image.lstrip("/")).exists():
            missing.append((route, image))
    if missing:
        raise SystemExit(f"Missing OG images: {missing}")


def validate_sitemap_routes(routes: dict[str, dict[str, Any]]) -> None:
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    root = ET.parse(ROOT / "sitemap.xml").getroot()
    missing = []
    for loc in root.findall("s:url/s:loc", ns):
        path = loc.text.replace(BASE_URL, "") or "/"
        if path == "/llms.txt":
            continue
        # Hand-built standalone pages (not app routes) carry their own metadata.
        if path.startswith(("/future-add-ons", "/future-attractions-")) or path == "/privacy-policy":
            continue
        if path not in routes:
            missing.append(path)
    if missing:
        raise SystemExit(f"Sitemap routes missing metadata: {missing}")


ROOT_DIV_EMPTY = '<div id="root"></div>'


def write_seo_route_data(pages: list[dict[str, Any]]) -> None:
    output = ROOT / "data" / "seo"
    output.mkdir(parents=True, exist_ok=True)
    expected = set()
    for page in pages:
        slug = page["slug"]
        if not re.fullmatch(r"[a-z0-9-]+", slug) or slug in expected:
            raise SystemExit(f"Invalid or duplicate SEO page slug: {slug}")
        expected.add(slug)
        payload = json.dumps(page, separators=(",", ":"), ensure_ascii=False)
        (output / f"{slug}.json").write_text(payload + "\n", encoding="utf-8")
    for stale in output.glob("*.json"):
        if stale.stem not in expected:
            stale.unlink()


def main() -> None:
    site_info = load_json("data/siteInfo.json")
    products = load_json("data/products.json")
    build_catalog_offers(products)
    packages = load_json("data/packages.json")
    faqs = load_json("data/faqs.json")
    seo_pages = load_json("data/seoPages.json")
    refresh_auto_tables(seo_pages, products, packages)
    lawn_games = load_json("data/lawnGames.json")
    homepage = load_json("data/homepage.json")
    tables_chairs = load_json("data/tablesAndChairs.json")
    routes = route_metadata(
        site_info=site_info,
        products=products,
        packages=packages,
        faqs=faqs,
        seo_pages=seo_pages,
        lawn_games=lawn_games,
        homepage=homepage,
        tables_chairs=tables_chairs,
    )

    validate_images(routes)
    # sitemap.xml is now generated from the built pages (scripts/seo/build_sitemap.py)
    write_seo_route_data(seo_pages)

    template = (ROOT / "index.html").read_text(encoding="utf-8")
    prefix, suffix = split_template(template)

    remove_previous_generated_routes(routes)

    for path, meta in sorted(routes.items()):
        output_path = output_path_for_route(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        fallback = meta.get("fallback", "")
        body = f"{prefix}{render_head(meta, path)}\n{suffix}"
        if fallback:
            body = body.replace(ROOT_DIV_EMPTY, f'<div id="root">{fallback}</div>', 1)
        output_path.write_text(body, encoding="utf-8")

    print(f"Generated {len(routes)} route HTML files with static SEO metadata.")

    # Sitemap + content fingerprints + deployment marker (lastmod only moves when a
    # page's meaningful content changes). Then block on critical SEO regressions.
    import subprocess
    import sys as _sys
    seo = ROOT / "scripts" / "seo"
    _sys.path.insert(0, str(seo))
    import build_sitemap  # noqa: E402
    import llms_update  # noqa: E402
    llms_update.update()
    r = build_sitemap.build(write=True)
    print(f"Sitemap: {r['urls']} URLs (new {len(r['added'])}, updated {len(r['updated'])}, removed {len(r['removed'])}).")
    if subprocess.run([_sys.executable, str(seo / "validate_site.py"), "--quiet"]).returncode != 0:
        raise SystemExit("Critical SEO problems found (see above). Fix them before committing.")


if __name__ == "__main__":
    main()
