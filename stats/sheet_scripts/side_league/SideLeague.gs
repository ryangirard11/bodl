/**
 * BODLS stats -> side league sheet ("S2 Bottom of the Barrel").
 * Receives game reports from the BODLS stats reporter and dumps them into the hidden tab "Stats Landing Page".
 * It also writes a newspaper-style box score for every game on a "Box Scores" tab (made the first time).
 * It touches no other tab.
 *
 * Setup (once): open the side league sheet, Extensions > Apps Script, delete what's there, paste this whole file, save.
 * Then Deploy > New deployment > type "Web app", Execute as "Me", Who has access "Anyone", Deploy.
 * The web app link it gives you goes in report_settings.txt (url=...), with key= set to KEY below.
 * After later changes: Deploy > Manage deployments > pencil > Version "New version" > Deploy (the link stays the same).
 *
 * Stats Landing Page: one row per kid per game (both teams), with the game info repeated on each row so it's easy
 * to filter / VLOOKUP / QUERY. Batting and pitching columns are in the same order as the coach tabs' game blocks
 * (G AB H 1B 2B 3B HR RBI R BB SO SB E | BF HA RA K BB PT B S IP).
 * When both coaches report the same game it is only written once; the second report just marks it confirmed.
 *
 * Unfinished games (version 4, BODLS 3.2.4 reporters): when an online game disconnects before the final out, the
 * reporter sends the stats from the game's last save, marked unfinished. Those rows get Status "Unfinished: ...".
 * Every report of one game carries the same Lineage (it survives resuming), so when a later save or the finished
 * (resumed) game arrives, the unfinished rows are deleted and replaced; their box score is marked REPLACED.
 * If the game was already reported finished, an unfinished report is ignored.
 */

var KEY = '56444e0429cf';       // side league key: must match key= in report_settings.txt
var SCRIPT_VERSION = 4;   // 4 = unfinished games from saves; 3 = box score batting columns in the league sheet's order (2 added the Box Scores tab)
var TAB = 'Stats Landing Page';
var SAME_GAME_MINUTES = 30;     // same teams, score and line score this close together = the same game
var MISMATCH_HOURS = 3;         // the same matchup reported by the other coach with different numbers gets flagged

var TEAM_NAMES = {101: 'Bombers', 102: 'Fishes', 103: 'Hornets', 104: 'Melonheads', 105: 'Monsters', 106: 'Wombats',
  122: 'Angels', 123: 'Flippy Floppy Penguins', 124: 'Braves', 125: 'Edgar Allan Crows', 126: 'Red Sox', 127: 'Infield Flies',
  128: 'Bean Pushers', 129: 'Reds', 130: 'Goofy Goobers', 131: 'Magic Bats', 132: 'Guangdong Tigers', 133: 'Dreidel Ducks',
  134: 'Astros', 135: 'Royals', 136: 'Dodgers', 137: 'Beers', 138: 'Moldy Trees', 139: 'Rally Rompers', 140: 'Frickbear Funtimes',
  141: 'Mets', 142: 'The Feud', 143: 'Phillies', 144: "Average Joe's", 145: 'Lucky Duckies', 146: 'Major Monopolies',
  147: 'Delvecchio Dingers', 148: 'Cardinals', 149: 'Typhlosion', 150: 'Rainbow River Otters', 151: 'Blue Jays'};

var BAT = ['G', 'AB', 'H', '1B', '2B', '3B', 'HR', 'RBI', 'R', 'BB', 'SO', 'SB', 'E'];
var PIT = ['BF', 'HA', 'RA', 'K', 'BBA', 'PT', 'B', 'S'];          // report keys; BBA shows as "BB" under pitching

var HEAD = ['Game ID', 'Played', 'Status', 'Reported by', 'Field', 'Online', 'Innings',
            'Team', 'Team #', 'Side', 'Coach', 'Opponent', 'Opp coach', 'Result', 'Team R', 'Opp R', 'Team line',
            'Order', 'Kid #', 'Player']
  .concat(BAT, ['BF', 'HA', 'RA', 'K', 'BB (pitching)', 'PT', 'B', 'S', 'IP', 'Outs', 'Version', 'Received', 'Box score',
                'Lineage', 'Save #']);
var C = {};
HEAD.forEach(function (h, i) { C[h] = i; });

function doGet(e) {
  // unfinished: true tells 3.2.4 reporters this sheet knows unfinished games (older scripts would count them as full games)
  return json_({ok: true, script: 'side-league-' + SCRIPT_VERSION, unfinished: true,
                sheet: SpreadsheetApp.getActiveSpreadsheet().getName()});
}

