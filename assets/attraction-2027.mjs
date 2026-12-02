// Nova Kingdom Rentals — "Help Choose Our Next Attraction"
// A homepage demand-gauging section injected below the hero. Potential 2027
// additions only — NOT confirmed inventory, no payment / confirmed booking.
// Submits to the existing Web3Forms enquiry system as a "2027 Attraction Enquiry".

const W3F_KEY = "909ed8f7-78ca-494f-b960-1713b60bc012";

const ATTRACTIONS = [
  { key: "obstacle-course",   name: "72-ft Obstacle Course", video: "/videos/72-ft-obstacle-course.mp4", poster: "/videos/72-ft-obstacle-course-poster.jpg", img: "/images/attractions-2027/67-ft-obstacle-course.jpg?v=2", gallery: ["/images/attractions-2027/67-ft-obstacle-course.jpg?v=2", "/images/attractions-2027/67-ft-obstacle-course-2.jpg?v=2", "/images/attractions-2027/67-ft-obstacle-course-3.jpg?v=2"], reg: 849,  adv: 699, save: 150, dims: "72 ft L × 10 ft W × 18 ft H · needs 2 blowers" },
  { key: "jump-and-slide",    name: "Jump & Slide",          img: "/images/attractions-2027/jump-and-slide.jpg",        reg: 749,  adv: 599, save: 150, dims: "26.2 ft L × 19.7 ft W × 16.4 ft H" },
  { key: "meltdown-challenge",name: "Meltdown Challenge", video: "/videos/meltdown-challenge.mp4", poster: "/videos/meltdown-challenge-poster.jpg",    img: "/images/attractions-2027/meltdown-challenge.jpg?v=2", reg: 1249, adv: 999, save: 250, dims: "19.7 × 19.7 ft footprint" },
  { key: "glow-mini-golf",    name: "Glow Mini Golf (9 Holes)", img: "/images/attractions-2027/glow-mini-golf.jpg", reg: 999, adv: 899, save: 100, dims: "9 holes · indoor & outdoor · 1-day rental" },
  { key: "mechanical-bull",   name: "Mechanical Bull",       img: "/images/attractions-2027/mechanical-bull.jpg", reg: 1249, adv: 999, save: 250, dims: "Kids, teens & adults · operator included · setup & takedown" },
  { key: "toddler-soft-play", name: "Toddler Soft Play",     img: "/images/attractions-2027/toddler-soft-play.jpg", reg: null, adv: null, save: null, dims: "Babies & toddlers (0–5) · indoor & outdoor" },
  { key: "inflatable-tennis-game", name: "Inflatable Tennis Game", img: "/images/attractions-2027/inflatable-tennis-game.jpg", reg: null, adv: null, save: null, dims: "All ages · sports game" },
  { key: "nova-beach-volleyball", name: "Nova Beach Volleyball", img: "/images/attractions-2027/nova-beach-volleyball.jpg", reg: null, adv: null, save: null, dims: "All ages · sports game" },
  { key: "nova-speedway", name: "Nova Speedway", img: "/images/attractions-2027/nova-speedway.jpg", reg: null, adv: null, save: null, dims: "All ages · obstacle course with double slide" },
  { key: "nova-gladiator-arena", name: "Nova Gladiator Arena", img: "/images/attractions-2027/nova-gladiator-arena.jpg", reg: null, adv: null, save: null, dims: "All ages · jousting arena game" },
  { key: "party-mascots", name: "Party Mascots", img: "/images/attractions-2027/party-mascots.svg", reg: null, adv: null, save: null, dims: "Costumed mascot visits · 1 hour" },
  { key: "large-event-tents", name: "Large Event Tents", img: "/images/attractions-2027/large-event-tents.svg", reg: null, adv: null, save: null, dims: "20×20 and 20×30 · optional setup" },
  { key: "padded-banquet-chairs", name: "Padded Banquet Chairs", img: "/images/attractions-2027/padded-banquet-chairs.svg", reg: null, adv: null, save: null, dims: "Padded banquet chairs" },
  { key: "led-glow-furniture", name: "LED Glow Furniture", img: "/images/attractions-2027/led-glow-furniture.svg", reg: null, adv: null, save: null, dims: "LED cubes, tables & lounge seating" },
  { key: "tablecloths-linens", name: "Tablecloths, Linens & Chair Covers", img: "/images/attractions-2027/tablecloths-linens.svg", reg: null, adv: null, save: null, dims: "Tablecloths, chair covers & sashes" },
];

