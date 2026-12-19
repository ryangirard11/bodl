/**
 * BODLS stats sheet: receives game reports from the BODLS stats reporter and files them.
 *
 * Paste this whole file into the sheet's Apps Script (Extensions > Apps Script), save, then
 * Deploy > New deployment > type "Web app", Execute as "Me", Who has access "Anyone", Deploy.
 * The web app URL it gives you goes in each player's report_settings.txt (url=...).
 *
 * Tabs it keeps (made automatically the first time a report arrives):
 *   Games    one row per game (both coaches reporting the same game counts once, and confirms it)
 *   Teams    two rows per game: each team's totals that game
 *   Players  one row per kid per game: batting and pitching
 *   Reports  every report received, with the raw data, for checking
 *   Box Scores  a newspaper-style box score for every game (line score, batting, pitching), newest at the bottom;
 *               the "Box score" link on each Games row jumps to it
 */

var KEY = 'deb740e41180';     // must match key= in report_settings.txt
var SCRIPT_VERSION = 4;   // 4 = box score batting columns in the league sheet's order (3 dressed up the box scores)
var MISMATCH_HOURS = 3;
var SAME_GAME_MINUTES = 30;               // reports with the same teams, score and line score this close together are one game
var TEAM_NAMES = {101: 'Bombers', 102: 'Fishes', 103: 'Hornets', 104: 'Melonheads', 105: 'Monsters', 106: 'Wombats',
  122: 'Angels', 123: 'Flippy Floppy Penguins', 124: 'Braves', 125: 'Edgar Allan Crows', 126: 'Red Sox', 127: 'Infield Flies',
  128: 'Bean Pushers', 129: 'Reds', 130: 'Goofy Goobers', 131: 'Magic Bats', 132: 'Guangdong Tigers', 133: 'Dreidel Ducks',
  134: 'Astros', 135: 'Royals', 136: 'Dodgers', 137: 'Beers', 138: 'Moldy Trees', 139: 'Rally Rompers', 140: 'Frickbear Funtimes',
  141: 'Mets', 142: 'The Feud', 143: 'Phillies', 144: "Average Joe's", 145: 'Lucky Duckies', 146: 'Major Monopolies',
  147: 'Delvecchio Dingers', 148: 'Cardinals', 149: 'Typhlosion', 150: 'Rainbow River Otters', 151: 'Blue Jays'};                   // two different reports of the same matchup this close together get flagged

var BAT = ['G', 'AB', 'H', '1B', '2B', '3B', 'HR', 'RBI', 'R', 'BB', 'SO', 'SB', 'E'];
var PIT = ['BF', 'HA', 'RA', 'K', 'BBA', 'PT', 'B', 'S', 'OUTS'];

var HEAD = {
  Games: ['Game ID', 'Played', 'Status', 'Reports', 'Version', 'Field #', 'Field', 'Online', 'Innings',
          'Away team', 'Away R', 'Away H', 'Away E', 'Home team', 'Home R', 'Home H', 'Home E',
          'Winner', 'Loser', 'Away coach', 'Home coach', 'Away line', 'Home line', 'Away #', 'Home #', 'Last report', 'Box score'],
  Teams: ['Game ID', 'Played', 'Team', 'Team #', 'Side', 'Opponent', 'Result', 'R', 'R against', 'H', 'E',
          'AB', '1B', '2B', '3B', 'HR', 'RBI', 'BB', 'SO', 'SB',
          'BF', 'HA', 'K', 'BBA', 'PT', 'IP', 'Coach'],
  Players: ['Game ID', 'Played', 'Team', 'Team #', 'Side', 'Opponent', 'Result', 'Order', 'Kid #', 'Player']
            .concat(BAT, PIT, ['IP']),
  Reports: ['Received', 'Game ID', 'Result', 'Reporter side', 'Reporter coach', 'Version', 'Helper', 'Data', 'Note'],
  'Box Scores': []
};

