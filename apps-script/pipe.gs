// ============================================================
// PIPE (2026-12-09). Kyle: "I should not have to edit Apps Script moving forward."
// This file only COPIES raw data into Supabase site_data. The website (hubdata.js) builds
// every plan, calendar strip, home calendar and hill-run board from these copies, so new
// features and rule changes are website-only. Nothing here should ever need editing:
//   - every tab of this spreadsheet is copied (except the big log tabs in PIPE_SKIP)
//     → doc 'raw:sheet' within about a minute of an edit
//   - the "Pipe" tab lists calendars and other spreadsheets to copy (add a row there):
//       Type     | Name          | ID                          | Who
//       calendar | Kyle          | kyleedwardhoegh@gmail.com   | Kyle
//       sheet    | Hill Run Log  | <spreadsheet id>            |
//     → docs 'raw:cal' (every event from the Monday before last through 5 weeks out) and
//       'raw:extra' (first tab of each listed spreadsheet), every 5 minutes
// It lives in its own file next to workout_hub_backend.gs and reuses its Supabase helpers
// (v3On, v3PutDocs, v2CacheGen). Run pipeInstall once (Claude did, 2026-12-09).
// ============================================================

var PIPE_SKIP = ['Set Log', 'Completion Log', 'Daily Assignments', 'Drill Feedback', 'Exercise Library'];
var PIPE_TAB = 'Pipe';

function pipeCell(v, tz) {
  if (v instanceof Date) {
    var hm = Utilities.formatDate(v, tz, 'HH:mm');
    return Utilities.formatDate(v, tz, hm === '00:00' ? 'yyyy-MM-dd' : "yyyy-MM-dd'T'HH:mm");
  }
  return v;
}

function pipeRows(sh, tz) {
  var vals = sh.getDataRange().getValues();
  if (!vals.length) return [];
  var head = vals.shift().map(function (h) { return String(h).trim(); });
  return vals.filter(function (r) { return r.some(function (c) { return c !== ''; }); }).map(function (r) {
    var o = {};
    head.forEach(function (h, i) { if (h) o[h] = pipeCell(r[i], tz); });
    return o;
  });
}

function pipeTabs() {
  var ss = SpreadsheetApp.getActiveSpreadsheet(), tz = Session.getScriptTimeZone(), tabs = {};
  ss.getSheets().forEach(function (sh) {
    var n = sh.getName();
    if (PIPE_SKIP.indexOf(n) > -1 || n.charAt(0) === '_') return;
    tabs[n] = pipeRows(sh, tz);
  });
  return v3PutDocs([{ id: 'raw:sheet', data: { tz: tz, tabs: tabs } }], false);
}

function pipeConfig() {
  var sh = SpreadsheetApp.getActiveSpreadsheet().getSheetByName(PIPE_TAB);
  return sh ? pipeRows(sh, Session.getScriptTimeZone()) : [];
}

function pipeCalendars() {
  var tz = Session.getScriptTimeZone(), now = new Date();
  var monday = new Date(now.getFullYear(), now.getMonth(), now.getDate() - ((now.getDay() + 6) % 7));
  var from = new Date(monday.getFullYear(), monday.getMonth(), monday.getDate() - 7);
  var to = new Date(monday.getFullYear(), monday.getMonth(), monday.getDate() + 36);
  var cals = [], events = [];
  pipeConfig().forEach(function (c) {
    if (String(c['Type']).toLowerCase() !== 'calendar' || !c['ID']) return;
    var id = String(c['ID']).trim();
    cals.push({ name: String(c['Name'] || ''), id: id, who: String(c['Who'] || '').split(',').map(function (x) { return x.trim(); }).filter(String) });
    try {
      if (typeof Calendar === 'undefined') { pipeCalApp(id, from, to, tz, events); return; }
      var token = null;
      do {
        var res = Calendar.Events.list(id, { timeMin: from.toISOString(), timeMax: to.toISOString(), singleEvents: true, maxResults: 2500, pageToken: token });
        (res.items || []).forEach(function (it) {
          if (it.status === 'cancelled' || !it.start) return;
          events.push({
            cal: id, title: it.summary || '', allDay: !!it.start.date,
            start: it.start.date || it.start.dateTime, end: (it.end && (it.end.date || it.end.dateTime)) || '',
            location: it.location || '', notes: String(it.description || '').slice(0, 3000), link: it.htmlLink || '',
            guests: (it.attendees || []).map(function (a) { return String(a.email || '').toLowerCase(); })
          });
        });
        token = res.nextPageToken;
      } while (token);
    } catch (e) { console.error('pipe calendar ' + id + ' ' + e); }
  });
  return v3PutDocs([{ id: 'raw:cal', data: { tz: tz, from: Utilities.formatDate(from, tz, 'yyyy-MM-dd'), cals: cals, events: events } }], false);
}

