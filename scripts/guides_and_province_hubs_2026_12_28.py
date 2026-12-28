"""Dec 28, 2026 (owner request: improve articles, SEO/AEO, NS + NB + PEI):
 * three province hub pages that link to every town page
 * "rent or buy a bouncy castle" guide for people searching to buy
 * longer, more useful versions of the eight planning guides (page.sections)
Facts come from data/products.json, data/packages.json and existing site policy. Re-runnable."""
import json, pathlib, re, sys
sys.path.insert(0, "scripts")
from price_setup_included import dump_like

UPDATED, ISO = "December 28, 2026", "2026-12-28"
P = {p["slug"]: p for p in json.load(open("data/products.json"))}
K = {p["name"]: p for p in json.load(open("data/packages.json"))}
path = pathlib.Path("data/seoPages.json"); raw = path.read_text(); pages = json.loads(raw)
by = {p["slug"]: p for p in pages}
L = lambda label, href: {"label": label, "href": href}


def ptable(head, rows):  # rows: slug, extra columns...; name + price refresh at every build
    return {"head": head, "auto": "products", "slugs": [r[0] for r in rows],
            "rows": [[P[r[0]]["name"], P[r[0]]["price"], *r[1:]] for r in rows]}


def ktable():
    n = list(K)
    return {"head": ["Package", "Price", "What's included"], "auto": "packages", "names": n,
            "rows": [[x, K[x]["price"], ", ".join(K[x]["included"])] for x in n]}


PRICE_ROWS = [
    ("crown-dino-combo", "Bounce + slide, younger kids"), ("crown-island-combo", "Bounce + slide, dry use"),
    ("crown-island-combo-with-pool", "Bounce + slide + splash pool"), ("crown-pirate-adventure", "Pirate ship bounce + slide"),
    ("crown-safari", "33 ft safari-themed inflatable"), ("crown-rush-42", "42 ft obstacle course + water slide"),
    ("crown-play-palace", "24 ft play palace"), ("crown-axe-challenge", "Inflatable axe game, ages 12+"),
    ("360-video-booth", "2 hours, operator included"), ("kids-foam-party", "Foam party, first hour"),
    ("10x20-pole-tent", "Seating or dining cover"), ("led-dance-floor", "12 × 12 ft, delivery and setup quoted"),
]
INCLUDED = "Inflatable and game prices include setup and takedown by our team. Delivery is quoted by address and HST is extra."
BOOK = ["Send your event date, address, number of guests and the items you like.",
        "We confirm availability, delivery cost and that the space works for the setup.",
        "You get an itemized quote: rental, setup and takedown, delivery and HST.",
        "A 50% non-refundable deposit and a signed rental agreement reserve your date.",
        "The balance is due before delivery. Our team sets up, checks everything and returns to take it down."]


def town_links(suffix):
    out = []
    for s, p in by.items():
        m = re.fullmatch(r"party-rentals-(.+)-" + suffix, s)
        if m and not p.get("robots"):
            t = {"o-leary": "O'Leary", "st-peters-bay": "St. Peters Bay", "st-peters": "St. Peter's", "amherst-sackville-area": "Amherst / Sackville area",
                 "borden-carleton": "Borden-Carleton", "florenceville-bristol": "Florenceville-Bristol", "perth-andover": "Perth-Andover",
                 "head-of-st-margarets-bay": "Head of St. Margarets Bay", "st-george": "St. George", "st-martins": "St. Martins",
                 "lahave": "LaHave", "mcadam": "McAdam", "cap-pele": "Cap-Pelé"}.get(m[1]) or " ".join(w.capitalize() for w in m[1].split("-"))
            out.append(L(t, "/" + s))
    return sorted(out, key=lambda x: x["label"])


def hub(slug, prov, short, suffix, h1, meta_title, meta_desc, intro, area, travel, regions, best, faq, links):
    towns = town_links(suffix)
    return {
        "slug": slug, "regionType": "province", "title": h1, "metaTitle": meta_title, "metaDescription": meta_desc, "h1": h1,
        "intro": intro, "heroText": intro.split(". ")[0] + ".", "serviceAreaText": area, "bestFor": best,
        "featuredProductIds": ["crown-island-combo", "crown-rush-42", "360-video-booth", "kids-foam-party"],
        "updated": UPDATED, "dateModified": ISO,
        "sections": [
            {"heading": f"What party rentals cost in {prov}", "body": [
                "These are our real prices in Canadian dollars. " + INCLUDED],
             "table": ptable(["Rental", "Price", "What it is"], PRICE_ROWS), "links": [L("See all rentals and prices", "/all-rentals")]},
            {"heading": "Packages that make the trip worthwhile", "body": [travel], "table": ktable(), "links": [L("Compare packages", "/packages")]},
            regions,
            {"heading": "How to book", "list": BOOK, "links": [L("Request a quote", "/contact"), L("How delivery is priced", "/how-delivery-charges-work-party-rentals-nova-scotia")]},
        ],
        "faq": faq, "links": links, "cityLinksTitle": f"{short} towns we deliver to", "cityLinks": towns,
        "ctaHeading": f"Request a quote for your {prov} event",
        "ctaText": "Send your event date, address, event type and number of guests. We'll confirm availability, delivery and setup details.",
    }