function doGet(e) {
  return json_({ok: true, script: SCRIPT_VERSION, sheet: SpreadsheetApp.getActiveSpreadsheet().getName()});
}

function doPost(e) {
  var r;
  try {
    var data = JSON.parse(e.postData.contents);
    if (data.key !== KEY) return json_({ok: false, error: 'wrong league key'});
    var lock = LockService.getScriptLock();
    lock.waitLock(30000);
    try {
      r = file_(SpreadsheetApp.getActiveSpreadsheet(), data, new Date());
    } finally {
      lock.releaseLock();
    }
  } catch (err) {
    return json_({ok: false, error: String(err && err.message || err)});
  }
  return json_(r);
}

function json_(o) {
  return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON);
}

function sheet_(ss, name) {
  var sh = ss.getSheetByName(name);
  if (!sh) {
    sh = ss.insertSheet(name);
    if (HEAD[name].length) {
      sh.getRange(1, 1, 1, HEAD[name].length).setValues([HEAD[name]]).setFontWeight('bold');
      sh.setFrozenRows(1);
    }
  } else if (HEAD[name].length && sh.getLastColumn() < HEAD[name].length) {
    // an older version of this script made the tab: add the new column headings
    sh.getRange(1, 1, 1, HEAD[name].length).setValues([HEAD[name]]).setFontWeight('bold');
  }
  return sh;
}

function rows_(sh) {
  var n = sh.getLastRow();
  if (n < 2) return [];
  return sh.getRange(2, 1, n - 1, Math.max(sh.getLastColumn(), 1)).getValues();
}

function result_(mine, theirs) {
  return mine > theirs ? 'W' : mine < theirs ? 'L' : 'T';
}

function ip_(outs) {
  return Math.round(outs / 3 * 100) / 100;
}

