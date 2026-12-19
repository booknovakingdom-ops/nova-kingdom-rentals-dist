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
  princess: "ice palace", princesses: "ice palace", queen: "ice palace", pink: "ice palace", girl: "ice palace", girls: "ice palace", palace: "palace", king: "kingdom",
  ice: "ice", frozen: "ice", snow: "ice", winter: "ice",
  safari: "safari", jungle: "safari", animal: "safari dino", animals: "safari dino", zoo: "safari",
  tropical: "island reef surf", beach: "island surf", island: "island", surf: "surf", reef: "reef",
  toddler: "toddler", toddlers: "toddler", baby: "toddler", little: "toddler climber",
  weddings: "wedding tent chairs tables photo booth dance floor", birthday: "birthday", party: "package", parties: "package",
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
  car: "rush obstacle", cars: "rush obstacle", racecar: "rush obstacle", truck: "obstacle", trucks: "obstacle", monster: "obstacle",
  train: "obstacle", fire: "obstacle", firetruck: "obstacle", police: "obstacle", tractor: "obstacle",
  unicorn: "palace ice", mermaid: "island surf", dragon: "dino", superhero: "quest dash", spiderman: "quest dash", rocket: "obstacle",
  speedway: "rush obstacle", race: "rush obstacle", racing: "rush obstacle", "42": "rush", "42ft": "rush", "72ft": "72",
  lion: "safari", lions: "safari", wild: "safari", treasure: "pirate", luau: "island", palm: "island", sprint: "dash",
  rock: "climber", shooting: "hoops", sports: "hoops", sport: "hoops", hockey: "hoops", lumberjack: "axe", ax: "axe",
  photobooth: "photo booth", christmas: "ice", xmas: "ice", surfing: "surf", elimination: "meltdown", popup: "10x10",
  garden: "lawn", outdoor: "lawn", wedding: "wedding tent chairs tables photo booth dance floor",
  carnival: "school game", fundraiser: "school community", picnic: "corporate lawn", staff: "corporate",
  lego: "block brick", legos: "block brick", blocks: "block", brick: "block", bricks: "block", monkey: "safari", giraffe: "safari", zebra: "safari", panda: "safari", hawaiian: "island surf", target: "axe darts", bullseye: "axe darts", dartboard: "darts", rope: "tug ring carpet", net: "badminton spikeball", knight: "palace", medieval: "palace", fort: "palace",
  speaker: "speaker", speakers: "speaker", music: "speaker", sound: "speaker", audio: "speaker", bluetooth: "speaker", mic: "speaker", microphone: "speaker", karaoke: "speaker", dj: "speaker", pa: "speaker", stereo: "speaker",
  carpet: "carpet", vip: "carpet", hollywood: "carpet", stanchion: "carpet", stanchions: "carpet", gala: "carpet", aisle: "carpet", oscars: "carpet", celebrity: "carpet", runway: "carpet",
  construction: "rush climber", farm: "safari island", barnyard: "safari island", soft: "toddler",
  school: "school", schools: "school", festival: "festival", community: "community", corporate: "corporate",
};
// what each item LOOKS like in its photo (colours, theme, characters) — search-only words, never shown on the page
const LOOKS = {
  "72-ft-obstacle-course": "tropical palm tree rainbow neon colourful colorful long longest giant huge",
  "meltdown-challenge": "green yellow black stripes hazard arena ring spinning sweeper arm duck jump",
  "crown-play-palace": "castle towers turrets cartoon characters stars red yellow blue green royal medieval kingdom knight king prince fort",
  "crown-rush-42": "building blocks block bricks brick toy rainbow colourful colorful red orange green purple blue tunnel",
  "crown-pirate-adventure": "ship boat captain treasure brown wooden wood sea ocean sail mast",
  "crown-safari": "jungle monkey giraffe zebra panda bunny rabbit flowers animals zoo purple green tunnel",
  "nova-surf-slide": "palm tree tropical beach surfboard sunset hawaiian luau rainbow pink green orange blue waves",
  "nova-reef-runner": "rainbow neon pink orange blue green maze tunnel tubes rings",
  "crown-island-combo-with-pool": "palm tree tropical beach purple blue double slide splash",
  "crown-cascade": "building blocks block bricks brick toy rainbow colourful colorful red yellow green blue purple splash",
  "crown-quest": "building blocks block bricks brick toy rainbow colourful colorful maze tunnel",
  "crown-island-combo": "palm tree tropical beach purple blue double slide",
  "crown-climber": "yellow red green rock wall climbing wall",
  "crown-dino-combo": "trex dinosaur green yellow jungle palm roar prehistoric",
  "crown-ice-palace-combo": "pink blue castle princess snow ice winter frozen sparkle girl",
  "crown-dash": "rainbow arches tunnel red yellow green blue primary colours colourful colorful maze",
  "360-video-booth": "spinning platform ring light slow motion video selfie",
  "mirror-photo-booth": "mirror selfie glam rainbow led lights frame",
  "gold-camera-photo-booth-enclosure": "gold camera white cube enclosure glowing lights",
  "crown-axe-challenge": "target bullseye log brown lumberjack",
  "crown-kick-darts": "soccer ball dartboard target football black",
  "nova-hoops-challenge": "basketball hoop shooting arcade red yellow blue",
  "kids-foam-party": "foam cannon machine bubbles yellow",
  "inflatable-foam-pit": "foam bubbles pit pool yellow blue",
  "10x10-pop-up-tent": "white canopy pop up shade gazebo",
  "10x20-pole-tent": "white pole canopy marquee",
  "generator": "power electricity gas",
  "led-dance-floor": "light up glowing infinity mirror rainbow prom disco",
  "party-speaker": "speaker speakers bluetooth music sound audio mic microphone karaoke dj loud black blue lights small",
  "red-carpet-stanchion-set": "red carpet runner vip hollywood stanchion stanchions posts gold rope ropes velvet entrance aisle prom gala oscars movie star celebrity",
  "large-party-speaker": "speaker speakers bluetooth music sound audio mic microphone karaoke dj loud louder big large wheels green lights",
  "Black Padded Folding Chairs": "black cushioned padded",
  "White Folding Chairs": "white plastic",
  "6 ft Rectangular Tables": "white plastic folding banquet",
  "White Resin Folding Chairs": "white wedding garden resin",
  "Cornhole": "wooden wood boards bean bags red blue",
  "Giant Connect 4": "giant blue red yellow four in a row",
  "Giant Jenga": "wooden wood blocks tower stacking tumbling",
  "Ladder Toss": "ladder golf bolas balls",
  "Ring Toss": "rope rings wooden wood pegs",
  "Badminton": "net rackets racquets shuttlecock birdie",
  "Tug of War": "rope team",
  "Bocce Ball": "balls red green lawn bowling",
  "Spikeball": "net ball roundnet yellow",
  "Giant Tic Tac Toe": "x o wooden wood noughts crosses",
  "Croquet": "mallets balls wickets",
  "Birch Wood Washer Toss": "wooden wood boxes washers red blue",
};
const look = (k) => LOOKS[k] || "";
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