function doPost(e) {
  var r;
  try {
    var data = JSON.parse(e.postData.contents);
    if (data.key !== KEY) return json_({ok: false, error: 'wrong league key'});
    var lock = LockService.getScriptLock();
    lock.waitLock(30000);
    try {
      r = file_(landing_(), data, new Date());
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

/** The landing tab, with its heading row. Never unhides it. */
function landing_() {
  var ss = SpreadsheetApp.getActiveSpreadsheet();
  var sh = ss.getSheetByName(TAB);
  if (!sh) { sh = ss.insertSheet(TAB); sh.hideSheet(); }
  if (sh.getMaxColumns() < HEAD.length) sh.insertColumnsAfter(sh.getMaxColumns(), HEAD.length - sh.getMaxColumns());
  var top = sh.getRange(1, 1, 1, HEAD.length).getValues()[0];
  if (top.join('|') !== HEAD.join('|')) {
    sh.getRange(1, 1, 1, HEAD.length).setValues([HEAD]).setFontWeight('bold');
    sh.setFrozenRows(1);
  }
  return sh;
}

function rows_(sh) {
  var n = sh.getLastRow();
  return n < 2 ? [] : sh.getRange(2, 1, n - 1, HEAD.length).getValues();
}

function result_(mine, theirs) { return mine > theirs ? 'W' : mine < theirs ? 'L' : 'T'; }
function ip_(outs) { return Math.round(outs / 3 * 100) / 100; }

/** Files one report. Returns {ok, gameId, result}: new, confirmed, repeat or mismatch (same words the reporter knows). */
function file_(sh, d, now) {
  fixNames_(d);
  var g = d.game, id = String(d.gameId), played = d.played ? new Date(d.played) : now;
  var side = d.reporter && d.reporter.side || '', coach = d.reporter && d.reporter.coach || '';
  var me = (side || '?') + (coach ? ' (' + coach + ')' : '');
  var all = rows_(sh);
  var unf = d.unfinished || null, lin = String(d.lineage || ''), replaced = false;
  var isUnf = function (r) { return String(r[C['Status']]).indexOf('Unfinished') === 0; };

  // unfinished games: one game = one Lineage. Keep only the furthest report of it; a finished one beats all.
  if (lin) {
    var same = all.filter(function (r) { return String(r[C['Lineage']]) === lin; });
    if (unf) {
      var fin = same.filter(function (r) { return !isUnf(r); });
      if (fin.length) return {ok: true, gameId: String(fin[0][C['Game ID']]), result: 'finished-already'};
      var later = same.filter(function (r) { return Number(r[C['Save #']]) > Number(unf.checkpoint); });
      if (later.length) return {ok: true, gameId: String(later[0][C['Game ID']]), result: 'older'};
    }
    var drop = same.filter(function (r) {
      if (!isUnf(r)) return false;
      if (!unf) return true;                                       // the finished game replaces every save of it
      if (Number(r[C['Save #']]) < Number(unf.checkpoint)) return true;   // a later save of it
      // the same save: the host's computer has the live stats (the guest gets them in batches), so it wins
      return String(r[C['Game ID']]) === id && unf.host && String(r[C['Reported by']]).indexOf('[host]') < 0;
    });
    if (drop.length) {
      var keepBy = drop.filter(function (r) { return String(r[C['Game ID']]) === id; })
                       .map(function (r) { return String(r[C['Reported by']]); })[0];
      removeGames_(sh, drop);
      all = rows_(sh);
      replaced = !keepBy;
      if (keepBy) me = keepBy + ', ' + me;
    }
  }
  if (unf && unf.host) me += ' [host]';

  // the same game already here? first by ID, then (the two PCs can count a pitch differently) by teams/score/line
  var hit = all.filter(function (r) { return String(r[C['Game ID']]) === id; });
  if (unf) {
    if (hit.length) {
      var by0 = String(hit[0][C['Reported by']]);
      if (by0.split(', ').indexOf(me) >= 0) return {ok: true, gameId: id, result: 'repeat'};
      setForGame_(sh, all, id, {'Reported by': by0 + ', ' + me});
      return {ok: true, gameId: id, result: 'confirmed'};
    }
  } else if (!hit.length) {
    var la = (g.line.away || []).join(' '), lh = (g.line.home || []).join(' ');
    hit = all.filter(function (r) {
      var away = r[C['Side']] === 'away';
      return !isUnf(r) && Number(r[C['Team #']]) === Number(away ? g.away.teamNo : g.home.teamNo) &&
             Number(r[C['Team R']]) === Number(away ? g.away.runs : g.home.runs) &&
             Number(r[C['Opp R']]) === Number(away ? g.home.runs : g.away.runs) &&
             String(r[C['Team line']]) === (away ? la : lh) &&
             Math.abs(new Date(r[C['Played']]).getTime() - played.getTime()) < SAME_GAME_MINUTES * 60000;
    });
    if (hit.length) id = String(hit[0][C['Game ID']]);
  }

  if (hit.length) {
    var by = String(hit[0][C['Reported by']]);
    if (by.split(', ').indexOf(me) >= 0) return {ok: true, gameId: id, result: 'repeat'};
    var status = String(hit[0][C['Status']]).indexOf('Check') === 0 ? hit[0][C['Status']] : 'Confirmed by both coaches';
    setForGame_(sh, all, id, {'Status': status, 'Reported by': by + ', ' + me});
    // fill in a coach name the first report didn't have
    all.forEach(function (r, n) {
      if (String(r[C['Game ID']]) !== id) return;
      var t = g[r[C['Side']]], o = g[r[C['Side']] === 'away' ? 'home' : 'away'];
      if (!r[C['Coach']] && t && t.coach) sh.getRange(n + 2, C['Coach'] + 1).setValue(t.coach);
      if (!r[C['Opp coach']] && o && o.coach) sh.getRange(n + 2, C['Opp coach'] + 1).setValue(o.coach);
    });
    return {ok: true, gameId: id, result: 'confirmed'};
  }

  // a new game. If the other coach already reported this matchup with different numbers, flag both.
  var result = replaced ? 'replaced' : unf ? 'unfinished' : 'new', status = 'Reported by one coach', seen = {};
  if (unf) {
    status = 'Unfinished: saved at ' + (unf.half % 2 ? 'bottom' : 'top') + ' of inning ' + (Math.floor(unf.half / 2) + 1) +
             ', ' + unf.outs + ' out' + (unf.outs === 1 ? '' : 's');
  }
  all.forEach(function (r) {
    var gid = String(r[C['Game ID']]);
    if (unf || isUnf(r) || seen[gid] || r[C['Side']] !== 'away') return;
    seen[gid] = 1;
    var by = String(r[C['Reported by']]);
    var sameMatchup = Number(r[C['Team #']]) === Number(g.away.teamNo) &&
                      String(r[C['Opponent']]) === String(g.home.team);
    var close = Math.abs(new Date(r[C['Played']]).getTime() - played.getTime()) < MISMATCH_HOURS * 3600000;
    var otherCoachOnly = by.indexOf(',') < 0 && by.indexOf(side) !== 0;
    if (side && sameMatchup && close && otherCoachOnly) {
      status = 'Check: differs from game ' + gid;
      setForGame_(sh, all, gid, {'Status': 'Check: differs from game ' + id});
      result = 'mismatch';
    }
  });

  var box = boxScore_(SpreadsheetApp.getActiveSpreadsheet(), d, id, played);
  var link = '=HYPERLINK("#gid=' + box.sheetId + '&range=A' + box.row + '","Box score")';
  var out = [];
  ['away', 'home'].forEach(function (s) {
    var t = g[s], o = g[s === 'away' ? 'home' : 'away'];
    d.players.filter(function (p) { return p.side === s; })
             .sort(function (a, b) { return a.slot - b.slot; })
             .forEach(function (p) {
      out.push([id, played, status, me, g.fieldName || ('Field ' + g.field), g.online ? 'Yes' : 'No', g.innings,
                t.team, t.teamNo, s, t.coach || '', o.team, o.coach || '', result_(t.runs, o.runs), t.runs, o.runs,
                (g.line[s] || []).join(' '), p.slot, p.kid, p.name]
        .concat(BAT.map(function (k) { return Number(p[k]) || 0; }),
                PIT.map(function (k) { return Number(p[k]) || 0; }),
                [ip_(Number(p.OUTS) || 0), Number(p.OUTS) || 0, d.version || '', now, link,
                 lin, unf ? Number(unf.checkpoint) : '']));
    });
  });
  if (out.length) {
    var at = sh.getLastRow() + 1;
    if (sh.getMaxRows() < at + out.length - 1) sh.insertRowsAfter(sh.getMaxRows(), out.length);
    var rng = sh.getRange(at, 1, out.length, HEAD.length);
    rng.setNumberFormat('General');
    sh.getRange(at, C['Team line'] + 1, out.length, 1).setNumberFormat('@');   // keep "0 2 1" as text
    rng.setValues(out);
  }
  return {ok: true, gameId: id, result: result};
}

/** Deletes the rows of the given games (an unfinished report that a later one replaces) and marks their box scores. */
function removeGames_(sh, rows) {
  var ids = {};
  rows.forEach(function (r) { ids[String(r[C['Game ID']])] = 1; });
  var n = sh.getLastRow();
  if (n < 2) return;
  var vals = sh.getRange(2, 1, n - 1, HEAD.length).getValues();
  var links = sh.getRange(2, C['Box score'] + 1, n - 1, 1).getFormulas();
  var boxRows = {};
  for (var i = vals.length - 1; i >= 0; i--) {
    if (!ids[String(vals[i][C['Game ID']])]) continue;
    var m = /range=A(\d+)/.exec(links[i][0] || '');
    if (m) boxRows[m[1]] = 1;
    sh.deleteRow(i + 2);
  }
  var box = boxSheet_(SpreadsheetApp.getActiveSpreadsheet());
  Object.keys(boxRows).forEach(function (r) {
    var cell = box.getRange(Number(r), 1), t = String(cell.getValue());
    if (t.indexOf('REPLACED') !== 0) cell.setValue('REPLACED BY A LATER REPORT     ' + t).setBackground(BOX.zero);
  });
}

/** Sets columns on every row of one game. */
function setForGame_(sh, all, id, values) {
  all.forEach(function (r, n) {
    if (String(r[C['Game ID']]) !== id) return;
    Object.keys(values).forEach(function (h) { sh.getRange(n + 2, C[h] + 1).setValue(values[h]); r[C[h]] = values[h]; });
  });
}

/** Box score colours (change these to restyle every box score; then run tidyUp to redo the old ones). */
var BOX = {title: '#1f3864', titleInk: '#ffffff', sub: '#eef2f8', subInk: '#5f6368', head: '#dbe5f1',
           band: '#f7f9fc', ink: '#202124', zero: '#b7b7b7', hr: '#fff2cc', err: '#c0392b', line: '#9fb3d1'};

/** Writes one game's box score at the bottom of the Box Scores tab. Returns {sheetId, row} of its first line. */
function boxScore_(ss, d, id, played) {
  var g = d.game, sh = boxSheet_(ss);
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
  var u = d.unfinished;
  var word = u ? 'UNFINISHED (' + (u.half % 2 ? 'bot ' : 'top ') + (Math.floor(u.half / 2) + 1) + ', ' + u.outs + ' out' +
                 (u.outs === 1 ? '' : 's') + ')' : 'FINAL';
  add([word + '     ' + A.team + '  ' + A.runs + '   at   ' + H.team + '  ' + H.runs], 'title');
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
    for (var i = 0; i < inn; i++) r.push(i < l.length ? l[i] : (t === H && i === inn - 1 && !u ? 'X' : ''));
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

/** The Box Scores tab (made the first time a game arrives). */
function boxSheet_(ss) {
  return ss.getSheetByName('Box Scores') || ss.insertSheet('Box Scores');
}

/** Fills in team names from team numbers (older reporters sent "Team 137"). */
function fixNames_(d) {
  ['away', 'home'].forEach(function (s) {
    var t = d.game && d.game[s];
    if (t && TEAM_NAMES[t.teamNo] && /^(Team \d+|\?)?$/.test(String(t.team || ''))) t.team = TEAM_NAMES[t.teamNo];
  });
}

/** Optional: run from the editor (pick "testReport", Run) to drop a fake game in, then delete its rows. */
function testReport() {
  var p = function (side, slot, kid, name, ab, h) {
    return {side: side, slot: slot, kid: kid, name: name, G: 1, AB: ab, H: h, '1B': h, '2B': 0, '3B': 0, HR: 0, RBI: 0,
            R: 0, BB: 0, SO: 0, SB: 0, E: 0, BF: 0, HA: 0, RA: 0, K: 0, BBA: 0, PT: 0, B: 0, S: 0, OUTS: 0};
  };
  var d = {gameId: 'TEST' + Date.now(), version: 'test', played: new Date().toISOString(),
           reporter: {side: 'home', coach: 'Test'},
           game: {field: 0, fieldName: 'Test Field', online: true, innings: 1, line: {away: [0], home: [1]},
                  away: {team: 'Bombers', teamNo: 101, runs: 0, hits: 1, errors: 0, coach: ''},
                  home: {team: 'Fishes', teamNo: 102, runs: 1, hits: 1, errors: 0, coach: 'Test'}},
           players: [p('away', 1, 1, 'Test Kid A', 3, 1), p('home', 1, 2, 'Test Kid B', 3, 1)]};
  Logger.log(JSON.stringify(file_(landing_(), d, new Date())));
}
