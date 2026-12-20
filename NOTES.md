# CLAUDE.md: Backyard Baseball 2001 online mods (BODLS)

Compiled 2026-12-08 from every project memory note plus `HANDOFF.md`. The memory notes are still the detailed record;
note names in `[[brackets]]` are project memory files (`/channel_private/<name>.md`). If this file and a newer memory
note disagree, the newer note wins; fix this file.

Owner: **Ryan**. He plays Backyard Baseball 2001 online through ScummVM (the "Backyard online" community build) in a
league with friends, and wants mods that stay in sync online. He isn't a programmer.

---

## 1. Ryan's standing rules (always follow)

### How he wants the work done
- **Versioning:** every new change goes into the current *open* version, rebuilt in place with the same name,
  watermark and patcher name, until Ryan approves that version's **"full launch"**. Only then bump to the next
  number. Threads building at the same time stack their changes on the newest tree and tell each other when they
  rebuild. In-place rebuilds share a version number, so the in-game mismatch warning can't tell them apart: always
  tell Ryan every player needs the newest zip. [[version-numbering]]
- **Installed folder is always named `BODL`** (since the 3.2.2 patcher). The version only shows in the in-game
  watermark and `VERSION.txt`. That stops ScummVM pointing at a new path every version. Side builds with
  non-numeric names (Bench, Franchise, Christmas, Citizens Bank Park) get their own folders.
- **No hidden background processes and nothing that auto-starts with Windows.** The stats reporter starts with the
  **"Play BODL" launcher shortcut**, because players forget manual steps.
- **Explain in plain words.** Chat replies stay normal length. Put the detail in the **progress checklist**: he
  likes expanding steps to see exactly what was found (numbers), which files/scripts, and what the fix is.
  [[ryan-updates]]
- His email is for identification only; never send it to an outside service without his explicit OK.

### Game rules that must not change
- **Maria is always boosted** (87/75). **Sally's contact is 1.**
- **Tin Can Alley keeps its own home-run rules.**
- **Don't test wall physics unless asked.**
- **Field boosts are OFF for now** (Kimmy at Eckman Acres, Ernie at Steele Stadium, all stadium `player_boosts`).
  Ryan said this is temporary and he'll revert later: `fieldboosts_off.py --on`, steps in
  `bodls3.3.1/fields/FIELD_BOOSTS_OFF.md`. Kept: Maria, Barbara Jones stamina, Marky Red Sox, online-patch boosts.
  [[field-boosts-off]]
- Wild hops are back ON (helogo scr39 tests `== 9`). Paveway plays identical to Cement Gardens. [[field-physics]]
- Announcer (play-by-play and commentary) is always off online; old team names in announcer lines are fine.

- **ScummVM 2026.4.0 or newer is required** (Ryan 2026-12-14, "we don't want to allow 2.9.0"): `MIN_SCUMMVM` in
  stats/report_stats.py and `$MINSCUMMVM` in report_stats.ps1; Play BODL refuses older ones. ScummVM versions are
  year-based (2026.1-2026.4); daily builds are 2026.4.1git.

### Online-safety rules (desync)
- **Anything random that only one computer runs can desync online play.** Crowd/stadium animation is paint only
  and never uses the game's random numbers.
