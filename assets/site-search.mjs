// Nova Kingdom Rentals — site search ("chairs" → Tables & Chairs, "dinosaur" → Crown Dino Combo).
// Searches every rental, package, lawn game, table/chair item, category and key page, built from
// the site's own data files (so new products are searchable automatically). Everyday words and
// nicknames map to our product words (SYN), and spelling mistakes are matched (edit distance).
// Each search is sent to the Meta Pixel as a standard "Search" event (search_string) so the
// owner can see what people look for. Additive only: never edits React-rendered content.

const SYN = {
  dinosaur: "dino", dinosaurs: "dino", dino: "dino", trex: "dino", "t-rex": "dino", jurassic: "dino",
  chair: "chairs", seat: "chairs", seats: "chairs", seating: "chairs", folding: "chairs",
  table: "tables", banquet: "tables",
  bouncy: "bounce", bouncer: "bounce", bounce: "bounce", jumpy: "bounce", jumper: "bounce", jump: "bounce",
  moonwalk: "bounce", "moon": "bounce", inflatable: "bounce", inflatables: "bounce", castle: "castle", castles: "castle",
  house: "bounce", combo: "combo", combos: "combo",
  slide: "slide", slides: "slide", waterslide: "water slide", slip: "water slide", splash: "water slide pool",
  pool: "pool", wet: "water slide pool", water: "water", summer: "water slide",
  obstacle: "obstacle", ninja: "obstacle", course: "obstacle", race: "obstacle", racing: "obstacle", warrior: "obstacle",
  photo: "photo booth", photos: "photo booth", picture: "photo booth", pictures: "photo booth", selfie: "photo booth mirror",
  booth: "booth", mirror: "mirror", camera: "camera photo booth", video: "360 video", "360": "360 video", spinner: "360 video",
  foam: "foam", bubble: "foam", bubbles: "foam", soap: "foam", suds: "foam",
  dance: "dance floor", disco: "dance floor led", floor: "dance floor", led: "led", lights: "led", glow: "led",
  tent: "tent", tents: "tent", canopy: "tent", shade: "tent", marquee: "tent", gazebo: "tent",
  generator: "generator", power: "generator", electricity: "generator", electric: "generator",
  game: "game", games: "game", darts: "darts", football: "darts kick", soccer: "kick darts", kick: "kick",
  axe: "axe", throwing: "axe", basketball: "hoops", hoop: "hoops", hoops: "hoops",
  climb: "climber", climbing: "climber", wall: "climber", climber: "climber",
  pirate: "pirate", pirates: "pirate", ship: "pirate", boat: "pirate",
  princess: "palace castle", palace: "palace", queen: "palace", king: "kingdom",
  ice: "ice", frozen: "ice", snow: "ice", winter: "ice",
  safari: "safari", jungle: "safari", animal: "safari dino", animals: "safari dino", zoo: "safari",
  tropical: "island reef surf", beach: "island surf", island: "island", surf: "surf", reef: "reef",
  toddler: "toddler", toddlers: "toddler", baby: "toddler", little: "toddler climber",
  wedding: "wedding", weddings: "wedding", birthday: "birthday", party: "package", parties: "package",
  package: "package", packages: "package", bundle: "package", deal: "package", deals: "package",
  cornhole: "cornhole", beanbag: "cornhole", jenga: "jenga", connect: "connect", ladder: "ladder", lawn: "lawn", yard: "lawn",
  meltdown: "meltdown", wipeout: "meltdown", sweeper: "meltdown", spinning: "meltdown",
  price: "price", prices: "price", cost: "price", costs: "price", pricing: "price", cheap: "price", much: "price",
  delivery: "delivery", deliver: "delivery", travel: "delivery", shipping: "delivery",
  setup: "setup", takedown: "setup", install: "setup",
  faq: "faq", question: "faq", questions: "faq", help: "faq", rules: "faq", insurance: "faq", weather: "faq", rain: "faq",
  contact: "contact", quote: "contact", book: "contact", booking: "contact", reserve: "contact", availability: "contact",
  call: "contact", phone: "contact", email: "contact",
  area: "areas", areas: "areas", town: "areas", towns: "areas", near: "areas", halifax: "areas", bridgewater: "areas",
  future: "future", upcoming: "future", new: "future", golf: "future", bull: "future", mascot: "future", mascots: "future",
  article: "articles", articles: "articles", guide: "articles", blog: "articles", tips: "articles",
  car: "race obstacle", cars: "race obstacle", racecar: "race obstacle", truck: "obstacle", trucks: "obstacle", monster: "obstacle",
  train: "obstacle", fire: "obstacle", firetruck: "obstacle", police: "obstacle", tractor: "obstacle",
  unicorn: "palace castle", mermaid: "island pool", dragon: "dino", superhero: "obstacle", spiderman: "obstacle", rocket: "obstacle",
  school: "school", schools: "school", festival: "festival", community: "community", corporate: "corporate",
};
const STOP = new Set(["a", "an", "the", "for", "of", "and", "or", "to", "in", "rent", "rental", "rentals", "renting", "hire", "i", "want", "need", "my", "near", "me", "with", "do", "you", "have", "how", "is", "are", "nova", "kingdom", "scotia", "ns"]);