const DISCLAIMER = "These are potential future additions and are not yet confirmed. Final selections will depend on demand and advance bookings. Submitting this form does not confirm a reservation. We’ll confirm availability, your full quote and deposit terms—including what happens if the attraction does not go ahead—before arranging payment.";

const money = (n) => "$" + Number(n).toLocaleString("en-CA");
const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
// Now lives on its own page (/future-add-ons) instead of the homepage.
const isHome = () => { const p = window.location.pathname.replace(/\/+$/, ""); return p === "/future-add-ons"; };

const selected = new Set();

function thumbsHtml(a) {
  if (!a.gallery || a.gallery.length < 2) return "";
  return '<span class="nk27-thumbs">' + a.gallery.map((src, i) =>
    '<span class="nk27-thumb' + (i === 0 ? ' active' : '') + '" role="button" tabindex="0" aria-label="View photo ' + (i + 1) + ' of ' + esc(a.name) + '" data-src="' + src + '">' +
      '<img src="' + src + '" alt="' + esc(a.name) + ' — view ' + (i + 1) + '" loading="lazy">' +
    '</span>'
  ).join("") + '</span>';
}

function cardHtml(a) {
  return (
    '<button type="button" class="nk27-card" data-key="' + a.key + '" aria-pressed="false">' +
      '<span class="nk27-card-check" aria-hidden="true">✓</span>' +
      '<span class="nk27-card-img"><img class="nk27-main-img" src="' + a.img + '" alt="' + esc(a.name) + ' — potential future attraction" loading="lazy"></span>' +
      thumbsHtml(a) +
      (a.video ? '<span class="nk27-video"><video src="' + a.video + '" poster="' + a.poster + '" muted autoplay loop playsinline preload="metadata" aria-label="' + esc(a.name) + ' video"></video><span class="nk27-vnote">Tap video for sound</span></span>' : '') +
      '<span class="nk27-card-body">' +
        '<span class="nk27-card-name">' + esc(a.name) + '</span>' +
        '<span class="nk27-card-dims">' + esc(a.dims) + '</span>' +
        (a.reg ? (
        '<span class="nk27-card-pricing">' +
          '<span class="nk27-reg">' + money(a.reg) + '</span>' +
          '<span class="nk27-adv">' + money(a.adv) + '</span>' +
          '<span class="nk27-adv-label">advance booking</span>' +
        '</span>' +
        '<span class="nk27-save">Save ' + money(a.save) + '</span>') :
        '<span class="nk27-card-pricing"><span class="nk27-adv-label">Price coming soon</span></span>') +
        '<span class="nk27-pick"><span class="pick-off">Tap to select</span><span class="pick-on">Selected</span></span>' +
      '</span>' +
    '</button>'
  );
}

