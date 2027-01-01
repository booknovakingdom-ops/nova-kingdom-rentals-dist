// Nova Kingdom Rentals — /all-rentals: every rental and price in one page.
// Built from the same data files as the item pages (products, packages, tables & chairs,
// lawn games) so prices always match. Cards use the site's existing card markup, so the
// quote cart adds its "Add to Quote" buttons and product-details adds the setup fee line.
// Safe pattern: inserts one sibling section after the page hero; never edits React nodes.

const GROUPS = [
  { id: "inflatables", title: "Bounce Houses & Combos", slugs: ["crown-island-combo", "crown-dino-combo", "crown-ice-palace-combo", "crown-island-combo-with-pool", "crown-pirate-adventure", "crown-play-palace"] },
  { id: "obstacle", title: "Obstacle Courses", slugs: ["crown-dash", "crown-quest", "crown-safari", "nova-reef-runner", "crown-rush-42", "72-ft-obstacle-course"] },
  { id: "water", title: "Water Slides", slugs: ["crown-cascade", "nova-surf-slide"] },
  { id: "games", title: "Interactive Games", slugs: ["crown-axe-challenge", "crown-kick-darts", "nova-hoops-challenge", "crown-climber"] },
  { id: "foam", title: "Foam Parties", slugs: ["kids-foam-party", "inflatable-foam-pit"] },
  { id: "booths", title: "Photo & Video Booths", slugs: ["360-video-booth", "mirror-photo-booth", "gold-camera-photo-booth-enclosure"] },
  { id: "dance", title: "LED Dance Floor", slugs: ["led-dance-floor"] },
  { id: "tents", title: "Tents", slugs: ["10x10-pop-up-tent", "10x20-pole-tent"] },
  { id: "tables", title: "Tables & Chairs", slugs: [], essentials: true },
  { id: "lawn", title: "Lawn Games", lawn: true },
  { id: "power", title: "Generator", slugs: ["generator"] },
  { id: "speaker", title: "Party Speakers", slugs: ["party-speaker", "large-party-speaker"] },
  { id: "carpet", title: "Red Carpet & Stanchions", slugs: ["red-carpet-stanchion-set"] },
  { id: "packages", title: "Party Packages", packages: true },
];

const CSS = `
#nk-all{max-width:1180px;margin:0 auto;padding:18px 16px 8px}
#nk-all .nk-all-jump{display:flex;flex-wrap:wrap;gap:8px;justify-content:center;margin:0 0 6px}
#nk-all .nk-all-jump a{display:inline-block;padding:8px 12px;border-radius:999px;border:1px solid #d9cf9f;background:#fff;color:#16203a;font-weight:700;font-size:.86rem;text-decoration:none}
#nk-all .nk-all-jump a:hover{border-color:#caa63a}
#nk-all h2.nk-all-h{font-size:clamp(1.3rem,4.5vw,1.8rem);margin:34px 0 4px;scroll-margin-top:90px}
#nk-all .nk-all-sub{margin:0 0 14px;opacity:.8}
#nk-all .nk-all-grid{display:grid;gap:1rem;grid-template-columns:repeat(auto-fill,minmax(250px,1fr))}
#nk-all .nk-filter{position:relative;text-align:center;margin:4px 0 8px}
#nk-all .nk-filter-btn{background:#f0d16a;color:#1a1300;border:0;border-radius:12px;font-weight:800;font-size:1rem;padding:12px 26px;min-height:46px;cursor:pointer;box-shadow:0 4px 12px rgba(0,0,0,.12)}
#nk-all .nk-filter-menu{position:absolute;left:50%;transform:translateX(-50%);top:54px;z-index:50;background:#16203a;border-radius:14px;padding:10px;min-width:270px;box-shadow:0 14px 34px rgba(0,0,0,.35);display:grid;gap:2px;text-align:left}
#nk-all .nk-filter-menu[hidden]{display:none}
#nk-all .nk-filter-menu a{color:#fff;font-weight:700;font-size:1rem;padding:10px 12px;border-radius:9px;text-decoration:none;min-height:44px;display:flex;align-items:center}
#nk-all .nk-filter-menu a:hover,#nk-all .nk-filter-menu a.on{background:rgba(240,209,106,.16);color:#f0d16a}
#nk-all.nk-compact .nk-all-grid{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}
@media(min-width:760px){#nk-all.nk-compact .nk-all-grid{grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}}
#nk-all.nk-compact .product-card .product-body>p:not(.card-kicker),#nk-all.nk-compact .product-card .best-for{display:none}
#nk-all.nk-compact .product-card .card-kicker{font-size:.62rem}
#nk-all.nk-compact .product-card h3,#nk-all.nk-compact .package-card h3,#nk-all.nk-compact .lawn-game-card h3{font-size:.98rem;line-height:1.25;margin:.2rem 0}
#nk-all.nk-compact .product-card .product-image img{aspect-ratio:4/3;object-fit:cover;width:100%}
#nk-all.nk-compact .product-card .product-image span{font-size:.62rem;padding:3px 7px}
#nk-all.nk-compact .product-body{padding:10px!important}
#nk-all.nk-compact .nk-add-to-quote,#nk-all.nk-compact .button{font-size:.82rem!important;padding:8px 6px!important;min-height:40px}
#nk-all.nk-compact .nk-card-fee{font-size:.74rem}
#nk-all.nk-compact .lawn-game-card p:not(.nk-lg-card-price),#nk-all.nk-compact .package-card>p{display:none}
#nk-all.nk-compact .seo-gallery-caption{font-size:.86rem}
#nk-all .nk-filter-menu button{background:none;border:0;color:#fff;font:inherit;font-weight:700;font-size:1rem;text-align:left;padding:10px 12px;border-radius:9px;cursor:pointer;min-height:44px}
#nk-all .nk-filter-menu button:hover,#nk-all .nk-filter-menu button.on{background:rgba(240,209,106,.16);color:#f0d16a}
#nk-all .nk-filter-now{margin:8px 0 0;font-size:.9rem;opacity:.75}
#nk-all .nk-all-group[hidden]{display:none}
#nk-all .nk-all-note{background:#f8f4ea;border-radius:14px;padding:14px 16px;margin:30px 0 6px;line-height:1.6}
`;