// multi-word phrases people type, mapped before single words
const PHRASES = [
  ["race car", "rush obstacle"], ["large bouncy castle", "play palace"], ["giant castle", "play palace"],
  ["big slide", "surf"], ["tall slide", "surf"], ["giant slide", "surf"], ["18ft slide", "surf"], ["18 ft slide", "surf"],
  ["slip and slide", "cascade water slide"], ["slip n slide", "cascade water slide"], ["pop up tent", "10x10"], ["pole tent", "10x20"],
  ["party tent", "10x20"], ["big tent", "10x20"], ["light up dance floor", "led dance floor"], ["light up floor", "led dance floor"],
  ["disco floor", "led dance floor"], ["corn hole", "cornhole"], ["bean bag toss", "cornhole"], ["connect four", "connect"], ["connect 4", "connect"],
  ["tumbling blocks", "jenga"], ["axe throwing", "axe"], ["ax throwing", "axe"], ["soccer darts", "kick darts"], ["football darts", "kick darts"],
  ["giant darts", "kick darts"], ["rock wall", "climber"], ["climbing wall", "climber"], ["mini obstacle", "dash"], ["foam cannon", "foam"],
  ["bubble party", "foam"], ["mirror booth", "mirror"], ["spinning camera", "360"], ["all in one", "package"], ["combo deal", "package"],
  ["field day", "school obstacle"], ["fun fair", "school game"], ["company picnic", "corporate lawn"], ["staff party", "corporate"],
  ["under the sea", "island surf"], ["soft play", "toddler"], ["ice palace", "ice palace"], ["yard games", "lawn"],
];
// owner's "Wanted" table: what to show first when they search a theme we don't own yet
const SHOW_FIRST = {
  car: ["crown-rush-42", "72-ft-obstacle-course"], cars: ["crown-rush-42", "72-ft-obstacle-course"], racecar: ["crown-rush-42", "72-ft-obstacle-course"],
  unicorn: ["crown-play-palace", "crown-ice-palace-combo"], princess: ["crown-ice-palace-combo", "crown-play-palace"],
  superhero: ["crown-quest", "crown-dash"], construction: ["crown-rush-42", "crown-climber"], farm: ["crown-safari", "crown-island-combo"],
  barnyard: ["crown-safari", "crown-island-combo"], mermaid: ["crown-island-combo", "nova-surf-slide"], hockey: ["nova-hoops-challenge", "crown-kick-darts"],
  toddler: ["crown-play-palace", "crown-dino-combo"], soft: ["crown-play-palace", "crown-dino-combo"],
  knight: ["crown-play-palace"], medieval: ["crown-play-palace"], fort: ["crown-play-palace"],
  monkey: ["crown-safari"], giraffe: ["crown-safari"], zebra: ["crown-safari"], panda: ["crown-safari"],
  lego: ["crown-rush-42", "crown-quest", "crown-cascade"], block: ["crown-rush-42", "crown-quest", "crown-cascade"], brick: ["crown-rush-42", "crown-quest", "crown-cascade"],
  hollywood: ["red-carpet-stanchion-set"], vip: ["red-carpet-stanchion-set"], gala: ["red-carpet-stanchion-set"], carpet: ["red-carpet-stanchion-set"],
  slip: ["crown-cascade", "nova-surf-slide"], sports: ["nova-hoops-challenge", "crown-kick-darts"],
};
const TOWNS = new Set(["alberton", "alma", "amherst", "andover", "andrews", "annapolis", "antigonish", "antoine", "arichat", "armdale", "aylesford", "baddeck", "bank", "barrington", "basin", "bathurst", "beaver", "bedford", "beechville", "belfast", "beresford", "berwick", "bible", "blacks", "blockhouse", "borden", "bouctouche", "brackley", "bridgetown", "bridgewater", "bristol", "brookfield", "brooklyn", "caledonia", "campbellton", "canning", "canso", "cap", "caraquet", "carleton", "cavendish", "charlottetown", "chester", "chipman", "church", "clayton", "coldbrook", "cole", "cookville", "cornwall", "cove", "crapaud", "cross", "dalhousie", "dartmouth", "dieppe", "digby", "doaktown", "dominion", "eastern", "edmundston", "elmsdale", "enfield", "fairview", "fall", "falmouth", "florenceville", "fredericton", "gagetown", "george", "georgetown", "germany", "glace", "glasgow", "greenwood", "guysborough", "halifax", "hammonds", "hampton", "hantsport", "hanwell", "hartland", "hawkesbury", "head", "hebbville", "herring", "hill", "hillsborough", "hood", "hubbards", "hunter", "inflatable", "inverness", "islands", "italy", "john", "johns", "junction", "kedgwick", "kensington", "kentville", "kingston", "lahave", "lam", "lawrencetown", "liverpool", "lockeport", "louisbourg", "lunenburg", "mahone", "margarets", "martins", "maryland", "mcadam", "memramcook", "middleton", "milton", "minas", "mines", "minto", "miramichi", "miscouche", "moncton", "montague", "morell", "mouton", "mulgrave", "murray", "musquodoboit", "nackawic", "neguac", "norton", "nova", "oleary", "onard", "oromocto", "oxford", "park", "parrsboro", "passage", "pel", "perth", "peters", "petit", "petitcodiac", "petite", "pictou", "plains", "plaster", "pleasantville", "porters", "prospect", "pugwash", "que", "quentin", "quispamsis", "rentals", "rexton", "richibucto", "riverport", "riverview", "rivi", "rocher", "rock", "rockingham", "rogersville", "ross", "rothesay", "rustico", "saint", "salisbury", "sambro", "scotia", "sea", "shediac", "sheet", "shelburne", "shippagan", "shore", "souris", "springhill", "spryfield", "stellarton", "stephen", "stewiacke", "stratford", "summerside", "sussex", "sydney", "tantallon", "tatamagouche", "ticamp", "tignish", "timberlea", "tracadie", "trenton", "truro", "tusket", "tyne", "uniacke", "valley", "victoria", "waterford", "waverley", "wellington", "western", "westfield", "westville", "weymouth", "whycocomagh", "williams", "windsor", "wolfville", "wood", "woodstock", "yarmouth", "sackville", "nb", "pei", "pe", "nl", "newfoundland", "brunswick", "prince", "edward", "atlantic", "canada", "maritimes", "hrm", "johns"]);

