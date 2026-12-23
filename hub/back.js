// Back, everywhere (Kyle 2026-11-30: "always go to the previous screen, or home if there is no previous screen").
// - A "‹ Back" button sits bottom-left on every hub screen (above Stars, Training and the timer too).
// - Swipe in from the left edge (touch standard, 2026-11-23) does the same; the ⏱ timer tab on that edge still wins.
// - Voice: "Optimus, go back" (voice.js calls HubBack.back()).
// A "screen" = which app is open (and whose) or the calendar's view/day/person. It's sampled every 0.4 s, so taps and
// voice both count. Overlays (sheets, timer, Control Center) close first, like a phone. Nothing earlier → home.
(function () {
  const $ = (id) => document.getElementById(id);
  const apps = () => window.HubApps || {};
  const stack = [];
  function screen() {
    const A = apps(), H = window.hub || {};
    if (A.stars && A.stars.isOpen && A.stars.isOpen()) return { app: "stars", kid: window.hubKids && window.hubKids.S.kid };
    if (A.training && A.training.isOpen && A.training.isOpen()) return { app: "training", kid: window.hubTrain && window.hubTrain.S.kid };
    const S = H.S || {};
    return { app: null, view: S.view, anchor: S.anchor, filter: S.filter || null };
  }
  const key = (x) => JSON.stringify(x);
  const isHome = (x) => !x.app && x.view === "week" && !x.filter && (!window.hub || x.anchor === window.hub.S.anchor);
  // forward (Kyle 2026-12-09: swipe back AND forward everywhere): screens left by Back wait here until a new screen is opened
  const fwd = []; let moving = 0;
  const mark = () => document.body.classList.toggle("hub-app", !!(screen().app || (window.HubTimer && window.HubTimer.isOpen())));
  setInterval(mark, 200);
  setInterval(() => { const c = screen(); if (!stack.length || key(stack[stack.length - 1]) !== key(c)) {
    if (Date.now() > moving && !fwd.some((f) => key(f) === key(c))) fwd.length = 0;
    stack.push(c); if (stack.length > 30) stack.shift(); } }, 400);
  function goTo(x) {
    const H = window.hub || {}, A = apps(); moving = Date.now() + 1200;
    Object.values(A).forEach((a) => a && a.close && a.isOpen && a.isOpen() && a.close());
    if (x.app && A[x.app]) { A[x.app].open(x.kid); return; }
    if (H.S) { H.S.view = x.view; H.S.anchor = x.anchor; H.S.filter = x.filter; H.render && H.render(); }
  }
  function forward() {
    const H = window.hub || {}; if (H.S) H.S.last = Date.now();
    const next = fwd.pop();
    if (!next) return "Nothing forward";
    const cur = screen(); if (key(cur) !== key(next)) { goTo(next); }
    return "Forward";
  }

  function back() {
    const H = window.hub || {};
    if (H.S) H.S.last = Date.now();
    const open = [...document.querySelectorAll(".sheet:not([hidden])")];
    if (open.length) { open.forEach((x) => (x.hidden = true)); return "Closed"; }
    if (window.HubTimer && window.HubTimer.isOpen()) { window.HubTimer.hide(); return "Timer hidden"; }
    const cc = $("cc"); if (cc && !cc.hidden) { cc.hidden = true; return "Closed"; }
    const cur = screen();
    while (stack.length && key(stack[stack.length - 1]) === key(cur)) stack.pop();
    const prev = stack[stack.length - 1];
    const A = apps();
    if (!prev) {
      if (!cur.app && cur.view === "week" && !cur.filter) return "Already home";
      fwd.push(cur); moving = Date.now() + 1200;
      H.goHome && H.goHome(); return "Home";
    }
    fwd.push(cur); if (fwd.length > 30) fwd.shift();
    goTo(prev);
    return isHome(prev) ? "Home" : "Back";
  }

  // ---------- touch: button + left-edge swipe ----------
  const css = `
  .bk-btn{position:fixed;left:14px;bottom:10px;z-index:24;height:64px;min-width:132px;padding:0 22px 0 14px;border-radius:32px;border:1px solid rgba(255,255,255,.22);
    background:rgba(30,30,44,.72);backdrop-filter:blur(14px);color:#fff;font:700 24px system-ui,-apple-system,"Segoe UI",sans-serif;display:flex;align-items:center;gap:8px;
    box-shadow:0 6px 20px #0006;touch-action:manipulation;user-select:none;transition:transform .12s ease,background .12s}
  .bk-btn b{font-size:40px;line-height:1;margin-top:-4px}
  .bk-btn:active{transform:scale(.94);background:rgba(80,80,110,.85)}
  .bk-edge{position:fixed;left:0;top:90px;bottom:90px;width:22px;z-index:18;touch-action:none}
  .bk-pull{position:fixed;left:0;z-index:25;width:64px;height:64px;margin-top:-32px;border-radius:50%;background:#fff;color:#111;display:grid;place-items:center;
    font:800 38px system-ui;box-shadow:0 6px 20px #0008;transform:translateX(calc(var(--pull,0px) - 70px));pointer-events:none;opacity:0;transition:opacity .15s}
  .bk-pull.drag{opacity:1;transition:none}.bk-pull.armed{background:#30d158;color:#fff}
  .bk-toast{position:fixed;left:14px;bottom:84px;z-index:24;padding:10px 16px;border-radius:16px;background:rgba(30,30,44,.9);color:#fff;font:700 20px system-ui;
    opacity:0;transform:translateY(8px);transition:all .2s;pointer-events:none}.bk-toast.show{opacity:1;transform:none}
  /* iPhone (2026-12-23): Back covered the dock, so it shows only inside an app or the timer, clear of the iPhone's home bar */
  @media (max-width: 600px), (max-height: 500px) {.bk-btn{bottom:calc(env(safe-area-inset-bottom) + 10px);height:52px;min-width:0;padding:0 18px 0 12px;font-size:18px}.bk-btn b{font-size:30px}
    body:not(.hub-app) .bk-btn{display:none}}`;
  const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
  const btn = document.createElement("button"); btn.className = "bk-btn"; btn.setAttribute("aria-label", "Back"); btn.innerHTML = "<b>‹</b>Back";
  const edge = document.createElement("div"); edge.className = "bk-edge";
  const pull = document.createElement("div"); pull.className = "bk-pull"; pull.textContent = "‹";
  const tip = document.createElement("div"); tip.className = "bk-toast";
  document.body.append(edge, pull, btn, tip);
  function flash(msg) { tip.textContent = msg; tip.classList.add("show"); clearTimeout(flash.t); flash.t = setTimeout(() => tip.classList.remove("show"), 1300); }
  btn.addEventListener("click", (e) => { e.stopPropagation(); flash(back()); });

  let id = null, x0 = 0, armed = false;
  const NEED = 110;
  edge.addEventListener("pointerdown", (e) => { if (!e.isPrimary || id !== null) return; id = e.pointerId; x0 = e.clientX; try { edge.setPointerCapture(id); } catch (_) {} pull.style.top = e.clientY + "px"; pull.classList.add("drag"); });
  edge.addEventListener("pointermove", (e) => { if (e.pointerId !== id) return; const p = Math.max(0, Math.min(160, e.clientX - x0)); pull.style.setProperty("--pull", p + "px"); armed = p >= NEED; pull.classList.toggle("armed", armed); });
  const end = (e) => { if (e.pointerId !== id) return; id = null; pull.classList.remove("drag", "armed"); pull.style.setProperty("--pull", "0px"); if (armed && e.type === "pointerup") flash(back()); armed = false; };
  edge.addEventListener("pointerup", end); edge.addEventListener("pointercancel", end);

  // right-edge swipe = forward. On the kiosk hub.js owns the right edge (a short pull = forward, a long pull = leave).
  if (!new URLSearchParams(location.search).has("kiosk")) {
    const fe = document.createElement("div"); fe.className = "bk-edge"; fe.style.left = "auto"; fe.style.right = "0";
    const fp = document.createElement("div"); fp.className = "bk-pull"; fp.textContent = "›"; fp.style.left = "auto"; fp.style.right = "0";
    fp.style.transform = "translateX(calc(70px - var(--pull,0px)))";
    document.body.append(fe, fp);
    let fid = null, fx0 = 0, farmed = false;
    fe.addEventListener("pointerdown", (e) => { if (!e.isPrimary || fid !== null) return; fid = e.pointerId; fx0 = e.clientX; try { fe.setPointerCapture(fid); } catch (_) {} fp.style.top = e.clientY + "px"; fp.classList.add("drag"); });
    fe.addEventListener("pointermove", (e) => { if (e.pointerId !== fid) return; const p = Math.max(0, Math.min(160, fx0 - e.clientX)); fp.style.setProperty("--pull", p + "px"); farmed = p >= NEED; fp.classList.toggle("armed", farmed); });
    const fend = (e) => { if (e.pointerId !== fid) return; fid = null; fp.classList.remove("drag", "armed"); fp.style.setProperty("--pull", "0px"); if (farmed && e.type === "pointerup") flash(forward()); farmed = false; };
    fe.addEventListener("pointerup", fend); fe.addEventListener("pointercancel", fend);
  }

  window.HubBack = { back, forward, stack, flash };
})();
