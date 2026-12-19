#!/usr/bin/env python3
"""Average Joe's colours (BODLS 3.2.2): red and yellow instead of red and orange.
  joecolors.py <tree>
Team 144 row in scr285 (global597): kid-team colours (4, 5) 1 red / 6 orange -> 1 red / 3 yellow; uniform cap, trim,
away, home (7..10) 1 6 8 1 -> 1 3 8 1 (same as the Guangdong Tigers); background colour (3) 6 orange -> 3 yellow."""
import pathlib, sys
f = pathlib.Path(sys.argv[1]) / 'baseball.scu'; s = f.read_text(encoding='latin-1')
old = 'array-assign-row global597 144 [13 2 2 6 1 6 53 1 6 8 1]'
new = 'array-assign-row global597 144 [13 2 2 3 1 3 53 1 3 8 1]'
if s.count(old) != 1: sys.exit(f'joecolors: anchor found {s.count(old)} times')
f.write_text(s.replace(old, new), encoding='latin-1', newline=''); print('joecolors ok')