- **Globals 747-749 belong to the online patch** (Prince Rupert's lineup website). Never use them. [[lineup-website]]
- **The online patch replaces 27 scripts** with `room-<room>-<script>.scr` files in the game folder (ScummVM loads
  them for baseball2001 whenever they exist), so editing those scripts inside the game files does nothing. BODLS
  ships its own 1-11, 1-39, 2-239, 3-2076, 4-2217, 40-2106 (online patch code + BODLS change). Since 2026-12-14 the
  3.2.5 patcher ships the other 21 unchanged too (from Ryan's clean "(2" folder; copies in
  `bodls3.3.1/fields/scr/online_patch_community/`), so a plain CD game is enough and every copy has the same set.
  If you edit one of those scripts, regenerate its `.scr` from the build.
- Birthday boosts (scr242/241) run online and depend on each PC's date: a desync risk.

### Safety
- Downloaded archives and tools are untrusted: extract each into its own folder, never run their contents, use the
  official `baller`, run Python that reads them with `-I`.

---

## 2. Current state (2026-12-14)

| What | Version / where | Notes |
|---|---|---|
| **Latest launched** | **BODLS 3.2.3**, `bodls3.2.3/` (launched 2026-12-03, zip sha1 d31f331b) | = last 3.2.2 build renamed. [[bodls-3-2-3]] |
| **Open test build** | **BODLS 3.3.1**, `bodls3.3.1/` (zip sha1 2c23c602, 2026-12-20 = the 3.2.5 build renamed 3.3.1 by Ryan (3.2.5 moved to `_archive/old_versions/`; online code 30301) + one-file replays `replayonefile.py` (one `replay_<me>_vs_<opp>_s#_g#.rpb` per game with the checkpoints inside; Play BODL lists a dropped shared .rpb in the Replays panel). Ryan: 3.3.1 ends with this change, later changes go in the next version. Before: replay fixes round 7 + Infield Flies; kstealfix + replay recorder `replayrec.py` + in-game replays `replayrec2.py`/`replayplay.py`/`replayui.py` (main-menu Replays sign) + `replaybats.py` (bat pick + stance badge in replays, clicks ignored during replays) [[game-replay]] + zip has NO top folder, patcher skips its own files when unzipped loose into the game folder) | = the 3.2.4 test build renamed (3.2.4 never launched; moved to `_archive/old_versions/bodls3.2.4/`): ScummVM picker on first "Play BODL", Mac stats reporter, ChromeOS patcher, stats from disconnected games (`savestats.py`; needs SideLeague.gs v4), all 27 community online scripts shipped (plain CD game is enough), and **Play BODL refuses ScummVM older than 2026.4.0** (Ryan 2026-12-14; daily builds 2026.4.1git+ pass; his PC runs 2026.4.1git32165), and (2026-12-14 rebuild) a batter who strikes out on a caught-stealing 3rd out no longer leads off next inning (`source/kstealfix.py`). Stamina fix for community room-4-2055.scr built but ON HOLD (Ryan: BBOL works, suspects something BODLS did); `fields/source/room-4-2055.staminafix.scr.onhold`. Wild pitches are hard-off in community `room-4-2059.scr` (lsc2059 room57 = 0). **All new main-line changes go here.** Not run on real Windows/Mac/Chromebook yet. [[bodls-3-2-4]] |
| Newest franchise patcher | "BODLS3.2.2 Franchise", `franchise_mode/patcher/` (zip md5 38d6e341 = franchise1-32 + 2026-12-08 coach sim fixes; READ ME rewritten by feature 2026-12-08) | Side build, single-player Season mode. [[franchise-personalities]] |
| Bench players | "BODLS3.2.2 Bench", `bench_study/build322/` | Side build. [[bench-players]] |
| Save-state only | "BYB-SaveState1.1", `saveonly/` (zip 9d284eda; 1.0 moved to `_archive/old_side_builds/saveonly/`) | Clean game + online save/resume + REPORT STATS. [[save-state-branch]] |

Open items:
- 3.2.x online features largely untested in a real two-computer game (resume fix, runner-count fix, yells
  setting, announcer off, power-up save).
- Pitcher softlock / play-end freezes: the 2026-12-02 one was one-way network loss, not game logic. [[online-freeze-logs]]
- Health-check leftovers: which sheet main-league play should report to; whether Super Colossal Dome should be
  pickable online. [[health-check-2026-12-01]]
- Sheet script updates waiting on Ryan to paste + redeploy (SideLeague.gs v4 = unfinished games, Code.gs v4). [[side-league-stats]]
- BYB MongoDB relay: `url=` empty until Ryan sets up Atlas/Vercel. [[byb-report-stats]]

---

## 3. Where everything is

### Ryan's PC (game PC is DESKTOP-4MKSC1R)
| Path | What |
|---|---|
| `E:\games\Backyard Baseball 2001 (CD Windows) (2` | Truly clean original + the 27 community online scripts (folder name ends in "(2"). |
| `E:\games\Backyardonline\` | His plain online game. **Never change its game files.** Also holds old kit folders and delivered patchers. |
| `E:\games\BODL\` | His playable copy once a 3.2.2+ patcher has run (before that it was `E:\games\BODLS3.2.1\`; not re-checked on 2026-12-08). |
| `C:\Users\Administrator\AppData\Roaming\ScummVM\Saved games` | Save folder: desync/outs/resume logs, stats/report files, online saves, coach files (gzipped). Files start with the ScummVM target ID, e.g. `baseball2001-4-...`. |
| `C:\Users\Ryan\Downloads` | Laptop (desktop-pc47pia) downloads; older builds were delivered here. |

### Shared project folder (`/mnt/project-files/`)
| Path | What |
|---|---|
| `HANDOFF.md` | Short current status (rewritten 2026-12-08). The 2026-12-01 full handoff is in `_archive/readme_backups_2026-12-08/`. |
| `_archive/` | Superseded releases `old_versions/bodls3.0.12`-`bodls3.2.2`, old Bench/SaveState builds, READ ME backups (moved 2026-12-08, nothing deleted; see its README). Only 3.2.3 and 3.3.1 stay at the top level. |
| `bodls<version>/` | Each release: `BODLS<v> patcher/` + `.zip`, and `fields/` kit (`patches` = pre-stadium bbrps, `scr`, `stadiums`, `stats`, `source` = every mod script, `README.md` = per-version history, `VERSION`). |
| `devkit_share/` | `plain_game/` (plain game files; use for full patcher tests), `tools/baller` (Linux), `patcher_src/` (`mkpatch.py`, `make_patcher.py`, patch scripts), `harness/` (headless ScummVM wasm runner, `bake.py`). |
| `stats_source/` | Everything for the stats reporter in one place; `README.md` explains the flow; `game_scripts/` = decompiled scr56/315/445/446 + hooks. |
| `stats_sheet/` | Google Apps Script: `Code.gs` (main "BODLS Game Stats" sheet), `side_league/SideLeague.gs`. |
| `franchise_mode/` | Franchise design (`DESIGN.md`, `analysis/`), mod scripts `build/franchise1-32.py`, `patcher/`, screenshots per feature, `sim_overhaul/`. |
| `bench_study/` | Bench mod scripts (`bench322.py`) and builds (`build322/` newest). |
| `saveonly/` | BYB-SaveState patchers, `source/`, `relay/` (Vercel MongoDB function). |
| `christmas_snow/`, `citizens_bank_park/`, `county_stadium/`, `stadium_builder/` | Side builds and the Stadium Builder tool. |
| `savepicker/`, `versioncheck/`, `field-physics/`, `field_overviews/`, `s8_hub/` | Feature sources/reports. |

### Links
- BODLS 3.2.1 health check (full plain-language change list): https://claude.ai/artifact/VccKRyAEPgS6WpdW1deKif
- "The mock draft" (BBOL S8 hub): https://claude.ai/artifact/8u9xiXf3f5KpVaxxdX3dSy, sources `s8_hub/`. [[s8-hub-mock-draft]]
- Franchise coaching tree plan: https://claude.ai/artifact/AzAHBMTLy6KEDhhY8kTBct
- Bench study: https://claude.ai/artifact/4oNypD6RXsSB1KFGDUNZq3

---

## 4. How builds are made

### In-place rebuild of the open version
1. Apply the current patcher's `data/he0.bbrp`, `a.bbrp`, `b.bbrp` to `devkit_share/plain_game` with `apply()` from
   the patcher's `patch.py` = final game. Do the same with `fields/patches/*.bbrp` for the pre-stadium game
   (he9 = first 14*9218 bytes of the final he9, he4 from the final).
2. `baller extract --music=no "<dir>/baseball 2001.he0" <tree>` for each. Check `baller build` of the untouched tree
   reproduces the files byte for byte.
3. Run your mod script (put it in `fields/source/`, anchored on exact text, refusing to run twice) on **both** trees,
   then `baller build <tree>/project.scu "<out>/baseball 2001.he0"`.
4. `mkpatch.py <plain> <built> <out.bbrp>` for each changed file (usually he0 and (b)). Make `a.bbrp` with
   `mkpatch.make(..., 256)` (block 256 gives ~16 MB instead of ~20 MB). Verify by applying to the plain file.
5. Copy bbrps into the patcher `data/` and `fields/patches/`, add a line to the patcher `READ ME.txt` and
   `fields/README.md`, rezip, test-run `patch.py` (and `patch.pl`) on a plain copy.
6. Update the version's memory note (what was added, new zip sha1) and tell other building threads.

### New version after a launch
Same as above plus `vbump.py BODLS<old> BODLS<new>` (version strings + online version code, e.g. 30204) and
`mkwm.py "BODLS <old>" "BODLS <new>"` (watermark) on both trees; also swap `build=BODLS<old>%c` in batview.scu (savestats line, vbump misses it). Patcher = previous patcher copied with names changed
(folder, .bat/.command, .bat title, VERSION.txt, fields/VERSION, READ ME). [[bodls-3-2-3]], [[bodls-3-2-4]]

### Stadiums
`install_stadiums.py` (needs `fielder_ratios.json` and an absolute `--game` path) installs `.stadium` files from
`fields/stadiums` into the pre-stadium game. Never re-zip a `.stadium` (its sha1 feeds the check code). The Stadium
Builder's "Download patcher kit" turns any park into a standalone patcher. [[county-stadium]], [[stadium-patcher-kit]]

### Zips and patchers
- Zip from a local tree with chmod 755 on `.command`/`patch.pl`/`patch.py` (`zip -X` or Python zipfile with mode
  bits); `/mnt` copies can drop the execute bit and Macs then open an empty Terminal.
- `patch.ps1` has never been run here (no PowerShell allowed). Python and Perl paths are tested.
- Patcher finds the plain game via `plain_game.txt` (written every run) or next to the copy; it can run from inside
  an older copy and renames a numbered `BODLSx.y.z` folder to `BODL`.
- Non-numeric version names need `ver(n) and me and ver(n) < me` in `patch.py` (crash fix).

### Test harness
Headless ScummVM in `devkit_share/harness/` (copy h.html/scummvm.js/.wasm/run.js, game files in g/, start
`python -m http.server` inside the same Bash command and kill it after). The browser draws 640x480 at ~609x450, so
small targets need screen = game x 0.952 / 0.9375. Escape skips the title. Test-hook globals: 770-779 (bench 794-799).
Details: [[franchise-season-notes]].

---

## 5. Branches and side builds

| Branch | What it is | Memory |
|---|---|---|
| **Fields / BODLS (main)** | 25 field slots (10 original, Sandlot, Backyard Lot, Polo Grounds, Fenway, 11 stadiums incl. County), league field physics, 18+ renamed teams, bug fixes, online save/resume with picker, version warning, REPORT STATS + reporter, logs. | `bodls-*` notes, [[field-physics]] |
| **Franchise (Season mode)** | Single-player franchise inside Season mode: aging/careers (9 yrs), rookie draft + board + scouting, economy/payroll ($1,600 budget), trades + MOVES, reserve (12th spot), awards, coaching tree, new sim + coach sim, personalities. Built on Bench 3.2.2. | [[franchise-mode]], [[franchise-season-build]], [[franchise-season-steps]], [[franchise-coach-sim]], [[franchise-personalities]] |
| **Bench players** | 2 subs per team, no re-entry; BENCH PLAYERS ON/OFF on Online Play screen; 11-round draft when on. | [[bench-players]] |
| **BYB-SaveState** | Clean game + only online save/resume (all online lobbies) + REPORT STATS to MongoDB relay. | [[save-state-branch]], [[byb-report-stats]] |
| **Christmas** | "BODLS3.1.12 Christmas": 1997 mod snow + low bounce/slippery runners on Big City and Parks Dept #2. | [[christmas-snow]] |
| **Citizens Bank Park** | Standalone patcher, slot 25, check 1F4EB2. | [[citizens-bank-park]] |
| **Stats sheets** | Main "BODLS Game Stats" (Code.gs) and side league "S2 Bottom of the Barrel" (SideLeague.gs, 3.2.x reports go here). Update scripts via Deploy > Manage deployments > edit > **New version** so the URL stays the same. | [[stats-reporting]], [[side-league-stats]] |

Franchise roadmap status: skipped for now = hot streaks, team styles on standings, in-season free agency,
contracts/FA additions, franchise ratings on player screens. Not built: Recruiter / Read the Room skills.

---

## 6. Technical reference and gotchas

### Numbers already taken
- **Globals:** online patch 747-749 (never). BODLS 710-711 (field table), 716-720 (save picker, version), 721-728
  (bench), 740-746 + 750-765 (logs, online save), 766 (yells), 767 (save lineage, 3.2.4), 768-774/789 (replay recorder), 775-788 (replay player), 792-799 (Replays panel), 781 (replay file path) (3.2.5/3.3.1; scripts 448-461, images 2313-2318), 790-791 (coach names). Franchise build uses most of
  700-799 and 536-539; see the franchise notes before picking one.
- **Net messages:** 61-66 save/resume, 67-70 bench, 80 version check; online patch/game: 7 handshake, 25 play end,
  38 yells, 42 disconnect.
- **Sounds** 1..4281 are all used; stadium crowd sounds are 4290+slot.
- **Kid ids:** 1-30 real, 31-61 pros, 62-231 generics, 232-262 mirror kids, 263 Mr. Clanky, 264-273 custom,
  274-323 franchise clones.

### Game engine gotchas (SCUMM / baller)
- SCUMM does **not** short-circuit `&&`/`||`: never guard an array index with them.
- `dim-array` on a variable that holds a number frees the array with that id: zero it first.
- No `inc` on 2-D array elements. `start-script` args with expressions can mis-pass: compute into a local first.
- Palette colours ScummVM draws as RGB565 0xFFFF (near pure white) show **black**: clamp to <=244. Palette slots
  >=236 and <10 show as other colours: use 10..235.
- The game font draws commas like periods: use " - ".
- ScummVM rewrites the **whole** ini file on every write-ini/read-ini: pack values into few keys.
- Coach-file hex rows can contain `[ \ ]`; parse with `[^\n]+`. No negatives.
- Error offsets for room-3 local scripts = RMDA start + 12-byte LSC2 header + pc (room 3 lives in the (b) file).
- Scripts in the (b) file are XOR 0x69. baller extract/rebuild doesn't always round-trip he0/(b) on older builds.

### Teams and art
- Team rows in `global597`; image1543 (team-page disc) is indexed by row[6]-31, not team id. Uniform codes 1-9 kid
  colours (image635), 101-126 (image636); picker shirt 19-36(37), cap 37-56. New teams are made by
  `newteams.py` directly in game files, not `teams.csv`. Royals restored on 135; Moldy Trees on Twins slot 138.
  [[bodls-3-1-7]], [[royals-back]], [[bodls-3-1-12]]
- Remaining free MLB slots: Angels, Braves, Red Sox, Cubs, Reds, Astros, Dodgers, Mets, Phillies, Cardinals, Blue Jays.

### Online debugging
- Desync log play end: fielding side sends msg 25 then `msg 7 ... 98`; both must receive the other's 98. Freeze =
  one side never receives; then msg 42 45. Compare one PC's SENDs to the other's RECVs before blaming game logic.
- `show_logs.bat -s N-1` if the newest session is only the reconnect. Outs log only logs that PC's batting halves.
- Resume problems: check both players are on the same build and the save's version line; `resume_log.txt` shows
  checksum mismatches. [[online-freeze-logs]], [[save-picker]]

### Field physics
Friction helogo scr40 (global481 along, global404 up), run speed overhed lsc2059, hops helogo scr39, walls in the
he9 file (9218 bytes per field), stadium values in global711[slot]. [[field-physics]]
