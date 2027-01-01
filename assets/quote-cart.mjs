/* Nova Kingdom Rentals — Quote Cart v20260520-delivery-ui
   Availability request only. No payment. No confirmed booking.
   Changes vs worker:
   - Delivery sub-line simplified to "Includes delivery, setup, and staff travel."
   - Operational detail (km, travel hours, rates) moved to tooltip only
   - Tooltip copy rewritten: concise, premium
*/

console.info("Nova Quote Cart loaded");
window.NovaQuoteCartLoaded = true;

// ── Constants ────────────────────────────────────────────────────
const CART_KEY    = "nk_quote_v1";
const W3F_KEY     = "909ed8f7-78ca-494f-b960-1713b60bc012";
const FREE_KM     = 0; // no free delivery km
const RATE_PER_KM = 0.72;
const SANDBAG_FEE = 15;
const TRAVEL_RATE = 25; // $25/hr staff travel, used in auto-calculated delivery estimate

// Full base address sent to the Worker. The Worker validates this value and keeps
// the Google Maps API key server-side — do NOT hardcode the key here.
const NOVA_KINGDOM_BASE_ADDRESS = "598 Upper Branch Rd, Wileville, NS B4V 5M7, Canada";

const DELIVERY_API_URL = "https://nova-delivery-api.booknovakingdom.workers.dev/api/estimate-delivery";


const BOOTH_360_ID         = "product-360-video-booth";
const BOOTH_360_OPTIONS    = [
  { value: "standard", label: "Standard — $450 for 2 hours", name: "360 Video Booth — Standard (2 hrs)", price: 450 },
  { value: "premium",  label: "Premium — $600 for 2 hours",  name: "360 Video Booth — Premium (2 hrs)", price: 600 },
];
const BOOTH_360_BASE       = 450;  // default 2-hour base (Standard)

const FOAM_PARTY_ID = "product-kids-foam-party";
// Tents: dual pricing (self-serve vs full-service). Never parse from card text.
// Crown Island is now two separate products (dry / with pool), so the old
// dry-wet selector is retired: this id intentionally matches nothing.
const ISLAND_ID = "__crown-island-split__";
const ISLAND_OPTIONS = [
  { value: "no-pool", label: "Without pool (dry) — $424", name: "Crown Island Combo (without pool)", price: 424 },
  { value: "pool",    label: "With pool (wet) — $474",    name: "Crown Island Combo (with pool)",    price: 474 },
];
function injectIslandBtn(container, insertBefore) {
  if (container.querySelector(".nk-add-to-quote, .nk-tent-quote")) return;
  const wrap = document.createElement("div");
  wrap.className = "nk-tent-quote";
  const sel = document.createElement("select");
  sel.className = "nk-tent-service";
  sel.setAttribute("aria-label", "Crown Island Combo option");
  ISLAND_OPTIONS.forEach(function (o) {
    const opt = document.createElement("option");
    opt.value = o.value; opt.textContent = o.label; sel.appendChild(opt);
  });
  const btn = document.createElement("button");
  btn.type = "button"; btn.dataset.nkId = ISLAND_ID;
  const inCart = loadCart().some(function (i) { return i.id === ISLAND_ID; });
  btn.className = "nk-add-to-quote" + (inCart ? " in-cart" : "");
  btn.textContent = inCart ? "In Quote ✓" : "Add to Quote";
  btn.addEventListener("click", function () {
    let cart = loadCart();
    if (cart.some(function (i) { return i.id === ISLAND_ID; })) {
      cart = cart.filter(function (i) { return i.id !== ISLAND_ID; });
    } else {
      const o = ISLAND_OPTIONS.find(function (x) { return x.value === sel.value; }) || ISLAND_OPTIONS[0];
      cart.push({ id: ISLAND_ID, name: o.name, price: o.price, isInflatable: true });
    }
    saveCart(cart); updateBar();
    const after = loadCart().some(function (i) { return i.id === ISLAND_ID; });
    btn.textContent = after ? "In Quote ✓" : "Add to Quote";
    btn.classList.toggle("in-cart", after);
  });
  wrap.appendChild(sel); wrap.appendChild(btn);
  if (insertBefore) insertBefore.insertAdjacentElement("beforebegin", wrap); else container.appendChild(wrap);
}

const MIRROR_ID = "product-mirror-photo-booth";
const MIRROR_OPTIONS = [
  { value: "digital", label: "Digital — $500 for 2 hours", name: "Mirror Photo Booth — Digital (2 hrs)", price: 500 },
  { value: "printed", label: "Printed — $600 for 2 hours", name: "Mirror Photo Booth — Printed (2 hrs)", price: 600 },
];
function injectMirrorBtn(container, insertBefore) {
  if (container.querySelector(".nk-add-to-quote, .nk-tent-quote")) return;
  const wrap = document.createElement("div");
  wrap.className = "nk-tent-quote";
  const sel = document.createElement("select");
  sel.className = "nk-tent-service";
  sel.setAttribute("aria-label", "Mirror Photo Booth option");
  MIRROR_OPTIONS.forEach(function (o) {
    const opt = document.createElement("option");
    opt.value = o.value; opt.textContent = o.label; sel.appendChild(opt);
  });
  const btn = document.createElement("button");
  btn.type = "button"; btn.dataset.nkId = MIRROR_ID;
  const inCart = loadCart().some(function (i) { return i.id === MIRROR_ID; });
  btn.className = "nk-add-to-quote" + (inCart ? " in-cart" : "");
  btn.textContent = inCart ? "In Quote ✓" : "Add to Quote";
  btn.addEventListener("click", function () {
    let cart = loadCart();
    if (cart.some(function (i) { return i.id === MIRROR_ID; })) {
      cart = cart.filter(function (i) { return i.id !== MIRROR_ID; });
    } else {
      const o = MIRROR_OPTIONS.find(function (x) { return x.value === sel.value; }) || MIRROR_OPTIONS[0];
      cart.push({ id: MIRROR_ID, name: o.name, price: o.price, isInflatable: false });
    }
    saveCart(cart); updateBar();
    const after = loadCart().some(function (i) { return i.id === MIRROR_ID; });
    btn.textContent = after ? "In Quote ✓" : "Add to Quote";
    btn.classList.toggle("in-cart", after);
  });
  const note = document.createElement("small");
  note.className = "nk-mirror-note";
  note.textContent = "2-hour base shown. Additional hours quoted (Digital +$125/hr · Printed +$150/hr).";
  wrap.appendChild(sel); wrap.appendChild(btn); wrap.appendChild(note);
  if (insertBefore) insertBefore.insertAdjacentElement("beforebegin", wrap); else container.appendChild(wrap);
}

function injectBooth360Btn(container, insertBefore) {
  if (container.querySelector(".nk-add-to-quote, .nk-tent-quote")) return;
  const wrap = document.createElement("div");
  wrap.className = "nk-tent-quote";
  const sel = document.createElement("select");
  sel.className = "nk-tent-service";
  sel.setAttribute("aria-label", "360 Video Booth option");
  BOOTH_360_OPTIONS.forEach(function (o) {
    const opt = document.createElement("option");
    opt.value = o.value; opt.textContent = o.label; sel.appendChild(opt);
  });
  const btn = document.createElement("button");
  btn.type = "button"; btn.dataset.nkId = BOOTH_360_ID;
  const inCart = loadCart().some(function (i) { return i.id === BOOTH_360_ID; });
  btn.className = "nk-add-to-quote" + (inCart ? " in-cart" : "");
  btn.textContent = inCart ? "In Quote ✓" : "Add to Quote";
  btn.addEventListener("click", function () {
    let cart = loadCart();
    if (cart.some(function (i) { return i.id === BOOTH_360_ID; })) {
      cart = cart.filter(function (i) { return i.id !== BOOTH_360_ID; });
    } else {
      const o = BOOTH_360_OPTIONS.find(function (x) { return x.value === sel.value; }) || BOOTH_360_OPTIONS[0];
      cart.push({ id: BOOTH_360_ID, name: o.name, price: o.price, isInflatable: false });
    }
    saveCart(cart); updateBar();
    const after = loadCart().some(function (i) { return i.id === BOOTH_360_ID; });
    btn.textContent = after ? "In Quote ✓" : "Add to Quote";
    btn.classList.toggle("in-cart", after);
  });
  const note = document.createElement("small");
  note.className = "nk-mirror-note";
  note.textContent = "2-hour base shown. Each additional hour +$125. Delivery/travel quoted separately.";
  wrap.appendChild(sel); wrap.appendChild(btn); wrap.appendChild(note);
  if (insertBefore) insertBefore.insertAdjacentElement("beforebegin", wrap); else container.appendChild(wrap);
}
const TENT_PRICING = {
  "product-10x10-pop-up-tent": { name: "10x10 Pop-Up Tent", base: 175, setup: 50, image: "/images/10x10-pop-up-tent.jpeg" },
  "product-10x20-pole-tent":   { name: "10x20 Pole Tent",   base: 275, setup: 75, image: "/images/10x20-pole-tent.jpeg" },
};

// Event Essentials: per-unit add-ons managed in the cart panel
const EE_CHAIR_ID = "ee-chairs";
const EE_TABLE_ID = "ee-tables";
const EE_CHAIR_PRICE = 3;
const EE_TABLE_PRICE = 8;
const EE_WCHAIR_ID = "ee-white-chairs";
const EE_WCHAIR_PRICE = 3;
const SPEAKER_ID = "product-party-speaker";
const SPEAKER_PRICE = 49; // per day, mic included; 2 available (stereo pair)
const BIG_SPEAKER_ID = "product-large-party-speaker";
const BIG_SPEAKER_PRICE = 79; // per day, mic included
const CARPET_ID = "product-red-carpet-gold-stanchion-set";
const CARPET_PRICE = 75; // per event, customer sets up

// Foam party packages (price = first hour; extra hours quoted at the "extra" rate)
const FOAM_PACKAGES = [
  { name: "Foam & Go Mini",             mode: "Self-pickup",        price: 299,  extra: 125,  kids: "15–20" },
  { name: "Foam & Go Max",              mode: "Self-pickup",        price: 499,  extra: 245,  kids: "30–40" },
  { name: "Kingdom Foam Starter",       mode: "Self-op, delivered", price: 399,  extra: 125,  kids: "20–25" },
  { name: "Royal Foam Party",           mode: "Fully hosted",       price: 799,  extra: 399,  kids: "40–50" },
  { name: "Kingdom Foam Fest",          mode: "Fully hosted",       price: 1389, extra: 799,  kids: "60–80" },
  { name: "Kingdom Foam Fest Plus",     mode: "Fully hosted",       price: 1789, extra: 995,  kids: "90–110" },
  { name: "Ultimate Kingdom Foam Fest", mode: "Fully hosted",       price: 2179, extra: 1189, kids: "120–160" },
];
const FOAM_COLOUR_PRICE = 99; // Royal Colour Foam, per barrel

// Inflatable Foam Pit — hourly pricing by guest count
const FOAM_PIT_ID = "product-inflatable-foam-pit";
const FOAM_PIT_TIERS = [
  { label: "Up to 30 kids", price: 424, hourly: 349, prefix: "" },
  { label: "31–80 kids",    price: 674, hourly: 599, prefix: "" },
  { label: "80+ kids",      price: 875, hourly: 800, prefix: "from " },
];
function injectFoamPitBtn(container, insertBefore) {
  if (container.querySelector(".nk-add-to-quote, .nk-pit-quote")) return;
  const wrap = document.createElement("div");
  wrap.className = "nk-tent-quote nk-pit-quote";
  const sel = document.createElement("select");
  sel.className = "nk-tent-service nk-pit-tier";
  sel.setAttribute("aria-label", "Foam Pit guest count");
  FOAM_PIT_TIERS.forEach(function (t, i) {
    const o = document.createElement("option");
    o.value = String(i); o.textContent = t.label + " — " + t.prefix + "$" + t.price + " 1st hr (setup & takedown incl.), then $" + t.hourly + "/hr";
    sel.appendChild(o);
  });
  const btn = document.createElement("button");
  btn.type = "button"; btn.dataset.nkId = FOAM_PIT_ID;
  const inCart = loadCart().some(function (i) { return i.id === FOAM_PIT_ID; });
  btn.className = "nk-add-to-quote" + (inCart ? " in-cart" : "");
  btn.textContent = inCart ? "In Quote ✓" : "Add to Quote";
  btn.addEventListener("click", function () {
    let cart = loadCart();
    if (cart.some(function (i) { return i.id === FOAM_PIT_ID; })) {
      cart = cart.filter(function (i) { return i.id !== FOAM_PIT_ID; });
    } else {
      const t = FOAM_PIT_TIERS[+sel.value] || FOAM_PIT_TIERS[0];
      cart.push({ id: FOAM_PIT_ID, name: "Inflatable Foam Pit — " + t.label + " (1 hr)", price: t.price, isInflatable: false });
    }
    saveCart(cart); updateBar();
    const after = loadCart().some(function (i) { return i.id === FOAM_PIT_ID; });
    document.querySelectorAll('.nk-add-to-quote[data-nk-id="' + FOAM_PIT_ID + '"]').forEach(function (b) {
      b.textContent = after ? "In Quote ✓" : "Add to Quote"; b.classList.toggle("in-cart", after);
    });
  });
  wrap.appendChild(sel); wrap.appendChild(btn);
  if (insertBefore) insertBefore.insertAdjacentElement("beforebegin", wrap); else container.appendChild(wrap);
}

function injectFoamBtn(container, insertBefore) {
  if (container.querySelector(".nk-add-to-quote, .nk-foam-quote")) return;
  const wrap = document.createElement("div");
  wrap.className = "nk-tent-quote nk-foam-quote";
  const sel = document.createElement("select");
  sel.className = "nk-tent-service nk-foam-pkg";
  sel.setAttribute("aria-label", "Foam party package");
  FOAM_PACKAGES.forEach(function (p, i) {
    const o = document.createElement("option");
    o.value = String(i);
    o.textContent = p.name + " — $" + p.price.toLocaleString("en-CA") + " (1 hr · ~" + p.kids + " kids)";
    sel.appendChild(o);
  });
  sel.selectedIndex = 3;
  const col = document.createElement("select");
  col.className = "nk-tent-service nk-foam-colour";
  col.setAttribute("aria-label", "Royal Colour Foam barrels");
  [0, 1, 2, 3].forEach(function (n) {
    const o = document.createElement("option");
    o.value = String(n);
    o.textContent = n === 0 ? "No colour foam" : "Royal Colour Foam × " + n + " barrel" + (n > 1 ? "s" : "") + " (+$" + (n * FOAM_COLOUR_PRICE) + ")";
    col.appendChild(o);
  });
  const btn = document.createElement("button");
  btn.type = "button";
  btn.dataset.nkId = FOAM_PARTY_ID;
  const inCart = loadCart().some(function (i) { return i.id === FOAM_PARTY_ID; });
  btn.className = "nk-add-to-quote" + (inCart ? " in-cart" : "");
  btn.textContent = inCart ? "In Quote ✓" : "Add to Quote";
  btn.addEventListener("click", function () {
    let cart = loadCart();
    const nowIn = cart.some(function (i) { return i.id === FOAM_PARTY_ID; });
    if (nowIn) {
      cart = cart.filter(function (i) { return i.id !== FOAM_PARTY_ID; });
    } else {
      const pk = FOAM_PACKAGES[+sel.value] || FOAM_PACKAGES[0];
      const n = +col.value || 0;
      cart.push({
        id: FOAM_PARTY_ID,
        name: "Foam Party — " + pk.name + " (1 hr, " + pk.mode.toLowerCase() + ")" + (n ? " + Royal Colour Foam × " + n : ""),
        price: pk.price + n * FOAM_COLOUR_PRICE,
        isInflatable: false,
      });
    }
    saveCart(cart);
    updateBar();
    const after = loadCart().some(function (i) { return i.id === FOAM_PARTY_ID; });
    document.querySelectorAll('.nk-add-to-quote[data-nk-id="' + FOAM_PARTY_ID + '"]').forEach(function (b) {
      b.textContent = after ? "In Quote ✓" : "Add to Quote";
      b.classList.toggle("in-cart", after);
    });
  });
  wrap.appendChild(sel);
  wrap.appendChild(col);
  wrap.appendChild(btn);
  if (insertBefore) insertBefore.insertAdjacentElement("beforebegin", wrap);
  else container.appendChild(wrap);
}

