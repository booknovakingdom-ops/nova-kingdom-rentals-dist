"""Owner request Dec 28, 2026: show bigger setup & takedown amounts WITHOUT changing any price.
Displayed setup per item: under $100 -> $150, exactly $100 -> $199, over $100 -> $299, games ($49) -> $100.
Package setup labels recomputed with the same multi-item rule (highest full, each extra $25 less).
Labels/text only: item and package prices, cart totals and the cart's internal maths are unchanged.
Idempotent: only rewrites the old amounts."""
import json, re, sys, pathlib
sys.path.insert(0, "scripts")
from price_setup_included import dump_like

NEW = {149: 299, 125: 299, 100: 199, 99: 150, 75: 150, 49: 100}
PKG = {"Family Kingdom": (149, 350), "Adventure Kingdom": (174, 399), "Rush Party": (199, 499),
       "Royal Fun": (272, 599), "Royal Kingdom": (397, 973), "Full Kingdom Takeover": (672, 1647)}
money = lambda n: "${:,}".format(n)

def walk(o, fn):
    if isinstance(o, dict): return {k: walk(v, fn) for k, v in o.items()}
    if isinstance(o, list): return [walk(v, fn) for v in o]
    if isinstance(o, str): return fn(o)
    return o

GLOBAL = [
    (r"((?:72 ft Obstacle Course|Nova Electric Tropic) )\$149(, Meltdown Challenge )\$149(, Crown Play Palace )\$125(, Crown Rush 42 )\$125(, Crown Safari )\$100(, Nova Surf Slide )\$100(, Nova Reef Runner )\$100(; Crown Pirate Adventure and Crown Island Combo with Pool )\$99(; [^$]{0,200}?)\$75( each; [^$]{0,120}?)\$49( each)",
     r"\g<1>$299\g<2>$299\g<3>$299\g<4>$299\g<5>$199\g<6>$199\g<7>$199\g<8>$150\g<9>$150\g<10>$100\g<11>"),
    (r"\$75 to \$125 per inflatable", "$150 to $299 per inflatable"),
    (r"\$75–\$125 per inflatable", "$150–$299 per inflatable"),
    (r"\$75 to \$100 per slide", "$150 to $199 per slide"),
    (r"\$75 to \$150 per item", "$150 to $299 per item"),
    (r"\$49 to \$149 per item", "$100 to $299 per item"),
    (r"\$49 per game, \$75 for Crown Climber, \$149 for Meltdown Challenge", "$100 per game, $150 for Crown Climber, $299 for Meltdown Challenge"),
    (r"\$35 per game \(\$75 for Crown Climber, \$150 for Meltdown Challenge\)", "$100 per game ($150 for Crown Climber, $299 for Meltdown Challenge)"),
    (r"Inflatable Foam Pit has a \$75 setup", "Inflatable Foam Pit has a $150 setup"),
    (r"(Inflatable Foam Pit[^\n\"]{0,40}setup & takedown )\$75", r"\g<1>$150"),
]
for name, (o, n) in PKG.items():
    GLOBAL.append((r"(%s[^;()\"]{0,40}\(includes )%s( setup)" % (re.escape(name), re.escape(money(o))), r"\g<1>%s\g<2>" % money(n)))

def glob(s):
    for a, b in GLOBAL: s = re.sub(a, b, s)
    return s

def per_product(old, new):
    def fn(s):
        s = re.sub(r"\$%d( setup)" % old, money(new) + r"\1", s)
        s = re.sub(r"(setup (?:&|and) takedown )\$%d\b" % old, r"\g<1>" + money(new), s)
        return glob(s)
    return fn

changed = []
# products.json: per-product labels
p = pathlib.Path("data/products.json"); raw = p.read_text(); data = json.loads(raw)
out = []
for prod in data:
    old = prod.get("setupFee")
    if isinstance(old, int) and old in NEW and prod.get("setupLabelReview") != "2026-12-28":
        prod = walk(prod, per_product(old, NEW[old])); prod["setupFee"] = NEW[old]; prod["setupLabelReview"] = "2026-12-28"
    else:
        prod = walk(prod, glob)
    out.append(prod)
if out != data: p.write_text(dump_like(raw, out)); changed.append(str(p))
# packages.json
p = pathlib.Path("data/packages.json"); raw = p.read_text(); data = json.loads(raw)
out = []
for pk in data:
    if pk.get("name") in PKG:
        o, n = PKG[pk["name"]]
        pk = walk(pk, lambda s, o=o, n=n: glob(re.sub(r"%s( setup)" % re.escape(money(o)), money(n) + r"\1", s)))
        if pk.get("setupFee") == money(o): pk["setupFee"] = money(n)
    out.append(pk)
if out != data: p.write_text(dump_like(raw, out)); changed.append(str(p))
# every other JSON data file + text files: global phrases only
files = [f for f in pathlib.Path("data").rglob("*.json") if f.name not in ("products.json", "packages.json", "siteInfo.json")]
for f in files:
    raw = f.read_text()
    try: d = json.loads(raw)
    except Exception: continue
    nd = walk(d, glob)
    if nd != d: f.write_text(dump_like(raw, nd)); changed.append(str(f))
for f in ["llms.txt", "assets/all-rentals.mjs", "scripts/make_all_rentals_page.py"]:
    f = pathlib.Path(f)
    if f.exists():
        raw = f.read_text(); new = glob(raw)
        if new != raw: f.write_text(new); changed.append(str(f))
print(len(changed), "files changed")