// themes / items we don't carry yet → show the closest items AND "tell us your date, we might add it"
const NOT_YET = new Set(["car", "cars", "racecar", "truck", "trucks", "monster", "train", "fire", "firetruck", "police", "tractor",
  "construction", "farm", "barnyard", "hockey", "toddler", "soft",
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
        p.image, [p.category, p.tagline, p.shortDescription, (p.bestFor || []).join(" "), (p.features || []).join(" "), look(p.slug)].join(" "), 3));
    });
    (packages || []).forEach((p) => out.push(entry(p.name + " Package", "/packages", "Party package", p.price, p.image,
      ["package party birthday bundle", (p.included || []).join(" "), p.badge].join(" "), 2)));
    (lawn || []).forEach((g) => out.push(entry(g.name, "/lawn-game-rentals", "Lawn game", /cornhole|connect/i.test(g.name) ? "$45" : "$30", g.image,
      "lawn game " + (g.description || "") + " " + look(g.name), 1)));
    ((tc && tc.items) || []).filter((i) => !/tent|dance floor|speaker|carpet/i.test(i.name)).forEach((i) => out.push(entry(i.name, "/table-and-chair-rentals",
      "Tables & chairs", (i.price || "").split(" ·")[0], i.image, "chairs tables seating wedding event essentials " + look(i.name), 2)));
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
  const d = [];
  for (let i = 0; i <= a.length; i++) { d[i] = [i]; }
  for (let j = 0; j <= b.length; j++) d[0][j] = j;
  for (let i = 1; i <= a.length; i++) {
    let best = max + 1;
    for (let j = 1; j <= b.length; j++) {
      const c = a[i - 1] === b[j - 1] ? 0 : 1;
      d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + c);
      if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) d[i][j] = Math.min(d[i][j], d[i - 2][j - 2] + 1);
      best = Math.min(best, d[i][j]);
    }
    if (best > max) return max + 1;
  }
  return d[a.length][b.length];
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

