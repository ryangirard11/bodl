#!/usr/bin/env python3
"""REPORT STATS for BYB-SaveState (2026-12-01, Ryan): the stats file, the REPORT STATS button and the report file.

  statsonly.py <save-only tree> <BODLS 3.2.2 tree> <version>     (run after saveonly.py; edits the first tree in place)

Copies from BODLS 3.2.2:
  - scr315   writes stats_s<session>_g<game>.txt (every kid's batting and pitching for this game) into ScummVM's save folder
  - scr445   REPORT STATS click: writes the stats file again plus report_s<session>_g<game>.txt (teams, runs, hits,
             errors, line score, field, both coaches' online names); the version line says <version>
  - scr446   puts the button on the game-over screen and remembers the opponent coach's name
  - image 2300 (the button) and the matchup hooks (lsc2093 makes it, lsc2094 its hover text, exit removes it)
New, instead of BODLS's desync log (scr56, which also counted pitcher outs): a slim scr56 that only numbers the
session (stats.ini in the save folder) and counts the outs each pitcher got. No logs, nothing random, nothing sent
between the two computers, so it can't affect online sync.
Globals: 740-741 (session, game), 744-746 (pitcher outs), 750-751 (button), 790-791 (online flag, opponent name).
"""
import pathlib, re, shutil, sys

T, SRC, VERSION = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
rd = lambda t, f: (t / f).read_text(encoding='latin-1')
def wr(f, s): (T / f).write_text(s, encoding='latin-1', newline='')

def block(text, head):
    m = re.search(rf'^{re.escape(head)}[^\n]*\{{\n', text, re.M)
    if not m: sys.exit(f'statsonly: {head} not found')
    return text[m.start():text.index('\n}\n', m.end() - 1) + 3]

def sub(s, old, new, what):
    if s.count(old) != 1: sys.exit(f'statsonly: {what}: anchor found {s.count(old)} times')
    return s.replace(old, new)

if 'scr445@445' in rd(T, 'baseball.scu'): sys.exit('statsonly: already in this tree')
if 'lsc2480@' not in rd(T, 'batview.scu'): sys.exit('statsonly: run saveonly.py first')

SLIM56 = '''script scr56@56 {
    var local0 local1 local2 local3 local4 local5 local6 local7

    if (global740 == 0) {
        sprintf local6 "%sstats.ini" global238
        global740 = read-ini.i32 local6 "log" "session"
        inc global740
        sprintf local7 "%d" global740
        write-ini.string local6 "log" "session" local7
        undim local7
        undim local6
    }
    if (local0 == 1) {
        if global744 {
            undim global744
        }
        dim-array.i16 global744 273
        global745 = 0
        global746 = 0
    }
    if global744 {
        if (local0 == 3) {
            if (global746 > 0 && global291 > global745) {
                global744[global746] = global744[global746] + global291 - global745
            }
            global745 = global291
            global746 = local1
        }
        if (local0 == 6) {
            if (global746 > 0 && global745 < 3) {
                global744[global746] = global744[global746] + 3 - global745
            }
            global745 = 0
        }
    }
}
'''

# 1. scripts
src_b = rd(SRC, 'baseball.scu')
s445 = block(src_b, 'script scr445@445')
s445 = sub(s445, 'version=BODLS3.2.2%c%c', f'version={VERSION}%c%c', 'scr445 version')
b = rd(T, 'baseball.scu').rstrip('\n') + '\n'
s315 = block(src_b, 'script scr315@315')
# BYB adds each kid's fielding position (index in the team's field array, -1 = none) as the last column
s315 = sub(s315, '    var local0 local1 local2 local3 local4 local5 local6 local7 local8\n', '    var local0 local1 local2 local3 local4 local5 local6 local7 local8 local9\n', 'scr315 var')
s315 = sub(s315, '''                local8 = 0
                if global744 {''', '''                local0 = -1
                local9 = global310[local4][4]
                if local9 {
                    for local8 = 0 to 8 + {
                        if (local9[local8] == local7) {
                            local0 = local8
                        }
                    }
                }
                local8 = 0
                if global744 {''', 'scr315 position')