let data = null, loading = false;
const esc = (s) => String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
// "See All" category pages: slug -> group shown
const CAT_PAGES = {
  "bouncy-castle-rentals": "inflatables", "obstacle-course-rentals": "obstacle", "water-slide-rentals": "water",
  "interactive-game-rentals": "games", "foam-party-rentals": "foam", "photo-booth-rentals": "booths",
  "tent-rentals": "tents", "table-and-chair-rentals": "tables", "lawn-game-rentals": "lawn", "party-packages": "packages",
};
// where each category's "Filter By" option goes
const CAT_URL = { future: "/future-add-ons",
  inflatables: "/bouncy-castle-rentals", obstacle: "/obstacle-course-rentals", water: "/water-slide-rentals",
  games: "/interactive-game-rentals", foam: "/foam-party-rentals", booths: "/photo-booth-rentals",
  essentials: "/tables-and-chairs", dance: "/rentals/led-dance-floor", tents: "/tent-rentals", tables: "/table-and-chair-rentals",
  lawn: "/lawn-game-rentals", power: "/rentals/generator", speaker: "/rentals/party-speaker", carpet: "/rentals/red-carpet-stanchion-set", packages: "/party-packages",
};
const curCat = () => CAT_PAGES[location.pathname.replace(/^\/+|\/+$/g, "")] || null;
const onPage = () => /^\/all-rentals\/?$/.test(location.pathname) || !!curCat();

function productCard(p) {
  const soon = /coming soon/i.test(p.status || "");
  return '<article class="product-card"><div class="product-image"><img src="' + esc(p.image) + '" alt="' + esc(p.name) + ' rental Nova Scotia" loading="lazy">' +
    '<span>' + esc(p.status || "") + "</span></div>" +
    '<div class="product-body"><p class="card-kicker">' + esc(p.category || "") + "</p><h3>" + esc(p.name) + "</h3><strong>" + esc(p.price) + "</strong>" +
    "<p>" + esc(p.shortDescription || "") + "</p>" +
    '<a class="button button-dark" href="/rentals/' + esc(p.slug) + '">' + (soon ? "Pre-book / Details" : "View Details") + "</a></div></article>";
}

function galleryCard(i) {
  const href = /chair/i.test(i.name) ? "/chair-rentals" : /table/i.test(i.name) ? "/table-rentals" : "/tables-and-chairs";
  return '<a class="seo-gallery-item seo-gallery-link" href="' + href + '"><img src="' + esc(i.image) + '" alt="' + esc(i.name) + ' rental Nova Scotia" loading="lazy">' +
    '<div class="seo-gallery-caption">' + esc(i.name) + " — " + esc(i.price) + '<span class="gallery-view-details">View Details →</span></div></a>';
}

function lawnCard(g) {
  return '<article class="lawn-game-card"><div class="lawn-game-art ' + esc(g.accent || "") + '"><img alt="' + esc(g.name) + ' lawn game rental Nova Scotia" loading="lazy" src="' + esc(g.image) + '"></div>' +
    '<div class="lawn-game-card-body"><h3>' + esc(g.name) + "</h3><p>" + esc(g.description || "") + '</p><a class="button button-dark" href="/lawn-games">View Details</a></div></article>';
}

