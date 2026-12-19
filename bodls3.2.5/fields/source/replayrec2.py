#!/usr/bin/env python3
"""BODLS 3.2.5 replay recorder v2 (2026-12-15), applied on top of replayrec.py.

  replayrec2.py <extracted tree>     (needs replayrec.py applied first; refuses a tree it is already in)

WHY. The text .rec file needs a converter on a PC before the game can replay it. v2 also writes what the in-game
replay player reads directly, plus Ryan's ask (2026-12-15): "include the players mouse clicks and positions".

NEW FILES (save folder, online games only)
  replay_s<S>_g<G>.rpb   one per game, little-endian int32 records:  ms type sender n v1..vn
     ms = get-timer 1 (absolute; the player counts from the batter marker)
     type 1  message as received from the other PC: msg a1..a9 (n 10). Also this PC's own sends of msg 14 (run
             scored), 25 (play over), 29 (hit distance) with sender = other PC: a replay is always the overhead
             slave, so it gets the overhead master's messages as received.
     type 3  message this PC sent with a local echo (scr350 mode 20/40), replayed as that echo (n 10)
     type 4  this PC's own pitch result, msg 30 7606/7607 sent without echo (n 10)
     type 2  array: rows-1 cols-1 then the values row by row (n 2 + rows*cols); received arrays (scr353) and the
             arrays this PC streamed as overhead master (21x5 frames, 264-wide fatigue list, runner arrays >= 8000)
             with sender = other PC (3 - me: the PCs are 1 and 2; global401 flips with authority). Arrays over 4000 values: [rows-1, cols-1, 0...] is not written, skipped.
     type 5  batter marker (sender = this PC): at-bat number, half, outs, balls, strikes, runs this PC, runs other
             PC, batter kid, other PC, checkpoint number this at-bat's save will get (0 = not a Prince Rupert game) (n 10)
     type 6  play event from scr56 (kind 3 pitch, 4 hit, 5 play end, 6 half over): kind a1..a4 (n 5)
     type 7  this PC's mouse: virtual x, virtual y, screen x, screen y, left button, room (n 6). Written when the
             mouse moved and 100 ms passed, or at once when the button changes
     type 8  checkpoint copy written: at-bat number, checkpoint number (n 2)
  online_RPL<S>x<G>x<atbat>_0.sav   copy of the online save written at that at-bat (Prince Rupert games), so the
     normal resume loader can start a replay there with global544 = "RPL<S>x<G>x<atbat>" and global758 = 0.

NUMBERS: globals 770 (binary buffer, u8 60000), 771 (write position), 772 (at-bat number in this game),
773-774 (last mouse sample time / packed x+y*1000), 789 (last button); global scripts 450 (binary event writer),
451 (mouse sampler). index_MAXS global script count 450 -> 452.
"""
import pathlib, struct, sys


