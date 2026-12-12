// Hub usage log (Kyle 2026-12-12: "track how we're actually using the hub" so Claude can learn from it).
// Logs page views, every tap (what was tapped, where, which page/app), route changes, idle/return,
// and JS errors. Touch and page data only: no camera, mic, typed text or personal content.
// Events are batched into Supabase quiz_answers rows (deck 'usage', card 'batch', note = JSON array),
// because RLS there already allows insert; no new table needed. Flushes every 15 s and on hide.
// Opt out on a device: localStorage.setItem("hub.notrack","1").
(function () {
  if (window.__hubTrack) return; window.__hubTrack = 1;
  try { if (localStorage.getItem("hub.notrack") === "1") return; } catch (e) {}
  const SB_URL = "https://xfnxjkstiwnrshprnzsz.supabase.co", SB_KEY = "sb_publishable_cFFIRMpngL0aFzQ7SHe2eg_lpK7k9Jg";
  const qs = new URLSearchParams(location.search);
  const kiosk = qs.get("kiosk") === "1" || /kiosk=1/.test(document.referrer) || (sessionStorage.getItem("hub.kiosk") === "1");
  if (kiosk) try { sessionStorage.setItem("hub.kiosk", "1"); } catch (e) {}
  const dev = kiosk ? "kiosk" : (matchMedia("(pointer:coarse)").matches ? (Math.min(screen.width, screen.height) < 600 ? "phone" : "tablet") : "pc");
  const sid = Date.now().toString(36) + Math.random().toString(36).slice(2, 6);
  let q = [], n = 0, last = Date.now(), idle = false;
  const t0 = Date.now();
  const page = () => location.pathname.replace(/index\.html$/, "") + (location.search ? location.search.replace(/[?&]kiosk=1/, "").replace(/^&/, "?") : "") + location.hash;
  const who = () => { try { return localStorage.getItem("hub.kids.kid") || qs.get("kid") || qs.get("who") || ""; } catch (e) { return ""; } };
  const lab = (el) => {
    if (!el) return "";
    const t = el.getAttribute && (el.getAttribute("aria-label") || el.getAttribute("title") || el.getAttribute("data-t"));
    let s = (t || (/^(INPUT|TEXTAREA|SELECT)$/.test(el.tagName) ? (el.type === "button" || el.type === "submit" ? el.value : el.name || el.placeholder || el.tagName) : el.innerText) || el.alt || "").replace(/\s+/g, " ").trim();
    return s.slice(0, 50);
  };
  const path = (el) => { const a = []; for (let k = 0; el && el !== document.body && k < 5; el = el.parentElement, k++) {
    let s = el.tagName.toLowerCase(); if (el.id) s += "#" + el.id; else if (el.classList.length) s += "." + [...el.classList].slice(0, 2).join(".");
    for (const d of Object.keys(el.dataset || {}).slice(0, 2)) s += `[${d}=${String(el.dataset[d]).slice(0, 20)}]`; a.push(s); } return a.join("<"); };
  function ev(type, o) { q.push(Object.assign({ t: Date.now(), e: type, p: page(), w: who() }, o || {})); if (q.length >= 60) flush(); }
  function flush(beacon) {
    if (!q.length) return; const batch = q; q = [];
    const row = { id: `usage|${sid}|${n++}`, deck: "usage", card: "batch", person: dev, skipped: false, rating: batch.length,
      note: JSON.stringify({ sid, dev, ua: navigator.userAgent.slice(0, 120), vw: innerWidth, vh: innerHeight, ev: batch }) };
    const opt = { method: "POST", keepalive: true, headers: { apikey: SB_KEY, Authorization: "Bearer " + SB_KEY, "Content-Type": "application/json", Prefer: "return=minimal" }, body: JSON.stringify(row) };
    fetch(SB_URL + "/rest/v1/quiz_answers", opt).catch(() => { q = batch.concat(q); n--; });
  }
  ev("view", { ref: document.referrer.replace(location.origin, "").slice(0, 80) });
  addEventListener("pointerup", (e) => {
    const el = e.target.closest("button,a,[role=button],input,select,textarea,label,[data-p],[data-vote],[onclick]") || e.target;
    if (idle) { ev("wake", { away: Math.round((Date.now() - last) / 1000) }); idle = false; }
    last = Date.now();
    ev("tap", { l: lab(el), el: path(el), x: Math.round(100 * e.clientX / innerWidth), y: Math.round(100 * e.clientY / innerHeight), pt: e.pointerType[0] });
  }, true);
  let swipe = null;
  addEventListener("pointerdown", (e) => { swipe = { x: e.clientX, y: e.clientY, t: Date.now() }; }, true);
  addEventListener("pointercancel", () => { swipe = null; }, true);
  addEventListener("pointerup", (e) => { if (!swipe) return; const dx = e.clientX - swipe.x, dy = e.clientY - swipe.y;
    if (Math.hypot(dx, dy) > 80) ev("swipe", { dir: Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? "right" : "left") : (dy > 0 ? "down" : "up"),
      x: Math.round(100 * swipe.x / innerWidth), y: Math.round(100 * swipe.y / innerHeight), ms: Date.now() - swipe.t }); swipe = null; }, true);
  let lastPage = page();
  const route = () => { const p = page(); if (p !== lastPage) { ev("route", { from: lastPage }); lastPage = p; } };
  addEventListener("popstate", route); addEventListener("hashchange", route);
  for (const m of ["pushState", "replaceState"]) { const o = history[m]; history[m] = function () { const r = o.apply(this, arguments); route(); return r; }; }
  setInterval(() => { route(); if (!idle && Date.now() - last > 120000) { idle = true; ev("idle", { active: Math.round((last - t0) / 1000) }); } }, 5000);
  addEventListener("error", (e) => ev("error", { m: String(e.message).slice(0, 120), f: (e.filename || "").split("/").pop() + ":" + e.lineno }));
  document.addEventListener("visibilitychange", () => { ev(document.hidden ? "hide" : "show"); if (document.hidden) flush(true); });
  addEventListener("pagehide", () => { ev("leave", { secs: Math.round((Date.now() - t0) / 1000) }); flush(true); });
  setInterval(flush, 15000);
})();
