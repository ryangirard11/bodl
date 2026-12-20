#!/usr/bin/env python3
"""BODLS 3.3.1 one-file replays (2026-12-20), applied after replayrec2.py, replayplay.py, replayui.py, replaybats.py.

  replayonefile.py <extracted tree>     (refuses a tree it is already in)

Ryan: "put this all into one file that labels the name of the player, and the player you were playing".
  * Each game is now ONE file in the save folder: replay_<my name>_vs_<opponent>_s<session>_g<game>.rpb
    (ScummVM puts its usual "baseball2001-7-" in front). The names are the online names (global543 me,
    global544 opponent), the same ones the online saves already use in their file names.
  * The at-bat checkpoint saves go INSIDE that file as event type 10: [ms 10 sender n] at-bat bytes <save bytes,
    zero padded to 4> with n = 2 + words. No more online_RPL*.sav copies.
  * The old .rec text log is no longer written (scr449 still buffers, never opens a file).
  * replay_index.ini stays (the game can't list a folder): it is the Replays menu's list. Each game's entry gets
    f = the file name (no path) and me = my name.
  * Playing: scr453 finds the game's file from the index (f), else the old name replay_s<s>_g<g>.rpb, into global781.
    scr461 (call-script, at-bat) pulls that at-bat's save out into online_RPLtmp_0.sav and sets global544 = RPLtmp;
    with no type 10 for it (games recorded before this) it falls back to the old online_RPL<s>x<g>x<ab>_0.sav.
    The temp save is deleted when the replay ends.
  * Keep-newest-10 also deletes the f file.

NUMBERS: global781 (replay file path while a replay plays; was declared, unused), scripts 460 (file name), 461
(checkpoint out of the file); index_MAXS scripts 460 -> 462.
"""
import pathlib, struct, sys

NAME = r'''script scr460@460 {
    var local0 local1

    ; BODLS replay file name for the game being recorded (replayonefile.py). local0 = 1: with the save path.
    ; Returns a new string; the caller undims it.
    local1 = 0
    if (global543 && global544) {
        if local0 {
            sprintf local1 "%sreplay_%s_vs_%s_s%d_g%d.rpb" global238 global543 global544 global740 global741
        } else {
            sprintf local1 "replay_%s_vs_%s_s%d_g%d.rpb" global543 global544 global740 global741
        }
    } else if local0 {
        sprintf local1 "%sreplay_s%d_g%d.rpb" global238 global740 global741
    } else {
        sprintf local1 "replay_s%d_g%d.rpb" global740 global741
    }
    return local1
}
'''

EXTRACT = r'''script scr461@461 {
    var local0 local1 local2 local3 local4 local5 local6 local7 local8 local9 local10 local11

    ; BODLS replay (replayonefile.py): put at-bat local0's checkpoint save from the replay file (global781) into
    ; online_RPLtmp_0.sav and point global544 at it. Old recordings: global544 = RPL<s>x<g>x<ab> (separate file).
    ; Returns 1 when the save came out of the replay file. No break-here: this runs through call-script.
    if global544 {
        undim global544
    }
    global544 = 0
    local9 = 0
    local1 = -1
    local10 = 0
    if global781 {
        ; the file size: reads past the end give junk, not 0
        local10 = file-size global781
        local1 = open-file global781 FOR-READ
    }
    local11 = 0
    if (local1 >= 0) {
        local8 = 0
        do {
          if (local11 + 16 > local10) {
            local8 = 1
          } else {
            local2 = read-file.i32 local1
            local3 = read-file.i32 local1
            local4 = read-file.i32 local1
            local5 = read-file.i32 local1
            if (local3 <= 0 || local5 < 0 || local5 > 1000000) {
                local8 = 1
            } else if (local3 == 10 && local5 >= 2) {
                local6 = read-file.i32 local1
                local7 = read-file.i32 local1
                if (local6 == local0 && local7 > 0) {
                    local2 = read-file.array.u8 local1 (local7 - 1)
                    assign-string global544 "RPLtmp"
                    local3 = 0
                    sprintf local3 "%sonline_RPLtmp_0.sav" global238
                    local4 = open-file local3 FOR-WRITE
                    undim local3
                    local3 = 0
                    if (local4 >= 0) {
                        write-file.array.u8 local4 local2
                        close-file local4
                        local9 = 1
                    }
                    undim local2
                    local2 = 0
                    local8 = 1
                } else if (local5 > 2) {
                    local2 = read-file.array.u8 local1 ((local5 - 2) * 4 - 1)
                    undim local2
                    local2 = 0
                }
            } else if (local5 > 0) {
                local2 = read-file.array.u8 local1 (local5 * 4 - 1)
                undim local2
                local2 = 0
            }
            local11 = local11 + 16 + 4 * local5
          }
        } until local8
        close-file local1
    }
    if (not local9) {
        if global544 {
            undim global544
        }
        global544 = 0
        sprintf global544 "RPL%dx%dx%d" global785 global786 local0
    }
    return local9
}
'''