function packageCard(p) {
  return '<article class="package-card"><span>' + esc(p.badge || "Package") + "</span><h3>" + esc(p.name) + "</h3><p>" + esc((p.included || []).join(" + ")) + "</p>" +
    "<strong>" + esc(p.price) + "</strong>" + (p.setupFee ? '<small style="display:block;margin:2px 0 8px;font-weight:700;opacity:.85">✓ Includes ' + esc(p.setupFee) + " setup &amp; takedown</small>" : "") +
    '<a class="button button-dark" href="/packages">View Package</a></article>';
}

function groupCards(g, bySlug, tc, forPage) {
  let cards = "";
  const slugs = (g.slugs || []).concat(forPage && g.extra ? g.extra : []);
  cards += slugs.map((x) => bySlug[x]).filter(Boolean).map(productCard).join("");
  if (g.essentials) cards += tc.map(galleryCard).join("");
  if (g.lawn) cards = data.lawn.map(lawnCard).join("");
  if (g.packages) cards = data.packages.map(packageCard).join("");
  const gridClass = g.lawn ? "lawn-games-grid nk-all-grid" : g.packages ? "package-grid nk-all-grid" : "nk-all-grid";
  return { cards, gridClass };
}

function build(cat) {
  const bySlug = {};
  data.products.forEach((p) => { bySlug[p.slug] = p; });
  const tc = data.tc.filter((i) => !/tent|dance floor/i.test(i.name));
  if (cat) {
    const g = GROUPS.find((x) => x.id === cat);
    const gc = groupCards(g, bySlug, tc, true);
    const cards = gc.cards;
    return '<div class="nk-filter"><button type="button" class="nk-filter-btn" aria-expanded="false" aria-controls="nk-filter-menu">Filter By <span aria-hidden="true">↓</span></button>' +
      '<div class="nk-filter-menu" id="nk-filter-menu" hidden><a href="/all-rentals">Show everything</a>' +
      GROUPS.map((x) => '<a href="' + CAT_URL[x.id] + '"' + (x.id === cat ? ' class="on" aria-current="page"' : "") + ">" + esc(x.title) + "</a>").join("") + "</div>" +
      '<p class="nk-filter-now">Showing: ' + esc(g.title) + "</p></div>" +
      '<div class="nk-all-group" data-g="' + g.id + '"><div class="' + gc.gridClass + '">' + cards + "</div></div>" +
      '<div class="nk-all-note"><b>Good to know:</b> our team delivers, sets up and takes down every rental. Delivery is quoted based on your address. ' +
      "Setup &amp; takedown is listed on each item (each extra item is $25 less). Tap <b>Add to Quote</b> on everything you want, then send one request.</div>";
  }
  let html = '<div class="nk-filter"><button type="button" class="nk-filter-btn" aria-expanded="false" aria-controls="nk-filter-menu">Filter By <span aria-hidden="true">↓</span></button>' +
    '<div class="nk-filter-menu" id="nk-filter-menu" hidden><button type="button" data-f="all" class="on">Show everything</button>' +
    GROUPS.map((g) => '<button type="button" data-f="' + g.id + '">' + esc(g.title) + "</button>").join("") + "</div>" +
    '<p class="nk-filter-now" aria-live="polite">Showing: everything</p></div>';
  GROUPS.forEach((g) => {
    let cards = "", sub = "";
    if (g.slugs) cards += g.slugs.map((s) => bySlug[s]).filter(Boolean).map(productCard).join("");
    if (g.essentials) { cards += tc.map(galleryCard).join(""); sub = "Chairs and tables are priced each; delivery is quoted with your order."; }
    if (g.lawn) { cards = data.lawn.map(lawnCard).join(""); sub = "Individual games from $30 (Cornhole and Giant Connect 4 $45), or packages: 5 games $175, 10 games $250, all 12 games $280."; }
    if (g.packages) { cards = data.packages.map(packageCard).join(""); sub = "Bundle and save — each package lists its setup & takedown fee."; }
    if (g.id === "inflatables") sub = "Setup & takedown $150–$299 per inflatable; each extra item is $25 less.";
    if (g.id === "tents") sub = "Optional setup & takedown +$50 (10x10) or +$75 (10x20).";
    if (!cards) return;
    const gridClass = g.lawn ? "lawn-games-grid" : g.packages ? "package-grid" : "nk-all-grid";
    html += '<div class="nk-all-group" data-g="' + g.id + '"><h2 class="nk-all-h" id="nk-all-' + g.id + '">' + esc(g.title) + "</h2>" + (sub ? '<p class="nk-all-sub">' + esc(sub) + "</p>" : "") +
      '<div class="' + gridClass + (gridClass === "nk-all-grid" ? "" : " nk-all-grid") + '">' + cards + "</div></div>";
  });
  html += '<div class="nk-all-note"><b>Good to know:</b> our team delivers, sets up and takes down every rental. Delivery is extra and quoted based on your address. ' +
    "Setup &amp; takedown fees are listed with each item (the highest fee is charged in full and each extra item is $25 less). " +
    "Tap <b>Add to Quote</b> on everything you want, then send one request — we confirm availability and your final price before booking.</div>";
  return html;
}


