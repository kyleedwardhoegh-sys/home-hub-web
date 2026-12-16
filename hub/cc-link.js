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
    ["react", "⚡", "Reaction Wall"], ["lights", "💡", "Pi Light Lab"], ["pi", "🍓", "Pi build night"], ["tour", "🎬", "How it works"], ["reload", "🔄", "Refresh"],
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
      case "lights": location.href = HUB + "lights/" + k(""); break;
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
    volWire(el, el.querySelector(".ccx-panel"));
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

  // ---------- swipe back / forward from the left / right edge (pages other than the hub; the hub has back.js) ----------
  // Kyle 2026-12-09. Back = the browser's previous page, or the hub's home screen when there's nothing to go back to.
  function edges() {
    if (window.HubCCInHub) return;
    const st = document.createElement("style");
    st.textContent = `.sw-edge{position:fixed;top:90px;bottom:90px;width:22px;z-index:18;touch-action:none}
      .sw-pull{position:fixed;z-index:31;width:64px;height:64px;margin-top:-32px;border-radius:50%;background:#fff;color:#111;display:grid;place-items:center;
        font:800 38px system-ui;box-shadow:0 6px 20px #0008;pointer-events:none;opacity:0;transition:opacity .15s}
      .sw-pull.drag{opacity:1;transition:none}.sw-pull.armed{background:#30d158;color:#fff}`;
    document.head.appendChild(st);
    const NEED = 110;
    function side(isLeft) {
      const edge = document.createElement("div"); edge.className = "sw-edge"; edge.style[isLeft ? "left" : "right"] = "0";
      const pull = document.createElement("div"); pull.className = "sw-pull"; pull.textContent = isLeft ? "‹" : "›"; pull.style[isLeft ? "left" : "right"] = "0";
      document.body.append(edge, pull);
      let id = null, x0 = 0, armed = false;
      const show = (p) => { pull.style.transform = isLeft ? `translateX(${p - 70}px)` : `translateX(${70 - p}px)`; };
      show(0);
      edge.addEventListener("pointerdown", (e) => { if (!e.isPrimary || id !== null) return; id = e.pointerId; x0 = e.clientX; try { edge.setPointerCapture(id); } catch (_) {} pull.style.top = e.clientY + "px"; pull.classList.add("drag"); });
      edge.addEventListener("pointermove", (e) => { if (e.pointerId !== id) return; const p = Math.max(0, Math.min(160, isLeft ? e.clientX - x0 : x0 - e.clientX)); show(p); armed = p >= NEED; pull.classList.toggle("armed", armed); });
      const end = (e) => { if (e.pointerId !== id) return; id = null; pull.classList.remove("drag", "armed"); show(0);
        if (armed && e.type === "pointerup") { if (isLeft) { if (history.length > 1) history.back(); else location.href = HUB + k(""); } else history.forward(); }
        armed = false; };
      edge.addEventListener("pointerup", end); edge.addEventListener("pointercancel", end);
    }
    side(true); side(false);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", edges); else edges();

  // ---------- speaker volume row (Kyle 2026-12-14), kitchen kiosk only: asks hub-v2 server.py /api/volume ----------
  const VOL_CSS = `.vol-row{grid-column:1/-1;display:grid;grid-template-columns:150px 1fr 150px;gap:16px;height:120px}
    .vol-btn{border:0;border-radius:32px;background:#ffffff26;color:#fff;display:flex;align-items:center;justify-content:center;gap:6px;cursor:pointer;
      touch-action:manipulation;font:800 44px system-ui,-apple-system,"Segoe UI",sans-serif;transition:transform .12s}
    .vol-btn span{font-size:40px}.vol-btn:active{transform:scale(.92);background:#ffffff44}
    .vol-meter{position:relative;border-radius:32px;background:#ffffff1a;overflow:hidden;display:grid;place-items:center}
    .vol-fill{position:absolute;inset:0 auto 0 0;width:var(--v,0%);background:linear-gradient(90deg,#0a84ff,#64d2ff);transition:width .25s cubic-bezier(.2,1.25,.35,1)}
    .vol-meter b{position:relative;font:700 30px system-ui,-apple-system,"Segoe UI",sans-serif;color:#fff;text-shadow:0 1px 4px #0008}
    @media (max-width:720px){.vol-row{grid-template-columns:110px 1fr 110px;height:96px}}`;
  const VOL_HTML = `<div class="vol-row"><button class="vol-btn" data-vol="-1" aria-label="Volume down"><span>🔉</span>−</button>
    <div class="vol-meter"><div class="vol-fill"></div><b>Volume</b></div>
    <button class="vol-btn" data-vol="1" aria-label="Volume up"><span>🔊</span>+</button></div>`;
  function volShow(row, d) {
    const lb = row.querySelector(".vol-meter b"), f = row.querySelector(".vol-fill");
    if (!d || d.level == null) { lb.textContent = d ? "Volume" : "Helper off"; return; }
    f.style.setProperty("--v", d.level + "%"); lb.textContent = d.muted ? "🔇 Muted" : d.level + "%";
  }
  function volAsk(row, step) {
    const r = step ? fetch("http://localhost:8790/api/volume", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ step }) })
                   : fetch("http://localhost:8790/api/volume", { cache: "no-store" });
    r.then((x) => x.json()).then((d) => volShow(row, d)).catch(() => volShow(row, null));
  }
  // Puts the row at the top of a Control Center panel and reads the level each time that Control Center opens.
  function volWire(cc, panel) {
    if (!KIOSK || panel.querySelector(".vol-row")) return;
    if (!document.getElementById("vol-css")) { const st = document.createElement("style"); st.id = "vol-css"; st.textContent = VOL_CSS; document.head.appendChild(st); }
    panel.insertAdjacentHTML("afterbegin", VOL_HTML);
    const row = panel.querySelector(".vol-row");
    row.addEventListener("click", (e) => { e.stopPropagation(); const b = e.target.closest("[data-vol]"); if (b) volAsk(row, +b.dataset.vol); });
    new MutationObserver(() => { if (!cc.hidden) volAsk(row, 0); }).observe(cc, { attributes: true, attributeFilter: ["hidden"] });
    if (!cc.hidden) volAsk(row, 0);
  }

  window.HubCC = { mount(fn, can) { if (fn) open = fn; if (can) canOpen = can; }, open: () => open(), volume: volWire };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", cue); else cue();
})();
