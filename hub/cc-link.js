// Control Center from every screen (Kyle 2026-12-09): swipe down from the upper-right corner, same as the hub's
// home screen, and it opens right where you are. On the hub, hub.js calls HubCC.mount(open) so its own Control
// Center opens in place over apps and the timer. Every other kitchen page gets this file's copy of the Control
// Center (same tiles); tiles that belong to the hub open it at that app. Touch events are used as well as
// pointer events because a scrolling list cancels pointer events mid-swipe.
(function () {
  const src = document.currentScript && document.currentScript.src;
  const HUB = src ? new URL("./", src).href : "/hub/";
  const KIOSK = new URLSearchParams(location.search).has("kiosk");
  const k = (q) => (q ? q + (KIOSK ? "&kiosk=1" : "") : KIOSK ? "?kiosk=1" : "");
  let open = () => showOwn(), canOpen = () => !ownOpen();
  const CORNER_W = 150, CORNER_H = 80, PULL = 60;

  // ---------- the corner swipe ----------
  let start = null;
  const pt = (e) => (e.touches && e.touches[0]) || (e.changedTouches && e.changedTouches[0]) || e;
  function down(e) { const p = pt(e); start = p.clientX > innerWidth - CORNER_W && p.clientY < CORNER_H && canOpen() ? p.clientY : null; }
  function move(e) { if (start !== null && pt(e).clientY - start > PULL) { start = null; open(); } }
  const stop = () => { start = null; };
  const o = { capture: true, passive: true };
  addEventListener("touchstart", down, o); addEventListener("touchmove", move, o);
  addEventListener("touchend", stop, o); addEventListener("touchcancel", stop, o);
  addEventListener("pointerdown", (e) => { if (e.pointerType === "mouse") down(e); }, o);
  addEventListener("pointermove", (e) => { if (e.pointerType === "mouse" && e.buttons) move(e); }, o);
  addEventListener("pointerup", (e) => { if (e.pointerType === "mouse") stop(); }, o);

  // ---------- this page's own Control Center (pages other than the hub) ----------
  const TILES = [
    ["home", "🏠", "Home"], ["add", "➕", "Add event"], ["stars", "⭐", "Stars & chores"], ["training", "🏀", "Training"],
    ["timer", "⏱", "Timer"], ["voice", "🎙️", "Voice training"], ["ideas", "💡", "Idea board", 1],
    ["chorequiz", "🧹", "Chore quiz", 1], ["starsquiz", "🎟️", "Stars quiz", 1], ["checkinquiz", "🎡", "Check-in quiz", 1],
    ["trainingquiz", "🏅", "Training quiz", 1], ["kitchenquiz", "🛒", "Kitchen quiz", 1],
    ["react", "⚡", "Reaction Wall"], ["pi", "🍓", "Pi build night"], ["tour", "🎬", "How it works"], ["reload", "🔄", "Refresh"],
  ];
  const kidHere = /\/knee\//.test(location.pathname) ? "Nellie" : (new URLSearchParams(location.search).get("p") || new URLSearchParams(location.search).get("open") || "");
  function go(id) {
    const quiz = { chorequiz: "chores", starsquiz: "stars", checkinquiz: "checkin", trainingquiz: "training", kitchenquiz: "kitchen" }[id];
    if (quiz) { location.href = "http://localhost:8790/?deck=" + quiz; return; }
    switch (id) {
      case "home": location.href = HUB + k(""); break;
      case "add": location.href = HUB + k("?add=1"); break;
      case "stars": location.href = HUB + k("?app=stars"); break;
      case "training": location.href = HUB + k("?app=training" + (kidHere ? "&kid=" + encodeURIComponent(kidHere) : "")); break;
      case "timer": if (window.HubTimer) window.HubTimer.open(); else location.href = HUB + k("?app=timer"); break;
      case "voice": location.href = HUB + "tour/voice.html" + k(""); break;
      case "ideas": location.href = "http://localhost:8790/"; break;
      case "react": location.href = HUB + "react/" + k(""); break;
      case "pi": location.href = HUB + "pi/" + k(""); break;
      case "tour": location.href = HUB + "tour/" + k(""); break;
      case "reload": location.reload(); break;
    }
  }
  const css = `
  .ccx-cue{position:fixed;top:10px;right:22px;width:64px;height:6px;border-radius:3px;background:#ffffff77;box-shadow:0 0 0 1px #0002;pointer-events:none;z-index:29}
  @media (max-width:720px){.ccx-cue{display:none}}
  .ccx{position:fixed;inset:0;z-index:30;background:#0009;-webkit-backdrop-filter:blur(24px);backdrop-filter:blur(24px);display:flex;flex-direction:column;
    align-items:flex-end;padding:150px 30px 0;color:#fff;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;animation:ccxin .35s cubic-bezier(.2,1.25,.35,1);overflow:auto}
  .ccx[hidden]{display:none}
  @keyframes ccxin{from{opacity:0;transform:translateY(-40px)}}
  .ccx-panel{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;width:660px;max-width:100%}
  .ccx-tile{height:150px;border-radius:32px;border:0;background:#ffffff26;color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:8px;
    font:600 19px system-ui,-apple-system,"Segoe UI",sans-serif;cursor:pointer;touch-action:manipulation}
  .ccx-tile span{font-size:46px;line-height:1.1}
  .ccx-tile .ring{width:64px;height:64px;border-radius:50%;display:grid;place-items:center;font-size:30px;background:conic-gradient(#ff3b30 var(--p,0%),#ffffff22 0)}
  .ccx-hint{width:440px;max-width:100%;text-align:center;color:rgba(235,235,245,.7);font-size:17px;margin:16px 0 30px}
  @media (max-width:720px){.ccx{padding:70px 14px 0}.ccx-tile{height:110px;font-size:15px}.ccx-tile span{font-size:34px}}`;
  let el = null;
  const ownOpen = () => !!(el && !el.hidden);
  function build() {
    if (el) return;
    const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
    el = document.createElement("div"); el.className = "ccx"; el.hidden = true;
    el.innerHTML = `<div class="ccx-panel">${TILES.filter((t) => !t[3] || KIOSK).map(([id, ic, lb]) => `<button class="ccx-tile" data-ccx="${id}"><span>${ic}</span>${lb}</button>`).join("")}
      ${KIOSK ? `<button class="ccx-tile" id="ccx-exit"><span class="ring">⏻</span>Hold to close</button>` : ""}</div><p class="ccx-hint">Swipe up or tap outside to close</p>`;
    document.body.appendChild(el);
    el.addEventListener("click", (e) => {
      if (e.target === el || e.target.classList.contains("ccx-hint")) { el.hidden = true; return; }
      const b = e.target.closest("[data-ccx]"); if (!b) return;
      el.hidden = true; go(b.dataset.ccx);
    });
    let y0 = null;
    el.addEventListener("pointerdown", (e) => { y0 = e.clientY; });
    el.addEventListener("pointerup", (e) => { if (y0 !== null && y0 - e.clientY > 60) el.hidden = true; y0 = null; });
    const ex = el.querySelector("#ccx-exit");
    if (ex) {
      const ring = ex.querySelector(".ring"); let t = null;
      ex.addEventListener("pointerdown", () => { const t0 = performance.now(); t = setInterval(() => { const p = Math.min(1, (performance.now() - t0) / 2000); ring.style.setProperty("--p", p * 100 + "%");
        if (p >= 1) { clearInterval(t); fetch("http://localhost:8790/api/exit", { method: "POST" }).catch(() => {}); } }, 30); });
      for (const ev of ["pointerup", "pointerleave", "pointercancel"]) ex.addEventListener(ev, () => { clearInterval(t); ring.style.setProperty("--p", "0%"); });
    }
  }
  function showOwn() { build(); el.hidden = false; }
  function cue() { const c = document.createElement("div"); c.className = "ccx-cue"; document.body.appendChild(c); if (!document.getElementById("ccx-css")) { const st = document.createElement("style"); st.id = "ccx-css"; st.textContent = css; document.head.appendChild(st); } }

  window.HubCC = { mount(fn, can) { if (fn) open = fn; if (can) canOpen = can; }, open: () => open() };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", cue); else cue();
})();
