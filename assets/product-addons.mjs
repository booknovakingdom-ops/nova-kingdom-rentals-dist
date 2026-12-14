// Nova Kingdom Rentals — "Upgrade" add-on cards on product pages.
// Data-driven: a product in /data/products.json with an "addOns" array gets one
// section inserted right after its product hero. Never moves or edits React nodes;
// our section is a sibling and is removed when the visitor navigates away.

const CSS = `
#nk-addons{max-width:980px;margin:0 auto;padding:26px 16px 6px}
#nk-addons .ao-eyebrow{display:block;font-size:.78rem;font-weight:800;letter-spacing:.12em;text-transform:uppercase;color:#b8902a;margin:0 0 6px}
#nk-addons h2{font-size:1.35rem;margin:0 0 14px;color:#16203a}
#nk-addons .ao-card{display:grid;gap:0;background:#fff;border:2px solid #f0d16a;border-radius:18px;overflow:hidden;box-shadow:0 10px 26px rgba(22,32,58,.12)}
#nk-addons .ao-img{position:relative;background:#0b1020}
#nk-addons .ao-img img{display:block;width:100%;height:100%;max-height:420px;object-fit:cover}
#nk-addons .ao-soon{position:absolute;left:12px;top:12px;background:#16203a;color:#f0d16a;font-weight:800;font-size:.8rem;border-radius:999px;padding:5px 12px}
#nk-addons .ao-body{padding:18px 18px 20px;color:#16203a}
#nk-addons .ao-body h3{font-size:1.25rem;margin:0 0 8px}
#nk-addons .ao-body p{margin:0 0 12px;line-height:1.55;font-size:.98rem}
#nk-addons .ao-facts{list-style:none;margin:0 0 14px;padding:0;display:grid;gap:8px}
#nk-addons .ao-facts li{background:#f8f4ea;border-radius:12px;padding:9px 12px;font-size:.93rem;line-height:1.4}
#nk-addons .ao-facts b{display:block;font-size:.75rem;letter-spacing:.06em;text-transform:uppercase;color:#8a6a1c;margin-bottom:2px}
#nk-addons .ao-cta{display:inline-block;background:linear-gradient(135deg,#fbe7a1,#e2b93b);color:#16203a;font-weight:800;text-decoration:none;border-radius:999px;padding:12px 22px;box-shadow:0 6px 16px rgba(226,185,59,.35)}
#nk-addons .ao-cta:focus-visible{outline:3px solid #16203a;outline-offset:2px}
@media(min-width:760px){#nk-addons .ao-card{grid-template-columns:1fr 1fr}#nk-addons .ao-img img{max-height:none;min-height:100%}}
`;

let products = null;

function esc(s) { return String(s == null ? "" : s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
function slugFromPath() {
  const m = window.location.pathname.replace(/\/+$/, "").match(/^\/rentals\/([^/]+)$/);
  return m ? m[1] : null;
}

function cardHtml(a) {
  const href = "/contact?ask=" + encodeURIComponent(a.name) + "&interest=" + encodeURIComponent("Photo / Video Booth");
  return '<article class="ao-card">' +
    (a.image ? '<div class="ao-img"><img src="' + esc(a.image) + '" alt="' + esc(a.imageAlt || a.name) + '" loading="lazy" width="1086" height="1100">' +
      (a.status ? '<span class="ao-soon">Coming soon</span>' : "") + "</div>" : "") +
    '<div class="ao-body"><h3>' + esc(a.name) + "</h3><p>" + esc(a.description) + "</p>" +
    '<ul class="ao-facts">' +
      (a.price ? "<li><b>Price</b>" + esc(a.price) + "</li>" : "") +
      (a.size ? "<li><b>Size</b>" + esc(a.size) + "</li>" : "") +
      (a.status ? "<li><b>Availability</b>" + esc(a.status) + "</li>" : "") +
    "</ul>" +
    '<a class="ao-cta" href="' + esc(href) + '">' + esc(a.cta || "Ask About This Add-On") + "</a></div></article>";
}

function sync() {
  const slug = slugFromPath();
  const p = slug && products ? products.find((x) => x.slug === slug && Array.isArray(x.addOns) && x.addOns.length) : null;
  const existing = document.getElementById("nk-addons");
  if (!p) { if (existing) existing.remove(); return; }
  const hero = document.querySelector("main section.product-detail-hero");
  if (!hero) return;
  // place after our product-details section if present, otherwise after the hero
  const pd = document.getElementById("nk-pd");
  const anchor = pd && pd.parentElement === hero.parentElement ? pd : hero;
  if (existing && existing.dataset.slug === slug && existing.previousElementSibling === anchor) return;
  if (existing) existing.remove();
  const sec = document.createElement("section");
  sec.id = "nk-addons";
  sec.dataset.slug = slug;
  sec.setAttribute("aria-label", "Add-ons for " + p.name);
  sec.innerHTML = '<span class="ao-eyebrow">Upgrade your booth</span><h2>Add-ons for the ' + esc(p.name) + "</h2>" + p.addOns.map(cardHtml).join("");
  anchor.insertAdjacentElement("afterend", sec);
}

function boot() {
  const st = document.createElement("style");
  st.textContent = CSS;
  document.head.appendChild(st);
  fetch("/data/products.json").then((r) => r.json()).then((j) => {
    products = Array.isArray(j) ? j : [];
    try { sync(); } catch (e) {}
    let t = null;
    new MutationObserver(() => {
      if (t) return;
      t = setTimeout(() => { t = null; try { sync(); } catch (e) {} }, 120);
    }).observe(document.body, { childList: true, subtree: true });
    window.addEventListener("popstate", () => setTimeout(() => { try { sync(); } catch (e) {} }, 80));
  }).catch(() => {});
}

if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot);
else boot();