const PAGES = [
  ["All Rentals & Prices", "/all-rentals", "Page", "price all rentals inventory list everything catalogue"],
  ["Bounce Houses & Combos", "/bouncy-castle-rentals", "Category", "bounce castle combo inflatable"],
  ["Obstacle Courses", "/obstacle-course-rentals", "Category", "obstacle course race"],
  ["Water Slides", "/water-slide-rentals", "Category", "water slide pool"],
  ["Interactive Games", "/interactive-game-rentals", "Category", "game darts axe hoops meltdown"],
  ["Foam Parties", "/foam-party-rentals", "Category", "foam"],
  ["Photo & Video Booths", "/photo-video-booths", "Category", "photo booth 360 video mirror camera"],
  ["Tents", "/tent-rentals", "Category", "tent canopy"],
  ["Tables & Chairs", "/table-and-chair-rentals", "Category", "chairs tables seating wedding"],
  ["Lawn Games", "/lawn-game-rentals", "Category", "lawn game cornhole jenga connect ladder"],
  ["Party Packages", "/packages", "Category", "package party birthday bundle deal"],
  ["Get a Quote / Check Availability", "/contact", "Page", "contact quote book availability call phone email"],
  ["FAQ — Rental Questions", "/faq", "Page", "faq questions help rules weather insurance"],
  ["Service Areas", "/service-areas", "Page", "areas town delivery"],
  ["Articles & Event Planning Guides", "/articles", "Page", "articles guide tips"],
  ["Bouncy Castle Rental Cost in Nova Scotia", "/bouncy-castle-rental-cost-nova-scotia", "Guide", "price cost bounce castle"],
  ["How Delivery Charges Work", "/how-delivery-charges-work-party-rentals-nova-scotia", "Guide", "delivery price travel"],
  ["Why Setup & Takedown Fees?", "/why-party-rental-companies-charge-setup-and-takedown-fees", "Guide", "setup price"],
  ["Wedding Tent Rental Cost", "/wedding-tent-rental-cost-nova-scotia", "Guide", "wedding tent price chairs tables"],
  ["Future Add-Ons (vote for new attractions)", "/future-add-ons", "Coming soon", "future golf bull mascot toddler soft play jump slide"],
  ["About Nova Kingdom Rentals", "/about", "Page", "about insured bridgewater"],
];

// themes / items we don't carry yet → show the closest items AND "tell us your date, we might add it"
const NOT_YET = new Set(["car", "cars", "racecar", "truck", "trucks", "monster", "train", "fire", "firetruck", "police", "tractor",
  "unicorn", "mermaid", "dragon", "superhero", "spiderman", "rocket", "carnival", "concession", "popcorn", "cotton", "candy",
  "cone", "machine", "trackless", "petting", "pony", "magician", "clown", "dunk", "tank", "zorb", "sumo", "joust",
  "laser", "tag", "archery", "gaga", "trampoline", "carousel", "ferris", "rides", "ride"]);

let INDEX = null, loading = null, VOCAB = null;
const esc = (s) => String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
const norm = (s) => String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[×]/g, "x").replace(/[^a-z0-9]+/g, " ").trim();
const words = (s) => norm(s).split(" ").filter(Boolean);
const stem = (w) => (w.length > 4 && w.endsWith("es") && !w.endsWith("ses")) ? w.slice(0, -2) : (w.length > 3 && w.endsWith("s") && !w.endsWith("ss")) ? w.slice(0, -1) : w;

async function getJSON(u) { try { const r = await fetch(u); return r.ok ? await r.json() : null; } catch (e) { return null; } }

