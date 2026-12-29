// The 8 skills and the Sheet categories in each. Used by the kids' drills (pick.js) and the videos page (drills.js).
(function () {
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
  window.DrillGroups = { GROUPS, groupOf };
})();