/** Files one report. Returns {ok, gameId, result} where result is new, confirmed, repeat or mismatch. */
function file_(ss, d, now) {
  fixNames_(d);
  var g = d.game, id = d.gameId, played = d.played ? new Date(d.played) : now;
  var games = sheet_(ss, 'Games'), reports = sheet_(ss, 'Reports');
  var side = d.reporter && d.reporter.side || '';
  var coach = d.reporter && d.reporter.coach || '';
  var all = rows_(games), at = -1;
  for (var i = 0; i < all.length; i++) if (String(all[i][0]) === id) { at = i; break; }
  var result, note = '';
  if (at < 0) {
    // The two computers count a few small things (a pitch, an at-bat) a little differently, so the other coach's
    // report of the same game can get a different ID. Same teams, score and line score within half an hour = same game.
    at = sameGame_(all, g, played);
    if (at >= 0) {
      var firstRaw = rows_(reports).filter(function (r) { return String(r[1]) === String(all[at][0]) && r[2] !== 'repeat'; });
      note = firstRaw.length ? statDiffs_(firstRaw[0][7], d) : '';
      note = (note ? 'Same game as ' + all[at][0] + '; small stat differences (first report kept): ' + note
                   : 'Same game as ' + all[at][0]);
      id = String(all[at][0]);
    }
  }

  if (at >= 0) {
    // the same game again: the other coach confirms it, or the same coach sent it twice
    var prev = rows_(reports).filter(function (r) { return String(r[1]) === id && r[2] !== 'repeat'; });
    var seen = prev.some(function (r) { return r[3] === side && r[4] === coach; });
    result = seen ? 'repeat' : 'confirmed';
    if (!seen) {
      var row = at + 2, c = HEAD.Games;
      var n = Number(all[at][c.indexOf('Reports')]) + 1;
      games.getRange(row, c.indexOf('Reports') + 1).setValue(n);
      if (String(all[at][2]).indexOf('Check') < 0) games.getRange(row, 3).setValue('Confirmed by both coaches');
      games.getRange(row, c.indexOf('Last report') + 1).setValue(now);
      var coachCol = side === 'away' ? 'Away coach' : side === 'home' ? 'Home coach' : '';
      if (coachCol && coach && !all[at][c.indexOf(coachCol)]) games.getRange(row, c.indexOf(coachCol) + 1).setValue(coach);
    }
  } else {
    result = 'new';
    var A = g.away, H = g.home;
    var status = 'Reported by one coach';
    // the same matchup reported by the other coach with different numbers means the two games didn't match
    // (a doubleheader where each coach reports a different game also lands here, so it's a "check", not an error)
    var c = HEAD.Games, reps = side ? rows_(reports) : [];
    for (var j = 0; j < all.length; j++) {
      var r = all[j];
      if (side && r[c.indexOf('Away #')] == A.teamNo && r[c.indexOf('Home #')] == H.teamNo &&
          Math.abs(new Date(r[1]).getTime() - played.getTime()) < MISMATCH_HOURS * 3600000 &&
          Number(r[c.indexOf('Reports')]) === 1 &&
          !reps.some(function (x) { return String(x[1]) === String(r[0]) && x[3] === side; })) {
        status = 'Check: differs from game ' + r[0];
        games.getRange(j + 2, 3).setValue('Check: differs from game ' + id);
        result = 'mismatch';
      }
    }
    var box = boxScore_(ss, d, id, played);
    var winner = A.runs > H.runs ? A.team : H.runs > A.runs ? H.team : '';
    var loser = A.runs > H.runs ? H.team : H.runs > A.runs ? A.team : '';
    games.appendRow([id, played, status, 1, d.version, g.field, g.fieldName, g.online ? 'Yes' : 'No', g.innings,
                     A.team, A.runs, A.hits, A.errors, H.team, H.runs, H.hits, H.errors, winner, loser,
                     A.coach || '', H.coach || '', (g.line.away || []).join(' '), (g.line.home || []).join(' '),
                     A.teamNo, H.teamNo, now,
                     '=HYPERLINK("#gid=' + box.sheetId + '&range=A' + box.row + '","Box score")']);

    var teams = sheet_(ss, 'Teams'), players = sheet_(ss, 'Players'), prow = [], trow = [];
    ['away', 'home'].forEach(function (s) {
      var me = g[s], them = g[s === 'away' ? 'home' : 'away'], res = result_(me.runs, them.runs);
      var kids = d.players.filter(function (p) { return p.side === s; });
      var sum = function (k) { return kids.reduce(function (t, p) { return t + (Number(p[k]) || 0); }, 0); };
      trow.push([id, played, me.team, me.teamNo, s, them.team, res, me.runs, them.runs, me.hits, me.errors,
                 sum('AB'), sum('1B'), sum('2B'), sum('3B'), sum('HR'), sum('RBI'), sum('BB'), sum('SO'), sum('SB'),
                 sum('BF'), sum('HA'), sum('K'), sum('BBA'), sum('PT'), ip_(sum('OUTS')), me.coach || '']);
      kids.forEach(function (p) {
        prow.push([id, played, me.team, me.teamNo, s, them.team, res, p.slot, p.kid, p.name]
          .concat(BAT.map(function (k) { return p[k]; }), PIT.map(function (k) { return p[k]; }), [ip_(p.OUTS)]));
      });
    });
    teams.getRange(teams.getLastRow() + 1, 1, trow.length, trow[0].length).setValues(trow);
    if (prow.length) players.getRange(players.getLastRow() + 1, 1, prow.length, prow[0].length).setValues(prow);
  }

  var raw = JSON.stringify(d, function (k, v) { return k === 'key' ? undefined : v; });
  reports.appendRow([now, id, result, side, coach, d.version, d.helper || '', raw.slice(0, 45000), note]);
  return {ok: true, gameId: id, result: result};
}

/** Box score colours (change these to restyle every box score; then run tidyUp to redo the old ones). */
var BOX = {title: '#1f3864', titleInk: '#ffffff', sub: '#eef2f8', subInk: '#5f6368', head: '#dbe5f1',
           band: '#f7f9fc', ink: '#202124', zero: '#b7b7b7', hr: '#fff2cc', err: '#c0392b', line: '#9fb3d1'};