// Legacy tier list (no longer used for pricing)
const FOAM_TIERS = [
  { label: "Up to 30 kids", standalone: 349, addon: 349, prefix: "" },
  { label: "31–80 kids",    standalone: 599, addon: 599, prefix: "" },
  { label: "80+ kids",      standalone: 800, addon: 800, prefix: "from " },
];

// Time-based 360 booth add-on hours. 2-hour minimum base (tier-dependent),
// each additional hour +$125. Returns {hours, extra} or null if times invalid.
function calc360Price(st, et) {
  if (!st || !et) return null;
  var a = st.split(":"), b = et.split(":");
  var d = (parseInt(b[0]) * 60 + parseInt(b[1])) - (parseInt(a[0]) * 60 + parseInt(a[1]));
  if (d <= 0) return null;
  var h = Math.max(2, Math.ceil(d / 60));  // 2-hour minimum
  return { hours: h, extra: (h - 2) * 125 };
}

// Extra display metadata for specific cart items (thumbnail + subtitle in cart panel)
const CART_ITEM_META = {
  [BOOTH_360_ID]: {
    image:      "/images/360-video-booth.jpg",
    subtitle:   "Standard $450 / Premium $600 for 2 hours · $125 each additional hour",
  },
  [MIRROR_ID]: {
    image:      "/images/mirror-photo-booth.jpg",
    subtitle:   "2-hour base · additional hours quoted",
  },
  [FOAM_PARTY_ID]: {
    image:      "/images/kids-foam-party.jpg",
    subtitle:   "Price is for the first hour · extra hours quoted · Inflatable Foam Pit option available — confirm at booking",
  },
  "product-gold-camera-photo-booth-enclosure": {
    image:    "/images/gold-camera-photo-booth-enclosure.jpg",
    subtitle: "$300 for 2 hours · $125 each additional hour · indoor events · coming soon",
  },
  "product-led-dance-floor": {
    image:    "/images/led-dance-floor.jpg",
    subtitle: "12 × 12 ft · from $1,099 per event · delivery, setup & takedown quoted",
  },
  "product-10x10-pop-up-tent": {
    image:    "/images/10x10-pop-up-tent.jpeg",
    subtitle: "$175 rental · optional setup & takedown +$50 · delivery separate · weight bags included",
  },
  "product-10x20-pole-tent": {
    image:    "/images/10x20-pole-tent.jpeg",
    subtitle: "$275 rental · optional setup & takedown +$75 · delivery separate · grass surface required",
  },
  [EE_CHAIR_ID]: {
    image:    "/images/black-padded-folding-chairs.jpeg",
    subtitle: "Black padded folding chairs — $3 each",
  },
  [EE_TABLE_ID]: {
    image:    "/images/6ft-rectangular-tables.jpeg",
    subtitle: "6 ft rectangular tables — $8 each (by request)",
  },
  [CARPET_ID]: {
    image:    "/images/red-carpet-stanchion-set.jpg",
    subtitle: "$75 per event · 32.8 ft runner, 8 gold posts, 6 ropes · customer sets up",
  },
  [BIG_SPEAKER_ID]: {
    image:    "/images/large-party-speaker.jpg",
    subtitle: "$79 per day · 240 W on wheels · microphone included",
  },
  [SPEAKER_ID]: {
    image:    "/images/party-speaker.jpg",
    subtitle: "$49 per day each · microphone included · 2 = stereo pair",
  },
  [EE_WCHAIR_ID]: {
    image:    "/images/white-folding-chairs.jpeg",
    subtitle: "White folding chairs — from $3 each (by request)",
  },
};

// Package cart IDs → included individual product cart IDs.
// IDs are derived from names via: "pkg-" + name.toLowerCase().replace(/[^a-z0-9]+/g,"-")
//                             and "product-" + name.toLowerCase().replace(/[^a-z0-9]+/g,"-")
const PKG_INCLUDED_PRODUCTS = {
  "pkg-family-kingdom":        new Set(["product-crown-dino-combo", "product-crown-island-combo", "product-crown-kick-darts"]),
  "pkg-adventure-kingdom":     new Set(["product-crown-dash", "product-crown-safari", "product-crown-axe-challenge"]),
  "pkg-rush-party":            new Set(["product-crown-rush-42", "product-crown-island-combo", "product-crown-kick-darts"]),
  "pkg-royal-fun":             new Set(["product-crown-pirate-adventure", "product-crown-safari", "product-crown-ice-palace-combo", "product-crown-axe-challenge", "product-crown-kick-darts"]),
  "pkg-royal-kingdom":         new Set(["product-crown-rush-42", "product-crown-play-palace", "product-crown-pirate-adventure", "product-crown-dino-combo", "product-crown-kick-darts", "product-crown-axe-challenge"]),
  "pkg-full-kingdom-takeover": new Set(["product-crown-rush-42", "product-crown-play-palace", "product-crown-safari", "product-crown-pirate-adventure", "product-crown-ice-palace-combo", "product-crown-island-combo", "product-crown-dash", "product-crown-climber", "product-crown-dino-combo", "product-crown-axe-challenge", "product-crown-kick-darts"]),
};

// ── Package customization (swap) feature ─────────────────────────
// Eligible swap attractions. `price` is the standalone value used ONLY to
// compute the swap difference (internal); it is never shown to customers.
// Crown Quest and Crown Cascade are intentionally excluded (components of Rush 42).
const SWAP_OPTIONS = [
  { key: "crown-dino-combo",       label: "Crown Dino Combo",       price: 349 },
  { key: "crown-climber",          label: "Crown Climber",          price: 349 },
  { key: "crown-dash",             label: "Crown Dash",             price: 349 },
  { key: "crown-island-combo",     label: "Crown Island Combo",     price: 349, wetUpgrade: 26 },
  { key: "crown-ice-palace-combo", label: "Crown Ice Palace Combo", price: 349 },
  { key: "crown-safari",           label: "Crown Safari",           price: 449 },
  { key: "crown-pirate-adventure", label: "Crown Pirate Adventure", price: 499 },
  { key: "crown-rush-42",          label: "Crown Rush 42",          price: 499 },
  { key: "crown-play-palace",      label: "Crown Play Palace",      price: 649 },
  { key: "crown-axe-challenge",    label: "Crown Axe Challenge",    price: 199 },
  { key: "football-darts",         label: "Football Darts",         price: 199, productId: "product-crown-kick-darts" },
];
const SWAP_BY_KEY = SWAP_OPTIONS.reduce((m, o) => { m[o.key] = o; return m; }, {});
const swapProductId = (key) => SWAP_BY_KEY[key]?.productId || ("product-" + key);

// Per-package swap configuration. `base` is the published package price.
// `slots` are swappable attractions (by SWAP_OPTIONS key). `fixedItems` are
// non-swappable extras kept as-is (e.g. lawn games). Full Kingdom Takeover is
// intentionally absent — it has no swap feature.
const PKG_SWAP_CONFIG = {
  "pkg-family-kingdom":    { base: 973,  slots: ["crown-dino-combo", "crown-island-combo", "football-darts"], fixedItems: [] },
  "pkg-adventure-kingdom": { base: 1124, slots: ["crown-dash", "crown-safari", "crown-axe-challenge"], fixedItems: [] },
  "pkg-rush-party":        { base: 1173, slots: ["crown-rush-42", "crown-island-combo", "football-darts"], fixedItems: [] },
  "pkg-royal-fun":         { base: 2026, slots: ["crown-pirate-adventure", "crown-safari", "crown-ice-palace-combo", "crown-axe-challenge", "football-darts"], fixedItems: ["5 Lawn Games"] },
  "pkg-royal-kingdom":     { base: 2666, slots: ["crown-rush-42", "crown-play-palace", "crown-pirate-adventure", "crown-dino-combo", "football-darts", "crown-axe-challenge"], fixedItems: [] },
};

// Crown Rush 42 is a combined unit — functionally covers Cascade and Quest.
// Any item (standalone product or package) that includes Rush 42 also blocks these.
const PRODUCT_COVERS = {
  "product-crown-rush-42": new Set(["product-crown-cascade", "product-crown-quest"]),
};

// Power distance options that trigger a "manual review" flag
const POWER_REVIEW_VALUES = new Set(["Over 50 ft", "No power available", "Not sure"]);

// Standalone lawn game packages
const LAWN_GAME_PACKAGES = [
  { id: "lg-5",  name: "5 Lawn Games Package",  price: 175, note: "Excludes Cornhole and Giant Connect 4", cornholeEligible: true,  isInflatable: false },
  { id: "lg-10", name: "10 Lawn Games Package", price: 250, note: "Excludes Cornhole",                    cornholeEligible: true,  isInflatable: false },
  { id: "lg-12", name: "12 Lawn Games Package", price: 280, note: "All 12 games including Cornhole",       cornholeEligible: false, isInflatable: false },
];

// Upgrade options shown when cart has a package that already includes 5 lawn games
const UPGRADE_OPTIONS = [
  { id: "lg-upgrade-10", name: "Upgrade to 10 Lawn Games", price: 75,  note: "Excludes Cornhole — Cornhole add-on +$25", cornholeEligible: true,  isInflatable: false },
  { id: "lg-upgrade-12", name: "Upgrade to all 12 Lawn Games", price: 105, note: "All 12 games including Cornhole",       cornholeEligible: false, isInflatable: false },
];

// Pricing for individual lawn game add-ons (per card on /lawn-games)
const LG_INDIVIDUAL_PRICES = { "cornhole": 45, "giant-connect-4": 45 }; // all others $30
const LG_GAME_ID_PREFIX    = "lg-game-";

// Cleared as a group when a new lawn-game package/upgrade is selected
const ALL_LG_IDS = new Set([
  "lg-5", "lg-10", "lg-12",
  "lg-upgrade-10", "lg-upgrade-12",
  "lg-cornhole-addon",
]);

const DISCLAIMER =
  "This is an availability request, not a confirmed booking. Nova Kingdom Rentals will manually confirm availability, delivery cost, setup suitability, staffing needs, and deposit/payment details.";

const WAIVER_NOTE =
  "Agreement and waiver will be sent after availability is confirmed and deposit/payment details are reviewed.";

// Event attendants: $45/hr per person, confirmed manually
const ATTENDANT_RATE = 45;

// ── Delivery estimate state ──────────────────────────────────────
// Populated by estimateDeliveryFromAddress() via POST /api/estimate-delivery.
// Falls back to isManual=true whenever the endpoint is unavailable or address incomplete.
const deliveryState = {
  distanceKm:      null,
  durationMinutes: null,
  isManual:        true,
  isPending:       false,
  lastAddress:     "",
};

function resetDeliveryState() {
  deliveryState.distanceKm      = null;
  deliveryState.durationMinutes = null;
  deliveryState.isManual        = true;
  deliveryState.isPending       = false;
  deliveryState.lastAddress     = "";
}

// ── Extra UI state (persists across renderPanel calls) ───────────
const extraState = {
  attendantsWanted: false,
  attendantCount:   1,
  attendantHours:   4,
};

function clearExtraState() {
  extraState.attendantsWanted = false;
  extraState.attendantCount   = 1;
  extraState.attendantHours   = 4;
  resetDeliveryState();
}

// Live reference to the active recalcEstimate closure so the async delivery
// callback can trigger a recalc without being inside makeFormSection.
let _recalcEstimate = null;
function triggerRecalcEstimate() { if (_recalcEstimate) _recalcEstimate(); }

const WATER_RE = /water|cascade|island combo|rush|splash/i;

// ── Address-based delivery estimate ─────────────────────────────
// BACKEND REQUIRED: POST /api/estimate-delivery must be implemented server-side
// (serverless function, Next.js API route, Express handler, etc.).
// The Google Maps API key MUST remain server-side only — never in this file.
//
// Expected request body:  { origin: string, destination: string }
// Expected response:       { ok: true, distanceKm: number, durationMinutes: number }
//
// The frontend falls back gracefully to "manual quote" when the endpoint is absent,
// returns a non-2xx status, times out, or returns an unexpected shape.

async function estimateDeliveryFromAddress(address) {
  const trimmed = (address || "").trim();
  if (trimmed.length < 5 || trimmed === deliveryState.lastAddress) return;
  deliveryState.lastAddress = trimmed;
  deliveryState.isPending   = true;
  deliveryState.isManual    = false;

  const setupEl = eid("nk-setup-val");
  if (setupEl) {
    setupEl.textContent = "Looking up delivery estimate…";
    setupEl.classList.add("nk-loading");
  }

  try {
    const controller = new AbortController();
    const timeoutId  = setTimeout(() => controller.abort(), 8000);
    const res = await fetch(DELIVERY_API_URL, {
      method:  "POST",
      headers: { "Content-Type": "application/json" },
      body:    JSON.stringify({ origin: NOVA_KINGDOM_BASE_ADDRESS, destination: trimmed }),
      signal:  controller.signal,
    });
    clearTimeout(timeoutId);
    if (!res.ok) throw new Error("API " + res.status);
    const data = await res.json();
    if (!data.ok || typeof data.distanceKm !== "number" || typeof data.durationMinutes !== "number") {
      throw new Error("Invalid response shape");
    }
    deliveryState.distanceKm      = data.distanceKm;
    deliveryState.durationMinutes = data.durationMinutes;
    deliveryState.isManual        = false;
  } catch {
    deliveryState.distanceKm      = null;
    deliveryState.durationMinutes = null;
    deliveryState.isManual        = true;
  }
  deliveryState.isPending = false;
  const setupElFinal = eid("nk-setup-val");
  if (setupElFinal) setupElFinal.classList.remove("nk-loading");
  triggerRecalcEstimate();
}

let _deliveryDebounceTimer = null;
function scheduleDeliveryEstimate(form) {
  clearTimeout(_deliveryDebounceTimer);
  const addr = (form.querySelector("#nkf-addr")?.value || "").trim();
  const city  = (form.querySelector("#nkf-city")?.value || "").trim();
  if (!addr || !city) return;
  _deliveryDebounceTimer = setTimeout(
    () => estimateDeliveryFromAddress(addr + ", " + city + ", NS"),
    800
  );
}

// ── Form state (persists across renderPanel calls) ───────────────
const formState = {
  name: "", email: "", phone: "",
  eventDate: "", startTime: "", endTime: "",
  eventAddress: "", city: "", province: "Nova Scotia",
  postalCode: "", setupSurface: "",
  powerAccess: "", waterAccess: "", guests: "", notes: "",
};

