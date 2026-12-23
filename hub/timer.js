// Hub Timer (Kyle 2026-11-29: "an easy way to get in and out of a stopwatch, a lot of their workouts need a timer").
// A ⏱ tab hangs on the left edge of every hub screen. Tap it: a full-screen Stopwatch / Timer / Intervals panel
// with digits big enough to read across the kitchen. "Hide" (or the home bar) tucks it away and it KEEPS RUNNING;
// the tab then shows the live time, so it's one tap back in. State is timestamp-based in localStorage, so a page
// reload or leaving to another page doesn't lose it. While anything is running the 3-minute idle reset is skipped
// (hub.js asks HubTimer.running()). Open directly with /hub/?app=timer.
(function () {
  const KEY = "hub.timer.v1";
  const $ = (id) => document.getElementById(id);
  const now = () => Date.now();
  // folder this script lives in (hub/), so the "How" link works from other pages too (Knee Cup, 2026-12-07)
  const BASE = (document.currentScript && document.currentScript.src) ? new URL(".", document.currentScript.src).href : "";
  const def = () => ({ tab: "watch", w: { start: 0, acc: 0, laps: [] }, t: { len: 60000, end: 0, left: 60000 }, iv: { work: 30, rest: 15, rounds: 8, start: 0, pausedAt: 0 }, m: { bpm: 120, beats: 4 } });
  let S = (() => { try { return Object.assign(def(), JSON.parse(localStorage.getItem(KEY)) || {}); } catch (e) { return def(); } })();
  S.m = Object.assign({ bpm: 120, beats: 4 }, S.m || {});
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(S)); } catch (e) {} };

  const css = `
  body.tm-open .tm-tab{display:none}
  .tm-tab{position:fixed;left:0;bottom:330px;z-index:19;min-width:50px;height:74px;padding:0 12px 0 6px;border-radius:0 37px 37px 0;border:0;
    background:linear-gradient(135deg,#ff9f0a,#ff375f);color:#fff;font:800 30px system-ui;display:flex;align-items:center;gap:8px;box-shadow:0 8px 24px #0008;touch-action:manipulation}
  .tm-tab b{font-size:30px;font-variant-numeric:tabular-nums}
  .tm-tab.run{background:linear-gradient(135deg,#30d158,#0a84ff);animation:tmPulse 1.6s infinite}
  .tm-tab.done{background:#ff3b30;animation:tmPulse .5s infinite}
  @keyframes tmPulse{50%{box-shadow:0 0 0 12px #30d15833,0 8px 24px #0008}}
  .tm{position:fixed;inset:0;z-index:22;background:radial-gradient(circle at 50% 20%,#24305e,#07061a 70%);color:#fff;display:flex;flex-direction:column;
    padding:40px 26px 90px;font-family:system-ui,-apple-system,"Segoe UI",sans-serif;user-select:none;touch-action:manipulation}
  .tm[hidden]{display:none}
  body.tm-open .homebar{z-index:23}
  @media (max-width: 600px), (max-height: 500px) {.tm{overflow-y:auto;touch-action:pan-y;padding-bottom:calc(env(safe-area-inset-bottom) + 90px)}.tm>*{flex-shrink:0}.tm-top{gap:6px}.tm-top button{min-width:0;padding:0 2px;font-size:13px!important}.tm-hide,.tm-how{top:calc(env(safe-area-inset-top) + 14px)}}
  .tm-top{display:flex;gap:10px;margin-top:70px}
  .tm-top button{flex:1;height:72px;border-radius:22px;border:0;background:#ffffff14;color:#fff;font:700 24px system-ui}
  .tm-top button.on{background:#fff;color:#111}
  .tm-hide{position:absolute;top:34px;right:26px;height:64px;padding:0 26px;border-radius:32px;border:0;background:#ffffff1c;color:#fff;font:700 22px system-ui}
  .tm-how{position:absolute;top:34px;left:26px;height:64px;padding:0 22px;border-radius:32px;background:#ffffff14;color:#fff;font:700 22px system-ui;display:flex;align-items:center;text-decoration:none}
  .tm-face{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
  .tm-big{font-size:min(30vw,250px);font-weight:800;font-variant-numeric:tabular-nums;letter-spacing:-.03em;line-height:1}
  .tm-big small{font-size:.38em;opacity:.7}
  .tm-sub{font-size:30px;font-weight:700;opacity:.8;margin-top:12px;min-height:40px}
  .tm.work .tm-big{color:#30d158}.tm.rest .tm-big{color:#64d2ff}.tm.alarm{animation:tmFlash .5s infinite}
  @keyframes tmFlash{50%{background:#7a0010}}
  .tm-chips{display:flex;flex-wrap:wrap;gap:12px;justify-content:center;margin:18px 0 6px}
  .tm-chips button{min-width:110px;height:72px;border-radius:20px;border:0;background:#ffffff18;color:#fff;font:700 24px system-ui;padding:0 16px}
  .tm-chips button.on{background:#ff9f0a;color:#1a1000}
  .tm-row{display:flex;gap:14px}
  .tm-row button{flex:1;height:110px;border-radius:30px;border:0;font:800 34px system-ui;color:#fff;background:#ffffff1c}
  .tm-row .go{background:#30d158;color:#032b10}.tm-row .stop{background:#ff453a}
  .tm-laps{max-height:170px;overflow:auto;font-size:24px;opacity:.85;margin-top:10px;font-variant-numeric:tabular-nums}
  .tm-laps div{padding:4px 0}
  .tm-dots{display:flex;gap:18px;justify-content:center;margin-top:18px}
  .tm-dots i{width:34px;height:34px;border-radius:50%;background:#ffffff22;transition:background .05s}
  .tm-dots i.hit{background:#30d158}.tm-dots i.hit.one{background:#ff9f0a}
  .tm.beat .tm-big{color:#ffd60a}`;

  // ---------- sound ----------
  let actx = null;
  function beep(f = 880, ms = 160, vol = 0.3) {
    try { actx = actx || new (window.AudioContext || window.webkitAudioContext)(); const o = actx.createOscillator(), g = actx.createGain();
      o.type = "square"; o.frequency.value = f; g.gain.value = vol; o.connect(g).connect(actx.destination); o.start(); o.stop(actx.currentTime + ms / 1000); } catch (e) {}
  }
  // ---------- metronome (Kyle 2026-12-09): Web Audio clicks scheduled ahead so the beat stays steady ----------
  let mOn = false, mNext = 0, mBeat = 0, mTimer = 0, taps = [];
  function click(at, accent) {
    const o = actx.createOscillator(), g = actx.createGain();
    o.frequency.value = accent ? 1600 : 1000; g.gain.setValueAtTime(accent ? 0.5 : 0.32, at); g.gain.exponentialRampToValueAtTime(0.001, at + 0.05);
    o.connect(g).connect(actx.destination); o.start(at); o.stop(at + 0.06);
  }
  function mSchedule() {
    while (mNext < actx.currentTime + 0.12) {
      const n = mBeat, accent = S.m.beats > 1 && n % S.m.beats === 0;
      click(mNext, accent);
      const delay = Math.max(0, (mNext - actx.currentTime) * 1000);
      setTimeout(() => flashBeat(n), delay);
      mNext += 60 / S.m.bpm; mBeat++;
    }
  }
  function mStart() {
    try { actx = actx || new (window.AudioContext || window.webkitAudioContext)(); actx.resume(); } catch (e) { return; }
    mOn = true; mBeat = 0; mNext = actx.currentTime + 0.08; clearInterval(mTimer); mTimer = setInterval(mSchedule, 25); mSchedule();
  }
  function mStop() { mOn = false; clearInterval(mTimer); }
  function flashBeat(n) {
    if (!mOn) return;
    const dots = document.querySelectorAll("#tm-dots i"), k = S.m.beats > 1 ? n % S.m.beats : 0;
    dots.forEach((d, i) => d.classList.toggle("hit", i === k));
    const v = $("tm"); if (v && S.tab === "metro") { v.classList.add("beat"); setTimeout(() => v.classList.remove("beat"), 90); }
  }
  const setBpm = (b) => { S.m.bpm = Math.max(30, Math.min(240, Math.round(b))); };

  const alarm = () => [0, 300, 600, 1200, 1500, 1800].forEach((d) => setTimeout(() => beep(1046, 220, 0.4), d));

  // ---------- time math ----------
  const fmt = (ms, tenths) => { ms = Math.max(0, ms); const s = Math.floor(ms / 1000), m = Math.floor(s / 60);
    return `${m}:${String(s % 60).padStart(2, "0")}${tenths ? `<small>.${Math.floor((ms % 1000) / 100)}</small>` : ""}`; };
  const watchMs = () => S.w.acc + (S.w.start ? now() - S.w.start : 0);
  const timerMs = () => (S.t.end ? S.t.end - now() : S.t.left);
  function ivState() {
    const { work, rest, rounds, start, pausedAt } = S.iv; if (!start) return { phase: "ready", round: 1, left: work * 1000 };
    const el = (pausedAt || now()) - start, cyc = (work + rest) * 1000, i = Math.floor(el / cyc), into = el - i * cyc;
    if (i >= rounds || (i === rounds - 1 && into >= work * 1000 && rest > 0) ) return { phase: "done", round: rounds, left: 0 };
    return into < work * 1000 ? { phase: "work", round: i + 1, left: work * 1000 - into } : { phase: "rest", round: i + 1, left: cyc - into };
  }
  const running = () => !!(mOn || S.w.start || S.t.end || (S.iv.start && !S.iv.pausedAt && ivState().phase !== "done"));

  // ---------- DOM ----------
  function ensure() {
    if ($("tm")) return;
    const st = document.createElement("style"); st.textContent = css; document.head.appendChild(st);
    const tab = document.createElement("button"); tab.className = "tm-tab"; tab.id = "tm-tab"; tab.setAttribute("aria-label", "Timer"); tab.innerHTML = "⏱";
    tab.addEventListener("click", open); document.body.appendChild(tab);
    const v = document.createElement("section"); v.className = "tm"; v.id = "tm"; v.hidden = true; document.body.appendChild(v);
    v.addEventListener("click", onTap);
  }
  let alarmOn = false;
  function render() {
    const v = $("tm"); if (!v || v.hidden) return;
    const tabs = [["watch", "⏱ Stopwatch"], ["timer", "⏳ Timer"], ["iv", "🔁 Intervals"], ["metro", "🥁 Metronome"]];
    let face = "", ctl = "";
    if (S.tab === "watch") {
      face = `<div class="tm-big" id="tm-big">${fmt(watchMs(), true)}</div><div class="tm-sub">${S.w.start ? "Running" : watchMs() ? "Paused" : "Tap Start"}</div>
        <div class="tm-laps">${S.w.laps.map((l, i) => `<div>Lap ${i + 1} · ${fmt(l, true)}</div>`).reverse().join("")}</div>`;
      ctl = S.w.start ? `<button data-a="lap">Lap</button><button class="stop" data-a="wstop">Stop</button>` : `<button data-a="wreset">Reset</button><button class="go" data-a="wgo">${watchMs() ? "Resume" : "Start"}</button>`;
    } else if (S.tab === "timer") {
      const lens = [30, 45, 60, 90, 120, 180, 300, 600];
      face = `<div class="tm-big" id="tm-big">${fmt(timerMs() + (S.t.end ? 999 : 0))}</div><div class="tm-sub" id="tm-sub">${alarmOn ? "⏰ Time!" : S.t.end ? "Counting down" : "Pick a time"}</div>
        <div class="tm-chips">${lens.map((s) => `<button data-len="${s}" class="${!S.t.end && S.t.len === s * 1000 ? "on" : ""}">${s < 60 ? s + "s" : s / 60 + " min"}</button>`).join("")}
        <button data-add="-15">−15s</button><button data-add="15">+15s</button></div>`;
      ctl = S.t.end ? `<button data-a="treset">Reset</button><button class="stop" data-a="tpause">Pause</button>` : `<button data-a="treset">Reset</button><button class="go" data-a="tgo">${S.t.left < S.t.len ? "Resume" : "Start"}</button>`;
    } else if (S.tab === "metro") {
      const presets = [60, 80, 100, 120, 140, 160, 180];
      face = `<div class="tm-big" id="tm-big">${S.m.bpm}<small> bpm</small></div>
        <div class="tm-dots" id="tm-dots">${Array.from({ length: S.m.beats > 1 ? S.m.beats : 1 }, (_, i) => `<i class="${i === 0 && S.m.beats > 1 ? "one" : ""}"></i>`).join("")}</div>
        <div class="tm-chips"><button data-bpm="-5">−5</button><button data-bpm="-1">−1</button><button data-bpm="1">+1</button><button data-bpm="5">+5</button><button data-a="tap">👆 Tap tempo</button></div>
        <div class="tm-chips">${presets.map((b) => `<button data-setbpm="${b}" class="${S.m.bpm === b ? "on" : ""}">${b}</button>`).join("")}</div>
        <div class="tm-chips">${[[1, "No accent"], [2, "2 beats"], [3, "3 beats"], [4, "4 beats"]].map(([n, l]) => `<button data-beats="${n}" class="${S.m.beats === n ? "on" : ""}">${l}</button>`).join("")}</div>`;
      ctl = mOn ? `<button class="stop" data-a="mstop">Stop</button>` : `<button class="go" data-a="mgo">Start</button>`;
    } else {
      const s = ivState(), on = S.iv.start && !S.iv.pausedAt && s.phase !== "done";
      v.classList.toggle("work", s.phase === "work"); v.classList.toggle("rest", s.phase === "rest");
      const presets = [[30, 15, 8], [40, 20, 6], [45, 15, 10], [60, 30, 5], [20, 10, 8]];
      face = `<div class="tm-big" id="tm-big">${fmt(s.left + (on ? 999 : 0))}</div>
        <div class="tm-sub" id="tm-sub">${s.phase === "done" ? "🎉 Done!" : s.phase === "ready" ? `${S.iv.work}s on · ${S.iv.rest}s off · ${S.iv.rounds} rounds` : `${s.phase === "work" ? "💪 WORK" : "😮‍💨 REST"} · round ${s.round} of ${S.iv.rounds}`}</div>
        ${S.iv.start ? "" : `<div class="tm-chips">${presets.map(([w, r, n]) => `<button data-iv="${w},${r},${n}" class="${S.iv.work === w && S.iv.rest === r && S.iv.rounds === n ? "on" : ""}">${w}/${r} × ${n}</button>`).join("")}</div>`}`;
      ctl = on ? `<button data-a="ivreset">Reset</button><button class="stop" data-a="ivpause">Pause</button>` : `<button data-a="ivreset">Reset</button><button class="go" data-a="ivgo">${S.iv.start && s.phase !== "done" ? "Resume" : "Start"}</button>`;
    }
    if (S.tab !== "iv") v.classList.remove("work", "rest");
    v.classList.toggle("alarm", alarmOn);
    v.innerHTML = `<a class="tm-how" href="${BASE}tour/timer.html${new URLSearchParams(location.search).has("kiosk") ? "?kiosk=1" : ""}">❔ How</a>
      <button class="tm-hide" data-a="hide">Hide ▾${running() ? " (keeps going)" : ""}</button>
      <div class="tm-top">${tabs.map(([k, l]) => `<button data-tab="${k}" class="${S.tab === k ? "on" : ""}">${l}</button>`).join("")}</div>
      <div class="tm-face">${face}</div><div class="tm-row">${ctl}</div>`;
  }
  // light per-frame update of just the digits + the edge tab
  let lastSec = -1, lastPhase = "";
  function tick() {
    const tab = $("tm-tab"); if (!tab) return;
    // timer finished?
    if (S.t.end && timerMs() <= 0) { S.t.end = 0; S.t.left = S.t.len; save(); alarmOn = true; alarm(); setTimeout(() => { alarmOn = false; render(); paintTab(); }, 6000); render(); }
    if (S.t.end) { const s = Math.ceil(timerMs() / 1000); if (s !== lastSec && s <= 3 && s > 0) beep(660, 120); lastSec = s; }
    if (S.iv.start && !S.iv.pausedAt) { const s = ivState(), sec = Math.ceil(s.left / 1000), key = s.phase + s.round;
      if (key !== lastPhase) { if (lastPhase) { s.phase === "done" ? alarm() : beep(s.phase === "work" ? 1046 : 523, 400, 0.4); } lastPhase = key; render(); }
      else if (s.phase !== "done" && sec <= 3 && sec > 0 && sec !== lastSec) beep(660, 100); lastSec = sec; }
    const big = $("tm-big");
    if (big && !$("tm").hidden) {
      if (S.tab === "watch") big.innerHTML = fmt(watchMs(), true);
      if (S.tab === "timer") big.innerHTML = fmt(timerMs() + (S.t.end ? 999 : 0));
      if (S.tab === "iv") { const s = ivState(); big.innerHTML = fmt(s.left + (S.iv.start && !S.iv.pausedAt && s.phase !== "done" ? 999 : 0)); }
    }
    paintTab();
  }
  function paintTab() {
    const tab = $("tm-tab"); if (!tab) return;
    let txt = "";
    if (mOn) txt = S.m.bpm + " bpm"; else if (S.t.end) txt = fmt(timerMs() + 999); else if (S.iv.start && !S.iv.pausedAt && ivState().phase !== "done") { const s = ivState(); txt = (s.phase === "work" ? "💪 " : "😮‍💨 ") + fmt(s.left + 999); } else if (S.w.start) txt = fmt(watchMs());
    tab.className = `tm-tab${alarmOn ? " done" : txt ? " run" : ""}`;
    tab.innerHTML = alarmOn ? "⏰ <b>Time!</b>" : txt ? `${mOn && !S.t.end ? "🥁" : "⏱"} <b>${txt}</b>` : "⏱";
  }

  function onTap(e) {
    const b = e.target.closest("button"); if (!b) return; const d = b.dataset;
    beep(1200, 25, 0.08); // tiny click so taps feel live (also unlocks audio)
    if (d.tab) { S.tab = d.tab; save(); render(); return; }
    if (d.len) { S.t = { len: +d.len * 1000, end: 0, left: +d.len * 1000 }; save(); render(); return; }
    if (d.add) { const n = +d.add * 1000; if (S.t.end) S.t.end = Math.max(now() + 1000, S.t.end + n); else { S.t.left = Math.max(5000, S.t.left + n); S.t.len = S.t.left; } save(); render(); return; }
    if (d.bpm) { setBpm(S.m.bpm + +d.bpm); save(); render(); return; }
    if (d.setbpm) { setBpm(+d.setbpm); save(); render(); return; }
    if (d.beats) { S.m.beats = +d.beats; if (mOn) mBeat = 0; save(); render(); return; }
    if (d.iv) { const [w, r, n] = d.iv.split(",").map(Number); Object.assign(S.iv, { work: w, rest: r, rounds: n, start: 0, pausedAt: 0 }); save(); render(); return; }
    switch (d.a) {
      case "hide": hide(); return;
      case "mgo": mStart(); break;
      case "mstop": mStop(); break;
      case "tap": { const t = now(); taps = taps.filter((x) => t - x < 3000).concat(t);
        if (taps.length >= 2) { const gaps = taps.slice(1).map((x, i) => x - taps[i]); setBpm(60000 / (gaps.reduce((a, b) => a + b, 0) / gaps.length)); } break; }
      case "wgo": S.w.start = now(); break;
      case "wstop": S.w.acc = watchMs(); S.w.start = 0; break;
      case "wreset": S.w = { start: 0, acc: 0, laps: [] }; break;
      case "lap": S.w.laps.push(watchMs()); break;
      case "tgo": alarmOn = false; S.t.end = now() + S.t.left; lastSec = -1; break;
      case "tpause": S.t.left = Math.max(0, timerMs()); S.t.end = 0; break;
      case "treset": alarmOn = false; S.t.end = 0; S.t.left = S.t.len; break;
      case "ivgo": { const s = ivState(); if (!S.iv.start || s.phase === "done") { S.iv.start = now(); lastPhase = ""; } else if (S.iv.pausedAt) { S.iv.start += now() - S.iv.pausedAt; } S.iv.pausedAt = 0; if (!lastPhase) beep(1046, 400, 0.4); break; }
      case "ivpause": S.iv.pausedAt = now(); break;
      case "ivreset": S.iv.start = 0; S.iv.pausedAt = 0; lastPhase = ""; break;
    }
    save(); render(); paintTab();
  }
  // open({ n: 5, unit: "minute" }) = set and start a countdown (voice: "Hey Hub, 5 minute timer"); open({ tab: "watch" }) = stopwatch tab
  // open({ n: 45, unit: "s", ready: true }) = load a countdown, wait for Start; open({ iv: [45, 120, 5] }) = load intervals, wait for Start
  function open(p) {
    if (p && p.iv) { const [w, r, n] = p.iv; S.tab = "iv"; Object.assign(S.iv, { work: w, rest: r, rounds: n, start: 0, pausedAt: 0 }); lastPhase = ""; save(); }
    else if (p && p.n > 0) { const ms = p.n * (/^s/.test(p.unit || "") ? 1000 : 60000); S.tab = "timer"; S.t = { len: ms, left: ms, end: p.ready ? 0 : now() + ms }; save(); }
    else if (p && p.tab) { S.tab = p.tab; save(); }
    ensure(); $("tm").hidden = false; document.body.classList.add("tm-open"); render();
  }
  function hide() { if (!$("tm")) return; $("tm").hidden = true; document.body.classList.remove("tm-open"); alarmOn = false; paintTab(); }

  window.HubTimer = { open, hide, running, isOpen: () => !!($("tm") && !$("tm").hidden) };
  const boot = () => { ensure(); paintTab(); setInterval(tick, 100); if (new URLSearchParams(location.search).get("app") === "timer") open(); };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", boot); else boot();
})();
