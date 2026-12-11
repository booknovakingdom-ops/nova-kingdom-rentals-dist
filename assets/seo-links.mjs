// Nova Kingdom Rentals — in-content links for popular price questions.
// - /faq: adds a "See:" line of links under each "Prices & Popular Questions" answer.
// - /foam-party: one line pairing a foam party with the 72 ft Obstacle Course.
// Safe pattern: only inserts sibling elements; never edits React nodes.

const OBST = ["72 ft Obstacle Course", "/rentals/72-ft-obstacle-course"];
const FAQ_LINKS = {
  "How much is a bouncy castle?": [["Crown Dino Combo", "/rentals/crown-dino-combo"], ["Crown Rush 42", "/rentals/crown-rush-42"], OBST, ["All inflatables", "/rentals"]],
  "How much does it cost to rent a bouncy castle for a day?": [["Crown Rush 42", "/rentals/crown-rush-42"], OBST, ["All inflatables", "/rentals"]],
  "Where can I rent a bouncy castle near me?": [["Rentals page", "/rentals"], ["Service areas", "/service-areas"]],
  "Where can I rent chairs?": [["Tables and chairs", "/tables-and-chairs"]],
  "Where can I rent tables and chairs near me?": [["Tables and chairs", "/tables-and-chairs"]],
  "How much is a tent rental for a wedding?": [["Tents", "/tent-rentals"], ["Tables and chairs", "/tables-and-chairs"]],
  "How much does it cost to rent a photo booth?": [["360 Video Booth", "/rentals/360-video-booth"], ["Mirror Photo Booth", "/rentals/mirror-photo-booth"]],
  "How much does it cost to rent an inflatable water slide?": [["Crown Cascade", "/rentals/crown-cascade"], ["Crown Island Combo with Pool", "/rentals/crown-island-combo-with-pool"], ["Nova Surf Slide", "/rentals/nova-surf-slide"], ["Crown Rush 42", "/rentals/crown-rush-42"], OBST],
  "What is your biggest inflatable?": [["72 ft obstacle course rental in Nova Scotia", OBST[1]]],
};

function esc(s) { return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;"); }
const linkLine = (links) => "See: " + links.map((l) => '<a href="' + esc(l[1]) + '">' + esc(l[0]) + "</a>").join(" · ");

function faqLinks() {
  document.querySelectorAll("main summary, main h3").forEach((h) => {
    const links = FAQ_LINKS[h.textContent.trim()];
    if (!links) return;
    const host = h.parentElement;
    if (!host || host.querySelector(".nk-faq-links")) return;
    const p = document.createElement("p");
    p.className = "nk-faq-links";
    p.style.cssText = "margin:.5rem 0 0;font-weight:700;font-size:.92em";
    p.innerHTML = linkLine(links);
    host.appendChild(p);
  });
}

function foamLine() {
  if (document.getElementById("nk-foam-obst")) return;
  const hero = document.querySelector("main > section");
  if (!hero) return;
  const p = document.createElement("p");
  p.id = "nk-foam-obst";
  p.style.cssText = "max-width:760px;margin:18px auto 0;padding:0 16px;font-weight:700;text-align:center";
  p.innerHTML = 'Planning a full day? Pair your foam party with the <a href="' + OBST[1] + '">72 ft Obstacle Course</a> for a full-day setup.';
  hero.insertAdjacentElement("afterend", p);
}

// Real Google review (from the Google Business Profile notification) + link to all reviews
const GBP = "https://g.page/r/CZXOs7GUjxR5EBI";
function reviewBox() {
  if (document.getElementById("nk-reviews")) return;
  const hero = document.getElementById("nk-home-rows") || document.querySelector("main > section");
  if (!hero) return;
  const sec = document.createElement("section");
  sec.id = "nk-reviews";
  sec.setAttribute("aria-label", "Customer reviews");
  sec.style.cssText = "max-width:760px;margin:22px auto;padding:18px 18px 16px;background:#fff;border:1px solid #e7dfc8;border-radius:16px;color:#16203a;text-align:center;box-shadow:0 6px 18px rgba(0,0,0,.06)";
  sec.innerHTML =
    '<div style="color:#e2a400;font-size:1.3rem;letter-spacing:2px" aria-label="5 out of 5 stars">★★★★★</div>' +
    '<p style="font-weight:800;margin:4px 0 8px;font-size:1.05rem">5-star rated on Google</p>' +
    '<blockquote style="margin:0 0 6px;font-style:italic;line-height:1.5">“We booked Nova Kingdom for our school spring fair and they were incredible, so accommodating and…”</blockquote>' +
    '<p style="margin:0 0 12px;font-size:.9rem;opacity:.8">— Ashley N., school spring fair</p>' +
    '<a href="' + GBP + '" target="_blank" rel="noopener" style="display:inline-block;background:#16203a;color:#f0d16a;font-weight:800;border-radius:999px;padding:10px 18px;text-decoration:none">Read our Google reviews</a>';
  hero.insertAdjacentElement("afterend", sec);
}

// LED Dance Floor: our own prom video under the product hero
function ledVideo() {
  if (document.getElementById("nk-led-video")) return;
  const hero = document.querySelector("main > .product-detail-hero");
  if (!hero) return;
  const sec = document.createElement("section");
  sec.id = "nk-led-video";
  sec.setAttribute("aria-label", "LED Dance Floor video");
  sec.style.cssText = "max-width:760px;margin:18px auto 0;padding:0 16px";
  sec.innerHTML = '<h2 style="font-size:1.15rem;margin:0 0 10px;color:#16203a">See it in action</h2>' +
    '<div style="position:relative;background:#000;border-radius:14px;overflow:hidden">' +
    '<video src="/images/led-dance-floor.mp4" poster="/images/led-dance-floor.jpg" muted autoplay loop playsinline preload="metadata" ' +
    'aria-label="LED dance floor set up for a prom" style="display:block;width:100%;max-height:520px;object-fit:contain;background:#000"></video></div>';
  hero.insertAdjacentElement("afterend", sec);
}

function run() {
  const path = location.pathname.replace(/\/+$/, "");
  if (path === "/rentals/led-dance-floor") ledVideo();
  else { const v = document.getElementById("nk-led-video"); if (v) v.remove(); }
  if (path === "" || path === "/contact") reviewBox();
  else { const r = document.getElementById("nk-reviews"); if (r) r.remove(); }
  if (path === "/faq") faqLinks();
  else if (path === "/foam-party") foamLine();
  else { const f = document.getElementById("nk-foam-obst"); if (f) f.remove(); }
}

if (!window.__nkSeoLinks) {
  window.__nkSeoLinks = true;
  const boot = () => {
    run();
    let busy = false;
    new MutationObserver(() => {
      if (busy) return; busy = true;
      requestAnimationFrame(() => { busy = false; try { run(); } catch (e) {} });
    }).observe(document.body, { childList: true, subtree: true });
  };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot, { once: true });
  else boot();
}
