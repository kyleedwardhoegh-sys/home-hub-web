// Control Center from every screen (Kyle 2026-12-09): swipe down from the upper-right corner, same as the hub's
// home screen. Works over the hub's apps (Training, Stars, timer) and on every other kitchen page. On the hub,
// hub.js calls HubCC.mount(open) and the Control Center opens in place; on other pages the swipe goes to the hub
// with ?cc=1, which opens it there (keeps ?kiosk=1). Touch events are used as well as pointer events because a
// scrolling list cancels pointer events mid-swipe, which is why the old swipe only worked on the home screen.
(function () {
  const src = document.currentScript && document.currentScript.src;
  const HUB = src ? new URL("./", src).href : "/hub/";
  const kiosk = new URLSearchParams(location.search).has("kiosk");
  let open = () => { location.href = HUB + "?cc=1" + (kiosk ? "&kiosk=1" : ""); };
  let canOpen = () => true;
  const CORNER_W = 150, CORNER_H = 80, PULL = 60;
  let start = null;
  const pt = (e) => (e.touches && e.touches[0]) || (e.changedTouches && e.changedTouches[0]) || e;
  function down(e) {
    const p = pt(e);
    start = p.clientX > innerWidth - CORNER_W && p.clientY < CORNER_H && canOpen() ? p.clientY : null;
  }
  function move(e) {
    if (start === null) return;
    if (pt(e).clientY - start > PULL) { start = null; open(); }
  }
  const stop = () => { start = null; };
  const o = { capture: true, passive: true };
  addEventListener("touchstart", down, o); addEventListener("touchmove", move, o);
  addEventListener("touchend", stop, o); addEventListener("touchcancel", stop, o);
  addEventListener("pointerdown", (e) => { if (e.pointerType === "mouse") down(e); }, o);
  addEventListener("pointermove", (e) => { if (e.pointerType === "mouse" && e.buttons) move(e); }, o);
  addEventListener("pointerup", (e) => { if (e.pointerType === "mouse") stop(); }, o);
  // the little grabber bar in the corner, shown above apps too (hidden on phones, like the hub's)
  function cue() {
    if (document.getElementById("cc-cue2")) return;
    const st = document.createElement("style");
    st.textContent = ".cc-cue2{position:fixed;top:10px;right:22px;width:64px;height:6px;border-radius:3px;background:#ffffff77;box-shadow:0 0 0 1px #0002;pointer-events:none;z-index:29}@media (max-width:720px){.cc-cue2{display:none}}";
    document.head.appendChild(st);
    const c = document.createElement("div"); c.className = "cc-cue2"; c.id = "cc-cue2"; document.body.appendChild(c);
  }
  window.HubCC = { mount(fn, can) { if (fn) open = fn; if (can) canOpen = can; } };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", cue); else cue();
})();
