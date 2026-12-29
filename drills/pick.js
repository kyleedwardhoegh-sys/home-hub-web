// Drills (2026-12-29, Kyle): pick a kid -> pick a skill -> tap a set when it's done.
// Credit uses the same path as the Training app: HubData.post toggleSet -> set_log, which the Stars app turns into
// stars, so points, streaks and the Sheet's Set Log all follow. Dad's video-checking page is dad.html.
//
// Rules worth knowing
// - Which workout a set counts for: the current one if the drill is in the kid's plan for it, else the workout it IS
//   planned in, so a must-do checked here is also checked in Training. Drills in no plan use the current workout.
// - "Own Plan Only" in the Sheet (an injury plan) = only drills in that kid's plan can be checked off here.
// - Knee PT has its own page and its own stars, so it's a link here (never two credits for one set).
// - Screens live in the address (#Nash/defense/DF1), so the Back button always works.
(function () {
  const KIDS = ["Nellie", "Nash"], TRACKS = ["Morning", "After School", "Night"];
  const P = new URLSearchParams(location.search), KIOSK = P.has("kiosk");
  if (KIOSK) document.documentElement.classList.add("kiosk");
  const $ = (s, el) => (el || document).querySelector(s);
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const GROUPS = [
    ["shooting", "🎯", "Shooting", ["Dunn Shooting", "Love Shooting", "Love Course", "Shooting Feel", "Garage / No Hoop", "Tests"]],
    ["dribbling", "🏀", "Dribbling", ["Dribbling", "Two Ball", "Line Drills", "Wall Drills", "Touch & Feel"]],
    ["finishing", "🪜", "Finishing", ["Finishing Drills"]],
    ["rebounding", "💥", "Rebounding", ["Rebounding"]],
    ["defense", "🛡️", "Defense", ["Defense"]],
    ["stealing", "🖐️", "Stealing", ["Stealing"]],
    ["speed", "⚡", "Speed & power", ["Agility & Quickness", "Explosive", "Lifting"]],
    ["more", "🧠", "More", []], // anything not listed above
  ].map(([id, icon, name, cats]) => ({ id, icon, name, cats }));
  const groupOf = (cat) => (GROUPS.find((g) => g.cats.includes(cat)) || GROUPS[GROUPS.length - 1]).id;
  const WHO = { solo: "👤 On your own", partner: "👥 With a partner", group: "👥 4 players" };

  const S = { kid: null, group: null, drill: null, hub: {}, lib: null, sub: {}, q: "", now: null, lastTap: 0, lastTouch: Date.now(), rate: 1, drills: [], locked: {} };
  const ymd = (d = new Date()) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
  const trackNow = () => { const h = new Date().getHours(); return h < 12 ? "Morning" : h < 18 ? "After School" : "Night"; };
  const ytId = (u) => { const m = String(u || "").match(/(?:youtu\.be\/|shorts\/|[?&]v=|embed\/)([\w-]{6,})/); return m ? m[1] : null; };
  const H = () => S.hub[S.kid];
  const stars = (it) => Math.round(it.pts * S.rate * 10) / 10;

  // ---------- data ----------
  function build() {
    const h = H(), by = {};
    S.drills = []; S.locked = {};
    if (!h || h.error) return;
    Object.entries(h.tracks).forEach(([t, tr]) => {
      const put = (it, must) => { const d = by[it.id] || (by[it.id] = { id: String(it.id), it, tracks: {} }); d.tracks[t] = { it, must }; };
      tr.options.forEach((g) => g.items.forEach((it) => put(it, false)));
      tr.must.forEach((it) => put(it, true));
    });
    (S.lib || []).forEach((it) => {
      if (by[it.id]) { by[it.id].who = it.who; return; }
      // not offered: turned off, needs a calendar event, the course template, course weeks not reached yet
      if (it.active === false || it.calendarMatch || it.id === "L10" || it.week || it.category === "PT (Knee)") return;
      if (h.player.ownOnly) { const g = groupOf(it.category); S.locked[g] = (S.locked[g] || 0) + 1; return; }
      by[it.id] = { id: String(it.id), it, tracks: {}, who: it.who };
    });
    S.drills = Object.values(by).filter((d) => d.it.category !== "PT (Knee)");
  }
  const loading = {};
  function loadKid(kid) {
    if (loading[kid]) return loading[kid];
    const started = Date.now();
    loading[kid] = (async () => {
      const [h, plans] = await Promise.all([HubData.getHub(kid, ymd()).catch(() => null), S.lib ? null : HubData.getPlans().catch(() => null)]);
      if (plans && plans.library) S.lib = plans.library;
      if (h && !h.error) { if (S.lastTap < started || !S.hub[kid] || S.hub[kid].date !== h.date) S.hub[kid] = h; } // a tap during a slow load wins
      else if (!S.hub[kid]) S.hub[kid] = { error: true };
      loading[kid] = null;
      if (S.kid === kid) { build(); if ($("#sheet").hidden) keep(render); else paint(); }
    })();
    return loading[kid];
  }

  // ---------- sets ----------
  const doneIn = (d, t) => { const p = `${t}|${d.id}|`; return Object.keys(H().done).filter((k) => k.startsWith(p)).length; };
  function trackOf(d) {
    if (d.tracks[S.now]) return S.now;
    return TRACKS.find((t) => d.tracks[t]) || TRACKS.find((t) => doneIn(d, t)) || S.now;
  }
  const itemOf = (d) => (d.tracks[trackOf(d)] || d).it;
  const isMust = (d) => !!(d.tracks[S.now] && d.tracks[S.now].must);
  const setsDone = (d) => Math.min(itemOf(d).sets, doneIn(d, trackOf(d)));
  const anyDone = (d) => TRACKS.some((t) => doneIn(d, t));
  const byId = (id) => S.drills.find((d) => d.id === String(id));

  async function tapSet(d, s, btn) {
    if (H().date !== ymd()) { toast("New day! Refreshing…"); S.now = trackNow(); await loadKid(S.kid); return; }
    const h = H(), kid = h.player.name, t = trackOf(d), it = itemOf(d), key = `${t}|${d.id}|${s}`, on = !h.done[key];
    const set = (v) => { if (v) h.done[key] = true; else delete h.done[key]; };
    set(on); S.lastTap = Date.now(); paint();
    if (on) { pop(btn, stars(it)); toast(setsDone(d) === it.sets ? `${it.name}: all done, ${kid}! 💪` : `+${stars(it)} ⭐ for ${kid}`); }
    else toast("Taken back");
    const r = await HubData.post({ action: "toggleSet", date: h.date, player: kid, track: t, activity: d.id, set: s, done: on, pts: it.pts });
    if (r && r.queued) toast("Saved on this screen. It will upload by itself");
    else if (!r || r.error) { set(!on); paint(); toast("That didn't save. Tap it again"); } // never leave a check that earned no credit
  }
  const resT = {};
  function bump(d, by) {
    const h = H(), t = trackOf(d), it = itemOf(d), k = `${t}|${d.id}`, kid = h.player.name;
    h.results[k] = Math.max(0, Math.min(it.resultOf || 999, (h.results[k] ?? 0) + by));
    S.lastTap = Date.now(); paint();
    clearTimeout(resT[kid + k]);
    resT[kid + k] = setTimeout(() => HubData.post({ action: "setResult", date: h.date, player: kid, track: t, activity: d.id, result: h.results[k] }), 700);
  }

  // ---------- pieces ----------
  function setsHtml(d) {
    const t = trackOf(d), it = itemOf(d), h = H(), named = it.labels && it.labels.length;
    const btns = Array.from({ length: it.sets }, (_, i) => {
      const s = i + 1, on = !!h.done[`${t}|${d.id}|${s}`], lab = (it.labels && it.labels[i]) || (it.sets === 1 ? "Done" : "");
      return `<button class="set${on ? " on" : ""}${lab ? " wide" : ""}" type="button" data-set="${s}" data-id="${esc(d.id)}" aria-pressed="${on}" aria-label="${esc(it.name)}, ${esc(lab || "set " + s)}"><b>${on ? "✓" : lab ? "" : s}</b>${lab ? `<span>${esc(lab)}</span>` : ""}</button>`;
    }).join("");
    const earlier = TRACKS.filter((x) => x !== t).reduce((n, x) => n + doneIn(d, x), 0), r = h.results[`${t}|${d.id}`];
    return `<div class="setrow">${it.sets > 1 && !named ? "<em>Sets</em>" : ""}${btns}</div>
      ${it.result ? `<div class="res"><span>${esc(it.result)}${it.resultOf ? ` of ${it.resultOf}` : ""}</span><button type="button" data-res="-1" data-id="${esc(d.id)}" aria-label="One less">−</button><output>${r ?? "–"}</output><button type="button" data-res="1" data-id="${esc(d.id)}" aria-label="One more">+</button></div>` : ""}
      ${earlier ? `<p class="earlier">✓ ${earlier} set${earlier > 1 ? "s" : ""} done in another workout today</p>` : ""}`;
  }
  function metaHtml(d) {
    const it = itemOf(d);
    const per = /^reps$/i.test(it.perSet || "") ? "" : it.perSet; // many Sheet rows just say "reps"
    return `${per ? `<span>${it.sets > 1 ? `${it.sets} × ` : ""}${esc(per)}</span>` : it.sets > 1 ? `<span>${it.sets} sets</span>` : ""}<span>${stars(it)} ⭐${it.sets > 1 ? " a set" : ""}</span>${d.who ? `<span>${WHO[d.who] || ""}</span>` : ""}`;
  }
  function rowHtml(d) {
    const it = itemOf(d), v = ytId(it.video), full = setsDone(d) === it.sets;
    return `<article class="row${full ? " full" : ""}" data-row="${esc(d.id)}">
      <button class="open" type="button" data-open="${esc(d.id)}" aria-label="${esc(it.name)}: ${it.video ? "video and details" : "details"}">
        <span class="th">${v ? `<img loading="lazy" src="https://i.ytimg.com/vi/${esc(v)}/mqdefault.jpg" alt=""><i>▶</i>` : `<u>${GROUPS.find((g) => g.id === groupOf(it.category)).icon}</u>`}</span>
        <span class="tx">${isMust(d) ? "<mark>Must-do</mark>" : ""}<strong>${esc(it.name)}</strong><small>${metaHtml(d)}</small></span>
      </button>
      <div class="sets" data-sets="${esc(d.id)}">${setsHtml(d)}</div></article>`;
  }
  const inGroup = (g) => S.drills.filter((d) => groupOf(d.it.category) === g);
  const mustLeft = () => S.drills.filter((d) => isMust(d) && setsDone(d) < itemOf(d).sets).length;
  const subLine = () => { const n = Object.keys(H().done).length; return `${n} set${n === 1 ? "" : "s"} done today`; };

  // ---------- screens ----------
  const head = (back, title, sub) => `<header class="ph">${back ? `<button class="bk" type="button" data-nav="1" aria-label="All skills">‹</button>` : ""}
      <div class="tt"><h1>${title}</h1><p id="sub">${sub}</p></div>
      <div class="who" role="group" aria-label="Whose drills">${KIDS.map((k) => `<button type="button" data-kid="${k}" aria-pressed="${k === S.kid}">${k}</button>`).join("")}</div></header>`;
  function render() {
    document.documentElement.dataset.theme = S.kid === "Nash" ? "nash" : "nellie";
    const app = $("#app"), h = S.kid && H();
    if (!S.kid) {
      app.innerHTML = `<section class="hello"><h1>Who's training?</h1><div>${KIDS.map((k) => `<button type="button" class="big ${k}" data-kid="${k}"><i>${k.slice(0, 2)}</i>${k}</button>`).join("")}</div>
        <a class="dad" href="dad.html${KIOSK ? "?kiosk=1" : ""}">Dad: check the videos</a></section>`;
      return;
    }
    if (!h || h.error) {
      app.innerHTML = head(false, `${S.kid}'s drills`, "") + (h ? `<p class="wait">Couldn't load the drills.<br><button type="button" class="again" data-act="retry">Try again</button></p>` : `<p class="wait">Loading the drills…</p>`);
      return;
    }
    if (!S.group) { home(); return; }
    if (S.group === "today") {
      const l = S.drills.filter((d) => isMust(d) || anyDone(d)).sort((a, b) => isMust(b) - isMust(a));
      app.innerHTML = head(true, "Today", subLine()) + (l.length ? `<div class="rows">${l.map(rowHtml).join("")}</div>` : `<p class="wait">Nothing yet. Pick a skill and tap a set when you finish it.</p>`);
      return;
    }
    const g = GROUPS.find((x) => x.id === S.group), all = inGroup(g.id), rank = (c) => (g.cats.includes(c) ? g.cats.indexOf(c) : 99);
    const cats = [...new Set(all.map((d) => d.it.category))].sort((a, b) => rank(a) - rank(b));
    const cur = cats.includes(S.sub[g.id]) ? S.sub[g.id] : "", inPlan = (d) => Object.keys(d.tracks).length > 0;
    const sort = (a, b) => isMust(b) - isMust(a) || inPlan(b) - inPlan(a) || !!ytId(b.it.video) - !!ytId(a.it.video) || String(a.it.name).localeCompare(b.it.name);
    app.innerHTML = head(true, `${g.icon} ${g.name}`, subLine())
      + (cats.length > 1 ? `<nav class="subs" aria-label="Kinds of drill"><button type="button" data-sub="" aria-pressed="${!cur}">All ${all.length}</button>${cats.map((c) => `<button type="button" data-sub="${esc(c)}" aria-pressed="${c === cur}">${esc(c)}</button>`).join("")}</nav>` : "")
      + cats.filter((c) => !cur || c === cur).map((c) => `${cats.length > 1 && !cur ? `<h2>${esc(c)}</h2>` : ""}<div class="rows">${all.filter((d) => d.it.category === c).sort(sort).map(rowHtml).join("")}</div>`).join("")
      + (g.id === "more" && S.kid === "Nellie" ? `<a class="knee" href="../knee/${KIOSK ? "?kiosk=1" : ""}">🦵 Knee PT has its own page. <b>Open it ›</b></a>` : "")
      + (S.locked[g.id] ? `<p class="lock">🔒 ${S.locked[g.id]} more ${S.locked[g.id] === 1 ? "drill opens" : "drills open"} when you're back on the full plan. Ask Dad.</p>` : "");
  }
  function results() {
    const w = S.q.toLowerCase().split(/\s+/).filter(Boolean);
    const l = S.drills.filter((d) => { const t = [d.it.name, d.it.category, d.it.source, d.it.cue].join(" ").toLowerCase(); return w.every((x) => t.includes(x)); });
    return l.length ? `<div class="rows">${l.slice(0, 40).map(rowHtml).join("")}</div>` : `<p class="wait">No drills match that.</p>`;
  }
  function tiles() {
    const left = mustLeft();
    return `<button type="button" class="today" data-go="today"><span>✅</span><b>Today</b><small>${left ? `${left} must-do${left > 1 ? "s" : ""} left` : "Must-dos done!"}</small></button>
      <div class="tiles">${GROUPS.map((g) => { const n = inGroup(g.id).length;
        return `<button type="button" class="tile${n ? "" : " off"}" data-go="${g.id}"><span>${g.icon}</span><b>${g.name}</b><small>${n ? `${n} drill${n > 1 ? "s" : ""}` : S.locked[g.id] ? "🔒 Full plan only" : g.id === "more" ? "Knee PT" : "None yet"}</small></button>`; }).join("")}</div>`;
  }
  function home() {
    $("#app").innerHTML = head(false, `${S.kid}'s drills`, subLine()) + `<div id="body">${S.q ? results() : tiles()}</div>
      <input id="q" type="search" placeholder="Search drills" aria-label="Search drills" autocomplete="off" value="${esc(S.q)}">`;
  }
  // after a tap: refresh only the buttons, so nothing jumps and a playing video keeps playing
  function paint() {
    if (!H() || H().error) return;
    document.querySelectorAll("[data-sets]").forEach((el) => {
      const d = byId(el.dataset.sets), x = d && setsHtml(d);
      if (!d || el._h === x) return;
      const f = document.activeElement, at = el.contains(f) && f.dataset.set;
      el.innerHTML = x; el._h = x;
      if (at) { const b = $(`[data-set="${at}"]`, el); if (b) b.focus({ preventScroll: true }); }
    });
    document.querySelectorAll("[data-row]").forEach((el) => { const d = byId(el.dataset.row); if (d) el.classList.toggle("full", setsDone(d) === itemOf(d).sets); });
    const s = $("#sub"); if (s) s.textContent = subLine();
  }
  function keep(fn) { if (document.activeElement && document.activeElement.id === "q") return; const y = scrollY; fn(); scrollTo(0, y); }

  function openSheet(d) {
    const it = itemOf(d), v = ytId(it.video), t = (String(it.video).match(/[?&](?:amp;)?t=(\d+)/) || [])[1], el = $("#sheet");
    el.innerHTML = `<div class="card" role="dialog" aria-modal="true" aria-label="${esc(it.name)}">
      ${v ? `<div class="vid"><iframe src="https://www.youtube-nocookie.com/embed/${esc(v)}?autoplay=1&rel=0&playsinline=1${t ? `&start=${t}` : ""}" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen title="${esc(it.name)}"></iframe></div>` : ""}
      <div class="in"><h2>${esc(it.name)}</h2><p class="meta">${metaHtml(d)}</p>
      ${it.cue ? `<p class="cue">${esc(it.cue)}</p>` : ""}
      ${it.video && !v ? `<a class="ext" href="${esc(it.video)}" target="_blank" rel="noopener">▶ Open the video</a>` : ""}
      <p class="ask">Tap each set when ${esc(S.kid)} finishes it</p>
      <div class="sets" data-sets="${esc(d.id)}">${setsHtml(d)}</div>
      <button type="button" class="close" data-act="close">Close</button></div></div>`;
    el.hidden = false; document.body.style.overflow = "hidden";
  }
  function closeSheet() { const el = $("#sheet"); el.hidden = true; el.innerHTML = ""; document.body.style.overflow = ""; }

  // ---------- address = screen (#Nash/defense/DF1) ----------
  const hash = (...a) => "#" + a.filter(Boolean).map(encodeURIComponent).join("/");
  // history.state.n = how many screens deep we are. 0 = opened from a link, so there's nothing of ours behind it.
  const go = (h) => { history.pushState({ n: ((history.state && history.state.n) || 0) + 1 }, "", h); route(); };
  const swap = (h) => { history.replaceState(history.state, "", h); route(); };
  const up = (h) => { if (history.state && history.state.n) history.back(); else swap(h); };
  const closeDrill = () => up(hash(S.kid, S.group));
  function route() {
    const [kid, group, drill] = location.hash.slice(1).split("/").map(decodeURIComponent);
    const was = `${S.kid}/${S.group}`;
    if (kid !== S.kid) { S.now = trackNow(); S.q = ""; }
    S.kid = KIDS.includes(kid) ? kid : null;
    S.group = group === "today" || GROUPS.some((g) => g.id === group) ? group : null; // "home" = opened from search
    S.drill = drill || null;
    if (S.group) S.q = "";
    if (S.kid) {
      try { if (!KIOSK) localStorage.setItem("drills.kid", S.kid); } catch (e) {}
      build();
      if (!H() || H().error || H().date !== ymd()) loadKid(S.kid).then(() => { const d = S.drill && byId(S.drill); if (d && $("#sheet").hidden) openSheet(d); });
    }
    const moved = `${S.kid}/${S.group}` !== was, d = S.drill && byId(S.drill);
    closeSheet();
    if (moved) { render(); scrollTo(0, 0); } else if (!d) keep(render);
    if (d) openSheet(d);
  }
  addEventListener("popstate", route);

  // ---------- taps ----------
  function pop(btn, n) {
    if (!btn || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const r = btn.getBoundingClientRect(), f = document.createElement("div");
    f.className = "pop"; f.textContent = `+${n} ⭐`; f.style.left = r.left + r.width / 2 + "px"; f.style.top = r.top + "px";
    document.body.appendChild(f); setTimeout(() => f.remove(), 900);
  }
  let tT = null;
  function toast(m) { const t = $("#toast"); t.textContent = m; t.hidden = false; clearTimeout(tT); tT = setTimeout(() => { t.hidden = true; }, 2200); }
  document.addEventListener("click", (e) => {
    if (e.target.id === "sheet") return closeDrill();
    const b = e.target.closest("#app button, #sheet button"); if (!b) return;
    const d = b.dataset;
    if (Date.now() - Math.max(S.lastTouch, S.lastTap) > 30 * 60000) { S.now = trackNow(); paint(); } // same workout until a long break, so noon doesn't clear a half-done drill
    S.lastTouch = Date.now();
    if (d.kid) { return S.kid ? swap(hash(d.kid, S.group)) : go(hash(d.kid)); }
    if (d.go) return go(hash(S.kid, d.go));
    if (d.nav) return up(hash(S.kid));
    if (d.sub !== undefined) { S.sub[S.group] = d.sub; render(); scrollTo(0, 0); return; }
    if (d.open) return go(hash(S.kid, S.group || "home", d.open));
    if (d.set) { const x = byId(d.id); if (x) tapSet(x, +d.set, b); return; }
    if (d.res) { const x = byId(d.id); if (x) bump(x, +d.res); return; }
    if (d.act === "close") return closeDrill();
    if (d.act === "retry") { delete S.hub[S.kid]; render(); loadKid(S.kid); }
  });
  document.addEventListener("input", (e) => {
    if (e.target.id !== "q") return;
    S.lastTouch = Date.now(); S.q = e.target.value.trim();
    $("#body").innerHTML = S.q ? results() : tiles();
  });
  addEventListener("keydown", (e) => { if (e.key === "Escape" && !$("#sheet").hidden) closeDrill(); });

  // ---------- keep fresh ----------
  setInterval(() => {
    const quiet = Date.now() - Math.max(S.lastTouch, S.lastTap);
    // Kitchen screen: back to "Who's training?" after 5 quiet minutes, so the next kid's sets don't go to the last kid.
    if (KIOSK && S.kid && quiet > 5 * 60000 && $("#sheet").hidden) { history.replaceState(null, "", location.pathname + location.search); route(); return; }
    if (S.kid && quiet > 20000 && !document.hidden) loadKid(S.kid);
  }, 60000);
  HubData.rows("kid_setup", "id=eq.meta:rules&select=data").then((r) => {
    const v = r && r[0] && r[0].data && Number(r[0].data.trainPerSet);
    if (v > 0 && v !== S.rate) { S.rate = v; if ($("#sheet").hidden) keep(render); }
  });

  let first = P.get("kid");
  if (!first && !KIOSK) { try { first = localStorage.getItem("drills.kid"); } catch (e) {} }
  if (!location.hash && KIDS.includes(first)) history.replaceState(null, "", location.pathname + location.search + hash(first));
  render(); route();
})();
