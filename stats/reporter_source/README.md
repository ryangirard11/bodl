# BODLS stats reporter: all the source, and how a game's stats get to the sheet

Gathered 2026-12-08 from the BODLS 3.2.4 test build. The game scripts in `game_scripts/` were decompiled from the
patched 3.2.4 game with baller, so they are exactly what runs in the game.

## The flow in one line

The game keeps its own box score as you play, then writes a **stats file** at the final out. Clicking **REPORT STATS**
writes a **report file** next to it in ScummVM's save folder. The **reporter** (a script on the player's computer)
sees the report, packs both files into one message and posts it to the **sheet's web app** (Google Apps Script),
which files the game, builds the box score and dedupes the two coaches' copies.

The game can't go on the internet, so files in the save folder are the hand-off.

## 1. In the game: tracking

| What | Where | How |
|---|---|---|
| Per-kid batting/pitching numbers (AB, H, 1B-HR, RBI, R, BB, SO, SB, E, BF, HA, RA, K, BBA, pitches, balls, strikes) | `global314[kid][n]`, the plain game's own stats array | Not modded. The game fills it during play the same way it does for its own stats screens. Online, one computer keeps some of these (at-bats, batters faced) and sends them over in batches. |
| Pitcher outs (the game doesn't keep these) | `global744[kid]` (array of 273), `global745` = outs at the last pitcher change, `global746` = current pitcher | `scr56` (the log script): `1` new game makes the array, `3` each pitch credits outs since last time to the pitcher on the mound, `6` half-inning end tops the pitcher up to 3 outs. Called from `lsc2222` (game start), `lsc2212` (every pitch), `lsc2216` (half over). |
| Line score (runs per half-inning) | `global316[0..50]`, `global309` = halves played | Plain game, filled in `lsc2216` and `lsc2215`. Team hits/errors go into `global316[58..61]` at game end via `scr234`. |
| Session / game number (names the files) | `global740` = session (counts up in `desync.ini`), `global741` = game in this session | `scr56` sets the session the first time, `lsc2222` adds one to the game number at each new game. |
| Online flag and coach names | `global790` = online, `global791` = opponent's name, `global543` = your name | `scr446` copies them as the final screen opens, before the online connection hangs up (`coachnames.py` explains why). |

## 2. In the game: writing the files

| File (in ScummVM's save folder, named with the game's ScummVM ID first) | Written by | When |
|---|---|---|
| `stats_s<session>_g<game>.txt`: a CSV header line (`side,slot,kid,name,G,AB,...,OUTS,score a-b,teams x y`), then one row per kid in the batting order, away first | `scr315` | At the final out (`lsc2215` calls it), and again when REPORT STATS is clicked, so the last online batch of stats is in. |
| `report_s<session>_g<game>.txt`: `bodls_report=1`, `version`, `session`, `game`, `field`, `online`, `me` (0 away / 1 home), `control`, `teams`, `runs`, `hits`, `errors`, `halves`, `line`, `mycoach`, `oppcoach`, `end=1` | `scr445` | When the button is clicked. |

The button: `lsc2093` (final-score screen of the matchup room) starts `scr446`, which puts sprite `global750` (image
2300) at 230,228 and points its click at `scr445`. `lsc2094` shows the hover text. `global751` = already clicked
(button turns blue, STATS SAVED).

`game_scripts/` holds the decompiled code of each of those. `game_mod_scripts/` holds the Python build scripts that
added them to the game: `reportstats.py` (3.1.0: button, scr445/446, image 2300), `coachnames.py` (online flag,
coach names, stats rewritten at click), and `statsonly.py` (the same pieces copied into the separate
BYB-SaveState branch). The original `statslog.py`, which first added `scr315` and the pitcher-outs part of `scr56`,
isn't in the project files any more: it was baked into the game patches early on, so `game_scripts/scr315.txt` and
`scr56.txt` are its source now.

## 2b. Disconnected games: stats from the online save (3.2.4)

A finished online game deletes its saves (`online_<opponent>_0/1/2.sav`, written at every at-bat start by batview
`lsc2480`), so a leftover save = a game that never reached the final out. `game_mod_scripts/savestats.py` makes each
save also hold pitcher outs and names per kid, `mycoach=`, `build=`, and `[extra] last/base/root` (root = the game's
lineage, global767, kept through resumes; also `root=` in the report file). The reporter turns the newest leftover
save into a report marked `unfinished` (with `lineage`, checkpoint, half, outs, host), sent after 30 idle minutes or
when ScummVM closes, and only if the sheet's GET answer has `unfinished: true` (SideLeague.gs v4). Finished reports
carry the same `lineage`, so the sheet replaces the unfinished rows.

## 3. On the player's computer: the reporter (`reporter/`)

| File | Job |
|---|---|
| `report_stats.ps1` | Windows reporter (PowerShell, nothing to install). `-Play` = what the "Play BODLS" desktop shortcut runs: starts ScummVM on the BODL folder, sends reports every few seconds, stops when ScummVM closes, keeps only the last 5 games' files. `-Once` sends what's waiting. `-MakeShortcut` makes the shortcut. |
| `report_stats.py` | The same reporter in Python for Mac, ChromeOS and Linux. `--play`, `--once`, `--test` (prints what would be sent). |
| `*.bat`, `*.command`, `play_bodl.sh` | Double-click launchers for Windows, Mac and ChromeOS/Linux. |
| `report_settings.txt` | `url=` the sheet's web app link, `key=` the league key (must match the sheet's script), optional `savefolder=`. |
| `sent_reports.txt` (made on first send) | What's already gone, so nothing is sent twice. |

How it builds a message: it finds `*report_s*_g*.txt` in the save folders, skips any not ending in `end=1`, reads the
matching stats file, and makes JSON with `gameId`, version, played time, the reporter's side and coach, the
game (field, online, halves, innings, line score, both teams with runs, hits, errors and coach) and one entry per
player. **gameId** is a SHA-1 of only the numbers both computers share (version, teams, runs, every player's
stats), so both coaches' reports of the same game get the same id.

## 4. The sheet (`sheet/`)

* `Code.gs`: the main league sheet's Apps Script web app (`doPost`). It checks the key, files the game in the
  Games/Players tabs, and builds the box score. If the other coach's report with the same gameId is there, the
  game is "Confirmed by both coaches". If the two reports of the same matchup differ, both are marked "Check".
* `side_league/SideLeague.gs`: the version for the S2 Bottom of the Barrel side league, which 3.2.x reports to.
  It writes to a hidden "Stats Landing Page" tab. `SETUP.md` covers deploying it.
* Changing either script: in Apps Script, Deploy > Manage deployments > edit > New version, so the link stays the same.

## 5. BYB-SaveState branch (`byb_mongodb_branch/`)

This is the separate clean-game branch. It has the same in-game pieces (`statsonly.py`) and a reporter that posts
to a small Vercel web function (`relay/api/report.js`). That function saves each game to MongoDB in your "Game"
layout. Its `url=` stays empty until the Atlas/Vercel setup is done.
