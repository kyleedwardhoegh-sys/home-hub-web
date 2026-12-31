// Playable light wall games (Kyle 2026-12-31). The phone is the wall. Direct links: games/#mixed, #flags, #fill, #postcard, #eyesup, ...
// Saved in quiz_answers: deck "wallgames" (wg|<game>|<person> = best score, wr|... = reading minutes), "wallfill" (fw|...), "wallpost" (wp|...).
// Everyone-on-their-own-phone play uses Supabase Realtime broadcast, one family room, nothing stored.
"use strict";
const BASE = "xfnxjkstiwnrshprnzsz.supabase.co", DB = "https://" + BASE + "/rest/v1/quiz_answers", KEY = "sb_publishable_cFFIRMpngL0aFzQ7SHe2eg_lpK7k9Jg";
const HD = { apikey: KEY, Authorization: "Bearer " + KEY, "Content-Type": "application/json" };
const W = 25, H = 15, N = W * H, $ = i => document.getElementById(i), ctl = $("ctl"), cv = $("wall"), cx = cv.getContext("2d");
const OFF = [0, 0, 0], WHITE = [255, 255, 255], RED = [255, 0, 0], GREEN = [0, 255, 0], BLUE = [0, 96, 255], GOLD = [255, 176, 0], ORANGE = [255, 80, 0], PINK = [255, 32, 160], PURPLE = [140, 30, 255], CYAN = [0, 200, 255];
const css = c => `rgb(${c.map(Math.round).join()})`, dim = (c, p) => c.map(v => v * Math.max(0, Math.min(1, p))), rnd = n => Math.floor(Math.random() * n), pick = a => a[rnd(a.length)];
const el = (t, c, s) => { const e = document.createElement(t); if (c) e.className = c; if (s != null) e.textContent = s; return e; };
const store = { get(k, d) { try { return JSON.parse(localStorage.getItem("wg." + k)) ?? d; } catch (e) { return d; } }, set(k, v) { try { localStorage.setItem("wg." + k, JSON.stringify(v)); } catch (e) {} } };

// ---------- THE WALL ----------
let px = Array(N).fill(OFF), draw = null, touch = null, bag = [], last = 0;
const set = (x, y, c) => { x = Math.round(x); y = Math.round(y); if (x >= 0 && x < W && y >= 0 && y < H) px[y * W + x] = c; };
const box = (x, y, w, h, c) => { for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) set(x + i, y + j, c); };
const wipe = c => px.fill(c || OFF);
const FONT = { 0: "### #.# #.# #.# ###", 1: ".#. ##. .#. .#. ###", 2: "### ..# ### #.. ###", 3: "### ..# ### ..# ###", 4: "#.# #.# ### ..# ..#", 5: "### #.. ### ..# ###", 6: "### #.. ### #.# ###", 7: "### ..# ..# ..# ..#", 8: "### #.# ### #.# ###", 9: "### #.# ### ..# ###", "!": "# # # . #", "?": "### ..# .## ... .#.", W: "#...# #...# #.#.# ##.## #...#", I: "### .#. .#. .#. ###", N: "#..# ##.# #.## #..# #..#", G: ".## #.. #.# #.# .##", O: "### #.# #.# #.# ###" };
const wide = (s, k) => [...s].reduce((n, c) => n + FONT[c].split(" ")[0].length * k + 1, -1);
function text(s, x, y, c, k = 1) { s = String(s); if (x == null) x = Math.floor((W - wide(s, k)) / 2); for (const ch of s) { const rows = FONT[ch].split(" "); rows.forEach((r, j) => [...r].forEach((v, i) => { if (v === "#") box(x + i * k, y + j * k, k, k, c); })); x += rows[0].length * k + 1; } }
function paint() {
  const P = 40; cx.globalAlpha = 1; cx.fillStyle = "#0e0f13"; cx.fillRect(0, 0, 1000, 600);
  for (let n = 0; n < N; n++) {
    const c = px[n], x = n % W * P + 20, y = Math.floor(n / W) * P + 20, lit = c[0] + c[1] + c[2] > 12;
    if (lit) { cx.globalAlpha = .28; cx.fillStyle = css(c); cx.beginPath(); cx.arc(x, y, 20, 0, 7); cx.fill(); cx.globalAlpha = 1; }
    cx.fillStyle = lit ? css(c) : "#1b1c22"; cx.beginPath(); cx.arc(x, y, lit ? 14.5 : 9, 0, 7); cx.fill();
  }
}
function tick(now) { requestAnimationFrame(tick); const dt = Math.min(.05, (now - last) / 1000); last = now; if ($("room").hidden) return; if (draw) draw(now, dt); paint(); }
const cell = e => { const r = cv.getBoundingClientRect(); return [(e.clientX - r.left) / r.width * W - .5, (e.clientY - r.top) / r.height * H - .5]; };
cv.addEventListener("pointerdown", e => { if (!touch) return; e.preventDefault(); try { cv.setPointerCapture(e.pointerId); } catch (x) {} touch("down", ...cell(e), e.pointerId, e); });
cv.addEventListener("pointermove", e => { if (touch) touch("move", ...cell(e), e.pointerId, e); });
for (const k of ["pointerup", "pointercancel"]) cv.addEventListener(k, e => { if (touch) touch("up", ...cell(e), e.pointerId, e); });
const hands = f => { touch = f; cv.classList.toggle("hands", !!f); };

// ---------- SOUND, TIMERS, SCREEN AWAKE ----------
let ac = null, loud = store.get("sound", true), lock = null;
function beep(f = 660, s = .12, type = "square", v = .08) { if (!loud) return; try { ac = ac || new (window.AudioContext || window.webkitAudioContext)(); if (ac.state === "suspended") ac.resume(); const o = ac.createOscillator(), g = ac.createGain(), t = ac.currentTime; o.type = type; o.frequency.value = f; g.gain.setValueAtTime(v, t); g.gain.exponentialRampToValueAtTime(.0001, t + s); o.connect(g).connect(ac.destination); o.start(t); o.stop(t + s); } catch (e) {} }
const yay = () => [523, 659, 784, 1047].forEach((f, i) => setTimeout(() => beep(f, .2, "triangle", .15), i * 90)), nope = () => beep(160, .35, "sawtooth", .08), horn = () => beep(110, .9, "sawtooth", .16);
const after = (ms, f) => { const i = setTimeout(f, ms); bag.push(() => clearTimeout(i)); return i; }, every = (ms, f) => { const i = setInterval(f, ms); bag.push(() => clearInterval(i)); return i; };
async function awake(on) { try { if (on && navigator.wakeLock) lock = await navigator.wakeLock.request("screen"); else if (lock) { lock.release(); lock = null; } } catch (e) {} }
document.addEventListener("visibilitychange", () => { if (!document.hidden && !$("room").hidden) awake(true); });
const soundLabel = () => { $("snd").textContent = loud ? "🔊" : "🔇"; $("snd").setAttribute("aria-label", loud ? "Sound is on" : "Sound is off"); };
$("snd").onclick = () => { loud = !loud; store.set("sound", loud); soundLabel(); beep(); }; soundLabel();