function parse(q) {
  let t = " " + norm(q) + " ";
  PHRASES.forEach(([ph, to]) => { const n = " " + norm(ph) + " "; if (t.includes(n)) t = t.split(n).join(" " + to + " "); });
  const town = [], qw = [];
  t.split(" ").filter(Boolean).forEach((w) => {
    if (STOP.has(w)) return;
    if (TOWNS.has(w) && !SYN[w] && !(VOCAB && VOCAB.has(stem(w)))) { town.push(w); return; }
    qw.push(w);
  });
  return { qw, town, raw: words(q) };
}

function search(q) {
  const { qw, raw } = parse(q);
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
  const pin = [];
  const BIGW = new Set(["big", "large", "biggest", "huge", "largest", "giant"]);
  const GENERAL = new Set(["castle", "bounce", "bouncy", "house", "inflatable", "inflatables", "obstacle", "course", "jumper", "bouncer", "unit", "one", "play", "palace"]);
  if (raw.some((w) => BIGW.has(w)) && raw.every((w) => BIGW.has(w) || GENERAL.has(w) || STOP.has(w) || TOWNS.has(w)))
    ["crown-play-palace", "72-ft-obstacle-course", "crown-rush-42"].forEach((x) => pin.push(x));
  raw.forEach((w) => (SHOW_FIRST[w] || SHOW_FIRST[stem(w)] || []).forEach((slug) => { if (!pin.includes(slug)) pin.push(slug); }));
  scored.forEach((x) => { const i = pin.findIndex((slug) => x.e.url === "/rentals/" + slug); if (i >= 0) x.score += 1000 - i; });
  pin.forEach((slug, i) => { if (!scored.some((x) => x.e.url === "/rentals/" + slug)) { const e = INDEX.find((x) => x.url === "/rentals/" + slug); if (e) scored.push({ e, score: 1000 - i }); } });
  scored.sort((a, b) => b.score - a.score || a.e.name.localeCompare(b.e.name));
  const seen = new Set();
  return scored.filter((x) => { const k = x.e.name + x.e.url; if (seen.has(k)) return false; seen.add(k); return true; }).slice(0, 8).map((x) => x.e);
}