function sectionHtml() {
  const eventTypes = ["Birthday Party", "School Event", "Church / Community Event", "Festival", "Corporate Event", "Fundraiser", "Other"];
  return (
    '<div class="nk27-inner">' +
      '<p class="nk27-eyebrow">Help Shape What’s Next</p>' +
      '<h2 class="nk27-title">Help Choose Our Next Attraction</h2>' +
      '<p class="nk27-intro">We’re considering adding one or two exciting new attractions! Choose your favourite below and request our advance booking offer for your next event.</p>' +
      '<div class="nk27-cards">' + ATTRACTIONS.map(cardHtml).join("") + '</div>' +
      '<p class="nk27-taxnote">Delivery, staffing and applicable taxes will be outlined in your personalised quote.</p>' +
      '<form class="nk27-form" novalidate>' +
        '<div class="nk27-field nk27-full">' +
          '<label>Selected attraction(s) *</label>' +
          '<div class="nk27-selected" id="nk27-selected-display" aria-live="polite">None selected yet — tap a card above to choose one or more.</div>' +
          '<input type="hidden" name="selectedAttractions" id="nk27-selected-input">' +
        '</div>' +
        '<div class="nk27-grid">' +
          '<div class="nk27-field"><label for="nk27-name">Name *</label><input id="nk27-name" name="name" type="text" required></div>' +
          '<div class="nk27-field"><label for="nk27-email">Email *</label><input id="nk27-email" name="email" type="email" required></div>' +
          '<div class="nk27-field"><label for="nk27-phone">Phone <span class="nk27-opt">(optional)</span></label><input id="nk27-phone" name="phone" type="tel"></div>' +
          '<div class="nk27-field"><label for="nk27-date">Event date</label>' +
            '<input id="nk27-date" name="eventDate" type="date">' +
            '<label class="nk27-check"><input type="checkbox" id="nk27-date-undecided"> Date undecided</label>' +
          '</div>' +
          '<div class="nk27-field"><label for="nk27-location">Event location *</label><input id="nk27-location" name="eventLocation" type="text" placeholder="Town / city, Nova Scotia" required></div>' +
          '<div class="nk27-field"><label for="nk27-duration">Rental duration requested *</label><input id="nk27-duration" name="rentalDuration" type="text" placeholder="e.g. 4 hours" required></div>' +
          '<div class="nk27-field"><label for="nk27-type">Event type *</label><select id="nk27-type" name="eventType" required>' +
            '<option value="">Select event type</option>' +
            eventTypes.map((t) => '<option>' + esc(t) + '</option>').join("") +
          '</select></div>' +
        '</div>' +
        '<div class="nk27-field nk27-full"><label for="nk27-details">Additional details <span class="nk27-opt">(optional)</span></label><textarea id="nk27-details" name="additionalDetails" rows="3" placeholder="Anything else that helps us plan your event."></textarea></div>' +
        '<fieldset class="nk27-field nk27-full nk27-deposit">' +
          '<legend>Would you be willing to pay a deposit to secure your preferred date and attraction once we confirm the addition? *</legend>' +
          '<label class="nk27-radio"><input type="radio" name="depositWillingness" value="Yes, I’m ready to discuss booking" required> Yes, I’m ready to discuss booking</label>' +
          '<label class="nk27-radio"><input type="radio" name="depositWillingness" value="I’m interested but need more details"> I’m interested but need more details</label>' +
          '<label class="nk27-radio"><input type="radio" name="depositWillingness" value="Just sharing my preference"> Just sharing my preference</label>' +
        '</fieldset>' +
        '<p class="nk27-disclaimer">' + esc(DISCLAIMER) + '</p>' +
        '<p class="nk27-msg" id="nk27-msg" hidden></p>' +
        '<button type="submit" class="nk27-submit" id="nk27-submit">Request Advance Booking</button>' +
      '</form>' +
      '<div class="nk27-success" id="nk27-success" hidden>' +
        '<h3>Thank you!</h3>' +
        '<p>We’ve received your selection and will contact you to discuss your event and advance booking options.</p>' +
      '</div>' +
    '</div>'
  );
}

