// Nova Kingdom Rentals — /all-rentals: every rental and price in one page.
// Built from the same data files as the item pages (products, packages, tables & chairs,
// lawn games) so prices always match. Cards use the site's existing card markup, so the
// quote cart adds its "Add to Quote" buttons and product-details adds the setup fee line.
// Safe pattern: inserts one sibling section after the page hero; never edits React nodes.

const GROUPS = [
  { id: "inflatables", title: "Bouncy Castles & Combos", slugs: ["crown-dino-combo", "crown-island-combo", "crown-ice-palace-combo", "crown-dash", "crown-climber", "crown-island-combo-with-pool", "crown-safari", "crown-pirate-adventure", "crown-play-palace"] },
  { id: "obstacle", title: "Obstacle Courses & Big Attractions", slugs: ["72-ft-obstacle-course", "crown-rush-42", "crown-quest", "nova-reef-runner", "meltdown-challenge"] },
  { id: "water", title: "Water Slides", slugs: ["crown-cascade", "nova-surf-slide"] },
  { id: "games", title: "Interactive Games", slugs: ["crown-axe-challenge", "crown-kick-darts", "nova-hoops-challenge"] },
  { id: "foam", title: "Foam Parties", slugs: ["kids-foam-party", "inflatable-foam-pit"] },
  { id: "booths", title: "Photo & Video Booths", slugs: ["360-video-booth", "mirror-photo-booth"] },
  { id: "essentials", title: "Event Essentials", slugs: ["led-dance-floor", "10x10-pop-up-tent", "10x20-pole-tent"], essentials: true },
  { id: "lawn", title: "Lawn Games", lawn: true },
  { id: "packages", title: "Party Packages", packages: true },
  { id: "power", title: "Power", slugs: ["generator"] },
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
#nk-all .nk-filter-menu button{background:none;border:0;color:#fff;font:inherit;font-weight:700;font-size:1rem;text-align:left;padding:10px 12px;border-radius:9px;cursor:pointer;min-height:44px}
#nk-all .nk-filter-menu button:hover,#nk-all .nk-filter-menu button.on{background:rgba(240,209,106,.16);color:#f0d16a}
#nk-all .nk-filter-now{margin:8px 0 0;font-size:.9rem;opacity:.75}
#nk-all .nk-all-group[hidden]{display:none}
#nk-all .nk-all-note{background:#f8f4ea;border-radius:14px;padding:14px 16px;margin:30px 0 6px;line-height:1.6}
`;

let data = null, loading = false;
const esc = (s) => String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const onPage = () => /^\/all-rentals\/?$/.test(location.pathname);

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
    "<strong>" + esc(p.price) + "</strong>" + (p.setupFee ? '<small style="display:block;margin:2px 0 8px;font-weight:700;opacity:.85">+ ' + esc(p.setupFee) + " setup &amp; takedown</small>" : "") +
    '<a class="button button-dark" href="/packages">View Package</a></article>';
}

function build() {
  const bySlug = {};
  data.products.forEach((p) => { bySlug[p.slug] = p; });
  const tc = data.tc.filter((i) => !/tent|dance floor/i.test(i.name));
  let html = '<div class="nk-filter"><button type="button" class="nk-filter-btn" aria-expanded="false" aria-controls="nk-filter-menu">Filter By <span aria-hidden="true">↓</span></button>' +
    '<div class="nk-filter-menu" id="nk-filter-menu" hidden><button type="button" data-f="all" class="on">Show everything</button>' +
    GROUPS.map((g) => '<button type="button" data-f="' + g.id + '">' + esc(g.title) + "</button>").join("") + "</div>" +
    '<p class="nk-filter-now" aria-live="polite">Showing: everything</p></div>';
  GROUPS.forEach((g) => {
    let cards = "", sub = "";
    if (g.slugs) cards += g.slugs.map((s) => bySlug[s]).filter(Boolean).map(productCard).join("");
    if (g.essentials) { cards += tc.map(galleryCard).join(""); sub = "LED dance floor, tents, tables and chairs. Chairs and tables are priced each; tents have optional setup."; }
    if (g.lawn) { cards = data.lawn.map(lawnCard).join(""); sub = "Individual games from $30 (Cornhole and Giant Connect 4 $45), or packages: 5 games $175, 10 games $250, all 12 games $280."; }
    if (g.packages) { cards = data.packages.map(packageCard).join(""); sub = "Bundle and save — each package lists its setup & takedown fee."; }
    if (g.id === "inflatables") sub = "Setup & takedown $75–$125 per inflatable; each extra item is $25 less.";
    if (g.id === "obstacle") sub = "Our biggest attractions for schools, festivals and big parties.";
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


// ── Homepage: quote strip + swipeable category rows ─────────────────
const HOME_ROWS = [
  { title: "Obstacle Courses & Big Attractions", slugs: ["72-ft-obstacle-course", "crown-rush-42", "crown-quest", "meltdown-challenge", "nova-reef-runner"], href: "/all-rentals#nk-all-obstacle" },
  { title: "Bouncy Castles & Combos", slugs: ["crown-play-palace", "crown-pirate-adventure", "crown-safari", "crown-island-combo-with-pool", "crown-dino-combo", "crown-island-combo", "crown-ice-palace-combo", "crown-dash", "crown-climber"], href: "/rentals" },
  { title: "Water Slides", slugs: ["crown-cascade", "nova-surf-slide", "crown-island-combo-with-pool"], href: "/water-slide-rentals-nova-scotia" },
  { title: "Interactive Games", slugs: ["crown-axe-challenge", "crown-kick-darts", "nova-hoops-challenge"], href: "/all-rentals#nk-all-games" },
  { title: "Foam Parties", slugs: ["kids-foam-party", "inflatable-foam-pit"], href: "/foam-party" },
  { title: "Photo & Video Booths", slugs: ["360-video-booth", "mirror-photo-booth"], href: "/photo-video-booths" },
  { title: "Event Essentials", slugs: ["led-dance-floor", "10x10-pop-up-tent", "10x20-pole-tent"], href: "/tables-and-chairs" },
  { title: "Party Packages", packages: true, href: "/packages" },
];
const HOME_CSS = `
#nk-topquote{display:flex;gap:10px;justify-content:center;align-items:center;padding:12px 12px;background:#fff;border-bottom:1px solid #eee3c4}
#nk-topquote a{flex:1 1 0;max-width:260px;display:inline-flex;align-items:center;justify-content:center;text-align:center;min-height:46px;padding:8px 10px;border-radius:999px;font-weight:800;text-decoration:none;font-size:.92rem;line-height:1.15;white-space:nowrap}
#nk-topquote .q{background:#f0d16a;color:#1a1300}
#nk-topquote .t{background:#16203a;color:#fff}
#nk-home-rows{max-width:1180px;margin:0 auto;padding:18px 12px 6px}
#nk-home-rows .nk-row{background:#fff;border:1px solid #e7dfc8;border-radius:16px;overflow:hidden;margin:0 0 18px;box-shadow:0 4px 14px rgba(10,16,32,.06)}
#nk-home-rows .nk-row-head{display:flex;align-items:center;justify-content:space-between;gap:10px;background:#16203a;padding:12px 14px}
#nk-home-rows .nk-row-head h2{margin:0;color:#f0d16a;font-size:clamp(1.05rem,4.4vw,1.35rem);line-height:1.2}
#nk-home-rows .nk-row-head a{flex:0 0 auto;background:#fff;color:#16203a;font-weight:800;border-radius:10px;padding:9px 14px;text-decoration:none;font-size:.92rem;min-height:40px;display:inline-flex;align-items:center}
#nk-home-rows .nk-row-body{position:relative}
#nk-home-rows .nk-track{display:flex;gap:10px;overflow-x:auto;scroll-snap-type:x mandatory;padding:12px;scrollbar-width:none;-webkit-overflow-scrolling:touch}
#nk-home-rows .nk-track::-webkit-scrollbar{display:none}
#nk-home-rows .nk-track>*{flex:0 0 calc(50% - 5px);scroll-snap-align:start;margin:0!important;min-width:0}
@media(min-width:760px){#nk-home-rows .nk-track>*{flex-basis:calc(25% - 8px)}}
#nk-home-rows .product-card,#nk-home-rows .package-card{box-shadow:none!important;border:1px solid #efe8d4}
#nk-home-rows .product-card .product-body>p:not(.card-kicker),#nk-home-rows .product-card .best-for,#nk-home-rows .package-card>p{display:none}
#nk-home-rows .product-card .card-kicker{font-size:.62rem}
#nk-home-rows .product-card h3,#nk-home-rows .package-card h3{font-size:.98rem;line-height:1.25;margin:.2rem 0}
#nk-home-rows .product-card .product-image img{aspect-ratio:4/3;object-fit:cover;width:100%}
#nk-home-rows .product-card .product-image span{font-size:.62rem;padding:3px 7px}
#nk-home-rows .product-body{padding:10px!important}
#nk-home-rows .nk-add-to-quote,#nk-home-rows .button{font-size:.82rem!important;padding:8px 6px!important;min-height:40px}
#nk-home-rows .nk-card-fee{font-size:.74rem}
#nk-home-rows .nk-arrow{display:none;position:absolute;top:50%;transform:translateY(-50%);width:36px;height:56px;border:0;background:rgba(22,32,58,.85);color:#fff;font-size:1.4rem;cursor:pointer;z-index:2}
@media(min-width:760px){#nk-home-rows .nk-arrow{display:block}#nk-home-rows .nk-swipe{display:none}}
#nk-home-rows .nk-arrow.l{left:0;border-radius:0 10px 10px 0}#nk-home-rows .nk-arrow.r{right:0;border-radius:10px 0 0 10px}
#nk-home-rows .nk-swipe{margin:-4px 0 10px;text-align:center;font-size:.8rem;opacity:.6}
#nk-cart-fab{position:fixed;right:0;top:46%;z-index:2147482000;display:flex;align-items:center;justify-content:center;width:60px;height:60px;border:0;border-radius:14px 0 0 14px;background:#f0d16a;color:#1a1300;box-shadow:0 8px 22px rgba(0,0,0,.28);cursor:pointer}
#nk-cart-fab svg{width:30px;height:30px}
#nk-cart-fab b{position:absolute;top:-8px;left:-8px;min-width:24px;height:24px;border-radius:999px;background:#16203a;color:#fff;font-size:.8rem;display:flex;align-items:center;justify-content:center;padding:0 6px;border:2px solid #fff}
#nk-quote-bar{display:none!important}
`;
const isHome = () => location.pathname === "/" || location.pathname === "";

function homeStyle() {
  if (document.getElementById("nk-home-style")) return;
  const st = document.createElement("style"); st.id = "nk-home-style"; st.textContent = HOME_CSS; document.head.appendChild(st);
}

function homeSync() {
  const strip = document.getElementById("nk-topquote"), rows = document.getElementById("nk-home-rows");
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
  sec.innerHTML = HOME_ROWS.map((r) => {
    const cards = r.packages ? data.packages.map(packageCard).join("") : r.slugs.map((s) => bySlug[s]).filter(Boolean).map(productCard).join("");
    if (!cards) return "";
    return '<div class="nk-row"><div class="nk-row-head"><h2>' + esc(r.title) + '</h2><a href="' + esc(r.href) + '">See All</a></div>' +
      '<div class="nk-row-body"><button type="button" class="nk-arrow l" aria-label="Previous">‹</button><div class="nk-track">' + cards +
      '</div><button type="button" class="nk-arrow r" aria-label="Next">›</button></div></div>';
  }).join("") + '<p class="nk-swipe">Swipe each row to see more →</p>';
  sec.addEventListener("click", (e) => {
    const a = e.target.closest(".nk-arrow"); if (!a) return;
    const t = a.parentElement.querySelector(".nk-track");
    t.scrollBy({ left: (a.classList.contains("r") ? 1 : -1) * t.clientWidth * 0.9, behavior: "smooth" });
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
  if (existing && existing.previousElementSibling === hero) return;
  if (existing) existing.remove();
  if (!document.getElementById("nk-all-style")) {
    const st = document.createElement("style"); st.id = "nk-all-style"; st.textContent = CSS; document.head.appendChild(st);
  }
  const sec = document.createElement("section");
  sec.id = "nk-all";
  sec.setAttribute("aria-label", "All rentals and prices");
  sec.innerHTML = build();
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
  Promise.all([get("/data/products.json"), get("/data/packages.json"), get("/data/tablesAndChairs.json"), get("/data/lawnGames.json")])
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