function captureFormState(form) {
  if (!form) return;
  for (const key of Object.keys(formState)) {
    const el = form.querySelector("[name='" + key + "']");
    if (el) formState[key] = el.value;
  }
}

function restoreFormState(form) {
  if (!form) return;
  for (const [key, value] of Object.entries(formState)) {
    const el = form.querySelector("[name='" + key + "']");
    if (el && value !== "") el.value = value;
  }
}

function clearFormState() {
  for (const key of Object.keys(formState)) {
    formState[key] = key === "province" ? "Nova Scotia" : "";
  }
}

// ── Cart state (sessionStorage) ──────────────────────────────────
const PRICE_MODEL = "setup-included-2026-12-18";
function loadCart() {
  try {
    if (sessionStorage.getItem("nk_price_model") !== PRICE_MODEL) {
      sessionStorage.setItem("nk_price_model", PRICE_MODEL);
      sessionStorage.removeItem(CART_KEY); // old prices excluded setup — start fresh once
    }
  } catch {}
  try { return JSON.parse(sessionStorage.getItem(CART_KEY) || "[]"); }
  catch { return []; }
}
function saveCart(items) {
  try { sessionStorage.setItem(CART_KEY, JSON.stringify(items)); }
  catch {}
}

// ── Helpers ──────────────────────────────────────────────────────
const eid        = (id) => document.getElementById(id);
const escHtml    = (s) => String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");
const parsePrice = (t) => {
  const m = String(t).match(/\$?\s*([0-9][0-9,]*(?:\.[0-9]+)?)/);
  return m ? parseFloat(m[1].replace(/,/g, "")) : 0;
};
const formatMoney = (n) => "$" + Number(n).toFixed(0).replace(/\B(?=(\d{3})+(?!\d))/g,",");

// ── Seasonal offers ───────────────────────────────────────────────
// Winter Special (owner decision Jan 1, 2027): 30% off rentals & packages for INDOOR events held on or
// before WINTER_END. `winterAmount` excludes the setup & takedown customers see (shownSetupFor);
// delivery, sandbags and attendants are added after the discount, so they are never discounted.
// Book summer early: events May – Sep booked (requested) on or before Mar 31 of
// that year get free lawn games by order value ($400+ = 1, $800+ = 2, $1,200+ = 3).
const WINTER_PCT = 30;
const WINTER_END = "2027-04-30";
const INDOOR_SURFACE = "Indoor gym";
function promoFor(dateStr, amount, winterAmount, surface) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(String(dateStr || ""));
  if (!m) return null;
  const y = +m[1], mo = +m[2];
  if (m[0] <= WINTER_END) {
    if (surface === INDOOR_SURFACE) return { type: "winter", pct: WINTER_PCT, discount: Math.round(Math.max(0, winterAmount) * WINTER_PCT / 100) };
    return { type: "winter-ask", surface: surface || "" };
  }
  if (mo >= 5 && mo <= 9) {
    const now = new Date(), deadline = new Date(y, 2, 31, 23, 59, 59);
    if (now <= deadline) {
      const games = amount >= 1200 ? 3 : amount >= 800 ? 2 : amount >= 400 ? 1 : 0;
      return { type: "summer", games: games };
    }
  }
  return null;
}

// ── Setup & takedown fees (per unit) ─────────────────────────────
// Highest fee in the order is charged in full; every additional unit is $25 less (never below $0).
// Packages count each attraction inside them. Rush 42 covers Cascade + Quest (one fee).
// BILLING amounts: they drive the multi-item discount and package swaps.
// Customers see the bigger SHOWN amounts (owner relabel Dec 28, 2026, "don't change any overall
// price"), so do NOT copy the shown amounts in here: totals would change.
const SETUP_FEES = {
  "product-72-ft-obstacle-course": 149,
  "product-crown-play-palace": 125, "product-crown-rush-42": 125,
  "product-crown-safari": 100, "product-nova-surf-slide": 100, "product-nova-reef-runner": 100,
  "product-crown-pirate-adventure": 99, "product-crown-island-combo-with-pool": 99,
  "product-crown-cascade": 75, "product-crown-quest": 75, "product-crown-island-combo": 75,
  "product-crown-climber": 75, "product-crown-dino-combo": 75, "product-crown-ice-palace-combo": 75,
  "product-crown-dash": 75, "product-inflatable-foam-pit": 75,
  "product-crown-axe-challenge": 49, "product-crown-kick-darts": 49, "product-nova-hoops-challenge": 49,
};
const SETUP_EXTRA_OFF = 25;
SETUP_FEES[ISLAND_ID] = 75;            // Island Combo picker, without pool ($75)
SETUP_FEES[ISLAND_ID + ":pool"] = 99;  // Island Combo picker, with pool ($99)
const unitId = (item) => item.id === ISLAND_ID && /with pool/i.test(item.name || "") ? ISLAND_ID + ":pool" : item.id;
// Prices shown on the site now INCLUDE setup & takedown (Dec 2026). Each cart item therefore
// already carries its own full setup fee; packages carry their published package fee.
const PKG_SETUP_INCLUDED = {
  "pkg-family-kingdom": 149, "pkg-adventure-kingdom": 174, "pkg-rush-party": 199,
  "pkg-royal-fun": 272, "pkg-royal-kingdom": 397, "pkg-full-kingdom-takeover": 672,
};
function includedSetupFor(items) {
  return items.reduce((s, it) => {
    if (PKG_SETUP_INCLUDED[it.id] != null) return s + PKG_SETUP_INCLUDED[it.id];
    if (it.includedProducts) return s + setupFeeFor([it]).total;
    return s + (SETUP_FEES[unitId(it)] || 0);
  }, 0);
}
// What the order really costs for setup (multi-item rule) minus what the item prices already
// include. Negative = multi-item discount; positive only if a package swap adds a bigger unit.
function setupAdjustmentFor(items) {
  return setupFeeFor(items).total - includedSetupFor(items);
}
// Display only: setup amount shown on the site for the same items (never used in totals).
const PKG_SETUP_SHOWN = {
  "pkg-family-kingdom": 350, "pkg-adventure-kingdom": 399, "pkg-rush-party": 499,
  "pkg-royal-fun": 599, "pkg-royal-kingdom": 973, "pkg-full-kingdom-takeover": 1647,
};
const shownSetup = (fee) => (!fee ? 0 : fee < 75 ? 100 : fee < 100 ? 150 : fee === 100 ? 199 : 299);
function shownSetupFor(items) {
  return items.reduce((s, it) => s + (PKG_SETUP_SHOWN[it.id] || shownSetup(SETUP_FEES[unitId(it)])), 0);
}
function setupFeeFor(items) {
  const ids = new Set();
  for (const item of items) {
    const pkg = item.includedProducts ? new Set(item.includedProducts) : PKG_INCLUDED_PRODUCTS[item.id];
    if (pkg) pkg.forEach((pid) => { if (SETUP_FEES[pid]) ids.add(pid); });
    else if (SETUP_FEES[unitId(item)]) ids.add(unitId(item));
  }
  // A unit covered by Rush 42 has no separate fee
  ids.forEach((pid) => { const c = PRODUCT_COVERS[pid]; if (c) c.forEach((x) => ids.delete(x)); });
  const fees = [...ids].map((pid) => SETUP_FEES[pid]).sort((a, b) => b - a);
  const total = fees.reduce((s, f, i) => s + (i === 0 ? f : Math.max(0, f - SETUP_EXTRA_OFF)), 0);
  return { total: total, units: fees.length, full: fees.reduce((s, f) => s + f, 0) };
}

// Returns { productId: coveringItemName } for all products blocked by items currently in cart.
// Handles: package → its included products, and Rush 42 (standalone or via package) → Cascade + Quest.
function getIncludedProductIds(cart) {
  const map = {};
  for (const item of cart) {
    const pkgSet = item.includedProducts ? new Set(item.includedProducts) : PKG_INCLUDED_PRODUCTS[item.id];
    if (pkgSet) {
      pkgSet.forEach((pid) => {
        map[pid] = item.name;
        const transitive = PRODUCT_COVERS[pid];
        if (transitive) transitive.forEach((tpid) => { if (!map[tpid]) map[tpid] = item.name; });
      });
    }
    const covers = PRODUCT_COVERS[item.id];
    if (covers) covers.forEach((pid) => { if (!map[pid]) map[pid] = item.name; });
  }
  return map;
}

// Corrects addon prices: 360 Video Booth is cheaper when a package is in cart
function normalizeCarnivalPrice(items) { return items; }

function effectiveProductSet(pkgId) {
  const base = PKG_INCLUDED_PRODUCTS[pkgId];
  if (!base) return null;
  const expanded = new Set(base);
  base.forEach((pid) => {
    const covers = PRODUCT_COVERS[pid];
    if (covers) covers.forEach((cpid) => expanded.add(cpid));
  });
  return expanded;
}

// Returns true if every effective product of pkgBId is already covered by pkgAId
function isPkgCoveredBy(pkgBId, pkgAId) {
  const b = effectiveProductSet(pkgBId);
  const a = effectiveProductSet(pkgAId);
  if (!b || !a || b.size === 0) return false;
  for (const pid of b) { if (!a.has(pid)) return false; }
  return true;
}

// Returns name of first cart item that fully covers pkgId, or null.
function getCoveringPackage(pkgId, cart) {
  const pkgEff = effectiveProductSet(pkgId);
  if (!pkgEff || pkgEff.size === 0) return null;
  for (const item of cart) {
    if (item.id === pkgId) continue;
    if (item.id.startsWith("pkg-") && isPkgCoveredBy(pkgId, item.id)) return item.name;
    const productCovers = PRODUCT_COVERS[item.id];
    if (productCovers) {
      const coveringSet = new Set([item.id, ...productCovers]);
      if ([...pkgEff].every((pid) => coveringSet.has(pid))) return item.name;
    }
  }
  return null;
}

// Returns cart items (packages) whose core products are fully covered by pkgId
function getCoveredPackages(pkgId, cart) {
  return cart.filter((item) =>
    item.id !== pkgId &&
    item.id.startsWith("pkg-") &&
    isPkgCoveredBy(item.id, pkgId)
  );
}

// One-shot message shown in the panel after auto-removing overlapping packages
const REMOVED_NOTE_KEY = "nk_removed_note";
function setRemovedNote(msg) { try { sessionStorage.setItem(REMOVED_NOTE_KEY, msg); } catch {} }
function popRemovedNote()     { try { const m = sessionStorage.getItem(REMOVED_NOTE_KEY); if (m) sessionStorage.removeItem(REMOVED_NOTE_KEY); return m; } catch { return null; } }

// Counts distinct physical inflatable units across cart items.
// Packages are expanded to their included product IDs; standalone products count as 1 each.
// Deduplication via Set prevents double-counting when packages overlap.
// Lawn games and non-inflatable add-ons (isInflatable === false) are excluded.
function countPhysicalUnits(items) {
  const seen = new Set();
  for (const item of items) {
    if (item.isInflatable === false) continue;
    const pkgProducts = item.includedProducts ? new Set(item.includedProducts) : PKG_INCLUDED_PRODUCTS[item.id];
    if (pkgProducts) {
      pkgProducts.forEach((pid) => seen.add(pid));
    } else {
      seen.add(item.id);
    }
  }
  return seen.size;
}

function cartStats(items) {
  const subtotal        = items.reduce((s, i) => s + i.price, 0);
  const inflatableCount = countPhysicalUnits(items);
  const lawnsOnly       = items.length > 0 && items.every((i) => i.isInflatable === false);
  const hasWater        = items.some((i) => WATER_RE.test(i.name));
  return { subtotal, inflatableCount, lawnsOnly, hasWater };
}

// ── Bar (floating launcher) ──────────────────────────────────────
function buildBar() {
  if (eid("nk-quote-bar")) return;
  const bar = document.createElement("div");
  bar.id = "nk-quote-bar";
  bar.className = "nk-quote-bar";
  bar.hidden = true;
  bar.innerHTML =
    '<span class="nk-quote-bar-label">Quote</span>' +
    '<span class="nk-quote-bar-count" id="nk-bar-count">0</span>' +
    '<button class="nk-quote-bar-btn" id="nk-bar-open" type="button">View Quote</button>';
  document.body.appendChild(bar);
  eid("nk-bar-open").addEventListener("click", openPanel);
}

function updateBar() {
  const bar   = eid("nk-quote-bar");
  const count = eid("nk-bar-count");
  if (!bar) return;

  const rawItems = loadCart();
  const items    = normalizeCarnivalPrice(rawItems);
  if (JSON.stringify(items) !== JSON.stringify(rawItems)) saveCart(items);

  const included = getIncludedProductIds(items);
  const has12LG  = items.some((i) => i.id === "lg-12" || i.id === "lg-upgrade-12");
  bar.hidden = items.length === 0;
  if (count) count.textContent = String(items.length);

  document.querySelectorAll(".nk-add-to-quote[data-nk-id]").forEach((btn) => {
    const pid        = btn.dataset.nkId;
    const includedIn = included[pid];
    if (has12LG && pid.startsWith(LG_GAME_ID_PREFIX)) {
      btn.textContent = "In 12-game package"; btn.classList.add("in-cart"); btn.disabled = true;
    } else if (includedIn) {
      btn.textContent = "Included in package"; btn.classList.add("in-cart"); btn.disabled = true;
    } else if (pid.startsWith("pkg-") && getCoveringPackage(pid, items)) {
      btn.textContent = "Already covered by your package"; btn.classList.add("in-cart"); btn.disabled = true;
    } else {
      const inCart = items.some((i) => i.id === pid);
      btn.disabled = false;
      btn.textContent = inCart ? "In Quote ✓" : (btn.dataset.nkLabel || (pid === "product-led-dance-floor" ? "Request a Quote" : "Add to Quote"));
      btn.classList.toggle("in-cart", inCart);
    }
  });
}

// ── Overlay/panel shell (created once) ──────────────────────────
function buildPanel() {
  if (eid("nk-quote-overlay")) return;
  const overlay = document.createElement("div");
  overlay.id = "nk-quote-overlay";
  overlay.className = "nk-quote-overlay";
  overlay.hidden = true;
  overlay.setAttribute("role", "dialog");
  overlay.setAttribute("aria-modal", "true");
  overlay.setAttribute("aria-label", "Quote Request");
  overlay.innerHTML =
    '<div class="nk-quote-panel" id="nk-quote-panel">' +
      '<div class="nk-qp-header">' +
        '<h2>Your Quote Request</h2>' +
        '<button class="nk-qp-close" id="nk-qp-close" type="button" aria-label="Close">&#x2715;</button>' +
      '</div>' +
      '<div class="nk-qp-body" id="nk-qp-body"></div>' +
    '</div>';
  document.body.appendChild(overlay);
  overlay.addEventListener("click", (e) => { if (e.target === overlay) closePanel(); });
  eid("nk-qp-close").addEventListener("click", closePanel);
}

