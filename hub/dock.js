// One bar along the bottom of every screen (Kyle 2026-12-23: "move the side buttons to the bottom, always keep them there,
// scrollable, so navigation stays constant"). Back and Menu are pinned at the ends; the icons between them swipe sideways.
// It replaces the hub's old dock, the floating Back button and the Nellie / Nash / timer tabs on the left edge.
// To add or reorder icons, edit ITEMS. Same bar on the kitchen screen, the Pi, iPads and phones. Load BEFORE cc-link.js.
(function () {
  const src = document.currentScript && document.currentScript.src;
  const HUB = src ? new URL("./", src).href : "/hub/", ROOT = new URL("../", HUB).href;
  const KIOSK = new URLSearchParams(location.search).has("kiosk");
  const k = (q) => (q ? q + (KIOSK ? "&kiosk=1" : "") : KIOSK ? "?kiosk=1" : "");
  const ON_HUB = location.pathname === new URL(HUB).pathname || location.pathname === new URL(HUB).pathname + "index.html";
  const ITEMS = [ // id, icon, label, color, path (for "you are here")
    ["home", "📅", "Home", "#ff3b30"],
    ["stars", "⭐", "Stars", "#34c759"],
    ["Nellie", "🏀", "Nellie", "#e64f8f"],
    ["Nash", "🏀", "Nash", "#2f8fdc"],
    ["drills", "📋", "Drills", "#ff6b35", "/drills/"],
    ["timer", "⏱", "Timer", "#ff9f0a"],
    ["knee", "🦵", "Knee PT", "#ff7eb6", "/knee/"],
    ["countdowns", "⏳", "Countdown", "#bf5af2"],
    ["lights", "💡", "Lights", "#6e4bff", "/hub/lights/"],
    ["wall", "🧱", "Light Wall", "#ff7a00", "/hub/wall/"],
    ["screens", "📺", "Screens", "#30b0c7", "/hub/screens/"],
    ["react", "⚡", "Reaction", "#ffd60a", "/hub/react/"],
  ];
  const KIDS = ["Nellie", "Nash"];
  window.HubDock = true;

  function leave() { if (window.HubTimer) window.HubTimer.hide(); window.hub.closeSheets(); window.hub.closeApps(); }
  function go(id) {
    const H = ON_HUB && window.hub, A = window.HubApps || {};
    if (H && H.S) H.S.last = Date.now();
    if (id === "timer" && window.HubTimer) return window.HubTimer.open();
    if (H) {
      if (id === "home") return H.goHome();
      if (id === "stars" && A.stars) { leave(); return A.stars.open(); }
      if ((id === "Nellie" || id === "Nash") && A.training) { leave(); return A.training.open(id); }
      if (id === "countdowns") { leave(); return H.countdowns(); }
    }
    const to = { home: HUB + k(""), stars: HUB + k("?app=stars"), Nellie: HUB + k("?app=training&kid=Nellie"), Nash: HUB + k("?app=training&kid=Nash"),
      timer: HUB + k("?app=timer"), countdowns: HUB + k("?countdowns=1"), knee: ROOT + "knee/" + k(""), drills: ROOT + "drills/" + k(KIDS.includes(here()) ? "?kid=" + here() : ""),   // from a kid's Training: straight to that kid's drills
       lights: HUB + "lights/" + k(""),
      wall: HUB + "wall/" + k(""), screens: HUB + "screens/" + k(""), react: HUB + "react/" + k("") }[id];
    if (to) location.href = to;
  }
  function here() {
    if (window.HubTimer && window.HubTimer.isOpen()) return "timer";
    if (!ON_HUB) { const it = ITEMS.find((i) => i[4] && location.pathname.startsWith(i[4])); return it ? it[0] : ""; }
    const A = window.HubApps || {};
    if (A.stars && A.stars.isOpen()) return "stars";
    if (A.training && A.training.isOpen()) return (window.hubTrain && window.hubTrain.S.kid) || "";
    return "home";
  }

  const css = `
  :root{--dockh:128px}
  .hd{position:fixed;left:0;right:0;bottom:0;z-index:24;height:var(--dockh);box-sizing:border-box;padding:10px 12px 28px;display:flex;align-items:center;gap:8px;
    background:rgba(24,19,52,.94);border-top:1px solid rgba(255,255,255,.16);color:#fff;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;user-select:none;-webkit-user-select:none}
  .hd-s{flex:1;min-width:0;display:flex;gap:6px;overflow-x:auto;overflow-y:hidden;touch-action:pan-x;overscroll-behavior-x:contain;-webkit-overflow-scrolling:touch;scrollbar-width:none}
  .hd-s::-webkit-scrollbar{display:none}
  .hd-s.more{-webkit-mask-image:linear-gradient(90deg,#000 calc(100% - 36px),#0003);mask-image:linear-gradient(90deg,#000 calc(100% - 36px),#0003)}
  .hd button{flex:none;width:82px;height:90px;margin:0;padding:0;border:0;border-radius:20px;background:none;color:#fff;display:flex;flex-direction:column;align-items:center;
    justify-content:center;gap:4px;font:600 13px system-ui,-apple-system,"Segoe UI",sans-serif;cursor:pointer;touch-action:inherit;transition:transform .12s;box-shadow:none;min-height:0;min-width:0}
  .hd button:active{transform:scale(.92)}
  .hd span{width:60px;height:60px;border-radius:17px;background:var(--c);display:grid;place-items:center;font-size:30px;line-height:1;box-shadow:inset 0 1px 0 #ffffff44}
  .hd em{font-style:normal;white-space:nowrap;font-variant-numeric:tabular-nums}
  .hd button.on{background:#ffffff24}
  .hd-end span{background:#ffffff1f;font-weight:700}
  .hd-end.dim{opacity:.35}
  .hd .run span{background:#30d158;animation:hdp 1.6s infinite}.hd .run em{color:#7dffa0;font-weight:800}
  .hd .done span{background:#ff3b30;animation:hdp .5s infinite}
  @keyframes hdp{50%{box-shadow:0 0 0 6px #30d15844}}
  @media (max-width:600px),(max-height:500px){
    :root{--dockh:calc(env(safe-area-inset-bottom) + 72px)}
    .hd{padding:5px calc(env(safe-area-inset-right) + 6px) calc(env(safe-area-inset-bottom) + 5px) calc(env(safe-area-inset-left) + 6px);gap:4px}
    .hd-s{gap:2px}.hd button{width:58px;height:62px;border-radius:14px;font-size:10px;gap:3px}.hd-end{width:48px!important}
    .hd span{width:42px;height:42px;border-radius:12px;font-size:22px}
  }
  .kt-tab,.tm-tab,.bk-btn{display:none!important}
  /* the hub */
  body.has-dock .dock{display:none}
  body.has-dock.hubpg main,body.has-dock .kx-in{padding-bottom:calc(var(--dockh) + 12px)}
  body.has-dock .tm{padding-bottom:calc(var(--dockh) + 16px)}
  body.has-dock .sheet{z-index:28}
  body.has-dock .bk-toast{bottom:calc(var(--dockh) + 10px)}
  body.has-dock .homebar,body.has-dock.tm-open .homebar{height:26px;padding-bottom:9px;z-index:25}
  @media (max-width:600px),(max-height:500px){body.has-dock .fab{bottom:calc(var(--dockh) + 14px)}}
  /* other pages: room at the end, and their own bottom buttons sit above the bar */
  body.has-dock.dockpg::after{content:"";display:block;height:var(--dockh);flex:none}
  body.has-dock.dockpg .toast{bottom:calc(var(--dockh) + 16px)}
  body.dock-off .hd{display:none}`;

  function build() {
    const st = document.createElement("style"); st.textContent = css; document.body.appendChild(st);   // after the page's own styles
    document.body.classList.add("has-dock", ON_HUB ? "hubpg" : "dockpg");
    const nav = document.createElement("nav"); nav.className = "hd"; nav.setAttribute("aria-label", "Hub");
    nav.innerHTML = `<button class="hd-end" data-hd="back"><span>‹</span><em>Back</em></button><div class="hd-s">${ITEMS.map(([id, ic, lb, c]) =>
      `<button data-hd="${id}" style="--c:${c}"><span>${ic}</span><em>${lb}</em></button>`).join("")}</div><button class="hd-end" data-hd="menu"><span>☰</span><em>Menu</em></button>`;
    document.body.appendChild(nav);
    const s = nav.querySelector(".hd-s"), back = nav.querySelector('[data-hd="back"]'), tm = nav.querySelector('[data-hd="timer"]');
    const more = () => { s.classList.toggle("more", s.scrollLeft + s.clientWidth < s.scrollWidth - 4); };
    try { s.scrollLeft = +sessionStorage.getItem("hd.x") || 0; } catch (_) {}
    s.addEventListener("scroll", () => { more(); try { sessionStorage.setItem("hd.x", s.scrollLeft); } catch (_) {} }, { passive: true });
    addEventListener("resize", more); more();
    nav.addEventListener("click", (e) => {
      const b = e.target.closest("[data-hd]"); if (!b) return; e.stopPropagation();
      const id = b.dataset.hd;
      if (id === "menu") { if (window.HubCC) window.HubCC.open(); }
      else if (id === "back") { if (window.HubBack) window.HubBack.flash(window.HubBack.back()); else if (window.HubTimer && window.HubTimer.isOpen()) window.HubTimer.hide(); else if (history.length > 1) history.back(); else location.href = HUB + k(""); }
      else go(id);
      tick();
    });
    let last = null;
    function tick() {
      const h = here();
      if (h !== last) { last = h; nav.querySelectorAll(".hd-s button").forEach((b) => { const on = b.dataset.hd === h; b.classList.toggle("on", on);
        if (on && (b.offsetLeft - s.offsetLeft < s.scrollLeft || b.offsetLeft - s.offsetLeft + b.offsetWidth > s.scrollLeft + s.clientWidth)) s.scrollLeft = b.offsetLeft - s.offsetLeft - 40; }); }
      const t = document.getElementById("tm-tab"), txt = t && t.querySelector("b"), run = !!(t && t.classList.contains("run")), done = !!(t && t.classList.contains("done"));
      tm.classList.toggle("run", run); tm.classList.toggle("done", done);
      const lb = (run || done) && txt ? txt.textContent : "Timer", em = tm.querySelector("em"); if (em.textContent !== lb) em.textContent = lb;
      back.classList.toggle("dim", ON_HUB && h === "home" && !!window.HubBack && window.HubBack.stack.length <= 1);
      const play = document.getElementById("play"); if (play) document.body.classList.toggle("dock-off", !play.hidden);   // Reaction Wall: no bar mid-game
    }
    tick(); setInterval(tick, 250);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", build); else build();
})();
