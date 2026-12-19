#!/usr/bin/env python3
"""Outs log: don't crash when the fielding lineup isn't loaded yet (BODLS 3.2.2, 2026-12-02).

  outsnamefix.py <tree>      (refuses a tree it is already in)

WHY. Ryan (3.2.2, bottom 3rd, right after a walk): ScummVM stopped with
"ERROR: (3:2410:0x19162): readArray: Reference to zeroed array pointer!". Offset 0x252 into overhed lsc2410
(the outs log writer) is the read of room3[global293 - 37], the fielder-holding-the-ball's kid number, used only to
print the fielder's name in outs.log. room3 (the fielding team's lineup) is a room variable: it's empty after the
overhead room is (re)entered until lsc2154 fills it. At the end of a play lsc2109 starts lsc2107 BEFORE lsc2154,
and lsc2107 writes the "PLAY START" line, so on the first play after entering the room with a fielder already
holding the ball (pitcher with the ball after ball four) room3 was still 0.

FIX. The log line falls back to the fielding team's lineup (global310[1 - batting team][4], what lsc2154 uses) when
room3 is empty, and prints "?" if that's empty too. Only the log text changes; game logic untouched.
"""
import pathlib, sys
f = pathlib.Path(sys.argv[1]) / 'overhed.scu'
s = f.read_text(encoding='latin-1')
OLD = '        start-script scr229 room3[global293 - 37]\n        sprintf local4 "    ball: fielder %d %s at'
if 'local8 = global310[abs (global294 - 1)][4]' in s: sys.exit('outsnamefix: already in this tree')
if s.count(OLD) != 1: sys.exit(f'outsnamefix: anchor found {s.count(OLD)} times')
s = s.replace(OLD, '''        if room3 {
            start-script scr229 room3[global293 - 37]
        } else {
            local8 = global310[abs (global294 - 1)][4]
            if local8 {
                start-script scr229 local8[global293 - 37]
            } else {
                undim global263
                assign-string global263 "?"
            }
        }
        sprintf local4 "    ball: fielder %d %s at''')
f.write_text(s, encoding='latin-1', newline='')
print('outsnamefix ok')