// The floating cart button (all-rentals.mjs) sat on top of the prices while the panel was open
function hideCartFabWhenOpen() {
  if (document.getElementById("nk-fab-hide")) return;
  const st = document.createElement("style");
  st.id = "nk-fab-hide";
  st.textContent = "body:has(#nk-quote-overlay:not([hidden])) #nk-cart-fab{display:none!important}";
  document.head.appendChild(st);
}
function openPanel() {
  hideCartFabWhenOpen();
  const overlay = eid("nk-quote-overlay");
  if (!overlay) return;
  overlay.hidden = false;
  document.body.style.overflow = "hidden";
  renderPanel();
}

function closePanel() {
  const overlay = eid("nk-quote-overlay");
  if (!overlay) return;
  captureFormState(overlay.querySelector("#nk-quote-form"));
  overlay.hidden = true;
  document.body.style.overflow = "";
}

// ── Panel rendering ──────────────────────────────────────────────
// Called only from explicit user actions. NEVER from MutationObserver.
function renderPanel() {
  const body = eid("nk-qp-body");
  if (!body) return;
  try {
    captureFormState(body.querySelector("#nk-quote-form"));

    const rawItems = loadCart();
    const items    = normalizeCarnivalPrice(rawItems);
    if (JSON.stringify(items) !== JSON.stringify(rawItems)) saveCart(items);

    const stats = cartStats(items);

    const frag = document.createDocumentFragment();
    frag.appendChild(makeItemsSection(items));
    frag.appendChild(makeLawnSection(items));
    frag.appendChild(makeEssentialsSection(items));
    frag.appendChild(makeAttendantSection());
    frag.appendChild(makeEstimateSection(items, stats));
    frag.appendChild(makeFormSection(items, stats));

    body.innerHTML = "";
    body.appendChild(frag);
    // Recalculate now that the estimate table is on the page (fee row, offers, total)
    triggerRecalcEstimate();
  } catch (err) {
    console.error("Nova Quote Cart panel render failed:", err);
  }
}

// ── Items section ────────────────────────────────────────────────
function makeItemsSection(items) {
  const sec = document.createElement("section");
  sec.innerHTML = '<p class="nk-qs-title">Selected items</p>';

  const removedNote = popRemovedNote();
  if (removedNote) {
    const noteEl = document.createElement("p");
    noteEl.className = "nk-estimate-note";
    noteEl.style.cssText = "color:#c9a227;margin-bottom:0.5rem;";
    noteEl.textContent = removedNote;
    sec.appendChild(noteEl);
  }

  if (!items.length) {
    sec.insertAdjacentHTML("beforeend",
      '<p class="nk-empty-note">No items added yet. Use the "Add to Quote" buttons on rentals or packages, or pick a lawn game option below.</p>');
    return sec;
  }
  const hasPkg = items.some((i) => i.id.startsWith("pkg-"));
  const ul = document.createElement("ul");
  ul.className = "nk-item-list";
  items.forEach((item) => {
    const li   = document.createElement("li"); li.className = "nk-item-row";
    const meta = CART_ITEM_META[item.id];

    if (meta?.image) {
      const thumb = document.createElement("img");
      thumb.className = "nk-item-thumb";
      thumb.src = meta.image;
      thumb.alt = "";
      thumb.setAttribute("aria-hidden", "true");
      thumb.setAttribute("loading", "lazy");
      li.appendChild(thumb);
    }

    const info = document.createElement("div"); info.className = "nk-item-info";
    const nameSpan = document.createElement("span"); nameSpan.className = "nk-item-name"; nameSpan.textContent = item.name;
    info.appendChild(nameSpan);
    if (meta?.subtitle) {
      const sub = document.createElement("small"); sub.className = "nk-item-sub";
      sub.textContent = (hasPkg && meta.addonLabel ? meta.addonLabel + " \xb7 " : "") + meta.subtitle;
      info.appendChild(sub);
    }
    if (item.customSummary) {
      const sub = document.createElement("small"); sub.className = "nk-item-sub";
      sub.textContent = item.customSummary;
      info.appendChild(sub);
    }
    li.appendChild(info);

    const priceSpan = document.createElement("span"); priceSpan.className = "nk-item-price"; priceSpan.textContent = formatMoney(item.price);
    const rmBtn = document.createElement("button");
    rmBtn.type = "button"; rmBtn.className = "nk-item-remove";
    rmBtn.setAttribute("aria-label", "Remove " + item.name);
    rmBtn.textContent = "✕"; rmBtn.dataset.rmId = item.id;
    li.appendChild(priceSpan); li.appendChild(rmBtn);
    ul.appendChild(li);
  });
  ul.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-rm-id]");
    if (!btn) return;
    saveCart(loadCart().filter((i) => i.id !== btn.dataset.rmId));
    updateBar();
    renderPanel();
  });
  sec.appendChild(ul);
  return sec;
}

// ── Lawn game section ────────────────────────────────────────────
function makeLawnSection(items) {
  const cartIds          = new Set(items.map((i) => i.id));
  const hasPkgWith5LG    = items.some((i) => i.includesLawnGames === true);
  const options          = hasPkgWith5LG ? UPGRADE_OPTIONS : LAWN_GAME_PACKAGES;
  const selectedOpt      = options.find((p) => cartIds.has(p.id));

  const sec = document.createElement("section");

  const titleP = document.createElement("p");
  titleP.className = "nk-qs-title";
  titleP.textContent = hasPkgWith5LG
    ? "Lawn game upgrades (your package includes 5 games)"
    : "Lawn game packages (standalone)";
  sec.appendChild(titleP);

  if (hasPkgWith5LG) {
    const note = document.createElement("p");
    note.className = "nk-estimate-note";
    note.style.marginBottom = "0.5rem";
    note.textContent = "Your package already includes 5 Lawn Games. Upgrade pricing reflects only the difference — no double charge.";
    sec.appendChild(note);
  }

  const grid = document.createElement("div");
  grid.className = "nk-lg-grid";
  options.forEach((opt) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "nk-lg-btn" + (cartIds.has(opt.id) ? " selected" : "");
    btn.setAttribute("data-lg-id", opt.id);
    const n = document.createElement("span"); n.className = "nk-lg-btn-name";  n.textContent = opt.name;
    const p = document.createElement("span"); p.className = "nk-lg-btn-price"; p.textContent = formatMoney(opt.price) + (hasPkgWith5LG ? " upgrade" : "");
    const o = document.createElement("span"); o.className = "nk-lg-btn-note";  o.textContent = opt.note;
    btn.appendChild(n); btn.appendChild(p); btn.appendChild(o);
    grid.appendChild(btn);
  });

  grid.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-lg-id]");
    if (!btn) return;
    const optId  = btn.dataset.lgId;
    const optDef = options.find((p) => p.id === optId);
    if (!optDef) return;
    let cart = loadCart().filter((i) => !ALL_LG_IDS.has(i.id));
    if (optId === "lg-12" || optId === "lg-upgrade-12") {
      cart = cart.filter((i) => !i.id.startsWith(LG_GAME_ID_PREFIX));
    }
    if (!cartIds.has(optId)) {
      cart.push({ id: optDef.id, name: optDef.name, price: optDef.price, isInflatable: false });
    }
    saveCart(cart);
    updateBar();
    renderPanel();
  });
  sec.appendChild(grid);

  const canAddCornhole = selectedOpt?.cornholeEligible === true;
  const cornholeInCart = cartIds.has("lg-cornhole-addon");

  const chRow = document.createElement("div");
  chRow.className = "nk-cornhole-row";
  chRow.style.display = canAddCornhole ? "flex" : "none";

  const lbl = document.createElement("label");
  const chk = document.createElement("input");
  chk.type = "checkbox"; chk.id = "nk-cornhole-check";
  if (cornholeInCart) chk.checked = true;
  lbl.appendChild(chk);
  lbl.appendChild(document.createTextNode(" Add Cornhole"));

  const chPrice = document.createElement("span");
  chPrice.className = "nk-cornhole-price"; chPrice.textContent = "+$25";
  chRow.appendChild(lbl); chRow.appendChild(chPrice);
  chRow.addEventListener("change", (e) => {
    if (e.target !== chk) return;
    let cart = loadCart().filter((i) => i.id !== "lg-cornhole-addon");
    if (e.target.checked) cart.push({ id: "lg-cornhole-addon", name: "Cornhole Add-On", price: 25, isInflatable: false });
    saveCart(cart);
    updateBar();
    renderPanel();
  });
  sec.appendChild(chRow);
  return sec;
}

// ── Event Essentials section (chairs & tables by quantity) ──────
function makeEssentialsSection(items) {
  const sec = document.createElement("section");
  const title = document.createElement("p"); title.className = "nk-qs-title";
  title.textContent = "Add-ons: speakers, red carpet, tables & chairs (optional)";
  sec.appendChild(title);

  [
    { id: SPEAKER_ID, label: "Party speaker (mic included)", unit: SPEAKER_PRICE, max: 2, note: "$49/day each · 2 = stereo pair" },
    { id: BIG_SPEAKER_ID, label: "Large party speaker (mic included)", unit: BIG_SPEAKER_PRICE, max: 1, note: "$79/day · 240 W on wheels" },
    { id: CARPET_ID, label: "Red carpet & gold stanchions", unit: CARPET_PRICE, max: 1, note: "$75 · 32.8 ft runner, 8 posts · you set up" },
    { id: EE_CHAIR_ID, label: "Black padded folding chairs", unit: EE_CHAIR_PRICE, max: 9999, note: "$3 each" },
    { id: EE_WCHAIR_ID, label: "White folding chairs", unit: EE_WCHAIR_PRICE, max: 60, note: "from $3 each · by request" },
    { id: EE_TABLE_ID, label: "6 ft rectangular tables",     unit: EE_TABLE_PRICE, max: 20, note: "$8 each · by request" },
  ].forEach(function (cfg) {
    const existing = items.find(function (i) { return i.id === cfg.id; });
    const qty = existing ? Math.round(existing.price / cfg.unit) : 0;

    const row = document.createElement("div"); row.className = "nk-ee-row";
    const info = document.createElement("div"); info.className = "nk-ee-info";
    const lbl = document.createElement("span"); lbl.className = "nk-ee-label"; lbl.textContent = cfg.label;
    const note = document.createElement("small"); note.className = "nk-ee-note"; note.textContent = cfg.note;
    info.appendChild(lbl); info.appendChild(note);

    const ctr = document.createElement("div"); ctr.className = "nk-ee-counter";
    const minus = document.createElement("button"); minus.type = "button"; minus.textContent = "−"; minus.setAttribute("aria-label", "Fewer " + cfg.label);
    const count = document.createElement("span"); count.className = "nk-ee-count"; count.textContent = String(qty);
    const plus = document.createElement("button"); plus.type = "button"; plus.textContent = "+"; plus.setAttribute("aria-label", "More " + cfg.label);

    function setQty(n) {
      n = Math.max(0, Math.min(cfg.max, n));
      let cart = loadCart().filter(function (i) { return i.id !== cfg.id; });
      if (n > 0) {
        cart.push({ id: cfg.id, name: cfg.label + " × " + n, price: cfg.unit * n, isInflatable: false });
      }
      saveCart(cart);
      count.textContent = String(n);
      updateBar();
      renderPanel();
    }
    minus.addEventListener("click", function () { setQty(parseInt(count.textContent, 10) - 1); });
    plus.addEventListener("click", function () { setQty(parseInt(count.textContent, 10) + 1); });

    ctr.appendChild(minus); ctr.appendChild(count); ctr.appendChild(plus);
    row.appendChild(info); row.appendChild(ctr);
    sec.appendChild(row);
  });

  const n = document.createElement("p"); n.className = "nk-estimate-note";
  n.textContent = "Chair and table quantities are confirmed manually with your quote. Standalone table/chair orders have a minimum before travel.";
  sec.appendChild(n);
  return sec;
}

// ── Attendant section ────────────────────────────────────────────
function makeAttendantSection() {
  const sec = document.createElement("section");
  const title = document.createElement("p"); title.className = "nk-qs-title"; title.textContent = "Event attendants (optional)";
  sec.appendChild(title);

  const wantGrid = document.createElement("div"); wantGrid.className = "nk-lg-grid";
  [{ label: "No / not sure", isYes: false }, { label: "Yes", isYes: true }].forEach(({ label, isYes }) => {
    const btn = document.createElement("button"); btn.type = "button";
    btn.className = "nk-lg-btn" + (isYes === extraState.attendantsWanted ? " selected" : "");
    btn.setAttribute("data-att-want", isYes ? "yes" : "no");
    const n = document.createElement("span"); n.className = "nk-lg-btn-name"; n.textContent = label;
    btn.appendChild(n); wantGrid.appendChild(btn);
  });

  const detailDiv = document.createElement("div");
  detailDiv.style.display = extraState.attendantsWanted ? "" : "none";
  detailDiv.style.marginTop = "0.6rem";

  wantGrid.addEventListener("click", (e) => {
    const btn = e.target.closest("[data-att-want]");
    if (!btn) return;
    extraState.attendantsWanted = btn.dataset.attWant === "yes";
    wantGrid.querySelectorAll("[data-att-want]").forEach((b) => {
      b.classList.toggle("selected", (b.dataset.attWant === "yes") === extraState.attendantsWanted);
    });
    detailDiv.style.display = extraState.attendantsWanted ? "" : "none";
    triggerRecalcEstimate();
  });

  const qfRow = document.createElement("div"); qfRow.className = "nk-qf-row";

  const countField = document.createElement("div"); countField.className = "nk-qf-field";
  const countLbl = document.createElement("label"); countLbl.className = "nk-qf-label"; countLbl.setAttribute("for", "nkf-att-count"); countLbl.textContent = "Number of attendants";
  const countIn = document.createElement("input"); countIn.type = "number"; countIn.id = "nkf-att-count"; countIn.min = "1"; countIn.max = "10"; countIn.step = "1"; countIn.value = String(extraState.attendantCount);
  countField.appendChild(countLbl); countField.appendChild(countIn);

  const hoursField = document.createElement("div"); hoursField.className = "nk-qf-field";
  const hoursLbl = document.createElement("label"); hoursLbl.className = "nk-qf-label"; hoursLbl.setAttribute("for", "nkf-att-hours"); hoursLbl.textContent = "Number of event hours";
  const hoursIn = document.createElement("input"); hoursIn.type = "number"; hoursIn.id = "nkf-att-hours"; hoursIn.min = "1"; hoursIn.max = "24"; hoursIn.step = "1"; hoursIn.value = String(extraState.attendantHours);
  hoursField.appendChild(hoursLbl); hoursField.appendChild(hoursIn);

  qfRow.appendChild(countField); qfRow.appendChild(hoursField);
  detailDiv.appendChild(qfRow);

  const attNote = document.createElement("p"); attNote.className = "nk-estimate-note"; attNote.style.marginTop = "0.4rem";
  attNote.textContent = "Attendants are $45/hour per person. Needs are confirmed manually based on event type, guest count, equipment, and supervision requirements.";
  detailDiv.appendChild(attNote);

  detailDiv.addEventListener("input", (e) => {
    if (e.target.id === "nkf-att-count") extraState.attendantCount = Math.max(1, parseInt(e.target.value) || 1);
    if (e.target.id === "nkf-att-hours") extraState.attendantHours = Math.max(1, parseInt(e.target.value) || 1);
    triggerRecalcEstimate();
  });

  sec.appendChild(wantGrid);
  sec.appendChild(detailDiv);
  return sec;
}

