"""3.1.14: batview lsc2151 (batting-screen team name plate) had a special case for team 123 (the D-backs: their
short "D'BACKS" plate, set 320 frame 4). Team 123 is the Flippy Floppy Penguins now, so the case is switched off and
they use their own plate like every other team.  usage: penguins_scoreboard.py <tree>"""
import sys
p = sys.argv[1] + '/batview.scu'; s = open(p, encoding='latin-1').read()
old = "        if (local4 == 123) {\n            local6 = 320\n            local7 = 4"
assert s.count(old) == 1
open(p, 'w', encoding='latin-1', newline='').write(s.replace(old, old.replace('== 123)', '== 123 && 0)')))