/** Writes one game's box score at the bottom of the Box Scores tab. Returns {sheetId, row} of its first line. */
function boxScore_(ss, d, id, played) {
  var g = d.game, sh = sheet_(ss, 'Box Scores');
  var away = g.line.away || [], home = g.line.home || [];
  var inn = Math.max(away.length, home.length, g.innings || 0);
  var BC = ['AB', 'H', '1B', '2B', '3B', 'HR', 'RBI', 'R', 'BB', 'SO', 'SB', 'E'];   // same order as the league sheet
  var PC = ['IP', 'BF', 'H', 'R', 'BB', 'K', 'Pitches'];
  var W = Math.max(BC.length + 1, inn + 4), rows = [], kinds = [], band = [];
  var pad = function (r) { r = r.slice(0, W); while (r.length < W) r.push(''); return r; };
  var add = function (r, kind, b) { rows.push(pad(r)); kinds.push(kind || ''); band.push(!!b); };
  var num = function (v) { return Number(v) || 0; };
  var A = g.away, H = g.home, aWin = num(A.runs) > num(H.runs), hWin = num(H.runs) > num(A.runs);

  // title: "Away 4  at  Home 6", then field, date, coaches and game id
  var date = Utilities.formatDate(played, Session.getScriptTimeZone(), 'EEE MMM d, yyyy  h:mm a');
  add(['FINAL     ' + A.team + '  ' + A.runs + '   at   ' + H.team + '  ' + H.runs], 'title');
  var sub = [g.fieldName || '', date, g.online ? 'Online' : ''];
  if (A.coach || H.coach) sub.push((A.coach || '?') + ' vs ' + (H.coach || '?'));
  sub.push('Game ' + id);
  add([sub.filter(String).join('   ·   ')], 'sub');
  add([], 'gap');

  // line score
  var head = [''];
  for (var i = 1; i <= inn; i++) head.push(i);
  add(head.concat(['R', 'H', 'E']), 'lhead');
  var ln = function (t, l, win) {
    var r = [t.team];
    for (var i = 0; i < inn; i++) r.push(i < l.length ? l[i] : (t === H && i === inn - 1 ? 'X' : ''));
    add(r.concat([t.runs, t.hits, t.errors]), win ? 'lwin' : 'lrow');
  };
  ln(A, away, aWin); ln(H, home, hWin);

  ['away', 'home'].forEach(function (s) {
    var t = g[s], kids = d.players.filter(function (p) { return p.side === s; })
                                  .sort(function (a, b) { return a.slot - b.slot; });
    add([], 'gap');
    add([t.team.toUpperCase() + '  BATTING'].concat(BC), 'thead');
    kids.forEach(function (p, n) { add([p.name].concat(BC.map(function (k) { return num(p[k]); })), 'bat', n % 2); });
    add(['Totals'].concat(BC.map(function (k) {
      return kids.reduce(function (n, p) { return n + num(p[k]); }, 0);
    })), 'total');
    var arms = kids.filter(function (p) { return num(p.BF) > 0 || num(p.OUTS) > 0; });
    if (arms.length) {
      add([], 'gap');
      add([t.team.toUpperCase() + '  PITCHING'].concat(PC), 'thead');
      arms.forEach(function (p, n) {
        add([p.name, ipText_(num(p.OUTS)), num(p.BF), num(p.HA), num(p.RA), num(p.BBA), num(p.K), num(p.PT)], 'pit', n % 2);
      });
    }
  });
  add([], 'gap'); add([], 'gap');

  // formats, built as grids so the whole box score is written in a few calls
  var bg = [], fw = [], fc = [], ha = [], fs = [], nf = [];
  rows.forEach(function (r, y) {
    var k = kinds[y], b = [], w = [], c = [], h = [], z = [], f = [];
    var used = k === 'lhead' || k === 'lrow' || k === 'lwin' ? inn + 4 : k === 'pit' ? PC.length + 1 :
               k === 'thead' && r[1] === 'IP' ? PC.length + 1 : BC.length + 1;
    for (var x = 0; x < W; x++) {
      var v = r[x], inBox = x < used, bgc = null, wt = 'normal', col = BOX.ink, al = x ? 'center' : 'left', sz = 10;
      if (k === 'title') { bgc = BOX.title; col = BOX.titleInk; wt = 'bold'; sz = 13; al = 'left'; }
      else if (k === 'sub') { bgc = BOX.sub; col = BOX.subInk; sz = 9; al = 'left'; }
      else if ((k === 'lhead' || k === 'thead') && inBox) { bgc = BOX.head; wt = 'bold'; sz = k === 'thead' && !x ? 9 : 10; }
      else if ((k === 'lrow' || k === 'lwin') && inBox) {
        wt = k === 'lwin' ? 'bold' : 'normal';
        if (x > inn) wt = 'bold';
      }
      else if (k === 'total' && inBox) { wt = 'bold'; }
      else if ((k === 'bat' || k === 'pit') && inBox) {
        if (band[y]) bgc = BOX.band;
        if (x && v === 0) col = BOX.zero;
        if (k === 'bat' && x && BC[x - 1] === 'HR' && v > 0) { bgc = BOX.hr; wt = 'bold'; }
        if (k === 'bat' && x && BC[x - 1] === 'E' && v > 0) col = BOX.err;
      }
      b.push(bgc); w.push(wt); c.push(col); h.push(al); z.push(sz);
      f.push((k === 'pit' && x === 1) ? '@' : 'General');
    }
    bg.push(b); fw.push(w); fc.push(c); ha.push(h); fs.push(z); nf.push(f);
  });

  var top = sh.getLastRow() + 1;
  if (top === 1) top = 2;            // leave the first row empty so the tab never looks like a table
  var all = sh.getRange(top, 1, rows.length, W);
  all.setNumberFormats(nf).setValues(rows).setBackgrounds(bg).setFontWeights(fw).setFontColors(fc)
     .setHorizontalAlignments(ha).setFontSizes(fs).setVerticalAlignment('middle');

  // merges, borders and row heights
  var SOLID = SpreadsheetApp.BorderStyle.SOLID, MED = SpreadsheetApp.BorderStyle.SOLID_MEDIUM;
  kinds.forEach(function (k, y) {
    var row = top + y;
    if (k === 'title' || k === 'sub') { sh.getRange(row, 1, 1, W).merge(); }
    if (k === 'title') sh.setRowHeight(row, 30);
    if (k === 'lhead') {
      sh.getRange(row, 1, 3, inn + 4).setBorder(true, true, true, true, null, null, BOX.line, SOLID);
      sh.getRange(row, inn + 2, 3, 3).setBorder(null, true, null, null, null, null, BOX.line, SOLID);
    }
    if (k === 'thead') {
      var n = rows[y][1] === 'IP' ? PC.length + 1 : BC.length + 1;
      sh.getRange(row, 1, 1, n).setBorder(null, null, true, null, null, null, BOX.line, SOLID);
    }
    if (k === 'total') sh.getRange(row, 1, 1, BC.length + 1).setBorder(true, null, true, null, null, null, BOX.title, MED);
  });

  // tab look: no gridlines, a wide name column, narrow stat columns
  sh.setHiddenGridlines(true);
  sh.setColumnWidth(1, 200);
  if (sh.getMaxColumns() < W) sh.insertColumnsAfter(sh.getMaxColumns(), W - sh.getMaxColumns());
  sh.setColumnWidths(2, W - 1, 46);
  return {sheetId: sh.getSheetId(), row: top};
}