// ── Estimate section ─────────────────────────────────────────────
function makeEstimateSection(items, stats) {
  const { subtotal, lawnsOnly } = stats;
  const sec = document.createElement("section");
  const title = document.createElement("p"); title.className = "nk-qs-title"; title.textContent = "Preliminary estimate";
  sec.appendChild(title);
  const tbl = document.createElement("table"); tbl.className = "nk-estimate-table";
  tbl.innerHTML =
    "<tr><td>Subtotal</td><td id='nk-subtotal-val'>" + escHtml(formatMoney(subtotal)) + "</td></tr>" +
    "<tr id='nk-promo-row' hidden><td><span id='nk-promo-label' style='color:#6ee7a0;font-weight:700'></span><div id='nk-promo-sub' style='font-size:.8em;opacity:.8'></div></td><td id='nk-promo-val' style='color:#6ee7a0;font-weight:700'></td></tr>" +
    "<tr id='nk-setupfee-row' hidden><td><span id='nk-setupfee-label'>Multi-item setup discount</span><br><small class='nk-delivery-sub' id='nk-setupfee-sub'></small></td><td id='nk-setupfee-val'></td></tr>" +
    "<tr id='nk-booth360-row' hidden><td id='nk-booth360-label' style='font-size:0.82em;color:#888;padding-left:0.8em'></td><td id='nk-booth360-price' style='font-size:0.82em;color:#888'></td></tr>" +
    "<tr><td>Delivery estimate <span class='nk-tooltip-wrap'>" +
      "<button class='nk-tooltip-icon nk-tip-setup' type='button' aria-label='About delivery estimate'>ⓘ</button>" +
      "<span class='nk-tooltip-body nk-tip-body-setup'>Delivery extra. Staff travel time is included. Anchoring for non-grass surfaces confirmed after setup review. Final logistics reviewed after booking.</span>" +
    "</span></td><td id='nk-setup-val'>Enter event address below</td></tr>" +
    "<tr><td>Event attendant estimate</td><td id='nk-attendant-val'>—</td></tr>" +
    "<tr class='total'><td>Estimated total</td><td id='nk-total-val'>" + escHtml(formatMoney(subtotal)) + "</td></tr>";

  const setupTipIcon = tbl.querySelector(".nk-tip-setup");
  const setupTipBody = tbl.querySelector(".nk-tip-body-setup");
  if (setupTipIcon && setupTipBody) {
    setupTipIcon.addEventListener("click", (e) => {
      e.stopPropagation();
      setupTipBody.classList.toggle("visible");
    });
  }
  document.addEventListener("click", () => {
    setupTipBody?.classList.remove("visible");
  });
  sec.appendChild(tbl);

  const note = document.createElement("p"); note.className = "nk-estimate-note";
  note.textContent = "Estimates are preliminary and confirmed manually after address and setup review.";
  sec.appendChild(note);
  return sec;
}

// ── Form section ─────────────────────────────────────────────────
function makeFormSection(items, stats) {
  const { subtotal, inflatableCount, lawnsOnly, hasWater } = stats;
  const selectedSummary = items.map((i) => i.name + " (" + formatMoney(i.price) + ")" + (i.customSummary ? " [" + i.customSummary + "]" : "")).join("; ") || "No items selected";

  const sec = document.createElement("section");
  const title = document.createElement("p"); title.className = "nk-qs-title"; title.textContent = "Event & contact details";
  sec.appendChild(title);

  const form = document.createElement("form");
  form.id = "nk-quote-form";
  form.innerHTML = `
    <div class="nk-qf-row">
      <div class="nk-qf-field"><label class="nk-qf-label" for="nkf-name">Name <span class="nk-req">*</span></label><input id="nkf-name" name="name" type="text" required placeholder="Your name"></div>
      <div class="nk-qf-field"><label class="nk-qf-label" for="nkf-phone">Phone <span class="nk-req">*</span></label><input id="nkf-phone" name="phone" type="tel" required placeholder="902-___-____"></div>
    </div>
    <div class="nk-qf-field"><label class="nk-qf-label" for="nkf-email">Email <span class="nk-req">*</span></label><input id="nkf-email" name="email" type="email" required placeholder="you@example.com"></div>
    <div class="nk-qf-row">
      <div class="nk-qf-field"><label class="nk-qf-label" for="nkf-date">Event date <span class="nk-req">*</span></label><input id="nkf-date" name="eventDate" type="date" required></div>
      <div class="nk-qf-field"><label class="nk-qf-label" for="nkf-start">Start time</label><input id="nkf-start" name="startTime" type="time"></div>
    </div>
    <div class="nk-qf-row">
      <div class="nk-qf-field"><label class="nk-qf-label" for="nkf-end">End time</label><input id="nkf-end" name="endTime" type="time"></div>
      <div class="nk-qf-field"><label class="nk-qf-label" for="nkf-guests">Est. guests / kids</label><input id="nkf-guests" name="guests" type="text" placeholder="e.g. 25 kids"></div>
    </div>
    <div class="nk-qf-field"><label class="nk-qf-label" for="nkf-addr">Event address <span class="nk-req">*</span></label><input id="nkf-addr" name="eventAddress" type="text" required placeholder="Street address"></div>
    <div class="nk-qf-row">
      <div class="nk-qf-field"><label class="nk-qf-label" for="nkf-city">City / town <span class="nk-req">*</span></label><input id="nkf-city" name="city" type="text" required placeholder="e.g. Bridgewater"></div>
      <div class="nk-qf-field"><label class="nk-qf-label" for="nkf-prov">Province</label><input id="nkf-prov" name="province" type="text"></div>
    </div>
    <div class="nk-qf-field"><label class="nk-qf-label" for="nkf-postal">Postal code</label><input id="nkf-postal" name="postalCode" type="text" placeholder="B4V ___"></div>
    <div class="nk-qf-field">
      <label class="nk-qf-label" for="nkf-surface">Setup surface <span class="nk-req">*</span></label>
      <select id="nkf-surface" name="setupSurface" required>
        <option value="">Select surface type</option>
        <option value="Grass">Grass</option>
        <option value="Indoor gym">Indoor (gym, hall)</option>
        <option value="Concrete or asphalt">Concrete or asphalt</option>
        <option value="Artificial turf">Artificial turf</option>
        <option value="Gravel">Gravel</option>
        <option value="Other">Other</option>
      </select>
    </div>
    <div class="nk-qf-field">
      <label class="nk-qf-label" for="nkf-power">How far is the power outlet from the setup area?</label>
      <select id="nkf-power" name="powerAccess">
        <option value="">Select</option>
        <option value="Under 25 ft">Under 25 ft</option>
        <option value="25–50 ft">25–50 ft</option>
        <option value="Over 50 ft">Over 50 ft</option>
        <option value="No power available">No power available</option>
        <option value="Not sure">Not sure</option>
      </select>
      <p class="nk-field-note">Most inflatables require a dedicated power outlet within 50 ft of the setup area. Final power suitability is confirmed manually.</p>
      <p id="nk-power-flag" class="nk-power-flag" hidden>⚠ Power setup requires manual review.</p>
    </div>
    <div class="nk-qf-field nk-water-field${hasWater ? " show" : ""}">
      <label class="nk-qf-label" for="nkf-water">Water access</label>
      <select id="nkf-water" name="waterAccess">
        <option value="">Select</option>
        <option value="Yes — hose nearby">Yes — hose nearby</option>
        <option value="No / unsure">No / unsure</option>
      </select>
    </div>
    <div class="nk-qf-field"><label class="nk-qf-label" for="nkf-notes">Notes <span class="nk-optional">(Optional)</span></label><textarea id="nkf-notes" name="notes" placeholder="Timing, access, fencing, hills, permit details, or anything else helpful."></textarea></div>
    <div class="nk-disclaimer">${escHtml(DISCLAIMER)}</div>
    <p class="nk-estimate-note" style="margin-top:0.5rem;">${escHtml(WAIVER_NOTE)}</p>
    <button class="nk-qf-submit" type="submit" id="nk-qf-submit-btn">Request Availability</button>
    <div id="nk-form-msg" class="nk-form-msg" hidden></div>
  `;
  sec.appendChild(form);

  // ── Restore saved state ───────────────────────────────────────
  restoreFormState(form);
  updatePowerFlag(form);

  // ── Address-based delivery estimate ──────────────────────────
  // Fires debounced lookup when address or city changes.
  const addrInput = form.querySelector("#nkf-addr");
  const cityInput = form.querySelector("#nkf-city");
  addrInput?.addEventListener("input", () => scheduleDeliveryEstimate(form));
  cityInput?.addEventListener("input",  () => scheduleDeliveryEstimate(form));
  // Re-trigger if address already filled in (panel reopened with saved state)
  if (formState.eventAddress && formState.city) scheduleDeliveryEstimate(form);

  // ── Persist state on every input/change ──────────────────────
  form.addEventListener("input",  () => { captureFormState(form); updatePowerFlag(form); triggerRecalcEstimate(); });
  form.addEventListener("change", () => { captureFormState(form); updatePowerFlag(form); triggerRecalcEstimate(); });

  // ── Live estimate recalculation ───────────────────────────────
  const surfaceSelect = form.querySelector("#nkf-surface");
  let booth360Extra = 0;

  function recalcEstimate() {
    const setupEl     = eid("nk-setup-val");
    const attendantEl = eid("nk-attendant-val");
    const totalEl     = eid("nk-total-val");
    if (!setupEl || !totalEl) return;

    const surface = surfaceSelect?.value || "";

    // ── Sandbag — $15/unit for hard surfaces ─────────────────────
    let sandbags      = 0;
    let sandbagManual = false;
    let sandbagNote   = "";
    if (!lawnsOnly && inflatableCount > 0) {
      if (surface === "Grass") {
        // $0 — no note
      } else if (surface === "Indoor gym" || surface === "Concrete or asphalt") {
        sandbags    = inflatableCount * SANDBAG_FEE;
        sandbagNote = inflatableCount + " unit" + (inflatableCount !== 1 ? "s" : "") + " \xd7 $15 anchoring";
      } else if (surface === "Artificial turf" || surface === "Gravel" || surface === "Other") {
        sandbagManual = true;
        sandbagNote   = "anchoring (manual review)";
      } else if (surface === "") {
        sandbagNote = "anchoring (enter surface below)";
      }
    }

    // ── Delivery ──────────────────────────────────────────────────
    let deliveryCost    = 0;
    let deliveryManual  = false;
    let deliverySubText = "";

    if (deliveryState.isPending) {
      // "Looking up…" already set by estimateDeliveryFromAddress — keep it, update total only
    } else if (deliveryState.isManual || deliveryState.distanceKm === null) {
      deliveryManual = true;
    } else {
      const km         = deliveryState.distanceKm;
      const billableKm = Math.max(km - FREE_KM, 0);
      const distFee    = Math.round(billableKm * 2 * RATE_PER_KM * 100) / 100;
      const rtHr       = (deliveryState.durationMinutes * 2) / 60;
      const billableHr = Math.ceil(rtHr / 0.25) * 0.25;
      const staffFee   = Math.round(billableHr * TRAVEL_RATE * 100) / 100;
      deliveryCost     = Math.round((distFee + staffFee) * 100) / 100;
      const fmtHr      = parseFloat(billableHr.toFixed(2)).toString();
      deliverySubText  = "Includes delivery and staff travel.";
    }

    // ── Combined display ──────────────────────────────────────────
    if (!deliveryState.isPending) {
      if (deliveryManual) {
        if (sandbags > 0) {
          setupEl.textContent = formatMoney(sandbags) + " anchoring est. + delivery (manual review)";
        } else if (sandbagManual) {
          setupEl.textContent = "Delivery & anchoring — manual review after address and setup details";
        } else {
          const suffix = sandbagNote ? " • " + sandbagNote : "";
          setupEl.textContent = "Quoted manually after address review" + suffix;
        }
      } else {
        // Travel cost is never shown to customers — it is quoted by Nova Kingdom.
        const deliveryText = "Delivery quoted separately";
        let mainText, subText;
        if (sandbags > 0) {
          mainText = formatMoney(sandbags) + " anchoring est. + delivery (quoted)";
          subText  = deliveryText + " • " + formatMoney(sandbags) + " anchoring (" + sandbagNote + ")";
        } else if (sandbagManual) {
          mainText = "Delivery extra";
          subText  = (deliverySubText ? deliverySubText + " " : "") + "Anchoring confirmed after setup review.";
        } else {
          mainText = "Delivery extra";
          subText  = deliverySubText || sandbagNote;
        }
        setupEl.innerHTML = escHtml(mainText) +
          (subText ? "<br><small class='nk-delivery-sub'>" + escHtml(subText) + "</small>" : "");
      }
    }

    // ── Attendants ────────────────────────────────────────────────
    let attendantCost = 0;
    let attendantText = "—";
    if (extraState.attendantsWanted) {
      const count = Math.max(1, extraState.attendantCount || 1);
      const hours = Math.max(1, extraState.attendantHours || 1);
      attendantCost = count * hours * ATTENDANT_RATE;
      attendantText = count + " attendant" + (count !== 1 ? "s" : "") + " \xd7 " + hours + " hr" + (hours !== 1 ? "s" : "") + " \xd7 $45 = " + formatMoney(attendantCost) + " est.";
    }
    if (attendantEl) attendantEl.textContent = attendantText;

    // ── 360 Video Booth time-based pricing ────────────────────────
    var booth360Adj = 0;
    var boothItem = items.find(function(i) { return i.id === BOOTH_360_ID; });
    var hasUKP = false;
    var rowEl   = eid("nk-booth360-row");
    var labelEl = eid("nk-booth360-label");
    var priceEl = eid("nk-booth360-price");
    if (boothItem) {
      var startInput = eid("nkf-start"), endInput = eid("nkf-end");
      var st360 = startInput ? startInput.value : "";
      var et360 = endInput ? endInput.value : "";
      var p360 = calc360Price(st360, et360);
      var base360 = (typeof boothItem.price === "number") ? boothItem.price : BOOTH_360_BASE;
      if (p360) {
        var computed360 = base360 + p360.extra;
        booth360Adj = p360.extra;
        if (rowEl)   { rowEl.hidden = false; }
        if (labelEl) { labelEl.textContent = "↳ 360 Booth · " + p360.hours + " hr" + (p360.hours !== 1 ? "s" : ""); }
        if (priceEl) { priceEl.textContent = formatMoney(computed360); }
      } else {
        if (rowEl)   { rowEl.hidden = false; }
        if (labelEl) { labelEl.textContent = "↳ 360 Booth · enter start/end time"; }
        if (priceEl) { priceEl.textContent = "from " + formatMoney(base360) + " (2 hrs)"; }
      }
    } else if (hasUKP) {
      if (rowEl)   { rowEl.hidden = false; }
      if (labelEl) { labelEl.textContent = "↳ 360 Video Booth · 3 hrs included in UKP"; }
      if (priceEl) { priceEl.textContent = "included"; }
    } else {
      if (rowEl) { rowEl.hidden = true; }
    }
    var effectiveSubtotal = subtotal + booth360Adj;
    var subtotalEl = eid("nk-subtotal-val");
    if (subtotalEl) { subtotalEl.textContent = formatMoney(effectiveSubtotal); }
    booth360Extra = booth360Adj;
    var promo = promoFor(formState.eventDate, effectiveSubtotal - includedSetupFor(items), effectiveSubtotal - shownSetupFor(items), surfaceSelect?.value || "");
    var promoRow = eid("nk-promo-row"), promoLabel = eid("nk-promo-label"), promoVal = eid("nk-promo-val"), promoSub = eid("nk-promo-sub");
    if (promoRow) {
      promoSub.textContent = "";
      if (promo && promo.type === "winter" && promo.discount > 0) {
        promoRow.hidden = false;
        promoLabel.textContent = "\u2744\ufe0f Winter Special \u2014 " + promo.pct + "% off";
        promoSub.textContent = "Off the rental price. Setup, takedown and delivery are not discounted.";
        promoVal.textContent = "\u2212" + formatMoney(promo.discount);
        effectiveSubtotal = effectiveSubtotal - promo.discount;
      } else if (promo && promo.type === "winter-ask" && !promo.surface) {
        promoRow.hidden = false;
        promoLabel.textContent = "\u2744\ufe0f " + WINTER_PCT + "% off indoor events";
        promoSub.textContent = "Indoor event? Choose Indoor under Setup surface.";
        promoVal.textContent = "";
      } else if (promo && promo.type === "summer" && promo.games > 0) {
        promoRow.hidden = false;
        promoLabel.textContent = "\u2600\ufe0f Book summer early \u2014 " + promo.games + " free lawn game" + (promo.games > 1 ? "s" : "") + " (we\u2019ll confirm which)";
        promoVal.textContent = "Free";
      } else {
        promoRow.hidden = true;
      }
    }

    var sfAdj = setupAdjustmentFor(items);
    var sfRow = eid("nk-setupfee-row");
    if (sfRow) {
      sfRow.hidden = sfAdj === 0;
      sfRow.style.display = sfAdj === 0 ? "none" : "";
      eid("nk-setupfee-label").textContent = sfAdj < 0 ? "Multi-item setup discount" : "Setup adjustment";
      eid("nk-setupfee-val").textContent = (sfAdj < 0 ? "\u2212" : "+") + formatMoney(Math.abs(sfAdj));
      eid("nk-setupfee-sub").textContent = sfAdj < 0 ? "$25 off setup & takedown for each extra item" : "bigger unit swapped into a package";
    }
    effectiveSubtotal = effectiveSubtotal + sfAdj;

    if (deliveryState.isPending) {
      totalEl.textContent = formatMoney(effectiveSubtotal + sandbags + attendantCost) + " + delivery (pending)";
    } else if (deliveryManual && sandbagManual) {
      totalEl.textContent = formatMoney(effectiveSubtotal + attendantCost) + " + delivery & anchoring (manual)";
    } else if (deliveryManual) {
      totalEl.textContent = formatMoney(effectiveSubtotal + sandbags + attendantCost) + " + delivery (manual)";
    } else if (sandbagManual) {
      totalEl.textContent = formatMoney(effectiveSubtotal + attendantCost) + " + delivery (quoted) & anchoring (manual)";
    } else {
      totalEl.textContent = formatMoney(effectiveSubtotal + sandbags + attendantCost) + " + delivery (quoted)";
    }
  }

  _recalcEstimate = recalcEstimate;
  surfaceSelect?.addEventListener("change", recalcEstimate);
  recalcEstimate();

  // ── Form submit ───────────────────────────────────────────────
  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const submitBtn = form.querySelector("#nk-qf-submit-btn");
    const msgEl     = form.querySelector("#nk-form-msg");
    if (submitBtn) { submitBtn.disabled = true; submitBtn.textContent = "Sending…"; }
    if (msgEl)     { msgEl.hidden = true; msgEl.className = "nk-form-msg"; }

    const surface = formState.setupSurface || "";

    // Delivery payload
    const hasDeliveryData = !deliveryState.isManual && !deliveryState.isPending && deliveryState.distanceKm !== null;
    let distFeePayload = 0, staffFeePayload = 0, combinedFeePayload = 0, billableHrPayload = 0;
    if (hasDeliveryData) {
      const billableKm   = Math.max(deliveryState.distanceKm - FREE_KM, 0);
      distFeePayload     = Math.round(billableKm * 2 * RATE_PER_KM * 100) / 100;
      const rtHr         = (deliveryState.durationMinutes * 2) / 60;
      billableHrPayload  = Math.ceil(rtHr / 0.25) * 0.25;
      staffFeePayload    = Math.round(billableHrPayload * TRAVEL_RATE * 100) / 100;
      combinedFeePayload = Math.round((distFeePayload + staffFeePayload) * 100) / 100;
    }

    // Sandbag payload
    let sandbags = 0;
    let sandbagManualPayload = false;
    if (!lawnsOnly && inflatableCount > 0) {
      if (surface === "Indoor gym" || surface === "Concrete or asphalt") {
        sandbags = inflatableCount * SANDBAG_FEE;
      } else if (surface === "Artificial turf" || surface === "Gravel" || surface === "Other") {
        sandbagManualPayload = true;
      }
    }

    const attendantCostFinal = extraState.attendantsWanted
      ? Math.max(1, extraState.attendantCount || 1) * Math.max(1, extraState.attendantHours || 1) * ATTENDANT_RATE
      : 0;
    const includedSetupFinal = includedSetupFor(items);
    recalcEstimate(); // refresh the 360 booth extra hours so the email matches the screen
    const subtotalFinal = subtotal + booth360Extra;
    const promoFinal = promoFor(formState.eventDate, subtotalFinal - includedSetupFinal, subtotalFinal - shownSetupFor(items), surface);
    const winterDiscountFinal = promoFinal && promoFinal.type === "winter" ? promoFinal.discount : 0;
    const setupFinal = setupFeeFor(items);
    const setupAdjFinal = setupFinal.total - includedSetupFinal;
    const totalFinal = subtotalFinal - winterDiscountFinal + setupAdjFinal + combinedFeePayload + sandbags + attendantCostFinal;

    const payload = {
      access_key:            W3F_KEY,
      botcheck:              "",
      from_name:             formState.name || "Website Visitor",
      replyto:               formState.email,
      subject:               "New Nova Kingdom Rentals Booking Inquiry",
      business:              "Nova Kingdom Rentals",
      inquiryType:           "Availability request — not a confirmed booking",
      name:                  formState.name,
      email:                 formState.email,
      phone:                 formState.phone,
      eventDate:             formState.eventDate,
      startTime:             formState.startTime,
      endTime:               formState.endTime,
      eventAddress:          formState.eventAddress,
      city:                  formState.city,
      province:              formState.province,
      postalCode:            formState.postalCode,
      setupSurface:          surface,
      powerDistanceToOutlet: formState.powerAccess || "Not provided",
      powerNeedsReview:      POWER_REVIEW_VALUES.has(formState.powerAccess) ? "Yes — requires manual review" : "No",
      waterAccess:           formState.waterAccess,
      guests:                formState.guests,
      notes:                 formState.notes,
      selectedItems:         selectedSummary,
      subtotal:              formatMoney(subtotalFinal) + (booth360Extra ? " (includes " + formatMoney(booth360Extra) + " for extra 360 booth hours)" : ""),
      setupTakedownFee:      setupFinal.units ? "Included in item prices (" + formatMoney(shownSetupFor(items)) + ")" + (setupAdjFinal ? (setupAdjFinal < 0 ? "; multi-item setup discount -" : "; setup adjustment +") + formatMoney(Math.abs(setupAdjFinal)) : "") + "; net setup & takedown " + formatMoney(shownSetupFor(items) + setupAdjFinal) + " for " + setupFinal.units + " unit" + (setupFinal.units !== 1 ? "s" : "") : "None",
      seasonalOffer:         promoFinal ? (promoFinal.type === "winter" ? "Winter Special " + promoFinal.pct + "% off rental price (not setup or delivery): -" + formatMoney(winterDiscountFinal) : promoFinal.type === "winter-ask" ? "None (30% off is for indoor events)" : (promoFinal.games > 0 ? "Book summer early: " + promoFinal.games + " free lawn game(s) — confirm which" : "Summer early booking (order under $400 — no free games)")) : "None",
      // Delivery
      deliveryLookupSource:    hasDeliveryData ? "api" : "manual — api unavailable or address not entered",
      deliveryDistanceKm:      hasDeliveryData ? deliveryState.distanceKm.toFixed(1) + " km" : "Not available",
      deliveryDurationOneWay:  hasDeliveryData ? deliveryState.durationMinutes + " min" : "Not available",
      distanceFeeEstimate:     hasDeliveryData ? "Delivery extra" : "Manual",
      staffTravelFeeEstimate:  hasDeliveryData ? "$" + staffFeePayload.toFixed(2) + " (" + parseFloat(billableHrPayload.toFixed(2)) + " hr round trip \xd7 $25)" : "Manual",
      combinedDeliveryEstimate: hasDeliveryData ? ("$" + combinedFeePayload.toFixed(2) + " est.") : "Quoted manually after address review",
      // Sandbag
      sandbagUnitCount:    (!lawnsOnly && inflatableCount > 0) ? String(inflatableCount) : "N/A",
      sandbagEstimate:     sandbags > 0
        ? "$" + sandbags.toFixed(2) + " est. (" + inflatableCount + " unit" + (inflatableCount !== 1 ? "s" : "") + " \xd7 $15)"
        : (sandbagManualPayload ? "Manual review required" : (lawnsOnly ? "N/A (lawn games only)" : "Not required (grass)")),
      sandbagManualReview: sandbagManualPayload ? "Yes" : "No",
      // Attendants
      attendantsRequired: extraState.attendantsWanted ? "Yes" : "No / not sure",
      attendantCount:     extraState.attendantsWanted ? String(extraState.attendantCount) : "N/A",
      attendantHours:     extraState.attendantsWanted ? String(extraState.attendantHours) : "N/A",
      attendantEstimate:  extraState.attendantsWanted ? formatMoney(attendantCostFinal) + " est." : "N/A",
      estimatedTotal:     hasDeliveryData
        ? formatMoney(totalFinal)
        : formatMoney(subtotalFinal - winterDiscountFinal + setupAdjFinal + sandbags + attendantCostFinal) + (deliveryState.isPending ? " + delivery (pending)" : " + delivery (manual)"),
      disclaimer: DISCLAIMER,
    };

    try {
      console.log("[NKR quote-cart] submitting to Web3Forms", { hasAccessKey: !!payload.access_key, keys: Object.keys(payload).filter(k => k !== "access_key") });
      const res  = await fetch("https://api.web3forms.com/submit", {
        method: "POST", headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      console.log("[NKR quote-cart] status", res.status, data);
      if (!res.ok || !data.success) throw new Error(data.message || "Submission failed");
      if (typeof window !== "undefined" && window.fbq) window.fbq("track", "Lead");
    try { if (window.gtag) window.gtag("event", "generate_lead", { form: "quote_cart" }); } catch (x) {}
      if (msgEl) { msgEl.hidden = false; msgEl.className = "nk-form-msg success"; msgEl.textContent = "Request sent! We’ll review your details and follow up shortly."; }
      if (submitBtn) submitBtn.textContent = "Sent!";
      form.reset();
      clearFormState();
      clearExtraState();
      saveCart([]);
      updateBar();
    } catch (err) {
      console.error("[NKR quote-cart] Web3Forms submission failed:", err && err.message ? err.message : err);
      if (msgEl) { msgEl.hidden = false; msgEl.className = "nk-form-msg error"; msgEl.textContent = "Form service error" + (err && err.message ? ": " + err.message : "") + ". Please call/text 902-990-0005."; }
      if (submitBtn) { submitBtn.disabled = false; submitBtn.textContent = "Request Availability"; }
    }
  });

  return sec;
}

