// Training Hub data layer (2026-10-14). Shared by the Training Hub (app.js) and the
// kitchen dashboard (home-hub-dashboard loads this file from the Training Hub's URL).
//
// Fast path: the Supabase database. The Google Sheet stays the place Dad edits drills,
// plans and prizes; its Apps Script publishes a computer-friendly copy of the plan into
// Supabase within about a minute of an edit, and copies check-offs back into the Sheet's
// "Set Log" tab every 5 minutes. One call (~0.2 s) returns everything a kid's screen needs.
//
// Slow path (automatic): if Supabase isn't set up yet, the plan hasn't been published, or
// it can't be reached, everything goes to the Sheet's Apps Script exactly like before.
// Check-offs that can't be saved right away wait in this device's outbox and retry.
(function () {
  const APPS_SCRIPT = "https://script.google.com/macros/s/AKfycbyyOY00079KTcqhRtuoE_W_OhRTZGlsHgfSTgryrTl3ZzsVFHwiA54bJ55hu7qChYyxGQ/exec";
  // Public "publishable" key: safe to ship. The database only lets it read the plan and
  // add or change check-offs, ratings and bomb/thermometer, never delete (supabase/setup.sql).
  const SB_URL = "https://xfnxjkstiwnrshprnzsz.supabase.co";
  const SB_KEY = "sb_publishable_cFFIRMpngL0aFzQ7SHe2eg_lpK7k9Jg";
  const SB_ON = !!(SB_URL && SB_KEY);

  const LIVE_KEY = "training.dbLive", OUT_KEY = "training.outbox";
  const ls = {
    get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} },
  };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

  // fetch with a timeout; null on network failure
  async function timed(url, opts, ms) {
    const ctl = new AbortController(), t = setTimeout(() => ctl.abort(), ms);
    try {
      const r = await fetch(url, { cache: "no-store", ...opts, signal: ctl.signal });
      return { ok: r.ok, status: r.status, text: await r.text() };
    } catch (e) { return null; } finally { clearTimeout(t); }
  }
  const parse = (r) => { if (!r || !r.ok) return { error: "network" }; try { return r.text ? JSON.parse(r.text) : {}; } catch (e) { return { error: "network" }; } };

  // ---------- Apps Script (the Sheet) ----------
  async function sheetGet(action, params) {
    const url = new URL(APPS_SCRIPT);
    url.searchParams.set("action", action);
    Object.entries(params || {}).forEach(([k, v]) => url.searchParams.set(k, v));
    url.searchParams.set("_t", Date.now());
    return parse(await timed(url.toString(), {}, 25000));
  }
  async function sheetPost(body) {
    // text/plain keeps this a CORS "simple request" (HANDOFF gotcha #2).
    return parse(await timed(APPS_SCRIPT, { method: "POST", headers: { "Content-Type": "text/plain;charset=utf-8" }, body: JSON.stringify(body) }, 25000));
  }

  // ---------- Supabase ----------
  function sbHeaders(extra) {
    const h = { apikey: SB_KEY, "Content-Type": "application/json", ...extra };
    if (/^eyJ/.test(SB_KEY)) h.Authorization = "Bearer " + SB_KEY; // older-style keys also want this
    return h;
  }
  const sbLive = () => SB_ON && ls.get(LIVE_KEY) === true;

  // ---------- dates (same rules as the Apps Script) ----------
  const addDays = (ymd, n) => { const p = ymd.split("-"); const d = new Date(Date.UTC(+p[0], +p[1] - 1, +p[2])); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
  const weekStart = (ymd) => { const p = ymd.split("-"); const dow = (new Date(Date.UTC(+p[0], +p[1] - 1, +p[2])).getUTCDay() + 6) % 7; return addDays(ymd, -dow); };

  // ---------- outbox: saves wait here until the database has them ----------
  let outbox = ls.get(OUT_KEY) || []; // [{table, row, body}] one entry per row id, latest wins
  const saveOutbox = () => ls.set(OUT_KEY, outbox);
  const rowId = (e) => e.table + "|" + (e.row.id || e.row.player);
  function queue(entry) {
    outbox = outbox.filter((e) => rowId(e) !== rowId(entry));
    outbox.push(entry);
    saveOutbox();
  }
  const ptsCache = {}; // activity id -> points per set, from the last plan loaded
  function toRow(b) {
    if (b.action === "toggleSet") {
      const pts = Number(b.pts) || ptsCache[b.activity] || 1;
      return { table: "set_log", row: { id: [b.date, b.player, b.track, b.activity, b.set].join("|"), day: b.date, player: b.player, track: b.track, activity: String(b.activity), set_no: Number(b.set), points: pts, result: null, done: b.done === true } };
    }
    if (b.action === "setResult") {
      const v = b.result === null || b.result === "" || b.result === undefined ? null : Number(b.result);
      return { table: "set_log", row: { id: [b.date, b.player, b.track, b.activity, 0].join("|"), day: b.date, player: b.player, track: b.track, activity: String(b.activity), set_no: 0, points: 0, result: v, done: v !== null } };
    }
    if (b.action === "setFeedback") {
      return { table: "feedback", row: { id: b.player + "|" + b.activity, player: b.player, activity: String(b.activity), activity_name: b.activityName || null, track: b.track || null, minutes: Number(b.minutes), difficulty: Math.round(Number(b.difficulty)), day: b.date || null } };
    }
    if (b.action === "setVisual") return { table: "player_settings", row: { player: b.player, visual: b.visual } };
    return null;
  }
  let flushing = null;
  function flush() {
    if (!flushing) flushing = (async () => {
      while (outbox.length) {
        const batch = outbox.slice(), byTable = {};
        batch.forEach((e) => (byTable[e.table] = byTable[e.table] || []).push(e));
        for (const table of Object.keys(byTable)) {
          const entries = byTable[table];
          const r = await timed(`${SB_URL}/rest/v1/${table}`, { method: "POST", headers: sbHeaders({ Prefer: "resolution=merge-duplicates,return=minimal" }), body: JSON.stringify(entries.map((e) => e.row)) }, 12000);
          if (!r || !r.ok) return false;
          // Drop what was sent, unless it changed again while sending.
          outbox = outbox.filter((e) => !entries.includes(e));
          saveOutbox();
        }
      }
      return true;
    })().finally(() => { flushing = null; });
    return flushing;
  }
  if (SB_ON) setInterval(() => { if (outbox.length) flush(); }, 20000);

  // Save one change. Resolves { ok: true } when saved, { ok: true, queued: true } when it
  // is waiting in this device's outbox (it will save by itself), or { error } on a real failure.
  async function post(body) {
    if (!sbLive()) return sheetPost(body);
    const entry = toRow(body);
    if (!entry) return sheetPost(body);
    entry.body = body;
    queue(entry);
    for (const wait of [0, 1500]) {
      if (wait) await sleep(wait);
      if (await flush()) return { ok: true };
    }
    // Database unreachable: try the Sheet instead (it forwards to the database too).
    const r = await sheetPost(body);
    if (r && r.ok) { outbox = outbox.filter((e) => e !== entry); saveOutbox(); return { ok: true }; }
    return { ok: true, queued: true };
  }

  // ---------- built here from the Sheet's raw copy (2026-12-09) ----------
  // Kyle: no more Apps Script edits. The script (apps-script/pipe.gs) now only copies raw data:
  // 'raw:sheet' (every tab), 'raw:cal' (every event on the calendars in the Sheet's Pipe tab) and
  // 'raw:extra' (other spreadsheets in the Pipe tab, e.g. the Hill Run Log). Everything below
  // rebuilds the docs the screens use, with the same rules the Apps Script had, so changing a rule
  // is a website change. If the raw copies aren't there, the old script-built docs are used.
  const TRACKS = ["Morning", "After School", "Night"];
  const list = (s) => String(s ?? "").split(",").map((x) => x.trim()).filter(Boolean);
  const truthy = (v) => !(v === false || String(v).toUpperCase() === "FALSE");
  const ymdOf = (v) => String(v ?? "").slice(0, 10);
  const item = (a) => ({
    id: String(a["ID"]), name: a["Name"], category: a["Category"], source: a["Source"] || "",
    sets: Math.max(1, parseInt(a["Sets"], 10) || 1), perSet: a["Per Set"] || "",
    labels: String(a["Set Labels"] ?? "").split("|").map((x) => x.trim()).filter(Boolean),
    pts: Number(a["Points Per Set"]) || 1, video: a["Video"] || "", cue: a["Cue"] || "",
    result: a["Result"] || "", resultOf: Number(a["Result Of"]) || null,
    ...(Number(a["Course Week"]) > 0 ? { week: Number(a["Course Week"]) } : {}),
  });

  // ---------- drills that live in the website, not the Sheet (Kyle 2026-12-29) ----------
  // Stealing and defense drills for the drill library (/drills/). They are in NO daily plan (except SP3, SP4, SP6): kids pick them there.
  // Cues come from each video's transcript or description; set and rep counts are Claude's starting numbers.
  // To change one, edit it here, or add an Activity Library row with the same ID in the Sheet: the Sheet's row wins.
  const LD = "YS2rbJVMCOQ", yt = (id, t) => `https://youtu.be/${id}${t ? "?t=" + t : ""}`;
  const EXTRA_DRILLS = [
    // id, name, category, sets, per set, who, video, source, cue
    ["ST1", "Drop and tap (quick hands)", "Stealing", 3, "10 taps, switch hands each set", "solo", yt("YOfz4xTT3Is", 93), "ATTACKBball", "Drop the ball hard and tap it before it hits the floor. If it hits the floor, it doesn't count."],
    ["ST2", "Silent-count steal: 1, 2, 3, go", "Stealing", 3, "5 steals, switch hands each set", "partner", yt(LD, 62), "Lockdown Defense", "Count the dribbles in your head. On 3, explode off your back foot and go through the ball low, between the hand and the floor."],
    ["ST3", "Silent-count steal on the move", "Stealing", 3, "5 steals", "partner", yt(LD, 155), "Lockdown Defense", "Keep an arm and a half of space while they bring it up. Be patient, then go on the third dribble."],
    ["ST4", "Wide steal on the crossover", "Stealing", 3, "8 crossovers", "partner", yt(LD, 210), "Lockdown Defense", "Hands wide and level. Beat the ball to the other hand and knock it behind them. Warm up with low-fives."],
    ["ST5", "Layup swipe steal", "Stealing", 3, "6 gathers", "partner", yt(LD, 444), "Lockdown Defense", "Stay in front. When they gather, swipe the outside edge of the ball. If you miss, wall up."],
    ["ST6", "Poke steal", "Stealing", 3, "5 pokes each hand", "partner", yt("pKGg7PjQOJA"), "Coach Frikki", "Look for it on hesitations and in-and-outs. It's easier when the dribbler faces the sideline."],
    ["ST7", "Passing-lane launch", "Stealing", 3, "6 launches", "solo", yt("87XA7Jp7tkw", 64), "Lockdown Defense", "Back foot turned out, hands down so the pass looks open. Then send your whole body through the lane, not just your arm."],
    ["ST8", "Deflection drill: 3 passers, 1 defender", "Stealing", 3, "45 sec in the middle", "group", yt("ki1eWYiNe0U", 9), "Breakthrough Basketball", "Start in your stance with your hands already up. Guess the next pass and get a finger on it."],
    ["DF1", "Defensive push steps", "Defense", 3, "5 trips across the lane and back", "solo", yt("sIxe6cBk0qY", 58), "One Up Basketball", "Push hard off the back leg. One hand digs at the ball, the other is ready for the shot. Don't drag your feet."],
    ["DF2", "Foot fire and quick turn", "Defense", 3, "30 sec", "partner", yt("s46bufWWJ6c", 61), "Breakthrough Basketball", "Partner points at a shoulder: quick turn 45 degrees and right back. Eyes and chest stay on the ball handler."],
    ["DF3", "Turn, sprint, cut them off", "Defense", 3, "6 turns", "partner", yt("s46bufWWJ6c", 131), "Breakthrough Basketball", "Beaten by a couple of steps? Turn and sprint to where they're going to be, not where they are."],
    ["DF4", "Closeout and backpedal", "Defense", 3, "5 closeouts", "solo", yt("sIxe6cBk0qY", 142), "One Up Basketball", "Sprint, then quick choppy steps for the last 2 or 3 feet. Get there under control with a hand ready."],
    ["DF5", "Vegas closeouts (full court)", "Defense", 2, "1 trip down and back", "solo", yt("Bg1ZlDzvF3g", 20), "Coach Ashworth", "Close out, slide, sprint to the next line. Finish by backpedaling and calling out \"basket!\""],
    ["DF6", "Slide, run, slide", "Defense", 3, "4 trips", "solo", yt("-VIyqmT1T-Y", 154), "THINCPRO Basketball", "Slide, break into a run to catch up, then drop right back into your slide."],
    ["DF7", "Guard the yard", "Defense", 4, "5 sec, then switch", "partner", yt("C9uoT8NnZos"), "Billy Clapper", "Guard 3 feet to your left and 3 feet to your right. Keep the ball in front of you for 5 seconds."],
    ["DF8", "Alley 1-on-1 (no hands)", "Defense", 3, "1 possession on defense", "partner", yt("4edh1Kuxarg", 36), "Championship Productions", "Keep your chest in front. Any hand touch is a foul. Play until you get the rebound or they score."],
    // Slow holds, NO jumping or hops (Kyle 2026-12-31): the only website drills that ARE in a plan, see SPRING below
    ["SP4", "Slow calf raises with a 3-second hold", "Explosive", 3, "8 slow reps", "solo", "", "Fascia research 12-31", "Rise onto your toes, hold 3 seconds at the top, lower slowly. Hold a wall for balance. Feet stay on the floor. Stop if your heel or knee hurts."],
    ["SP6", "Frog sit and sway", "Explosive", 3, "20 seconds", "solo", "", "Dad", "Squat down until your hips sit just below your knees. Stay low and sway slowly back and forth. No bouncing. Come up if your knee hurts."],
    ["SP3", "Slow squat with a 3-second hold", "Explosive", 3, "5 slow reps", "solo", "", "Fascia research 12-31", "Lower slowly until your thighs are level, hold 3 seconds, stand up slowly. Stop if your knee hurts."],
  ].map(([id, name, category, sets, perSet, who, video, source, cue]) => ({ id, name, category, source, sets, perSet, labels: [], pts: 1, video, cue, result: "", resultOf: null, who, tracks: TRACKS.slice(), active: true, calendarMatch: "" }));
  // Twice a week, not daily (tendons need days between): Monday and Thursday, After School must-dos for both kids.
  // To pause one kid (e.g. Nellie's knee), take the name out of `players`.
  const SPRING = { players: ["Nellie", "Nash"], days: [1, 4], track: "After School", ids: ["SP4", "SP6", "SP3"] };
  function applySpring(tracks, player, date) {
    const t = tracks[SPRING.track], p = date.split("-");
    if (!t || !SPRING.players.includes(player) || !SPRING.days.includes(new Date(Date.UTC(+p[0], +p[1] - 1, +p[2])).getUTCDay())) return;
    t.options.forEach((g) => { g.items = g.items.filter((x) => !SPRING.ids.includes(x.id)); });
    t.options = t.options.filter((g) => g.items.length);
    SPRING.ids.forEach((id) => { if (!t.must.some((x) => x.id === id)) t.must.push({ ...EXTRA_DRILLS.find((x) => x.id === id) }); });
  }

  // One list of optional drills for Morning, After School and Night (Kyle 2026-12-31): everything the drills site
  // (/drills/) offers that kid. Must-dos still belong to their own workout. The Sheet's per-workout Option rows now only
  // add to this shared list. "Own Plan Only" (injury plan): just the drills in that kid's own plan, from any workout.
  function shareOptions(tracks, library, ownOnly) {
    if (!library || !library.length) return;
    const lib = {}, pool = new Map(), all = Object.values(tracks);
    library.forEach((x) => { lib[x.id] = x; });
    const ok = (x) => { const l = lib[x.id]; return !!l && l.active !== false && !l.calendarMatch && x.id !== COURSE_TPL && x.category !== "PT (Knee)"; };
    all.forEach((t) => t.options.concat({ items: t.must }).forEach((g) => g.items.forEach((x) => { if (ok(x) && !pool.has(x.id)) pool.set(x.id, { ...x, who: lib[x.id].who }); })));
    if (!ownOnly) library.forEach((x) => { if (ok(x) && !x.week && !pool.has(x.id)) pool.set(x.id, x); });
    all.forEach((t) => {
      const bonus = t.options.filter((g) => g.category === "Bonus lesson"), by = {};
      pool.forEach((x) => { if (!t.must.some((m) => m.id === x.id)) (by[x.category] = by[x.category] || []).push({ ...x }); });
      t.options = bonus.concat(Object.keys(by).map((category) => ({ category, items: by[category] })));
    });
  }
  const withExtra = (lib) => (lib ? lib.concat(EXTRA_DRILLS.filter((x) => !lib.some((a) => String(a.id) === x.id))) : lib);

  const SHOOT_CATS = ["Love Course", "Love Shooting", "Dunn Shooting", "Shooting Feel"];
  function planFor(tabs, player) {
    const p = (tabs.Players || []).find((x) => x["Player"] === player && truthy(x["Active"]));
    if (!p) return null;
    const tracks = list(p["Tracks"]).filter((t) => TRACKS.includes(t));
    const ownOnly = p["Own Plan Only"] === true || String(p["Own Plan Only"]).toUpperCase() === "TRUE";
    const lib = (tabs["Activity Library"] || []).filter((a) => a["ID"] !== "" && a["ID"] != null && truthy(a["Active"]));
    const byId = {};
    lib.forEach((a) => { byId[String(a["ID"])] = a; });
    const out = {};
    tracks.forEach((t) => {
      const rows = (tabs["Track Plan"] || []).filter((r) => {
        const who = list(r["Player"]);
        return r["Track"] === t && truthy(r["Active"]) && ((!ownOnly && who.includes("All")) || who.includes(player));
      });
      // Shooting drills are options in every workout, not just their library track (Kyle 2026-12-14)
      SHOOT_CATS.forEach((c, i) => { if (!rows.some((r) => String(r["Activity"]).trim() === "Category: " + c)) rows.push({ Activity: "Category: " + c, Type: "Option", Order: 9 + i / 10 }); });
      rows.sort((a, b) => (Number(a["Order"]) || 0) - (Number(b["Order"]) || 0));
      const listed = {}, groups = [];
      let must = [];
      rows.forEach((r) => { const act = String(r["Activity"]).trim(); if (!act.startsWith("Category:") && byId[act]) listed[act] = true; });
      rows.forEach((r) => {
        const act = String(r["Activity"]).trim(), isMust = r["Type"] === "Must-do";
        let items;
        if (act.startsWith("Category:")) {
          const cat = act.slice(9).trim();
          items = lib.filter((a) => a["Category"] === cat && (SHOOT_CATS.includes(cat) || list(a["Tracks"]).includes(t)) && !listed[String(a["ID"])]);
        } else items = byId[act] ? [byId[act]] : [];
        items = items.map(item);
        const so = parseInt(r["Sets"], 10);
        if (!act.startsWith("Category:") && so > 0) items.forEach((it) => { it.sets = so; it.labels = it.labels.slice(0, so); });
        if (!items.length) return;
        if (isMust) must = must.concat(items);
        else items.forEach((it) => {
          let g = groups.find((x) => x.category === it.category);
          if (!g) { g = { category: it.category, items: [] }; groups.push(g); }
          if (!g.items.some((x) => x.id === it.id)) g.items.push(it);
        });
      });
      out[t] = { must, options: groups };
    });
    return { p, trackNames: tracks, tracks: out };
  }

  // calendar helpers (times shown in the script's time zone, like before)
  const fmt = (tz, o) => new Intl.DateTimeFormat("en-US", { timeZone: tz, ...o });
  const dayIn = (d, tz) => { const x = {}; fmt(tz, { year: "numeric", month: "2-digit", day: "2-digit" }).formatToParts(d).forEach((p) => { x[p.type] = p.value; }); return `${x.year}-${x.month}-${x.day}`; };
  const timeIn = (d, tz) => fmt(tz, { hour: "numeric", minute: "2-digit" }).format(d).replace(/[  ]/g, " ");
  const minIn = (d, tz) => { const x = {}; fmt(tz, { hour: "numeric", minute: "numeric", hourCycle: "h23" }).formatToParts(d).forEach((p) => { x[p.type] = p.value; }); return (+x.hour % 24) * 60 + +x.minute; };
  const cleanTitle = (t) => { t = String(t || "").trim(); const m = t.match(/^(\S+)\s+-\s+(.*)$/); if (m && m[2].indexOf(m[1]) === 0) t = m[2]; return t; };
  const plainNotes = (html) => {
    const t = String(html || "")
      .replace(/<br\s*\/?>/gi, "\n").replace(/<\/(p|div|li|h\d)>/gi, "\n").replace(/<li[^>]*>/gi, "• ")
      .replace(/<a [^>]*href="([^"]+)"[^>]*>([^<]*)<\/a>/gi, (m, href, txt) => (txt && txt !== href ? txt + " (" + href + ")" : href))
      .replace(/<[^>]+>/g, "")
      .replace(/&nbsp;/g, " ").replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">").replace(/&quot;/g, '"').replace(/&#39;/g, "'")
      .replace(/[ \t]+\n/g, "\n").replace(/\n{3,}/g, "\n\n").trim();
    return t.length > 1200 ? t.slice(0, 1200).trim() + "…" : t;
  };

  function normEvents(cal) {
    const tz = cal.tz || "America/Chicago";
    return (cal.events || []).map((e) => {
      const allDay = !!e.allDay;
      const s = allDay ? null : new Date(e.start), en = allDay ? null : new Date(e.end || e.start);
      const first = allDay ? ymdOf(e.start) : dayIn(s, tz);
      const last = allDay ? addDays(ymdOf(e.end || addDays(e.start, 1)), -1) : first;
      return {
        cal: e.cal, rawTitle: e.title || "", title: cleanTitle(e.title), allDay, first, last: last < first ? first : last,
        ms: allDay ? 0 : s.getTime(), time: allDay ? "" : timeIn(s, tz),
        startMin: allDay ? null : minIn(s, tz), durMin: allDay ? null : Math.max(15, Math.round((en - s) / 60000)),
        location: String(e.location || "").trim(), link: e.link || "", notes: e.notes || "", guests: e.guests || [],
      };
    });
  }

  function whoTagger(cal) {
    const family = [], byCal = {}, byEmail = {};
    (cal.cals || []).forEach((c) => {
      byCal[c.id] = c.who || [];
      (c.who || []).forEach((w) => { if (!family.includes(w)) family.push(w); });
      if ((c.who || []).length === 1 && /^[^@\s]+@(?!group\.|import\.)/.test(c.id)) byEmail[c.id.toLowerCase()] = c.who[0];
    });
    return { family, tag(e, w) {
      (byCal[e.cal] || []).forEach((n) => { w[n] = true; });
      e.guests.forEach((g) => { if (byEmail[g]) w[byEmail[g]] = true; });
      const words = e.title.toLowerCase().split(/[^a-z0-9]+/);
      family.forEach((n) => { if (words.includes(n.toLowerCase())) w[n] = true; });
    } };
  }

  // Kid's calendar strip for `date` (today + tomorrow), like v2Events.
  function kidEvents(evs, date) {
    const tom = addDays(date, 1), seen = {}, out = [];
    evs.forEach((e) => {
      if (!(e.first <= tom && e.last >= date)) return;
      const day = e.allDay ? (e.first < date ? date : e.first) : e.first;
      if (day > tom) return;
      const key = e.title + "|" + (e.allDay ? "all" + e.first : e.ms);
      if (seen[key]) return;
      seen[key] = true;
      out.push({ day: day === date ? "Today" : "Tomorrow", time: e.time, title: e.title, location: e.location, link: e.link,
        sort: (day === date ? 0 : 1) * 1e13 + (e.allDay ? 0 : e.ms % 1e13) });
    });
    return out.sort((a, b) => a.sort - b.sort).slice(0, 16).map(({ sort, ...e }) => e);
  }

  // MBT-style calendar credit, like v2CalendarTodos.
  function calendarTodos(tabs, p, events) {
    const rules = (tabs["Activity Library"] || []).filter((a) => a["ID"] !== "" && truthy(a["Active"]) && String(a["Calendar Match"] || "").trim());
    if (!rules.length || !events || !events.length) return [];
    const me = String(p["Player"]), mine = list(p["Tracks"]);
    const names = (tabs.Players || []).map((x) => String(x["Player"] || "")).filter(Boolean);
    const out = [];
    rules.forEach((a) => {
      const match = String(a["Calendar Match"]).trim().toLowerCase();
      const ev = events.find((e) => {
        const t = String(e.title || "").toLowerCase();
        if (e.day !== "Today" || !t.includes(match)) return false;
        const words = t.split(/[^a-z0-9]+/), named = names.filter((n) => words.includes(n.toLowerCase()));
        return !named.length || named.includes(me);
      });
      const track = list(a["Tracks"]).find((t) => mine.includes(t));
      if (!ev || !track) return;
      const it = item(a);
      it.perSet = "On the calendar" + (ev.time ? " at " + ev.time : " today");
      it.calendar = true;
      out.push({ track, item: it });
    });
    return out;
  }

  // Household events for one day with who-tags, like v3HomeEvents.
  function homeDay(evs, tagger, date) {
    const byKey = {}, arr = [];
    evs.forEach((e) => {
      if (!(e.first <= date && e.last >= date) || (!e.allDay && e.first !== date)) return;
      const key = e.title.toLowerCase() + "|" + (e.allDay ? "all" : e.ms);
      let x = byKey[key];
      if (!x) { x = byKey[key] = { title: e.title, time: e.time, location: e.location, link: "", sort: e.allDay ? 0 : e.ms, w: {} }; arr.push(x); }
      if (!x.link) x.link = e.link;
      tagger.tag(e, x.w);
    });
    return arr.sort((a, b) => a.sort - b.sort).slice(0, 30)
      .map((x) => ({ title: x.title, time: x.time, location: x.location, link: x.link, who: tagger.family.filter((n) => x.w[n]) }));
  }

  // 4-week family calendar from Monday, like v3HomeRange.
  function homeWeek(evs, tagger, monday) {
    const days = {}, byKey = {};
    for (let k = 0; k < 28; k++) days[addDays(monday, k)] = [];
    evs.forEach((e) => {
      const key = e.title.toLowerCase() + "|" + (e.allDay ? "all" + e.first : e.ms);
      let x = byKey[key];
      if (!x) x = byKey[key] = { ...e, w: {}, link: "", notes: "" };
      if (!x.link) x.link = e.link;
      if (!x.notes) x.notes = plainNotes(e.notes);
      tagger.tag(e, x.w);
    });
    Object.values(byKey).forEach((x) => {
      const who = tagger.family.filter((n) => x.w[n]);
      for (let d = x.first; d <= x.last; d = addDays(d, 1)) {
        if (!days[d]) continue;
        days[d].push({ title: x.title, allDay: x.allDay, location: x.location, link: x.link, who, notes: x.notes,
          firstDay: x.first, lastDay: x.last, time: x.time, startMin: x.startMin, durMin: x.durMin });
      }
    });
    Object.keys(days).forEach((d) => {
      days[d].sort((a, b) => (a.allDay ? -1 : a.startMin) - (b.allDay ? -1 : b.startMin));
      days[d] = days[d].slice(0, 30);
    });
    return { start: monday, days };
  }

  function buildDocs(raw) {
    const out = {};
    const sheet = raw["raw:sheet"], cal = raw["raw:cal"], extra = raw["raw:extra"];
    const now = new Date(), tz = (sheet && sheet.tz) || (cal && cal.tz) || "America/Chicago";
    const today = dayIn(now, tz), tomorrow = addDays(today, 1);
    if (sheet && sheet.tabs && sheet.tabs.Players && sheet.tabs["Activity Library"] && sheet.tabs["Track Plan"]) {
      const tabs = sheet.tabs, active = tabs.Players.filter((p) => truthy(p["Active"]) && p["Player"]);
      out.players = active.map((p) => ({ name: p["Player"], tracks: list(p["Tracks"]), visual: p["Visual"] || "Bomb", theme: p["Theme"] || "" }));
      out.library = tabs["Activity Library"].filter((a) => a["ID"] !== "" && a["ID"] != null).map((a) => ({
        ...item(a), tracks: list(a["Tracks"]), active: truthy(a["Active"]), calendarMatch: String(a["Calendar Match"] || "") }));
      active.forEach((p) => {
        const b = planFor(tabs, p["Player"]);
        if (!b) return;
        const prizes = (tabs.Prizes || []).filter((r) => r["Player"] === p["Player"] || r["Player"] === "All").map((r) => ({
          player: r["Player"], type: r["Type"], prize: r["Prize"], target: Number(r["Target Points"]) || 100, start: ymdOf(r["Start Date"]) }));
        out["plan:" + p["Player"]] = { player: { name: b.p["Player"], tracks: b.trackNames, visual: b.p["Visual"] || "Bomb", theme: b.p["Theme"] || "",
          ownOnly: String(b.p["Own Plan Only"]).toUpperCase() === "TRUE" }, tracks: b.tracks, prizes };
      });
      if (cal && cal.events) {
        const evs = normEvents(cal);
        active.forEach((p) => {
          const days = {}, todos = {};
          [today, tomorrow].forEach((d) => {
            days[d] = list(p["Calendars"]).length ? kidEvents(evs, d) : [];
            todos[d] = calendarTodos(tabs, p, days[d]);
          });
          out["events:" + p["Player"]] = { days, todos };
        });
      }
    }
    if (cal && cal.events) {
      const evs = normEvents(cal), tagger = whoTagger(cal);
      out["events:home"] = { days: { [today]: homeDay(evs, tagger, today), [tomorrow]: homeDay(evs, tagger, tomorrow) } };
      out["events:week"] = homeWeek(evs, tagger, weekStart(today));
    }
    const hill = extra && extra["Hill Run Log"];
    if (Array.isArray(hill)) {
      const h = {};
      hill.forEach((r) => {
        const player = String(r["Player"] ?? "").trim(), date = ymdOf(r["Date"]);
        if (!player || !/^\d{4}-\d{2}-\d{2}$/.test(date)) return;
        const t = r["Time (sec)"] === "" || r["Time (sec)"] == null ? 0 : Number(r["Time (sec)"]);
        (h[player] = h[player] || []).push({ date, rep: Number(r["Rep"]) || 0, time: t > 0 ? t : null });
      });
      out.hill_runs = h;
    }
    return out;
  }

  // Raw copies, fetched at most every 30 s and shared by every caller. {} when unavailable.
  let rawCache = { at: 0, docs: null, p: null };
  async function built() {
    if (!SB_ON) return {};
    if (rawCache.docs && Date.now() - rawCache.at < 30000) return rawCache.docs;
    if (!rawCache.p) {
      rawCache.p = (async () => {
        const d = parse(await timed(`${SB_URL}/rest/v1/site_data?id=like.raw:*&select=id,data`, { headers: sbHeaders() }, 10000));
        if (Array.isArray(d)) {
          const raw = {};
          d.forEach((x) => { raw[x.id] = x.data; });
          try { rawCache.docs = buildDocs(raw); } catch (e) { console.error("HubData build", e); rawCache.docs = {}; }
          rawCache.at = Date.now();
        }
        rawCache.p = null;
        return rawCache.docs || {};
      })();
    }
    return rawCache.p;
  }


  // ---------- Coach Dave Love's Total Shooter Transformation (2026-12-09) ----------
  // Kyle bought the course for the kids. The Sheet's L10 row ("Watch a Total Shooter Transformation
  // lesson") is the template: wherever the Track Plan puts it, it becomes that kid's next lesson
  // (id TST<n>, same stars as L10). The next lesson = the first one not watched before today, so a
  // lesson watched today stays on screen checked, and a bonus lesson appears under it. Library rows
  // with a "Course Week" number are the course's drills: this week's are must-dos, earlier weeks'
  // are options, later weeks' stay hidden until the kid gets there.
  const COURSE_URL = "https://www.coachdavelove.com/product/tst";
  const COURSE_WEEKS = [
    ["Week 0: Sharpen your axe", ["Start Here", "Welcome and Goals", "Positive and Negative Power", "The Most Important Part of Your Shot", "Taking Video of Your Shot", "Measure Your Hand", "What To Look For", "Determining Your Biggest Weakness", "Understanding Balance", "You'll Never Be Finished", "Understanding Block vs Variable Practice"]],
    ["Week 1: Movement coordination", ["Goals for the Week", "Isolating a Habit", "Micro-Skills of the Grip", "DRILL - Isolation Drill", "DRILL - ABC Shooting", "DRILL - Slow to Quick", "Funnelling the Ball on the Wrist Snap", "How Far Should I Be Doing These Drills From?", "Hold the Set Point", "How Do I Get Transfer To A Game?", "Take Video Often", "Take Your Guide Hand Off", "Stay Patient", "Create a Checklist"]],
    ["Week 2: Adding movement", ["Goal of the Week", "Micro-Skills of Balance", "Layer the Drills with ABC & Slow to Quick", "DRILL - Simple Hop", "DRILL - Hop in all Directions", "Move Through the Set Point", "Hop vs 1-2 Step", "DRILL - Step in all Directions", "Appropriate Level of Challenge", "How Many Reps Of Each Drill?", "DRILL - Nash Series", "DRILL - Push Drill", "DRILL - Turn and Push", "Stay Simple Early In The Week", "Fight For Two Feet"]],
    ["Week 3: Adding a catch", ["Goal For The Week", "Micro-Skills of the Grip Reminder", "A Quick Reminder: Keep Layering", "DRILL - Roll The Ball", "Adjusting Your Grip", "DRILL - Drop In The Bucket", "Finding The Seams", "DRILL - Nash Series with Catch", "DRILL - Soft Toss", "Understanding the Dip", "Your Checklist and Adjusting Drills", "Layers To Drills", "DRILL - Medium To Quick", "Drag Your Elbow", "If You Aren't Sure What You Should Be Working On"]],
    ["Week 4: Adding a dribble pickup", ["Goal of the Week", "Micro-Skills of Dribble Pick-Up", "You Can Always Layer It In", "DRILL - Pound Dribble", "DRILL - Pound Dribble With Step", "DRILL - Dynamic Pound Dribble", "DRILL - Variable Dribble Pick-ups", "Big Last Step", "Game Body Positions", "Step On The Right Foot", "Add a Pass and Dribble"]],
    ["Week 5: Defenders and decisions", ["Goal of the Week", "Adding Defender To Form Shooting", "Form Shooting With Head Fake", "DRILL - Boxing Drill", "LAYER - Read Hands", "LAYER - Self Pass, Read Feet", "DRILL - Read Close-Out", "LAYER - Other Decisions", "Give Yourself Two Choices", "Why Haven't My Habits Transferred To A Game In The Past?"]],
    ["Week 6: Game situations", ["Goal for the Week", "DRILL - Number 6 Drill", "DRILL - Hip Tap Drill", "DRILL - Floor Tap Drill", "How to Use These Game Situations", "Game Situations and Adjusting Drills", "SITUATION - Drifts and Lifts", "SITUATION - Curls", "SITUATION - Flares", "When to Curl or Flare", "SITUATION - Getting To The Corner", "Contested Shots", "Identify What Part Of The Drill You Struggle With"]],
    ["Wrap up", ["Total Shooter Transformation - Wrap Up", "A Final Thank You"]],
  ];
  const COURSE = [];
  COURSE_WEEKS.forEach(([wk, titles], w) => titles.forEach((t) => COURSE.push({ n: COURSE.length + 1, week: w, wk, title: t })));
  const COURSE_TPL = "L10";
  const courseKey = (player) => "training.course." + player;

  function applyCourse(tracks, rows, date) {
    let tpl = null;
    Object.values(tracks).forEach((t) => {
      t.must.concat(...t.options.map((g) => g.items)).forEach((it) => { if (it.id === COURSE_TPL && !tpl) tpl = it; });
    });
    const before = new Set(), today = new Set();
    (rows || []).forEach((r) => { const n = parseInt(String(r.activity).slice(3), 10); if (n > 0) (r.day < date ? before : r.day === date ? today : before).add(n); });
    // rows === null: progress unknown right now, so no lesson card and no course drills today
    const cur = rows ? COURSE.find((c) => !before.has(c.n)) : null;
    const week = !rows ? -1 : cur ? cur.week : 99;
    const lesson = (c) => ({ ...tpl, id: "TST" + c.n, name: `Coach Love lesson ${c.n}: ${c.title.replace(/^(DRILL|LAYER|SITUATION) - /, "")}`,
      sets: 1, labels: ["I watched it"], perSet: c.wk, video: tpl.video || COURSE_URL,
      cue: `Lesson ${c.n} of ${COURSE.length}. Open the course, tap "${c.title}" under ${c.wk.split(":")[0]}, watch it, then check it off.` });
    Object.values(tracks).forEach((t) => {
      const i = t.must.findIndex((x) => x.id === COURSE_TPL);
      t.options.forEach((g) => { g.items = g.items.filter((x) => x.id !== COURSE_TPL); });
      if (tpl && i >= 0) {
        if (cur) t.must.splice(i, 1, lesson(cur)); else t.must.splice(i, 1);
        const extra = COURSE.filter((c) => cur && c.n !== cur.n && today.has(c.n));
        const next = cur && today.has(cur.n) ? COURSE.find((c) => !before.has(c.n) && !today.has(c.n)) : null;
        if (next) extra.push(next);
        if (extra.length) t.options.unshift({ category: "Bonus lesson", items: extra.map(lesson) });
      }
      // course drills: this week's must-do, earlier weeks' options, later weeks' hidden
      const moved = [];
      t.must = t.must.filter((x) => { if (!x.week) return true; if (x.week === week) return true; if (x.week < week) moved.push(x); return false; });
      t.options.forEach((g) => { g.items = g.items.filter((x) => !x.week || x.week < week || (x.week === week && !t.must.some((m) => m.id === x.id))); });
      moved.forEach((x) => { let g = t.options.find((o) => o.category === x.category); if (!g) { g = { category: x.category, items: [] }; t.options.push(g); } if (!g.items.some((y) => y.id === x.id)) g.items.push(x); });
      t.options = t.options.filter((g) => g.items.length);
    });
  }

  // ---------- reading one kid's day ----------
  function assemble(d, player, date) {
    const plan = d.plan, ws = weekStart(date), we = addDays(ws, 6);
    const prizeFor = (type) => {
      const rows = (plan.prizes || []).filter((r) => r.type === type && (r.player === player || r.player === "All") && r.start <= date)
        .sort((a, b) => (a.start !== b.start ? (a.start < b.start ? 1 : -1) : a.player === player ? -1 : 1));
      const r = rows[0];
      return r ? { prize: r.prize, target: r.target, start: r.start } : null;
    };
    const weekly = prizeFor("Weekly"), big = prizeFor("Big");
    const done = {}, results = {}, history = {}, feedback = {}, byDay = {};
    (d.done || []).forEach((k) => { done[k] = true; });
    Object.entries(d.byDay || {}).forEach(([k, v]) => { byDay[k] = Number(v) || 0; });
    (d.results || []).forEach((r) => {
      (history[r.activity] = history[r.activity] || []).push({ date: r.day, value: Number(r.value) });
      if (r.day === date) results[r.track + "|" + r.activity] = Number(r.value);
    });
    (d.feedback || []).forEach((a) => { feedback[a] = true; });
    let visual = d.visual || plan.player.visual;
    // Changes still waiting in this device's outbox count already.
    outbox.forEach((e) => {
      const r = e.row;
      if (r.player !== player) return;
      if (e.table === "player_settings") visual = r.visual;
      else if (e.table === "feedback") feedback[r.activity] = true;
      else if (r.set_no === 0) {
        if (r.day === date) { if (r.result === null) delete results[r.track + "|" + r.activity]; else results[r.track + "|" + r.activity] = r.result; }
      } else {
        const k = r.track + "|" + r.activity + "|" + r.set_no;
        const was = r.day === date ? !!done[k] : null;
        if (was === null) return; // only today's taps are known well enough to overlay
        if (r.done && !was) { done[k] = true; byDay[r.day] = (byDay[r.day] || 0) + r.points; }
        if (!r.done && was) { delete done[k]; byDay[r.day] = (byDay[r.day] || 0) - r.points; }
      }
    });
    const pts = { today: 0, week: 0, big: 0, lifetime: 0, byDay };
    Object.keys(byDay).forEach((day) => {
      const v = byDay[day];
      pts.lifetime += v;
      if (day === date) pts.today += v;
      if (day >= ws && day <= we) pts.week += v;
      if (big && day >= big.start) pts.big += v;
    });
    // Calendar to-dos (e.g. MBT) go on top of their track's must-dos; same rule as v2ApplyTodos.
    const tracks = JSON.parse(JSON.stringify(plan.tracks || {}));
    ((d.events && d.events.todos && d.events.todos[date]) || []).forEach((td) => {
      const t = tracks[td.track];
      if (!t) return;
      t.options.forEach((g) => { g.items = g.items.filter((x) => x.id !== td.item.id); });
      t.options = t.options.filter((g) => g.items.length);
      if (!t.must.some((x) => x.id === td.item.id)) t.must.unshift(td.item);
    });
    // Course lessons: rows from the database, plus lesson taps still waiting in this device's outbox.
    {
      const crow = d.course ? d.course.slice() : null;
      if (crow) outbox.forEach((e) => { const r = e.row; if (e.table === "set_log" && r.player === player && /^TST\d+$/.test(r.activity)) { const j = crow.findIndex((x) => x.activity === r.activity && x.day === r.day); if (j >= 0) crow.splice(j, 1); if (r.done) crow.push({ activity: r.activity, day: r.day }); } });
      applyCourse(tracks, crow, date);
    }
    shareOptions(tracks, d.library, plan.player.ownOnly);
    applySpring(tracks, player, date);
    Object.values(tracks).forEach((t) => t.must.concat(...t.options.map((g) => g.items)).forEach((it) => { ptsCache[it.id] = it.pts; }));
    const ev = d.events && d.events.days ? d.events.days[date] : null;
    return {
      player: { ...plan.player, visual }, date, weekStart: ws, tracks, done, results, history,
      points: pts, prizes: { weekly, big }, events: ev || [], feedback, players: d.players || [], source: "db",
    };
  }

  async function dbHub(player, date) {
    const [r, b, cr] = await Promise.all([
      timed(`${SB_URL}/rest/v1/rpc/hub`, { method: "POST", headers: sbHeaders(), body: JSON.stringify({ p_player: player, p_day: date }) }, 10000),
      built(),
      timed(`${SB_URL}/rest/v1/set_log?player=eq.${encodeURIComponent(player)}&activity=like.TST*&done=is.true&select=activity,day`, { headers: sbHeaders() }, 10000),
    ]);
    const d = parse(r);
    if (d.error) return d;
    // Course progress (every lesson ever watched). If it can't be read, use the last copy, so a
    // kid is never sent back to lesson 1; with no copy at all, the lesson card is left out today.
    const c = parse(cr);
    if (Array.isArray(c)) { d.course = c; ls.set(courseKey(player), c); }
    else d.course = ls.get(courseKey(player)) || null;
    if (b.players) { d.players = b.players; d.plan = b["plan:" + player] || null; }
    if (b["events:" + player]) d.events = b["events:" + player];
    d.library = withExtra(b.library) || null;
    // "not in plan": e.g. a player turned off in the Sheet (the Sheet path answers "unknown player").
    if (!d.plan || (Array.isArray(d.players) && !d.players.some((p) => p.name === player))) return { error: d.players ? "not in plan" : "unpublished" };
    return assemble(d, player, date);
  }

  async function getHub(player, date) {
    if (SB_ON) {
      for (const wait of [0, 1500]) {
        if (wait) await sleep(wait);
        const h = await dbHub(player, date);
        if (!h.error) { ls.set(LIVE_KEY, true); if (outbox.length) flush(); return h; }
        if (h.error !== "network") { if (h.error === "unpublished" && !outbox.length) ls.set(LIVE_KEY, false); break; }
      }
    }
    return sheetGet("getHub", { player, date });
  }

  async function getPlayers() {
    if (SB_ON) {
      const b = await built();
      if (b.players && b.players.length) return b.players;
      const d = parse(await timed(`${SB_URL}/rest/v1/site_data?id=eq.players&select=data`, { headers: sbHeaders() }, 10000));
      if (Array.isArray(d) && d[0] && Array.isArray(d[0].data) && d[0].data.length) return d[0].data;
    }
    return sheetGet("getPlayers");
  }

  // Everything the /drills/ page needs: players, each player's plan, and the whole library
  // (the library doc only exists once the Sheet script publishes it).
  async function getPlans() {
    if (SB_ON) {
      const b = await built();
      if (b.players) {
        const out = { players: b.players, plans: {}, library: withExtra(b.library) || null, source: "db" };
        b.players.forEach((p) => { out.plans[p.name] = b["plan:" + p.name] || null; });
        return out;
      }
      const d = parse(await timed(`${SB_URL}/rest/v1/site_data?or=(id.like.plan:*,id.eq.library,id.eq.players)&select=id,data`, { headers: sbHeaders() }, 12000));
      if (Array.isArray(d) && d.some((x) => x.id === "players")) {
        const out = { players: [], plans: {}, library: null, source: "db" };
        d.forEach((x) => {
          if (x.id === "players") out.players = x.data;
          else if (x.id === "library") out.library = withExtra(x.data);
          else out.plans[x.id.slice(5)] = x.data;
        });
        out.players.forEach((p) => { if (!out.plans[p.name]) out.plans[p.name] = null; });
        return out;
      }
    }
    const players = await sheetGet("getPlayers");
    if (!Array.isArray(players)) return { error: players.error || "network" };
    const out = { players, plans: {}, library: null, source: "sheet" };
    const date = new Date(), pad = (n) => String(n).padStart(2, "0");
    const ymd = `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
    await Promise.all(players.map(async (p) => {
      const h = await sheetGet("getHub", { player: p.name, date: ymd });
      out.plans[p.name] = h && !h.error ? { player: h.player, tracks: h.tracks } : null;
    }));
    return out;
  }

  // Today's events from every family calendar (Kyle's, Logan's, family, Crossbar, both teams).
  // The Sheet script publishes these per player every 5 minutes; this merges them. Returns
  // null if they're missing or stale (no entry for `date`), so callers can fall back.
  async function getEvents(date) {
    if (!SB_ON) return null;
    const b = await built();
    if (b["events:home"] && b["events:home"].days[date]) return b["events:home"].days[date].slice();
    const d = parse(await timed(`${SB_URL}/rest/v1/site_data?id=like.events:*&select=id,data`, { headers: sbHeaders() }, 10000));
    if (!Array.isArray(d)) return null;
    const docs = d.filter((x) => x.data && x.data.days && Array.isArray(x.data.days[date]));
    if (!docs.length) return null;
    // 'events:home' has every calendar with who each event is for ({who: ["Kyle", ...]}).
    const home = docs.find((x) => x.id === "events:home");
    if (home) return home.data.days[date].slice();
    const seen = new Set(), out = [];
    docs.forEach((doc) => doc.data.days[date].forEach((e) => {
      if (e.day !== "Today") return;
      const k = `${e.title}|${e.time}`;
      if (seen.has(k)) return;
      seen.add(k); out.push(e);
    }));
    const mins = (t) => { const m = /^(\d+):(\d+)\s*([AP]M)$/i.exec(t || ""); return m ? ((+m[1] % 12) + (/p/i.test(m[3]) ? 12 : 0)) * 60 + +m[2] : -1; };
    return out.sort((a, b) => mins(a.time) - mins(b.time));
  }

  // Plain table access for the household tools (supabase/household.sql): read rows with a
  // PostgREST query string, or upsert full rows. null / false when unreachable.
  async function rows(table, query) {
    if (!SB_ON) return null;
    const one = table === "site_data" && /(?:^|&)id=eq\.([^&]+)/.exec(query || "");
    if (one) {
      const id = decodeURIComponent(one[1]), b = await built();
      if (b[id] !== undefined) return [{ id, data: b[id] }];
    }
    const d = parse(await timed(`${SB_URL}/rest/v1/${table}?${query || "select=*"}`, { headers: sbHeaders() }, 10000));
    return Array.isArray(d) ? d : null;
  }
  async function save(table, list) {
    if (!SB_ON || !list || !list.length) return !!SB_ON;
    const r = await timed(`${SB_URL}/rest/v1/${table}`, { method: "POST", headers: sbHeaders({ Prefer: "resolution=merge-duplicates,return=minimal" }), body: JSON.stringify(list) }, 12000);
    return !!(r && r.ok);
  }

  // Hill run times per kid, published from the "Hill Run Log" Sheet. null when unreachable.
  async function getHillRuns() {
    const d = await rows("site_data", "id=eq.hill_runs&select=data");
    return d ? (d[0] ? d[0].data : {}) : null;
  }

  window.HubData = { getHub, getPlayers, getPlans, getEvents, getHillRuns, rows, save, post, sheetGet, pending: () => outbox.length, usingDb: sbLive, _assemble: assemble, _built: built, _buildDocs: buildDocs };
})();