// ── Homepage (ShipShape-style): quote strip, category rows, Explore grid, category list ──
const HOME_ROWS = [
  { g: "obstacle", title: "Obstacle Courses", slugs: ["72-ft-obstacle-course", "crown-rush-42", "crown-safari", "crown-quest", "crown-dash", "nova-reef-runner"] },
  { g: "inflatables", title: "Bounce Houses & Combos", slugs: ["crown-play-palace", "crown-pirate-adventure", "crown-island-combo-with-pool", "crown-dino-combo", "crown-island-combo", "crown-ice-palace-combo"] },
  { g: "water", title: "Water Slides", slugs: ["crown-cascade", "nova-surf-slide"] },
  { g: "games", title: "Interactive Games", slugs: ["crown-axe-challenge", "crown-kick-darts", "crown-climber", "nova-hoops-challenge"] },
  { g: "foam", title: "Foam Parties", slugs: ["kids-foam-party", "inflatable-foam-pit"] },
  { g: "booths", title: "Photo & Video Booths", slugs: ["360-video-booth", "mirror-photo-booth", "gold-camera-photo-booth-enclosure"] },
  // Event Essentials: chairs & tables first, then tents, then the LED dance floor (owner request Dec 28)
  { g: "essentials", title: "Event Essentials", tc: true, slugs: ["10x10-pop-up-tent", "10x20-pole-tent", "led-dance-floor", "party-speaker", "large-party-speaker", "red-carpet-stanchion-set"] },
  { g: "lawn", title: "Lawn Games", lawn: true },
  { g: "power", title: "Generator", slugs: ["generator"] },
  { g: "packages", title: "Party Packages", packages: true },
  { g: "future", title: "Future Lineup — Coming Soon", future: true },
];
// Potential future attractions (same list as /future-add-ons). Advance price where set.
const FUTURE = [
  ["Jump & Slide", "/images/attractions-2027/jump-and-slide.jpg", 599],
  ["Meltdown Challenge", "/images/attractions-2027/meltdown-challenge.jpg?v=2", 1249, "Setup & takedown included"],
  ["Glow Mini Golf (9 Holes)", "/images/attractions-2027/glow-mini-golf.jpg", 899],
  ["Mechanical Bull", "/images/attractions-2027/mechanical-bull.jpg", 999],
  ["Toddler Soft Play", "/images/attractions-2027/toddler-soft-play.jpg", null],
  ["Inflatable Tennis Game", "/images/attractions-2027/inflatable-tennis-game.jpg", null],
  ["Nova Beach Volleyball", "/images/attractions-2027/nova-beach-volleyball.jpg", null],
  ["Nova Speedway", "/images/attractions-2027/nova-speedway.jpg", null],
  ["Nova Gladiator Arena", "/images/attractions-2027/nova-gladiator-arena.jpg", null],
  ["Party Mascots", "/images/attractions-2027/party-mascots.svg", null],
  ["Large Event Tents", "/images/attractions-2027/large-event-tents.svg", null],
  ["Padded Banquet Chairs", "/images/attractions-2027/padded-banquet-chairs.svg", null],
  ["LED Glow Furniture", "/images/attractions-2027/led-glow-furniture.svg", null],
  ["Tablecloths, Linens & Chair Covers", "/images/attractions-2027/tablecloths-linens.svg", null],
];
const EXTRA_LINKS = [
  ["All Rentals & Prices", "/all-rentals"],
  ["Tents", "/tent-rentals"], ["LED Dance Floor", "/rentals/led-dance-floor"], ["Tables & Chairs", "/table-and-chair-rentals"], ["Party Speakers", "/rentals/party-speaker"], ["Red Carpet & Stanchions", "/rentals/red-carpet-stanchion-set"],
  ["Concession Rentals (ask us)", "/contact"], ["Service Areas", "/service-areas"],
];
const HOME_CSS = `
#nk-topquote{display:flex;gap:10px;justify-content:center;align-items:center;padding:12px 12px;background:#fff;border-bottom:1px solid #eee3c4}
#nk-topquote a{flex:1 1 0;max-width:260px;display:inline-flex;align-items:center;justify-content:center;text-align:center;min-height:46px;padding:8px 10px;border-radius:999px;font-weight:800;text-decoration:none;font-size:.92rem;line-height:1.15;white-space:nowrap}
#nk-topquote .q{background:#f0d16a;color:#1a1300}
#nk-topquote .t{background:#16203a;color:#fff}
#nk-home-rows{max-width:1180px;margin:0 auto;padding:18px 12px 6px;color:#16203a}
#nk-home-offer{display:flex;flex-direction:column;align-items:flex-start;gap:14px;background:linear-gradient(135deg,#0e3a66,#123f7a 55%,#1b5aa6);border:2px solid #f0d16a;border-radius:16px;padding:18px 16px;margin:0 0 18px;color:#fff;box-shadow:0 8px 22px rgba(10,16,32,.18)}
#nk-home-offer .k{display:inline-block;background:#f0d16a;color:#1a1300;font-weight:900;font-size:.72rem;letter-spacing:.08em;text-transform:uppercase;border-radius:999px;padding:5px 11px;margin:0 0 10px}
#nk-home-offer h2{margin:0 0 6px;color:#fff;font-size:clamp(1.45rem,6.4vw,2rem);line-height:1.15;font-weight:800}
#nk-home-offer p{margin:0 0 6px;color:#eaf0fb;font-size:1rem;line-height:1.5}
#nk-home-offer small{display:block;color:#c9d6ee;font-size:.85rem;line-height:1.4}
#nk-home-offer a{display:inline-flex;align-items:center;justify-content:center;min-height:46px;padding:10px 22px;border-radius:999px;background:#f0d16a;color:#1a1300;font-weight:800;text-decoration:none;white-space:nowrap}
@media(max-width:759px){#nk-home-offer>div{padding-right:34px}#nk-home-offer small{max-width:250px}}
@media(min-width:760px){#nk-home-offer{flex-direction:row;align-items:center;justify-content:space-between;gap:24px;padding:22px 26px}}
#nk-home-rows .nk-row{background:#fff;border:1px solid #e7dfc8;border-radius:16px;overflow:hidden;margin:0 0 18px;box-shadow:0 4px 14px rgba(10,16,32,.06)}
#nk-home-rows .nk-row-head{display:flex;align-items:center;justify-content:space-between;gap:10px;background:#16203a;padding:14px 16px}
#nk-home-rows .nk-row-head h2{margin:0;color:#f0d16a;font-size:clamp(1.05rem,4.6vw,1.4rem);line-height:1.2;font-weight:700}
#nk-home-rows .nk-row-head a{flex:0 0 auto;background:#fff;color:#16203a;font-weight:800;border-radius:10px;padding:10px 16px;text-decoration:none;font-size:.95rem;min-height:42px;display:inline-flex;align-items:center}
#nk-home-rows .nk-row-body{position:relative;padding:0 34px}
#nk-home-rows .nk-track{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;scrollbar-width:none;-webkit-overflow-scrolling:touch}
#nk-home-rows .nk-track::-webkit-scrollbar{display:none}
#nk-home-rows .nk-track>*{flex:0 0 50%;scroll-snap-align:start;min-width:0}
@media(min-width:760px){#nk-home-rows .nk-track>*{flex-basis:25%}}
#nk-home-rows .nk-arrow{position:absolute;top:0;bottom:0;width:34px;border:0;color:#fff;font-size:1.6rem;cursor:pointer;z-index:2;display:flex;align-items:center;justify-content:center}
#nk-home-rows .nk-arrow.l{left:0;background:#b9bec9}#nk-home-rows .nk-arrow.r{right:0;background:#16203a}
.nk-sc{display:flex;flex-direction:column;align-items:center;text-align:center;padding:14px 8px 16px;text-decoration:none;color:#16203a}
.nk-sc img{width:100%;height:130px;object-fit:contain;display:block;margin:0 0 10px}
.nk-sc b{font-size:.95rem;line-height:1.25;font-weight:700;min-height:2.5em;display:flex;align-items:center;justify-content:center}
.nk-sc strong{margin-top:6px;font-size:1.05rem;font-weight:900}
.nk-sc small{display:block;margin-top:2px;font-size:.72rem;font-weight:700;color:#8a6d00}
#nk-explore{margin:30px 0 10px;text-align:center}
#nk-explore h2{font-size:clamp(1.7rem,7vw,2.6rem);margin:0;color:#16203a;line-height:1.1}
#nk-explore h3{font-size:clamp(1.3rem,5.5vw,1.8rem);margin:8px 0 14px;font-weight:600}
#nk-explore .nk-ex-wrap{position:relative;display:inline-block}
#nk-explore .nk-ex-btn{background:#f0d16a;color:#1a1300;border:0;border-radius:12px;font-weight:800;font-size:1rem;padding:12px 26px;min-height:46px;cursor:pointer}
#nk-explore .nk-ex-menu{position:absolute;left:50%;transform:translateX(-50%);top:54px;z-index:50;background:#16203a;border-radius:14px;padding:10px;min-width:260px;box-shadow:0 14px 34px rgba(0,0,0,.35);display:grid;gap:2px;text-align:right}
#nk-explore .nk-ex-menu[hidden]{display:none}
#nk-explore .nk-ex-menu button{background:none;border:0;color:#fff;font:inherit;font-weight:800;font-size:1rem;text-align:right;padding:10px 12px;border-radius:9px;cursor:pointer;min-height:44px}
#nk-explore .nk-ex-menu button.on{color:#f0d16a}
#nk-explore .nk-ex-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin:18px 0 10px;text-align:center}
@media(min-width:760px){#nk-explore .nk-ex-grid{grid-template-columns:repeat(4,minmax(0,1fr))}}
#nk-explore .nk-ex-grid .nk-sc{background:#fff;border:1px solid #e7dfc8;border-radius:12px;box-shadow:0 2px 8px rgba(10,16,32,.06)}
#nk-explore .nk-ex-all{display:inline-block;margin-top:6px;font-weight:800;color:#16203a}
#nk-cats{margin:34px 0 18px;text-align:center}
#nk-cats h2{font-size:clamp(1.7rem,7vw,2.4rem);margin:0 0 14px;color:#16203a;line-height:1.1}
#nk-cats hr{border:0;border-top:1px solid #e7dfc8;margin:0 0 14px}
#nk-cats div{display:flex;flex-wrap:wrap;justify-content:center;gap:6px 22px}
#nk-cats a{color:#2563a8;font-size:1.1rem;padding:6px 0;text-decoration:none;font-weight:600}
html.nk-is-home #nk-home-tiles{display:none!important}
#nk-cart-fab{position:fixed;right:0;top:46%;z-index:2147482000;display:flex;align-items:center;justify-content:center;width:60px;height:60px;border:0;border-radius:14px 0 0 14px;background:#f0d16a;color:#1a1300;box-shadow:0 8px 22px rgba(0,0,0,.28);cursor:pointer}
#nk-cart-fab svg{width:30px;height:30px}
#nk-cart-fab b{position:absolute;top:-8px;left:-8px;min-width:24px;height:24px;border-radius:999px;background:#16203a;color:#fff;font-size:.8rem;display:flex;align-items:center;justify-content:center;padding:0 6px;border:2px solid #fff}
#nk-quote-bar{display:none!important}
`;
// 30% Winter Special card above the first row (owner request Jan 1, 2027). Ends after April 30, 2027,
// same as WINTER_END in quote-cart.mjs.
const WINTER_OVER = new Date(2027, 4, 1).getTime();
const winterCard = () => Date.now() >= WINTER_OVER ? "" :
  '<div id="nk-home-offer"><div><span class="k">❄️ Winter Special</span><h2>30% off indoor events</h2>' +
  '<p>Book any rental or party package for an indoor event held by <b>April 30, 2027</b> and save 30% on the rental price.</p>' +
  '<small>Setup, takedown and delivery are not discounted.</small></div><a href="/contact">Get a Free Quote</a></div>';
