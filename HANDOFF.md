# Home Hub — Workout Tracker: Handoff & Template Doc

Paste this whole file into a new Claude Code conversation to resume work on this project, or to bootstrap a new project (e.g. a football practice planner) using the same pattern. It's split into a **reusable template** section (architecture + hard-won gotchas, generic to any similar project) and a **this-project-specifics** section (family/app details unique to the workout tracker).

---

## Part 1: The Reusable Pattern

**When this pattern fits:** an "admin" (parent, coach, teacher) enters structured plans/assignments into a spreadsheet, and "users" (kids, players, students) interact with a simple, touch-friendly web app to view their stuff and mark things done — with no login friction for the users.

**Architecture:**
1. **Google Sheet** — source of truth. The admin edits it directly; it's the only "database."
2. **Google Apps Script**, deployed as a public web app (Deploy → Web app, "Who has access: Anyone") — a free, serverless JSON API in front of the sheet. `doGet` reads, `doPost` writes. No login needed for end users because the web app itself runs under the sheet owner's permissions.
3. **Static HTML/CSS/JS frontend** — no framework, no build step, no npm dependencies. Talks to the Apps Script URL directly via `fetch()`. Deliberately dependency-free so it's trivial to iterate on and trivial to host anywhere.
4. **GitHub Pages** — free hosting for the static frontend, reachable from any device/network (not just the home WiFi), auto-deploys on `git push`.
5. **Local PowerShell static server** (`serve.ps1`, using `System.Net.HttpListener`) — for testing on the dev machine before pushing, used because this Windows machine has neither Python nor Node installed.

**Why this pattern over "just build an app with a real backend":** zero hosting cost, zero server to maintain, the admin already knows how to use a spreadsheet, and a static frontend can be hosted anywhere (GitHub Pages, Netlify, etc.) or run locally in kiosk mode with zero changes.

### Gotchas learned the hard way (apply these from day one next time)

1. **Apps Script Web App responses are always a redirect.** Both `doGet` and `doPost` requests to the `/exec` URL return a `302` to a one-time `script.googleusercontent.com/.../echo?...` URL that carries the actual body. Browsers' `fetch()` follow this transparently — no special handling needed in app code. But `curl -L` on a **POST** breaks (curl re-issues the redirect as a bodyless GET, which 411s) — the original write already succeeded server-side before the redirect though, so this is only a testing artifact. To test POSTs with curl, don't use `-L`; read the `Location` header and `curl` it separately if you need the response body.
2. **POST body must be `Content-Type: text/plain`, not `application/json`.** Apps Script's `doPost` doesn't handle CORS preflight, so a `application/json` fetch (which triggers a preflight) fails cross-origin. `text/plain` keeps it a CORS "simple request." The script should still do `JSON.parse(e.postData.contents)` regardless of the declared type — this works fine.
3. **Redeploy by editing the existing deployment**, not creating a new one: Deploy → Manage deployments → pencil icon → Version: "New version" → Deploy. This keeps the `/exec` URL stable so the frontend never needs to change. Creating a fresh deployment mints a new URL.
4. **CSS `[hidden]` trap:** the `hidden` HTML attribute sets `display:none` via the browser's default stylesheet, but *any* author CSS rule that sets `display` on that same element (e.g. `.overlay { display:flex }`) silently overrides it — author styles always beat user-agent styles, regardless of selector specificity. Fix once, globally: `[hidden] { display: none !important; }`. (This caused a real bug here: a result-entry popup rendered permanently open and blocked all taps.)
5. **fetch() caching:** GET requests to a fixed URL can get cached by the browser even when you expect fresh data after a write. Defensively add a cache-busting query param (`_t=Date.now()`) and `{ cache: "no-store" }` on any GET that needs to reflect a just-made change.
6. **"Assign the same thing to multiple people" → expand server-side, not client-side.** When a single sheet row needs to apply to more than one user (e.g. a shared workout for both kids), have the Apps Script expand it into one virtual record per person when serving `GET`, rather than encoding multi-person state in one row. Keeps the frontend, and each person's completion state, blissfully independent.
7. **Put "is this done" state on the same row you're already reading, not a separate cross-referenced log/history tab.** A cross-tab join on date/kid/exercise is exactly the kind of thing that silently breaks (timezone normalization, matching edge cases). Keep an append-only log *only* for genuine history (e.g. progress-over-time charts) — never as the live source of truth for "current status." Real bug here: completion status briefly worked, then appeared to revert — root-caused to fragile cross-tab matching, fixed by moving "done" onto per-person columns on the assignment row itself, which is also directly user-editable (a checkbox in the sheet) as a bonus.
8. **Dev machine has no Python or Node.** Use a small PowerShell script with `System.Net.HttpListener` for local static serving (see `serve.ps1` in this repo — copy it verbatim for a new project). Use the GitHub CLI (`gh`) for repo creation/auth/Pages setup: `winget install --id GitHub.cli`, then it's at `C:\Program Files\GitHub CLI\gh.exe` (not on PATH in already-open shells — use the full path or `export PATH="/c/Program Files/GitHub CLI:$PATH"` in Bash).
9. **`gh auth login --web` needs a real human.** Run it in the background, read its output for the one-time code + URL, relay both to the user in chat, and it completes on its own once they authorize in a browser — don't try to script around that step.
10. **Creating a public repo / pushing code gets blocked by Claude Code's auto-mode classifier by default** (it's a "visible to others" action) — expect to explicitly confirm repo visibility (public/private) with the user before it'll proceed.
11. **Git identity isn't preset on a fresh machine** — `git config user.email` / `user.name` need to be set (scoped to the repo, not `--global`, unless told otherwise) before the first commit.
12. **CRLF warnings on `git add` are harmless** on Windows (`core.autocrlf` doing its job) — don't chase them.

### Recommended file layout for a new project using this pattern

```
project-root/
  index.html          — single page, JS-driven view switching, no router
  styles.css           — mobile-first, big touch targets (~88px min), CSS vars for theme colors
  app.js                — API_BASE constant, apiGet/apiPost wrappers, view logic
  manifest.json         — PWA manifest so it can be "Added to Home Screen" on phones
  icon.svg              — simple inline SVG icon, referenced by manifest
  serve.ps1             — local static server (copy verbatim)
  apps-script/
    backend.gs           — the Apps Script source, kept in git as the reference copy
                            (the *live* copy lives in the Sheet's Extensions → Apps Script editor —
                            these can drift; always paste the git version in fresh before editing)
  HANDOFF.md            — this document, kept up to date as the project evolves
```

---

## Part 2: This Project's Specifics (Nash & Nellie Workout Hub)