// ── UI ───────────────────────────────────────────────────────────
const CSS = `
.nk-s-btn{display:inline-flex;align-items:center;justify-content:center;gap:6px;border:1px solid rgba(240,209,106,.55);background:rgba(255,255,255,.06);color:#fff;border-radius:999px;height:40px;min-width:40px;padding:0 12px;font:inherit;font-weight:700;font-size:.9rem;cursor:pointer}
.nk-s-btn svg{width:18px;height:18px;flex:0 0 18px}
.site-header .nk-s-btn{margin-left:8px}
@media(max-width:899px){.site-header .header-inner{display:flex;align-items:center;gap:10px}
.site-header .nk-s-btn{flex:1 1 auto;min-width:0;margin:0;height:46px;justify-content:flex-start;padding:0 14px;background:#fff;color:#5b6273;border:2px solid #f0d16a;font-weight:600;font-size:.95rem;overflow:hidden}
.site-header .nk-s-btn svg{color:#16203a;flex:0 0 auto}.site-header .nk-s-btn span{white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.site-header .nk-s-btn .d{display:none}}
@media(min-width:900px){.site-header .nk-s-btn .m{display:none}}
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
#nk-s-res .nk-s-place{margin:2px 0 6px;padding:10px 12px;border-radius:12px;background:#eef6ff;color:#16203a;font-size:.9rem;font-weight:600;line-height:1.4}
#nk-s-res a.nk-s-req2{border:2px dashed #e2b93b;margin:8px 0 2px;background:#fffbea}
#nk-s-res a.nk-s-req2 .pr{color:#16203a}
#nk-s-res .empty a{display:inline;padding:0;color:#2563a8;font-weight:700}
#nk-s-tips{padding:8px 14px 14px;font-size:.85rem;color:#6b7180}
#nk-s-tips button{border:1px solid #e7dfc8;background:#fff;border-radius:999px;padding:6px 12px;margin:4px 6px 0 0;font:inherit;font-size:.85rem;cursor:pointer;color:#16203a}
`;
const ICON = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.6-3.6"/></svg>';
const TIPS = ["Chairs", "Dinosaur", "Water slide", "Photo booth", "Obstacle course", "Tent", "Foam party", "Packages"];
let ov, input, res, sel = -1, current = [], lastSent = "", lastKind = "site search";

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
  const { qw, raw } = parse(q);
  if (raw.some((w) => NOT_YET.has(w))) return true;
  if (!qw.length) return false;
  if (qw.some((w) => NOT_YET.has(w) || NOT_YET.has(stem(w)))) return true;
  // a word we don't know at all (no product, synonym or close spelling)
  return qw.some((w) => w.length >= 3 && !SYN[w] && !SYN[stem(w)] && meanings(w).every((m) => !VOCAB.has(m)));
}
function requestCard(q) {
  const href = "/contact?want=" + encodeURIComponent(q) + "&interest=" + encodeURIComponent("Not sure yet");
  return '<a class="nk-s-req" href="' + esc(href) + '" data-req="1"><span class="ph" aria-hidden="true">✨</span><span><b>Don’t see a “' + esc(q) +
    '” yet?</b><small>Tell us your date and town — requests decide what we add next, and for big events booked well ahead we sometimes bring a requested piece in early.</small></span><span class="pr">Request it →</span></a>';
}