const isHome = () => location.pathname === "/" || location.pathname === "";

function homeStyle() {
  if (document.getElementById("nk-home-style")) return;
  const st = document.createElement("style"); st.id = "nk-home-style"; st.textContent = HOME_CSS; document.head.appendChild(st);
}

function simpleCard(name, price, img, href, sub) {
  return '<a class="nk-sc" href="' + esc(href) + '"><img src="' + esc(img) + '" alt="' + esc(name) + ' rental Nova Scotia" loading="lazy"><b>' + esc(name) +
    "</b><strong>" + esc(price) + "</strong>" + (sub ? "<small>" + esc(sub) + "</small>" : "") + "</a>";
}

function rowCards(r, bySlug) {
  if (r.packages) return data.packages.map((p) => simpleCard(p.name, p.price, p.image, "/packages"));
  if (r.future) return FUTURE.map((f) => simpleCard(f[0], f[2] ? "$" + f[2].toLocaleString("en-CA") : "Price coming soon", f[1], "/future-add-ons", f[3] || (f[2] ? "Advance booking price" : "Coming soon")));
  if (r.lawn) return data.lawn.map((g) => simpleCard(g.name, /cornhole|connect/i.test(g.name) ? "$45" : "$30", g.image, "/lawn-game-rentals"));
  let out = (r.slugs || []).map((x) => bySlug[x]).filter(Boolean).map((p) => simpleCard(p.name, p.price.split(" (")[0], p.image, "/rentals/" + p.slug, /coming soon/i.test(p.status || "") ? "Coming soon" : ""));
  if (r.tc) {
    const tc = data.tc.filter((i) => !/tent|dance floor|speaker|carpet/i.test(i.name));
    const chairs = tc.filter((i) => /chair/i.test(i.name)), rest = tc.filter((i) => !/chair/i.test(i.name));
    out = chairs.concat(rest).map((i) => simpleCard(i.name, i.price.split(" ·")[0], i.image, "/table-and-chair-rentals")).concat(out);
  }
  return out;
}

