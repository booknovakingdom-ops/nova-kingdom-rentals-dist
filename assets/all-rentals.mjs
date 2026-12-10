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
  let html = '<nav class="nk-all-jump" aria-label="Jump to a category">' +
    GROUPS.map((g) => '<a href="#nk-all-' + g.id + '">' + esc(g.title) + "</a>").join("") + "</nav>";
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
    html += '<h2 class="nk-all-h" id="nk-all-' + g.id + '">' + esc(g.title) + "</h2>" + (sub ? '<p class="nk-all-sub">' + esc(sub) + "</p>" : "") +
      '<div class="' + gridClass + (gridClass === "nk-all-grid" ? "" : " nk-all-grid") + '">' + cards + "</div>";
  });
  html += '<div class="nk-all-note"><b>Good to know:</b> our team delivers, sets up and takes down every rental. Delivery is extra and quoted based on your address. ' +
    "Setup &amp; takedown fees are listed with each item (the highest fee is charged in full and each extra item is $25 less). " +
    "Tap <b>Add to Quote</b> on everything you want, then send one request — we confirm availability and your final price before booking.</div>";
  return html;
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
}

function load() {
  if (data || loading) return; loading = true;
  const get = (u) => fetch(u).then((r) => r.json());
  Promise.all([get("/data/products.json"), get("/data/packages.json"), get("/data/tablesAndChairs.json"), get("/data/lawnGames.json")])
    .then(([products, packages, tc, lawn]) => {
      data = { products: Array.isArray(products) ? products : products.products || [], packages, tc: tc.items || [], lawn: Array.isArray(lawn) ? lawn : lawn.games || [] };
      sync();
    }).catch(() => { loading = false; });
}

if (!window.__nkAllRentals) {
  window.__nkAllRentals = true;
  const boot = () => {
    if (onPage()) load();
    sync();
    let busy = false;
    new MutationObserver(() => {
      if (busy) return; busy = true;
      requestAnimationFrame(() => { busy = false; try { if (onPage()) load(); sync(); } catch (e) {} });
    }).observe(document.body, { childList: true, subtree: true });
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot, { once: true });
  else boot();
}
