// Rendered-page SEO check in a real browser (Playwright/Chromium), run in CI on a local
// copy of the built site served like Hostinger (static files, dir -> index.html, missing -> 404).
//
// Checks a sample of pages (home, product, category, all-rentals, FAQ, contact, random
// location pages) for: JS errors, an H1, no noindex, self canonical, no horizontal
// overflow at phone width. Then re-tests pages with SLOW page data (3 s delay) and with
// FAILED page data (data requests aborted): a legitimate page must never end up noindexed
// or shown as "not found". Finally a missing URL must return a real 404.
//
// Usage: node scripts/seo/render_check.mjs [--json out.json] [--samples 6]
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
let pw;
try { pw = require("playwright"); } catch { pw = require(process.env.PLAYWRIGHT_MODULE || "/opt/node-tools/node_modules/playwright/index.js"); }
const ROOT = path.resolve(path.dirname(new URL(import.meta.url).pathname), "../..");
const args = process.argv.slice(2);
const opt = (k, d) => { const i = args.indexOf(k); return i >= 0 ? args[i + 1] : d; };
const BASE = "https://novakingdomrentals.com";
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css", ".json": "application/json",
  ".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".svg": "image/svg+xml", ".webp": "image/webp", ".mp4": "video/mp4", ".xml": "application/xml", ".txt": "text/plain", ".ico": "image/x-icon" };

const server = http.createServer((req, res) => {
  let p = decodeURIComponent(new URL(req.url, "http://x").pathname);
  let f = path.join(ROOT, p);
  if (!f.startsWith(ROOT)) { res.writeHead(403); return res.end(); }
  try { if (fs.statSync(f).isDirectory()) f = path.join(f, "index.html"); } catch {}
  if (!fs.existsSync(f)) {
    const nf = path.join(ROOT, "404.html");
    res.writeHead(404, { "Content-Type": "text/html; charset=utf-8" });
    return res.end(fs.existsSync(nf) ? fs.readFileSync(nf) : "Not found");
  }
  res.writeHead(200, { "Content-Type": TYPES[path.extname(f)] || "application/octet-stream" });
  fs.createReadStream(f).pipe(res);
}).listen(0);
const ORIGIN = `http://127.0.0.1:${server.address().port}`;

const state = JSON.parse(fs.readFileSync(path.join(ROOT, "scripts/seo/state/page-state.json"), "utf8"));
const urls = Object.keys(state).map((u) => u.replace(BASE, "") || "/");
const loc = urls.filter((u) => /-(ns|nb|pei)$/.test(u));
const pick = (arr, n) => { const out = []; const a = [...arr]; for (let i = 0; i < n && a.length; i++) out.push(a.splice(Math.floor(Math.random() * a.length), 1)[0]); return out; };
const sample = ["/", "/all-rentals", "/faq", "/contact", urls.find((u) => u.startsWith("/rentals/")) || "/rentals",
  urls.find((u) => u === "/obstacle-course-rentals") || "/packages", ...pick(loc, Number(opt("--samples", 6)))];

const launch = process.env.CHROME_PATH ? { executablePath: process.env.CHROME_PATH } : (fs.existsSync("/opt/pw-browsers/chromium-1243/chrome-linux64/chrome") ? { executablePath: "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome" } : {});
const browser = await pw.chromium.launch({ ...launch, args: ["--no-sandbox"] });
const issues = [];
const add = (severity, where, detail) => issues.push({ severity, where, detail });

async function visit(p, mode) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 } });
  await ctx.route(/facebook|googletagmanager|google-analytics|doubleclick|api\.web3forms/, (r) => r.abort());
  if (mode === "slow") await ctx.route("**/data/**", async (r) => { await new Promise((s) => setTimeout(s, 3000)); r.continue(); });
  if (mode === "fail") await ctx.route(/\/data\/(seo\/|products\.json|seoPages\.json)/, (r) => r.abort());
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const resp = await page.goto(ORIGIN + p, { waitUntil: "networkidle", timeout: 60000 }).catch((e) => null);
  await page.waitForTimeout(mode === "slow" ? 4500 : 1500);
  const r = await page.evaluate(() => ({
    robots: document.querySelector('meta[name="robots"]')?.content || "",
    canonical: document.querySelector('link[rel="canonical"]')?.href || "",
    h1: document.querySelector("h1")?.textContent?.trim() || "",
    notFound: /That page was not found/.test(document.body.innerText),
    overflow: document.documentElement.scrollWidth - window.innerWidth,
  })).catch(() => ({ robots: "", canonical: "", h1: "", notFound: false, overflow: 0 }));
  await ctx.close();
  return { status: resp ? resp.status() : 0, errors, ...r };
}

for (const p of sample) {
  const r = await visit(p, "normal");
  if (r.status !== 200) add("critical", p, `HTTP ${r.status}`);
  if (/noindex/i.test(r.robots)) add("critical", p, "rendered page is noindex");
  if (r.notFound) add("critical", p, "renders 'page not found' (soft 404)");
  if (!r.h1) add("critical", p, "no H1 after render");
  if (r.canonical && r.canonical.replace(/\/$/, "") !== (BASE + p).replace(/\/$/, "")) add("critical", p, `canonical ${r.canonical}`);
  if (r.errors.length) add("warning", p, `JS errors: ${r.errors.slice(0, 2).join(" | ")}`);
  if (r.overflow > 4) add("warning", p, `horizontal overflow ${r.overflow}px at 390px width`);
}
for (const mode of ["slow", "fail"]) {
  for (const p of [sample[4], ...sample.slice(6, 9)]) {
    const r = await visit(p, mode);
    if (/noindex/i.test(r.robots)) add("critical", p, `${mode} page data -> noindex`);
    if (mode === "slow" && r.notFound) add("critical", p, "slow page data -> 'not found'");
  }
}
{
  const ctx = await browser.newContext();
  const page = await ctx.newPage();
  const resp = await page.goto(ORIGIN + "/nk-render-check-missing-page", { waitUntil: "domcontentloaded" });
  if (resp.status() !== 404) add("critical", "/nk-render-check-missing-page", `missing URL returned ${resp.status()}`);
  await ctx.close();
}
await browser.close();
server.close();
const crit = issues.filter((i) => i.severity === "critical").length;
const result = { checked: sample, critical: crit, warnings: issues.length - crit, issues };
const out = opt("--json");
if (out) fs.writeFileSync(out, JSON.stringify(result, null, 1));
console.log(`### Rendered browser check\n\n- Pages: ${sample.join(", ")}\n- Slow and failed page-data simulations on ${[sample[4], ...sample.slice(6, 9)].join(", ")}\n- Critical: **${crit}**, warnings: **${issues.length - crit}**`);
for (const i of issues) console.log(`  - ${i.severity === "critical" ? "🔴" : "🟡"} ${i.where} — ${i.detail}`);
process.exit(crit ? 1 : 0);