// Shows/hides the power manual-review flag based on current select value
function updatePowerFlag(form) {
  const powerEl = form.querySelector("[name='powerAccess']");
  const flagEl  = form.querySelector("#nk-power-flag");
  if (!powerEl || !flagEl) return;
  flagEl.hidden = !POWER_REVIEW_VALUES.has(powerEl.value);
}

// ── Card enhancement ─────────────────────────────────────────────

function hideCheckAvailabilityLinks(container) {
  container.querySelectorAll("a, button").forEach((el) => {
    if (el.textContent.trim() === "Check Availability") {
      el.style.display = "none";
      el.setAttribute("aria-hidden", "true");
    }
  });
}

function enhanceProductCards() {
  document.querySelectorAll(".product-card:not(.lawn-feature-card):not([data-nk-enhanced])").forEach((card) => {
    card.dataset.nkEnhanced = "1";
    if ((card.textContent || "").indexOf("Coming Soon") !== -1) return;
    const name    = card.querySelector("h3")?.textContent?.trim();
    const priceEl = card.querySelector(".product-body strong") || card.querySelector("strong");
    const id      = name ? "product-" + name.toLowerCase().replace(/[^a-z0-9]+/g, "-") : null;
    if (!name || !priceEl || !id) return;
    if (TENT_PRICING[id]) {
      injectTentBtn(card, id, card.querySelector(".button, a"));
      hideCheckAvailabilityLinks(card);
      return;
    }
    if (id === ISLAND_ID) {
      injectIslandBtn(card, card.querySelector(".button, a"));
      hideCheckAvailabilityLinks(card);
      return;
    }
    if (id === FOAM_PIT_ID) {
      injectFoamPitBtn(card, card.querySelector(".button, a"));
      hideCheckAvailabilityLinks(card);
      return;
    }
    if (id === FOAM_PARTY_ID) {
      injectFoamBtn(card, card.querySelector(".button, a"));
      hideCheckAvailabilityLinks(card);
      return;
    }
    const price = parsePrice(priceEl.textContent);
    if (!price) return;
    injectAddBtn(card, id, name, price, id !== BOOTH_360_ID && id !== "product-led-dance-floor" && id !== SPEAKER_ID && id !== BIG_SPEAKER_ID && id !== CARPET_ID, card.querySelector(".button, a"), {});
    if (id === "product-led-dance-floor") {
      const lb = card.querySelector('.nk-add-to-quote[data-nk-id="' + id + '"]');
      if (lb) { lb.dataset.nkLabel = "Request a Quote"; if (!lb.classList.contains("in-cart")) lb.textContent = "Request a Quote"; }
    }
    hideCheckAvailabilityLinks(card);
  });
}

function enhancePackageCards() {
  document.querySelectorAll(".package-card:not([data-nk-enhanced])").forEach((card) => {
    card.dataset.nkEnhanced = "1";
    const name    = card.querySelector("h3")?.textContent?.trim();
    const priceEl = card.querySelector("strong");
    const id      = name ? "pkg-" + name.toLowerCase().replace(/[^a-z0-9]+/g, "-") : null;
    if (!name || !priceEl || !id) return;
    const price = parsePrice(priceEl.textContent);
    if (!price) return;

    const includedText   = Array.from(card.querySelectorAll("p")).map((p) => p.textContent).join(" ");
    const includesLawnGames = /5\s*lawn\s*games?/i.test(includedText);

    const insertPoint = card.querySelector("[data-package-detail-button], .button, a");

    const meta = { includesLawnGames };
    const cfg  = PKG_SWAP_CONFIG[id];
    if (cfg) {
      const customizer = buildPackageCustomizer(card, id, name, cfg, priceEl, insertPoint);
      if (customizer) meta.getLiveState = customizer.getLiveState;
    }

    injectAddBtn(card, id, name, price, true, insertPoint, meta);

    hideCheckAvailabilityLinks(card);
  });
}