function homeSync() {
  const strip = document.getElementById("nk-topquote"), rows = document.getElementById("nk-home-rows");
  document.documentElement.classList.toggle("nk-is-home", isHome());
  if (!isHome()) { if (strip) strip.remove(); if (rows) rows.remove(); return; }
  const hero = document.querySelector("main > section.home-hero-scroll") || document.querySelector("main > section");
  if (!hero || !data) return;
  homeStyle();
  if (!strip) {
    const el = document.createElement("div");
    el.id = "nk-topquote";
    el.innerHTML = '<a class="q" href="/contact">Get a Quote</a><a class="t" href="tel:+19029900005">Call 902-990-0005</a>';
    hero.insertAdjacentElement("beforebegin", el);
  } else if (strip.nextElementSibling !== hero) hero.insertAdjacentElement("beforebegin", strip);
  if (rows) { if (rows.previousElementSibling !== hero) hero.insertAdjacentElement("afterend", rows); return; }
  const bySlug = {}; data.products.forEach((p) => { bySlug[p.slug] = p; });
  const sec = document.createElement("section");
  sec.id = "nk-home-rows";
  sec.setAttribute("aria-label", "Rentals by category");
  let html = winterCard() + HOME_ROWS.map((r) => {
    const cards = rowCards(r, bySlug);
    if (!cards.length) return "";
    return '<div class="nk-row"><div class="nk-row-head"><h2>' + esc(r.title) + '</h2><a href="' + esc(CAT_URL[r.g]) + '">See All</a></div>' +
      '<div class="nk-row-body"><button type="button" class="nk-arrow l" aria-label="Previous">‹</button><div class="nk-track">' + cards.join("") +
      '</div><button type="button" class="nk-arrow r" aria-label="Next">›</button></div></div>';
  }).join("");
  // Explore grid with Filter By (switches in place, like ShipShape)
  html += '<div id="nk-explore"><h2>Explore Nova Kingdom Rentals</h2><h3 class="nk-ex-title"></h3><div class="nk-ex-wrap">' +
    '<button type="button" class="nk-ex-btn" aria-expanded="false">Filter By ↓</button><div class="nk-ex-menu" hidden>' +
    HOME_ROWS.map((r) => '<button type="button" data-g="' + r.g + '">' + esc(r.title) + "</button>").join("") +
    '</div></div><div class="nk-ex-grid"></div><a class="nk-ex-all" href="/all-rentals">See every rental &amp; price →</a></div>';
  // Category list
  html += '<div id="nk-cats"><h2>Our Event Rental Categories</h2><hr><div>' +
    HOME_ROWS.map((r) => '<a href="' + esc(CAT_URL[r.g]) + '">' + esc(r.title) + "</a>").join("") +
    EXTRA_LINKS.map((l) => '<a href="' + esc(l[1]) + '">' + esc(l[0]) + "</a>").join("") + "</div></div>";
  sec.innerHTML = html;
  const ex = sec.querySelector("#nk-explore"), grid = ex.querySelector(".nk-ex-grid"), title = ex.querySelector(".nk-ex-title");
  const menu = ex.querySelector(".nk-ex-menu"), btn = ex.querySelector(".nk-ex-btn");
  const show = (g) => {
    const r = HOME_ROWS.find((x) => x.g === g);
    title.textContent = r.title;
    grid.innerHTML = rowCards(r, bySlug).join("");
    menu.querySelectorAll("button").forEach((b) => b.classList.toggle("on", b.dataset.g === g));
  };
  show("obstacle");
  btn.addEventListener("click", (e) => { e.stopPropagation(); menu.hidden = !menu.hidden; btn.setAttribute("aria-expanded", String(!menu.hidden)); });
  document.addEventListener("click", (e) => { if (!menu.hidden && !menu.contains(e.target)) { menu.hidden = true; btn.setAttribute("aria-expanded", "false"); } });
  menu.addEventListener("click", (e) => { const b = e.target.closest("[data-g]"); if (!b) return; show(b.dataset.g); menu.hidden = true; btn.setAttribute("aria-expanded", "false"); });
  sec.addEventListener("click", (e) => {
    const a = e.target.closest(".nk-arrow"); if (!a) return;
    const t = a.parentElement.querySelector(".nk-track");
    t.scrollBy({ left: (a.classList.contains("r") ? 1 : -1) * t.clientWidth, behavior: "smooth" });
  });
  hero.insertAdjacentElement("afterend", sec);
}