// ---------- BUTTONS AND PEOPLE ----------
const say = s => { if ($("say").textContent !== s) $("say").textContent = s; };
const clean = () => { bag.forEach(f => f()); bag = []; draw = null; hands(null); ctl.replaceChildren(); };
const btn = (s, f, c) => { const b = el("button", c, s); b.onclick = f; return b; };
const row = (c, ...k) => { const d = el("div", c); d.append(...k); return d; };
const head = s => ctl.append(el("h2", "", s)), note = s => ctl.append(el("p", "", s));
function choose(items, now, f, c = "chips") { const d = el("div", c), bs = items.map(([v, s]) => { const b = btn(s, () => { bs.forEach(o => { o.classList.toggle("on", o === b); o.setAttribute("aria-pressed", o === b); }); f(v); }); b.classList.toggle("on", v === now); b.setAttribute("aria-pressed", v === now); d.append(b); return b; }); ctl.append(d); return d; }
const FAM = ["Nellie", "Nash", "Mom", "Dad"], COLORS = { Nellie: PINK, Nash: BLUE, Mom: PURPLE, Dad: GREEN }, SPARE = [ORANGE, CYAN, GOLD, RED, [0, 200, 120], [255, 120, 120]];
const tidy = s => String(s || "").replace(/[^\p{L}\p{N} .'-]/gu, "").trim().slice(0, 14);
const everyone = () => [...FAM, ...store.get("guests", [])];
const colorOf = n => COLORS[n] || SPARE[Math.max(0, store.get("guests", []).indexOf(n)) % SPARE.length];
/** Name buttons. many = pick several. Calls f after every change. */
function people(many, f) {
  const d = el("div", "chips"); ctl.append(d); let me = store.get("me", "Dad"), team = store.get("team", ["Nellie", "Nash"]);
  const go = () => {
    if (!everyone().includes(me)) me = "Dad"; team = team.filter(n => everyone().includes(n)); if (!team.length) team = [me];
    d.replaceChildren(...everyone().map(n => { const on = many ? team.includes(n) : n === me, b = btn(n, () => { if (many) team = on ? team.filter(t => t !== n) : [...team, n]; else me = n; go(); }, on ? "on" : ""); b.setAttribute("aria-pressed", on); return b; }),
      btn("+ Someone else", () => { const i = el("input"); i.placeholder = "First name"; i.maxLength = 14; i.setAttribute("aria-label", "First name"); const add = () => { const n = tidy(i.value); if (n) { if (!everyone().includes(n)) store.set("guests", [...store.get("guests", []), n]); if (many) team = [...new Set([...team, n])]; else me = n; } go(); }; i.onkeydown = e => { if (e.key === "Enter") add(); }; d.replaceChildren(i, btn("Add", add, "go")); i.focus(); }));
    store.set("me", me); store.set("team", team); if (f) f(many ? team : me);
  }; go();
}
const table = rows => { const t = el("table"), b = el("tbody"); rows.forEach(r => { const tr = el("tr"); r.forEach(c => tr.append(el("td", "", c))); b.append(tr); }); t.append(b); return t; };

// ---------- SAVING ----------
async function save(id, deck, card, person, noteObj, keep) { const r = await fetch(DB + (keep ? "" : "?on_conflict=id"), { method: "POST", headers: { ...HD, Prefer: keep ? "return=minimal" : "resolution=merge-duplicates,return=minimal" }, body: JSON.stringify({ id, deck, card, person, skipped: false, note: JSON.stringify(noteObj) }) }); if (!r.ok) throw r.status; }
async function load(q) { const r = await fetch(DB + "?" + q, { headers: HD, cache: "no-store" }); if (!r.ok) throw r.status; return (await r.json()).flatMap(x => { try { return [{ ...x, note: JSON.parse(x.note) }]; } catch (e) { return []; } }); }
/** Family records for one game. low = a smaller number wins. */
async function best(game, who, score, unit, low) {
  const d = el("div"); ctl.append(d); let rows;
  try { rows = await load("deck=eq.wallgames&card=eq." + game + "&select=person,note"); } catch (e) { d.append(el("p", "", "Records didn't load. Check the internet.")); return; }
  if (who) { const old = rows.find(r => r.person === who), better = !old || (low ? score < old.note.s : score > old.note.s);
    if (better && (low || score > 0)) { try { await save("wg|" + game + "|" + who, "wallgames", game, who, { s: score, t: Date.now() }); rows = rows.filter(r => r !== old).concat({ person: who, note: { s: score } }); if (old) d.append(el("p", "", "New personal best for " + who + "!")); } catch (e) { d.append(el("p", "", "That score didn't save.")); } } }
  rows.sort((a, b) => (a.note.s - b.note.s) * (low ? 1 : -1)); if (rows.length) d.append(el("h2", "", "Family records"), table(rows.slice(0, 10).map(r => [r.person, r.note.s + " " + unit])));
}

// ---------- LIVE BETWEEN PHONES ----------
const Net = {
  ws: null, on: false, id: Math.random().toString(36).slice(2, 9), hear: null, up: false,
  join(f, room) { this.hear = f; this.on = true; this.topic = "realtime:hoegh-wall-" + room + (new URLSearchParams(location.search).get("room") || ""); /* ?room=x = a private room for testing */ this.open(); this.beat = setInterval(() => this.raw({ topic: "phoenix", event: "heartbeat", payload: {}, ref: "h" }), 20000); },
  raw(o) { if (this.ws && this.ws.readyState === 1) this.ws.send(JSON.stringify(o)); },
  open() { const w = this.ws = new WebSocket("wss://" + BASE + "/realtime/v1/websocket?vsn=1.0.0&apikey=" + KEY);
    w.onopen = () => w.send(JSON.stringify({ topic: this.topic, event: "phx_join", payload: { config: { broadcast: { self: false, ack: false }, presence: { key: "" }, private: false } }, ref: "1", join_ref: "1" }));
    w.onmessage = e => { if (w !== this.ws) return; const m = JSON.parse(e.data); if (m.event === "phx_reply" && m.ref === "1") this.up = m.payload.status === "ok"; if (m.event === "broadcast" && this.hear) this.hear(m.payload.payload || {}); };
    w.onclose = () => { if (w !== this.ws) return; this.up = false; if (this.on) setTimeout(() => { if (this.on && w === this.ws) this.open(); }, 1500); }; },
  send(p) { this.raw({ topic: this.topic, event: "broadcast", payload: { type: "broadcast", event: "m", payload: p }, ref: "2", join_ref: "1" }); },
  leave() { this.on = false; this.up = false; this.hear = null; clearInterval(this.beat); const w = this.ws; this.ws = null; if (w) w.close(); },
};

// ---------- MIXED UP: every light is in the wrong place, and each step puts more of them home ----------
const STEPS = 12, STEP = 2200, PEN = { ".": OFF, W: WHITE, R: RED, O: [255, 110, 0], Y: [255, 210, 0], G: [0, 200, 40], B: BLUE, V: PURPLE, P: PINK, N: [140, 70, 20] };
function dice(seed) { return () => { seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function shuffle(a, r = Math.random) { a = [...a]; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
/** lit = how many lights are on, home = how many of those are in the right place. */
function mixed(pic, seed, home, lit = N) { const order = shuffle([...Array(N).keys()], dice(seed)), out = Array(N).fill(OFF), lost = order.slice(home, lit), from = shuffle(lost, dice(seed + 1 + home)); for (const n of order.slice(0, home)) out[n] = pic[n]; lost.forEach((n, i) => { out[n] = pic[from[i]]; }); return out; }
const homeAt = s => s >= STEPS ? N : Math.round(N * .8 * (s / (STEPS - 1)) ** 1.25), worth = s => (STEPS - Math.min(STEPS - 1, s)) * 10;
let posts = [];
const loadPosts = async () => { posts = (await load("deck=eq.wallpost&select=id,person,note&order=id.desc&limit=200")).filter(p => typeof p.note.px === "string" && p.note.px.length === N && tidy(p.note.name) && !p.note.gone); return posts; };
const fromPen = s => [...s].map(c => PEN[c] || OFF);
const deck = cat => cat === "Our drawings" ? posts.map(p => ({ key: p.id, name: tidy(p.note.name), cat, tags: "", raw: p.note.px, by: p.person })) : cat === "Everything" ? PICS.list : PICS.list.filter(p => p.cat === cat);
function question(it) { const same = shuffle(it.raw ? [...deck("Our drawings"), ...PICS.list.filter(p => p.cat !== "Flags")] : PICS.list.filter(p => p.cat === it.cat)).filter((p, i, a) => p.name.toLowerCase() !== it.name.toLowerCase() && a.findIndex(q => q.name.toLowerCase() === p.name.toLowerCase()) === i);
  if (it.tags) { const like = p => [...p.tags].filter(c => it.tags.includes(c)).length - Math.abs(p.tags.length - it.tags.length); same.sort((a, b) => like(b) - like(a)); const near = shuffle(same.slice(0, 6)).slice(0, 2); return shuffle([it.name, ...near.map(p => p.name), same.filter(p => !near.includes(p))[4 + rnd(same.length - 7)].name]); }
  return shuffle([it.name, ...same.slice(0, 3).map(p => p.name)]); }
const attract = cat => { const list = deck(cat).length ? deck(cat) : PICS.list; let it = pick(list), t0 = performance.now(), was = -1; draw = now => { let s = Math.floor((now - t0) / 500); if (s > STEPS + 3) { it = pick(list); t0 = now; s = 0; } if (s !== was) { was = s; px = mixed(it.raw ? fromPen(it.raw) : PICS.get(it.key), 5, homeAt(s)); } }; };

function mixedSetup(preset) {
  clean(); let cat = preset || store.get("cat", "Everything"), how = store.get("how", "phones");
  if (!preset && cat === "Our drawings" && !posts.length) cat = "Everything";
  say("Guess the picture before it clears up."); attract(cat);
  note("All 375 lights start in the wrong place. Every 2 seconds, more of them move to where they belong. A faster guess earns more points: 120 down to 10.");
  if (!preset) { head("What kind of pictures?"); choose(["Everything", ...PICS.cats, ...(posts.length ? ["Our drawings"] : [])].map(c => [c, c]), cat, v => { cat = v; store.set("cat", v); attract(v); }); }
  head("How are you playing?"); const box2 = el("div");
  choose([["phones", "Everyone on their own phone"], ["one", "Share one phone"]], how, v => { how = v; store.set("how", v); show(); }, "row two");
  ctl.append(box2);
  const show = () => { box2.replaceChildren(); const keep = ctl.lastChild; while (ctl.lastChild !== box2) ctl.lastChild.remove();
    if (how === "one") { head("Who's playing?"); people(true); note("With two or more people, tap your name to buzz in. Then you have 6 seconds to answer."); ctl.append(btn("Start", () => local(cat, preset), "go wide")); }
    else { head("Who are you?"); people(false); ctl.append(btn("Join the family game", () => online(cat, preset), "go wide")); note("Everyone opens this same page and joins. It works from anywhere."); if (navigator.share) ctl.append(btn("Send the link", () => navigator.share({ title: "Light wall games", url: location.href }).catch(() => {}), "wide")); } };
  show();
}
const again = (preset, f) => { const r = row("row two", btn("Play again", f, "go"), btn("Change game", () => mixedSetup(preset))); ctl.append(r); };

function local(cat, preset) {
  const team = store.get("team", ["Dad"]), score = Object.fromEntries(team.map(n => [n, 0])), rounds = shuffle(deck(cat)).slice(0, 6); let n = -1;
  const next = () => {
    clean(); if (++n >= rounds.length) return over();
    const it = rounds[n], pic = it.raw ? fromPen(it.raw) : PICS.get(it.key), names = question(it), seed = rnd(1e6), out = new Set(); let t0 = performance.now(), was = -1, held = 0, buzz = null, done = false;
    const step = () => Math.min(STEPS, Math.floor(((held || performance.now()) - t0) / STEP));
    draw = () => { const s = done ? STEPS : step(); if (s !== was) { was = s; px = mixed(pic, seed, homeAt(s)); if (!done && s < STEPS) beep(300 + s * 40, .05); } if (!done && !held && s >= STEPS) end(null); if (!done) say(`${n + 1} of ${rounds.length}: ` + (buzz && team.length > 1 ? buzz + ", what is it?" : worth(s) + " points")); };
    const end = who => { done = true; clearTimeout(late); ctl.replaceChildren(); if (who) { const p = worth(step()); score[who] += p; yay(); say(`${it.name}! ${who} gets ${p}.`); } else { nope(); say(`Answer: ${it.name}.`); }
      ctl.append(btn(n + 1 < rounds.length ? "Next picture" : "Final score", next, "go wide"), table(team.map(t => [t, score[t]]))); };
    let late = 0;
    const answers = who => { buzz = who; ctl.replaceChildren(row("row two", ...names.map(a => btn(a, () => a === it.name ? end(who) : wrong(who))))); };
    const wrong = who => { clearTimeout(late); nope(); out.add(who); if (held) { t0 += performance.now() - held; held = 0; } if (out.size >= team.length) end(null); else { buzz = null; buzzers(); } };
    const buzzers = () => ctl.replaceChildren(row("row two", ...team.map(t => { const b = btn(t, () => { if (buzz || done) return; held = performance.now(); beep(880, .15); answers(t); late = after(6000, () => wrong(t)); }); b.style.background = css(dim(colorOf(t), .6)); b.style.minHeight = "72px"; b.disabled = out.has(t); return b; })));
    if (team.length > 1) buzzers(); else answers(team[0]);
  };
  const over = () => { const top = Math.max(...Object.values(score)), won = team.filter(t => score[t] === top); say(top ? won.join(" and ") + (won.length > 1 ? " tie" : " wins") + ` with ${top}!` : "Nobody got one. Rematch?"); party(); ctl.append(table([...team].sort((a, b) => score[b] - score[a]).map(t => [t, score[t]]))); if (preset && top && team.length > 1 && won.length < 2) note(won[0] + " picks dinner from one of those countries."); again(preset, () => local(cat, preset)); if (team.length === 1) best(preset ? "flags" : "mixed", team[0], top, "points"); };
  next();
}
function party() { const s = [...Array(14)].map((_, i) => [rnd(W), rnd(H), i * .25, pick([GOLD, PINK, BLUE, GREEN, WHITE])]), t0 = performance.now(); yay(); draw = now => { wipe(); const t = (now - t0) / 1000 % 4; for (const [x, y, d, c] of s) { const a = t - d; if (a > 0 && a < 1) for (let k = 0; k < 14; k++) set(x + Math.cos(k / 14 * 6.28) * a * 7, y + Math.sin(k / 14 * 6.28) * a * 7, dim(c, 1 - a)); } }; }

function online(cat, preset) {
  clean(); const me = store.get("me", "Dad"), id = Net.id, ROUNDS = 8, seen = {}; let host = null, cur = null, heard = 0, mine = null, view = "", was = -1; const room = preset ? "flags" : "mixed";
  const alive = () => { const now = Date.now(); return Object.entries(seen).filter(([, p]) => now - p.t < 7000); };
  const elapsed = () => performance.now() - cur.t0, step = () => Math.min(STEPS, Math.max(0, Math.floor(elapsed() / STEP)));
  Net.join(m => {
    if (typeof m.id === "string" && m.id !== id && m.name) seen[m.id] = { name: tidy(m.name), t: Date.now() };
    if (m.k === "ans" && host && m.gid === host.gid && m.n === host.n) judge(m.id, tidy(m.name), m.c, +m.s);
    if (m.k === "st" && m.gid && !(host && host.gid >= m.gid) && !(cur && cur.gid > m.gid)) { host = null; heard = Date.now(); take(m); }
  }, room);
  bag.push(() => Net.leave());
  const hi = () => Net.send({ k: "hi", id, name: me }); every(2000, hi); after(600, hi);

  // the phone that taps Start runs the game
  function start() { const list = shuffle(deck(cat)).slice(0, ROUNDS); host = { gid: Date.now() + "-" + id, list, n: -1, scores: {}, got: {} }; round(); }
  function round() { const h = host; h.n++; h.got = {}; if (h.n >= h.list.length) { h.phase = "over"; tell(); return; } const it = h.list[h.n]; h.phase = "play"; h.seed = rnd(1e6); h.names = question(it); h.t0 = performance.now(); tell(); }
  function judge(pid, name, c, s) { const h = host; if (h.phase !== "play" || h.got[pid] || !name) return; const right = c === h.list[h.n].name, real = Math.floor((performance.now() - h.t0) / STEP), p = right ? worth(Math.max(0, Math.min(STEPS - 1, Math.max(real - 1, Number.isFinite(s) ? s : real)))) : 0; h.got[pid] = { name, p }; h.scores[pid] = { name, s: (h.scores[pid] ? h.scores[pid].s : 0) + p }; tell(); }
  function tell() { const h = host, it = h.list[Math.min(h.n, h.list.length - 1)]; const m = { k: "st", id, name: me, gid: h.gid, n: h.n, N: h.list.length, phase: h.phase, key: it.key, raw: it.raw || "", ans: it.name, seed: h.seed, names: h.names, el: performance.now() - h.t0, scores: h.scores, got: h.got }; Net.send(m); take(m); }
  every(700, () => { const h = host; if (h) { const el2 = performance.now() - h.t0; if (h.phase === "play") { const need = [id, ...alive().map(a => a[0])]; if (el2 > STEPS * STEP + 600 || (Object.keys(h.got).length && need.every(p => h.got[p]))) { h.phase = "show"; h.t1 = performance.now(); } } else if (h.phase === "show" && performance.now() - h.t1 > 5000) return round(); if (h.phase !== "over" || performance.now() - (h.t2 = h.t2 || performance.now()) < 15000) tell(); }
    else if (cur && cur.phase !== "over" && Date.now() - heard > 9000) { cur = null; view = ""; lobby("The phone running the game dropped out. Anyone can start a new one."); }
    if (!cur) lobby(); });

  // every phone, including the one running it
  function take(m) { if (!Array.isArray(m.names) || !m.scores) return; const fresh = !cur || cur.gid !== m.gid || cur.n !== m.n;
    if (fresh) { const pic = m.raw && m.raw.length === N ? fromPen(m.raw) : PICS.get(m.key); if (!pic) return; cur = { ...m, pic, t0: performance.now() - m.el }; mine = null; was = -1; } else Object.assign(cur, { phase: m.phase, scores: m.scores, got: m.got });
    if (mine && !cur.got[id] && !host && cur.phase === "play") Net.send({ k: "ans", id, name: me, gid: cur.gid, n: cur.n, c: mine.c, s: mine.s }); screen(); }
  const scores = () => table(Object.entries(cur.scores).sort((a, b) => b[1].s - a[1].s || (a[1].name < b[1].name ? -1 : 1)).map(([p, s]) => [s.name, s.s + (cur.phase === "show" && cur.got[p] ? ` (+${cur.got[p].p})` : "")]));
  function screen() {
    const v = [cur.gid, cur.n, cur.phase, !!mine, Object.keys(cur.got).length].join(); if (v === view) return; const was2 = view; view = v; ctl.replaceChildren();
    if (cur.phase === "play") {
      if (!mine) ctl.append(row("row two", ...cur.names.map(c => btn(c, () => { mine = { c, s: Math.min(STEPS - 1, step()) }; beep(880, .12); if (host) judge(id, me, c, mine.s); else Net.send({ k: "ans", id, name: me, gid: cur.gid, n: cur.n, ...mine }); screen(); }))));
      else note(`You said ${mine.c}. ${Object.keys(cur.got).length} answered so far.`);
    } else if (cur.phase === "show") { was = -1; const g = cur.got[id]; if (!was2.includes("show")) g && g.p ? yay() : nope(); say(`Answer: ${cur.ans}. ` + (g ? g.p ? `You get ${g.p}.` : "Not this time." : "")); ctl.append(scores()); }
    else { const s = Object.values(cur.scores).sort((a, b) => b.s - a.s || (a.name < b.name ? -1 : 1))[0], tied = s ? Object.values(cur.scores).filter(x => x.s === s.s).map(x => x.name).sort() : []; say(s && s.s ? (tied.length > 1 ? `${tied.join(" and ")} tie with ${s.s}!` : `${s.name} wins with ${s.s}!`) : "Nobody got one. Rematch?"); party(); ctl.append(scores()); if (preset && s && s.s && tied.length < 2) note(`${s.name} picks dinner from one of those countries.`); ctl.append(row("row two", btn("Play again", () => { start(); }, "go"), btn("Change game", () => mixedSetup(preset)))); const g = cur.scores[id]; if (g) best(preset ? "flags-live" : "mixed-live", me, g.s, "points"); return; }
    draw = () => { const s = cur.phase === "play" ? step() : STEPS; if (s !== was) { was = s; px = mixed(cur.pic, cur.seed, homeAt(s)); if (s < STEPS) beep(300 + s * 40, .04); } if (cur.phase === "play") say(`${cur.n + 1} of ${cur.N}: ` + (mine ? "locked in" : s >= STEPS ? "Time!" : worth(s) + " points")); };
  }
  function lobby(msg) { const list = alive().map(a => a[1].name), v = "lobby" + Net.up + list.join(); if (v === view && !msg) return; const first = !view; view = v; if (first) attract(cat); ctl.replaceChildren(); say(msg || (Net.up ? "You're in!" : "Connecting…")); head("Here now"); ctl.append(table([[me + " (you)", ""], ...list.map(n => [n, ""])]));
    const b = btn(`Start (${ROUNDS} pictures)`, start, "go wide"); b.style.marginTop = "12px"; b.disabled = !Net.up; ctl.append(b); note("Wait for everyone, then one person taps Start. Keep that phone awake and on this page."); }
  lobby();
}

// ---------- FILL THE WALL: the whole group's exercise turns on lights, and the hidden picture sorts itself out ----------
const MOVES = [["💪", "10 push-ups"], ["🦵", "10 squats"], ["⭐", "20 jumping jacks"], ["⏱", "30-second plank"], ["🏀", "2 minutes of ball handling"], ["🏐", "25 volleyball passes"], ["🚶", "10-minute walk"], ["🏊", "10-minute swim"]], PER = 5;
const HIDDEN = ["e:🐊", "e:🌴", "e:🏆", "f:Brazil", "e:🐬", "e:🏀", "e:🦩", "e:⛵", "f:Canada", "e:🍦", "e:🦀", "e:🌈"], NAMES = HIDDEN.map(k => PICS.list.find(p => p.key === k).name);
function fill() {
  clean(); let n = 1, rows = [], busy = false, sig = "", who = "", undo = null; const msg = el("p"), peeps = el("div"); say("Loading the wall…");
  const it = () => PICS.list.find(p => p.key === HIDDEN[(n - 1) % HIDDEN.length]);
  note(`Do a set, then tap it. Each set turns on ${PER} lights. As the wall fills, the mixed-up lights move into place. Everyone's phone shows the same wall.`);
  head("Who did it?"); people(false, m => { who = m; sig = ""; if (rows.ready) show(); }); head("What did you do?");
  const moves = row("row two", ...MOVES.map(([i, s]) => btn(i + " " + s, () => add(s)))); ctl.append(moves, msg, peeps);
  async function add(what) { if (busy || lights() >= N) return; busy = true; const id = `fw|${n}|${Date.now()}|${Math.random().toString(36).slice(2, 6)}`, o = { what, lights: PER, t: Date.now() };
    try { await save(id, "wallfill", "wall-" + n, who, o); undo = { id, o, who, n }; msg.textContent = `${PER} lights for ${who}. Nice work!`; yay(); await look(); } catch (e) { msg.textContent = "That didn't save. Check the internet and tap it again."; } busy = false; }
  const sets = () => rows.filter(r => r.note.lights && !r.note.gone), lights = () => Math.min(N, sets().reduce((s, r) => s + r.note.lights, 0));
  async function look() { try { const st = await load("id=eq." + encodeURIComponent("fw|state") + "&select=note"); n = st.length ? st[0].note.n : 1; rows = await load(`deck=eq.wallfill&card=eq.wall-${n}&select=id,person,note&limit=1000`); rows.ready = true; show(); } catch (e) { if (!rows.ready) say("The wall didn't load. Trying again."); } }
  function show() {
    const L = lights(), full = L >= N, s = n + "|" + L + "|" + rows.length + "|" + who; if (s === sig) return; sig = s; px = mixed(PICS.get(it().key), n * 77, Math.round(L * L / N), L);
    say(full ? `Wall ${n} is done! It's ${/^[AEIOU]/.test(it().name) ? "an" : "a"} ${it().name.toLowerCase()}.`.replace(/(a|an) (canada|brazil)/, (m, a, c) => c[0].toUpperCase() + c.slice(1) + "'s flag") : `Wall ${n}: ${L} of ${N} lights`);
    moves.querySelectorAll("button").forEach(b => { b.disabled = full; }); peeps.replaceChildren();
    if (undo && undo.n === n && !full) peeps.append(btn("Undo my last tap", async () => { const u = undo; undo = null; try { await save(u.id, "wallfill", "wall-" + u.n, u.who, { ...u.o, gone: true }); msg.textContent = "Taken back."; sig = ""; look(); } catch (e) { undo = u; msg.textContent = "Undo didn't save. Try again."; } }));
    const guesses = rows.filter(r => r.note.guess), my = guesses.find(g => g.person === who);
    if (full) { peeps.append(...(guesses.length ? [el("h2", "", "Who guessed it?"), table(guesses.sort((a, b) => a.note.lights2 - b.note.lights2).map(g => [g.person + ": " + g.note.guess, (g.note.guess === it().name ? "✓" : "✗") + ` at ${g.note.lights2} lights`]))] : []), btn(`Start wall ${n + 1}`, async e => { e.target.disabled = true; try { await save("fw|state", "wallfill", "state", "Family", { n: n + 1, t: Date.now() }); undo = null; msg.textContent = ""; look(); } catch (x) { e.target.disabled = false; msg.textContent = "That didn't save. Try again."; } }, "go wide")); }
    else if (L >= 25) { peeps.append(el("h2", "", my ? `${who} guessed ${my.note.guess}. You'll find out when the wall is full.` : `${who}, what's the hidden picture? One guess each.`)); if (!my) { const r = dice(n * 31), c = shuffle([it().name, ...shuffle(NAMES.filter(x => x !== it().name), r).slice(0, 5)], r); peeps.append(row("row two", ...c.map(g => btn(g, async () => { try { await save(`fw|${n}|guess|${who}`, "wallfill", "wall-" + n, who, { guess: g, lights2: L, t: Date.now() }, true); msg.textContent = "Locked in."; } catch (e) { msg.textContent = e === 409 ? "You already guessed." : "That didn't save. Try again."; } look(); })))); } }
    const by = {}; sets().forEach(r => { by[r.person] = (by[r.person] || 0) + 1; }); if (Object.keys(by).length) peeps.append(el("h2", "", "Sets so far"), table(Object.keys(by).sort().map(p => [p, by[p]])));
  }
  look(); every(5000, () => { if (!document.hidden) look(); });
}

// ---------- POSTCARD: draw a picture; everyone else has to guess it ----------
function postcard() {
  clean(); const art = Array(N).fill("."), old = []; let pen = "R", down = null, who = ""; say("Draw something for everyone to guess.");
  draw = () => { px = art.map(c => PEN[c]); };
  const line = (a, b) => { const k = Math.max(1, Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) * 2)); for (let i = 0; i <= k; i++) { const x = Math.round(a[0] + (b[0] - a[0]) * i / k), y = Math.round(a[1] + (b[1] - a[1]) * i / k); if (x >= 0 && x < W && y >= 0 && y < H) art[y * W + x] = pen; } };
  hands((k, x, y) => { if (k === "down") { old.push(art.join("")); down = [x, y]; line(down, down); } else if (k === "move" && down) { line(down, [x, y]); down = [x, y]; } else if (k === "up") down = null; });
  const tools = el("div", "chips"), NM = { R: "Red", O: "Orange", Y: "Yellow", G: "Green", B: "Blue", V: "Purple", P: "Pink", N: "Brown", W: "White", ".": "Eraser" };
  for (const k in NM) { const b = btn(k === "." ? "✕" : "", () => { pen = k; tools.querySelectorAll("button").forEach(o => o.classList.toggle("on", o === b)); }, "dot" + (k === pen ? " on" : "")); b.style.background = css(k === "." ? [30, 34, 50] : PEN[k]); b.setAttribute("aria-label", NM[k]); tools.append(b); }
  ctl.append(tools, row("row two", btn("Undo", () => { const s = old.pop(); if (s) [...s].forEach((c, i) => { art[i] = c; }); }), btn("Fill the empty lights", () => { old.push(art.join("")); art.forEach((c, i) => { if (c === ".") art[i] = pen; }); })));
  head("What is it?"); const i = el("input", "wide"); i.placeholder = "Name of your drawing"; i.maxLength = 14; i.setAttribute("aria-label", "Name of your drawing"); ctl.append(i); head("Who drew it?"); people(false, m => { who = m; });
  const send = btn("Send it", async () => { const name = tidy(i.value); if (art.filter(c => c !== ".").length < 8) return say("Draw a little more first."); if (!name) { say("Type what it is first."); return i.focus(); } send.disabled = true; try { await save(`wp|${Date.now()}|${Net.id}`, "wallpost", "pic", who, { px: art.join(""), name, t: Date.now() }, true); await loadPosts(); yay(); say("Sent! It's now in Mixed Up, under Our drawings."); art.fill("."); i.value = ""; gallery(); } catch (e) { say("That didn't send. Try again."); } send.disabled = false; }, "go wide"); send.style.marginTop = "4px"; ctl.append(send);
  const g = el("div"); ctl.append(g); const gallery = () => { g.replaceChildren(); if (!posts.length) return; g.append(el("h2", "", "Play the drawings"), btn(`Guess our drawings (${posts.length})`, () => { store.set("cat", "Our drawings"); location.hash = "mixed"; }, "wide")); }; gallery(); loadPosts().then(gallery).catch(() => {});
}

// ---------- EYES UP ----------
function eyesup() {
  clean(); let count = store.get("eu.n", 5), pace = store.get("eu.p", 1300); say("Dribble, look up, and add."); const t0 = performance.now(); draw = now => { wipe(); const n = Math.floor((now - t0) / 900); text([7, 4, 9, 2][n % 4], n % 2 ? 15 : 3, 3, [GREEN, GOLD, CYAN, PINK][n % 4], 2); box(n % 2 ? 23 : 0, 0, 2, H, dim(WHITE, .6)); };
  note("Prop up the phone and start dribbling. The white bar shows which hand to use. Add up the numbers and say the total before it appears."); head("How many numbers?"); choose([[3, "3"], [5, "5"], [8, "8"]], count, v => { count = v; store.set("eu.n", v); }); head("How fast?"); choose([[1800, "Easy"], [1300, "Medium"], [850, "Fast"]], pace, v => { pace = v; store.set("eu.p", v); }); head("Who's dribbling?"); people(false);
  ctl.append(btn("Start", () => run(0), "go wide")); best("eyesup", null, 0, "in a row");
  function run(streak) { clean(); const who = store.get("me", "Dad"), nums = [...Array(count)].map(() => 1 + rnd(9)), sum = nums.reduce((a, b) => a + b, 0), hand = nums.map((_, i) => (i + (nums[0] % 2)) % 2), where = nums.map(() => 3 + rnd(12)), t = performance.now(), lead = 3000; let was = -9; say("Start dribbling…");
    draw = now => { const e = now - t; wipe(); if (e < lead) { const c = 3 - Math.floor(e / 1000); text(c, null, 3, WHITE, 2); if (c !== was) { was = c; beep(440); } return; } const i = Math.floor((e - lead) / pace), p = (e - lead) % pace / pace;
      if (i < count) { if (was !== 100 + i) { was = 100 + i; beep(700, .06); say("Eyes up!"); } box(hand[i] ? 23 : 0, 0, 2, H, dim(WHITE, .7)); if (p < .8) text(nums[i], where[i], 3, [GREEN, GOLD, CYAN, PINK][i % 4], 2); }
      else if (e - lead < count * pace + 3500) { if (was !== 200) { was = 200; say("Say the total out loud!"); } text("?", null, 3, GOLD, 2); }
      else { text(sum, null, 3, GREEN, 2); if (was !== 300) { was = 300; say(`${nums.join(" + ")} = ${sum}`); beep(880, .3); ctl.append(row("row two", btn("Got it", () => { yay(); run(streak + 1); }, "go"), btn("Missed it", () => { clean(); wipe(); text(streak, null, 3, GOLD, 2); say(`${who}: ${streak} in a row.`); ctl.append(row("row two", btn("Go again", () => run(0), "go"), btn("Change it", eyesup))); best("eyesup", who, streak, "in a row"); }, "bad"))); } } }; }
}

// ---------- BUZZER BEATER ----------
const rim = (left, c) => { const n = 76, k = Math.round(n * Math.max(0, left)); for (let i = 0; i < k; i++) i < 25 ? set(i, 0, c) : i < 39 ? set(24, i - 24, c) : i < 63 ? set(62 - i, 14, c) : set(0, 76 - i, c); };
function buzzer() {
  clean(); let secs = store.get("bb.s", 5); say("Beat the clock."); const demo = performance.now(); draw = now => { wipe(); const e = (now - demo) / 1000 % 5; rim(1 - e / 5, e > 3 ? RED : GOLD); text(5 - Math.floor(e), null, 3, WHITE, 2); };
  head("Who's shooting?"); people(false); head("On this phone"); note("Swipe up to shoot at the moving hoop. You have 30 seconds. Makes are worth 2, or 3 in the last 10 seconds."); ctl.append(btn("Play on this phone", flick, "go wide"));
  head("At a real hoop"); note("The phone is your shot clock. Someone else holds it and taps made or missed."); choose([[3, "3 seconds"], [5, "5"], [8, "8"], [12, "12"]], secs, v => { secs = v; store.set("bb.s", v); }); ctl.append(btn("Start the shot clock", () => real(0), "go wide")); best("buzzer", null, 0, "points");
  function real(streak) { clean(); const who = store.get("me", "Dad"), t = performance.now(); let was = -1, done = false; say(streak ? `${streak} in a row. Get set…` : "Get set…"); draw = now => { const e = (now - t) / 1000 - 3; wipe(); if (e < 0) { const c = Math.ceil(-e); text(c, null, 3, dim(BLUE, 1), 2); if (c !== was) { was = c; beep(440); } return; }
      const left = Math.max(0, secs - e), c = Math.ceil(left); if (left > 0) { say("Shoot!"); rim(left / secs, left < 2 ? RED : GOLD); text(c, null, 3, left < 2 ? RED : WHITE, 2); if (c !== was) { was = c; beep(c < 3 ? 990 : 660); } } else { box(0, 0, W, H, dim(RED, .5 + .4 * Math.sin(now / 80))); if (!done) { done = true; horn(); say("Did it go in?"); ctl.append(row("row two", btn("Made it", () => { yay(); real(streak + 1); }, "go"), btn("Missed", () => { clean(); wipe(); text(streak, null, 3, GOLD, 2); say(`${who}: ${streak} buzzer beater${streak === 1 ? "" : "s"} in a row.`); ctl.append(row("row two", btn("Go again", () => real(0), "go"), btn("Change it", buzzer))); best("buzzer-real", who, streak, "in a row"); }, "bad"))); } } }; }
  function flick() { clean(); const who = store.get("me", "Dad"), t = performance.now(), LEN = 30; let score = 0, makes = 0, phase = 0, ball = null, from = null, flash = 0, was = 0, ended = false; say("Swipe up to shoot.");
    const hoop = () => 12 + Math.sin(phase) * 8.5;
    hands((k, x, y, p, e) => { if (k === "down") from = [e.clientX, e.clientY]; else if (k === "up" && from && !ball && !ended) { const dx = e.clientX - from[0], dy = from[1] - e.clientY; from = null; if (dy > 18 && (performance.now() - t) / 1000 < LEN) { ball = { a: dx / dy * 9.5, t: performance.now(), late: performance.now() - t > 20000 }; beep(500, .06); } } });
    draw = (now, dt) => { const left = LEN - (now - t) / 1000; wipe(); phase += dt * Math.min(2.4, .8 + makes * .09); const h = hoop(); if (left > 0) { rim(left / LEN, left < 10 ? RED : GOLD); if (left < 5 && Math.ceil(left) !== was) { was = Math.ceil(left); beep(880); } }
      if (now < flash) box(1, 1, 23, 13, dim(GREEN, .25)); box(h - 2, 3, 5, 1, RED); for (let i = -1; i < 2; i++) { set(h + i, 4 + Math.abs(i) % 2, [110, 110, 110]); }
      let bx = 12, by = 12; if (ball) { const q = (now - ball.t) / 480; bx = 12 + ball.a * Math.min(1, q); by = 12 - 9 * q; if (q >= 1) { if (Math.abs(bx - h) <= 1.9) { const p = ball.late ? 3 : 2; score += p; makes++; flash = now + 300; yay(); } else nope(); ball = null; say(`${score} points`); } }
      for (const [i, j] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]]) set(bx + i, by + j, ORANGE);
      if (left <= 0 && !ball && !ended) { ended = true; horn(); hands(null); after(700, () => { clean(); party(); say(`${who}: ${score} points on ${makes} makes.`); ctl.append(row("row two", btn("Go again", flick, "go"), btn("Change it", buzzer))); best("buzzer", who, score, "points"); }); } }; }
}

// ---------- READ THE DEFENSE ----------
function defense() {
  clean(); let pro = store.get("rd.pro", false); say("Find the receiver who's really open."); let demo = play(true); draw = now => { if (now - demo.t0 > 4200) demo = play(true); field(demo, now, false); };
  note("Three receivers run routes. Red defenders chase them. Tap a receiver to throw. The ball takes a moment to get there, so watch out: some look open, then the defender closes in."); head("Level"); choose([[false, "Rookie: open turns green"], [true, "Pro: no green, read the gap"]], pro, v => { pro = v; store.set("rd.pro", v); }, "row two"); head("Who's the quarterback?"); people(false); ctl.append(btn("Hike! 10 plays", run, "go wide")); best(pro ? "defense-pro" : "defense", null, 0, "catches");
  function play() { const o = shuffle([0, 1, 2]), trick = Math.random() < .7, t1 = 700 + rnd(700); return { t0: performance.now(), open: o[0], bait: trick ? o[1] : -1, tb: t1, to: trick ? t1 + 900 + rnd(500) : t1 + rnd(900), sway: Math.random() * 6 }; }
  /** Space between receiver n and the defender, in lights. */
  function gap(p, n, e) { const ease = (a, b, q) => a + (b - a) * Math.max(0, Math.min(1, q)); if (n === p.bait) return e < p.tb + 550 ? ease(2, 5, (e - p.tb) / 200) : ease(5, 1, (e - p.tb - 550) / 280); if (n === p.open) return e < p.to + 1300 ? ease(2, 5, (e - p.to) / 200) : ease(5, 1, (e - p.to - 1300) / 400); return 2 + Math.sin(e / 300 + n) * .6; }
  const spot = (p, n, e) => [4 + n * 8 + Math.sin(e / 550 + n * 2 + p.sway) * 1.2, 10.5 - Math.min(1, e / 2600) * 7];
  function field(p, now, hide) { const e = now - p.t0; wipe(); for (let y = 2; y < H; y += 4) for (let x = 0; x < W; x += 2) set(x, y, [14, 34, 14]); for (let n = 0; n < 3; n++) { const [x, y] = spot(p, n, e), g = gap(p, n, e), s = n === 2 ? -1 : 1; box(Math.round(x) - 1, Math.round(y) - 1, 3, 3, !hide && g > 3.6 ? GREEN : [0, 70, 200]); box(Math.round(x + g * s), Math.round(y) - 1, 1, 3, RED); } if (!p.ball) set(12, 14, ORANGE); }
  function run() { clean(); const who = store.get("me", "Dad"); let n = 0, got = 0, p = play(), msg = 0; say("Play 1 of 10"); hands((k, x, y) => { if (k !== "down" || p.ball || p.over) return; const e = performance.now() - p.t0, d = [0, 1, 2].map(i => { const s = spot(p, i, e); return Math.hypot(s[0] - x, s[1] - y); }), i = d.indexOf(Math.min(...d)); if (d[i] < 5) { p.ball = { n: i, t: performance.now() }; beep(500, .06); } });
    const end = (ok, s) => { p.over = performance.now(); p.ok = ok; if (ok) { got++; yay(); } else nope(); say(s); after(1300, () => { if (++n >= 10) { clean(); party(); say(`${who}: ${got} of 10 caught.`); ctl.append(row("row two", btn("Go again", run, "go"), btn("Change it", defense))); best(pro ? "defense-pro" : "defense", who, got, "catches"); } else { p = play(); say(`Play ${n + 1} of 10. Caught: ${got}`); } }); };
    draw = now => { const at = p.over || now, e = at - p.t0; field(p, at, pro); if (p.ball) { const q = Math.min(1, (at - p.ball.t) / 380), s = spot(p, p.ball.n, e); for (let k = 3; k >= 0; k--) { const r = Math.max(0, q - k * .07); set(12 + (s[0] - 12) * r, 14 + (s[1] - 14) * r, dim([255, 150, 60], 1 - k * .25)); } if (q >= 1 && !p.over) { const g = gap(p, p.ball.n, e); g > 3.2 ? end(true, "Caught it!") : end(false, p.ball.n === p.bait ? "Covered late. Picked off!" : "Covered! Knocked down."); } } else if (e > 4300 && !p.over) end(false, "Sacked! Throw sooner."); if (p.over && !p.ok) for (let x = 0; x < W; x += 2) set(x, 0, RED); if (p.over && p.ok) for (let x = 0; x < W; x++) set(x, 0, (x + Math.floor(now / 80)) % 2 ? GOLD : GREEN); }; }
}

// ---------- BITE! ----------
const FISH = ["..###...#", ".#######.", "########.", ".#######.", "..###...#"];
function lake(now, dip, fishY) { wipe(); for (const [x, y] of [[3, 1], [9, 0], [15, 2], [6, 3]]) set(x, y, [70, 70, 90]); for (const [x, y] of [[21, 0], [22, 0], [20, 1], [21, 1], [22, 1], [23, 1], [21, 2], [22, 2]]) set(x, y, [230, 220, 170]); for (let y = 6; y < H; y++) for (let x = 0; x < W; x++) set(x, y, y > 6 || Math.sin(x * .8 + now / 500) < .3 ? [0, 50 - y * 2, 110 - y * 4] : [40, 120, 200]); for (const [s, y, w] of [[0, 9, 1], [20, 12, -1]]) { const x = ((s + w * now / 450) % 34 + 34) % 34 - 5; box(x, y, 5, 1, [0, 85, 95]); } if (dip != null) { const y = 5 + Math.round(dip); for (let j = 0; j < y - 1; j++) set(12, j, [60, 60, 60]); set(12, y - 1, WHITE); set(12, y, RED); set(12, y + 1, RED); } if (fishY != null) FISH.forEach((r, j) => [...r].forEach((v, i) => { if (v === "#") set(8 + i, fishY + j, i === 2 && j === 1 ? OFF : j < 2 ? [90, 220, 90] : [220, 200, 90]); })); }
function bite() {
  clean(); say("Wait for it…"); draw = now => lake(now, Math.sin(now / 500) * .6); note("Watch the bobber. Little wiggles are just nibbles. When it goes all the way under, tap fast. A faster tap lands a bigger fish."); head("Who's fishing?"); people(false); ctl.append(btn("Cast! 3 tries", () => cast(0, 0), "go wide")); best("bite", null, 0, "inches");
  function cast(n, big) { clean(); const who = store.get("me", "Dad"), t = performance.now(), hit = 2500 + rnd(7000), nibs = [...Array(rnd(4))].map(() => 900 + Math.random() * (hit - 1700)); let done = false, size = 0, t1 = 0, buzzed = false; say(`Cast ${n + 1} of 3. Watch the bobber.`);
    const end = (s, inch) => { done = true; size = inch; t1 = performance.now(); big = Math.max(big, inch); inch ? yay() : nope(); say(s); b.remove(); ctl.append(btn(n < 2 ? "Cast again" : "See the results", () => { if (n < 2) return cast(n + 1, big); clean(); wipe(); if (big) { draw = now => { lake(now, null, 8); text(big, null, 0, GOLD); }; } else draw = now => lake(now, 0); say(big ? `${who}'s biggest: ${big} inches!` : `${who} got skunked.`); ctl.append(row("row two", btn("Fish again", () => cast(0, 0), "go"), btn("Next person", bite))); best("bite", who, big, "inches"); }, "go wide")); };
    const tap = () => { if (done) return; const r = performance.now() - t - hit; if (r < 0) return end("Too soon! You scared it off.", 0); const inch = Math.max(6, Math.min(48, Math.round(46 - (r - 180) / 17 + rnd(5) - 2))); end(`${inch}-inch ${inch < 12 ? "perch" : inch < 20 ? "bass" : inch < 28 ? "walleye" : inch < 36 ? "northern" : "muskie"}!`, inch); };
    const b = btn("Hook it!", null, "wide"); b.style.minHeight = "96px"; b.style.fontSize = "26px"; b.onpointerdown = e => { e.preventDefault(); tap(); }; b.onclick = e => { if (!e.detail) tap(); }; ctl.append(b); hands(k => { if (k === "down") tap(); });
    draw = now => { const e = now - t; if (done) return size ? (lake(now, null, Math.max(8, 14 - (now - t1) / 90)), text(size, null, 0, GOLD)) : lake(now, 0); let d = Math.sin(now / 500) * .4; if (nibs.some(x => e > x && e < x + 180)) d = 1.2; if (e > hit) { d = 3 + Math.sin(now / 60); if (!buzzed) { buzzed = true; beep(1000, .15); if (navigator.vibrate) navigator.vibrate(60); } } lake(now, d); if (e > hit) { text("!", 8, 0, GOLD); text("!", 16, 0, GOLD); } if (e > hit + 1000) end("It got away.", 0); }; }
}

// ---------- CRACK THE CODE ----------
const PEGS = [["Red", RED], ["Orange", [255, 110, 0]], ["Green", GREEN], ["Blue", BLUE], ["Pink", PINK], ["White", WHITE]];
function crack() {
  clean(); say("Four hidden colors. Eight tries."); const d = [[0, 1, 2, 3], [2, 0, 3, 4], [2, 4, 3, 5]]; draw = () => { wipe(); d.forEach((g, i) => line(g, d[2], i)); };
  note("After each guess, look at the dots on the right. White means a right color in the right spot. Yellow means a right color in the wrong spot. The dots aren't in order."); head("Who's cracking it?"); people(false); head("Who hides the code?"); ctl.append(row("row two", btn("The wall", () => run(shuffle([0, 1, 2, 3, 4, 5]).slice(0, 4), true), "go"), btn("A person", hide))); best("crack", null, 0, "tries", true);
  function marks(g, code) { const spot = g.filter((c, i) => c === code[i]).length; return [spot, [0, 1, 2, 3, 4, 5].reduce((s, c) => s + Math.min(g.filter(x => x === c).length, code.filter(x => x === c).length), 0) - spot]; }
  function line(g, code, n) { g.forEach((c, i) => box(1 + i * 4, n * 2, 3, 1, PEGS[c][1])); if (g.length === 4 && code) { const [a, b] = marks(g, code); for (let i = 0; i < a + b; i++) set(18 + i * 2, n * 2, i < a ? WHITE : [255, 200, 0]); } }
  function pad(f, un) { const d2 = el("div", "chips"); PEGS.forEach(([n, c], i) => { const b = btn("", () => f(i), "dot"); b.style.background = css(c); b.style.width = "52px"; b.style.minHeight = "52px"; b.setAttribute("aria-label", n); d2.append(b); }); ctl.append(d2, btn("Take one back", un, "wide")); }
  function hide() { clean(); const code = []; say("Hide the phone! Pick four secret colors."); draw = () => { wipe(); line(code, null, 3); }; pad(c => { if (code.length < 4) code.push(c); if (code.length === 4) { const k = [...code]; clean(); wipe(); say("Hand the phone to the code cracker."); ctl.append(btn("I'm ready to crack it", () => run(k, false), "go wide")); } }, () => code.pop()); }
  function run(code, auto) { clean(); const who = store.get("me", "Dad"), tries = []; let g = []; say("Try 1 of 8" + (auto ? ". No color repeats." : ". Colors can repeat.")); draw = now => { wipe(); tries.forEach((t, i) => line(t, code, i)); if (tries.length < 8) { line(g, null, tries.length); if (now % 800 < 400) box(1 + g.length * 4, tries.length * 2, 3, 1, [60, 60, 70]); } };
    const end = won => { ctl.replaceChildren(); if (won) { yay(); say(`${who} cracked it in ${tries.length}!`); } else { nope(); say("Out of tries. Here's the code."); draw = () => { wipe(); line(code, null, 3); }; } ctl.append(row("row two", btn("Play again", crack, "go"))); if (auto) best("crack", won ? who : null, tries.length, "tries", true); };
    pad(c => { if (g.length >= 4) return; g.push(c); beep(400 + c * 80, .07, "triangle"); if (g.length === 4) { const t = g; tries.push(t); g = []; const [a, b] = marks(t, code); if (a === 4) end(true); else if (tries.length >= 8) end(false); else say(`Try ${tries.length + 1} of 8. Last one: ${a} in the right spot, ${b} in the wrong spot.`); } }, () => g.pop()); }
}

// ---------- SQUISH ----------
function squish() {
  clean(); say("Poke, drag and fling."); const LOOK = { Berry: [PINK, [150, 40, 255], [0, 200, 170]], Sunset: [[255, 60, 60], [255, 150, 0], [255, 40, 140]], Ocean: [[0, 90, 255], [0, 220, 220], [90, 60, 255]], Candy: [[255, 120, 190], [120, 220, 255], [255, 230, 120]] }; let look = store.get("sq", "Berry"), blobs = [], held = {};
  const make = () => { blobs = [...Array(4)].map((_, i) => ({ x: 4 + i * 5.5, y: 4 + rnd(7), vx: rnd(5) - 2, vy: rnd(5) - 2, q: 0, vq: 0, r: 2.3 + Math.random(), c: LOOK[look][i % 3] })); }; make();
  hands((k, x, y, id) => { if (k === "down") { const b = blobs.reduce((m, o) => Math.hypot(o.x - x, o.y - y) < Math.hypot(m.x - x, m.y - y) ? o : m); if (Math.hypot(b.x - x, b.y - y) < 6) { held[id] = { b, x, y }; b.vq = 9; beep(180 + b.r * 40, .18, "sine", .2); if (navigator.vibrate) navigator.vibrate(15); } } else if (k === "move" && held[id]) { held[id].x = x; held[id].y = y; } else if (k === "up" && held[id]) { held[id].b.vq = -8; beep(320, .15, "sine", .15); delete held[id]; } });
  draw = (now, dt) => { for (const k in held) { const h = held[k], b = h.b; b.vx += (h.x - b.x) * 60 * dt; b.vy += (h.y - b.y) * 60 * dt; b.vx *= .82; b.vy *= .82; b.q += (.45 - b.q) * .2; }
    for (const b of blobs) { b.vx *= .992; b.vy *= .992; b.vx += Math.sin(now / 1700 + b.r * 9) * dt * 2; b.vy += Math.cos(now / 1400 + b.r * 7) * dt * 2; b.x += b.vx * dt * 2; b.y += b.vy * dt * 2; if (b.x < 2 || b.x > 22) { b.x = Math.max(2, Math.min(22, b.x)); b.vq += Math.min(8, Math.abs(b.vx) * .6); b.vx *= -.8; } if (b.y < 2 || b.y > 12) { b.y = Math.max(2, Math.min(12, b.y)); b.vq += Math.min(8, Math.abs(b.vy) * .6); b.vy *= -.8; } b.vq += (-140 * b.q - 5 * b.vq) * dt; b.q = Math.max(-.5, Math.min(.6, b.q + b.vq * dt)); }
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) { let t = 0; const c = [0, 0, 0]; for (const b of blobs) { const p = b.r * b.r / (((x - b.x) / (1 + b.q)) ** 2 + ((y - b.y) / (1 - b.q * .8)) ** 2 + .6); t += p; for (let k = 0; k < 3; k++) c[k] += p * b.c[k]; } const a = Math.max(0, Math.min(1, (t - .55) / .5)); px[y * W + x] = a ? c.map(v => Math.min(255, v / t) * a) : OFF; } };
  note("Use more than one finger. There's no score and no way to lose."); head("Colors"); choose(Object.keys(LOOK).map(k => [k, k]), look, v => { look = v; store.set("sq", v); blobs.forEach((b, i) => { b.c = LOOK[v][i % 3]; }); }); ctl.append(btn("Add a blob", () => { if (blobs.length > 7) return say("That's all that fit."); blobs.push({ x: 12, y: 3, vx: rnd(9) - 4, vy: 6, q: 0, vq: 8, r: 1.6 + Math.random() * 1.6, c: LOOK[look][blobs.length % 3] }); }), document.createTextNode(" "), btn("Start over", make));
}