/** Innings pitched the way box scores write it: 5 outs -> "1.2". */
function ipText_(outs) {
  return Math.floor(outs / 3) + '.' + (outs % 3);
}

/** Fills in team names from team numbers (older reporters sent "Team 137"). */
function fixNames_(d) {
  ['away', 'home'].forEach(function (s) {
    var t = d.game && d.game[s];
    if (t && TEAM_NAMES[t.teamNo] && /^(Team \d+|\?)?$/.test(String(t.team || ''))) t.team = TEAM_NAMES[t.teamNo];
  });
}

/** Index of the Games row that is the same game (teams, score, hits, line score, played within 30 min), or -1. */
function sameGame_(all, g, played) {
  var c = HEAD.Games, col = function (n) { return c.indexOf(n); };
  var la = (g.line.away || []).join(' '), lh = (g.line.home || []).join(' ');
  for (var j = 0; j < all.length; j++) {
    var r = all[j];
    if (Number(r[col('Away #')]) === Number(g.away.teamNo) && Number(r[col('Home #')]) === Number(g.home.teamNo) &&
        Number(r[col('Away R')]) === Number(g.away.runs) && Number(r[col('Home R')]) === Number(g.home.runs) &&
        Number(r[col('Away H')]) === Number(g.away.hits) && Number(r[col('Home H')]) === Number(g.home.hits) &&
        String(r[col('Away line')]) === la && String(r[col('Home line')]) === lh &&
        Math.abs(new Date(r[1]).getTime() - played.getTime()) < SAME_GAME_MINUTES * 60000) return j;
  }
  return -1;
}

