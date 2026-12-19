Logs for the Fields copy of Backyard Baseball 2001
==================================================

Both players should play from a Fields copy made from the same fields package,
so both computers write the logs. These tools are in each copy's "logs" folder.

When an online game desyncs or crashes
  1. Both players double-click show_logs.bat. It saves
     "desync log - session N.txt" in this folder.
  2. One player sends their file to the other.
  3. Drag BOTH files onto compare_logs.bat at the same time. It writes
     desync_report.txt and opens it: where the two games stopped matching,
     what was different, and any messages that never arrived.
  Each game launch is a new session; "show_logs.bat -s 3" picks session 3.
  If ScummVM shows a debugger window with an ERROR line, copy that line too.

Stuck runners
  The desync log also has RUNNER lines: when a forced runner standing on a
  base is held back, which check is holding them (and when they're let go),
  and every runner click the game ignores or accepts. The two computers don't
  write the same runner lines, so after a stuck runner send both desync logs.

Freezes
  If an online game freezes at the end of a play, send both desync logs (if you restarted the game, use
  show_logs.bat -s N with the session before the newest one). WAIT lines show which step each computer
  was stuck waiting on.

Stats
  After a game, show_logs.bat also saves "stats - session N game G.txt":
  each team's batting and pitching, tab-separated, in the league sheet's
  column order (paste into Google Sheets).

Outs log
  show_outs_log.bat saves and opens outs_log.txt: every out during a play and
  the rule that called it.

The logs themselves are kept (compressed) in ScummVM's save folder; these
tools find them there.

No Python needed: the .bat files run the .ps1 versions with Windows
PowerShell, which comes with Windows. The .py versions do the same thing
for anyone who prefers Python (python show_logs.py, python compare_logs.py).