// Builds the "Customize This Package" swap UI for an eligible package card.
// Returns { getLiveState } so the Add-to-Quote button records the current selection.
function buildPackageCustomizer(card, pkgId, pkgName, cfg, priceEl, insertPoint) {
  if (card.querySelector(".nk-pkg-customizer")) return null;

  // Working selection: one entry per swappable slot.
  const slots = cfg.slots.map((key) => ({ key, wet: false }));
  const includedP = card.querySelector("p"); // the "A + B + C" line

  function computeState() {
    let total = cfg.base;
    const changes = [];
    const includedProducts = [];
    const labels = [];
    slots.forEach((slot, i) => {
      const origKey = cfg.slots[i];
      const opt     = SWAP_BY_KEY[slot.key];
      const origOpt = SWAP_BY_KEY[origKey];
      total += (opt.price - origOpt.price);
      const isIslandWet = slot.wet && opt.key === "crown-island-combo";
      if (isIslandWet) total += (opt.wetUpgrade || 50);
      includedProducts.push(isIslandWet ? "product-crown-island-combo-with-pool" : swapProductId(slot.key));
      labels.push(opt.label + (isIslandWet ? " (wet / pool)" : ""));
      if (slot.key !== origKey) changes.push(origOpt.label + " → " + opt.label);
      else if (isIslandWet)     changes.push(opt.label + " upgraded to wet / pool");
    });
    (cfg.fixedItems || []).forEach((f) => labels.push(f));
    const customized = changes.length > 0;
    return {
      price: total,
      name: pkgName + (customized ? " (Customized)" : ""),
      includedProducts,
      customSummary: customized ? ("Customized: " + changes.join("; ")) : "",
      labels,
    };
  }

  function applyDisplay() {
    const st = computeState();
    if (priceEl)   priceEl.textContent = formatMoney(st.price);
    if (includedP) includedP.textContent = st.labels.join(" + ");
    // Keep an in-cart copy in sync if this package is already selected.
    const cart = loadCart();
    const idx = cart.findIndex((i) => i.id === pkgId);
    if (idx !== -1) {
      cart[idx] = {
        ...cart[idx],
        name: st.name,
        price: st.price,
        includedProducts: st.includedProducts,
        customSummary: st.customSummary || undefined,
      };
      saveCart(cart);
      updateBar();
    }
  }

  function renderPanel(panel) {
    panel.innerHTML = "";
    const chosen = slots.map((s) => s.key);
    slots.forEach((slot, i) => {
      const row = document.createElement("div");
      row.className = "nk-swap-row";

      const sel = document.createElement("select");
      sel.className = "nk-swap-select";
      sel.setAttribute("aria-label", "Swap attraction " + (i + 1));
      SWAP_OPTIONS.forEach((opt) => {
        // No duplicates: hide options already chosen in OTHER slots.
        if (opt.key !== slot.key && chosen.indexOf(opt.key) !== -1) return;
        const o = document.createElement("option");
        o.value = opt.key;
        o.textContent = opt.label;
        if (opt.key === slot.key) o.selected = true;
        sel.appendChild(o);
      });
      sel.addEventListener("change", () => {
        slot.key = sel.value;
        if (slot.key !== "crown-island-combo") slot.wet = false;
        renderPanel(panel);
        applyDisplay();
      });
      row.appendChild(sel);

      if (slot.key === "crown-island-combo") {
        const wrap = document.createElement("label");
        wrap.className = "nk-swap-wet";
        const cb = document.createElement("input");
        cb.type = "checkbox";
        cb.checked = slot.wet;
        cb.addEventListener("change", () => { slot.wet = cb.checked; applyDisplay(); });
        wrap.appendChild(cb);
        wrap.appendChild(document.createTextNode(" Wet / pool use (+$50)"));
        row.appendChild(wrap);
      }
      panel.appendChild(row);
    });
    if (cfg.fixedItems && cfg.fixedItems.length) {
      const note = document.createElement("p");
      note.className = "nk-swap-fixed";
      note.textContent = "Also included: " + cfg.fixedItems.join(", ");
      panel.appendChild(note);
    }
    const hint = document.createElement("p");
    hint.className = "nk-swap-hint";
    hint.textContent = "Swap any attraction for another — the package keeps the same number of attractions. The price updates automatically.";
    panel.appendChild(hint);
  }

  const wrap = document.createElement("div");
  wrap.className = "nk-pkg-customizer";

  const toggle = document.createElement("button");
  toggle.type = "button";
  toggle.className = "nk-customize-btn";
  toggle.setAttribute("aria-expanded", "false");
  toggle.textContent = "Customize This Package";

  const panel = document.createElement("div");
  panel.className = "nk-swap-panel";
  panel.hidden = true;

  toggle.addEventListener("click", () => {
    const open = panel.hidden;
    panel.hidden = !open;
    toggle.setAttribute("aria-expanded", open ? "true" : "false");
    toggle.classList.toggle("open", open);
    if (open && !panel.dataset.built) { panel.dataset.built = "1"; renderPanel(panel); }
  });

  wrap.appendChild(toggle);
  wrap.appendChild(panel);
  if (insertPoint) insertPoint.insertAdjacentElement("beforebegin", wrap);
  else             card.appendChild(wrap);

  return { getLiveState: computeState };
}

function enhanceLawnGameCards() {
  document.querySelectorAll(".lawn-game-card:not([data-nk-lg-enhanced])").forEach((card) => {
    card.dataset.nkLgEnhanced = "1";
    const name = card.querySelector("h3")?.textContent?.trim();
    if (!name) return;
    const slug  = name.toLowerCase().replace(/[^a-z0-9]+/g, "-");
    const id    = LG_GAME_ID_PREFIX + slug;
    const price = LG_INDIVIDUAL_PRICES[slug] ?? 30;
    const existingCta = card.querySelector(".button-dark, .button, a");
    const priceEl = document.createElement("p");
    priceEl.className   = "nk-lg-card-price";
    priceEl.textContent = "$" + price;
    if (existingCta) { existingCta.insertAdjacentElement("beforebegin", priceEl); }
    else             { card.appendChild(priceEl); }
    injectAddBtn(card, id, name, price, false, existingCta, {});
    hideCheckAvailabilityLinks(card);
  });
}

function enhanceProductDetail() {
  const hero = document.querySelector(".product-detail-hero:not([data-nk-enhanced])");
  if (!hero) return;
  hero.dataset.nkEnhanced = "1";
  if ((hero.textContent || "").indexOf("Coming Soon") !== -1) return;
  const name    = hero.querySelector("h1")?.textContent?.trim();
  const priceEl = hero.querySelector(".detail-meta span");
  const id      = name ? "product-" + name.toLowerCase().replace(/[^a-z0-9]+/g, "-") : null;
  if (!name || !priceEl || !id) return;
  if (id === ISLAND_ID) {
    injectIslandBtn(hero, hero.querySelector(".button-row, .button, a"));
    hideCheckAvailabilityLinks(hero);
    return;
  }
  if (id === MIRROR_ID) {
    injectMirrorBtn(hero, hero.querySelector(".button-row, .button, a"));
    hideCheckAvailabilityLinks(hero);
    return;
  }
  if (id === BOOTH_360_ID) {
    injectBooth360Btn(hero, hero.querySelector(".button-row, .button, a"));
    hideCheckAvailabilityLinks(hero);
    return;
  }
  if (TENT_PRICING[id]) {
    injectTentBtn(hero, id, hero.querySelector(".button-row, .button, a"));
    hideCheckAvailabilityLinks(hero);
    return;
  }
  if (id === FOAM_PIT_ID) {
    injectFoamPitBtn(hero, hero.querySelector(".button-row, .button, a"));
    hideCheckAvailabilityLinks(hero);
    return;
  }
  if (id === FOAM_PARTY_ID) {
    injectFoamBtn(hero, hero.querySelector(".button-row, .button, a"));
    hideCheckAvailabilityLinks(hero);
    return;
  }
  const price = parsePrice(priceEl.textContent);
  if (!price) return;
  const isLed = id === "product-led-dance-floor";
  injectAddBtn(hero, id, name, price, id !== BOOTH_360_ID && !isLed && id !== SPEAKER_ID && id !== BIG_SPEAKER_ID && id !== CARPET_ID,
    hero.querySelector(".button-row, .button, a"), {});
  if (isLed) {
    const b = hero.querySelector('.nk-add-to-quote[data-nk-id="' + id + '"]');
    if (b) { b.dataset.nkLabel = "Request a Quote"; if (!b.classList.contains("in-cart")) b.textContent = "Request a Quote"; }
  }
  hideCheckAvailabilityLinks(hero);
}

function injectTentBtn(container, id, insertBefore) {
  if (container.querySelector(".nk-add-to-quote, .nk-tent-quote")) return;
  const cfg = TENT_PRICING[id];
  if (!cfg) return;

  const wrap = document.createElement("div");
  wrap.className = "nk-tent-quote";

  const sel = document.createElement("select");
  sel.className = "nk-tent-service";
  sel.setAttribute("aria-label", "Tent service option");
  [["base", "Rental only — $" + cfg.base], ["full", "Rental + setup & takedown — $" + (cfg.base + cfg.setup)]].forEach(function (o) {
    const opt = document.createElement("option");
    opt.value = o[0]; opt.textContent = o[1];
    sel.appendChild(opt);
  });

  const btn = document.createElement("button");
  btn.type = "button";
  btn.dataset.nkId = id;
  const inCart = loadCart().some(function (i) { return i.id === id; });
  btn.className = "nk-add-to-quote" + (inCart ? " in-cart" : "");
  btn.textContent = inCart ? "In Quote ✓" : "Add to Quote";

  btn.addEventListener("click", function () {
    let cart = loadCart();
    const nowIn = cart.some(function (i) { return i.id === id; });
    if (nowIn) {
      cart = cart.filter(function (i) { return i.id !== id; });
    } else {
      const full = sel.value === "full";
      cart.push({
        id: id,
        name: cfg.name + (full ? " (rental + setup & takedown)" : " (rental only)"),
        price: full ? (cfg.base + cfg.setup) : cfg.base,
        isInflatable: false,
      });
    }
    saveCart(cart);
    updateBar();
    const after = loadCart().some(function (i) { return i.id === id; });
    btn.textContent = after ? "In Quote ✓" : "Add to Quote";
    btn.classList.toggle("in-cart", after);
  });

  wrap.appendChild(sel);
  wrap.appendChild(btn);
  if (insertBefore) insertBefore.insertAdjacentElement("beforebegin", wrap);
  else container.appendChild(wrap);
}

function injectAddBtn(container, id, name, price, isInflatable, insertBefore, meta) {
  if (container.querySelector(".nk-add-to-quote")) return;

  const cart       = loadCart();
  const included   = getIncludedProductIds(cart);
  const inCart     = cart.some((i) => i.id === id);
  const includedIn = included[id];
  const coveredBy  = !includedIn && id.startsWith("pkg-") ? getCoveringPackage(id, cart) : null;

  const btn = document.createElement("button");
  btn.type = "button";
  btn.dataset.nkId = id;

  if (includedIn || coveredBy) {
    btn.className   = "nk-add-to-quote in-cart";
    btn.textContent = includedIn ? "Included in package" : "Already covered by your package";
    btn.disabled    = true;
  } else {
    btn.className   = "nk-add-to-quote" + (inCart ? " in-cart" : "");
    btn.textContent = inCart ? "In Quote ✓" : "Add to Quote";
  }

  btn.addEventListener("click", () => {
    let currentCart   = loadCart();
    const currIncluded = getIncludedProductIds(currentCart);
    if (currIncluded[id]) return;
    if (id.startsWith("pkg-") && getCoveringPackage(id, currentCart)) return;

    const nowIn = currentCart.some((i) => i.id === id);
    if (nowIn) {
      saveCart(currentCart.filter((i) => i.id !== id));
    } else {
      if (meta?.includesLawnGames) {
        currentCart = currentCart.filter((i) => i.id !== "lg-5" && i.id !== "lg-10" && i.id !== "lg-12");
      }
      const liveState = (meta && typeof meta.getLiveState === "function") ? meta.getLiveState() : null;
      const pkgIncluded = liveState && liveState.includedProducts
        ? new Set(liveState.includedProducts)
        : PKG_INCLUDED_PRODUCTS[id];
      if (pkgIncluded) {
        currentCart = currentCart.filter((i) => !pkgIncluded.has(i.id));
        pkgIncluded.forEach((pid) => {
          const transitive = PRODUCT_COVERS[pid];
          if (transitive) currentCart = currentCart.filter((i) => !transitive.has(i.id));
        });
      }
      const productCovers = PRODUCT_COVERS[id];
      if (productCovers) {
        const coveringSet = new Set([id, ...productCovers]);
        const coveredItems = currentCart.filter((i) => productCovers.has(i.id));
        const coveredPkgs = currentCart.filter((i) => {
          if (!i.id.startsWith("pkg-")) return false;
          const eff = effectiveProductSet(i.id);
          return eff && eff.size > 0 && [...eff].every((pid) => coveringSet.has(pid));
        });
        const allCovered = [...coveredItems, ...coveredPkgs];
        if (allCovered.length > 0) {
          const names = allCovered.map((p) => p.name).join(", ");
          setRemovedNote("Removed overlapping item" + (allCovered.length > 1 ? "s" : "") + " to avoid double-charging: " + names + ".");
          const coveredIds = new Set(allCovered.map((p) => p.id));
          currentCart = currentCart.filter((i) => !coveredIds.has(i.id));
        }
      }
      if (id.startsWith("pkg-")) {
        const covered = getCoveredPackages(id, currentCart);
        if (covered.length > 0) {
          const names = covered.map((p) => p.name).join(", ");
          setRemovedNote("Removed overlapping package" + (covered.length > 1 ? "s" : "") + " to avoid double-charging: " + names + ".");
          const coveredIds = new Set(covered.map((p) => p.id));
          currentCart = currentCart.filter((i) => !coveredIds.has(i.id));
        }
      }
      let actualPrice = price;
      if (id === BOOTH_360_ID) {
        actualPrice = BOOTH_360_BASE;
      }
      const cartIsInflatable = id === BOOTH_360_ID ? false : isInflatable;
      const storedMeta = meta ? { ...meta } : {};
      delete storedMeta.getLiveState;
      let itemName = name, itemPrice = actualPrice;
      if (liveState) {
        itemName  = liveState.name || name;
        itemPrice = (typeof liveState.price === "number") ? liveState.price : actualPrice;
        storedMeta.includedProducts = liveState.includedProducts;
        if (liveState.customSummary) storedMeta.customSummary = liveState.customSummary;
      }
      currentCart.push({ id, name: itemName, price: itemPrice, isInflatable: cartIsInflatable, ...storedMeta });
      saveCart(currentCart);
    }
    saveCart(normalizeCarnivalPrice(loadCart()));

    const afterCart    = loadCart();
    const afterIncluded = getIncludedProductIds(afterCart);
    const afterCovered  = afterIncluded[id] ? null : (id.startsWith("pkg-") ? getCoveringPackage(id, afterCart) : null);
    if (afterIncluded[id]) {
      btn.textContent = "Included in package";   btn.classList.add("in-cart"); btn.disabled = true;
    } else if (afterCovered) {
      btn.textContent = "Already covered by your package"; btn.classList.add("in-cart"); btn.disabled = true;
    } else {
      const after = afterCart.some((i) => i.id === id);
      btn.textContent = after ? "In Quote ✓" : "Add to Quote";
      btn.classList.toggle("in-cart", after);
      btn.disabled = false;
    }
    updateBar();
  });

  if (insertBefore) { insertBefore.insertAdjacentElement("beforebegin", btn); }
  else              { container.appendChild(btn); }
}