/** What differs between the first report (its raw JSON) and this one, e.g. "Libby Futterman AB 3/2". */
function statDiffs_(firstJson, d) {
  var first;
  try { first = JSON.parse(firstJson); } catch (e) { return ''; }
  var key = function (p) { return p.side + ':' + p.slot + ':' + p.kid; }, mine = {}, out = [];
  d.players.forEach(function (p) { mine[key(p)] = p; });
  (first.players || []).forEach(function (p) {
    var q = mine[key(p)];
    if (!q) return;
    var ks = BAT.concat(PIT).filter(function (k) { return Number(p[k]) !== Number(q[k]); });
    if (ks.length) out.push(p.name + ' ' + ks.map(function (k) { return k + ' ' + p[k] + '/' + q[k]; }).join(', '));
  });
  return out.join('; ');
}

/**
 * Run this once from the Apps Script editor (pick "tidyUp" next to Debug, then Run) after updating the script.
 * It fixes "Team 137" names, merges games that both coaches reported but got two rows, and (re)makes every box score.
 * Safe to run again any time.
 */
function tidyUp() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var lock = LockService.getScriptLock();
  lock.waitLock(30000);
  try {
    var games = sheet_(ss, 'Games'), teams = sheet_(ss, 'Teams'), players = sheet_(ss, 'Players');
    var reports = sheet_(ss, 'Reports'), c = HEAD.Games;

    // 1. team names
    [[games, ['Away team', 'Home team', 'Winner', 'Loser'], c], [teams, ['Team', 'Opponent'], HEAD.Teams],
     [players, ['Team', 'Opponent'], HEAD.Players]].forEach(function (x) {
      var sh = x[0], rows = rows_(sh);
      if (!rows.length) return;
      x[1].forEach(function (name) {
        var k = x[2].indexOf(name), changed = false;
        var colv = rows.map(function (r) {
          var m = /^Team (\d+)$/.exec(String(r[k]));
          if (m && TEAM_NAMES[m[1]]) { changed = true; return [TEAM_NAMES[m[1]]]; }
          return [r[k]];
        });
        if (changed) sh.getRange(2, k + 1, colv.length, 1).setValues(colv);
      });
    });

    // 2. merge games that are the same game reported from both computers
    var all = rows_(games), reps = rows_(reports), drop = {};
    for (var j = 1; j < all.length; j++) {
      var r = all[j], g = {away: {teamNo: r[c.indexOf('Away #')], runs: r[c.indexOf('Away R')], hits: r[c.indexOf('Away H')]},
                           home: {teamNo: r[c.indexOf('Home #')], runs: r[c.indexOf('Home R')], hits: r[c.indexOf('Home H')]},
                           line: {away: String(r[c.indexOf('Away line')]).split(' '),
                                  home: String(r[c.indexOf('Home line')]).split(' ')}};
      var i = sameGame_(all.slice(0, j), g, new Date(r[1]));
      if (i < 0 || drop[all[i][0]]) continue;
      var keep = String(all[i][0]), gone = String(r[0]);
      var sideOf = function (id) { return reps.filter(function (x) { return String(x[1]) === id && x[2] !== 'repeat'; }); };
      var a = sideOf(keep), b = sideOf(gone);
      if (a.some(function (x) { return b.some(function (y) { return x[3] === y[3] && x[4] === y[4]; }); })) continue;
      drop[gone] = keep;
      all[i][c.indexOf('Reports')] = Number(all[i][c.indexOf('Reports')]) + Number(r[c.indexOf('Reports')]);
      all[i][2] = 'Confirmed by both coaches';
      ['Away coach', 'Home coach'].forEach(function (n) { var k = c.indexOf(n); if (!all[i][k]) all[i][k] = r[k]; });
      reps.forEach(function (x, n) {
        if (String(x[1]) !== gone) return;
        var note = (b.length && a.length && x === b[0]) ? statDiffs_(a[0][7], JSON.parse(x[7])) : '';
        reports.getRange(n + 2, 2, 1, 2).setValues([[keep, x[2] === 'repeat' ? 'repeat' : 'confirmed']]);
        reports.getRange(n + 2, HEAD.Reports.indexOf('Note') + 1)
               .setValue('Merged into ' + keep + (note ? '; small stat differences (first report kept): ' + note : ''));
        x[1] = keep;
      });
    }
    var goneIds = Object.keys(drop);
    if (goneIds.length) {
      // statuses that pointed at a merged game no longer apply
      all.forEach(function (r) {
        var m = /^Check: differs from game (\w+)$/.exec(String(r[2]));
        if (m && drop[m[1]]) r[2] = drop[m[1]] === String(r[0]) ? 'Confirmed by both coaches' : 'Reported by one coach';
      });
      var width = Math.min(all[0].length, c.length);
      games.getRange(2, 1, all.length, width).setValues(all.map(function (r) { return r.slice(0, width); }));
      [games, teams, players].forEach(function (sh) {
        var rows = rows_(sh);
        for (var n = rows.length - 1; n >= 0; n--) if (drop[String(rows[n][0])]) sh.deleteRow(n + 2);
      });
    }

    // 3. box scores for every game, from the first report of each
    var box = ss.getSheetByName('Box Scores');
    if (box) {
      box.getRange(1, 1, box.getMaxRows(), box.getMaxColumns()).breakApart();
      box.clear();
      box.setRowHeights(1, box.getMaxRows(), 21);
    } else box = sheet_(ss, 'Box Scores');
    all = rows_(games); reps = rows_(reports);
    var link = c.indexOf('Box score') + 1;
    if (games.getLastColumn() < link) games.getRange(1, 1, 1, c.length).setValues([c]).setFontWeight('bold');
    all.forEach(function (r, n) {
      var first = reps.filter(function (x) { return String(x[1]) === String(r[0]) && x[2] !== 'repeat'; })[0];
      if (!first) return;
      var d;
      try { d = JSON.parse(first[7]); } catch (e) { return; }
      fixNames_(d);
      var b = boxScore_(ss, d, String(r[0]), new Date(r[1]));
      games.getRange(n + 2, link).setFormula('=HYPERLINK("#gid=' + b.sheetId + '&range=A' + b.row + '","Box score")');
    });
    return {merged: goneIds.length, games: all.length};
  } finally {
    lock.releaseLock();
  }
}

