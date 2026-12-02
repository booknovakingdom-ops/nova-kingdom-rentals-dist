// Nova Kingdom Rentals — marketing measurement + cookie notice.
// - Meta Pixel standard events (the base Pixel + PageView live in each page's <head>):
//     ViewContent  — a rental / package page is viewed
//     AddToCart    — "Add to Quote" is tapped (adding, not removing)
//     Contact      — a Call / Text / Email link is tapped
//   (Lead is fired by the forms themselves, only after a successful submit.
//    Google Ads lead conversions get wired in when the Google IDs are added.)
// - Google Analytics 4 / Google Ads: loaded only once their IDs are filled in below.
// - A small cookie notice on first visit (dismissal remembered in this browser).
// Purely additive: never moves or edits page content.

const GA4_ID = "";   // e.g. "G-XXXXXXXXXX"  (Google Analytics 4 Measurement ID)
const ADS_ID = "AW-18260259969";   // Google Ads tag ID
const ADS_LEAD_LABEL = "r1T9CLPHxsMdEIHplYNE"; // "Website lead" conversion

function fb(event, params) {
  try { if (typeof window.fbq === "function") window.fbq("track", event, params || {}); } catch (e) {}
}
function g(event, params) {
  try { if (typeof window.gtag === "function") window.gtag("event", event, params || {}); } catch (e) {}
}

// ── Google tag (only when an ID is set) ───────────────────────────
function loadGoogle() {
  const first = GA4_ID || ADS_ID;
  if (!first || window.__nkGtag) return;
  window.__nkGtag = true;
  const s = document.createElement("script");
  s.async = true; s.src = "https://www.googletagmanager.com/gtag/js?id=" + encodeURIComponent(first);
  document.head.appendChild(s);
  window.dataLayer = window.dataLayer || [];
  if (typeof window.gtag !== "function") {
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag("js", new Date());
  }
  if (GA4_ID) window.gtag("config", GA4_ID);
  if (ADS_ID) window.gtag("config", ADS_ID);
  // Every successful form lead (generate_lead) also counts as a Google Ads "Website lead" conversion.
  if (ADS_ID && ADS_LEAD_LABEL) {
    const base = window.gtag;
    window.gtag = function () {
      base.apply(this, arguments);
      if (arguments[0] === "event" && arguments[1] === "generate_lead") {
        base("event", "conversion", { send_to: ADS_ID + "/" + ADS_LEAD_LABEL, value: 1.0, currency: "CAD" });
      }
    };
  }
}

// ── ViewContent on rental / package pages ─────────────────────────
let lastViewed = "";
function checkView() {
  const p = window.location.pathname.replace(/\/+$/, "");
  if (p === lastViewed) return;
  const m = p.match(/^\/rentals\/([^/]+)$/) || p.match(/^\/packages\/([^/]+)$/);
  if (!m) { lastViewed = p; return; }
  // wait for the page heading so the name is right
  const h = document.querySelector("main h1");
  if (!h || !h.textContent.trim()) return;
  lastViewed = p;
  const name = h.textContent.trim();
  const cat = p.indexOf("/packages/") === 0 ? "Package" : "Rental";
  fb("ViewContent", { content_name: name, content_category: cat, content_ids: [m[1]], content_type: "product" });
  g("view_item", { items: [{ item_id: m[1], item_name: name, item_category: cat }] });
}

// ── AddToCart / Contact clicks ────────────────────────────────────
document.addEventListener("click", function (e) {
  const add = e.target.closest && e.target.closest(".nk-add-to-quote");
  if (add) {
    const adding = /add to quote/i.test(add.textContent || "");
    if (adding) {
      const card = add.closest(".product-card, .product-detail-hero, .package-card, .nk-booth-feature-card, .seo-gallery-item");
      const nameEl = card && card.querySelector("h1, h2, h3");
      const name = (nameEl && nameEl.textContent.trim()) || add.dataset.nkId || "Rental";
      fb("AddToCart", { content_name: name, content_ids: [add.dataset.nkId || name], content_type: "product" });
      g("add_to_cart", { items: [{ item_id: add.dataset.nkId || name, item_name: name }] });
    }
    return;
  }
  const a = e.target.closest && e.target.closest('a[href^="tel:"], a[href^="sms:"], a[href^="mailto:"]');
  if (a) {
    const href = a.getAttribute("href") || "";
    const method = href.indexOf("tel:") === 0 ? "call" : href.indexOf("sms:") === 0 ? "text" : "email";
    fb("Contact", { content_name: method });
    g("contact", { method: method });
  }
}, true);

// ── Cookie notice ─────────────────────────────────────────────────
const NOTICE_KEY = "nk_cookie_notice_v1";
function showNotice() {
  try { if (localStorage.getItem(NOTICE_KEY)) return; } catch (e) { return; }
  if (document.getElementById("nk-cookie")) return;
  const st = document.createElement("style");
  st.textContent =
    "#nk-cookie{position:fixed;left:10px;right:10px;bottom:calc(92px + env(safe-area-inset-bottom));z-index:2147483000;max-width:560px;margin:0 auto;" +
    "background:#0b1020;color:#e7e9f2;border:1px solid #f0d16a;border-radius:14px;padding:12px 14px;box-shadow:0 10px 30px rgba(0,0,0,.45);" +
    "font:14px/1.45 -apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Arial,sans-serif;display:flex;gap:12px;align-items:center}" +
    "#nk-cookie p{margin:0;flex:1}#nk-cookie a{color:#f0d16a}" +
    "#nk-cookie button{flex:0 0 auto;background:#f0d16a;color:#1a1300;border:0;border-radius:999px;font-weight:800;padding:10px 16px;min-height:44px;cursor:pointer}" +
    "@media(min-width:900px){#nk-cookie{bottom:20px}}";
  document.head.appendChild(st);
  const box = document.createElement("div");
  box.id = "nk-cookie"; box.setAttribute("role", "region"); box.setAttribute("aria-label", "Cookie notice");
  box.innerHTML = '<p>We use cookies to improve your visit and show you relevant ads on Facebook, Instagram and Google. <a href="/privacy-policy">Learn more</a></p><button type="button">OK</button>';
  box.querySelector("button").addEventListener("click", function () {
    try { localStorage.setItem(NOTICE_KEY, "1"); } catch (e) {}
    box.remove();
  });
  document.body.appendChild(box);
}

function boot() {
  loadGoogle();
  checkView();
  showNotice();
  let busy = false;
  new MutationObserver(function () {
    if (busy) return; busy = true;
    requestAnimationFrame(function () { busy = false; checkView(); });
  }).observe(document.body, { childList: true, subtree: true });
  window.addEventListener("popstate", function () { setTimeout(checkView, 120); });
}
if (!window.__nkTracking) {
  window.__nkTracking = true;
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot, { once: true });
  else boot();
}