function entry(name, url, kind, price, image, extra, boost) {
  const nameW = words(name).map(stem);
  const all = new Set(nameW.concat(words(extra).map(stem)));
  return { name, url, kind, price: price || "", image: image || "", nameW, all, boost: boost || 0 };
}

async function buildIndex() {
  if (INDEX) return INDEX;
  if (loading) return loading;
  loading = (async () => {
    const [products, packages, lawn, tc] = await Promise.all(["/data/products.json", "/data/packages.json", "/data/lawnGames.json", "/data/tablesAndChairs.json"].map(getJSON));
    const out = [];
    (products || []).forEach((p) => {
      const soon = /coming soon/i.test(p.status || "");
      out.push(entry(p.name, "/rentals/" + p.slug, (p.category || "Rental") + (soon ? " · coming soon" : ""), (p.price || "").split(" (")[0],
        p.image, [p.category, p.tagline, p.shortDescription, (p.bestFor || []).join(" "), (p.features || []).join(" ")].join(" "), 3));
    });
    (packages || []).forEach((p) => out.push(entry(p.name + " Package", "/packages", "Party package", p.price, p.image,
      ["package party birthday bundle", (p.included || []).join(" "), p.badge].join(" "), 2)));
    (lawn || []).forEach((g) => out.push(entry(g.name, "/lawn-game-rentals", "Lawn game", /cornhole|connect/i.test(g.name) ? "$45" : "$30", g.image,
      "lawn game " + (g.description || ""), 1)));
    ((tc && tc.items) || []).filter((i) => !/tent|dance floor/i.test(i.name)).forEach((i) => out.push(entry(i.name, "/table-and-chair-rentals",
      "Tables & chairs", (i.price || "").split(" ·")[0], i.image, "chairs tables seating wedding event essentials", 2)));
    PAGES.forEach((p) => out.push(entry(p[0], p[1], p[2], "", "", p[3], p[2] === "Category" ? 2 : 0)));
    INDEX = out;
    VOCAB = new Set();
    out.forEach((e) => e.all.forEach((w) => VOCAB.add(w)));
    Object.keys(SYN).forEach((k) => VOCAB.add(k));
    return out;
  })();
  return loading;
}

function editDistance(a, b, max) {
  if (Math.abs(a.length - b.length) > max) return max + 1;
  let prev = Array.from({ length: b.length + 1 }, (_, i) => i);
  for (let i = 1; i <= a.length; i++) {
    const cur = [i];
    let best = i;
    for (let j = 1; j <= b.length; j++) {
      cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      best = Math.min(best, cur[j]);
    }
    if (best > max) return max + 1;
    prev = cur;
  }
  return prev[b.length];
}

// a query word → list of alternatives it may mean (itself, its synonyms, a typo correction)
function meanings(w) {
  const out = new Set([stem(w)]);
  const add = (k) => { if (SYN[k]) words(SYN[k]).forEach((x) => out.add(stem(x))); };
  add(w); add(stem(w));
  if (!SYN[w] && !VOCAB.has(stem(w)) && w.length >= 4) {
    const max = w.length >= 7 ? 2 : 1;
    let best = null, bestD = max + 1;
    VOCAB.forEach((v) => { if (v.length < 3) return; const d = editDistance(w, v, max); if (d < bestD) { bestD = d; best = v; } });
    if (best) { out.add(stem(best)); add(best); }
  }
  return [...out];
}

function search(q) {
  const qw = words(q).filter((w) => !STOP.has(w));
  if (!qw.length || !INDEX) return [];
  const last = qw.length - 1;
  const groups = qw.map((w, i) => ({ alts: meanings(w), raw: stem(w), prefix: i === last && w.length >= 2 }));
  // questions about price, delivery, booking etc. → information pages first
  const INFO = new Set(["price", "delivery", "setup", "faq", "contact", "area", "areas", "article", "articles"]);
  const intent = groups.some((g) => g.alts.some((x) => INFO.has(x)));
  const scored = [];
  for (const e of INDEX) {
    let score = 0, hit = 0;
    for (const g of groups) {
      let s = 0;
      for (const a of g.alts) {
        const direct = a === g.raw;
        if (e.nameW.includes(a)) s = Math.max(s, direct ? 10 : 7);
        else if (e.all.has(a)) s = Math.max(s, direct ? 4 : 3);
      }
      if (!s && g.prefix) {
        if (e.nameW.some((n) => n.startsWith(g.raw))) s = 6;
        else if ([...e.all].some((n) => n.startsWith(g.raw))) s = 2;
      }
      if (s) { hit++; score += s; }
    }
    const info = (e.kind === "Page" || e.kind === "Guide") && intent ? 25 : 0;
    if (hit) scored.push({ e, score: score + e.boost + info + (hit === groups.length ? 20 : 0) });
  }
  scored.sort((a, b) => b.score - a.score || a.e.name.localeCompare(b.e.name));
  const seen = new Set();
  return scored.filter((x) => { const k = x.e.name + x.e.url; if (seen.has(k)) return false; seen.add(k); return true; }).slice(0, 8).map((x) => x.e);
}