function requestRow(q) {
  const href = "/contact?want=" + encodeURIComponent(q) + "&interest=" + encodeURIComponent("Not sure yet");
  return '<a class="nk-s-req2" href="' + esc(href) + '" data-req="1"><span><b>Looking for something else?</b><small>Tell us your date and town — we review every request.</small></span><span class="pr">Request it →</span></a>';
}

function render(q) {
  sel = current.length ? 0 : -1;
  ov.querySelector("#nk-s-tips").hidden = !!q;
  if (!q) { res.innerHTML = ""; return; }
  const ask = notYet(q);
  const { town } = parse(q);
  lastKind = !current.length ? "zero-result" : ask ? "wanted" : "site search";
  const placeWords = ["near", "me", "delivery", "deliver", "area", "areas", "local", "nearby", "town", "city", "province"];
  const place = town.length || words(q).some((w) => placeWords.includes(w));
  const townNote = place ? '<div class="nk-s-place">🚚 We deliver across all of Atlantic Canada. Delivery is quoted by address.</div>' : "";
  if (!current.length) {
    sel = -1;
    res.innerHTML = requestCard(q) + townNote + '<div class="empty">Or browse <a href="/all-rentals">all rentals &amp; prices</a>.</div>';
    return;
  }
  res.innerHTML = townNote + (ask ? requestCard(q) + '<div class="empty" style="padding:6px 12px 2px;font-weight:700">Closest in our lineup now:</div>' : "") + current.map((r, i) => '<a href="' + esc(r.url) + '" data-i="' + i + '" role="option" aria-selected="' + (i === 0) + '">' +
    (r.image ? '<img src="' + esc(r.image) + '" alt="" loading="lazy">' : '<span class="ph" aria-hidden="true">' + (r.kind === "Guide" ? "📖" : r.kind === "Category" ? "🗂️" : "➜") + "</span>") +
    "<span><b>" + esc(r.name) + "</b><small>" + esc(r.kind) + "</small></span>" + (r.price ? '<span class="pr">' + esc(r.price) + "</span>" : "") + "</a>").join("") + (ask ? "" : requestRow(q));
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
  try { if (typeof window.fbq === "function") window.fbq("track", "Search", { search_string: q, content_category: lastKind }); } catch (e) {}
  try { if (typeof window.gtag === "function") window.gtag("event", "search", { search_term: q, result_type: lastKind }); } catch (e) {}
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
    b.innerHTML = ICON + '<span class="d">Search</span><span class="m">Search rentals — chairs, dino…</span>';
    b.addEventListener("click", () => open());
    const cta = inner.querySelector(".header-cta");
    if (cta) cta.insertAdjacentElement("beforebegin", b); else inner.appendChild(b);
  }
  const bar = document.getElementById("nk-s-bar");
  if (bar) bar.remove();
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
