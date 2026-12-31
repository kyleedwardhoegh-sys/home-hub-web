// Pictures for the wall games, all 25 x 15 lights. Flags are drawn here; the rest are the phone's own emoji shrunk to 15 lights tall.
// PICS.list = [{key, name, cat, tags}], PICS.get(key) = 375 [r,g,b] colors.
(function () {
  const W = 25, H = 15, S = 8;
  const C = { r: "#e00020", w: "#dcdcdc", b: "#0032c8", n: "#001e8c", g: "#009a3c", y: "#ffcd00", o: "#ff6a00", k: "#26262c", s: "#3aa0ff", t: "#00a8b4", m: "#8c0030" };
  const R = (g, c, x, y, w, h) => { g.fillStyle = C[c] || c; g.fillRect(x * S, y * S, w * S, h * S); };
  const P = (g, c, ...p) => { g.fillStyle = C[c]; g.beginPath(); p.forEach(([x, y]) => g.lineTo(x * S, y * S)); g.fill(); };
  const O = (g, c, x, y, r) => { g.fillStyle = C[c]; g.beginPath(); g.arc(x * S, y * S, r * S, 0, 7); g.fill(); };
  const L = (g, c, w, a, b) => { g.strokeStyle = C[c]; g.lineWidth = w * S; g.beginPath(); g.moveTo(a[0] * S, a[1] * S); g.lineTo(b[0] * S, b[1] * S); g.stroke(); };
  const star = (g, c, x, y, r) => P(g, c, ...[...Array(10)].map((_, i) => { const a = i * Math.PI / 5 - Math.PI / 2, d = i % 2 ? r * .42 : r; return [x + Math.cos(a) * d, y + Math.sin(a) * d]; }));
  const bits = (g, c, x, y, rows) => rows.forEach((row, j) => [...row].forEach((v, i) => { if (v === "#") R(g, c, x + i, y + j, 1, 1); }));
  const h = (...c) => g => c.forEach((k, i) => R(g, k, 0, i * H / c.length, W, H / c.length));
  const v = (...c) => g => c.forEach((k, i) => R(g, k, i * W / c.length, 0, W / c.length + .1, H));
  const nordic = (bg, a, b) => g => { R(g, bg, 0, 0, W, H); const p = b ? [[a, 5], [b, 1.9]] : [[a, 3]]; p.forEach(([c, w]) => { R(g, c, 9.5 - w / 2, 0, w, H); R(g, c, 0, 7.5 - w / 2, W, w); }); };
  const FLAGS = [
    ["France", "bwr", v("b", "w", "r")], ["Italy", "gwr", v("g", "w", "r")], ["Ireland", "gwo", v("g", "w", "o")], ["Belgium", "kyr", v("k", "y", "r")],
    ["Nigeria", "gw", v("g", "w", "g")], ["Peru", "rw", v("r", "w", "r")], ["Mexico", "gwr", g => { v("g", "w", "r")(g); g.fillStyle = "#8a5a20"; g.fillRect(11 * S, 6 * S, 3 * S, 3 * S); R(g, "g", 11, 9, 3, 1); }],
    ["Germany", "kry", h("k", "r", "y")], ["Netherlands", "rwb", h("r", "w", "b")], ["Austria", "rw", h("r", "w", "r")], ["Hungary", "rwg", h("r", "w", "g")], ["Ukraine", "by", h("s", "y")], ["Poland", "wr", h("w", "r")],
    ["Colombia", "ybr", h("y", "y", "b", "r")], ["Spain", "ry", h("r", "y", "y", "r")], ["Thailand", "rwb", h("r", "w", "n", "n", "w", "r")],
    ["Argentina", "swy", g => { h("s", "w", "s")(g); O(g, "y", 12.5, 7.5, 1.6); }],
    ["Norway", "rwb", nordic("r", "w", "n")], ["Iceland", "bwr", nordic("b", "w", "r")], ["Sweden", "by", nordic("b", "y")], ["Denmark", "rw", nordic("r", "w")], ["Finland", "wb", nordic("w", "b")],
    ["Japan", "wr", g => { R(g, "w", 0, 0, W, H); O(g, "r", 12.5, 7.5, 4.5); }],
    ["Brazil", "gyb", g => { R(g, "g", 0, 0, W, H); P(g, "y", [1, 7.5], [12.5, .6], [24, 7.5], [12.5, 14.4]); O(g, "n", 12.5, 7.5, 3.5); L(g, "w", .9, [9.4, 6.6], [15.6, 8.4]); }],
    ["Switzerland", "rw", g => { R(g, "r", 0, 0, W, H); R(g, "w", 11, 3, 3, 9); R(g, "w", 8, 6, 9, 3); }],
    ["Greece", "bw", g => { for (let i = 0; i < 9; i++) R(g, i % 2 ? "w" : "b", 0, i * H / 9, W, H / 9 + .1); R(g, "b", 0, 0, 9, 8.3); R(g, "w", 4, 0, 1, 8.3); R(g, "w", 0, 4, 9, 1); }],
    ["Jamaica", "gyk", g => { R(g, "g", 0, 0, W, H); P(g, "k", [0, 0], [12.5, 7.5], [0, 15]); P(g, "k", [25, 0], [12.5, 7.5], [25, 15]); L(g, "y", 2.4, [0, 0], [25, 15]); L(g, "y", 2.4, [25, 0], [0, 15]); }],
    ["Czechia", "wrb", g => { h("w", "r")(g); P(g, "b", [0, 0], [12, 7.5], [0, 15]); }],
    ["The Bahamas", "tyk", g => { h("t", "y", "t")(g); P(g, "k", [0, 0], [10, 7.5], [0, 15]); }],
    ["Cuba", "bwr", g => { h("b", "w", "b", "w", "b")(g); P(g, "r", [0, 0], [12, 7.5], [0, 15]); star(g, "w", 4, 7.5, 2.6); }],
    ["Chile", "wrb", g => { h("w", "r")(g); R(g, "b", 0, 0, 8, 7.5); star(g, "w", 4, 3.8, 3); }],
    ["Vietnam", "ry", g => { R(g, "r", 0, 0, W, H); star(g, "y", 12.5, 7.8, 5.4); }],
    ["Turkey", "rw", g => { R(g, "r", 0, 0, W, H); O(g, "w", 9.5, 7.5, 4.6); O(g, "r", 11.2, 7.5, 3.7); star(g, "w", 16.5, 7.5, 2.6); }],
    ["Canada", "rw", g => { R(g, "w", 0, 0, W, H); R(g, "r", 0, 0, 6, H); R(g, "r", 19, 0, 6, H); bits(g, "r", 7, 2, [".....#.....", "....###....", "..#.###.#..", "..#######..", "#.#######.#", "###########", ".#########.", "..#######..", ".#########.", ".....#.....", ".....#....."]); }],
    ["United States", "rwb", g => { for (let i = 0; i < 13; i++) R(g, i % 2 ? "w" : "r", 0, i * H / 13, W, H / 13 + .1); R(g, "n", 0, 0, 11, 8); for (let y = 1; y < 8; y += 2) for (let x = 1 + (y >> 1) % 2; x < 11; x += 2) R(g, "w", x, y, 1, 1); }],
    ["United Kingdom", "bwr", g => { R(g, "n", 0, 0, W, H); [["w", 3], ["r", 1.1]].forEach(([c, w]) => { L(g, c, w, [0, 0], [25, 15]); L(g, c, w, [25, 0], [0, 15]); }); R(g, "w", 10, 0, 5, H); R(g, "w", 0, 5, W, 5); R(g, "r", 11, 0, 3, H); R(g, "r", 0, 6, W, 3); }],
  ];
  const NAVY = "#001f5c", TEAL = "#004a50", PLUM = "#3a0a55", PINE = "#003c1c";
  const EMOJI = {
    Food: [NAVY, "🍕 Pizza,🍔 Hamburger,🍩 Donut,🍉 Watermelon,🍓 Strawberry,🍌 Banana,🌮 Taco,🍦 Ice cream cone,🧁 Cupcake,🥑 Avocado,🍍 Pineapple,🥕 Carrot,🌽 Corn,🍟 French fries,🍪 Cookie,🍳 Fried egg"],
    Animals: [PINE, "🐼 Panda,🦊 Fox,🐷 Pig,🐧 Penguin,🐢 Turtle,🐙 Octopus,🦋 Butterfly,🐝 Bee,🐶 Dog,🦁 Lion,🐘 Elephant,🦉 Owl,🐮 Cow,🦒 Giraffe,🐰 Rabbit"],
    Sports: [PLUM, "🏀 Basketball,🏈 Football,🏐 Volleyball,⚽ Soccer ball,⚾ Baseball,🎾 Tennis ball,🏆 Trophy,🥇 Gold medal,🎳 Bowling,🥊 Boxing glove,🎣 Fishing pole,🛹 Skateboard,⛳ Golf,🎯 Dartboard"],
    Beach: [TEAL, "🌴 Palm tree,🌞 Sun,🐚 Seashell,⛵ Sailboat,🦀 Crab,🐊 Alligator,🌊 Wave,⛱️ Beach umbrella,🐠 Tropical fish,🐬 Dolphin,🦩 Flamingo,🦈 Shark,🌅 Sunrise,🍹 Tropical drink,🩴 Flip-flop"],
    Things: [NAVY, "🎸 Guitar,🚀 Rocket,🎈 Balloon,🎁 Present,⛄ Snowman,🎄 Christmas tree,🌈 Rainbow,👻 Ghost,☂️ Umbrella,🔑 Key,⏰ Alarm clock,🚗 Car,✈️ Airplane,🎩 Top hat"],
  };
  const list = FLAGS.map(([name, tags]) => ({ key: "f:" + name, name, cat: "Flags", tags }));
  for (const cat in EMOJI) for (const s of EMOJI[cat][1].split(",")) { const i = s.indexOf(" "); list.push({ key: "e:" + s.slice(0, i), name: s.slice(i + 1), cat, tags: "", emoji: s.slice(0, i), bg: EMOJI[cat][0] }); }

  const memo = {};
  function get(key) {
    if (memo[key]) return memo[key];
    const it = list.find(p => p.key === key); if (!it) return null;
    const c = document.createElement("canvas"); c.width = W * S; c.height = H * S; const g = c.getContext("2d", { willReadFrequently: true }), px = [];
    if (it.emoji) {
      g.fillStyle = it.bg; g.fillRect(0, 0, c.width, c.height); g.fillStyle = "#fff"; g.textAlign = "center"; g.textBaseline = "alphabetic";
      let size = 100; g.font = size + 'px "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif';
      let m = g.measureText(it.emoji), tall = m.actualBoundingBoxAscent + m.actualBoundingBoxDescent || 110; size = size * c.height / tall * .99;
      g.font = size + 'px "Apple Color Emoji","Segoe UI Emoji","Noto Color Emoji",sans-serif'; m = g.measureText(it.emoji);
      g.fillText(it.emoji, c.width / 2, (c.height + m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2);
    } else FLAGS.find(f => f[0] === it.name)[2](g);
    const d = g.getImageData(0, 0, c.width, c.height).data;
    for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
      if (!it.emoji) { const i = ((y * S + S / 2) * c.width + x * S + S / 2) * 4; px.push([d[i], d[i + 1], d[i + 2]]); continue; }
      const t = [0, 0, 0]; for (let a = 0; a < S; a++) for (let b = 0; b < S; b++) { const i = ((y * S + a) * c.width + x * S + b) * 4; t[0] += d[i]; t[1] += d[i + 1]; t[2] += d[i + 2]; }
      px.push(t.map(n => Math.round(n / S / S)));
    }
    return memo[key] = px;
  }
  window.PICS = { list, get, cats: ["Flags", ...Object.keys(EMOJI)] };
})();