// ---------- READING CAMPFIRE ----------
function campfire() {
  clean(); let mins = store.get("cf.m", 15); say("The fire burns while you read."); const SKY = [[2, 2], [22, 3], [5, 0], [19, 0], [1, 6], [23, 7], [8, 1], [16, 2], [3, 9], [21, 6], [12, 0], [0, 3], [24, 1], [6, 4], [18, 5], [2, 12], [22, 11], [10, 2], [14, 1], [4, 6]];
  function fire(now, heat, stars) { wipe(); const a = now / 1000; for (let x = 0; x < W; x++) { const r = 1 - Math.abs(x - 12) / 8.5; if (r <= 0) continue; const tall = 10.5 * r ** .7 * (.75 + .16 * Math.sin(a * 4.7 + x * 1.3) + .13 * Math.sin(a * 7.3 - x * 2.1)) * heat; for (let u = 0; u <= tall && u < 13; u++) { const h = 1 - u / (tall + .5); set(x, 12 - u, h > .2 ? [255, 40 + 170 * h, 60 * h * h] : [190, 25, 0]); } } for (let x = 5; x < 20; x++) { const glow = heat < .3 ? 60 * (1 + Math.sin(a * 2 + x)) : 0; set(x, 13, x % 4 ? [150 + glow, 55, 0] : [90 + glow, 30, 0]); set(x + (x < 12 ? 1 : -1), 14, x % 3 ? [90, 30, 0] : [150, 55, 0]); } SKY.slice(0, stars).forEach(([x, y], i) => set(x, y, dim(WHITE, .65 + .35 * Math.sin(a * 2 + i)))); }
  const run = (end, len, team) => { clean(); say("Happy reading!"); store.set("cf.on", { end, len, team }); awake(true); const left = el("p"), tell = () => { const m = Math.ceil((end - Date.now()) / 60000); left.textContent = m > 0 ? `About ${m} ${m === 1 ? "minute" : "minutes"} left. Reading: ${team.join(", ")}` : ""; }; tell(); every(5000, tell); ctl.append(left, btn("We're done early", () => finish())); note("The screen should stay on by itself. If it doesn't, turn Auto-Lock off while you read.");
    draw = now => { const p = 1 - (end - Date.now()) / len; if (p >= 1) return finish(); fire(now, p > .92 ? Math.max(.12, (1 - p) / .08) : 1, Math.floor(p * 20) + 1); };
    let once = false; async function finish() { if (once) return; once = true; const got = Math.max(0, Math.min(Math.round(len / 60000), Math.floor((Date.now() - end + len) / 60000 + .02))); store.set("cf.on", null); clean(); draw = now => fire(now, .15, 20); [392, 330, 262].forEach((f, i) => after(i * 350, () => beep(f, .6, "sine", .15))); say(got ? `${got} ${got === 1 ? "minute" : "minutes"} of reading, times ${team.length}.` : "That was under a minute, so it wasn't counted."); ctl.append(btn("Light another fire", campfire, "go wide")); if (got) { try { const t = Date.now(); for (const n of team) await save(`wr|${t}|${n}`, "wallgames", "readlog", n, { m: got, t }); } catch (e) { note("Those minutes didn't save. Check the internet."); } } total(); } };
  async function total() { try { const rows = await load("deck=eq.wallgames&card=eq.readlog&select=person,note&limit=1000"), by = {}; let all = 0; rows.forEach(r => { by[r.person] = (by[r.person] || 0) + r.note.m; all += r.note.m; }); if (all) { head(`Family total: ${all} minutes`); ctl.append(table(Object.keys(by).sort().map(p => [p, by[p] + " min"]))); } } catch (e) {} }
  const on = store.get("cf.on", null); if (on && on.end > Date.now() - 3600000 && Array.isArray(on.team)) return run(on.end, on.len, on.team);
  draw = now => fire(now, 1, 8); head("How long?"); choose([[10, "10 min"], [15, "15 min"], [20, "20 min"], [30, "30 min"]], mins, v => { mins = v; store.set("cf.m", v); }); head("Who's reading?"); people(true); ctl.append(btn("Light the fire", () => run(Date.now() + mins * 60000, mins * 60000, store.get("team", ["Mom"])), "go wide")); total();
}