// ── Floating quote cart button (every page) ─────────────────────────
function cartCount() { try { return JSON.parse(sessionStorage.getItem("nk_quote_v1") || "[]").length; } catch (e) { return 0; } }
function cartFab() {
  homeStyle();
  let b = document.getElementById("nk-cart-fab");
  if (!b) {
    b = document.createElement("button");
    b.id = "nk-cart-fab"; b.type = "button";
    b.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="9" cy="20" r="1.6"/><circle cx="18" cy="20" r="1.6"/><path d="M2 3h3l2.6 12.2a2 2 0 0 0 2 1.6h8.2a2 2 0 0 0 2-1.5L22 8H6.2"/></svg><b>0</b>';
    b.addEventListener("click", () => {
      const open = document.getElementById("nk-bar-open");
      if (open) open.click(); else location.href = "/all-rentals";
    });
    document.body.appendChild(b);
  }
  const n = cartCount();
  b.querySelector("b").textContent = String(n);
  b.setAttribute("aria-label", "Your quote: " + n + " item" + (n === 1 ? "" : "s"));
}

function sync() {
  const existing = document.getElementById("nk-all");
  if (!onPage()) { if (existing) existing.remove(); return; }
  const hero = document.querySelector("main > section.page-hero");
  if (!hero || !data) return;
  if (existing && existing.previousElementSibling === hero && existing.dataset.cat === (curCat() || "all")) return;
  if (existing) existing.remove();
  if (!document.getElementById("nk-all-style")) {
    const st = document.createElement("style"); st.id = "nk-all-style"; st.textContent = CSS; document.head.appendChild(st);
  }
  const sec = document.createElement("section");
  sec.id = "nk-all";
  sec.className = "nk-compact";
  sec.dataset.cat = curCat() || "all";
  sec.setAttribute("aria-label", "All rentals and prices");
  sec.innerHTML = build(curCat());
  hero.insertAdjacentElement("afterend", sec);
  wireFilter(sec);
}

