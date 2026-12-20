#!/usr/bin/env python3
"""Stats from the online save, for games that never finish (BODLS 3.2.4, 2026-12-11).

  savestats.py <tree>      (the BODLS source tree after runnercount/outsnamefix; refuses a tree it is already in)

WHY. Ryan: get a disconnected game's stats into the sheet. The online save (online_<opponent>_<n>.sav, written at
the start of every at-bat) already holds every kid's 23 game numbers (global314). What it lacked for a stats
report: pitcher outs (global744), kid names, this computer's coach name and the build. The reporter turns the
newest leftover save into an "unfinished" report (a finished game deletes its saves, so a save left over means the
game never reached the final out).

WHAT THIS CHANGES (all written after the checksum, so resume matching is unchanged and old saves still load):
  save (batview lsc2480):
    [players]  mycoach=<global543>   build=BODLS3.2.4      (outside the checksum like the rest of [players])
    [kidN]     outs=<global744[N]>   name=<scr229 name>    (global263 is kept and put back around scr229)
    [extra]    last=<global746> base=<global745>  (outs not yet credited = outs - base, to pitcher last)
               root=<global767>  the game's lineage: checksum+1 of checkpoint 1, carried through every resume, so
               the sheet can tell an unfinished report and the later finished (resumed) game are the same game.
  load (batview lsc2483): global744[kid] from outs=, global745/746 from [extra], global767 from root= (0 in old
    saves: then the next save sets it).
  new game (lsc2222): global767 = 0.  First checkpoint of a game (or first save after loading an old save) sets it.
  report file (scr445): root=<global767> line, so the finished report carries the same lineage.

Numbers: global767 (free in the main line; the franchise side build uses 767 for something else).
"""
import pathlib, re, sys

T = pathlib.Path(sys.argv[1])


def rd(n): return (T / n).read_text(encoding='latin-1')
def wr(n, s): (T / n).write_text(s, encoding='latin-1')


def sub(s, old, new, what, count=1):
    if s.count(old) != count:
        sys.exit('savestats: anchor "%s" found %d times (want %d)' % (what, s.count(old), count))
    return s.replace(old, new)


def block(s, head):
    i = s.index(head)
    j = s.index('\n}\n', i) + 3
    return i, j


CR = '%c%c" '
def W(fmt, *args, ind=4):
    p = ' ' * ind
    return (f'{p}sprintf local1 "{fmt}%c%c" {" ".join(args)} 13 10\n'.replace('  13', ' 13') +
            f'{p}start-script lsc2482 local1\n{p}undim local1\n')


def main():
    p = rd('project.scu')
    if 'var global767@767' in p:
        sys.exit('savestats: already applied')
    p = sub(p, 'var global766@766\n', 'var global766@766\nvar global767@767\n', 'global766 decl')
    wr('project.scu', p)

    b = rd('batview.scu')
    # new game
    b = sub(b, '    inc global741\n    global757 = 0\n', '    inc global741\n    global757 = 0\n    global767 = 0\n', 'lsc2222')

    # ---- save ----
    i, j = block(b, 'local-script lsc2480@2480 {')
    s = b[i:j]
    s = sub(s, '''    sprintf local1 "mehome=%d%c%c" (1 + (global444 == 0)) 13 10
    start-script lsc2482 local1
    undim local1
''', '''    sprintf local1 "mehome=%d%c%c" (1 + (global444 == 0)) 13 10
    start-script lsc2482 local1
    undim local1
    if global543 {
        sprintf local1 "mycoach=%s%c%c" global543 13 10
        start-script lsc2482 local1
        undim local1
    }
    sprintf local1 "build=BODLS3.2.4%c%c" 13 10
    start-script lsc2482 local1
    undim local1
''', 'save players')
    # lineage: set at the first checkpoint (or the first save after loading a save that had none)
    s = sub(s, '''        local2 = (local2 * 31 + global755[local3]) % 65521
    }
''', '''        local2 = (local2 * 31 + global755[local3]) % 65521
    }
    if (global757 == 1 || global767 == 0) {
        global767 = local2 + 1
    }
''', 'save checksum')
    s = sub(s, '''                    for local8 = 0 to 22 + {
                        sprintf local1 "s%d=%d%c%c" local8 global314[local4][local8] 13 10
                        start-script lsc2482 local1
                        undim local1
                    }
''', '''                    for local8 = 0 to 22 + {
                        sprintf local1 "s%d=%d%c%c" local8 global314[local4][local8] 13 10
                        start-script lsc2482 local1
                        undim local1
                    }
                    local8 = 0
                    if global744 {
                        local8 = global744[local4]
                    }
                    sprintf local1 "outs=%d%c%c" local8 13 10
                    start-script lsc2482 local1
                    undim local1
                    local8 = global263
                    global263 = 0
                    start-script scr229 local4
                    if global263 {
                        sprintf local1 "name=%s%c%c" global263 13 10
                        start-script lsc2482 local1
                        undim local1
                        undim global263
                    }
                    global263 = local8
''', 'save kid')
    s = sub(s, '''    sprintf local1 "[end]%c%c" 13 10
''', '''    sprintf local1 "[extra]%c%c" 13 10
    start-script lsc2482 local1
    undim local1
    sprintf local1 "last=%d%c%cbase=%d%c%croot=%d%c%c" global746 13 10 global745 13 10 global767 13 10
    start-script lsc2482 local1
    undim local1
    sprintf local1 "[end]%c%c" 13 10
''', 'save end')
    b = b[:i] + s + b[j:]

    # ---- load ----
    i, j = block(b, 'local-script lsc2483@2483 {')
    s = b[i:j]
    s = sub(s, '''                global261[local4][31] = read-ini.i32 local0 local9 "fatigue"
''', '''                global261[local4][31] = read-ini.i32 local0 local9 "fatigue"
                if global744 {
                    global744[local4] = read-ini.i32 local0 local9 "outs"
                }
''', 'load kid')
    s = sub(s, '''    undim local0
    for local1 = 0 to 2 + {
''', '''    if global744 {
        global746 = read-ini.i32 local0 "extra" "last"
        global745 = read-ini.i32 local0 "extra" "base"
    }
    global767 = read-ini.i32 local0 "extra" "root"
    undim local0
    for local1 = 0 to 2 + {
''', 'load end')
    b = b[:i] + s + b[j:]
    wr('batview.scu', b)

    # ---- report file ----
    a = rd('baseball.scu')
    i, j = block(a, 'script scr445@445 {')
    s = a[i:j]
    s = sub(s, '''    sprintf local1 "end=1%c%c" 13 10
''', '''    if global767 {
        sprintf local1 "root=%d%c%c" global767 13 10
        write-file.array.u8 local2 local1
        undim local1
    }
    sprintf local1 "end=1%c%c" 13 10
''', 'report end')
    a = a[:i] + s + a[j:]
    wr('baseball.scu', a)
    print('savestats: done')


if __name__ == '__main__':
    main()