function refreshSelected(root) {
  const display = root.querySelector("#nk27-selected-display");
  const input = root.querySelector("#nk27-selected-input");
  if (!display || !input) return;
  const chosen = ATTRACTIONS.filter((a) => selected.has(a.key));
  if (!chosen.length) {
    display.textContent = "None selected yet — tap a card above to choose one or more.";
    display.classList.remove("has-selection");
    input.value = "";
  } else {
    display.textContent = chosen.map((a) => a.reg ? a.name + " (advance " + money(a.adv) + ", reg " + money(a.reg) + ")" : a.name + " (price coming soon)").join("  •  ");
    display.classList.add("has-selection");
    input.value = chosen.map((a) => a.reg ? a.name + " — advance " + money(a.adv) + " / regular " + money(a.reg) + " (save " + money(a.save) + ")" : a.name + " — price coming soon").join("; ");
  }
}

function wire(root) {
  // Card selection (multi-select)
  root.querySelectorAll(".nk27-card").forEach((card) => {
    const vid = card.querySelector(".nk27-video video");
    if (vid) {
      const note = card.querySelector(".nk27-vnote");
      card.querySelector(".nk27-video").addEventListener("click", (e) => {
        e.preventDefault(); e.stopPropagation();
        vid.muted = !vid.muted; if (vid.paused) vid.play().catch(() => {});
        if (note) note.textContent = vid.muted ? "Tap video for sound" : "Tap video to mute";
      });
    }
    card.addEventListener("click", () => {
      const key = card.dataset.key;
      if (selected.has(key)) { selected.delete(key); card.setAttribute("aria-pressed", "false"); card.classList.remove("selected"); }
      else                   { selected.add(key);  card.setAttribute("aria-pressed", "true");  card.classList.add("selected"); }
      refreshSelected(root);
    });

    // Photo gallery: thumbnails swap the main image without toggling selection
    const mainImg = card.querySelector(".nk27-main-img");
    const thumbs = card.querySelectorAll(".nk27-thumb");
    const showThumb = (t) => {
      if (!mainImg || !t) return;
      mainImg.src = t.dataset.src;
      thumbs.forEach((x) => x.classList.toggle("active", x === t));
    };
    thumbs.forEach((t) => {
      t.addEventListener("click", (e) => { e.stopPropagation(); showThumb(t); });
      t.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); e.stopPropagation(); showThumb(t); } });
    });
  });

  // Date undecided toggles date input
  const dateInput = root.querySelector("#nk27-date");
  const undecided = root.querySelector("#nk27-date-undecided");
  if (undecided && dateInput) {
    undecided.addEventListener("change", () => {
      dateInput.disabled = undecided.checked;
      if (undecided.checked) dateInput.value = "";
    });
  }

  const form = root.querySelector(".nk27-form");
  const msg = root.querySelector("#nk27-msg");
  const submitBtn = root.querySelector("#nk27-submit");
  const successBox = root.querySelector("#nk27-success");
  if (!form) return;

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const showErr = (t) => { if (msg) { msg.hidden = false; msg.className = "nk27-msg error"; msg.textContent = t; } };

    if (!selected.size) return showErr("Please select at least one attraction above.");
    const name = form.name.value.trim();
    const email = form.email.value.trim();
    const location = form.eventLocation.value.trim();
    const duration = form.rentalDuration.value.trim();
    const eventType = form.eventType.value;
    const deposit = (form.querySelector('input[name="depositWillingness"]:checked') || {}).value;
    if (!name)      return showErr("Please enter your name.");
    if (!email)     return showErr("Please enter your email.");
    if (!location)  return showErr("Please enter your event location.");
    if (!duration)  return showErr("Please enter the rental duration you’d like.");
    if (!eventType) return showErr("Please choose an event type.");
    if (!deposit)   return showErr("Please answer the deposit question.");

    const dateVal = undecided && undecided.checked ? "Date undecided" : (dateInput.value || "Not provided");
    const chosen = ATTRACTIONS.filter((a) => selected.has(a.key));

    if (msg) msg.hidden = true;
    if (submitBtn) { submitBtn.disabled = true; submitBtn.textContent = "Sending…"; }

    const payload = {
      access_key: W3F_KEY,
      botcheck: "",
      subject: "Future Attraction Enquiry",
      from_name: name || "Website Visitor",
      replyto: email,
      business: "Nova Kingdom Rentals",
      enquiryType: "Future Attraction Enquiry — potential future addition, not a confirmed booking",
      selectedAttractions: chosen.map((a) => a.reg ? a.name + " (advance " + money(a.adv) + " / regular " + money(a.reg) + ", save " + money(a.save) + ")" : a.name + " (price coming soon)").join("; "),
      name: name,
      email: email,
      phone: form.phone.value.trim() || "Not provided",
      eventDate: dateVal,
      eventLocation: location,
      rentalDuration: duration,
      eventType: eventType,
      additionalDetails: form.additionalDetails.value.trim() || "None",
      depositWillingness: deposit,
      disclaimerShown: DISCLAIMER,
    };
    // Per-attraction flags so demand can be tracked for each option.
    ATTRACTIONS.forEach((a) => { payload["interest_" + a.key.replace(/-/g, "_")] = selected.has(a.key) ? ("Yes — " + a.name) : "No"; });

    try {
      const res = await fetch("https://api.web3forms.com/submit", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok || !data.success) throw new Error(data.message || "Submission failed");
      if (typeof window !== "undefined" && window.fbq) window.fbq("track", "Lead");
      try { if (window.gtag) window.gtag("event", "generate_lead", { form: "future_add_ons" }); } catch (x) {}
      // Only show success after the submission has actually been delivered.
      if (form) form.hidden = true;
      if (successBox) successBox.hidden = false;
      successBox && successBox.scrollIntoView({ behavior: "smooth", block: "center" });
    } catch (err) {
      showErr("Sorry — we couldn’t send that just now. Please call or text 902-990-0005, or try again." + (err && err.message ? " (" + err.message + ")" : ""));
      if (submitBtn) { submitBtn.disabled = false; submitBtn.textContent = "Request Advance Booking"; }
    }
  });
}

