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

function run() {
  const path = location.pathname.replace(/\/+$/, "");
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
