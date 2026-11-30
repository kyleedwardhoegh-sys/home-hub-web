// "Hey Hub" (Kyle, 2026-11-30): the always-on listener on the closet PC (hub-v2\hey-hub.pyw) hears
// the wake phrase, opens the kiosk if it's closed, then calls HubVoice.start() over the kiosk's debug
// port. Anyone can also call it from the page. Free Edge speech recognition, no assistant voice:
// the answer is on screen (a caption, then the screen it opened or a ✓ toast).
// Commands: "go home" · "open calendar / stars / training / countdowns / timer" · "Nash's chores"
// · "go back" (previous screen) · "start a 5 minute timer" · "add practice Tuesday at 6" / "put … on the calendar" · "Nellie is done with the dishes".
(function () {
  const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
  const KIDS = ["Nellie", "Nash"];
  let rec = null, el = null;
  const css = `.hv{position:fixed;left:0;right:0;bottom:0;z-index:9000;display:flex;justify-content:center;padding:0 24px 40px;pointer-events:none}
.hv-card{pointer-events:auto;width:100%;max-width:640px;border-radius:32px;padding:26px 30px;background:rgba(28,28,40,.92);backdrop-filter:blur(20px);
 border:1px solid rgba(255,255,255,.2);box-shadow:0 20px 60px #0008;color:#fff;display:flex;align-items:center;gap:22px;transform:translateY(140%);transition:transform .25s ease}
.hv.on .hv-card{transform:none}
.hv-dot{flex:none;width:72px;height:72px;border-radius:50%;background:radial-gradient(circle at 35% 35%,#7dd3fc,#6366f1 60%,#a855f7);display:grid;place-items:center;font-size:34px}
.hv.live .hv-dot{animation:hvp 1.1s ease-in-out infinite}@keyframes hvp{50%{transform:scale(1.12);box-shadow:0 0 0 14px #818cf833}}
.hv-t{flex:1;min-width:0}.hv-t small{display:block;font-size:15px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;color:rgba(235,235,245,.7)}
.hv-t b{display:block;font-size:30px;line-height:1.2;margin-top:4px;word-wrap:break-word}
.hv-x{flex:none;width:64px;height:64px;border-radius:50%;border:0;background:rgba(255,255,255,.14);color:#fff;font-size:28px}`;
  function dom() {
    if (el) return el;
    const s = document.createElement("style"); s.textContent = css; document.head.appendChild(s);
    el = document.createElement("div"); el.className = "hv"; el.hidden = true;
    el.innerHTML = `<div class="hv-card"><div class="hv-dot">🎤</div><div class="hv-t"><small id="hv-s">Listening…</small><b id="hv-b">Say what you need</b></div><button class="hv-x" aria-label="Stop">✕</button></div>`;
    el.querySelector(".hv-x").addEventListener("click", stop);
    document.body.appendChild(el);
    return el;
  }
  const say = (small, big) => { dom(); el.querySelector("#hv-s").textContent = small; el.querySelector("#hv-b").textContent = big; };
  function show() { dom(); el.hidden = false; requestAnimationFrame(() => el.classList.add("on")); clearTimeout(show.t); }
  function hide(ms = 0) { clearTimeout(show.t); show.t = setTimeout(() => { if (!el) return; el.classList.remove("on", "live"); setTimeout(() => { if (!rec) el.hidden = true; }, 260); }, ms); }
  function stop() { if (rec) { try { rec.abort(); } catch (e) {} rec = null; } hide(); }
  function start() {
    if (!Speech) return false;
    if (rec) return true;
    show(); el.classList.add("live"); say("Listening…", "Say what you need");
    rec = new Speech(); rec.lang = "en-US"; rec.interimResults = true;
    let fin = "";
    rec.onresult = (e) => { let inter = ""; for (let k = e.resultIndex; k < e.results.length; k++) { if (e.results[k].isFinal) fin += e.results[k][0].transcript; else inter += e.results[k][0].transcript; } say("Listening…", `“${(fin + inter).trim()}”`); };
    rec.onerror = (e) => { if (e.error === "no-speech" || e.error === "aborted") return; say("Mic problem", e.error === "not-allowed" ? "The microphone is blocked" : e.error); };
    rec.onend = () => { rec = null; el.classList.remove("live"); if (fin.trim()) act(fin.trim()); else { say("Didn't hear anything", "Say “Hey Hub” to try again"); hide(2500); } };
    try { rec.start(); } catch (e) { rec = null; return false; }
    if (window.hub && window.hub.S) window.hub.S.last = Date.now();
    return true;
  }
  const words = { one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, fifteen: 15, twenty: 20, thirty: 30, a: 1 };
  const apps = () => window.HubApps || {};
  function done(msg, ms = 2200) { say("Got it ✓", msg); hide(ms); }
  function act(text) {
    const t = text.toLowerCase().replace(/[.,!?]/g, "").trim();
    const kid = KIDS.find((k) => t.includes(k.toLowerCase()));
    const H = window.hub || {};
    say("Heard", `“${text}”`);
    // "go back" (Kyle 2026-11-30): previous screen, like iPhone back
    if (/\b(go back|back up|previous|last screen)\b|^back$/.test(t)) { const r = back(); return done(r); }
    // timer: "start a 5 minute timer", "timer for 10 minutes"
    const tm = /(\d+|\b(?:one|two|three|four|five|six|seven|eight|nine|ten|fifteen|twenty|thirty|a)\b)[\s-]*(minute|min|second|sec)/.exec(t);
    if (/\b(timer|stopwatch)\b/.test(t)) {
      if (window.HubTimer) window.HubTimer.open(tm ? { n: +tm[1] || words[tm[1]], unit: tm[2] } : /stopwatch/.test(t) ? { tab: "watch" } : undefined);
      return done(tm ? `${tm[1]} ${tm[2]} timer started` : /stopwatch/.test(t) ? "Stopwatch" : "Timer");
    }
    if (/\b(go )?home\b|\bclose\b|\bnever ?mind\b|\bcancel\b|\bthat's all\b|\broll out\b/.test(t) && !/\badd\b/.test(t)) { H.goHome && H.goHome(); return done("Home"); }
    // "Nellie is done with the dishes" / "I finished my reading"
    if (/\b(done|finished|did)\b/.test(t) && window.hubKids) {
      if (apps().stars) apps().stars.open(kid);
      const go = () => window.hubKids.heard(text);
      window.hubKids.S && window.hubKids.S.loaded ? go() : setTimeout(go, 2500);
      return hide(3000);
    }
    // calendar add: "add practice tuesday at 6", "put dentist on the calendar friday"
    if (/^(add|put|schedule)\b|\bon the calendar\b|\bto the calendar\b/.test(t) && H.openAdd) {
      const clean = text.replace(/\b(on|to) the (family )?calendar\b/i, "");
      H.openAdd(); const title = H.understand(clean); document.getElementById("ev-title").textContent = title; H.drawAdd();
      return done(`Check it, then tap “Add to calendar”`, 3500);
    }
    if (/\b(chores?|stars?|jobs?)\b/.test(t) && apps().stars) { apps().stars.open(kid); return done(kid ? `${kid}'s stars` : "Stars"); }
    if (/\b(training|workout|drills?|practice)\b/.test(t) && apps().training) { apps().training.open(kid); return done(kid ? `${kid}'s training` : "Training"); }
    if (/\bcountdowns?\b/.test(t)) { const b = document.querySelector('.app[data-app="countdowns"]'); b && b.click(); return done("Countdowns"); }
    if (/\b(calendar|schedule|week)\b/.test(t)) { const b = document.querySelector('.app[data-app="calendar"]'); b && b.click(); return done("Calendar"); }
    say("Not sure what to do with that", `“${text}”`); hide(4000);
  }
  // ---------- back: a screen history (touch or voice) so "go back" returns to the previous screen ----------
  // A "screen" = which app is open (and whose) or the calendar's view/day/person. Overlays (sheets, timer,
  // Control Center) close first, like a phone. Checked every 0.4 s, so taps count too.
  const stack = [];
  function screen() {
    const A = apps(), H = window.hub || {};
    if (A.stars && A.stars.isOpen && A.stars.isOpen()) return { app: "stars", kid: window.hubKids && window.hubKids.S.kid };
    if (A.training && A.training.isOpen && A.training.isOpen()) return { app: "training", kid: window.hubTrain && window.hubTrain.S.kid };
    const S = H.S || {};
    return { app: null, view: S.view, anchor: S.anchor, filter: S.filter || null };
  }
  const key = (x) => JSON.stringify(x);
  setInterval(() => { const c = screen(); if (!stack.length || key(stack[stack.length - 1]) !== key(c)) { stack.push(c); if (stack.length > 30) stack.shift(); } }, 400);
  function back() {
    const open = [...document.querySelectorAll(".sheet:not([hidden])")];
    if (open.length) { open.forEach((x) => (x.hidden = true)); return "Closed"; }
    if (window.HubTimer && window.HubTimer.isOpen()) { window.HubTimer.hide(); return "Timer hidden"; }
    const cc = document.getElementById("cc"); if (cc && !cc.hidden) { cc.hidden = true; return "Closed"; }
    const cur = screen();
    while (stack.length && key(stack[stack.length - 1]) === key(cur)) stack.pop();
    const prev = stack[stack.length - 1];
    if (!prev) { const H = window.hub || {}; if (cur.app || cur.view !== "week" || cur.filter) { H.goHome && H.goHome(); return "Home"; } return "Already on the home screen"; }
    const A = apps(), H = window.hub || {};
    Object.values(A).forEach((a) => a && a.close && a.isOpen && a.isOpen() && a.close());
    if (prev.app && A[prev.app]) { A[prev.app].open(prev.kid); return "Back"; }
    if (H.S) { H.S.view = prev.view; H.S.anchor = prev.anchor; H.S.filter = prev.filter; H.render && H.render(); }
    return "Back";
  }
  window.HubBack = { back, stack };

  // run(text): a request the always-on listener already transcribed ("Optimus, five minute timer" in one breath)
  function run(text) { show(); act(String(text || "")); }
  window.HubVoice = { start, stop, act, run, ready: true };
})();