NEW = [
 hub("party-rentals-nova-scotia", "Nova Scotia", "Nova Scotia", "ns",
     "Party & Bouncy Castle Rentals in Nova Scotia", "Party Rentals Nova Scotia | Bouncy Castles & More",
     "Bouncy castles from $424 with setup included, water slides, foam parties, tents, tables and photo booths, delivered across Nova Scotia from Bridgewater.",
     "Nova Kingdom Rentals rents bouncy castles, obstacle courses, water slides, foam parties, photo booths, tents, tables, chairs and lawn games across Nova Scotia. Most bouncy castle combos are $424 including setup and takedown. We are based in Bridgewater, fully insured, and deliver from Yarmouth to Cape Breton, with delivery quoted by address.",
     "Based in Bridgewater on the South Shore. We deliver across Nova Scotia, including Halifax, the Annapolis Valley, Truro, the North Shore and Cape Breton.",
     "Booking two or three items together means one delivery instead of several, and each extra item takes $25 off its setup. For anything beyond the South Shore, a package is usually the better value.",
     {"heading": "Where we deliver in Nova Scotia", "list": [
        "South Shore: Bridgewater, Lunenburg, Mahone Bay, Chester, Liverpool and Shelburne. Closest to our base, so delivery costs least here.",
        "Halifax area: Halifax, Dartmouth, Bedford, Sackville, Cole Harbour and Fall River.",
        "Annapolis Valley and western Nova Scotia: Windsor, Wolfville, Kentville, Middleton, Digby and Yarmouth.",
        "Central and northern Nova Scotia: Truro, Amherst, New Glasgow, Pictou and Antigonish.",
        "Cape Breton: Port Hawkesbury, Baddeck, Sydney, Glace Bay and Cheticamp."]},
     ["Backyard birthday parties", "School fun days", "Community festivals", "Weddings", "Corporate events", "Church and club events"],
     [{"question": "How much does it cost to rent a bouncy castle in Nova Scotia?", "answer": "Most Nova Kingdom Rentals bouncy castle combos are $424 including setup and takedown. Larger units run up to $848. Delivery is quoted by address and HST is extra."},
      {"question": "Who delivers bouncy castles across Nova Scotia?", "answer": "Nova Kingdom Rentals, based in Bridgewater, delivers bouncy castles and party rentals across Nova Scotia, including Halifax, the South Shore, the Annapolis Valley, Truro and Cape Breton. Delivery is quoted by address."},
      {"question": "Is setup included?", "answer": "Yes. Setup and takedown by our team is included in the price of every inflatable and inflatable game. Tents have an optional setup fee, and tables and chairs are quoted with delivery."},
      {"question": "What happens if the weather is bad?", "answer": "Inflatables can't be used in rain, lightning or winds above 38 km/h. Eligible weather interruptions can be moved to a future date or kept as a booking credit for up to 12 months."},
      {"question": "How early should I book?", "answer": "As early as you can. Summer weekends, school fun days and graduation season fill up first. A 50% non-refundable deposit and a signed rental agreement reserve your date."}],
     [L("Bouncy castles", "/bouncy-castle-rentals"), L("Water slides", "/water-slide-rentals"), L("Obstacle courses", "/obstacle-course-rentals"),
      L("Tents", "/tent-rentals"), L("Tables and chairs", "/table-and-chair-rentals"), L("Foam parties", "/foam-party-rentals"),
      L("Photo booths", "/photo-booth-rentals"), L("Lawn games", "/lawn-game-rentals"),
      L("Party rentals in New Brunswick", "/party-rentals-new-brunswick"), L("Party rentals in PEI", "/party-rentals-pei")]),
 hub("party-rentals-new-brunswick", "New Brunswick", "New Brunswick", "nb",
     "Party & Bouncy Castle Rentals in New Brunswick", "Party Rentals New Brunswick | Bouncy Castles & More",
     "Bouncy castles, obstacle courses, water slides, foam parties and photo booths for New Brunswick events. Real prices, setup included, delivery quoted by address.",
     "Nova Kingdom Rentals brings bouncy castles, obstacle courses, water slides, foam parties, photo booths and party packages to events across New Brunswick. Prices are the same as in Nova Scotia: most combos are $424 including setup and takedown, and packages start at $973. We travel from Bridgewater, Nova Scotia, so delivery is quoted separately and confirmed before you book.",
     "Based in Bridgewater, Nova Scotia. New Brunswick bookings of all sizes are welcome. Travel cost is quoted by address and confirmed before anything is final.",
     "On a New Brunswick booking, travel is often the biggest part of the quote after the rentals themselves. One trip carrying several items spreads that cost out, so packages, school fun days and community events usually get the best value. Neighbours, schools or clubs planning events on the same weekend can ask us about both dates.",
     {"heading": "Where we deliver in New Brunswick", "list": [
        "Southeast: Moncton, Dieppe, Riverview, Shediac, Sackville and Memramcook. Closest to the Nova Scotia border.",
        "Saint John and the Fundy coast: Saint John, Rothesay, Quispamsis, Hampton, Sussex, Saint Andrews and St. George.",
        "Fredericton and the river valley: Fredericton, Oromocto, New Maryland, Woodstock, Hartland and Grand Falls.",
        "Miramichi and the Acadian Peninsula: Miramichi, Neguac, Tracadie, Shippagan and Lameque.",
        "Northern New Brunswick: Bathurst, Campbellton, Dalhousie and Edmundston."]},
     ["School fun days", "Community festivals", "Municipal events", "Corporate family days", "Birthdays", "Weddings"],
     [{"question": "Do you deliver bouncy castles to New Brunswick?", "answer": "Yes. Nova Kingdom Rentals takes New Brunswick bookings of all sizes, including Moncton, Saint John, Fredericton, Miramichi, Bathurst and Edmundston. We travel from Bridgewater, Nova Scotia, and travel cost is quoted by address before you book."},
      {"question": "How much does a bouncy castle rental cost in New Brunswick?", "answer": "Most Nova Kingdom Rentals combos are $424 including setup and takedown, the same as in Nova Scotia. Delivery from Bridgewater and HST are extra and shown on your quote."},
      {"question": "What is the best way to keep the travel cost down?", "answer": "Book several items for one trip. A package or a mix of inflatables, games and a photo booth shares one delivery, and each extra inflatable or game takes $25 off setup."},
      {"question": "Can schools and towns get proof of insurance?", "answer": "Yes. Nova Kingdom Rentals is fully insured and can provide a certificate of insurance on request for schools, municipalities and event organizers."},
      {"question": "How far ahead should New Brunswick events book?", "answer": "As early as you can, especially for June to September weekends, because we plan the travel around your date. A 50% non-refundable deposit and a signed rental agreement reserve it."}],
     [L("Party packages", "/packages"), L("360 Video Booth in New Brunswick", "/360-video-booth-rental-new-brunswick"), L("School event rentals", "/school-event-rentals-atlantic-canada"),
      L("Festival rentals", "/festival-inflatable-rentals-atlantic-canada"), L("LED dance floor", "/rentals/led-dance-floor"),
      L("Party rentals in Nova Scotia", "/party-rentals-nova-scotia"), L("Party rentals in PEI", "/party-rentals-pei")]),
 hub("party-rentals-pei", "Prince Edward Island", "PEI", "pei",
     "Party & Bouncy Castle Rentals in PEI", "Party Rentals PEI | Bouncy Castles, Foam & Booths",
     "Bouncy castles, water slides, foam parties, photo booths and packages for PEI events, from Tignish to Souris. Real prices, setup included, travel quoted.",
     "Nova Kingdom Rentals brings bouncy castles, water slides, obstacle courses, foam parties, photo booths and party packages to events across Prince Edward Island. Most combos are $424 including setup and takedown, and packages start at $973. We travel from Bridgewater, Nova Scotia, so your Island travel cost is quoted by address and confirmed before you book.",
     "Based in Bridgewater, Nova Scotia. Island bookings of all sizes are welcome, from backyard birthdays to festivals. Travel cost is confirmed before anything is final.",
     "Everything for an Island event comes over in one trip, so it pays to plan the whole party at once: an inflatable, a game or two, and tables, chairs or a tent if you need them. A package covers most of that for one price.",
     {"heading": "Where we deliver on PEI", "list": [
        "Charlottetown area: Charlottetown, Stratford and Cornwall.",
        "Summerside and Prince County: Summerside, Borden-Carleton, Wellington, Tyne Valley, O'Leary, Alberton and Tignish.",
        "North Shore: Cavendish, North Rustico, Brackley, Hunter River and St. Peters Bay.",
        "Kings County: Montague, Georgetown, Souris, Murray River and Wood Islands."]},
     ["Summer birthdays", "Cottage and family reunions", "School fun days", "Community festivals", "Weddings", "Church events"],
     [{"question": "Do you deliver bouncy castles to PEI?", "answer": "Yes. Nova Kingdom Rentals takes bookings across Prince Edward Island, including Charlottetown, Summerside, Stratford, Montague, Souris and Tignish. We travel from Bridgewater, Nova Scotia, and the travel cost is quoted by address before you book."},
      {"question": "How much does it cost to rent a bouncy castle on PEI?", "answer": "Most Nova Kingdom Rentals combos are $424 including setup and takedown. Travel to the Island and HST are extra and shown on your quote before you pay a deposit."},
      {"question": "Is it worth booking a package for a PEI event?", "answer": "Usually, yes. Travel is charged once for the whole order, so adding a second inflatable, a game or a photo booth costs much less than booking them separately. Packages start at $973."},
      {"question": "What if the weather turns on the day?", "answer": "Inflatables can't be used in rain, lightning or winds above 38 km/h. Eligible weather interruptions can move to a future date or stay as a booking credit for up to 12 months."},
      {"question": "How far ahead should Island events book?", "answer": "As early as you can for July and August, because we plan the travel around your date. A 50% non-refundable deposit and a signed rental agreement reserve it."}],
     [L("Party packages", "/packages"), L("360 Video Booth on PEI", "/360-video-booth-rental-pei"), L("Foam parties", "/foam-party-rentals"),
      L("Water slides", "/water-slide-rentals"), L("LED dance floor", "/rentals/led-dance-floor"),
      L("Party rentals in Nova Scotia", "/party-rentals-nova-scotia"), L("Party rentals in New Brunswick", "/party-rentals-new-brunswick")]),
 {"slug": "rent-or-buy-bouncy-castle", "regionType": "guide", "title": "Should You Rent or Buy a Bouncy Castle?",
  "metaTitle": "Buy or Rent a Bouncy Castle? Real Costs in Canada", "h1": "Should You Buy or Rent a Bouncy Castle?",
  "metaDescription": "Thinking of buying a bouncy castle in Nova Scotia, NB or PEI? Compare real purchase and rental costs, how many parties it takes to break even, and what you take on.",
  "intro": "Rent if you need a commercial-size bouncy castle for one or two events a year. Buy a small home bouncer if you have young children who will use it most weeks. A commercial-style inflatable costs thousands of dollars and takes about 7 to 13 rentals to pay for itself, before storage, insurance and repairs.",
  "heroText": "A straight comparison of buying and renting, with real numbers and no sales pitch.",
  "serviceAreaText": "Written by Nova Kingdom Rentals in Bridgewater, Nova Scotia. We are a rental company and don't list inflatables for sale on this website, so we'll tell you when buying makes more sense.",
  "bestFor": ["Parents comparing a home bouncer with a rental", "Schools and churches that run yearly events", "Community groups thinking about buying", "Anyone searching for a bouncy castle for sale"],
  "featuredProductIds": ["crown-dino-combo", "crown-island-combo", "crown-pirate-adventure"],
  "updated": UPDATED, "dateModified": ISO, "datePublished": ISO,
  "sections": [
   {"heading": "Buying or renting: the numbers", "body": [
      "The purchase prices below are Canadian online store listings we looked at in December 2026. Prices change often, so check the store before you decide. The last column divides the purchase price by $424, our price for most bouncy castle combos with setup and takedown included."],
    "table": {"head": ["What you'd buy", "Listed price", "Same money in rentals"], "rows": [
      ["Small home bouncer with blower", "About $380 to $950", "1 to 2 rentals"],
      ["Semi-commercial combo", "About $2,950", "About 7 rentals"],
      ["Commercial water slide with pool", "About $5,400", "About 13 rentals"]]}},
   {"heading": "When buying makes sense", "list": [
      "Your children are young and would use a small bouncer most weeks of the summer.",
      "You have dry storage, and you don't mind setting it up, drying it and packing it away each time.",
      "The weight limits suit your family. One small home bouncer we looked at allows 2 children at a time and 100 lb each.",
      "You run a club or camp that would use a commercial unit many times a year and can insure it."]},
   {"heading": "When renting makes sense", "list": [
      "You have one or two events a year, such as a birthday, school fun day or family reunion.",
      "You want something big enough for a crowd. Our Crown Pirate Adventure is 30 ft long and our Crown Rush 42 is 42 ft long.",
      "You want a different theme each year: dinosaurs, pirates, safari or an ice palace.",
      "You'd rather have a trained crew anchor it, check it and take it away."]},
   {"heading": "Costs people forget when they buy", "body": [
      "The price tag is only the start. Anyone who owns an inflatable also takes on these jobs:"], "list": [
      "Storage: it has to be stored clean and fully dry, or the vinyl can grow mould.",
      "Moving it: each of our commercial bouncy castles weighs over 100 kg.",
      "Anchoring: stakes on grass, or enough weight on pavement, every time.",
      "Weather calls: we stop use above 38 km/h winds, and in any rain or lightning.",
      "Repairs: seams, zippers and blowers wear out.",
      "Insurance: ask your insurer before you let guests use it, and always before charging anyone."]},
   {"heading": "Tents, tables, chairs and speakers: buy or rent?", "body": [
      "The same rule works for the rest of the party. If you'll use it most months, buy it. If it's for one big day, rent it."],
    "table": ptable(["Item", "Our rental price", "Rent when"], [
      ("10x10-pop-up-tent", "You need shade for a day"), ("10x20-pole-tent", "You're covering a seating area once a year"),
      ("party-speaker", "You need music and a microphone for one event"), ("led-dance-floor", "It's a wedding, prom or gala"),
      ("360-video-booth", "You want an operator to run it for you")]),
    "links": [L("Table and chair prices", "/table-and-chair-rentals"), L("All rentals and prices", "/all-rentals")]},
   {"heading": "What renting from us includes", "body": [
      "A $424 combo includes setup and takedown by our team. Delivery is quoted by address across Nova Scotia, New Brunswick and PEI, and HST is extra. Private parties run up to 4 hours."],
    "links": [L("Bouncy castle rental prices", "/bouncy-castle-rental-cost-nova-scotia"), L("Browse bouncy castles", "/bouncy-castle-rentals"), L("Request a quote", "/contact")]}],
  "faq": [
   {"question": "Is it cheaper to buy or rent a bouncy castle?", "answer": "For one or two parties a year, renting is cheaper than buying a commercial-size unit. At $424 per rental with setup included, a $2,950 semi-commercial combo equals about 7 rentals. A small home bouncer can cost less than one rental, but it holds far fewer children."},
   {"question": "How much does a bouncy castle cost to buy in Canada?", "answer": "In December 2026 we saw small home bouncers listed online from about $380 to $950, semi-commercial combos at about $2,950, and commercial water slides at about $5,400. Prices change often, so check current listings."},
   {"question": "Does Nova Kingdom Rentals sell bouncy castles?", "answer": "We are a rental company and don't list inflatables for sale on our website. We rent bouncy castles, water slides, obstacle courses and games across Nova Scotia, New Brunswick and PEI."},
   {"question": "Can I use a home bouncy castle for a school or community event?", "answer": "Check the label first. Home bouncers usually have low limits on weight and number of children, and may be sold for home use only. Schools and venues often ask for proof of insurance, which a rental company can provide."},
   {"question": "Do I need insurance if I buy a bouncy castle?", "answer": "Ask your insurance provider before guests use it. Home policies differ, and renting it out or charging admission normally needs separate coverage. Nova Kingdom Rentals is fully insured for its rentals."}],
  "links": [L("Bouncy castle rental prices", "/bouncy-castle-rental-cost-nova-scotia"), L("How much space you need", "/bouncy-castle-space-guide"), L("Party packages", "/packages")],
  "ctaHeading": "Decided to rent?", "ctaText": "Send your date, address and number of guests. We'll reply with availability and an itemized quote."},
]