CKPT_OLD = '''        if global772 {
            sprintf local15 "%sonline_RPL%dx%dx%d_0.sav" global238 global740 global741 global772
            local16 = open-file local15 FOR-WRITE
            undim local15
            if (local16 >= 0) {
                write-file.array.u8 local16 local1
                close-file local16
                start-script scr450 8 global402 0 global772 global757
'''
CKPT_NEW = '''        if global772 {
            ; the checkpoint save goes into the game's one replay file as event 10 (replayonefile.py): write out
            ; the event buffer first so the file stays in time order
            start-script scr450 -1
            local15 = call-script scr460 1
            local16 = open-file local15 FOR-APPEND
            undim local15
            local15 = 0
            if (local16 >= 0) {
                local13 = (array-get-x-end local1 - array-get-x-start local1 + 1) * (array-get-y-end local1 - array-get-y-start local1 + 1)
                local14 = (local13 + 3) / 4
                write-file.i32 local16 (get-timer 1)
                write-file.i32 local16 10
                write-file.i32 local16 global402
                write-file.i32 local16 (local14 + 2)
                write-file.i32 local16 global772
                write-file.i32 local16 local13
                write-file.array.u8 local16 local1
                local14 = local14 * 4 - local13
                if (local14 > 0) {
                    local15 = 0
                    dim-array.u8 local15 (local14 - 1)
                    write-file.array.u8 local16 local15
                    undim local15
                    local15 = 0
                }
                close-file local16
                start-script scr450 8 global402 0 global772 global757
'''

IDX_OLD = '''                    write-ini.string local15 local18 "opp" global544
'''
IDX_NEW = '''                    write-ini.string local15 local18 "opp" global544
                    local19 = call-script scr460 0
                    write-ini.string local15 local18 "f" local19
                    undim local19
                    local19 = 0
                    if global543 {
                        write-ini.string local15 local18 "me" global543
                    }
'''

PRUNE_OLD = '''                        local14 = read-ini.i32 local15 local18 "n"
                        undim local18
                        local18 = 0
                        if (local16 || local19) {
'''
PRUNE_NEW = '''                        local14 = read-ini.i32 local15 local18 "n"
                        ; one-file replays: the file name is in the index (f)
                        local13 = read-ini.string local15 local18 "f"
                        if local13 {
                            if local13[0] {
                                local14 = 0
                                sprintf local14 "%s%s" global238 local13
                                delete-file local14
                                undim local14
                                local14 = 0
                            }
                        }
                        if local13 {
                            undim local13
                        }
                        local13 = 0
                        undim local18
                        local18 = 0
                        if (local16 || local19) {
'''