// ---------- MENU ----------
const GAMES = [
  ["Everyone", "mixed", "🧩", "Mixed Up", "All the lights are in the wrong place. Guess the picture as it clears up. Play on one phone or everyone's.", () => mixedSetup()],
  ["Everyone", "fill", "💡", "Fill the Wall", "Do a set, turn on lights. The whole group uncovers one hidden picture.", fill],
  ["Everyone", "postcard", "🎨", "Postcard", "Draw a picture. Everyone else has to guess it.", postcard],
  ["Nellie and Nash", "eyesup", "👀", "Eyes Up", "Dribble while numbers flash. Add them up.", eyesup],
  ["Nellie and Nash", "buzzer", "🏀", "Buzzer Beater", "Swipe to shoot, or use it as a shot clock at a real hoop.", buzzer],
  ["Nellie", "squish", "🫧", "Squish", "Glowing blobs to poke, drag and fling.", squish],
  ["Nash", "defense", "🏈", "Read the Defense", "Throw to the receiver who's really open.", defense],
  ["Nash", "bite", "🎣", "Bite!", "Don't fall for the nibbles.", bite],
  ["Nash", "crack", "🔐", "Crack the Code", "Four hidden colors, eight tries.", crack],
  ["Logan", "flags", "🌍", "Flag Night", "Mixed-up flags of 36 countries. The winner picks dinner.", () => mixedSetup("Flags")],
  ["Logan", "campfire", "🔥", "Reading Campfire", "The fire burns while everyone reads.", campfire],
];
let group = ""; for (const [g, id, icon, name, about] of GAMES) { if (g !== group) { group = g; $("games").append(el("h2", "", g)); } const b = btn("", () => { location.hash = id; }, "g" + (id === "mixed" ? " top" : "")); b.append(el("i", "", icon), el("b", "", name), el("small", "", about)); $("games").append(b); }
let menuY = 0;
function route() { const g = GAMES.find(x => x[1] === location.hash.slice(1)); if (!$("menu").hidden) menuY = scrollY; clean(); awake(false); wipe(); $("menu").hidden = !!g; $("room").hidden = !g; say(""); document.title = g ? g[3] : "Light wall games"; if (g) { $("name").textContent = g[2] + " " + g[3]; scrollTo(0, 0); awake(true); g[5](); } else scrollTo(0, menuY); }
if (location.hash.length > 1) { const h = location.hash; history.replaceState(null, "", location.pathname + location.search); history.pushState(null, "", h); }   // so Back goes to the list of games
addEventListener("hashchange", route); loadPosts().catch(() => {}); route(); requestAnimationFrame(tick);
