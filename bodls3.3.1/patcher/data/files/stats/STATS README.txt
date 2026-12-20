Reporting game stats to the league sheet
========================================
BODLS 3.2.x sends games to the side league sheet (S2 Bottom of the Barrel).


Windows
-------
Play with the "Play BODLS 3.3.1" shortcut on your desktop (the patcher puts it there). It starts the game and the
stats reporter together. The reporter is the small window that appears in your taskbar: leave it there. It closes by
itself when you quit the game.

After a game, click REPORT STATS on the final score screen. The button turns blue (STATS SAVED) and the game goes
to the league sheet a few seconds later. The reporter window says when it got there.

The first time, the shortcut asks you to pick the ScummVM program you play BODL with (scummvm.exe) and lists the
copies it finds with their version numbers; pick the newer one. It remembers your pick in play_settings.txt here
(delete that file to pick again). If ScummVM doesn't have this BODL folder as a game yet, it tells you to add it (Add Game, pick the folder, keep
"Enable online competitive mods" on); after that the shortcut starts the game directly.

Why a shortcut: the game can't go on the internet itself, so the button saves a report file and the reporter
sends it. If you started the game some other way, nothing is lost: double-click "Send stats now.bat" (or start the
game with the shortcut next time) and it sends every report that hasn't gone yet.

Both coaches can click REPORT STATS. The sheet knows it's the same game: it's only counted once, and it's marked
"Confirmed by both coaches". If the two reports of the same matchup have different numbers (the games went out
of step), the sheet marks both "Check".

Disconnected game (new in 3.2.4): if an online game never reaches the final out, there's no REPORT STATS button,
but the game's last online save is still in the save folder. The reporter sends the stats from that save as an
"unfinished" game: when you quit the game with the shortcut, or once the save has sat for 30 minutes. If you
resume the game later and finish it, its normal report replaces the unfinished one in the sheet. Unfinished games
only come from games played with 3.2.4 or later (the save didn't hold pitcher outs or names before).

Lost the shortcut? Double-click "Make Play BODLS shortcut.bat".

Mac
---
Play with "Play BODL" on your Desktop (the Mac patcher puts it there; it's the same as "Play BODL (Mac).command"
in this folder). It opens a Terminal window, starts ScummVM on this BODL folder and sends REPORT STATS games while
you play. Leave that Terminal window open; it stops by itself when you quit ScummVM.
The first time, it asks which ScummVM to use (type its number, or drag the ScummVM app into the window and press
Return). It remembers your pick in play_settings.txt here; delete that file to pick again.
It needs Python 3. If your Mac doesn't have it, the window says so: get it from python.org/downloads/macos.
Also here: "Start stats reporter (Mac).command" (only the reporter, if you start ScummVM yourself) and
"Send stats now (Mac).command" (sends every report that hasn't gone yet, then stops).
If macOS says it can't check a .command file the first time: right-click it, choose Open, then Open again (on
macOS 15 and later: System Settings > Privacy & Security > Open Anyway).
Don't run report_stats.py by typing its path alone in Terminal; type  python3 report_stats.py  from this folder.


ChromeOS (Chromebook) / Linux
-----------------------------
Play with "Play BODL" in the launcher (the patcher adds it; on a Chromebook it's in the Linux apps folder). It
opens a Terminal window, starts ScummVM on this BODL folder and sends REPORT STATS games while you play. Leave that
window open; it stops by itself when you quit ScummVM. Or, in the Terminal, from this folder:  bash play_bodl.sh
If you have more than one ScummVM, it asks which one the first time (delete play_settings.txt to pick again).
Use the Linux ScummVM from Flathub (see the patcher's READ ME): the Android one's saves can't be seen from Linux.

Settings
--------

report_settings.txt holds the sheet's link and the league key. Don't change them unless the league tells you to.

Shared replays (3.3.1): when "Play BODL" starts, the reporter also looks in the ScummVM save folder for one-file
replays (replay_<coach>_vs_<coach>_s#_g#.rpb) that are not in the Replays list yet and adds them to replay_index.ini,
so a replay someone sent you shows up in the game. Nothing is sent anywhere for this.