// ── UI ───────────────────────────────────────────────────────────
const CSS = `
.nk-s-btn{display:inline-flex;align-items:center;justify-content:center;gap:6px;border:1px solid rgba(240,209,106,.55);background:rgba(255,255,255,.06);color:#fff;border-radius:999px;height:40px;min-width:40px;padding:0 12px;font:inherit;font-weight:700;font-size:.9rem;cursor:pointer}
.nk-s-btn svg{width:18px;height:18px}
.site-header .nk-s-btn{margin-left:8px}
@media(max-width:899px){.site-header .nk-s-btn{position:absolute;right:76px;top:50%;transform:translateY(-50%);padding:0;width:44px;height:44px;margin:0}.site-header .nk-s-btn span{display:none}.site-header .header-inner{position:relative}}
#nk-s-bar{margin:0 auto;padding:12px 12px 0;background:#fff}#nk-s-bar button{max-width:1156px;margin:0 auto}
#nk-s-bar button{width:100%;display:flex;align-items:center;gap:10px;background:#fff;border:2px solid #f0d16a;border-radius:14px;min-height:52px;padding:0 16px;color:#5b6273;font:inherit;font-size:1rem;cursor:text;box-shadow:0 4px 14px rgba(10,16,32,.08);text-align:left}
#nk-s-bar svg{width:20px;height:20px;color:#16203a;flex:0 0 auto}
#nk-s-ov{position:fixed;inset:0;z-index:2147483000;background:rgba(8,12,24,.62);display:flex;justify-content:center;align-items:flex-start;padding:max(12px,env(safe-area-inset-top)) 12px 12px}
#nk-s-ov[hidden]{display:none}
#nk-s-box{width:100%;max-width:640px;margin-top:6vh;background:#fff;border-radius:18px;box-shadow:0 24px 60px rgba(0,0,0,.4);overflow:hidden;color:#16203a}
#nk-s-head{display:flex;align-items:center;gap:10px;padding:12px 14px;border-bottom:1px solid #eee3c4}
#nk-s-head svg{width:22px;height:22px;flex:0 0 auto}
#nk-s-in{flex:1;border:0;outline:0;font:inherit;font-size:17px;min-height:44px;color:#16203a;background:transparent}
#nk-s-x{border:0;background:#f3efe2;color:#16203a;border-radius:10px;min-width:44px;height:40px;font:inherit;font-weight:800;cursor:pointer}
#nk-s-res{max-height:min(62vh,560px);overflow:auto;padding:6px}
#nk-s-res a{display:flex;align-items:center;gap:12px;padding:10px;border-radius:12px;text-decoration:none;color:#16203a}
#nk-s-res a[aria-selected="true"],#nk-s-res a:hover{background:#fbf3d6}
#nk-s-res img,#nk-s-res .ph{width:56px;height:56px;border-radius:10px;object-fit:cover;background:#f3efe2;flex:0 0 auto}
#nk-s-res .ph{display:flex;align-items:center;justify-content:center;font-size:1.4rem}
#nk-s-res b{display:block;font-size:1rem;line-height:1.25}
#nk-s-res small{display:block;font-size:.8rem;color:#6b7180;margin-top:2px}
#nk-s-res .pr{margin-left:auto;font-weight:900;white-space:nowrap;padding-left:8px}
#nk-s-res .empty{padding:14px 12px;line-height:1.5}
#nk-s-res a.nk-s-req{background:#16203a;color:#fff;margin:2px 0 6px}
#nk-s-res a.nk-s-req small{color:#e9dfbd}
#nk-s-res a.nk-s-req .pr{color:#f0d16a}
#nk-s-res a.nk-s-req:hover{background:#22305a}
#nk-s-res .empty a{display:inline;padding:0;color:#2563a8;font-weight:700}
#nk-s-tips{padding:8px 14px 14px;font-size:.85rem;color:#6b7180}
#nk-s-tips button{border:1px solid #e7dfc8;background:#fff;border-radius:999px;padding:6px 12px;margin:4px 6px 0 0;font:inherit;font-size:.85rem;cursor:pointer;color:#16203a}
`;
const ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.6-3.6"/></svg>';
const TIPS = ["Chairs", "Dinosaur", "Water slide", "Photo booth", "Obstacle course", "Tent", "Foam party", "Packages"];
let ov, input, res, sel = -1, current = [], lastSent = "";