**What it is:** a touchscreen (43" Elo, wall-mounted, portrait or landscape) + phone/iPad web app where Kyle's kids Nash and Nellie see their daily assigned workouts (with embedded YouTube demo videos), mark them complete, log measurable results (weight/distance/time), and see progress charts over time. First module of a larger planned "family home hub."

**Family context** (for tone/design decisions, not app logic): Kyle (civil engineer), wife Logan (4th grade teacher), daughter Nellie (b. 2014-02-17, basketball/volleyball), son Nash (b. 2015-10-01, basketball/football/baseball). Maple Grove, MN.

**Live URLs:**
- Public app (canonical, migrated from GitHub Pages 2026-08-22): https://home-hub-web-hoegh-home.vercel.app/
  — Vercel project under the `hoegh-home` team, auto-deploys on push to `main`;
  Deployment Protection is off so it's reachable without a Vercel login.
- Source repo: https://github.com/kyleedwardhoegh-sys/home-hub-web (public, still auto-deploys to Pages too, but that URL is no longer canonical — nothing points to it anymore)
- Google Sheet: https://docs.google.com/spreadsheets/d/1MNiMRR4itYS7FSJxK9lhtrreH29eDBCM-cPJMWmSyMk/edit
- Apps Script web app (API): `https://script.google.com/macros/s/AKfycbyyOY00079KTcqhRtuoE_W_OhRTZGlsHgfSTgryrTl3ZzsVFHwiA54bJ55hu7qChYyxGQ/exec`
- Local clone: `C:\Users\Owner\source\repos\HomeHub-Web`

**Sheet structure (3 tabs):**
1. **Exercise Library** — Exercise Name, YouTube Link, Category (Strength/Explosiveness/Quickness/Sports-Specific/Foundational), Result Type (None/Weight/Distance/Time).
2. **Daily Assignments** — Date, Kid (Nash/Nellie/**Both**), Exercise Name (dropdown from Library), Sets, Reps, **Nash Done**, **Nash Result**, **Nellie Done**, **Nellie Result**. The last 4 columns are the live, per-kid, manually-editable completion status — added after the original 5-column version to fix a completion-tracking bug (see gotcha #7 above) and to let Kyle override status by hand.
3. **Completion Log** — Date, Kid, Exercise Name, Done, Result Value, Completed At. Append-only history, feeds the per-exercise progress charts only. Not the source of truth for "is this done right now" (that's Daily Assignments now).

**API contract** (`apps-script/workout_hub_backend.gs`):
- `GET ?action=getAssignments&date=YYYY-MM-DD` (date optional, defaults today) → today's assignments, "Both" rows expanded per-kid, `done`/`resultValue` read live from the Daily Assignments row.
- `GET ?action=getLibrary` → full exercise library.
- `GET ?action=getProgress&kid=X&exercise=Y` → time-series from Completion Log for charting.
- `POST {action:"markComplete", date, kid, exercise, resultValue}` → sets the Daily Assignments row's per-kid Done/Result columns AND appends/updates Completion Log.

**Frontend features built so far:**
- Kid-select screen → today's workout cards (thumbnail, tap-to-expand inline YouTube embed, sets×reps).
- Explicit empty-circle "mark complete" tap target per card (was a real bug: originally rendered with no icon at all when incomplete, effectively invisible).
- On-screen number pad (not the OS keyboard) for logging Weight/Distance/Time results, since this is a wall-kiosk with no physical keyboard.
- Completion celebration animation (checkmark pop).
- Per-exercise progress view: hand-rolled SVG line chart for numeric result types, a completion-count message for checkbox-only (`resultType: None`) exercises.
- Add-to-Home-Screen support (manifest.json) for phone/iPad use outside the house.

**Abandoned side-branch (removed):** `HomeHubSolution\HomeHubApp` was an earlier (2026-01-19) native WinUI 3 (C#/XAML) attempt at a home hub with placeholder tiles. Explicitly abandoned in favor of the web-app approach on 2026-08-08, and deleted from disk on 2026-08-22 (it was never under version control, so there's nothing to restore). The web-app pattern below is the only path forward — nothing to resurrect.

**Not yet built (known next steps for this project specifically):**
- Kiosk-mode launcher (Chrome/Edge `--kiosk` pointed at the served app, ideally auto-starting on boot).
- The vertical/horizontal Windows display-rotation switching helper Kyle originally asked about.
- Any other planned hub modules (calendar was floated as the next "win" after this one, since Google Calendar is the family's existing scheduling tool).

### v2: Training Hub (the site root since 2026-10-13)

Replaces both the v1 daily-assignment flow and the short-lived claude.ai "Hoegh Shot Lab" artifact (a private claude.ai page that couldn't be shared with Nash's friends Titus and Tatum without them having Claude accounts). Built at `/training/`, then promoted to the site root the same day (Kyle: the original homepage is obsolete). The v1 frontend files were deleted (they're in git history before commit "Make the Training Hub the homepage"); `training/index.html` and `training/app.js` are now tiny forwarders to `/` so old links and any screen still on the old page land on the root. The v1 API actions (`getAssignments`, `markComplete`, …) and v1 Sheet tabs still exist; home-hub-dashboard still polls `getAssignments` for its per-kid workout panel and celebration, which is now stale — flagged to Kyle, not yet changed.

**Model:** no Day 1/Day 2 and no per-date assignments. Each player has up to three tracks every day (Morning = garage, no hoop; After School = at a hoop; Night = no hoop). Each track is a standing menu of **Must-dos** plus **Pick any** options. Every checked **set** is an **achievement** (shown to the kids as achievements; the code still calls them points) and partial work always counts. Each track opens with an **Up next** card (one giant Done button that walks the must-do sets in order, with Skip for now); tabs show "N to do". Pick-any options are regrouped in the frontend (`FOCUS` in app.js) as Shooting, Jump Rope, Dribbling first, then More (lifting, agility, explosive, etc.). Points feed a **weekly fuse** (resets Monday) and a **Big prize** (counts from its start date). Each player picks a **bomb** (fuse burns toward the bomb, BOOM + prize card at 0) or a **thermometer** (fills to the top); the choice is saved to the Players tab.

**Sheet tabs (created by `setupV2()`, safe to re-run, never touches v1 tabs):**
- **Players** — Player, Tracks (comma list), Visual (Bomb/Thermometer), Theme (nellie/nash/titus/tatum), Active. Titus and Tatum are seeded Night-only and Active = FALSE.
- **Activity Library** — ID, Name, Category, Tracks, Sets, Per Set, Set Labels (`|`-separated, one per set), Points Per Set, Video, Cue, Result (Makes/Time/Distance/Weight or blank), Result Of, Source, Active. Seeded with Dunn Ground Up drills (with his video links), Dave Love drills built from Nellie's 2026-10-07 shot report, the 6:30 AM garage routine, bodyweight lifting, dribbling, and the whole v1 Exercise Library migrated with mapped categories (IDs `X1…`).
- **Track Plan** — Player (`All` or a comma list), Track, Activity (an ID, or `Category: X` to list every active activity in that category whose Tracks include this track), Type (Must-do/Option), Order, Active. Editing this tab is how Kyle changes what the kids see; no per-day data entry.
- **Set Log** — Key (`date|player|track|activityId|set`), Date (plain text YYYY-MM-DD), Player, Track, Activity ID, Set (0 = a result row), Points, Result, Done, Updated At. Upserted by key via TextFinder, so unchecking flips Done rather than deleting history.
- **Prizes** — Player (`All` or a name; a player-specific row wins), Type (Weekly/Big), Prize, Target Points, Start Date (plain text), Note. The latest row whose start date has passed is the current one; add a new row to set the next prize.

**API additions** (same `/exec` URL, v1 actions untouched): `GET getPlayers`, `GET getHub&player=X&date=YYYY-MM-DD` (tracks with expanded categories, today's done-sets and results, points today/week/big/lifetime, current prizes, result history), `POST toggleSet {date, player, track, activity, set, done}`, `POST setResult {…, result}`, `POST setVisual {player, visual}`. Writes take a script lock.

**Frontend notes:** optimistic UI (points and the fuse move instantly; POSTs go through a sequential queue with a toast on failure); refreshes from the Sheet every 60s when idle; if the backend doesn't know the v2 actions it falls back to a clearly bannered **preview mode** with demo data and saves nothing. URL params: `?p=Titus` locks the screen to one player (for friends' links), `?track=night` opens a track, `?pick` shows the player picker instead of resuming the last player, `?demo` forces preview mode (sample data, no writes; use it for testing now that the live Sheet is connected).

**Install steps (Kyle):** paste `apps-script/workout_hub_backend.gs` over the Sheet's Apps Script → run `setupV2` → run `v2ImportShotLabBaselines` (Oct 7 test scores) → Deploy → Manage deployments → edit → New version (keeps the `/exec` URL, gotcha #3).

**Next:** Titus/Tatum (flip Active, share `https://home-hub-web-hoegh-home.vercel.app/?p=titus`), printable week sheets, result charts from `history`, switch home-hub-dashboard's workout panel from v1 `getAssignments` to v2 `getHub`.

---

## Part 3: Using This as a Template for the Football Practice Planner

Likely mapping (confirm specifics with Kyle when that project starts, don't assume):
- **Admin** = Kyle (coach) plans practices/drills in a Google Sheet (e.g. a Practice Plan Library tab + a Daily/Weekly Schedule tab, mirroring Exercise Library + Daily Assignments here).
- **Users** = players (or parents) view the day's practice plan, drill videos, maybe check in/mark attendance — mirrors the kid-select → today's-cards → mark-complete flow here.
- Reuse verbatim: `serve.ps1`, the manifest.json/PWA pattern, the CSS `[hidden]` fix, the cache-busting `apiGet` wrapper, the git/GitHub Pages deploy workflow, the "Both"-style server-side expansion idea if a drill applies to a whole position group rather than one player.
- Don't assume: the exact sheet columns, category lists, or result-type concept — those are workout-specific and should be redesigned around what a practice plan actually needs (periods/time blocks, drill duration, equipment, position groups, etc.) rather than copy-pasted.
- Start a fresh repo/sheet/Apps Script project rather than extending this one — separate concerns, separate deployments, even though the code will look structurally similar at first.

## Where things live

- Code, CLAUDE.md files, git → the repo folders on this PC
  (C:\Users\Owner\source\repos\*), worked on in VS Code.
- Input files and instructional docs for any Home Hub project →
  Google Drive, "Claude Tools & Instructions" folder (a subfolder
  per project, plus "Instructions & Guides" for reference docs).
- Live app data (Sheets) → unmoved, wherever they already were
  (e.g. "2026 Team Hoegh/Barber 2034", "Nellie/Nash Training").
- Don't assume Drive files are automatically visible — if a file's
  needed and not attached, ask Kyle to point to it or attach it.

**Calendar strip (2026-10-13):** `getHub` returns `events` (today + tomorrow, max 8) shown as chips under the player's name. Display only, never added to tracks. Shows everything (title, time, location, up to 16) from Kyle, Logan, Family, Crossbar and both OMGBA team calendars; Kyle chose this on 2026-10-13 knowing the API URL is public. Only players with a non-empty Players `Calendars` column get the strip, so friends (Titus, Tatum) never see family events. Cached 10 minutes per player per day. Needs Calendar permission (`v2SetupCalendars`) and a new deployment version.

**Navigation (2026-10-13, Kyle: "always have back / home / exit full screen buttons on every page"):** a sticky top bar with **Back** (closes an open video or BOOM card first, then hub → player picker, else browser back), **Home** (player picker, or the locked player's own page for `?p=` friend links) and **Full screen / Exit full screen** (Fullscreen API; only shown where the browser supports it, so not on iPhone). On the kitchen kiosk the dashboard links add `?kiosk=1`: the bar is hidden there because home-hub-dashboard's native corner pills (Back top-right, Home bottom-left, Exit bottom-right) cover every page, and the header and sticky tabs get right/bottom padding so the pills don't cover content.

**Easy must-dos + drill feedback (2026-10-14).** Kyle: build the habit first. `v2EasyMustDos()` (run once) sets Morning must-dos to a ~5–10 minute Billy Clapper set (BC1 wraps, BC2 fundamentals ×2 sets, M3 pound/cross, BC4 chop, BC7 two-ball ×2 sets), Night to D1 Ball Raises / D2 1-2-Thru / D3 Shoot the Line at 2 sets each, and After School to **no must-dos** (everything an option). Everything that was a must-do stays available as an option. Track Plan gained an optional **Sets** column: on a row naming one activity it overrides that drill's set count on that track (labels are trimmed to match), without touching the library. The first time a player finishes every set of a drill, the app asks **minutes** (1–30+) and **difficulty (1–10)**; answers upsert into the **Drill Feedback** tab (one row per player + activity, created on demand), and `getHub` returns `feedback` so it asks only once. Skipping asks again next visit. Point values are still the Activity Library's **Points Per Set**, for Kyle to set from that feedback.

**Speed (2026-10-14).** Measured: Vercel static files ~0.2 s; every Apps Script call 1.5–5.6 s, and that was nearly all the lag (opening a kid made two calls in a row). Changes, all read-path only, with saving untouched: (1) each kid's last hub is kept in `localStorage` (`training.hub.<Name>`, used only if its `date` is today) and shown instantly, then replaced by a fresh fetch; (2) `getPlayers` and the kid's `getHub` start in parallel, and the player list is cached too; (3) the player picker pre-loads every kid's hub (if the saved copy is older than 60 s); (4) `fetchHub` de-duplicates in-flight requests; (5) **reliability fix:** a fresh hub (startup or the 60 s refresh) is applied only if no tap happened since the request started and nothing is waiting to save (`canApply`). Before this, a tap during a slow refresh could briefly vanish from the screen. Measured with live data: a cold open shows tracks in ~5.8 s, a repeat open in 0.1 s. A future, larger win would be making `getHub` cheaper, since it reads the whole Set Log on every call and that grows daily.

**Loading reliability (2026-10-14).** Kyle saw "Loading Nellie's training / list" struggle. Causes found: (1) any failed or timed-out Apps Script call left the page on "Loading…" forever (no retry), with empty prize boxes that looked broken; (2) a failed `getPlayers` at startup silently fell into **preview mode**, where taps are not saved; (3) cold loads waited for `getPlayers` before even starting `getHub`. Fixes: `apiGet` has a 25 s timeout and turns network failures and Google's HTML error pages into `{error:"network"}`; `apiGetRetry` retries those 3 times (0 / 1.5 / 4 s); `openPlayer` keeps retrying with a spinner ("Still loading… trying again automatically") until it loads, and a newer navigation cancels the loop (`S.openToken`); while loading, the prize zone, tabs and calendar are hidden (`#view-hub.loading`); startup retries `getPlayers` indefinitely on network errors and only uses preview mode for `?demo` or a backend without v2; with `?p=Name` the kid's `getHub` starts in parallel even without a saved player list. Measured: cold open 3.7 s (was 5.8 s, with a 22.7 s spike after a redeploy), repeat open 0.1 s.

### Backend Sheet cache (2026-10-14)
- `v2Data()` caches Players / Activity Library / Track Plan / Prizes rows in CacheService (`v2data|<gen>`, 10 min). Dates are stored as YYYY-MM-DD text; all readers go through `v2Ymd`, so output is identical.
- The cache is invalidated by bumping `v2gen`: the `onEdit(e)` simple trigger (any manual Sheet edit), `v2SetVisual`, and the end of every setup function (`v2BumpCache()`).
- Set Log is never cached, so check-offs are always live. Drill Feedback IDs are cached under `v2fb`, which is cleared on `setFeedback` and on any bump.
- `getHub` now also returns `players`. The app saves it to `training.players`, and on a cold `?p=` start it uses whichever arrives first, getHub or getPlayers.
- Verified with a mock harness (old and new backend on the same mock Sheet): output was identical, and a warm getHub reads 1 tab instead of 6.
- If the Sheet ever looks stale, any edit in the Sheet (even retyping a cell) clears the cache, and it expires after 10 minutes anyway.

## v3: fast database (Supabase), 2026-10-14

**Why:** each Apps Script call costs 2–5 s of Google overhead, even when it's cached. With Supabase, reads and writes take about 0.2 s. The Sheet is still where Kyle edits everything.

**Flow**
- **Sheet → database (the plan).** `v3Tick` runs every minute. If `v2gen` changed (from the simple `onEdit`, the installable `onChange` → `v3OnChange`, `v2SetVisual`, or the setup functions), `v3Publish` uploads `site_data` docs:
  - `players`
  - `plan:<Name>`: player, tracks built by `v2PlanFor` (the same code getHub uses), and raw prize rows.
  - Only docs whose MD5 changed are uploaded.
- **Every 5 minutes, `v3Sync`:**
  - `v3Mirror` copies `set_log` → the **Set Log** tab, `feedback` → **Drill Feedback**, and `player_settings.visual` → **Players › Visual**. It's incremental by `updated_at`, with a 2-minute overlap, and skips rows already up to date.
  - `v3PublishEvents` writes `events:<Name>` = `{days: {today: [...], tomorrow: [...]}}`.
  - Once an hour it force-republishes everything.
  - These calls also keep the free Supabase project from pausing.
- **Website ↔ database.** `hubdata.js` (`window.HubData`) is shared by app.js and the dashboard (which loads it from this site's URL; `vercel.json` adds CORS for it).
  - **Reads:** `getHub` = one RPC, `hub(p_player, p_day)` from `supabase/setup.sql`. `assemble()` then rebuilds exactly the old getHub shape: points from `byDay`, plus prizes, results, history, feedback, events.
  - **Writes:** `post` upserts rows (same `date|player|track|activity|set` keys as the Sheet).
- **Fallbacks:**
  - Supabase not configured (`SB_URL` empty), plan not published yet, or unreachable twice → the Apps Script, exactly as before.
  - Writes that fail go to the Apps Script (`v2ToggleSet` etc. now also `v3Forward` into Supabase). If that fails too, they wait in the localStorage outbox (`training.outbox`), are overlaid onto reads, and retry every 20 s. The kid sees "Saved on this screen…".
  - `training.dbLive` (localStorage) decides whether writes go to Supabase. It's set by the first successful database read.

**Keys and setup**
- `hubdata.js`: `SB_URL` and `SB_KEY` hold the **publishable** (anon) key. It's public by design: row-level security (RLS) allows select/insert/update on the log tables and read-only access to `site_data`; there are no deletes.
- Apps Script, Project Settings → Script properties: `SUPABASE_URL` and `SUPABASE_SECRET_KEY` (the secret / service_role key; never put it in the website).
- Setup:
  1. Run `supabase/setup.sql` in the Supabase SQL editor.
  2. Add the script properties.
  3. Run **`v3Install`** once. It authorizes UrlFetch and triggers, imports history (only rows the database lacks, so re-running is safe), publishes, and creates the `v3Tick` / `v3Sync` / `v3OnChange` triggers.
  4. Deploy a new web-app version. Do this *after* authorizing, or the web app shows an authorization error.
- `v3Status` shows the docs, the last mirror time and the triggers.

**Gotchas**
- If Kyle edits **Set Log** rows by hand, the database doesn't see it (it's database → Sheet only). Change check-offs on the website instead.
- Bomb/thermometer: the database value wins over a hand edit in the Sheet.
- An inactive player's `plan:` doc stays in `site_data`, but `hub` callers treat a player missing from the `players` doc as unknown.
- Test harness: `scratchpad/gscheck/e2e.html` + `mock2.js` (fake PostgREST + `hub()` in JS). It checks that database getHub == Sheet getHub after install, taps, mirror, edits, outages and re-install.

### "On my phone" QR code (2026-10-14)
- The hub header has an **On my phone** button (hidden under 720px wide, since you're already on a phone). It opens `#qr-overlay` with a QR code for `/?p=<Name>&track=<current track>`, so a kid can scan it from the kitchen screen and keep going on a phone or tablet. Both save to the same database.
- The QR library is vendored at `vendor/qrcode.min.js` (qrcodejs 1.0.0, MIT) and lazy-loaded on first open. The overlay closes itself after 90 s.

### Calendar credit, e.g. MBT (2026-10-14)
- Activity Library has a **Calendar Match** column. A row with text there (MBT1: "MBT", 10 points, After School) becomes a must-do at the top of its track on any day the player's calendar has an event whose title contains that text.
- If the title names a player ("Nellie MBT …"), only that player gets it. If it names no player, all players do. Names are matched as whole words against the Players tab.
- Code: `v2CalendarTodos` + `v2ApplyTodos`.
  - Sheet path: applied in `v2GetHub`.
  - Database path: `v3PublishEvents` stores `todos: {date: [{track, item}]}` in each `events:<Name>` doc, and `hubdata.js` `assemble()` applies the same rule.
- Install: run `v2CalendarCredit` once. It adds the column and the MBT1 row, and is safe to re-run.

### Kids' drill picker `/drills/` (2026-12-29)
Kyle: a site with all drills by skill, easy to select and mark done so the kids get credit.
- `drills/index.html` + `pick.js` + `pick.css`: Who's training? -> 8 skills (`GROUPS` maps Sheet categories) -> rows with one button per set. The old page is now **`/drills/dad.html`** (video status, `drills.js`).
- **Videos page** `/drills/dad.html`: the same 8 skills filter the videos (Kyle 2026-12-29), then a second row for kinds; `#stealing` etc. opens on that skill. Skills live in `drills/groups.js`, shared by both pages.
- **Credit:** `HubData.post toggleSet` -> `set_log`, same as Training. The Stars app turns `set_log` into stars when it refreshes (every 5 min on the kiosk). A drill is logged under the current workout, or the one it's planned in.
- **Injury plan:** if Players > Own Plan Only is TRUE, only drills in that kid's plan can be checked; the rest show as locked. `hubdata.js` passes it as `plan.player.ownOnly`.
- **Website-only drills:** `EXTRA_DRILLS` in `hubdata.js` (ST1-ST8 stealing, DF1-DF8 defense). In no daily plan. A Sheet row with the same ID wins. To put one in a daily plan, add it to the Sheet's Activity Library with that ID, then to Track Plan.
- **Slow holds, no jumping (Kyle 2026-12-31):** SP4 slow calf raises, SP6 frog sit and sway (3 x 20 s), SP3 slow squat holds (3 sets each) are After School must-dos on Mon and Thu for both kids. Kyle asked for no jumps or hops (SP1/SP2 jumps and SP5 lunge twist were removed the same day). Schedule = `SPRING` in `hubdata.js`; to pause a kid, take the name out of `players`.
- **One option list for all three workouts (Kyle 2026-12-31):** `shareOptions` in `hubdata.js` gives Morning, After School and Night the same optional drills (everything `/drills/` offers that kid). Must-dos still come from the Sheet's Track Plan per workout; its Option rows only add to the shared list. Own Plan Only kids get just their own plan's drills. Training (`hub/train.js`) shows them as the 8 skills from `drills/groups.js`, plus 🎲 Surprise me (never a must-do, a started drill, or one needing a partner; each skill has equal odds).
- Knee PT is only a link (own page, own stars). Course drills appear as the kid reaches that week. Kiosk goes back to "Who's training?" after 5 quiet minutes.
- Bottom bar has a Drills icon (`hub/dock.js`); from a kid's Training it opens that kid.

### Drill Library page `/drills/` (2026-10-14; moved to `/drills/dad.html` 2026-12-29)
- Dad-facing review page showing every drill in the kids' plans with its video, grouped by category (shooting first, then handles, then the rest).
  - **Status chips:** Good video / Worth a look / Needs a video. They double as filters.
  - **Filters:** track, kid, search, and (once the `library` doc exists) "Whole library" to include drills that aren't in any plan.
  - Videos play inline (youtube-nocookie). Drills without a video get a "Find one on YouTube" search link (Billy Clapper for dribbling, Mike Dunn / Dave Love for their shooting).
- Every YouTube link is checked with YouTube oEmbed (CORS allowed for this origin), cached in localStorage for 3 days. The page shows the real channel and title.
  - Removed videos → "Needs a video".
  - Embedding disabled, Jr. NBA (lower intensity), or a non-YouTube link → "Worth a look".
- Data: `HubData.getPlans()` reads `players` + `plan:*` + `library` from site_data, falling back to the Sheet (getPlayers + getHub). The `library` doc is published by `v3Publish` (added 2026-10-14).
- Linked from the player-select screen ("Drill library & videos").

### Hub layout like the Drill Library (2026-10-14)
- Activity cards (`actHTML`) now have the YouTube thumbnail on top (tap to play in the video overlay), then the all-sets check, title, cue and set buttons. Cards sit in a responsive grid (`.acts`): 2 across on the kiosk, 1 on a phone.
- The Up next card shows the drill's thumbnail beside it.
- "Pick any" shows every category as its own section (`optionSections`) with jump chips (`.cat-chip`), instead of one tab at a time:
  - Shooting categories (in `SHOOT_ORDER`), Jump Rope, Dribbling and Two Ball first; Morning puts Dribbling first.
  - Everything else ("More": lifting, agility, …) waits behind a **Show more options** button (`S.showMore[track]`). It opens automatically if any of those drills has sets done today.

### Switch between Nellie and Nash (2026-10-19)
- Under the kid's name: a **Switch to <other kid>** button in the other kid's colors (`renderSwitch`, `switchPlayer`). It keeps the same track and scroll position, and updates `?p=` / `&track=` with `replaceState` when the URL already uses them, so kiosk links, reloads and the QR code follow along.
- Only between `HOME_KIDS` (Nellie, Nash). A friend's locked link (`?p=titus`) shows no switch. The other kid's list is prefetched so the switch is instant.

### Nellie / Nash buttons on every page (2026-10-19)
- The top bar has one-tap **Nellie** / **Nash** buttons (`renderNavKids`, `goKid`) on the picker, the hub and `/drills/`. They're neutral white-on-dark, and the current kid is highlighted.
  - On a kid's page they switch kids on the same track.
  - From `/drills/` they link to `../?open=Name`, which opens the kid without locking (`?p=` locks); on the kiosk they link to `?p=Name&kiosk=1`.
  - Hidden for a friend's locked link.
- On the kiosk the web top bar stays hidden: the kiosk helper's native **▶ Nellie / ▶ Nash** pills (home-hub-dashboard/kiosk-nav-helper) cover every page, including other sites.
- **Switch to <kid>** now uses the *current* page's theme (`--accent` outline), not the other kid's colors.
- The dashboard launcher has **Nellie's Training** / **Nash's Training** tiles.

### `HubData.getEvents(date)` (2026-10-19)
- Merges today's events from every `events:<Name>` doc in site_data. These cover all family calendars, since `v2Events` reads `V2_NAME_MATCH_CALS` plus every team calendar for each player. Events are de-duplicated by title + time and sorted (all-day first).
- Returns `null` if no doc has `date` yet (stale or missing), so callers can fall back. Used by the dashboard's home-screen calendar.

### Household calendar with owners: `events:home` (2026-10-19)
- `v3HomeEvents(date)` reads Kyle's, Logan's, the family calendar, Crossbar and both team calendars, and merges duplicates by title + start. Each event gets `who` tags from:
  - which calendars it's on (Kyle → Kyle, Logan → Logan, family → both, team → that kid)
  - the guest list (Kyle/Logan emails)
  - family names in the title
- Published by `v3Sync` every 5 min as `site_data` `events:home` (`{days: {date: [{title, time, location, who}]}}`), with a 10-min cache per date.
- `HubData.getEvents(date)` returns this doc when present (else the merged kid docs, without `who`). The dashboard uses it for Kyle / Logan / Both tags.
- Note: calendar titles and locations in site_data are readable by anyone with the site's public key (same as the kids' calendar strips).

### Household tables + `HubData.rows` / `HubData.save` (2026-10-19)
- `supabase/household.sql` creates `drives`, `household_items` and `countdowns`. Anon can select / insert / update; no deletes (removed = flag). Run it once in the Supabase SQL editor.
- `HubData.rows(table, query)` and `HubData.save(table, rows)` are plain PostgREST read / upsert (send full rows). They're used by the dashboard's `household.js`.

### Nellie's injury plan + "Own Plan Only" (2026-10-26)
- Nellie broke her right pinkie (left hand only, about 2–4 weeks) and is doing knee PT (Osgood / tendinitis).
- `v2NellieInjuryPlan()` (run once, idempotent):
  - adds library rows **NL1–NL34**: Left-Hand Dribbling, Line Drills, Wall Drills, Touch & Feel, Finishing (Left Hand) (floaters, post-up baby hooks, Mikan), and PT (Knee) from her PT sheet (Kaitlin Schultz)
  - adds Nellie-only plan rows. Must-dos: Morning NL1/4/6/11, Night NL8/9/22. After School has options only.
  - sets the new Players column **Own Plan Only = TRUE** for her
- `v2PlanFor` respects Own Plan Only: when it's TRUE, shared `All` plan rows are skipped for that player. Calendar credit (MBT) still applies.
- `v2NellieInjuryPlanOff()` sets her NL rows inactive and Own Plan Only back to FALSE.
- Site: new `FOCUS` groups **Left Hand** and **PT** come first (`LEFT_ORDER` sets the section order). Other kids are unaffected because their categories don't match.
- Printable version for practice: Drive doc "Nellie – Left-Hand Practice List (Injury Weeks)".

## Recovery Childcare sign-up (2026-11-02)
Public volunteer page at `/childcare/` replacing SignUpGenius: next 10 Sundays, one tap "I'm in", name remembered per device, no accounts. Table `childcare_signups` (`supabase/childcare.sql`); removing = `removed: true`. In `childcare/index.html`: `REGULARS` are listed weekly unless they back out, `NO_CHILDCARE` closes a Sunday, `?admin` lets Kyle remove anyone. Kyle's Monday email draft reads the same table (Apps Script `G:\My Drive\Claude Tools & Instructions\Recovery Childcare Weekly Draft.gs`).

## Hill runs (2026-11-02)
Kyle logs reps in his own "Hill Run Log" Google Sheet (Drive, Nellie Nash Training), one row per rep; a blank Time (sec) means not timed. `v3PublishHill` (in `v3Sync`, every 5 minutes) publishes `site_data` `hill_runs`, and `renderHill` shows each kid their own time to beat and last session, hidden until they have a run. The best time is the lowest in the whole log, so it assumes one hill. Setup: paste the script, then run `v3PublishHill` once from the editor to approve access to the second Sheet and publish.

## Tap an event → Google Calendar (2026-11-09)
Every calendar event on the Training Hub strip and on the kitchen dashboard (home screen chips, parent boards, Who's driving) is a link to that event in Google Calendar. `v2Events` / `v3HomeEvents` add `link` (the event's `htmlLink`) from `v2CalLinks`, which uses the Apps Script **Google Calendar API** advanced service (Services + → Google Calendar API). CalendarApp alone can't make links for imported calendars (team calendars, Crossbar). Without the service, or for an event with no link, the screens open Google Calendar's day view for that date. The kiosk opens it in place (Back pill returns); phones get a new tab. Links only open for a Google account that can see that calendar.

## Night Shooters (2026-11-10)
Standalone page at `/shooting/` for Nash, Titus and Tatum: nightly no-hoop shooting drills (mostly Mike Dunn), tap a set when done, and a race board showing everyone's sets tonight, this week (Mon–Sun), streak (nights in a row with at least half the sets) and the last 14 nights. No prizes, no points from the Training Hub. Each device picks its name once (`localStorage shooters.me`, or `?p=titus`). Before 3 AM counts for the night before. Table `shooting_sets` (`supabase/shooting.sql`), id `night|player|drill|set`, unticking = `done:false`, no deletes. Players are the `PLAYERS` list at the top of the page's script.
- **Ratings + rotation (2026-11-10):** after finishing all sets of a drill, a boy rates it 1–10 (`shooting_ratings`, id `night|player|drill`). Each night's list comes from `drillsFor(day)`, using only ratings from earlier nights, so it's the same on every device and fixed for the night. Drills with 3 or more ratings averaging 6 or higher are keepers; lower ones are benched. Up to 2 slots go to untried drills from `POOL`, in pool order, until the pool runs out; the rest are the top keepers. To add drills, append them to `POOL`. Tune with `NIGHTLY`, `NEW_SLOTS`, `KEEP_AT`, `MIN_RATINGS`.

## Gesture kit `/kit/` (2026-11-23)
Shared touch layer for every kitchen-screen page, in both repos. Rules it implements: "Touch &
portrait design standard" in `G:\My Drive\00Home Hub\CLAUDE.md`.
- `kit/touch.js` + `kit/touch.css`, no build step. Other sites load them by absolute URL:
  `https://home-hub-web-hoegh-home.vercel.app/kit/touch.js` (and `.css`).
- `kit/index.html` is the demo page to try on the Elo. It covers swipe cards, swipe rows (right done, left
  snooze, 5 s undo), long-press ring, pinch calendar (day/week/month), pull to refresh, bottom home
  handle, and left-edge back with a ‹ chip.
- API is `window.HubTouch` (documented at the top of `touch.js`). Each gesture also fires a DOM event
  (`ht:change`, `ht:action`, `ht:undo`, `ht:longpress`, `ht:zoom`, `ht:refresh`).
- Pointer Events for one-finger gestures. A second finger cancels a swipe. Pull-to-refresh and pinch use touch
  events, because they have to cancel the browser's own scroll/zoom.
- One-time hints are stored in `localStorage` (`ht-hint:*`); `HubTouch.resetHints()` replays them.
- Tested 2026-11-23 with synthetic touch in headless Chrome at 720×1280 @1.5: all gestures pass,
  no console errors, page zoom stays 1. Still needs a real-finger check on the Elo.

## Nellie's Knee Cup `/knee/` (2026-11-25)
Knee PT tracker from her PT app's "Program: Knee": 5 daily checks (knee push, plank, sciatic slider AM/Noon/PM) + 6 exercises 3×/week. Every check pours coffee into her cup; full cup (90% of the week, Fri→Thu) = Starbucks Friday morning. Source page and rules: `G:\My Drive\00Home Hub\Ideas & Specs\Nellie Knee Cup\README.md` (edit `DAILY`/`WEEKLY` in `knee/index.html` if the PT changes the program).
- **Storage:** table `knee_log` (`supabase/knee.sql`, key `date|exercise|slot`, uncheck = `done:false`, no deletes). Table created 2026-11-25. If it is ever unreachable, checks save on the device only (localStorage `nellieKneeCup.v1`); the first time the table answers, the device's earlier checks are pushed up.
- **Nellie's hub card:** `renderKnee` / `loadKnee` in app.js, `#knee-card` under her name (all tabs, Nellie only). Shows today's daily count from `knee_log` (or the device summary `nellieKneeCup.summary` written by `/knee/`) and the cup %. Links to `knee/?kiosk=1` on the kiosk; the page's back button returns to her page.
- **Timer on the Knee Cup (2026-12-07, Kyle):** `/knee/` loads `../hub/timer.js` (same ⏱ left-edge tab + panel, shared state). Timed holds get an orange one-tap button (`timer`/`tlbl` in `DAILY`): knee push = intervals 45 s / 120 s × 5, plank 45 s, BOSU 20 s. Buttons only *load* the timer; she taps Start when in position. `HubTimer.open()` now also takes `{iv:[work,rest,rounds]}` and `{n,unit,ready:true}`; the panel's "How" link resolves from the script's folder so it works off /hub/.

## Home Hub v2, Phase 1: `/hub/` (2026-11-25)
The family's new kitchen home screen (v1 dashboard/Training Hub are frozen for reference). Plan:
`G:\My Drive\00Home Hub\Hub v2\Implementation Plan (from family ratings).md`. Look = "Combo": dark iPhone-style
wallpaper + glass widgets (clock/weather, Up next, Countdown), birthday/holiday banners, person bubbles (tap = filter),
a bright Skylight-style calendar card (Week = two stacked rows of day columns with event cards in time order, no hour scale (Kyle 2026-11-25: the short hour grid overlapped/misplaced events), overflow = "+N more"; Day; Month; swipe/‹ › to page;
phones get a day-by-day list), purple + to add an event (voice: "Nash practice Tuesday at 6" fills who/day/time), iPhone
dock, home bar, pull-down Control Center. `?kiosk=1` adds night sleep (11 PM–5 AM), 3-min idle reset, hold-to-close
(asks the kitchen PC helper `http://localhost:8790/api/exit`, repo `hub-v2`, which allows this origin via CORS + PNA).
- **Data:** `site_data` `events:week` = {start: Monday, days: {date: [{title, allDay, startMin, durMin, time, who, location, link}]}}
  for 28 days, published by Apps Script `v3PublishHomeWeek` (in `v3Sync`, every 5 min; `v3HomeRange` reads each calendar
  once for the range). Falls back to `events:home` (today/tomorrow) until the script is deployed.
- **Add event:** POST `{action:'hubAddEvent', title, date, start 'H:MM' or '', minutes, who[], by}` → `v3HubAddEvent` creates it on
  the Family calendar (names prefixed if missing, description "Added on the Home Hub", 40/day cap) and republishes.
- **Countdowns:** existing `countdowns` table (household.sql). Weather: open-meteo (Maple Grove).
- **Needs Kyle once:** paste the new Apps Script, run `v3PublishHomeWeek`, deploy a new version
  (`G:\My Drive\00Home Hub\Hub v2\Kyle - install the calendar update (5 min).md`).

## Home Hub v2, Phase 2a: Stars & chores (2026-11-25)
`hub/kids.js` + `hub/kids.css`, opened from the dock's ⭐ **Stars** icon, the Control Center tile, or `/hub/?app=stars&kid=Nash`
(phone bookmark). Home bar / 3-min idle closes it (`window.HubApps.stars` = {open, close, isOpen}; hub.js calls every
`HubApps` entry). Kid bubbles on the home screen show each kid's star balance (`HubApps.badge`).
- **Kid screen** (pink Nellie / blue Nash wallpaper): balance, 🔥 streak, chores ring, screen-time minutes owed; picture
  tiles (tap = done + confetti + ding, tap again = undo); a Training tile (Training Hub `set_log` points today → stars,
  1 ⭐ per set point, no cap (Kyle 2026-11-29; was 1 per 5 pts, max 6), links to `../?open=Name`); 🎤 "I'm done with the dishes" (`matchChore`, says a kid's name → switches kid);
  🎁 Reward shop (confirm sheet → spend row status `owed`; "Wish for something" by voice/typing → reward with `stars: null`).
- **Mom & Dad tab** (no lock; parent lock scored 2.5): To hand out (Given ✓ / Refund), Wishes to price (⭐ chips or No),
  Trip mode switch (trip row `{from, to}`; trip days pause chores and are skipped by the streak), bonus ±stars, add/remove
  chores (for Both/one kid, ⭐, every day or school nights Sun–Thu, emoji) and rewards.
- **Rules:** chore stars as set; +2 when every chore that day is done (an `alldone` row, which is also what the streak counts);
  starters in `DEFAULTS` (6 chores, 6 rewards incl. 30/60 min screen time) are seeded into `kid_setup` the first time it's empty.
- **Data:** `supabase/kids.sql` → `stars` (ledger, ids `day|kid|chore|<id>`, `day|kid|training`, `day|kid|alldone`,
  `spend|kid|ms`, `bonus|kid|ms`; statuses ok/undone/owed/given/cancelled; never deleted), `kid_setup`, view `star_totals`.
  Every write goes through the device outbox `hub.kids.outbox` (localStorage) and retries every 20 s, so until the SQL is run
  the kiosk keeps everything locally and uploads it the first time the tables answer. **Tables created by Kyle 2026-11-25**
  and verified with the public key (one harmless test row, kid "test", 0 stars).
- Tested 2026-11-25 in headless Edge at 720×1280 and 390×844 (scratch script, not in repo): totals, all-done bonus, streak,
  buy, trip mode, home-bar close, voice matcher (5/5 phrases), no JS errors.
- **Chore chart, Skylight style (2026-11-25, Kyle: "trust Skylight defaults"):** the app opens on a board with a column per kid
  (colored header: stars, streak, done/total), sections Morning / After school / Evening (`data.when`, defaults in `DEFAULT_WHEN`),
  check circles, a Training row and a shop button per kid. Tabs are just Chores | Mom & Dad. Voice: a name picks the kid; no name =
  whoever still has that chore open (asks if both do). Home-screen kid chips show "2/6 chores" / "✓ all done" (`HubApps.badge`).
- **Starters:** seeded once per database, tracked by the `meta:seeded` row (missing starters are added; removed ones stay removed).
  `flush()` now loops until everything queued is sent. **Testing gotcha:** headless test pages talk to the real Supabase; a test
  on 2026-11-25 half-seeded `kid_setup` because the page closed mid-save. Always block writes in tests
  (`context.route("**/*supabase.co/**", ...)` → fulfill non-GET with 201).
- **Next (Phase 2b):** Training re-skin in the v2 look (plans/sets from the same data), stats charts, workout timer,
  games & tournaments (from calendar), tests & homework due.
- **LAUNCHED to the kids Sunday 2026-11-29 morning (Kyle).** Prep on 2026-11-28 night:
  - **Nellie's knee PT earns stars:** `loadTraining()` also reads today's `knee_log` (done=true): +1 ⭐ per distinct check,
    max `PT_MAX` 8/day, one row `day|Nellie|pt` (kind `training`, item `pt`), recomputed like the training row. Her column
    has a 🦵 Knee PT row → `../knee/?hub=1[&kiosk=1]`; with `?hub` the Knee Cup's back button returns to Stars & chores.
  - Tour (`/hub/tour/`) gained "Workouts pay too" (training + Nellie's PT) and "The check-in bonus" slides; last-slide kicker
    reads "Launch day: starting today!" on 11-29 and "It's live" after.
  - Live data check: ledger was clean (all test rows `undone`, balances 0). **Trip mode had been switched on 11-28 7:21 AM**
    (`trip:2026-11-28`, to null), which hides check-in and pauses chores; Claude ended it as of 11-28 so launch day is live.
  - Test: headless Edge at 720×1280 with `page.clock.install(2026-11-29 07:30)`, Supabase writes blocked: both check-in
    buttons show, spin works, PT row shows 3 checks → +3 ⭐, no JS errors.
  - **Extras (Kyle, same night):** chores with `data.extra: true` are optional (`extras()` vs required `chores()`; `jobs()` = both):
    listed under "💪 Extra ways to earn", pay stars, never affect `alldone`/streak/count. Live rows `chore:sermon` (10, Sundays) and
    `chore:childcare` (30, any day) were inserted directly into `kid_setup` (seeding only runs once). Kids' "🙋 I did something
    extra" writes a `stars` row `extra|kid|ms` (kind `extra`, 0 stars, status `pending`); Mom & Dad set +1…30 (status ok) or No
    (cancelled). Add-chore sheet has Required / Extra.

## Home Hub v2, Phase 2b: Training `/hub/` (2026-11-26, built on the laptop)
`hub/train.js` + `hub/train.css` (reuses kids.css `.kx` wallpaper/head/tabs). Opened from the dock's 🏀 **Training**, the Control
Center tile, the Stars app's Training row (now opens this instead of the old site), or `/hub/?app=training&kid=Nash`.
`window.HubApps.training` = {open, close, isOpen}, so home bar / idle reset close it.
- **Same data as the Training Hub:** `HubData.getHub(kid, today)` for plans/done sets/points; check-offs go through
  `HubData.post({action:"toggleSet"…})` / `setResult`, so the old site, phones and the Stars app's training stars all agree.
- **Screen:** kid tabs (neutral; the current kid's color only), 🏆 Coming up (next 14 days of `events:week` whose title looks like a
  game/tournament/vs/@, filtered by `who`), Morning / After School / Night tabs with "N to do" (defaults by time of day), must-do cards
  (thumbnail → video sheet, big set buttons, result − / + stepper), Pick-any groups by category (collapsed unless a set is done today).
- **Tools:** ⏱️ workout timer (30 s / 1 / 2 / 5 min, 8×30 s and 5×45 s intervals with rest, beeps, keeps the kiosk from idling home) and
  📈 last 2 weeks (points per day bars, days trained, streak, weekly prize).
- Tested 2026-11-26 in headless Edge at 720×1280 with live reads and stubbed writes: tap/untap set (points ±, correct toggleSet body),
  tracks, groups, kid switch, stats, timer, open from Stars. Not yet tried by real fingers on the Elo.
- **Still to do in 2b:** tests & homework due (needs a source: Kyle to pick, e.g. a Google Sheet or the school's Schoology/Google
  Classroom), drill feedback prompt (the old site's first-finish minutes/difficulty ask), training games.

### Star values survey + direct training stars (2026-11-29)
- `/hub/values/` (phone): ✓ or −/+ for every chore/extra (`kid_setup.stars`) and the rules row `meta:rules`
  (`alldone`, `trainPerSet`, `ptPer`, `reactionPb`). `kids.js` reads `meta:rules` in `load()`; the Reaction Wall reads `reactionPb`.
- Training stars = sum of today's `set_log.points` × `trainPerSet` (default 1), **no cap**; knee PT = checks × `ptPer`, no cap.
  Per-drill weighting = the Activity Library's **Points Per Set** (Sheet). Raise a hard drill to 2–3 and it pays 2–3 ⭐ per set.
- Repeatable jobs: `data.repeat` (MBT, 10 ⭐ per session); each tap adds `<day>|<kid>|chore|<id>|<n>`, the − button undoes the last one.
- **Tour "Where to tap" slides (2026-11-29):** 8 slides with real screenshots + pulsing rings (`hub/tour/img/*.jpg`, ring spots in
  `img/spots.json`). After changing a screen, re-run `python -I -X utf8 tools/tour_shots.py` (local server, Supabase writes blocked,
  clock set to a future Sunday 7:30 / Monday 3:30 so the check-in and scratch-off buttons show), then commit `hub/tour/img`.

## Hub-wide timer `hub/timer.js` (2026-11-29)
Kyle: easy in/out stopwatch for workouts. Left-edge ⏱ tab on every /hub/ screen (also Control Center ⏱ tile, Training's 'Workout timer', `?app=timer`) opens a full-screen Stopwatch / Timer (30 s–10 min, ±15 s) / Intervals (30/15×8, 40/20×6, 45/15×10, 60/30×5, 20/10×8) panel. Hide or the home bar tucks it away and it keeps running (tab shows live time; state is timestamps in localStorage `hub.timer.v1`, so reloads don't lose it). hub.js skips the 3-min idle reset while `HubTimer.running()` or open. Beeps: 3-2-1, phase changes, alarm + red flash at the end. /timer/ (old stopwatch) Home now goes to /hub/.


## Kids suggest a new chore (2026-11-29)
'📝 Suggest a new chore' at the bottom of each kid's column: name (voice/typed), how often (every day / school days / weekends / this weekday), what they think it's worth. Saved as a kid_setup chore with `stars: null` + `data.pending`; `jobs()` skips unpriced chores. Mom & Dad tab 'New chore ideas': ⭐ chips approve it as that kid's extra (optional), No removes. Nellie's tutorial: /hub/tour/add-chore.html (6 slides, screenshots from tools/newchore_shots.py; 'Show me how' link in the sheet).


## Kid training shortcuts (2026-12-07, Nellie: "it's like 4 clicks just to get to my training")
Left-edge tabs above the ⏱ tab on every /hub/ screen, timer-tab size (just 🏀; Kyle: names covered the calendar): pink = Nellie (bottom 510px), blue = Nash (420px), `kidTabs()` in hub.js.
Tap = hide timer, close sheets/Control Center/apps, `HubApps.training.open(kid)`. Hidden while the timer panel is open. The Knee Cup has
both tabs too (`#ktTab`, `#ktTabNash`) → `../hub/?app=training&kid=<kid>[&kiosk=1]`.

## Kiosk self-update (2026-12-07)
`selfUpdate()` in hub.js (kiosk only): every 2 min HEADs the hub files' ETags; if any changed, reloads once the screen has been
untouched 60 s with no app/sheet/Control Center/timer open. So pushes reach the wall screen on their own (after it has loaded this
version once). Note: the CDP browser on port 9222 on the home desktop is NOT the kitchen screen.

## "Optimus" / "Hey Hub" voice `hub/voice.js` (2026-11-30)
Always-on wake phrase on the closet PC: `hub-v2\hey-hub.pyw` (offline Vosk, Jabra mic, Task Scheduler `HomeHubHeyHub`,
log `%LOCALAPPDATA%\HomeHubVoice\hey-hub.log`). On "Hey Hub" it chimes, opens the kiosk if it's closed, and calls
`HubVoice.start()` over CDP port 9222. `voice.js` shows a bottom "Listening…" panel with live captions (Edge's free speech
recognition, no spoken replies) and handles: go home / never mind · open calendar / stars / chores / training / countdowns ·
"Nash's chores" · "5 minute timer" (starts it) · stopwatch · "add dentist Friday at 3" (fills the add sheet; tap to save) ·
"Nellie is done with the dishes". Anything else: "Not sure what to do with that". `HubTimer.open({n, unit} | {tab})` presets.
Tests: `hub-v2\tools\test-hey-hub.py` (16 TTS clips, triggers vs look-alikes) and `tools\test-voice-page.py` (11 commands).
Wake words (Kyle 2026-11-30): **"Optimus"** (first word) or "Hey Hub". Said in one breath ("Optimus, five minute timer"),
the listener transcribes it with local Whisper and calls `HubVoice.run(text)`. "Autobots, roll out" = go home. "Go back" = previous screen (overlays close first; `HubBack.back()` keeps a 30-screen history from touch and voice).
"Computer" (first word) = Claude Code in VS Code, handled entirely by the listener (hub-v2 README).

## Back everywhere `hub/back.js` (2026-11-30)
Kyle: "always go to the previous screen, or home if there is no previous screen". Bottom-left **‹ Back** button on every hub
screen (z-index 24: above Stars, Training, timer), plus swipe in from the left edge (strip below the ⏱ tab, ~110 px pull,
a white ‹ follows the finger). Screen history (app + kid, or calendar view/day/person) sampled every 0.4 s from touch and
voice; overlays (sheets, timer, Control Center) close first; nothing earlier → home ("Already home" if you're there).
`HubBack.back()` is shared with voice ("Optimus, go back"). Test: hub-v2 `tools/test-back.py` (7 checks).

## Voice tutorial + Voice Combine (2026-11-30)
Kyle: "a tutorial and training exercise meant to train both people and microphone". **Tutorial** `hub/tour/voice.html`
(7 slides: Optimus, chime, one breath, what to ask, how the mic hears best, Computer for parents) → **Voice Combine**
`hub/voice/` (Control Center 🎙️ Voice training, or "Optimus, voice training"). Pick a player (Nellie/Nash/Dad/Mom/Guest),
then drills: close range ×3, long range ×3, one breath ("Optimus, five minute timer") ×2, fake-out ("my computer is slow"),
parents: "Computer" ×2. While this page is on the kiosk, the listener (hub-v2 hey-hub.pyw) sends every try to
`VoiceTrainer.heard(ev)` instead of acting ({word, conf, level, gain, cutoff, wake, would_wake, more}; one-breath tries get
a second {type:"text"} event from Whisper) and saves each try as a WAV in `%LOCALAPPDATA%\HomeHubVoice\clips\<person>\`
(local only; for a future custom wake model). Page's own mic drives the live meter + counts silent misses. Results:
voice rating, tips, and the family's tries set the listener's boost + wake cutoff (POST localhost:8790/api/voice-calibration
→ calibration.json, re-read every 30 s). Until 3+ people have trained, it only makes waking easier. Results per person in
localStorage `voice.combine.v1` (kiosk profile). Tests: hub-v2 `tools/test-voice-combine.py`, `tools/test-computer.py`.

## Pi Build Night `hub/pi/` (2026-12-07)
Interactive CanaKit Pi 5 Turbine kit assembly guide (Control Center 🍓 Pi build night): crew picker (turns rotate between the kids, fan cable = grown-up hands),
9 flip-cards "meet the parts" (what / why it's cool / fun fact, GPIO mini-map), 10 build steps with the science, 5-question quiz, next projects.
Video = the one CanaKit's QR card links to (canakit.com/pi5-case → YouTube Wi_S7QkuN3M from 2:30), embedded in-page so the kiosk never leaves the hub;
`qr.svg` = same link for phones. Progress in localStorage `piBuild.v1`; `?step=N` jumps to a build step.

**Scroll stays put (2026-12-09).** Kyle: the Training list kept jumping to the top. The 60-second background refresh in `hub/train.js` (`loadKid`) now re-renders through `keepScroll`, and the Training Hub's own 60-second refresh (`app.js`) restores `window.scrollY`. When the 3-minute idle reset closes Training, `close()` saves `S.spot` (kid, track, scroll); reopening for the same kid within 30 minutes lands on the same track and spot. Same day, Nellie's dribbling drills went to one set per hand ("Right hand" / "Left hand" set labels, a star each) in the Activity Library; two-handed drills stay one set.

## No more Apps Script edits: the pipe (2026-12-09)
Kyle: "fix anything that makes me edit in Google Apps Script." The script is now only a **dumb pipe**; all rules live in the website.
- `apps-script/pipe.gs` (its own file in the Apps Script project; installed and run by Claude through the browser 2026-12-09, trigger `pipeTick` every minute) copies raw data into `site_data`:
  `raw:sheet` (every tab except the big logs in `PIPE_SKIP`, within a minute of an edit), `raw:cal` (every event on the calendars listed in the Sheet's new **Pipe** tab, last Monday−7 → +5 weeks) and `raw:extra` (first tab of each spreadsheet in the Pipe tab, e.g. Hill Run Log), every 5 min.
- `hubdata.js` `buildDocs()` rebuilds `players`, `library`, `plan:*`, `events:*`, `events:home`, `events:week`, `hill_runs` from those, with the same rules the script had (`planFor` = `v2PlanFor`, calendar strip, MBT credit, who-tags, 4-week calendar). `getHub`, `getPlayers`, `getPlans`, `getEvents`, `getHillRuns` and `rows("site_data","id=eq.X")` all use the built docs; without raw copies they fall back to the old script-built docs. Verified 2026-12-09: every built doc was identical to the script-built one.
- **Going forward:** plan/drill changes = edit the Sheet (Claude can do it in the browser); new calendars or sheets = a row in the Pipe tab; rule/feature changes = website code. Don't write new "run once" Apps Script functions.
- The Calendar API advanced service is **not** enabled in the project, so event links are empty (same as before); `pipeCalApp` uses CalendarApp. Old v3 functions still run (mirror, hubAddEvent, fallback API) and need no edits.

## Timer metronome + Knee Cup updates (2026-12-09)
- `hub/timer.js` has a 🥁 **Metronome** tab: 30–240 bpm (±1/±5, presets, tap tempo), accent every 2/3/4 beats or none, beat dots; Web Audio clicks scheduled ahead. Counts as running (keeps the kiosk from idling home); the edge tab shows the bpm.
- Knee Cup: new PT list in her PT's priority order (`pri`, shown as #1…), weighted knee extension (bench) #1, daily, 3 sets × 10 reps (5 s each) per leg (one check per set per leg), box jump added, Forward T and broad jumps dropped, seated knee push last. All PT is daily (Kyle 2026-12-09; `WEEKLY` is empty and its heading hides). Cup fills at a fixed **89 sets** per full week (`FULL_SETS`; Kyle: a third less than the old 90% bar of 134), prorated for part weeks.
- **Return to running** card (TRIA progression, 24 sessions, `RUN`): starts at session 4, every other day (rest day after a run), Done → next session, "pain over 4/10" → the next run day repeats the previous one. Keys in `knee_log`: `day|run|s<n>` (+1 ⭐ like any PT check) and `day|runpain|s<n>` (no star). Timer button loads run/walk intervals.

## Control Center from every screen (2026-12-09)
Kyle: swipe down from the upper right, like the home screen, everywhere. `hub/cc-link.js` does the corner swipe (top-right 150×80 px, pull 60 px) with touch events as well as pointer events, because a scrolling list cancels pointer events mid-swipe (why it only worked on the home screen before), and shows the grabber bar above apps (z-index 29). On `/hub/` hub.js passes `HubCC.mount(open, canOpen)` so it opens in place over Training, Stars and the timer; on other kitchen pages (Training Hub root, Knee Cup, /drills/, /timer/, hub/pi, react, tour, voice, values) cc-link.js opens its **own copy** of the Control Center in place (same tiles; Kyle: don't jump to the hub). Its hub tiles link to `/hub/?app=stars|training|timer`, `?add=1` (opens Add event) or `?cc=1`, keeping `kiosk=1`; Timer opens in place where the page loads timer.js; kiosk-only tiles (idea board, quizzes, hold to close) show only with `?kiosk`.

## Swipe back and forward on every page (2026-12-09)
- **Hub:** `back.js` keeps a forward list (screens left by Back; cleared when a new screen is opened) and `HubBack.forward()`. Swipe in from the right edge = forward. On the kiosk the right edge is also "pull to leave" (hub.js): a short pull (≥110 px) = forward, a long pull (a third of the screen) = leave; the tab label says which.
- **Other kitchen pages:** `cc-link.js` adds left/right edge strips (22 px wide, same pull circle as the hub, 110 px to arm): left = `history.back()` (or the hub's home screen when there's no history), right = `history.forward()`.

## Coach Dave Love course + night shooting (2026-12-09)
Kyle bought Dave Love's **Total Shooter Transformation** (91 lessons, Week 0 to 6 + wrap up, at coachdavelove.com/product/tst, log in with Kyle's Gmail) and wants the kids to go through it.
- **Lessons:** the Activity Library's **L10** row ("Watch a Total Shooter Transformation lesson", 3 ⭐) is the template. Track Plan row `Nellie,Nash · Night · L10 · Must-do · Order 0` puts it first on Night. `applyCourse` in hubdata.js swaps it for that kid's next lesson (`TST<n>`, list in `COURSE_WEEKS`): the first lesson not watched before today, so today's stays checked and a **Bonus lesson** option appears under it. Progress = every done `set_log` row with activity `TST*` (read in `dbHub`, last copy kept in localStorage `training.course.<Name>`; if it can't be read and there's no copy, no lesson card that day rather than restarting at 1). The card's "Open the course" button opens the site; the kiosk browser needs Kyle signed in once.
- **Drills:** Activity Library rows **LC1–LC24** (Category `Love Course`, After School, 2 × 10 shots, 1 ⭐ per set) with the new column **Course Week** (1–6). Track Plan row `Nellie,Nash · After School · Category: Love Course · Must-do`. The kid's current week (the week of their next lesson) = must-dos, earlier weeks = options, later weeks hidden. Week 0 has no drills. Course video IDs are deliberately not copied into the Sheet (the site is public).
- **Night shooting:** Nellie got Mike Dunn D1/D2/D3 back as Night must-dos (2 sets each, rows `Nellie · Night`); her injury-era NL8/NL9/NL22 night dribbles are now options. Nash already had D1–D3 via `All`.

## One bottom bar everywhere + phone / Pi audit (2026-12-23)
- **`hub/dock.js`** (Kyle: "move the side buttons to the bottom, always keep them there, scrollable"): the same bar on the hub, Lights, Screens, Reaction (hidden mid-game), Star values, Knee Cup, Drills, Training Hub and Timer pages, on every device. Back and Menu are pinned; `ITEMS` in between swipes sideways. It replaces the hub's old dock, the floating Back button and the Nellie/Nash/timer edge tabs (those elements still exist, hidden; the bar reads the running time from `#tm-tab`). Height = CSS `--dockh`; put a page's own bottom buttons at `calc(var(--dockh) + 10px)`. Load it before `cc-link.js`.
- **Control Center:** 9 tiles (quizzes, idea board, voice training, Pi build night and the tour removed; pages still online). Off the kiosk it scrolls and has a Done button; it opens from Menu because the top-right swipe is iOS's own.
- **Phone rules** = `(max-width: 600px), (max-height: 500px)` (the second part is a phone held sideways). `.kx-in` is the scroller on phones: the chore lists used to collapse to zero height there. The kitchen screen is 720 wide, so it never matches.
- **Pi 10.1" touchscreen:** `hub/screens/menu.py` opens pages at 165% (about 727 px wide, like the kitchen).
- Lists left the bar: it was only a "coming soon" placeholder.
- Light scripts and the Pi's Hub Menu find the WLED controller on any WiFi (`find_lights()`, merged 2026-12-23; remembers the address in `~/.lights_address`). Tested with a stand-in controller, not the real one yet.

## Light Wall Quest (2026-12-23)
`hub/wall/` = shared build quest for Nash, Grandpa Hoegh, Dad, Nellie and guests (10 x 9 light wall, Hull IA). Every device polls `quiz_answers` deck `wallquest` every 5 s; one row per thing (`wq|p|`, `job`, `v`, `lock`, `s`, `a`, `pic`, `score`, `fb`), so people never overwrite each other; unsent taps wait in localStorage. Extra chapters: `wq|step|N`. The board file maker writes DXF/SVG in inches. `wall.py` is self-contained (its COLORS and `find_lights()` are copies of the ones in `hub/lights/grid.py`; palette letters must match `PAL` in the page). The quest opens with a tap-through story (`STORY`, shown once per device, 📖 in the chapter bar brings it back); it's index 0, so chapters keep their numbers 1-12. Grandpa's CNC is a **CNC Shark HD4** (review lists 25 x 25 x 7 in; not yet confirmed on the machine), so the board tool makes 4 panels: A = 5 x 5 holes (20 x 20 in at 4 in spacing), B = 5 x 4 (20 x 16), cut 2 of each; half a space at each edge keeps the grid even across the seams. **TV mode** (`/hub/wall/tv/` → `?tv=1`): one phone held sideways and mirrored to a TV drives the whole group: one slide at a time, turn-by-turn voting among whoever is marked here (`wq.away` lists who isn't), and each person's catch-up list on the day plan. The quest is now 3 CNC days, then home chapters; quiz answers show as tips, never votes.

## Big light wall designs (2026-12-29)
`hub/wall/big.py` = program for the 31 x 15 board (1.5 in holes, up to 470 lights). Arrangements A 25x15, B 31x15 (5th strand on the side strips), C 31x12, D 16x8. Acts are functions of time (0 to 10 s). `hub/wall/designs/` previews them from A-D.json; after changing big.py run `python tools/wall_designs.py`. Deck `walldesign`: `wd|pick` (chosen arrangement), `wd|remote` (act + layout for the Pi). Brightness is capped at 90 of 255 until the watt test. Tested against a pretend controller only, never on real lights. It is NOT the Code Drop; `half.py` still is. The hit games are previews; there are no sensors yet.

## Light wall show and Light Ball (2026-12-24)
`hub/wall/half.py` is the current Code Drop (15 x 6). Acts are generators that hand out (picture, seconds); `choose(act)` switches. `party/` = Kyle's phone remote, `draw/` = family drawings, `show/` = preview (reads `half.py`), `play/` = start page for Light Ball, `sense/` = hit-sensing research. Deck `lightshow` in `quiz_answers`: `ls|remote`, `ls|pic|…`, `ls|pi` (the Pi's local address).
Hymns: `hymns/` = start page and the .m4a files; the Pi serves the player at `:8090/hymns`, the phone reports its place in the song, and `act_hymns` draws from the same notes (tunes and harmonies from public-domain scores quoted on Wikipedia).
Light Ball: the Pi serves the controller page itself on port 8090 (same WiFi, plain http), so phones talk straight to it. Game pictures go by DDP (UDP 4048) if WLED reports `live`, otherwise by the JSON API. Tested with pretend lights and browser phones, not on the real wall yet.
By Heart lights (2026-12-25): `heart_picture(t)` in `half.py` follows the family video at `/by-heart/`; cue times come from `G:\My Drive Hymn Skit\Sourceudio	l.json` and `mcap2.json`, so re-cue it if that video is ever re-cut. Ping pong: act `pingpong`, state in `~/.pingpong` on the Pi, pages `byheart/` and `pingpong/`.
Brightness (2026-12-25): `BRIGHT_BAR` is added to every page the Pi serves; the website remote writes row `ls|sun`. 100% = 128 of 255 (`BRIGHT_TOP`), chosen to stay within the small Gledopto's 3 amps by our power estimate. Raise it only after the watt-meter test.
Hymns to sing (2026-12-25): `hub/wall/sing/` = 332 public-domain hymns from the Open Hymnal Project (`hymns.json`, verses checked word for word against their lyric pages). Phone = remote; sideways or `?screen` = words only. Row `ls|sing` carries the slide and that part of the tune; the wall (act `sing`) is optional.