function inject() {
  if (!isHome()) { cleanup(); return; }
  if (document.getElementById("nk-2027-attractions")) return;
  const hero = document.getElementById("nk-2027-mount");
  if (!hero) return;
  const sec = document.createElement("section");
  sec.id = "nk-2027-attractions";
  sec.className = "nk27";
  sec.setAttribute("aria-label", "Help choose our next attraction");
  sec.innerHTML = sectionHtml();
  // Restore any prior selection visual state
  selected.forEach((k) => {
    const c = sec.querySelector('.nk27-card[data-key="' + k + '"]');
    if (c) { c.classList.add("selected"); c.setAttribute("aria-pressed", "true"); }
  });
  (hero.insertAdjacentElement ? hero : hero).insertAdjacentElement("afterend", sec);
  refreshSelected(sec);
  wire(sec);
}

function cleanup() {
  const sec = document.getElementById("nk-2027-attractions");
  if (sec && !isHome()) sec.remove();
}

function boot() {
  try {
    inject();
    let busy = false;
    const obs = new MutationObserver(() => {
      if (busy) return; busy = true;
      requestAnimationFrame(() => { inject(); busy = false; });
    });
    obs.observe(document.body, { childList: true, subtree: true });
    const sched = () => setTimeout(inject, 80);
    window.addEventListener("popstate", sched);
    if (!window.NK2027HistoryPatched) {
      window.NK2027HistoryPatched = true;
      ["pushState", "replaceState"].forEach((m) => {
        const orig = history[m];
        history[m] = function (...args) { const r = orig.apply(this, args); sched(); return r; };
      });
    }
  } catch (err) {
    console.error("NK 2027 attractions section failed:", err);
  }
}

if (typeof window !== "undefined" && typeof document !== "undefined") {
  if (window.NK2027Initialized) { /* already running */ }
  else {
    window.NK2027Initialized = true;
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot, { once: true });
    else boot();
  }
}
