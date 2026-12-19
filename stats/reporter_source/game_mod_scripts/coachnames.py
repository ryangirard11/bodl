#!/usr/bin/env python3
"""Online flag, coach names and the last play for REPORT STATS (on top of reportstats.py).

An online game hangs up a moment after the final score screen opens: the matchup room's lsc2077 clears global399
(online) and scr361 frees global544 (opponent's name). The button's click comes later, so reports said online=0 with
no coach names. Now scr446, which starts on that screen before the hang-up, remembers both (global790, global791)
and the click writes those.
Online, one computer keeps some stats (at-bats, batters faced) and sends them to the other in batches; the last batch
goes out at game end (lsc2215 -> scr232), after the other computer has already written its stats log (scr315), so
its log missed the last play. The click now writes the stats log again first, by which time that batch is in.
Paint/file only: nothing random, nothing sent between computers.
Usage: python3 coachnames.py <tree>     Uses: globals 790-791."""
import pathlib, sys

tree = pathlib.Path(sys.argv[1])
rd = lambda f: (tree / f).read_text(encoding='latin-1')
def wr(f, s): (tree / f).write_text(s, encoding='latin-1')
def edit(f, old, new):
    s = rd(f)
    if s.count(old) != 1: sys.exit(f'coachnames {f}: anchor found {s.count(old)} times:\n{old}')
    wr(f, s.replace(old, new))

if 'global790' in rd('project.scu'):
    sys.exit('coachnames: already applied')
if 'scr445@445' not in rd('baseball.scu'):
    sys.exit('coachnames: apply reportstats.py first')

edit('project.scu', 'var global751@751\n', 'var global751@751\nvar global790@790\nvar global791@791\n')
edit('baseball.scu', '''    ; after the announcers' wrap-up (it plays over this screen), and only if still on the final score screen
    break-here.multi 2
''', '''    ; an online game hangs up a moment after this screen opens (lsc2077 clears global399, scr361 frees global544),
    ; so remember now whether it was online and who the other coach was
    if global791 {
        undim global791
        global791 = 0
    }
    global790 = global399
    if (global399 && global544) {
        sprintf global791 "%s" global544
    }
    ; after the announcers' wrap-up (it plays over this screen), and only if still on the final score screen
    break-here.multi 2
''')
edit('baseball.scu', '''    global751 = 1
    sprite.init global750
    sprite.state 2
''', '''    global751 = 1
    sprite.init global750
    sprite.state 2
    ; online, the last play's stats reach this computer after the game-end stats log was written: write it again
    start-script scr315
''')
edit('baseball.scu', 'global390 13 10 global399 13 10 local3 13 10', 'global390 13 10 global790 13 10 local3 13 10')
edit('baseball.scu', '''    if global399 {
        if global543 {
            sprintf local1 "mycoach=''', '''    if global790 {
        if global543 {
            sprintf local1 "mycoach=''')
edit('baseball.scu', '''        if global544 {
            sprintf local1 "oppcoach=%s%c%c" global544 13 10''', '''        if global791 {
            sprintf local1 "oppcoach=%s%c%c" global791 13 10''')
print('coachnames: applied')
