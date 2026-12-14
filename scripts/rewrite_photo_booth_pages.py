#!/usr/bin/env python3
"""Make the photo-booth-rental-<town> pages about photo booths (Mirror Photo Booth first)
instead of near-copies of the 360-video-booth-rental-<town> pages (keyword cannibalisation).

Keeps each page's town-specific content (local sentence, nearby-communities FAQ, booking FAQ,
city links, related links). Uses only facts from data/products.json. Idempotent.

Usage: python3 scripts/rewrite_photo_booth_pages.py && python3 scripts/generate_static_route_html.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEO = ROOT / "data" / "seoPages.json"
PROV = {"ns": ("NS", "Nova Scotia"), "nb": ("NB", "New Brunswick"), "pei": ("PEI", "PEI"), "pe": ("PEI", "PEI")}
VIDEO_WORDS = re.compile(r"360|video|camera|platform|rotating", re.I)
# generic 360-page boilerplate that must not be re-attributed to the Mirror Photo Booth
BOILERPLATE = re.compile(r"standalone|add-on|setup|takedown|operator|staffing|availability confirmed|request a quote|"
                         r"^(Great|Perfect|Ideal|Popular) for", re.I)


def town_of(page: dict) -> str:
    h1 = page.get("h1", "")
    name = h1.split(" in ", 1)[1] if " in " in h1 else page["slug"]
    return re.sub(r"\s+(NS|NB|PEI|PE)$", "", name).strip()


def local_sentences(intro: str, town: str) -> str:
    """Only real local facts: sentences that name the town and say nothing about the 360 booth."""
    keep = []
    for s in re.split(r"(?<=[.!?])\s+", intro.strip()):
        if (s and town in s and not VIDEO_WORDS.search(s) and not BOILERPLATE.search(s)
                and not s.startswith("Nova Kingdom Rentals provides")):
            keep.append(s)
    return " ".join(keep)


def rewrite(page: dict) -> dict:
    m = re.search(r"-(ns|nb|pei|pe)$", page["slug"])
    abbr, prov = PROV[m.group(1)] if m else ("", "Atlantic Canada")
    town = town_of(page)
    where = f"{town}, {prov}" if prov != town else town
    local = local_sentences(page.get("intro", ""), town)
    page["title"] = page["h1"] = f"Photo Booth Rental in {town} {abbr}".strip()
    page["metaTitle"] = f"Photo Booth Rental {town} {abbr} | Mirror Photo Booth | Nova Kingdom Rentals".replace("  ", " ")
    page["metaDescription"] = (f"Mirror photo booth rental in {where}: Digital $500 or Printed $600 for 2 hours, "
                               f"attendant, props and backdrop included. 360 video booth also available.")
    page["heroText"] = (f"Nova Kingdom Rentals provides Mirror Photo Booth rentals for weddings, birthdays, graduations, "
                        f"corporate events, and community celebrations in {where}.")
    page["intro"] = " ".join(x for x in [
        page["heroText"],
        "Guests tap the full-length interactive mirror, follow the fun on-screen prompts, pose, and get their photos — "
        "as a digital gallery with instant sharing, or as unlimited on-site prints. An attendant, props, and a backdrop are included.",
        local,
        "Want video instead? Our 360 Video Booth is also available for your event.",
    ] if x)
    page["featuredProductIds"] = ["mirror-photo-booth", "360-video-booth"]
    keep_faq = [f for f in page.get("faq", []) if re.search(r"communities|how far ahead", f.get("question", ""), re.I)]
    page["faq"] = [
        {"question": f"Do you offer photo booth rental in {town}?",
         "answer": f"Yes. Nova Kingdom Rentals provides Mirror Photo Booth and 360 Video Booth rentals in {where}. "
                   "Delivery is quoted based on your event address. Contact us to confirm availability."},
        {"question": "How much does the Mirror Photo Booth cost?",
         "answer": "Digital: $500 for 2 hours, each additional hour $125. Printed: $600 for 2 hours, each additional hour $150, "
                   "with unlimited on-site prints. Prices plus HST. An attendant, props, and a backdrop are included."},
        {"question": "What is the difference between the Mirror Photo Booth and the 360 Video Booth?",
         "answer": "The Mirror Photo Booth takes photos: guests tap the interactive mirror, pose, and get a digital gallery or prints. "
                   "The 360 Video Booth records a slow-motion video as the camera circles guests on a platform. "
                   "360 Video Booth: Standard $450 or Premium $600 for 2 hours, plus HST."},
        {"question": "What does the Mirror Photo Booth need at my venue?",
         "answer": "Indoor setup is preferred. It needs a standard household power outlet and a clear, level setup area. 2-hour minimum."},
    ] + keep_faq
    page["ctaHeading"] = f"Book your photo booth in {town}"
    page["ctaText"] = (f"Send your event date, location in {town}, and details. We'll confirm availability, "
                       "travel cost, and next steps.")
    return page


def main() -> None:
    pages = json.loads(SEO.read_text(encoding="utf-8"))
    n = 0
    for p in pages:
        if p["slug"].startswith("photo-booth-rental-") and re.search(r"-(ns|nb|pei|pe)$", p["slug"]):
            rewrite(p)
            n += 1
    SEO.write_text(json.dumps(pages, ensure_ascii=False, indent=1), encoding="utf-8")  # same format as the file
    print(f"rewrote {n} photo booth town pages")


if __name__ == "__main__":
    main()