def main(tree):
    tree = pathlib.Path(tree)
    rd = lambda f: (tree / f).read_text(encoding='latin-1')
    wr = lambda f, s: (tree / f).write_text(s, encoding='latin-1', newline='')

    def sub(s, old, new, what, count=1):
        if s.count(old) != count:
            sys.exit(f'replayrec2: {what}: anchor found {s.count(old)} times:\n{old}')
        return s.replace(old, new)

    def block(s, head):
        if s.count(head) != 1:
            sys.exit(f'replayrec2: {head!r} found {s.count(head)} times')
        i = s.index(head)
        return i, s.index('\n}\n', i) + 3

    p = rd('project.scu')
    if 'global768@768' not in p:
        sys.exit('replayrec2: apply replayrec.py first')
    if 'global770@770' in p:
        sys.exit('replayrec2: already in this tree (global770 declared)')
    p = sub(p, 'var global769@769\n', 'var global769@769\nvar global770@770\nvar global771@771\nvar global772@772\n'
            'var global773@773\nvar global774@774\nvar global789@789\n', 'globals')
    if 'var global15@15\n' not in p:   # screen mouse x/y (engine vars, not declared in the game's own code)
        p = sub(p, 'var global14@14\n', 'var global14@14\nvar global15@15\nvar global16@16\n', 'mouse vars')
    wr('project.scu', p)

    m = tree / 'index_MAXS.bin'
    d = bytearray(m.read_bytes())
    v = list(struct.unpack('<%dH' % (len(d) // 2), d))
    if v[10] != 450:
        sys.exit(f'replayrec2: index_MAXS global script count is {v[10]}, expected 450')
    v[10] = 452
    m.write_bytes(struct.pack('<%dH' % len(v), *v))

    b = rd('baseball.scu')
    i, j = block(b, 'script scr448@448 {\n')
    s = b[i:j]
    # a decompiled tree lists only the locals v1 uses (unused ones as _): declare all that v2 + replayui use
    k = s.index('\n') + 1
    if not s[k:].startswith('    var '):
        sys.exit('replayrec2: scr448 has no var line')
    e = s.index('\n', k) + 1
    s = s[:k] + '    var ' + ' '.join(f'local{n}' for n in range(20)) + '\n' + s[e:]
    # S: classify this PC's sends
    s = sub(s, '''        sprintf local15 "S %d %d %d %d %d %d %d %d %d %d %d %d %d %d%c%c" global743 local14 local1 local2 local3 local4 local5 local6 local7 local8 local9 local10 local11 local12 13 10
        start-script scr449 local15 0
        undim local15
''', '''        sprintf local15 "S %d %d %d %d %d %d %d %d %d %d %d %d %d %d%c%c" global743 local14 local1 local2 local3 local4 local5 local6 local7 local8 local9 local10 local11 local12 13 10
        start-script scr449 local15 0
        undim local15
        if (local1 == 20 || local1 == 40) {
            start-script scr450 3 global402 0 local3 local4 local5 local6 local7 local8 local9 local10 local11 local12
        } else {
            if (local3 == 30 && (in local4 [7606 7607])) {
                start-script scr450 4 global402 0 local3 local4 local5 local6 local7 local8 local9 local10 local11 local12
            }
            if (in local3 [14 25 29]) {
                start-script scr450 1 (3 - global402) 0 local3 local4 local5 local6 local7 local8 local9 local10 local11 local12
            }
        }
''', 'S binary')
    s = sub(s, '''        sprintf local15 "R %d %d %d %d %d %d %d %d %d %d %d %d %d%c%c" global743 local14 local1 local2 local3 local4 local5 local6 local7 local8 local9 local10 local11 13 10
        start-script scr449 local15 0
        undim local15
''', '''        sprintf local15 "R %d %d %d %d %d %d %d %d %d %d %d %d %d%c%c" global743 local14 local1 local2 local3 local4 local5 local6 local7 local8 local9 local10 local11 13 10
        start-script scr449 local15 0
        undim local15
        start-script scr450 1 local1 0 local2 local3 local4 local5 local6 local7 local8 local9 local10 local11
''', 'R binary')
    # arrays: received always; sent only the overhead master's streams
    s = sub(s, '''        start-script scr449 local15 0
        undim local15
        if (local4 - local3 > 40 || local6 - local5 > 200) {
''', '''        start-script scr449 local15 0
        undim local15
        if (local0 == 4) {
            start-script scr450 2 local1 local2
        } else {
            if ((local4 == 21 && local6 == 5) || local6 == 263) {
                start-script scr450 2 (3 - global402) local2
            } else {
                if (local4 - local3 <= 40 && local6 - local5 <= 200) {
                    if (local2[local3][local5] >= 8000) {
                        start-script scr450 2 (3 - global402) local2
                    }
                }
            }
        }
        if (local4 - local3 > 40 || local6 - local5 > 300) {
''', 'array binary')
    # events: batter marker, play events, mouse sampler
    s = sub(s, '''        if (in local1 [2 5 6]) {
            start-script scr449 0 local1
        }
        stop-script 0
''', '''        if (local1 == 1) {
            global772 = 0
        }
        if (local1 == 2) {
            inc global772
            local18 = 0
            if (global757 && global686 == 1) {
                local18 = global757 + 1
            }
            start-script scr450 5 global402 0 global772 global309 global291 global289 global290 local16 local17 global292 (3 - global402) local18
        }
        if (local1 >= 3) {
            start-script scr450 6 global402 0 local1 local2 local3 local4 local5
        }
        if (not (script-running scr451)) {
            start-script scr451
        }
        if (in local1 [2 5 6]) {
            start-script scr449 0 local1
        }
        stop-script 0
''', 'event binary')
    # checkpoint copy for the replay player
    s = sub(s, '''        sprintf local15 "CHECKPOINT %d %d%c%c" global743 local14 13 10
        start-script scr449 local15 0
        undim local15
        start-script scr449 local1 8
''', '''        sprintf local15 "CHECKPOINT %d %d%c%c" global743 local14 13 10
        start-script scr449 local15 0
        undim local15
        start-script scr449 local1 8
        if global772 {
            sprintf local15 "%sonline_RPL%dx%dx%d_0.sav" global238 global740 global741 global772
            local16 = open-file local15 FOR-WRITE
            undim local15
            if (local16 >= 0) {
                write-file.array.u8 local16 local1
                close-file local16
                start-script scr450 8 global402 0 global772 global757
            }
        }
''', 'checkpoint copy')
    b = b[:i] + s + b[j:]

    # writer flush also flushes the binary buffer
    i, j = block(b, 'script scr449@449 {\n')
    s = b[i:j]
    s = sub(s, '''            close-file local4
        }
        global769 = 0
''', '''            close-file local4
        }
        global769 = 0
        start-script scr450 -1
''', 'scr449 flush')
    b = b[:i] + s + b[j:]
    b = b.rstrip('\n') + '\n\n' + BINWRITER + '\n' + MOUSE
    wr('baseball.scu', b)

    # disconnect flush (msg 42) and game end go through scr449 already (replayrec.py)
    print('replayrec2 applied to', tree)


BINWRITER = r'''script scr450@450 {
    var local0 local1 local2 local3 local4 local5 local6 local7 local8 local9 local10 local11 local12 local13 local14 local15 local16 local17 local18 local19 local20 local21 local22

    ; BODLS replay binary events (see replayrec2.py). local0 = type (-1 = write the buffer to the file),
    ; local1 = sender, local2 = array (type 2), local3..local12 = values (types 1 3 4: all 10; others: as many as used)
    if (global770 && array-get-x-end global770 < 59000) {
        global770 = 0
    }
    if (not global770) {
        dim-array.u8 global770 60000
        global771 = 0
    }
    local13 = 10
    if (local0 == 6) {
        local13 = 5
    }
    if (local0 == 7) {
        local13 = 6
    }
    if (local0 == 8) {
        local13 = 2
    }
    local16 = 0
    local17 = 0
    if (local0 == 2) {
        if (not local2) {
            stop-script 0
        }
        if (array-get-y-start local2 || array-get-x-start local2) {
            stop-script 0
        }
        local16 = array-get-y-end local2
        local17 = array-get-x-end local2
        local13 = 2 + (local16 + 1) * (local17 + 1)
        if (local13 > 4000) {
            stop-script 0
        }
    }
    if (local0 == -1 || global771 + 4 * (local13 + 4) > 59990) {
        if (global771 > 0) {
            sprintf local20 "%sreplay_s%d_g%d.rpb" global238 global740 global741
            local14 = open-file local20 FOR-APPEND
            undim local20
            if (local14 >= 0) {
                ; zero before dim: dim-array on a variable holding a number frees the array with that number
                local15 = 0
                dim-array.u8 local15 (global771 - 1)
                array-assign-slice local15 global770 0 0 0 (global771 - 1) 0 0 0 (global771 - 1)
                write-file.array.u8 local14 local15
                undim local15
                local15 = 0
                close-file local14
            }
        }
        global771 = 0
        if (local0 == -1) {
            stop-script 0
        }
    }
    ; header + values as int32 little-endian, negatives in two's complement
    local18 = 0
    local14 = get-timer 1
    for local15 = 0 to (local13 + 3) + {
        if (local15 == 0) {
            local19 = local14
        }
        if (local15 == 1) {
            local19 = local0
        }
        if (local15 == 2) {
            local19 = local1
        }
        if (local15 == 3) {
            local19 = local13
        }
        if (local15 >= 4) {
            local20 = local15 - 4
            if (local0 == 2) {
                if (local20 == 0) {
                    local19 = local16
                } else {
                    if (local20 == 1) {
                        local19 = local17
                    } else {
                        local21 = (local20 - 2) / (local17 + 1)
                        local22 = (local20 - 2) % (local17 + 1)
                        local19 = local2[local21][local22]
                    }
                }
            } else {
                case local20 {
                    0 {
                        local19 = local3
                    }
                    1 {
                        local19 = local4
                    }
                    2 {
                        local19 = local5
                    }
                    3 {
                        local19 = local6
                    }
                    4 {
                        local19 = local7
                    }
                    5 {
                        local19 = local8
                    }
                    6 {
                        local19 = local9
                    }
                    7 {
                        local19 = local10
                    }
                    8 {
                        local19 = local11
                    }
                    else {
                        local19 = local12
                    }
                }
            }
        }
        local21 = 0
        if (local19 < 0) {
            local19 = local19 + 2147483647 + 1
            local21 = 128
        }
        global770[global771] = local19 % 256
        local19 = local19 / 256
        global770[global771 + 1] = local19 % 256
        local19 = local19 / 256
        global770[global771 + 2] = local19 % 256
        local19 = local19 / 256
        global770[global771 + 3] = local19 + local21
        global771 = global771 + 4
    }
}
'''

MOUSE = r'''script scr451@451 {
    var local0 local1 local2 local3

    ; BODLS replay: this PC's mouse while an online game runs (type 7 events, see replayrec2.py)
    global773 = 0
    global774 = -1
    global789 = -1
    while global399 {
        if (global21 == 3 || global21 == 4) {
            local0 = get-timer 1
            local1 = global13 + global14 * 1000
            local2 = global17
            if (local2 != global789 || (local1 != global774 && local0 - global773 >= 100)) {
                global773 = local0
                global774 = local1
                global789 = local2
                start-script scr450 7 global402 0 global13 global14 global15 global16 global17 global21
            }
        }
        break-here
    }
}
'''

if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