function ensureUI() {
  if (ov) return;
  const st = document.createElement("style"); st.textContent = CSS; document.head.appendChild(st);
  ov = document.createElement("div");
  ov.id = "nk-s-ov"; ov.hidden = true;
  ov.setAttribute("role", "dialog"); ov.setAttribute("aria-modal", "true"); ov.setAttribute("aria-label", "Search Nova Kingdom Rentals");
  ov.innerHTML = '<div id="nk-s-box"><div id="nk-s-head">' + ICON +
    '<input id="nk-s-in" type="search" autocomplete="off" enterkeyhint="search" placeholder="Search rentals — chairs, dinosaur, water slide…" aria-label="Search rentals" aria-controls="nk-s-res">' +
    '<button id="nk-s-x" type="button" aria-label="Close search">✕</button></div><div id="nk-s-res" role="listbox"></div>' +
    '<div id="nk-s-tips">Popular: ' + TIPS.map((t) => '<button type="button">' + t + "</button>").join("") + "</div></div>";
  document.body.appendChild(ov);
  input = ov.querySelector("#nk-s-in"); res = ov.querySelector("#nk-s-res");
  ov.addEventListener("click", (e) => { if (e.target === ov) close(); });
  ov.querySelector("#nk-s-x").addEventListener("click", close);
  ov.querySelector("#nk-s-tips").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) { input.value = b.textContent; run(); input.focus(); } });
  let t = null;
  input.addEventListener("input", () => { clearTimeout(t); t = setTimeout(run, 80); });
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); move(e.key === "ArrowDown" ? 1 : -1); }
    else if (e.key === "Enter") { e.preventDefault(); const r = current[sel >= 0 ? sel : 0]; if (r) go(r.url); else { const rq = res.querySelector("a[data-req]"); if (rq) go(rq.getAttribute("href")); } }
    else if (e.key === "Escape") close();
  });
  res.addEventListener("click", (e) => { const a = e.target.closest("a[data-i], a[data-req]"); if (a) { e.preventDefault(); go(a.getAttribute("href")); } });
}

function notYet(q) {
  const qw = words(q).filter((w) => !STOP.has(w));
  if (!qw.length) return false;
  if (qw.some((w) => NOT_YET.has(w) || NOT_YET.has(stem(w)))) return true;
  // a word we don't know at all (no product, synonym or close spelling)
  return qw.some((w) => w.length >= 3 && !SYN[w] && !SYN[stem(w)] && meanings(w).every((m) => !VOCAB.has(m)));
}
function requestCard(q) {
  const href = "/contact?want=" + encodeURIComponent(q) + "&interest=" + encodeURIComponent("Not sure yet");
  return '<a class="nk-s-req" href="' + esc(href) + '" data-req="1"><span class="ph" aria-hidden="true">✨</span><span><b>Don’t see a “' + esc(q) +
    '” yet?</b><small>Tell us your event date — we might add it to our lineup before your event.</small></span><span class="pr">Request it →</span></a>';
}