// ── Photo Booth section cleanup on non-rentals routes ───────────
// React CSR reconciliation does NOT remove externally-injected siblings when
// the route changes. We must remove #nk-photo-booth-section ourselves whenever
// the user navigates away from /rentals, so it never persists on FAQ/About/etc.
function cleanupPhotBoothSection() {
  if (window.location.pathname.match(/^\/rentals\/?$/)) return;
  const section = document.getElementById("nk-photo-booth-section");
  if (section) section.remove();
  // Clear processed markers so the section can be re-injected on the next /rentals visit
  document.querySelectorAll("[data-nk-booth-processed]").forEach(function (el) {
    el.removeAttribute("data-nk-booth-processed");
  });
}

// ── 360 Video Booth section injection ───────────────────────────
// The compiled React app groups all non-Game products into "All Inflatables".
// This function moves the 360 booth card out of that grid and into its own
// "Photo & Video Booths" section injected after the Interactive Games lineup section.

const BOOTH_IMG_PATH = "/images/360-video-booth.jpg";

function injectPhotBoothSection() {
  // Only run on the rentals listing page, not detail pages or any other route
  if (!window.location.pathname.match(/^\/rentals\/?$/)) return;

  const lineupSections = document.querySelectorAll(".lineup-section:not([data-nk-booth-processed])");
  if (!lineupSections.length) return;

  // Find and hide 360 booth cards inside any lineup section
  let boothCard = null;
  document.querySelectorAll(".lineup-section .product-card").forEach((card) => {
    const img = card.querySelector("img");
    if (img && img.src.includes("360-video-booth")) {
      boothCard = card.cloneNode(true);
      card.closest(".product-card") && (card.style.display = "none");
    }
  });

  // Only inject section once
  if (document.getElementById("nk-photo-booth-section")) return;

  // Find the last lineup section to insert after it
  const lastLineup = [...lineupSections].pop();
  if (!lastLineup) return;

  // Build the Photo Booth section
  const section = document.createElement("section");
  section.id = "nk-photo-booth-section";
  section.className = "page-section lineup-section nk-photo-booth-section";
  section.innerHTML =
    '<div class="section-heading">' +
      '<p class="eyebrow">Photo & Video Booths</p>' +
      '<h2>360 Video Booth</h2>' +
    '</div>' +
    '<div class="nk-photo-booth-inner"></div>';

  const inner = section.querySelector(".nk-photo-booth-inner");

  // Build a dedicated booth card (not relying on React's card markup)
  const card = document.createElement("article");
  card.className = "nk-booth-feature-card";
  card.innerHTML =
    '<div class="nk-booth-img-wrap">' +
      '<img src="' + BOOTH_IMG_PATH + '" alt="360 Video Booth rental Nova Scotia" loading="lazy">' +
    '</div>' +
    '<div class="nk-booth-info">' +
      '<p class="eyebrow">Photo & Video Booths</p>' +
      '<h3>360 Video Booth</h3>' +
      '<p class="nk-booth-tagline">Capture Every Angle, Keep Every Memory</p>' +
      '<ul class="nk-booth-pricing">' +
        '<li><strong>Standard — $450 + HST</strong> · 2 hours</li>' +
        '<li><strong>Premium — $600 + HST</strong> · 2 hours (adds speaker, props &amp; gun machine)</li>' +
        '<li>Each additional hour +$125 · operator &amp; props included</li>' +
      '</ul>' +
      '<div class="nk-booth-btns">' +
        '<a class="button button-dark nk-booth-detail-btn" href="/rentals/360-video-booth">View Details</a>' +
        '<a class="button button-gold" href="/contact?interest=360+Video+Booth">Check Availability</a>' +
      '</div>' +
    '</div>';

  // Inject tier selector + "Add to Quote" button (Standard / Premium)
  const btnWrap = card.querySelector(".nk-booth-btns");
  injectBooth360Btn(btnWrap, btnWrap.querySelector("a"));

  inner.appendChild(card);
  lastLineup.insertAdjacentElement("afterend", section);

  // Mark processed so we don't run again
  lineupSections.forEach((s) => s.setAttribute("data-nk-booth-processed", "1"));
}

// ── 360 Booth detail page — remove hardcoded inflatable template fields ─
function cleanupBoothDetailPage() {
  if (!window.location.pathname.match(/^\/rentals\/360-video-booth\/?/)) return;

  // Hide inflatable-specific rows from the facts-grid (Dimensions, Rental duration, Delivery note)
  const HIDE_LABELS = new Set(["Dimensions", "Rental duration", "Delivery note"]);
  document.querySelectorAll(".facts-grid article:not([data-nk-hidden])").forEach((article) => {
    const label = article.querySelector("span")?.textContent?.trim();
    if (label && HIDE_LABELS.has(label)) {
      article.style.display = "none";
      article.dataset.nkHidden = "1";
    }
  });

  // Hide hardcoded setup/safety notes appended by the template
  const HIDE_NOTES = new Set([
    "Water source required only for wet-use units",
    "Adult supervision required at all times",
    "Travel calculated from Bridgewater",
  ]);
  document.querySelectorAll(".page-section.cream .notes-grid article:not([data-nk-hidden])").forEach((article) => {
    const text = article.textContent?.trim();
    if (text && HIDE_NOTES.has(text)) {
      article.style.display = "none";
      article.dataset.nkHidden = "1";
    }
  });
}

// ── Kids Foam Party section cleanup on non-rentals routes ────────
function cleanupFoamPartySection() {
  if (window.location.pathname.match(/^\/rentals\/?$/)) return;
  const section = document.getElementById("nk-foam-party-section");
  if (section) section.remove();
  document.querySelectorAll("[data-nk-foam-processed]").forEach(function (el) {
    el.removeAttribute("data-nk-foam-processed");
  });
}

// ── Kids Foam Party section injection ────────────────────────────
// Pulls the foam party card out of the React-rendered grid and injects
// its own featured section with tiered pricing after the Photo Booth section.
const FOAM_IMG_PATH = "/images/kids-foam-party.jpg";

function injectFoamPartySection() {
  if (!window.location.pathname.match(/^\/rentals\/?$/)) return;
  if (document.getElementById("nk-foam-party-section")) return;

  const lineupSections = document.querySelectorAll(".lineup-section");
  if (!lineupSections.length) return;

  // Hide the foam party card inside the React grid
  document.querySelectorAll(".lineup-section .product-card").forEach((card) => {
    const img = card.querySelector("img");
    if (img && img.src.includes("kids-foam-party")) {
      card.style.display = "none";
    }
  });

  // Insert after the photo booth section if present, otherwise after last lineup section
  const anchorSection =
    document.getElementById("nk-photo-booth-section") ||
    [...lineupSections].pop();
  if (!anchorSection) return;

  const section = document.createElement("section");
  section.id = "nk-foam-party-section";
  section.className = "page-section lineup-section nk-foam-party-section";
  section.innerHTML =
    '<div class="section-heading">' +
      '<p class="eyebrow">Foam Party</p>' +
      '<h2>Kids Foam Party</h2>' +
    '</div>' +
    '<div class="nk-foam-inner"></div>';

  const inner = section.querySelector(".nk-foam-inner");

  const card = document.createElement("article");
  card.className = "nk-booth-feature-card";

  const tierRows = FOAM_PACKAGES.map(function (p) {
    return "<li><strong>" + p.name + "</strong> (" + p.mode + ", ~" + p.kids + " kids): $" + p.price.toLocaleString("en-CA") +
      " first hour · +$" + p.extra.toLocaleString("en-CA") + " each extra hour</li>";
  }).join("") + "<li><strong>Royal Colour Foam</strong> add-on: $" + FOAM_COLOUR_PRICE + " per barrel</li>";

  card.innerHTML =
    '<div class="nk-booth-img-wrap">' +
      '<img src="' + FOAM_IMG_PATH + '" alt="Kids Foam Party rental Nova Scotia" loading="lazy">' +
    '</div>' +
    '<div class="nk-booth-info">' +
      '<p class="eyebrow">Foam Party · Kids &amp; Family Only</p>' +
      '<h3>Kids Foam Party</h3>' +
      '<p class="nk-booth-tagline">High-Energy Foam Fun for Kids</p>' +
      '<p class="nk-booth-pricing-label"><strong>Foam Party Packages</strong></p>' +
      '<ul class="nk-booth-pricing">' +
        tierRows +
        '<li>Fully hosted: our staff runs the foam, music included · Delivered packages: setup &amp; takedown by us · Outdoor only · Water &amp; power required</li>' +
        '<li>Kid-safe, non-toxic foam · Ages 3–14 · Not for adult or alcohol events</li>' +
      '</ul>' +
      '<div class="nk-booth-btns">' +
        '<a class="button button-dark nk-booth-detail-btn" href="/rentals/kids-foam-party">View Details</a>' +
        '<a class="button button-gold" href="/contact?interest=Kids+Foam+Party">Check Availability</a>' +
      '</div>' +
    '</div>';

  // Package picker + Add to Quote
  const btnWrap = card.querySelector(".nk-booth-btns");
  injectFoamBtn(card, btnWrap);

  inner.appendChild(card);
  anchorSection.insertAdjacentElement("afterend", section);

  lineupSections.forEach(function (s) { s.setAttribute("data-nk-foam-processed", "1"); });
}

// ── Foam Party detail page — fix hardcoded inflatable duration row ─
function cleanupFoamPartyDetailPage() {
  if (!window.location.pathname.match(/^\/rentals\/kids-foam-party\/?/)) return;

  document.querySelectorAll(".facts-grid article").forEach(function (article) {
    const label = article.querySelector("span")?.textContent?.trim();
    if (label === "Rental duration") {
      const val = article.querySelector("strong");
      if (val && val.textContent.includes("6 hrs")) {
        val.textContent = "Priced per hour";
      }
    }
  });
}

function enhanceEssentialsGallery() {
  document.querySelectorAll(".seo-gallery-link:not([data-nk-ee])").forEach(function (card) {
    card.dataset.nkEe = "1";
    const img = card.querySelector("img");
    const src = img ? (img.getAttribute("src") || "") : "";
    let cfg = null;
    if (src.indexOf("black-padded-folding-chairs") !== -1)      cfg = { type: "ee",   id: EE_CHAIR_ID,  name: "Black padded folding chairs", unit: EE_CHAIR_PRICE };
    else if (src.indexOf("white-folding-chairs") !== -1)        cfg = { type: "ee",   id: EE_WCHAIR_ID, name: "White folding chairs",        unit: EE_WCHAIR_PRICE };
    else if (src.indexOf("6ft-rectangular-tables") !== -1)      cfg = { type: "ee",   id: EE_TABLE_ID,  name: "6 ft rectangular tables",     unit: EE_TABLE_PRICE };
    else if (src.indexOf("10x10-pop-up-tent") !== -1)           cfg = { type: "tent", id: "product-10x10-pop-up-tent" };
    else if (src.indexOf("10x20-pole-tent") !== -1)             cfg = { type: "tent", id: "product-10x20-pole-tent" };
    else if (src.indexOf("red-carpet-stanchion-set") !== -1)   cfg = { type: "ee",   id: CARPET_ID,    name: "Red carpet & gold stanchions", unit: CARPET_PRICE };
    else if (src.indexOf("large-party-speaker") !== -1)        cfg = { type: "ee",   id: BIG_SPEAKER_ID, name: "Large party speaker (mic included)", unit: BIG_SPEAKER_PRICE };
    else if (src.indexOf("party-speaker") !== -1)              cfg = { type: "ee",   id: SPEAKER_ID,   name: "Party speaker (mic included)", unit: SPEAKER_PRICE };
    else if (src.indexOf("led-dance-floor") !== -1)             cfg = { type: "item", id: "product-led-dance-floor", name: "LED Dance Floor", unit: 1099, label: "Request a Quote" };
    if (!cfg) return;
    if (card.querySelector(".nk-add-to-quote")) return;

    const btn = document.createElement("button");
    btn.type = "button";
    btn.dataset.nkId = cfg.id;
    const inCart = loadCart().some(function (i) { return i.id === cfg.id; });
    btn.className = "nk-add-to-quote nk-gallery-add" + (inCart ? " in-cart" : "");
    const addLabel = cfg.label || "Add to Quote";
    if (cfg.label) btn.dataset.nkLabel = cfg.label;
    btn.textContent = inCart ? "In Quote ✓" : addLabel;

    btn.addEventListener("click", function (e) {
      // Button lives inside the gallery link — stop the navigation.
      e.preventDefault();
      e.stopPropagation();
      let cart = loadCart();
      const nowIn = cart.some(function (i) { return i.id === cfg.id; });
      if (nowIn) {
        saveCart(cart.filter(function (i) { return i.id !== cfg.id; }));
        updateBar();
      } else {
        if (cfg.type === "tent") {
          const t = TENT_PRICING[cfg.id];
          cart.push({ id: cfg.id, name: t.name + " (rental only)", price: t.base, isInflatable: false });
        } else if (cfg.type === "item") {
          cart.push({ id: cfg.id, name: cfg.name, price: cfg.unit, isInflatable: false });
        } else {
          cart.push({ id: cfg.id, name: cfg.name + " × 1", price: cfg.unit, isInflatable: false });
        }
        saveCart(cart);
        updateBar();
        openPanel(); // adjust quantities / service level in the panel
      }
      const after = loadCart().some(function (i) { return i.id === cfg.id; });
      btn.textContent = after ? "In Quote ✓" : addLabel;
      btn.classList.toggle("in-cart", after);
    });

    card.appendChild(btn);
  });
}

function enhanceAll() {
  cleanupPhotBoothSection();
  cleanupFoamPartySection();
  enhanceProductCards();
  enhancePackageCards();
  enhanceProductDetail();
  enhanceLawnGameCards();
  enhanceEssentialsGallery();
  injectPhotBoothSection();
  cleanupBoothDetailPage();
  cleanupFoamPartyDetailPage();
}

// ── Init (idempotent, runs once) ─────────────────────────────────
function init() {
  try {
    if (window.NovaQuoteCartInitialized) return;
    window.NovaQuoteCartInitialized = true;

    buildBar();
    buildPanel();
    updateBar();
    enhanceAll();

    let observerBusy = false;
    const observer = new MutationObserver(() => {
      if (observerBusy) return;
      observerBusy = true;
      requestAnimationFrame(() => { enhanceAll(); observerBusy = false; });
    });
    observer.observe(document.body, { childList: true, subtree: true });

    const scheduleEnhance = () => setTimeout(enhanceAll, 100);
    window.addEventListener("popstate", scheduleEnhance);
    if (!window.NovaQuoteCartHistoryPatched) {
      window.NovaQuoteCartHistoryPatched = true;
      ["pushState", "replaceState"].forEach((method) => {
        const orig = history[method];
        history[method] = function (...args) {
          const result = orig.apply(this, args);
          scheduleEnhance();
          return result;
        };
      });
    }
  } catch (err) {
    console.error("Nova Quote Cart failed:", err);
  }
}

if (typeof window !== "undefined" && typeof document !== "undefined") {
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init, { once: true });
  } else {
    init();
  }
}