SECT = {
 "birthday-party-inflatable-guide": [
  {"heading": "Which inflatable suits which age?", "body": ["Pick by the age of most of your guests, not only the birthday child."],
   "table": ptable(["Rental", "Price", "Good for"], [("crown-dino-combo", "Younger kids who love dinosaurs"), ("crown-climber", "Younger kids and smaller climbers"),
     ("crown-island-combo", "Family parties, dry use"), ("crown-island-combo-with-pool", "Hot summer birthdays"), ("crown-pirate-adventure", "Mixed ages, 6 to 8 kids at a time"),
     ("crown-kick-darts", "Sporty kids and teens"), ("crown-axe-challenge", "Ages 12 and up"), ("crown-rush-42", "Teens and big groups")])},
  {"heading": "What a backyard birthday can cost", "body": ["Here is a real example for 15 guests: a Crown Dino Combo ($424), two 6 ft tables (from $8 each) and 15 chairs ($3 each) comes to $485. Delivery and HST are added on your quote.",
     "If you want two inflatables and a game, the Family Kingdom package at $973 is worth comparing."], "links": [L("Compare packages", "/packages"), L("Table and chair prices", "/table-and-chair-rentals")]},
  {"heading": "Birthday planning checklist", "list": ["Measure the flat space, and look up for branches and wires.", "Find a standard outlet close to the setup spot. The blower stays plugged in the whole time.",
     "For water units, have a hose that reaches. Water goes off at least one hour before pickup.", "Choose one adult, 19 or older, to supervise the inflatable at all times.",
     "Keep food, drinks, shoes and Silly String off the inflatable. Silly String damage costs $500 per unit.", "Private parties run up to 4 hours, so plan cake and presents around that."]}],
 "bouncy-castle-space-guide": [
  {"heading": "Space needed for each inflatable", "body": ["The clear area below is the unit size plus about 2.5 ft on every side. If your yard is close to these numbers, send us a photo and we'll confirm before you book."],
   "table": ptable(["Rental", "Price", "Unit size (L × W × H)", "Clear area to plan for"], [
     ("crown-dino-combo", "13 × 13 × 10 ft", "18 × 18 ft"), ("crown-dash", "13 × 15 × 10 ft", "18 × 20 ft"), ("crown-climber", "16.4 × 13.1 × 13.1 ft", "21 × 18 ft"),
     ("crown-ice-palace-combo", "20 × 17 × 18 ft", "25 × 22 ft"), ("crown-island-combo", "26 × 14 × 14.5 ft", "31 × 19 ft"), ("crown-play-palace", "24 × 10 × 10 ft", "29 × 15 ft"),
     ("crown-pirate-adventure", "30 × 13 × 16 ft", "35 × 18 ft"), ("crown-safari", "33 × 12 × 14 ft", "38 × 17 ft"), ("crown-rush-42", "42 × 8.2 × 12 ft", "47 × 13 ft"),
     ("72-ft-obstacle-course", "72 × 10 × 18 ft", "77 × 15 ft")])},
  {"heading": "How to measure your yard in five minutes", "list": ["Measure the flattest part of the yard, length and width.", "Look straight up. Branches, power lines and eaves all count.",
     "Check the path from the driveway. Our bouncy castles weigh over 100 kg each, so gates, stairs and steep slopes matter.", "Note where the nearest outlet is, and the hose if you want a water unit.",
     "Mark anything buried, such as septic lines, irrigation or invisible fences, because stakes go into the ground."]},
  {"heading": "Small yard or indoor venue?", "body": ["The Crown Dino Combo and Crown Dash take the least room. For a school gym or community hall, measure the ceiling height first, then tell us the floor type so we can plan the anchoring."],
   "links": [L("See all bouncy castles", "/bouncy-castle-rentals"), L("Send your measurements", "/contact")]}],
 "wet-vs-dry-inflatable-guide": [
  {"heading": "Our wet and dry inflatables", "table": ptable(["Rental", "Price", "Wet or dry"], [
     ("crown-island-combo-with-pool", "Wet, with splash pool"), ("crown-cascade", "Wet"), ("crown-rush-42", "Wet"), ("nova-surf-slide", "Wet or dry"),
     ("crown-island-combo", "Dry"), ("crown-dino-combo", "Dry"), ("crown-ice-palace-combo", "Dry"), ("crown-pirate-adventure", "Dry"), ("crown-quest", "Dry"), ("crown-safari", "Dry")]),
   "links": [L("Water slide rentals", "/water-slide-rentals")]},
  {"heading": "Choose wet if", "list": ["It's a hot July or August day and guests can bring swimsuits and towels.", "You have a hose that reaches, and grass that can take the water.", "There's a safe place for the water to drain, away from the house and any cords."]},
  {"heading": "Choose dry if", "list": ["Your date is in spring or fall, or the evening will be cool.", "The event is indoors, on pavement, or at a venue with no water.", "Guests are in school clothes or dressed up.", "You have toddlers and older kids together and want simpler supervision."]},
  {"heading": "Weather rules are the same for both", "body": ["Wet units are made for hose water, not for storms. No inflatable can be used in rain, lightning or winds above 38 km/h. Turn the water off at least one hour before pickup."]}],
 "how-to-book-inflatable-rental": [
  {"heading": "Booking in five steps", "list": BOOK, "links": [L("Start a booking request", "/contact")]},
  {"heading": "What's in the price, and what's extra", "table": {"head": ["Item", "How it's charged"], "rows": [
     ["Inflatable or game", "Fixed price, setup and takedown included"], ["Extra inflatable or game", "$25 off setup for each one after the first"], ["Delivery", "Quoted by your address"],
     ["HST", "Added to the total"], ["Event attendant, if needed", "$45 per hour each"], ["Generator, if there's no power", "$150, first tank of gas included"]]},
   "links": [L("How delivery is priced", "/how-delivery-charges-work-party-rentals-nova-scotia"), L("Why there's a setup fee", "/why-party-rental-companies-charge-setup-and-takedown-fees")]},
  {"heading": "Before we arrive", "list": ["Clear the area of toys, furniture and pet waste, and cut the grass a day or two before.", "Leave a clear path from the driveway.", "Keep an outlet free for each blower.",
     "Have an adult, 19 or older, there to take over supervision."]},
  {"heading": "If the weather changes your plans", "body": ["We don't run inflatables in rain, lightning or winds above 38 km/h. Payments are non-refundable, but an eligible weather interruption can move to a future date or stay as a credit for up to 12 months."]}],
 "school-event-inflatable-guide": [
  {"heading": "A simple way to plan rotations", "body": ["Count turns, not inflatables. If a unit takes 8 kids at a time and each turn lasts 5 minutes, it handles about 96 turns an hour. Three stations running together keep lines short and let classes rotate.",
     "Mix the types: one bounce or slide unit, one obstacle course, and one skill game such as Kick Darts."]},
  {"heading": "Good picks for schools", "table": ptable(["Rental", "Price", "Why schools like it"], [("crown-quest", "Kids run through one after another, so lines move"), ("crown-pirate-adventure", "6 to 8 kids at a time"),
     ("crown-safari", "Big, colourful centrepiece"), ("crown-kick-darts", "Works for every grade"), ("crown-axe-challenge", "For students 12 and up"), ("kids-foam-party", "End-of-year outdoor fun")]),
   "links": [L("School event rentals", "/school-event-rentals-atlantic-canada")]},
  {"heading": "What to have ready for your quote", "list": ["Date, rain date, and start and finish times. School events run up to 3 hours.", "Number of students and grades.", "Field, pavement or gym, and where the outlets are.",
     "Who will supervise each inflatable. Attendants can be added at $45 per hour each.", "Whether your school board needs a certificate of insurance. We provide one on request."]}],
 "community-event-inflatable-guide": [
  {"heading": "Something for every age", "table": ptable(["Rental", "Price", "Who it's for"], [("crown-dino-combo", "Younger kids"), ("crown-safari", "Families, and a colourful centrepiece"), ("crown-quest", "Older kids and teens"),
     ("crown-kick-darts", "Teens and adults"), ("360-video-booth", "Everyone, and great for sharing online"), ("generator", "Parks and fields without power")])},
  {"heading": "One order, one delivery", "body": ["Along with inflatables we rent tents, tables, chairs, lawn games, speakers with a microphone, and a red carpet set. Putting them on one order means one delivery and one contact on the day."],
   "links": [L("Event Essentials", "/tables-and-chairs"), L("Lawn games", "/lawn-game-rentals"), L("Packages", "/packages")]},
  {"heading": "Organizer checklist", "list": ["Check whether your town or park needs a permit.", "Ask the venue if it wants a certificate of insurance. We provide one on request.", "Plan about one outlet per inflatable, or add a generator.",
     "Assign an adult, 19 or older, to every inflatable.", "Name one person who can stop the inflatables if wind goes above 38 km/h or rain starts.", "Community events run up to 3 hours. Ask us if you need longer."]}],
 "festival-inflatable-planning-guide": [
  {"heading": "Attractions that draw a crowd", "table": ptable(["Rental", "Price", "Why it works at a festival"], [("72-ft-obstacle-course", "72 ft long, visible across the grounds"), ("crown-rush-42", "42 ft course and water slide"),
     ("crown-play-palace", "24 ft play palace"), ("meltdown-challenge", "Up to 6 players, fun to watch"), ("crown-axe-challenge", "Quick turns for ages 12 and up"), ("360-video-booth", "Guests share the clips")])},
  {"heading": "Plan the site early", "list": ["Give each unit its own flat space, plus room for a line. Our space guide lists every size.", "Keep inflatables away from vehicle routes, power lines and stage cables.",
     "Decide on power. A generator is $150 and includes the first tank of gas.", "For water units, you need a water supply and somewhere for it to drain.", "Arrange truck access before the public arrives and after they leave."],
   "links": [L("Space guide", "/bouncy-castle-space-guide"), L("Generator rental", "/rentals/generator")]},
  {"heading": "Staffing, wind and multi-day events", "body": ["Every inflatable needs a supervising adult, 19 or older. Attendants can be added at $45 per hour each. Use stops above 38 km/h winds and in rain or lightning, so check the wind through the day.",
     "Standard event rentals run up to 3 hours. Longer days and multi-day festivals are quoted separately, so send your full schedule with your request."]}],
 "360-video-booth-event-ideas": [
  {"heading": "Ideas by event", "list": ["Weddings: open the booth after dinner, and invite each table up in turn.", "Proms and graduations: put it beside a red carpet entrance so everyone gets a clip dressed up.",
     "Birthdays: set a theme, such as sunglasses, hats or confetti colours.", "Company parties: add your logo to the video overlay.", "Fundraisers: offer clips as a thank-you to donors.", "Festivals: place it under cover near the main entrance."]},
  {"heading": "What pairs well with it", "table": ptable(["Rental", "Price", "How to use it"], [("360-video-booth", "The booth, with an operator"), ("red-carpet-stanchion-set", "A walk-up entrance to the booth"),
     ("led-dance-floor", "Dance floor beside the booth"), ("party-speaker", "Music at the booth"), ("mirror-photo-booth", "Printed photos as a keepsake")])},
  {"heading": "What the space needs", "list": ["A flat, level, dry spot with room for guests to wait.", "A standard household outlet nearby.", "Cover from rain and wind if you're outdoors. Indoors is best."],
   "links": [L("360 Video Booth details", "/rentals/360-video-booth"), L("Photo booths", "/photo-booth-rentals")]}],
}
FAQ_FIX = {  # question -> corrected answer (old text was out of date or unsafe)
 "What is the best inflatable for a younger kids birthday party?": "The Crown Dino Combo ($424) is our top pick for younger kids. It has a dinosaur theme, a bounce area and a slide. The Crown Island Combo ($424) is also a good choice, and the version with a splash pool is $474 for hot days.",
 "What is the best inflatable for older kids and teen birthdays?": "Teens like a challenge. The Crown Axe Challenge ($248, ages 12 and up) and Crown Kick Darts ($248) work well, and the Crown Rush 42 ($624) is a 42 ft obstacle course with a water slide for a bigger party.",
 "What is the overhead clearance required?": "It depends on the unit. The Crown Dino Combo is about 10 ft tall, most units are 10 to 15 ft, the Crown Pirate Adventure is 16 ft and the Crown Ice Palace Combo is 18 ft. Allow about 2 ft more than the unit's height, and stay well away from power lines and branches.",
 "Can dry inflatables be used in hot weather?": "Yes. Dry inflatables are popular in warm weather, including the Crown Dino Combo, Crown Quest and Crown Climber. Like all inflatables, they can't be used in rain, lightning or winds above 38 km/h.",
 "What is the difference between a wet and dry inflatable?": "Wet inflatables run with water from a hose and include water slides and splash pools. Dry inflatables are used without water and include bouncy castles, obstacle courses and games. Our wet units are the Crown Island Combo with Pool, Crown Cascade and Crown Rush 42.",
 "Which wet inflatable is best for young kids?": "The Crown Island Combo with Pool ($474) is our pick for younger kids. It has a bounce area, a slide and a splash pool. The Crown Cascade and Crown Rush 42 suit older kids and teens better.",
 "What is the deposit and cancellation policy?": "A 50% non-refundable deposit and a signed rental agreement reserve your date, and the balance is due before delivery. Payments are non-refundable. Eligible weather interruptions can move to a future date or stay as a booking credit for up to 12 months.",
}
for slug, secs in SECT.items():
    p = by[slug]; p["sections"] = secs; p["updated"] = UPDATED; p["dateModified"] = ISO
    for q in p["faq"]:
        if q["question"] in FAQ_FIX: q["answer"] = FAQ_FIX[q["question"]]
for n in NEW:
    if n["slug"] in by: pages[next(i for i, x in enumerate(pages) if x["slug"] == n["slug"])] = n
    else: pages.append(n)
path.write_text(dump_like(raw, pages))
print(len(pages), "pages;", {n["slug"]: len(n.get("cityLinks", [])) for n in NEW})