function render(q) {
  sel = current.length ? 0 : -1;
  ov.querySelector("#nk-s-tips").hidden = !!q;
  if (!q) { res.innerHTML = ""; return; }
  const ask = notYet(q);
  if (!current.length) {
    sel = -1;
    res.innerHTML = requestCard(q) + '<div class="empty">Or browse <a href="/all-rentals">all rentals &amp; prices</a>.</div>';
    return;
  }
  res.innerHTML = (ask ? requestCard(q) + '<div class="empty" style="padding:6px 12px 2px;font-weight:700">Closest in our lineup now:</div>' : "") + current.map((r, i) => '<a href="' + esc(r.url) + '" data-i="' + i + '" role="option" aria-selected="' + (i === 0) + '">' +
    (r.image ? '<img src="' + esc(r.image) + '" alt="" loading="lazy">' : '<span class="ph" aria-hidden="true">' + (r.kind === "Guide" ? "📖" : r.kind === "Category" ? "🗂️" : "➜") + "</span>") +
    "<span><b>" + esc(r.name) + "</b><small>" + esc(r.kind) + "</small></span>" + (r.price ? '<span class="pr">' + esc(r.price) + "</span>" : "") + "</a>").join("");
}
function move(d) {
  if (!current.length) return;
  sel = (sel + d + current.length) % current.length;
  res.querySelectorAll("a[data-i]").forEach((a, i) => a.setAttribute("aria-selected", String(i === sel)));
  const a = res.querySelector('a[data-i="' + sel + '"]'); if (a) a.scrollIntoView({ block: "nearest" });
}
async function run() {
  const q = input.value.trim();
  await buildIndex();
  current = search(q);
  render(q);
}
function track(q) {
  if (!q || q === lastSent) return;
  lastSent = q;
  try { if (typeof window.fbq === "function") window.fbq("track", "Search", { search_string: q, content_category: "site search" }); } catch (e) {}
  try { if (typeof window.gtag === "function") window.gtag("event", "search", { search_term: q }); } catch (e) {}
}
function go(url) { track(input.value.trim()); close(); window.location.href = url; }
function open(prefill) {
  ensureUI();
  ov.hidden = false;
  document.documentElement.style.overflow = "hidden";
  if (typeof prefill === "string") input.value = prefill;
  buildIndex().then(run);
  setTimeout(() => input.focus(), 30);
}
function close() {
  if (!ov) return;
  if (input.value.trim()) track(input.value.trim());
  ov.hidden = true;
  document.documentElement.style.overflow = "";
}
window.nkOpenSearch = open;

// header button (re-added if React re-renders the header) + homepage search bar
function sync() {
  const inner = document.querySelector("header.site-header .header-inner");
  if (inner && !inner.querySelector(".nk-s-btn")) {
    const b = document.createElement("button");
    b.type = "button"; b.className = "nk-s-btn"; b.setAttribute("aria-label", "Search rentals");
    b.innerHTML = ICON + "<span>Search</span>";
    b.addEventListener("click", () => open());
    const cta = inner.querySelector(".header-cta");
    if (cta) cta.insertAdjacentElement("beforebegin", b); else inner.appendChild(b);
  }
  const home = location.pathname === "/" || location.pathname === "";
  const rows = document.getElementById("nk-home-rows");
  const bar = document.getElementById("nk-s-bar");
  if (!home) { if (bar) bar.remove(); return; }
  const strip = document.getElementById("nk-topquote");
  if ((strip || rows) && !bar) {
    const el = document.createElement("div");
    el.id = "nk-s-bar";
    el.innerHTML = '<button type="button" aria-label="Search rentals">' + ICON + "<span>Search rentals — try “chairs”, “dinosaur” or “water slide”</span></button>";
    el.querySelector("button").addEventListener("click", () => open());
    // sits just above the Get a Quote / Call strip; placed once, never moved (the strip script owns its own spot)
    if (strip) strip.insertAdjacentElement("beforebegin", el); else rows.insertAdjacentElement("beforebegin", el);
  }
}

function boot() {
  ensureStyleOnly();
  sync();
  let t = null;
  new MutationObserver(() => { if (t) return; t = setTimeout(() => { t = null; try { sync(); } catch (e) {} }, 150); })
    .observe(document.body, { childList: true, subtree: true });
  document.addEventListener("keydown", (e) => {
    if (e.key === "/" && !/input|textarea|select/i.test((document.activeElement || {}).tagName || "")) { e.preventDefault(); open(); }
  });
  document.addEventListener("click", (e) => { const a = e.target.closest("[data-nk-search]"); if (a) { e.preventDefault(); open(); } });
  // /?q=dino or /search?q=… opens the search with that text
  try { const q = new URLSearchParams(location.search).get("q"); if (q) open(q); } catch (e) {}
}
function ensureStyleOnly() {
  if (document.getElementById("nk-s-style")) return;
  const st = document.createElement("style"); st.id = "nk-s-style"; st.textContent = CSS; document.head.appendChild(st);
}

if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
else boot();
