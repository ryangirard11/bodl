#!/usr/bin/env python3
"""Power-ups in the online save (BODLS 3.2.1): resuming a Prince Rupert game now brings back each team's power-ups.

  powerupsave.py <tree>     (needs olsave + resumefix in the tree; refuses a tree it is already in)

WHY. Each team's earned power-ups live in global413[team][0..4] ([0] = how many kinds it has, [1..4] = how many of
each kind, up to 9). The online save (batview lsc2480) never wrote them, and a new game clears them (lsc2483 runs
right after the reset), so a resumed game started with none.

FIX. The save gets a [powerups] section (v0..v4 visitor, h0..h4 home), written after the checksum like the kids'
stats, so a difference between the two computers can never stop a save from matching. Loading reads it back; saves
from before this build have no section and load with no power-ups, as before.
No new numbers.
"""
import pathlib, sys

def main(tree):
    tree = pathlib.Path(tree)
    f = tree / 'batview.scu'
    s = f.read_text(encoding='latin-1')
    if '[powerups]' in s: sys.exit('powerupsave: already in this tree')

    def sub(s, old, new, what):
        if s.count(old) != 1: sys.exit(f'powerupsave: {what}: anchor found {s.count(old)} times')
        return s.replace(old, new)

    # save: after the kids' sections, before [end]
    s = sub(s, '''    undim local6
    sprintf local1 "[end]%c%c" 13 10
''', '''    undim local6
    sprintf local1 "[powerups]%c%c" 13 10
    start-script lsc2482 local1
    undim local1
    if global413 {
        for local5 = 0 to 4 + {
            sprintf local1 "v%d=%d%c%c" local5 global413[global445][local5] 13 10
            start-script lsc2482 local1
            undim local1
            sprintf local1 "h%d=%d%c%c" local5 global413[global444][local5] 13 10
            start-script lsc2482 local1
            undim local1
        }
    }
    sprintf local1 "[end]%c%c" 13 10
''', 'save')

    # load: right after the score by inning
    s = sub(s, '''    if global316 {
        for local1 = 0 to 62 + {
            sprintf local8 "inn%d" local1
            global316[local1] = read-ini.i32 local0 "score" local8
            undim local8
        }
''', '''    if global316 {
        for local1 = 0 to 62 + {
            sprintf local8 "inn%d" local1
            global316[local1] = read-ini.i32 local0 "score" local8
            undim local8
        }
    }
    if global413 {
        for local1 = 0 to 4 + {
            sprintf local8 "v%d" local1
            global413[global445][local1] = read-ini.i32 local0 "powerups" local8
            undim local8
            sprintf local8 "h%d" local1
            global413[global444][local1] = read-ini.i32 local0 "powerups" local8
            undim local8
        }
''', 'load')
    f.write_text(s, encoding='latin-1', newline='')
    print('powerupsave ok')

if __name__ == '__main__':
    main(sys.argv[1])
