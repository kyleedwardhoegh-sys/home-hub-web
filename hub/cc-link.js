// Control Center from every screen (Kyle 2026-12-09). A small "⌄ Control Center" pill at the top of the page.
// On the hub (/hub/) it opens the Control Center in place (hub.js calls HubCC.mount(open)); on every other page
// it goes to the hub with ?cc=1, which opens it there. Keeps ?kiosk=1 so the kiosk stays in kiosk mode.
(function () {
  const src = document.currentScript && document.currentScript.src;
  const HUB = src ? new URL("./", src).href : "/hub/";
  const kiosk = new URLSearchParams(location.search).has("kiosk");
  const css = `.cc-pill{position:fixed;top:6px;left:50%;transform:translateX(-50%);z-index:29;height:40px;padding:0 18px;border-radius:20px;border:0;
    background:rgba(20,16,40,.55);color:#fff;font:600 16px system-ui,-apple-system,"Segoe UI",sans-serif;display:flex;align-items:center;gap:6px;
    -webkit-backdrop-filter:blur(12px);backdrop-filter:blur(12px);box-shadow:0 4px 14px #0004;text-decoration:none;touch-action:manipulation;cursor:pointer}
    .cc-pill b{font-size:18px;line-height:1}@media print{.cc-pill{display:none}}`;
  function make(onTap) {
    if (document.getElementById("cc-pill")) return;
    const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
    const el = document.createElement(onTap ? "button" : "a");
    el.id = "cc-pill"; el.className = "cc-pill"; el.innerHTML = "<b>⌄</b> Control Center"; el.setAttribute("aria-label", "Open Control Center");
    if (onTap) { el.type = "button"; el.addEventListener("click", (e) => { e.stopPropagation(); onTap(); }); }
    else el.href = HUB + "?cc=1" + (kiosk ? "&kiosk=1" : "");
    document.body.appendChild(el);
  }
  window.HubCC = { mount: make };
  const boot = () => { if (!window.HubCCInHub) make(null); };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();
