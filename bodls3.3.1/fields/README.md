# Backyard Baseball 2001: BODLS3.3.1 (the Fields copy)

**Current state (2026-12-08):** 3.2.4 is the open test build; 3.2.3 is the latest launched version. The player-facing summary is the patcher's `READ ME.txt`. Recent versions:

- **3.3.1 (open, 2026-12-20):** the 3.2.5 test build renamed (Ryan: "turn this one into 3.3.1"; 3.2.5 never launched): `source/vbump.py BODLS3.2.5 BODLS3.3.1` (online version code 30301), `source/mkwm.py` watermark "BODLS 3.3.1", batview `build=BODLS3.3.1`. New: `source/replayonefile.py` (one file per replayed game, Ryan: "one file that labels the name of the player, and the player you were playing"): the recorder names the event file `replay_<global543>_vs_<global544>_s<S>_g<G>.rpb` (scr460), writes each at-bat checkpoint INTO it as event type 10 `[ms 10 sender n] ab bytes <save, zero padded to 4>` (n = 2 + words) instead of `online_RPL*.sav`, and no longer writes the `.rec` text; replay_index.ini entries get `f` (file name) and `me`; the player (scr453) finds the file from `f` (else the old `replay_s<S>_g<G>.rpb`) into global781, scr461 (call-script) copies one checkpoint out to `online_RPLtmp_0.sav` (old games: the old `online_RPL` file), the feeder skips type 10 and stops by `file-size` (reads past the end give junk), the temp save is deleted when the replay ends; keep-10 deletes the `f` file; script limit 462; reporter skips `online_RPLtmp`. he0/(a)/(b) patches changed (a: watermark). 2026-12-20 rebuild 2 (Ryan: share only the .rpb): the stats reporter (`report_stats.py` add_shared_replays, `report_stats.ps1` Add-SharedReplays in Start-Play) renames a dropped `*replay_<me>_vs_<opp>_s#_g#.rpb` to this game's ScummVM target prefix and appends it to replay_index.ini (s = 100000 + slot, f, me, you, rows a/h/o/r/b/t read from the type 10 saves; rows identical to what the game writes); the Replays panel (scr455) shows the index key `you` (else "You") in the header and rows. Python and PowerShell 7 give byte-identical index files; not run on Windows PowerShell 5.1.
- **3.2.5 (test build, never launched; all in 3.3.1):** the 3.2.4 test build renamed (3.2.4 was never launched; `source/bump325.txt`), online version code 30205, watermark "BODLS 3.2.5". New: "Play BODL" refuses ScummVM older than 2026.4.0 (daily builds 2026.4.1git+ pass; unreadable versions pass) on Windows, Mac and ChromeOS. 2026-12-14 rebuild: `source/kstealfix.py` (batview ContinueGame lsc2221: the caught-stealing 3rd-out step-back now also needs `not global477`, so a batter who struck out on that pitch doesn't lead off next inning); only he0/(b) patches changed. 2026-12-15 rebuild: `source/replayrec.py` (replay recorder: every network message both ways with all args + ms time, array messages, scr56 events and the at-bat checkpoint text into `replay_s<session>_g<game>_h<half>.rec`, online only; new scr448/scr449, globals 768-769, script limit 450); only he0/(b) patches changed. 2026-12-15 replay rebuild: `source/replayrec2.py` (recorder v2: binary `replay_s<S>_g<G>.rpb` events incl. own mouse, checkpoint copies `online_RPL<S>x<G>x<atbat>_0.sav`; globals 770-774/789, scr450-451), `source/replayplay.py` (in-game player: scr452 feeder, scr453 start, globals 775-788, Esc quits), `source/replayui.py` (main-menu Replays sign + panel, `replay_index.ini`, keeps newest 10 games; globals 792-799, scr454-459, images 2313-2318; script limit 460, image limit 2319); he0/(a)/(b) patches changed; stats reporter skips `online_RPL*`. 2026-12-16 rebuild: `source/replaybats.py` (recorder type 9 = bat/pitch menu pick from lsc2203, replayed as the menu highlight + global387; own 7802 redraws the stance badge sprite 13 in replays; helogo scr22 ignores clicks and keys except Esc during a replay); only he0/(b) patches changed. 2026-12-18 rebuild (`source/replayplay.py` changed): scr453 takes the recording PC id from the first batter marker in the .rpb (the save's host flag was wrong for Ryan's game s14), feeder holds 7801/7613/8120 until lsc2212 waits for a pitch (global784), recorded msg 7 handshakes are not fed and scr350 answers them locally in a replay (inc global486), scr453 stops the menu music (scr4 0), scr345 (yell sound) stops when the lobby-built yell lists global566/567 are missing (replay crash "readArray: Reference to zeroed array pointer"); only he0/(b) patches changed. 2026-12-19 rebuild 2: feeder re-anchors its clock after every held msg (ball flight was cut off by the on-time swing/7607), frees the replay cursor sprite on a room change; replaybats.py lights the thrown pitch (8120 local2) in the pitch menu and stops batview lsc2053/2082/2204 (own input handlers, except Esc) and lsc2165 (key/joystick poll) in a replay. Rebuild 3: own 8120 throw is fed when global784 is 1 or 2 (the batter's 7614 ok already moved lsc2212 to 2; it waited the 600-frame timeout every pitch). Rebuild 4: feeder sends every event that is already due in the same frame (a forced break-here per event fell behind at 30+ events/s in plays = slow runners/ball) and re-anchors the clock only after a real hold; scr305 waits for the first frame of the play in a replay (global504), else it set up fielders/runners from an empty frame when this PC fielded (invisible runners). Rebuild 5: lsc2154 skips the fielder AI (lsc2149 x9 and lsc2120/2123/2122/2118/2164/2119) in a replay; the fielding PC runs that AI itself and it rolled new random paths that fought the recorded frames. Rebuild 6: replaybats.py: lsc2052 takes the aim point (room46/47, drawn by lsc2070 as image438) from the replay pointer sprite (global782) in a replay; lsc2164 (fly-ball landing box) is left on in replays (it only draws; on the overhead slave room11 is 0, so it does not run there anyway). Rebuild 7 (stacked on infieldflies.py): strategy room (time out) leaves by itself in a replay: enter starts lsc2089 192 when global777 && global309 != -1, and 192 sleeps 180 first (clicks are off in replays, so its done button was never pressed). Rebuild 8: aim circle (lsc2070) and landing box (lsc2164) off in replays (Ryan); after the time out the replay loads our own lineup from the next existing checkpoint save (scr433 slot 0 with lineups, RPL<S>x<G>x<ab> for ab = global780+global779 .. +3) since subs only went out as our own 998 array, and resets global784. 2026-12-19 Infield Flies rebuild: `source/infieldflies.py` (team 127, Cubs slot: city "Infield", name "Flies", Cubs colour row kept; logo `source/logos/infield_flies_cut.png` = the fly cut out of image500, the game's INFIELD FLY pop-up; tile 155/5, division logo 303/0; painted by newteams.py ONLY mode, which now skips the announcer guards when announcerrevert.py has removed them); reporter/sheet name maps 127 = Infield Flies; he0/(a)/(b) patches changed. (stamina fix built but ON HOLD per Ryan: fields/source/room-4-2055.staminafix.scr.onhold, source stamina2055.scu; shipped 2055 is the community one)
- **3.2.4 (test build, never launched; all in 3.2.5):** game files = 3.2.3 except the version number and watermark. New: the Windows "Play BODLS" shortcut asks which scummvm.exe to use; the Mac stats reporter (`report_stats.py --play`, "Play BODL" on the Desktop); a ChromeOS/Linux patcher (`patch_chromeos.sh`) and "Play BODL" launcher. Check code still 6EDF6F. 2026-12-11: stats from disconnected games (`source/savestats.py`: pitcher outs, names, lineage in the online save; reporter sends unfinished games; needs SideLeague.gs v4). 2026-12-14: the patcher ships all 27 community online scripts (`room-*.scr`): the 20 that used to come from each player's own game folder were copied from Ryan's clean "(2" folder and added to `data/files`, so a plain CD game is enough; copies of those 27 are in `scr/online_patch_community/`. Game patches unchanged.
- **3.2.3 (launched 2026-12-03):** 3.2.2 plus the Kansas City Royals back in slot 135; the Moldy Trees moved to the Twins' slot 138.
- **3.2.2:** installs into a folder named `BODL` forever; online resume restores power-ups; online saves match more often (runner count fix); walk crash (readArray) fixed; Average Joe's red/yellow; Magic Bats in Diamondbacks purple.

The rest of this file is the longer per-feature history.

The build's name is in the `VERSION` file. New changes stay in the same version (rebuilt in place) until Ryan approves its full launch; only then does the number go up. The copy is named after it.

More field slots, selectable offline and online. This makes a new copy of your game with:

- **All ten original fields, back in their own slots:** Dirt Yards, Playground Commons, Cement Gardens and Steele Stadium are the game's own again (pictures, walls, bounce, announcers, Ernie Steele's home bonus, switched off in 3.1.7).
- **The Fenway copy's four parks in slots of their own:** the Sandlot (slot 10), the Backyard lot (11), the Polo Grounds (12) and Fenway Park (13), each with its own name, picture and description in Choose a Field and the challenge room. The Pet Rocks were here too until 3.1.7 (the Guangdong Tigers took their slot). See [Field slots](#field-slots) below.
- **The bug fixes:**
  - After a triple play, the next team leads off with the right batter.
  - A tag can't force out a runner across the field.
  - A pitcher covering a base stays on the bag.
  - A forced runner who went back to his base while a fly ball was in the air now runs once the ball lands. Before, he waited for a click the game wouldn't take, and only moved when another runner reached his base.
  - The trailing runner is no longer called out at a base the lead runner is already leaving for the next one (for example the batter-runner called out at second with the ball at home).