FIND = '''    ; the game's replay file (replayonefile.py): its name is in the index (f); older games use replay_s<s>_g<g>.rpb
    if global781 {
        undim global781
    }
    global781 = 0
    local4 = 0
    sprintf local4 "%sreplay_index.ini" global238
    local5 = read-ini.i32 local4 "list" "n"
    local6 = local5 - 12
    while (local5 > 0 && local5 > local6 && not global781) {
        local7 = 0
        sprintf local7 "g%d" local5
        if (read-ini.i32 local4 local7 "s" == local0 && read-ini.i32 local4 local7 "g" == local1) {
            local8 = read-ini.string local4 local7 "f"
            if local8 {
                if local8[0] {
                    sprintf global781 "%s%s" global238 local8
                }
            }
            if local8 {
                undim local8
            }
            local8 = 0
        }
        undim local7
        local7 = 0
        dec local5
    }
    undim local4
    local4 = 0
    if (not global781) {
        sprintf global781 "%sreplay_s%d_g%d.rpb" global238 local0 local1
    }
    local4 = call-script scr461 local2
'''


def main(tree):
    tree = pathlib.Path(tree)
    rd = lambda f: (tree / f).read_text(encoding='latin-1')
    wr = lambda f, s: (tree / f).write_text(s, encoding='latin-1', newline='')

    def sub(s, old, new, what, count=1):
        if s.count(old) != count:
            sys.exit(f'replayonefile: {what}: anchor found {s.count(old)} times:\n{old}')
        return s.replace(old, new)

    b = rd('baseball.scu')
    if 'global792@792' not in rd('project.scu'):
        sys.exit('replayonefile: apply replayui.py first')
    if 'script scr460@460' in b:
        sys.exit('replayonefile: already in this tree (scr460)')

    m = tree / 'index_MAXS.bin'
    d = bytearray(m.read_bytes())
    v = list(struct.unpack('<%dH' % (len(d) // 2), d))
    if v[10] != 460:
        sys.exit(f'replayonefile: index_MAXS scripts {v[10]}, expected 460')
    v[10] = 462
    if m.is_symlink():
        m.unlink()
    m.write_bytes(struct.pack('<%dH' % len(v), *v))

    # recorder: no more .rec text file
    b = sub(b, '''        sprintf local5 "%sreplay_s%d_g%d_h%d.rec" global238 global740 global741 local6
        local4 = open-file local5 FOR-APPEND
''', '''        sprintf local5 "%sreplay_s%d_g%d_h%d.rec" global238 global740 global741 local6
        ; one-file replays: the .rec text log is not written any more (replayonefile.py)
        local4 = -1
''', '.rec off')
    # recorder: event file named after the players
    b = sub(b, '''            sprintf local20 "%sreplay_s%d_g%d.rpb" global238 global740 global741
            local14 = open-file local20 FOR-APPEND
''', '''            local20 = call-script scr460 1
            local14 = open-file local20 FOR-APPEND
''', 'rpb name')
    b = sub(b, CKPT_OLD, CKPT_NEW, 'checkpoint into the file')
    b = sub(b, IDX_OLD, IDX_NEW, 'index f')
    b = sub(b, PRUNE_OLD, PRUNE_NEW, 'prune f')

    # player: feeder reads global781, skips type 10 in one read
    b = sub(b, '''    local0 = 0
    sprintf local0 "%sreplay_s%d_g%d.rpb" global238 global785 global786
    local1 = open-file local0 FOR-READ
    undim local0
    local0 = 0
''', '''    local0 = 0
    ; stop at the file's end by its size (reads past the end give junk, not 0)
    local19 = file-size global781
    local18 = 0
    local1 = open-file global781 FOR-READ
''', 'feeder file')
    b = sub(b, '''script scr452@452 {
    var local0 local1 local2 local3 local4 local5 local6 local7 local8 local9 local10 local11 local12 local13 local14 local15 local16 local17
''', '''script scr452@452 {
    var local0 local1 local2 local3 local4 local5 local6 local7 local8 local9 local10 local11 local12 local13 local14 local15 local16 local17 local18 local19
''', 'feeder vars')
    b = sub(b, '''    do {
        local5 = read-file.i32 local1
        local6 = read-file.i32 local1
        local7 = read-file.i32 local1
        local8 = read-file.i32 local1
        if (local6 <= 0 || local8 < 0) {
            jump Lfe
        }
''', '''    do {
        if (local18 + 16 > local19) {
            jump Lfe
        }
        local5 = read-file.i32 local1
        local6 = read-file.i32 local1
        local7 = read-file.i32 local1
        local8 = read-file.i32 local1
        if (local6 <= 0 || local8 < 0) {
            jump Lfe
        }
        local18 = local18 + 16 + 4 * local8
''', 'feeder end by size', 2)
    b = sub(b, '''        } else {
            dim-array.i32 local12 (local8 - 1)
            for local13 = 1 to local8 + {
''', '''        } else if (local6 == 10) {
            ; a checkpoint save (replayonefile.py): skip it in one read
            local12 = read-file.array.u8 local1 (local8 * 4 - 1)
        } else {
            dim-array.i32 local12 (local8 - 1)
            for local13 = 1 to local8 + {
''', 'feeder skip 10')
    b = sub(b, '''    ; replay over (end of the recording, the last at-bat asked for, or Esc): back to the main menu
''', '''    ; replay over (end of the recording, the last at-bat asked for, or Esc): back to the main menu
    local0 = 0
    sprintf local0 "%sonline_RPLtmp_0.sav" global238
    delete-file local0
    undim local0
    local0 = 0
''', 'feeder temp save')

    # player: start
    b = sub(b, '''    if global544 {
        undim global544
    }
    global544 = 0
    sprintf global544 "RPL%dx%dx%d" local0 local1 local2
    local4 = 0
    sprintf local4 "%sonline_%s_0.sav" global238 global544
''', FIND + '''    local4 = 0
    sprintf local4 "%sonline_%s_0.sav" global238 global544
''', 'start find')
    b = sub(b, '''    local8 = 0
    sprintf local8 "%sreplay_s%d_g%d.rpb" global238 local0 local1
    local9 = open-file local8 FOR-READ
    undim local8
    local8 = 0
''', '''    local8 = 0
    local9 = open-file global781 FOR-READ
''', 'start sender')

    # Replays panel: a shared game (added by the stats reporter, index key you=<recording coach>) shows that coach's
    # name where your own games say "You"
    i = b.index('script scr455@455 {\n')
    j = b.index('\n}\n', i) + 3
    t = b[i:j]
    t = sub(t, 'local12 local13 local14\n', 'local12 local13 local14 local15\n', 'panel vars')
    t = sub(t, '    global794 = read-ini.string local0 local2 "opp"\n', """    global794 = read-ini.string local0 local2 "opp"
    local15 = read-ini.string local0 local2 "you"
    if local15 {
        if (not local15[0]) {
            undim local15
            local15 = 0
        }
    }
    if (not local15) {
        assign-string local15 "You"
    }
""", 'panel you')
    t = sub(t, 'sprintf local7 "Newest game:  vs %s" global794', 'sprintf local7 "Newest game:  %s vs %s" local15 global794', 'panel newest')
    t = sub(t, 'sprintf local7 "%d games ago:  vs %s" (local8 - 1) global794', 'sprintf local7 "%d games ago:  %s vs %s" (local8 - 1) local15 global794', 'panel ago')
    t = t.replace(' - You %d  %s %d - %s" (local12 / 2 + 1) local13 (local14 / 100) global794', ' - %s %d  %s %d - %s" (local12 / 2 + 1) local13 local15 (local14 / 100) global794')
    if t.count('local13 local15 (local14 / 100)') != 2:
        sys.exit('replayonefile: panel rows')
    t = sub(t, '    for local9 = 0 to 2 + {\n', '    undim local15\n    local15 = 0\n    for local9 = 0 to 2 + {\n', 'panel you free')
    b = b[:i] + t + b[j:]
    b = b.rstrip('\n') + '\n\n' + NAME + '\n' + EXTRACT
    wr('baseball.scu', b)

    # time out: the next at-bat's save comes out of the file too
    st = rd('strategy.scu')
    st = sub(st, '''                    if global544 {
                        undim global544
                    }
                    global544 = 0
                    sprintf global544 "RPL%dx%dx%d" global785 global786 (local1 + local3)
                    local2 = 0
''', '''                    local2 = call-script scr461 (local1 + local3)
                    local2 = 0
''', 'time out save')
    wr('strategy.scu', st)
    print('replayonefile applied to', tree)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