// Without the "Google Calendar API" service (Services +) there are no event links; CalendarApp has the rest.
function pipeCalApp(id, from, to, tz, events) {
  var cal = CalendarApp.getCalendarById(id);
  if (!cal) return;
  cal.getEvents(from, to).forEach(function (ev) {
    var allDay = ev.isAllDayEvent(), guests = [];
    try { guests = ev.getGuestList().map(function (g) { return String(g.getEmail() || '').toLowerCase(); }); } catch (e) {}
    events.push({
      cal: id, title: ev.getTitle() || '', allDay: allDay,
      start: allDay ? Utilities.formatDate(ev.getAllDayStartDate(), tz, 'yyyy-MM-dd') : Utilities.formatDate(ev.getStartTime(), tz, "yyyy-MM-dd'T'HH:mm:ssXXX"),
      end: allDay ? Utilities.formatDate(ev.getAllDayEndDate(), tz, 'yyyy-MM-dd') : Utilities.formatDate(ev.getEndTime(), tz, "yyyy-MM-dd'T'HH:mm:ssXXX"),
      location: ev.getLocation() || '', notes: String(ev.getDescription() || '').slice(0, 3000), link: '', guests: guests
    });
  });
}

function pipeExtras() {
  var tz = Session.getScriptTimeZone(), out = {};
  pipeConfig().forEach(function (c) {
    if (String(c['Type']).toLowerCase() !== 'sheet' || !c['ID']) return;
    try { out[String(c['Name'])] = pipeRows(SpreadsheetApp.openById(String(c['ID']).trim()).getSheets()[0], tz); }
    catch (e) { console.error('pipe sheet ' + c['Name'] + ' ' + e); }
  });
  return v3PutDocs([{ id: 'raw:extra', data: out }], false);
}

// Every minute: the Sheet copy when it changed (onEdit / onChange bump v2gen), the rest every 5 minutes.
function pipeTick() {
  if (!v3On()) return;
  var props = PropertiesService.getScriptProperties(), gen = v2CacheGen();
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(5000)) return;
  try {
    if (props.getProperty('pipegen') !== gen) { pipeTabs(); props.setProperty('pipegen', gen); }
    var last = Number(props.getProperty('pipecal') || 0);
    if (Date.now() - last > 290000) {
      props.setProperty('pipecal', String(Date.now()));
      try { pipeCalendars(); } catch (e) { console.error('pipeCalendars ' + e); }
      try { pipeExtras(); } catch (e) { console.error('pipeExtras ' + e); }
    }
  } finally { lock.releaseLock(); }
}

// Run once: makes the Pipe tab (from the calendars this script already used), starts the
// every-minute trigger, and publishes everything now. Safe to re-run.
function pipeInstall() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  if (!ss.getSheetByName(PIPE_TAB)) {
    var sh = ss.insertSheet(PIPE_TAB);
    var rows = [['Type', 'Name', 'ID', 'Who'],
      ['calendar', 'Kyle', 'kyleedwardhoegh@gmail.com', 'Kyle'],
      ['calendar', 'Logan', 'loganhoegh@gmail.com', 'Logan'],
      ['calendar', 'Family', 'family15716951609174210844@group.calendar.google.com', 'Kyle, Logan'],
      ['calendar', 'Crossbar', 'rpld6sdps6l5trpdmsl1r56h12phcccv@import.calendar.google.com', ''],
      ['calendar', 'Nellie team (OMGBA 7th Girls 1)', 'rk859ieslvn83ql5tfr1c8ru4utqa794@import.calendar.google.com', 'Nellie'],
      ['calendar', 'Nash team (OMGBA 5th Boys 1)', '0hjeajmuvq49iccobne38jc3mp6516jp@import.calendar.google.com', 'Nash'],
      ['sheet', 'Hill Run Log', '1AJr0Xv4Av8eC120ihrNgUqJkyvzEhejtvLx6DY2LQBA', '']];
    sh.getRange(1, 1, rows.length, 4).setValues(rows);
    sh.getRange(1, 1, 1, 4).setFontWeight('bold');
    sh.setFrozenRows(1);
  }
  var has = ScriptApp.getProjectTriggers().some(function (t) { return t.getHandlerFunction() === 'pipeTick'; });
  if (!has) ScriptApp.newTrigger('pipeTick').timeBased().everyMinutes(1).create();
  PropertiesService.getScriptProperties().deleteProperty('pipegen');
  PropertiesService.getScriptProperties().deleteProperty('pipecal');
  pipeTick();
  console.log('Pipe installed: raw:sheet, raw:cal, raw:extra published.');
}