s315 = sub(s315, '",%d,%d,%d,%d,%d%c%c" global314[local7][18] global314[local7][16] global314[local7][20] global314[local7][19] local8 13 10',
                 '",%d,%d,%d,%d,%d,%d%c%c" global314[local7][18] global314[local7][16] global314[local7][20] global314[local7][19] local8 local0 13 10', 'scr315 line')
s315 = sub(s315, 'B,S,OUTS,score', 'B,S,OUTS,POS,score', 'scr315 header')
b += '\n' + SLIM56 + '\n' + s315 + '\n' + s445 + '\n' + block(src_b, 'script scr446@446')
wr('baseball.scu', b)

# 2. batview hooks: game start (new game number, reset outs), pitcher change, half over, game over (stats file)
v = rd(T, 'batview.scu')
v = sub(v, '    global757 = 0\n    global427 = 0\n', '    global757 = 0\n    inc global741\n    start-script scr56 1 0 0 0 0 0\n    global427 = 0\n', 'lsc2222')
i = v.index('local-script lsc2212@2212 {\n'); j = v.index('\n}\n', i) + 3; g = v[i:j]
g = sub(g, '    var local0\n\n', '    var local0\n\n    start-script scr56 3 room8 room10 room48 room49 0\n', 'lsc2212')
v = v[:i] + g + v[j:]
i = v.index('local-script lsc2216@2216 {\n'); j = v.index('\n}\n', i) + 3; g = v[i:j]
g = sub(g, '    global290 = 0\n}\n', '    global290 = 0\n    start-script scr56 6 room8 0 0 0 0\n}\n', 'lsc2216')
v = v[:i] + g + v[j:]
v = sub(v, '    start-script lsc2481\n    current-room matchup\n', '    start-script scr315\n    start-script lsc2481\n    current-room matchup\n', 'lsc2215')
wr('batview.scu', v)

# 3. matchup: the button
m = rd(T, 'matchup.scu'); src_m = rd(SRC, 'matchup.scu')
c93, s93 = block(m, 'local-script lsc2093@2093'), block(src_m, 'local-script lsc2093@2093')
k = s93.index('        start-script scr446\n')
before = s93[:k]; anchor = '\n'.join(before.split('\n')[-3:])   # the two lines just before it in 3.2.2
m = sub(m, c93, sub(c93, anchor, anchor + '        start-script scr446\n', 'lsc2093'), 'lsc2093 block')
c94 = block(m, 'local-script lsc2094@2094'); s94 = block(src_m, 'local-script lsc2094@2094')
add94 = s94[s94.index('    if (local1 == 2 && global750'):s94.index('\n    }\n', s94.index('    if (local1 == 2 && global750')) + 7]
add94 = add94.replace('to the league sheet', 'to the league')
head94 = c94[:c94.index('\n\n') + 2]
m = sub(m, c94, head94 + add94 + c94[len(head94):], 'lsc2094')
ce = block(m, 'exit'); se = block(src_m, 'exit')
adde = se[se.index('    if global750 {'):se.index('    }\n', se.index('    if global750 {')) + 6]
heade = ce[:ce.index('\n', ce.index('{')) + 1]
lines = ce.split('\n')
# put it where 3.2.2 has it: after the same number of leading lines
nlead = se[:se.index('    if global750 {')].count('\n')
new_e = '\n'.join(lines[:nlead]) + '\n' + adde + '\n'.join(lines[nlead:])
m = sub(m, ce, new_e, 'exit')
wr('matchup.scu', m)

# 4. the button picture
mr = rd(T, 'miscresources.scu').rstrip('\n') + '\n'
mr += block(rd(SRC, 'miscresources.scu'), 'mult image2300@2300')
shutil.copytree(SRC / 'miscresources' / 'image2300', T / 'miscresources' / 'image2300', dirs_exist_ok=True)
wr('miscresources.scu', mr)

# 5. globals
p = rd(T, 'project.scu')
p = sub(p, 'var global759@759\n', 'var global759@759\n' + ''.join(f'var global{k}@{k}\n' for k in (740, 741, 744, 745, 746, 750, 751, 790, 791)), 'globals')
wr('project.scu', p)
print('statsonly ok')