- **The three logs from the bug-fix copy:** the desync log (with `compare_logs.bat`), the stats log and the outs log. See [Logs](#logs) below.
- **New field slots:** every `.stadium` file in the `stadiums` folder becomes a new field after those (slot 14, 15, 16 and so on).
- **Switch hitters switch:** a switch hitter now bats left-handed against a right-handed pitcher and right-handed against a left-hander. The game gave them the pitcher's own side, so they never had the edge.
- **Field tweaks:** Playground Commons runs at normal speed (was a step slower); Sandy Flats is one step slower, not two; Sandy Flats' right-field corner is closed (see [Field slots](#field-slots)).
- **No inactivity timer online:** the "Are you still there?" popup that ended the game after about 90 seconds without a click is turned off.
- **Fenway Park by name:** slot 13 is called Fenway Park everywhere: Choose a Field (picture, name plate, description), the matchup screen, the team-info and strategy pictures, and the challenge room thumbnail.
- **Fenway's cheering crowd:** Fenway's stands are filled with the new Backyard-style fans. See [Fenway's crowd](#fenways-crowd) below.
- **Six new teams:** the Tampa Bay Typhlosion (Devil Rays), the Rally Rompers (Expos), the Chicago Bean Pushers (White Sox), the Baltimore Edgar Allan Crows (Orioles), the San Francisco Major Monopolies (Giants) and the Milwaukee Beers (Brewers, new in 3.0.9). See [New teams](#new-teams) below.
- **More home run songs:** nine new songs join the home run music for the generic players (the kids without a song of their own). See [Home run songs](#home-run-songs) below.
- **Baseball Jesus:** Leah Wayne is now called Baseball Jesus.
- **Online save and resume (new in 3.0.11):** in Prince Rupert, both computers save the game at the start of every at-bat. If a game crashes, the next Prince Rupert game between the same two players offers to resume it from there. See [Online save](#online-save-prince-rupert) below.
- **REPORT STATS (new in 3.1.0):** a button on the final score screen sends the game's box score (both teams, every kid's batting and pitching) to the league's Google Sheet, one record per game. See [Reporting stats](#reporting-stats) below.
- **Version watermark (new in 3.1.0):** a small "BODLS 3.2.1" (the build's own number) in the bottom-left corner of every screen, so screenshots show which build was played.
- **New in 3.2.1 (open; not launched yet):**
  - Online resume fix: the save match ignores kid stats, fatigue and the announcer setting, so good saves aren't refused, and the save prompt shows again when you reconnect. Every resume step goes in `resume_log.txt`.
  - Freeze logging: the desync log gets WAIT lines at the end of every play, so `show_logs.bat` shows what each computer was waiting for when an online game freezes.
  - The announcer (play-by-play and commentary) is always off in online games, on both computers. Offline games follow your setting, and the announcer's team-name lines are the plain game's again (a renamed team can be called by its old big-league name).
  - THUMB YELLS ON / OFF on the Online Play sign-in screen mutes the thumbs up/down cheers and pop-up online, on your computer only.
  - Every copy gets the same online fielding-error script (`room-3-2147.scr`, the community's 20 Sep 2026 version from a clean game) instead of whatever was in the player's own game folder.
  - The stats reporter trims `outs.log` and `resume_log.txt` (past 512 KB it keeps the last 2000 lines).
- **New in 3.2.0:** REPORT STATS sends to the side league sheet (S2 Bottom of the Barrel); the link and key are in `stats/report_settings.txt`.
- **Frickbear Funtimes mini logo (new in 3.1.14):** the "THX!!" bear is now the Funtimes' small logo (team picker tile and circle, badges, batting scoreboard); the full TV logo stays on the pregame and final score screens and the team page, the same split as the Dingers.
- **Dingers' bat logo before and after games (new in 3.1.14):** the pregame matchup screen and the final score screen now show the Delvecchio Dingers' full logo with the bat. Her face stays on the team picker, the badges and the batting scoreboard.
- **Penguins' name on the batting scoreboard (new in 3.1.14):** the Flippy Floppy Penguins showed as D'BACKS on the batting screen's scoreboard, because the game had a special short plate for the Diamondbacks' team number. They now show PENGUINS. All the other new teams already used their own plates there.
- **Sandlot fielding shifts fixed (new in 3.1.14, folded into 3.2.0):** at the Sandlot, when the defense shifted to the left the left fielder ran to home plate, and in the "outfield in, shaded right" shift the left fielder stood at infield depth. Both spots are now the mirror image of the right fielder's spot in the opposite shift, like every other spot on that field. Also (Ryan's choice, Sandlot only): in the three "outfield in" shifts the outfielders now stand at 90% of their normal depth instead of about second-base depth. Made by `source/sandlot_lf.py` then `source/sandlot_deep.py` (both applied to the pre-stadium and the finished game). The other custom fields and stadiums were checked and have no broken spots. Check code still 6EDF6F.
- **City names for five teams (new in 3.1.13):** on the team picker the city plate now reads Goofy / Goobers, Magic / Bats, Dreidel / Ducks, Average / Joe's and Rainbow / River Otters (the first four had a blank city plate; the Otters were Rainbow River / Otters). The full names elsewhere are unchanged. Check code still 6EDF6F, but both players should be on 3.1.13 (the version warning will say so). Ryan approved the full launch of 3.1.13 on 2026-11-28; changes after that go into 3.1.14.
- **Rainbow River Otters and Quentin King (added to 3.1.12 on 2026-11-28):** the Rainbow River Otters (teal and grey; city "Rainbow River", name "Otters") replace the Texas Rangers (AL West), because the Dingers already have the Mariners' slot. The otter alone is on the small pictures and the team-select logo; the full logo with the lettering is on the team page. The generic kid Ivan King is now called Quentin King (the announcer's recorded voice still says Ivan King). Check code still 6EDF6F.
- **Delvecchio Dingers and Lucky Duckies (added to 3.1.12 on 2026-11-28):** the Delvecchio Dingers (navy and yellow) replace the Seattle Mariners (AL West); their girl face logo is on the team picker, the round badges, the team page disc and the batting-screen scoreboard, and the full Dingers logo is on the team page. The Lucky Duckies (green and yellow) replace the San Diego Padres (NL West). Also fixed: since 3.1.9 the New York Mets' team page showed the Frickbear Funtimes' round logo and the Funtimes' page showed the Yankees'; each team now shows its own. Check code still 6EDF6F, but both players need this rebuild of 3.1.12 (the team pictures changed).
- **County Stadium's crowd sits properly (new in 3.1.12):** in the stands along the baselines and round behind home plate, the rows of seats were painted over the fans sitting in them, so the benches cut through people, and a dark line ran along the front of the stands. Every row and its fans are now painted far to near from the camera, so each fan sits on their row with the rows behind them hidden. The cheering crowd and Bernie Beer's frames were redrawn to match. Check code 6EDF6F (County's pictures changed), so both players need 3.1.12. Ryan approved the full launch of 3.1.12 on 2026-11-28; changes after that go into 3.1.13.
- **Magic Bats in Diamondbacks purple (new in 3.2.2):** the Magic Bats' uniform cap and home shirt use the original Arizona Diamondbacks' uniform purple (code 122), their team-picker shirt uses a new shirt shade 37 made from the Diamondbacks' picker purple (palette slots 152-185 of image1419; scr277 now accepts 19-37), and their screen background is the Diamondbacks' purple (5). Yellow trim and cap stay. Script: `source/magiccolors.py`.
- **Walk crash fix (new in 3.2.2):** the outs log (overhed lsc2410) read the fielding lineup (room3) to print the fielder's name before lsc2154 had filled it, which could stop the game with "readArray: Reference to zeroed array pointer!" right after a walk. It now falls back to `global310[fielding team][4]`, or prints "?". Script: `source/outsnamefix.py`.
- **Royals back, Moldy Trees to the Twins' slot (new in 3.2.2):** team 135 has the plain game's Kansas City Royals again (city, name, colour row and every picture); the Moldy Trees (same logo, brown uniform 126, picker shirt 25) now replace the Minnesota Twins (138, AL Central; tile 154/8, division logo 300/4, badge 158/1). Royals pictures whose palette slots had been reused get their colours back (one blue on the division logo is the nearest left). Stats reporter and sheet team maps updated. Script: `source/royalsback.py` (after outsnamefix).
- **BODLS 3.2.3 (launched 2026-12-03):** the full launch of 3.2.2 with everything above, renamed: version string and online version code 30203 (`source/vbump.py BODLS3.2.2 BODLS3.2.3`) and watermark "BODLS 3.2.3" (`source/mkwm.py`). Nothing else changed. Next changes go into 3.2.4.
- **Average Joe's (new in 3.1.11):** a new team in red and orange, replacing the Pittsburgh Pirates (NL Central). No city, like the Magic Bats. The game's plate letters had no J or apostrophe, so those two were drawn in the same style. Check code 2B5E5F, the same as 3.1.10, but both players should be on 3.1.11 (the version warning will say so).
- **Ben's broadcast booth, save picker and version check (new in 3.1.10):** County Stadium has Ben's broadcast booth (the Stadium Builder's "Ben's broadcast booth" stamp: Ben at his desk, ON AIR, BACKYARD BROADCAST) on a little scaffold on the center-field deck, just left of the GO BEERS barrel. It shows on the fielding screen, over the wall from the batter's box, on the matchup screen and on the small field pictures; the cheering crowd and Bernie Beer's ride were redrawn with it in place. **Online resume save picker:** in Prince Rupert, the host now picks which of the last 3 saves both computers share to start from (each shows the inning, outs, score and who's at bat), or starts a new game; the guest sees the list while the host picks, then gets the usual yes/no box naming the pick. Loading a save deletes the newer saves from the part of the game you went back on. **Version check:** when two online players are on different BODLS versions, both get a box saying which versions. The warning only shows on computers running 3.1.10 or later (a 3.1.9 or older opponent shows up as "older version" on the 3.1.10 side). Check code 2B5E5F (County's pictures changed). Checked in ScummVM on the 3.1.10 game: the booth on the batting and fielding screens with Bernie's ride playing, and the watermark. The picker panels and the version box were checked in ScummVM on test hooks while they were being made. Not yet played: a real two-computer online game with the picker or the version check.
- **Two more new teams (new in 3.1.9):** the Moldy Trees (city "Moldy", name "Trees"; replace the Kansas City Royals, AL Central) and the Frickbear Funtimes (city "Frickbear", name "Funtimes"; replace the New York Yankees, AL East). See [New teams](#new-teams). The game had no brown, so 3.1.9 adds a uniform colour: code 126, brown. The stats reporter now uses the right names for all the new teams (3.1.7 and 3.1.8 reports called them by the old big-league names). Check code DAB71F, the same as 3.1.7, but both players should be on 3.1.9.
- **Team names without "The" (new in 3.1.8):** Goofy Goobers, Magic Bats and Dreidel Ducks no longer have "The" in front (their city plate on the team picker is blank). The Penguins are now "Flippy Floppy" (city) "Penguins" (name). The Feud keeps its "The". Check code DAB71F, the same as 3.1.7, but both players should be on 3.1.8.
- **Six more new teams, Backyard Lot at normal speed, field boosts off (new in 3.1.7):** the Flippy Floppy Penguins, Goofy Goobers, Magic Bats, Guangdong Tigers, Dreidel Ducks and The Feud join the league (see [New teams](#new-teams)). Backyard Lot's run speed is now 0 (was -1; its bounce and hops are unchanged). Every player boost and nerf that comes from a field is switched off for now, including Ernie Steele's at Steele Stadium: the full list and how to turn them back on is in [Field boosts off](#field-boosts-off-317). The BODL shortcut's icon now reads BODL (the S stood for season 3). The patcher can also be run from inside the BODLS folder you play from (its folder unzipped into it, or its files): it updates and renames that folder, using the plain game next to it or the one named in the copy's new `plain_game.txt`. Check code DAB71F; both players need 3.1.7. Checked in ScummVM: the six teams on the team picker (tiles, badges, name plates, shirt and cap colours) and the watermark. Not yet played: a full game with the new teams, or online.
- **Field settings to the league's spec and new crowd sounds (new in 3.1.6):** Metrodome, Quantum Field, Webber Greens, Wrigley Field, County Stadium and Desert Buttes now all bounce 57 up / 73 along. Metrodome's run speed is 0 (was +1). Quantum Field keeps run speed +1 and now has no sliding. Desert Buttes gets Playground Commons' hops (±8° sideways, -2 to +3° up, wild ±15° / ±5°). Quantum Field (Vacant Warehouse), The Paveway (Crayne Construction), Dubois Diamond, Casa de Pablo and Desert Buttes have crowd sounds of their own. The stats report now carries the real build number. Check code 4B9B66.
- **Stats reports fixed for online games (new in 3.1.5):** a REPORT STATS report from an online game now says it was online and includes both coaches' names. Before, the game had already hung up by the time you clicked, so both were lost. The stats log is also written again when you click, so it includes the last play's stats that the other computer sends at the very end. Team names show properly again instead of "Team 137". 3.1.5 also has everything from 3.1.4 (The Paveway plays like Cement Gardens, wild bounces back). Check code 9123AD, the same as 3.1.4, but both players should be on 3.1.5.
- **The Paveway plays exactly like Cement Gardens, and wild bounces are back (new in 3.1.4):** The Paveway now has Cement Gardens' sideways bounce (80, was 72; the upward bounce was already 75), its hard-ground bounce sounds, its random-hop rule, and the Cement Gardens rules that are written into the game itself: fielders never dive, a ball that pops out of a glove skips off lower, the computer batter makes Cement Gardens' choices, and the ball lands with the hard-ground puff. Run speed 0, no sliding and the crowd noise were already the same. **Wild bounces** work again on every field that has them, as in the plain game: about 1 bounce in 21 takes a big wild hop. The online patch had switched them off by testing for a roll the dice can never make. Fields with wild hops: Dirt Yards, Sandy Flats, Casa de Pablo and Gator Flats (up to 25° sideways, 12° up or down); Playground Commons, Big City, Parks Dept. #2, Backyard Lot, Polo Grounds and Scrapco Field (15° and 5°); Cement Gardens, Tin Can Alley and now The Paveway (up to 2° sideways, 7° down to 2° up). Check code 9123AD.
- **County Stadium's barrel stands end-on again (new in 3.1.3):** the GO BEERS barrel is back the way it was in 3.0.14 and at the real County Stadium: lying with its round end facing home plate, GO BEERS across the top of that end, right behind the giant mug. It's bigger than before (about 35 ft across) so it towers over the mug. The versus screen and the overhead show the whole barrel; from the batter's box you see its top and the lettering over the wall. Check code 7E7F39.
- **County Stadium touch-ups and cheering fix (new in 3.1.2):** The bases sit right on the foul lines, as in the game's own fields, and the lines stop at the top of the batter's boxes. The seats now wrap all the way round behind home plate, with bigger fans close to the camera. At **both Fenway and County** the cheering crowd no longer paints over the pitcher panel ("ON THE MOUND", top right of the batting screen), the score panel (bottom left of the fielding screen) or the between-innings scoreboard. Check code 9F61B4.
- **County Stadium redone (new in 3.1.1):** the GO BEERS barrel, the mug, the chalet and the slide moved to center field, so the batter sees the barrel and the mug over the wall. The bases now sit where the game's own fields have them, on the base paths and square to the base lines. The parking lot cars are about 2.3 times bigger, with windshields, roofs, headlights and taillights. Bernie Beer's ride and the cheering crowd were redrawn for the new spot, and the matchup picture now looks at the barrel and mug. Check code A34BB6.
- **County Stadium's cheering crowd and Bernie Beer (new in 3.0.14):** County's fans jump up like Fenway's when a ball leaves the park and when runs score. When the home team hits one out at County, Bernie Beer (the Beers' mascot: big yellow handlebar mustache, blue cap, navy jersey) waves from the chalet, rides the slide down into the giant mug with a splash, and pops up out of the foam. See [Stadium animations](#stadium-animations) below.
- **County Stadium (new in 3.0.13; slot 24, home of the Beers):** Milwaukee's old ballpark, 315 / 377 / 402 / 377 / 315 ft with a 10 ft wall. In center field a giant GO BEERS barrel, a chalet on a scaffold tower and a slide down into a giant mug (in left-center until 3.1.1). Bleachers full of Fenway-style fans and a scoreboard in right-center. Plays like a normal grass field (bounce 57/70, run speed 0) with the Big City crowd. The z_ in the file name keeps it last, so no other field changes slot.
- **Resume fix (new in 3.0.12):** after resuming, each coach now gets their own team's players back. In 3.0.11 the rosters came back on the wrong sides online. It also keeps each coach on their own team if host and guest are the other way round from the saved game.

## Field boosts off (3.1.7)

Every player boost and nerf that comes from a field is switched off for now. Nothing was deleted, and a switch puts them back. The full list is in `FIELD_BOOSTS_OFF.md` (also in the project folder).

- **The game's own:** Kimmy Eckman at Eckman Acres and Ernie Steele at Steele Stadium (game script 239, in `room-2-239.scr`).
- **The stadium files' `player_boosts`:** Pablo Sanchez (Casa de Pablo), Marky Dubois (Dubois Diamond), Marty Cordova and kid 281 (Metrodome), Dmitri Petrovich and Reese Worthington (Quantum Field), Ashley and Sidney Webber (Webber Greens), Sammy Sosa's boost and Mark McGwire's nerf (Wrigley Field). The `.stadium` files still hold them; `install_stadiums.py` skips them while `FIELD_BOOSTS = False`.
- **Kept:** Maria, Barbara Jones' stamina for her teammates, Marky Dubois' Red Sox boosts, and the online patch's own boosts.

To turn them back on: set `FIELD_BOOSTS = True` in `install_stadiums.py` (or run it with `--field-boosts`), run `source/newteams317/fieldboosts_off.py <tree> --on` on the extracted game before building, refresh `room-2-239.scr`, bump the version and make a new patcher. Or ask Claude.

## Reporting stats

After a game, click **REPORT STATS** on the final score screen (it appears under "VS." once the announcers finish). It turns blue and reads STATS SAVED.

The game can't go on the internet, so the button only saves a report file (`report_s<session>_g<game>.txt`) next to the stats log in ScummVM's save folder. The **stats reporter** in the copy's `stats` folder sends it. Making the copy (or running the patcher) puts a **Play BODLS 3.2.1** shortcut (its icon reads BODL since 3.1.7) on the desktop: it starts ScummVM straight into the game and the reporter together, in a minimized window on the taskbar, and closes the reporter when ScummVM closes. Each time it starts and stops it also tidies ScummVM's save folder down to the files for the last 5 games (desync logs, stats logs and reports; a report that hasn't been sent yet is never deleted). If the shortcut goes missing, double-click `stats\Make Play BODLS shortcut.bat`. `Start stats reporter.bat` still runs the reporter on its own, and `Send stats now.bat` sends anything waiting and stops. Nothing is lost if the reporter wasn't running; it sends every report that hasn't gone yet. Mac: `python3 report_stats.py` in that folder. `stats/report_settings.txt` holds the sheet's web app link (`url=`) and the league key (`key=`).

The sheet (Google Apps Script `source/stats_sheet/Code.gs`, deployed as a web app from the sheet) keeps four tabs: **Games** (one row per game), **Teams** (each team's totals per game), **Players** (one row per kid per game: the stats log's batting and pitching columns plus IP) and **Reports** (every report received, with the raw data). Each game gets an ID made from the numbers both computers share, so when both coaches report, it counts once and is marked "Confirmed by both coaches". Two different reports of the same matchup within 3 hours from opposite coaches are both marked "Check" (the games may have gone out of step). Team and player numbers (game's team numbers and kid numbers) are kept in their own columns so league tables can be built from these tabs later.

Game side: `source/reportstats.py` (globals 750-751, global scripts 445-446, image 2300) and `source/watermark.py` (global 752, global script 447, image 2301), applied to the Fields tree after `olsave.py`. Both are paint and file writes only: no random numbers and nothing sent between the computers, so they can't desync online games. Not yet checked in a real full game: the line score (runs per inning) that the report includes.

## Making the copy

1. Put this `fields` folder inside your game folder, e.g. `E:\games\Backyardonline\fields`.
2. Double-click `make_fields_copy.bat`.

It copies your game folder to a folder named after the build, next to it: `E:\games\BODLS3.2.1`. Your original folder is never changed.

It then patches the copy and installs the stadiums. The first time takes a few minutes, because it unpacks the game into `BODLS3.2.1\_fields_workspace` (about 850 MB, kept for next time).

Play from the `BODLS3.2.1` folder the same way you play now. Each new build makes a new folder (and unpacks again the first time), so you can delete the old one once the new one works. Add it in ScummVM as another game and keep "Enable online competitive mods" on.

## Field slots

| Slot | Field |
|---|---|
| 0-9 | The game's own ten: Dirt Yards, Playground Commons, Cement Gardens, Eckman Acres, Big City Stadium, Super Colossal Dome, Steele Stadium, Tin Can Alley, Parks Dept. #2, Sandy Flats |
| 10 | The Sandlot (hard, lively dirt, wild random hops, a step slower) |
| 11 | Backyard Lot (plays like Playground Commons used to: its bounce and hops; normal run speed since 3.1.7) |
| 12 | Polo Grounds (plays like Big City) |
| 13 | Fenway Park (plays like Big City; live scoreboard and crowd) |
| 14 and up | The `.stadium` files, in alphabetical order. With the stadiums in this package: 14 Casa de Pablo, 15 Desert Buttes, 16 Dubois Diamond, 17 Gator Flats, 18 Metrodome, 19 Quantum Field, 20 Scrapco Field, 21 The Paveway, 22 Webber Greens, 23 Wrigley Field, 24 County Stadium |

The four parks play exactly as they did in their old slots. The only things they no longer pick up are the old slot's own: Ernie Steele's home bonus belongs to Steele Stadium, not Fenway (and is switched off in 3.1.7).

Changes to fields in this version:

- **Backyard Lot (3.1.7):** run speed 0 (was -1). Bounce and random hops unchanged. The Sandlot stays at -1.
- **Playground Commons:** run speed 0 (the game has it a step slower).
- **Sandy Flats:** run speed -1 (the game has -2). Its right-field corner is closed: the game leaves an 11-ft gap in the home-run boundary between the end of the right-field log and the foul line. A fly ball through the gap that came down just behind the log's end clipped the log low and stayed in play. There is now a ground-level home-run line across the gap, like the game's own two across centre field: a fly ball over it is a home run, a ball that hops over it is a ground-rule double, a roller comes back.
- **Scrapco Field:** mirrored left to right; run speed 0; Playground Commons' random hops.
- **The Paveway:** mirrored left to right (the CAUTION sign on home plate still reads the right way).
- **Casa de Pablo:** mirrored left to right; run speed -1.

Changes in this version:

- **Crowd sounds:** a field's crowd can now cheer for strikeouts, home runs, runs and the rest, the way the game's three big parks do, using one of their crowds. It can also take another field's crowd noise and ground sounds.

  | Field | Crowd noise | Cheers |
  |---|---|---|
  | The Sandlot | Parks Dept. | Parks Dept. |
  | Polo Grounds | Super Colossal Dome | Super Colossal Dome |
  | Fenway Park | Super Colossal Dome | Super Colossal Dome |
  | Metrodome | Super Colossal Dome | Super Colossal Dome |
  | Webber Greens | Parks Dept. | Parks Dept. |

  An earlier build had the game's Parks Dept. and Super Colossal Dome crowds swapped (the game numbers them 8 and 5), so the Sandlot, Webber Greens and the Metrodome had the wrong crowd. That's fixed.
  | The Paveway | Cement Gardens | none |

- **Casa de Pablo:** plays like Dirt Yards (its bounce, ground sounds and random hops), run speed -1.
- **Gator Flats:** plays like Sandy Flats (its bounce, sand sounds and random hops), run speed -1.
- **The Paveway:** plays exactly like Cement Gardens (since 3.1.4; before that it only had no sliding).
- **Fenway Park:** the Bottom of the Barrel sign on the bare panel of the Green Monster, left of the scoreboard (fielding screen).
- **Marky Dubois:** no longer gets his boost against, or his drop with, the Chicago Bean Pushers (the Red Sox ones stay).
- **New fields:** Desert Buttes (bounce 57 up, 70 along; run speed 0) and Quantum Field (bounce 25 up, 66 along; run speed +1). (Both changed in 3.1.6, see above.) Quantum Field's boosts for Dmitri Petrovich and Reese Worthington are in its file (switched off in 3.1.7). Its file also has announcer lines and a replay-board spot; the copy doesn't use those yet (its announcer lines are the Parks Dept. ones anyway).
- **Tokyo Tin Can Alley removed.** The game's own Tin Can Alley (slot 7) is still there. The stadiums after it move up one slot.
- **Scrapco Field:** Alex Rodriguez and Ken Griffey Jr. no longer lose ratings there. (The nerf came with the stadium file, not the game; it can be put back.)
- **Metrodome roof and fielders:** on a pop-up that hits the roof, the fielding circle and the fielders go where the ball was hit, as if there were no roof. When the ball comes off the roof, it's up to you to move your fielder to it.
- **Barbara Jones:** gives every teammate +10 stamina, like Cal Ripken Jr. (with both on a team, it's +20).

New settings for a `.stadium` manifest: `crowd_audio` (since 3.1.6: the path of a WAV in the stadium file, 8-bit mono 11,025 Hz, under a minute, played as its crowd loop; it is added to the game as sound 4290 + slot), `crowd_ambience` (a game field 0-9 whose crowd noise to use), `crowd_cheers` (4 Big City, 5 Super Colossal Dome, 8 Parks Dept.), `ground_sounds` (a game field whose ground-bounce sounds to use), `no_slide` (true) and, since 3.1.4, `plays_like` (only 2, Cement Gardens: the Cement Gardens rules written into the game's own code).

The three stadium files as BASE made them are in `stadiums_original`. To change one back, copy it over the one in `stadiums` and run `install_stadiums.bat`.

`source/mirror_stadium.py` is the tool that did it. It can mirror any `.stadium`, set its run speed (`--run -1`) and give it one of the game's random-hop rules (`--hops 2` is Playground Commons'); ask Claude to run it for other stadiums.

## Adding or removing stadiums

1. Drop `.stadium` files into `stadiums`, or take them out. These can be BASE stadiums, or ones saved from the Stadium Builder with **Download .stadium**.
2. Double-click `install_stadiums.bat`.

It rebuilds the copy's game files with exactly what's in the folder, in alphabetical order of the file names. `fields.txt` in the copy lists the slots.

## Online

The field arrows in the challenge room go through every field, the new ones included. Each new field gets its own picture in the challenge room.

Both players need the same copy and the same set of fields: after this update, both run `make_fields_copy.bat` again (the slots changed, so `install_stadiums.bat` alone is not enough). `fields.txt` shows a **check code**: if both players have the same code, they have the same fields in the same slots. The easy way is to share the whole `stadiums` folder.

The copy replaces six of the online patch's `room-*.scr` scripts with its own, and since 3.2.1 also ships a seventh unchanged (`room-3-2147.scr`) so every player has the same one:

| Script | What it does in the copy |
|---|---|
| `room-40-2106.scr` | The challenge room arrows, which now go past Sandy Flats |
| `room-4-2217.scr` | Between innings, the batting screen picture for the new fields |
| `room-2-239.scr` | Player boosts: the online patch's own, plus Barbara Jones' stamina and no Bean Pushers boost for Marky Dubois. The field boosts (Kimmy at Eckman Acres, Ernie at Steele Stadium) are in it but switched off in 3.1.7 |
| `room-1-39.scr` | Random hops: the online patch's own, plus the Sandlot's and a stadium's chosen rule (`random_hops`); since 3.1.4 the wild hops fire again (1 roll in 21, as in the plain game) |
| `room-3-2076.scr` | Runner clicks: the online patch's own version, plus a line in the runner log for each click |
| `room-1-11.scr` | The music: the online patch's own version, with the nine new songs in the home run pool |
| `room-3-2147.scr` | Fielding errors: the online patch's own (20 Sep 2026 version, from a clean game), unchanged; shipped so no player uses an older one |

If a new version of the online patch comes out, ask Claude to carry these changes over to it.

## Online save (Prince Rupert)

Pick a crashed Prince Rupert game up where it stopped.

**Saving.** In a Prince Rupert game, both computers save the game at the start of every at-bat, in ScummVM's save folder (where the logs go). The last three at-bats are kept, in `online_<opponent>_0.sav`, `_1.sav` and `_2.sav`. They're deleted when the game is finished, so they're only left behind by a game that didn't finish. Other lobbies and offline games don't save.

**Resuming.** Next time the same two players start a Prince Rupert game (host and guest can be either way round), the game checks after you pick your team names:
1. The two computers compare their saves. A save counts if both computers have it with the same game situation (inning, outs, score by inning, lineups, batting order, batter, pitcher, runners). Kids' stats and fatigue are saved too but aren't part of that check (since 3.2.1: online only the host records stats as they happen, so the two copies could differ and no save ever matched).
2. The host gets a panel listing those saves (up to 3, newest first) with the inning, outs, score and who's at bat, plus *Start a new game instead*. The guest sees the same list while the host picks, then gets a yes/no box naming the pick.
3. If the guest says yes, the saved rosters are used instead of new ones, the game goes to the saved field, and play starts at that at-bat. Newer saves from the replayed part of the game are deleted.
4. If either says no, or there's nothing to resume, it's a normal new game. Starting a new game against that opponent replaces the old saves at its first at-bat.

Both players need the same BODLS version (3.2.1 saves don't match older ones). Against an older copy the game waits about 10 seconds for an answer, then starts a new game.

**Stats from the save (3.2.4, `source/savestats.py`).** Each save also holds, after the checksum: every kid's pitcher outs (`outs=`, global744) and name (`name=`), this computer's coach (`mycoach=`) and build (`build=`), and an `[extra]` section: `last`/`base` (outs not yet credited to the pitcher on the mound) and `root`, the game's lineage = checksum+1 of its first save, carried through every resume in global767 and also written as `root=` in the REPORT STATS report file. Resuming now brings back each pitcher's outs. The stats reporter sends the newest leftover save as an "unfinished" game (after 30 idle minutes, or when ScummVM closes after "Play BODL"); the side league sheet script (v4) deletes it again when a later save or the finished game of the same lineage arrives. `report_stats.py --test-save` / `report_stats.ps1 -TestSave` show what a save would send.

**Resume log (3.2.1).** Every resume check writes lines to `resume_log.txt` in ScummVM's save folder on both computers: which saves each side had, which matched, what the host picked and what the guest answered. If the prompt doesn't show, send Claude that file from both computers.

`logs\show_logs.bat` copies the saves out as `online save - <opponent>_N.txt`, if Claude needs to look at them.

## What carries over from a .stadium

These work:

- Walls
- Fielding and batting pictures
- Menu, team-info, strategy, matchup and scoreboard pictures
- Name plates
- Ground bounce and run speed
- Random hops (`random_hops` in the manifest: 0 none, or 1 + the number of the game's own field whose rule to use)
- Batting-screen fielder spots
- Player boosts
- Animations: a cheering crowd and a home-run show (see [Stadium animations](#stadium-animations))

The outfielders also start the same share of the way to the wall as at the standard parks.

**Walls that work.** The game only checks a ball against the walls listed in a grid stored with each field. Several of the BASE stadiums (Gator Flats, Metrodome, Webber Greens, Wrigley Field, Desert Buttes and Quantum Field) come with that grid empty, so the ball went straight through every fence. `install_stadiums.bat` now builds the grid from the walls, the same way the game builds its own (it gives the game's own fields exactly the grid they ship with), and says which stadiums it fixed. **The Metrodome's roof.** The Metrodome file has a block standing on the infield in front of home plate, which would stop every hit. The installer turns any such block into a roof over the same outline, at its top: for the Metrodome, over the infield out to about 80 ft, 75 ft up. A rising ball that reaches it drops back down at 60% of its speed, with a thud, like a ball off the top of a wall; high pop-ups hit it. The fielders and the fielding circle don't know about the roof: they go where the ball was hit, and you have to adjust when it comes off the roof. It's checked with whole numbers only and no random numbers, so it plays the same on both computers online.

**Walls 0 tall (3.2.5).** Quantum Field's file has two walls 0 tall, just outside the foul lines. The ball rolls over them, but the fielders' wall check (scr221) ignores height, so they stopped fielders dead (behind the satellite panel past third base, and the same line past first). `install_stadiums.py` now leaves any 0-tall wall out of the cell grid, so fielders cross them too. Only Quantum Field has any. **Extra walls (3.2.5):** `stadium_extra_walls.json` adds walls to a stadium on install (ground points in game inches plus a height). Quantum Field gets 16: around the satellite and solar panel (10 ft) and the lunar module (15 ft), traced from Ryan's markup, so the ball and the fielders both stop there.

The Paveway's open left-field corner and Dubois Diamond's small gap in right field are part of their designs and stay as they are.

These are not in yet:

- Occlusion pictures (the ball shows in front of fences instead of going behind them)
- Custom announcer clips (the announcer uses his general lines at new fields)
- BASE's ground-rule-double chance and water flags on walls (those walls play as ordinary walls)

## Stadium animations

A `.stadium` can now bring its own animations, played the same way as Fenway's crowd: the game paints new pixels over the field picture. County Stadium uses both kinds.

- **Cheering crowd** (`"animations": {"crowd_cheer": {"overhead": [...], "batview": [...]}}`): three full-size pictures per screen (the crowd at rest, then the two cheer frames), where colour 5 is see-through. Same timing as Fenway: on the fielding screen when a ball leaves the park and whenever a run scores, on the batting screen for a moment after runs scored.
- **Home-run show** (`"home_run_show": {"overhead": [rest, frame 1, frame 2, ...], "steps": [...]}`): a list of frames and which one shows on each step (about 4 steps a second; 0 puts the picture back). It plays on the fielding screen when the **home** team hits one out. At County, that's Bernie Beer's ride down the slide (about 9 seconds).

The installer puts them in global scripts 435 (fielding screen) and 436 (batting screen), started where Fenway's crowd starts, for slots 14 and up. Like Fenway's crowd, they only read the score, the inning and how the play ended, never change anything and never use the game's random numbers, so the two players stay in step online. They add no globals (the batting screen reuses Fenway's runs-seen counter, 762). The installer makes the areas where the game draws its own panels see-through in every frame (the batting screen's pitcher panel at 466-614 x 0-68, the fielding screen's score panel at 0-164 x 396-480), and the between-innings scoreboard (lsc2128) stops script 436 while it is up. Fenway's own batting-screen crowd strip and script 379 got the same treatment in the fields patches.

## Fenway's crowd

The crowd jumps up with their arms in the air:

- On the fielding screen, when a ball leaves the park (about 10 seconds) and whenever a run scores (about 5 seconds). Half the crowd is up while the other half is down, then they swap, so the stands bounce.
- On the batting screen, for a few seconds when play comes back to the plate after runs scored.

About one fan in eight stays seated.

It works the same way as the scoreboard: the game paints the fans' new pixels over the stands. It reads the score and how the play ended, but never changes anything and never uses the game's random numbers, so the two players stay in step online.

**Redrawn (this version).** The fans are drawn more like the game's own crowds: smaller heads on bigger bodies, rounded shading with a little grain, most of them turned toward the infield. They sit the way the game seats people: fewer of them, bigger, a seat apart on rows far enough apart that you see each fan on a bench with the row in front below them, not a carpet of heads.

## New teams

| Team | Replaces | League | Colours |
|---|---|---|---|
| Tampa Bay Typhlosion | Tampa Bay Devil Rays | AL East | Red shirt, orange cap; red / orange uniforms |
| The Rally Rompers | Montreal Expos | NL East | Yellow shirt, purple cap; yellow / purple uniforms |
| Infield Flies | Chicago Cubs | NL Central | Cubs blue and red kept (logo: the fly from the INFIELD FLY pop-up) |
| Chicago Bean Pushers | Chicago White Sox | AL Central | Silver uniforms with white home shirts; white shirt and cap on the team picker (the picker has no silver) |
| Baltimore Edgar Allan Crows | Baltimore Orioles | AL East | Black and purple |
| San Francisco Major Monopolies | San Francisco Giants | NL West | Black and orange |
| Milwaukee Beers | Milwaukee Brewers | NL Central | White shirt, blue cap; white / blue uniforms |
| Flippy Floppy Penguins (city "Flippy Floppy", name "Penguins") | Arizona Diamondbacks (team 123) | NL West | Purple and white: purple home shirt and cap, white away shirt |
| Goofy Goobers | Cleveland Indians (130) | AL Central | Yellow and purple: yellow home shirt, purple trim |
| Magic Bats | Colorado Rockies (131) | NL West | Diamondbacks purple and yellow (3.2.2): purple home shirt and cap, yellow trim |
| Guangdong Tigers | the Pet Rocks (Detroit Tigers slot, 132) | AL Central | Red and yellow |
| Dreidel Ducks | Florida Marlins (133) | NL East | Gold and blue: gold home shirt and cap, navy trim (yellow / blue on the team picker, which has no gold) |
| The Feud | Oakland Athletics (142) | AL West | Green and white: green home shirt and cap |
| Moldy Trees (city "Moldy", name "Trees") | Minnesota Twins (138; was Kansas City 135 until 3.2.2) | AL Central | Brown and green: brown cap and home shirt, green trim, white away shirt (light brown shirt and green-brim cap on the team picker) |
| Frickbear Funtimes (city "Frickbear", name "Funtimes") | New York Yankees (140) | AL East | Black and white: black cap and home shirt, white trim and away shirt |
| Average Joe's | Pittsburgh Pirates (144) | NL Central | Red and orange: red cap and home shirt, orange trim, white away shirt |
| Delvecchio Dingers | Seattle Mariners (147) | AL West | Navy (Yankees blue) and yellow: navy cap and home shirt, yellow trim, white away shirt. Face logo on the small pictures |
| Lucky Duckies | San Diego Padres (145) | NL West | Green and yellow: green cap and home shirt, yellow trim, white away shirt |
| Rainbow River Otters | Texas Rangers (150) | AL West | Teal and grey: teal cap and trim, grey home shirt, white away shirt, teal team page. Otter logo on the small pictures |

Each team keeps the players of the team it replaces. **3.1.7 replaces the Pet Rocks with the Guangdong Tigers** (Ryan's choice: the new teams could go on any big-league team or the Pet Rocks).

The 3.1.7 teams (and the 3.1.9 ones) are made by `source/newteams.py` straight into the game files, not through `teams/teams.csv` (the team builder sheet still describes the older custom teams). Their logos are drawn into every team picture: the team pickers (the big logo, both league tiles, the division logos), the round badge on the team page, the small logos, the name and city banners and the green and purple name plates, lettered with the game's own letters. The round badges are painted with a palette the game sets for that screen, not the picture's own, so it was measured from the emulator for each badge spot (`badge_palettes.json`). The Bean Pushers and the Major Monopolies have original mascots drawn for them (a coffee bean pushing a wheelbarrow of beans, and a piggy bank in a black cap); the Crows use the crow and moon from their logo.

The earlier custom teams (the six above and the Pet Rocks) were built from one sheet, `teams/teams.csv`, by `teams/teambuilder.py`; `teams/README.txt` explains the columns. Rebuilding from that sheet would not include the 3.1.7 teams (and would bring the Pet Rocks back), so ask Claude to add the 3.1.7 teams to it before using it again.

Every logo is drawn from the team's logo: the team pickers, the matchup and versus screens, the team page, the pick-your-kids badge and the scoreboard. Each group of team pictures gets its palette rebuilt around the custom logos (the colours the big-league teams use are kept exactly), so the logos keep their real colours. The names are lettered in the game's own letters (from the logoautogen toolkit). The announcers' recorded team-name lines are the plain game's (since 3.2.1), so with the announcer on (offline only) a renamed team can be called by its old big-league name.

## Home run songs

The nine songs (`songs` folder, `sound8162.wav` to `sound8170.wav`) go into the copy's music file when it's made. A generic player's home run now picks from 19 songs: the original 10 plus these 9. Kids with their own home run song keep it. Online, both players need the new copy, or a home run will play a song the other computer doesn't have.

To add more later, drop 8-bit, 11025 Hz mono `.wav` files named `sound8171.wav` and up into `songs` and ask Claude to add them to the pool.

## Logs

These work as they did in the bug-fix copy. The desync log's game-start checkpoint now also records the field slot and how many fields the copy has, so `compare_logs.bat` reports it if two players started a game on different fields or with different field sets.

**Desync or crash online:**
1. Both players run `show_logs.bat`. It saves `desync log - session N.txt` next to it.
2. One player sends their file to the other.
3. Drag both files onto `compare_logs.bat` at the same time. It writes and opens `desync_report.txt`, showing where the two games stopped matching and what was different.

Each game launch is a new session. `show_logs.bat -s 3` picks session 3.

**Stats:** after a game, run `show_logs.bat`. It saves `stats - session N game G.txt`, with each team's batting and pitching as tab-separated rows in the league sheet's column order.

**Runner log:** for stuck runners. It's part of the desync log (`show_logs.bat` saves it with the rest), as `RUNNER` lines:

- When a forced runner standing on a base is held back, it records which check is holding them: the batter hasn't hit the ball yet, waiting for a click (a forced runner who went back to his base while the ball was in the air), an infield fly, the play is over with the pitcher on the mound, the pitcher is holding the ball at the mound, waiting for the runner ahead, an obvious foul, or the runner's own judgment. It also records the runner's base, where they're headed, whether they're forced, and the state of the play.
- It writes another line when the runner is let go.
- Each runner click the game ignores (`CLICK IGNORED`) or accepts gets a line too, saying which runner, which base, and whether the click came from this computer or the other one.

Online, the two computers don't write the same runner lines (one of them copies the runners from the other), so `compare_logs.bat` skips them when it compares the logs. When a runner gets stuck, send both players' desync logs.

**Outs log:** `show_outs_log.bat` saves and opens `outs_log.txt`, a line for every out during a play and the rule that called it. Your online patch replaces the game's runner script, so forced outs, caught flies and "out recorded" don't write lines; tags and passed runners do.

The same tools are copied into the Fields copy's own `logs` folder, so a player who gets the copy from you has them too; both players need a Fields copy for both ends to write logs. The tools look in the newest `BODLS` copy first, then an older `_Fields` copy, then the `_Bugfix` copy and ScummVM's save folders. If you play both copies, their logs land in the same ScummVM save folder; the session numbers keep them apart.

## Notes

- The online patch keeps its own numbers in the game's globals 747-749 (its custom lineups). The copy's own additions use other numbers: the logs 740-746, the field slots 710-711, the runner log and Fenway's crowd 760-762, the Metrodome's roof 763, and the crowd cheers and no-sliding flags 764-765 (the copy raises the game's limit on globals from 750 to 800). An earlier build of this copy used 747-749 for the runner log and the crowd, which scrambled the lineups online and crashed on the first pitch with "writeArray: array ... out of bounds".

- The game can only hold so many arrays (lists) in memory at once; the original limit was 127. The field tables now take one, and the copy raises the limit to 512 (tested holding 450 at once), so the logs have room in a long online game. (An earlier build used 13 and could crash mid-game with "Out of array pointers, 127 max!".)

- Making the copy (`make_fields_copy.bat`, `install_stadiums.bat`) needs Python 3. The log tools don't: `show_logs.bat`, `show_outs_log.bat` and `compare_logs.bat` run with Windows PowerShell, which comes with Windows.
- It uses `baller.exe` (in `tools`), the Backyard modding tool, to unpack and rebuild the game. This is the official 0.6.5 Windows release from <https://github.com/whatisaphone/baller>, unmodified (AGPL-3.0; see `tools/LICENSE`).
- `source\county_stadium` has the scripts that draw County Stadium (`render2.py`), its cheer frames and Bernie Beer's ride (`anim.py`, with Bernie in `beerguy.py`).
- `source` has the scripts that make the field slots (`fieldslots.py`; `moveslots.py` gives the four parks their own slots and holds the Sandy Flats and switch-hitter changes; `mkpatch.py` makes the patch files), the logs (including the runner log, `runnerlog.py`), the baserunning fixes (`runnerfix.py`), the inactivity timer (`noidle.py`), Fenway's crowd (`fencrowd.py`, with the fan models in `bymodels.py`), its menus (`fennames.py`) and the earlier one-off team scripts (`newteams.py`, `teams3.py`; the team builder in `teams` replaces them), for the wiki or anyone curious.