function wireFilter(sec) {
  const btn = sec.querySelector(".nk-filter-btn"), menu = sec.querySelector(".nk-filter-menu"), now = sec.querySelector(".nk-filter-now");
  if (!btn || !menu) return;
  const close = () => { menu.hidden = true; btn.setAttribute("aria-expanded", "false"); };
  btn.addEventListener("click", (e) => { e.stopPropagation(); menu.hidden = !menu.hidden; btn.setAttribute("aria-expanded", String(!menu.hidden)); });
  document.addEventListener("click", (e) => { if (!menu.hidden && !menu.contains(e.target)) close(); });
  menu.addEventListener("click", (e) => {
    const b = e.target.closest("[data-f]"); if (!b) return;
    const f = b.dataset.f;
    menu.querySelectorAll("[data-f]").forEach((x) => x.classList.toggle("on", x === b));
    sec.querySelectorAll(".nk-all-group").forEach((g) => { g.hidden = f !== "all" && g.dataset.g !== f; });
    now.textContent = "Showing: " + (f === "all" ? "everything" : b.textContent);
    close();
    const top = sec.getBoundingClientRect().top + window.scrollY - 70;
    window.scrollTo({ top: top, behavior: "auto" });
  });
}

function load() {
  if (data || loading) return; loading = true;
  const get = (u) => fetch(u).then((r) => r.json());
  Promise.all([get("/data/products.json?v=20261229m"), get("/data/packages.json?v=20261228sl"), get("/data/tablesAndChairs.json"), get("/data/lawnGames.json")])
    .then(([products, packages, tc, lawn]) => {
      data = { products: Array.isArray(products) ? products : products.products || [], packages, tc: tc.items || [], lawn: Array.isArray(lawn) ? lawn : lawn.games || [] };
      sync(); homeSync();
    }).catch(() => { loading = false; });
}

if (!window.__nkAllRentals) {
  window.__nkAllRentals = true;
  const boot = () => {
    if (onPage() || isHome()) load();
    sync(); homeSync(); cartFab();
    setInterval(cartFab, 800);
    let busy = false;
    new MutationObserver(() => {
      if (busy) return; busy = true;
      requestAnimationFrame(() => { busy = false; try { if (onPage() || isHome()) load(); sync(); homeSync(); } catch (e) {} });
    }).observe(document.body, { childList: true, subtree: true });
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot, { once: true });
  else boot();
}
