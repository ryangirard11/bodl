#!/usr/bin/env python3
"""BODLS 3.2.5 in-game replay player (2026-12-15), applied after replayrec.py + replayrec2.py.

  replayplay.py <extracted tree>     (refuses a tree it is already in)

HOW A REPLAY RUNS. scr453 <session> <game> <at-bat> [<last at-bat>] sets the game up like the online game it was
(this PC = the recording PC, the other PC "remote"), loads the checkpoint copy online_RPL<S>x<G>x<at-bat>_0.sav
through the normal online resume (global544 = "RPL<S>x<G>x<at-bat>", global758 = 3 -> file _0) and enters the
batting view. At the game's own first batter event scr56 starts the feeder scr452, which reads
replay_s<S>_g<G>.rpb (replayrec2.py) from that at-bat's batter marker and hands every recorded message to the game
as if it came over the network, on the recorded timing (counted from each batter marker; each marker waits for the
game's own next batter). The game itself redraws everything: pitches, swings, the ball, fielders, runners, score.
Recorded mouse events move a cursor sprite (the game's arrow, image 5; image 4 while the button was down).
A replay is always the overhead slave: the fielding PC's frames come from the recording.
While a replay runs (global777): nothing is sent, the recorder is off, no online saves, desync logs or stats are
written, and the sender of every message is the recorded one (global778).

NUMBERS: globals 775 (own pitch result handoff), 776 (event count), 777 (replay running), 778 (sender), 779 (batter
events seen), 780 (first at-bat), 781 (scratch text), 782 (cursor sprite), 783 (cursor room), 784 (pitch loop state
from lsc2212), 785 (session), 786 (game), 787 (last at-bat, 0 = to the end), 788 (replay over);
global scripts 452 (feeder), 453 (start a replay); index_MAXS 452 -> 454.
"""
import pathlib, struct, sys


def main(tree):
    tree = pathlib.Path(tree)
    rd = lambda f: (tree / f).read_text(encoding='latin-1')
    wr = lambda f, s: (tree / f).write_text(s, encoding='latin-1', newline='')

    def sub(s, old, new, what, count=1):
        if s.count(old) != count:
            sys.exit(f'replayplay: {what}: anchor found {s.count(old)} times:\n{old}')
        return s.replace(old, new)

    def block(s, head):
        if s.count(head) != 1:
            sys.exit(f'replayplay: {head!r} found {s.count(head)} times')
        i = s.index(head)
        return i, s.index('\n}\n', i) + 3

    def at_top(s, head, code, what):
        i, j = block(s, head)
        k = s.index('\n\n', i) + 2          # after the var line
        return s[:k] + code + s[k:]

    p = rd('project.scu')
    if 'global770@770' not in p:
        sys.exit('replayplay: apply replayrec.py and replayrec2.py first')
    if 'global775@775' in p:
        sys.exit('replayplay: already in this tree (global775 declared)')
    p = sub(p, 'var global774@774\n', 'var global774@774\n' + ''.join(f'var global{k}@{k}\n' for k in range(775, 789)),
            'globals')
    wr('project.scu', p)

    m = tree / 'index_MAXS.bin'
    d = bytearray(m.read_bytes())
    v = list(struct.unpack('<%dH' % (len(d) // 2), d))
    if v[10] != 452:
        sys.exit(f'replayplay: index_MAXS global script count is {v[10]}, expected 452')
    v[10] = 454
    m.write_bytes(struct.pack('<%dH' % len(v), *v))

    stop = '    if global777 {\n        stop-script 0\n    }\n'

    # ---- netstuff: no sends, recorded sender
    n = rd('netstuff.scu')
    # the "both PCs ready" handshake (msg 7): in a replay the other side always answers at once; the recorded
    # msg 7s are not fed (fed by time they landed on the wrong wait whenever the game ran behind the recording)
    n = at_top(n, 'script scr350@350 {\n', '    if global777 {\n        if (local2 == 7) {\n            inc global486\n        }\n        stop-script 0\n    }\n', 'scr350')
    n = at_top(n, 'script scr351@351 {\n', stop, 'scr351')
    # thumbs up/down yells (msg 38 -> scr345): the yell sound lists are set up in the lobby, which a replay skips
    n = sub(n, '''    } else {
        local3 = global567
    }
    if (not local2) {
''', '''    } else {
        local3 = global567
    }
    if (not local3) {
        stop-script 0
    }
    if (not local2) {
''', 'scr345 no yell lists')
    n = sub(n, '    local11 = kludge-call 2001 1508\n    if (global402 == local11) {\n',
            '    local11 = kludge-call 2001 1508\n    if global777 {\n        local11 = global778\n    }\n'
            '    if (global402 == local11) {\n', 'scr352 sender')
    n = sub(n, '    local3 = kludge-call 2001 1508\n    global540 = 10\n',
            '    local3 = kludge-call 2001 1508\n    if global777 {\n        local3 = global778\n    }\n'
            '    global540 = 10\n', 'scr353 sender')
    wr('netstuff.scu', n)

    # ---- baseball: recorder off, desync log off, start hook, the two scripts
    b = rd('baseball.scu')
    b = at_top(b, 'script scr448@448 {\n', stop, 'recorder off')
    b = sub(b, '    while global399 {\n        if (global21 == 3 || global21 == 4) {\n',
            '    while (global399 && not global777) {\n        if (global21 == 3 || global21 == 4) {\n', 'mouse off')
    b = at_top(b, 'script scr56@56 {\n', '''    if global777 {
        if (local0 == 2) {
            inc global779
            if (global779 == 1) {
                start-script scr452
            }
        }
        stop-script 0
    }
''', 'scr56')
    b = at_top(b, 'script scr315@315 {\n', stop, 'stats off')
    b2 = rd('helogo.scu')
    b2 = at_top(b2, 'script scr20@20 {\n', '    if (global777 && local0 == 27) {\n        global788 = 2\n        stop-script 0\n    }\n', 'Esc quits')
    wr('helogo.scu', b2)
    b = b.rstrip('\n') + '\n\n' + FEEDER + '\n' + START
    wr('baseball.scu', b)

    # ---- batview
    v_ = rd('batview.scu')
    v_ = at_top(v_, 'local-script lsc2480@2480 {\n', stop, 'no online saves')
    v_ = at_top(v_, 'local-script lsc2060@2060 {\n', '    if (global777 && not room31) {\n        room31 = 1\n    }\n',
                'lsc2060')
    v_ = sub(v_, '''    if (local11 == 0) {
        local11 = 55
    }
''', '''    if (local11 == 0) {
        local11 = 55
    }
    if (global777 && not local12) {
        local12 = 55
    }
''', 'lsc2072')
    v_ = at_top(v_, 'local-script lsc2049@2049 {\n', '''    if (global777 && (in local0 [7606 7607])) {
        break-until global775
        local0 = global775[1]
        local1 = global775[2]
        local2 = global775[3]
        local3 = global775[4]
        local4 = global775[5]
        local5 = global775[6]
        local6 = global775[7]
        local7 = global775[8]
        local8 = global775[9]
        undim global775
        global775 = 0
    }
''', 'lsc2049')
    v_ = at_top(v_, 'local-script lsc2101@2101 {\n', '''    if global777 {
        break-until global775
        if (global775[1] == 7607) {
            room1 = 3
            start-script lsc2084
        }
        start-script lsc2049 7606
        stop-script 0
    }
''', 'lsc2101')
    i, j = block(v_, 'local-script lsc2212@2212 {\n')
    t = v_[i:j]
    t = sub(t, '        break-until (room50 >= 2)\n', '        global784 = 1\n        break-until (room50 >= 2)\n        global784 = 2\n',
            'lsc2212 state')
    v_ = v_[:i] + t + v_[j:]
    wr('batview.scu', v_)

    # ---- overhead: always the slave
    o = rd('overhed.scu')
    o = sub(o, '    if (global443 != 3) {\n        if global304 {\n            if global416 {\n',
            '    if (global443 != 3 && not global777) {\n        if global304 {\n            if global416 {\n', 'lsc2153 guard')
    o = sub(o, '''            print-debug.string "I am already slave!"
        }
    }
''', '''            print-debug.string "I am already slave!"
        }
        if (global777 && global400 == global402) {
            global400 = global401
            global401 = global402
        }
        if (global777 && not global287) {
            dim-array-2d.i32 global287 100 2
        }
    }
''', 'overhead slave')
    # scr305 sets up the fielders and runners the first time it runs in a play. When this PC fielded, the overhead
    # opens without waiting for the first frame, so in a replay that setup ran on an empty frame (invisible runners,
    # players in old spots). Wait for the first frame of the play.
    # lsc2154: the fielding PC runs the fielder AI itself (lsc2149 per fielder + throw/catch scripts) and the master
    # echoes those positions back in its frames. In a replay that AI rolls new random numbers, so it fought the
    # recorded frames (fielders jumping between two spots). In a replay only the frames move the fielders.
    o = sub(o, '''    if (global443 != 3) {
        start-script.rec lsc2149 40''', '''    if (global443 != 3 && not global777) {
        start-script.rec lsc2149 40''', 'lsc2154 fielder AI')
    o = sub(o, '''    if (global443 != 3) {
        if global304 {
            start-script lsc2120
            start-script lsc2123
            start-script lsc2122
            start-script lsc2118
            if room11 {
                if (global443 == 1) {
                    start-script lsc2164
                }
                start-script lsc2119
            }
        }
    }''', '''    if (global443 != 3) {
        if global304 {
            if (not global777) {
                start-script lsc2120
                start-script lsc2123
                start-script lsc2122
                start-script lsc2118
            }
            if room11 {
                if (global443 == 1 && not global777) {
                    start-script lsc2164
                }
                if (not global777) {
                    start-script lsc2119
                }
            }
        }
    }''', 'lsc2154 fielder scripts')
    o = sub(o, '''    if (global403[0][0] == 999) {
        stop-script 0
    }
    local1 = global403[2][4]''', '''    if (global777 && not global504) {
        stop-script 0
    }
    if (global403[0][0] == 999) {
        stop-script 0
    }
    local1 = global403[2][4]''', 'scr305 first frame')
    wr('overhed.scu', o)

    # ---- time out: the strategy screen waits for a click on its done button (lsc2089 192), and clicks are off in a
    # replay. Leave it by itself after 3 seconds (the "both ready" handshake is answered locally, see scr350).
    st = rd('strategy.scu')
    st = sub(st, '''local-script lsc2089@2089 {
    var local0
''', '''local-script lsc2089@2089 {
    var local0 local1 local2 local3
''', 'lsc2089 locals')
    st = sub(st, '''        192 {
            if global470 {''', '''        192 {
            if global777 {
                sleep-for 180
                ; subs made in this time out were only sent as our own lineup array, which the recording does not
                ; keep: take our lineup from the next at-bat's checkpoint save (scr433 slot 0, with lineups)
                local1 = global780 + global779
                local3 = 0
                while (local3 < 4) {
                    if global544 {
                        undim global544
                    }
                    global544 = 0
                    sprintf global544 "RPL%dx%dx%d" global785 global786 (local1 + local3)
                    local2 = 0
                    sprintf local2 "%sonline_%s_0.sav" global238 global544
                    if (read-ini.i32 local2 "end" "ok" == 1) {
                        start-script scr433 0 1
                        local3 = 4
                    }
                    undim local2
                    inc local3
                }
            }
            if global470 {''', 'strategy done wait')
    st = sub(st, '''    if (script-running scr33) {
        cursor-off
        global524 = 320
        global525 = 240
    }
}

exit {''', '''    if (script-running scr33) {
        cursor-off
        global524 = 320
        global525 = 240
    }
    if (global777 && global309 != -1) {
        global784 = 0
        start-script lsc2089 192
    }
}

exit {''', 'strategy auto done')
    wr('strategy.scu', st)
    print('replayplay applied to', tree)


FEEDER = r'''script scr452@452 {
    var local0 local1 local2 local3 local4 local5 local6 local7 local8 local9 local10 local11 local12 local13 local14 local15 local16 local17

    ; BODLS replay feeder (see replayplay.py). Started by scr56 at the replay's first batter event.
    local0 = 0
    sprintf local0 "%sreplay_s%d_g%d.rpb" global238 global785 global786
    local1 = open-file local0 FOR-READ
    undim local0
    local0 = 0
    if (local1 < 0) {
        jump Lfd
    }
    ; skip to the batter marker of the first at-bat
    local15 = 0
    do {
        local5 = read-file.i32 local1
        local6 = read-file.i32 local1
        local7 = read-file.i32 local1
        local8 = read-file.i32 local1
        if (local6 <= 0 || local8 < 0) {
            jump Lfe
        }
        local9 = 0
        if (local8 > 0) {
            local9 = read-file.i32 local1
            local13 = 1
            while (local13 < local8) {
                local14 = read-file.i32 local1
                inc local13
            }
        }
        inc local15
        if (local15 >= 400) {
            local15 = 0
            break-here
        }
    } until (local6 == 5 && local9 == global780)
    local0 = 1
    local3 = get-timer 1
    local16 = local5
    global776 = 0
    do {
        local5 = read-file.i32 local1
        local6 = read-file.i32 local1
        local7 = read-file.i32 local1
        local8 = read-file.i32 local1
        if (local6 <= 0 || local8 < 0) {
            jump Lfe
        }
        local12 = 0
        local9 = 0
        if (local6 == 2) {
            local10 = read-file.i32 local1
            local11 = read-file.i32 local1
            dim-array-2d.i16 local12 local10 local11
            for local13 = 0 to local10 + {
                for local14 = 0 to local11 + {
                    local9 = read-file.i32 local1
                    local12[local13][local14] = local9
                }
            }
        } else if (local6 == 1 || local6 == 3 || local6 == 4) {
            dim-array.i32 local12 9
            for local13 = 0 to 9 + {
                local9 = read-file.i32 local1
                local12[local13] = local9
            }
        } else {
            dim-array.i32 local12 (local8 - 1)
            for local13 = 1 to local8 + {
                local9 = read-file.i32 local1
                local12[local13 - 1] = local9
            }
        }
        if (local6 == 5) {
            if (global787 && local12[0] > global787) {
                undim local12
                local12 = 0
                jump Lfe
            }
        }
        ; wait only while this event is not yet due: when the game runs behind, events that are already due go
        ; out in the same frame (a forced wait per event fell behind at 30+ events a second during plays)
        while (get-timer 1 - local3 < local5 - local16 && global788 != 2) {
            global540 = 10
            break-here
        }
        local17 = 0
        if (global788 == 2) {
            undim local12
            local12 = 0
            jump Lfe
        }
        if (local6 == 1 || local6 == 3) {
            if (local12[0] == 30) {
                while (script-running 2208) {
                    global540 = 10
                    break-here
                    local17 = 1
                }
                ; a pitch (pick 7801, ready 7613, throw 8120) only works while the game waits for it (lsc2212:
                ; global784 = 1). The game can run behind the recording, so hold these until it is ready.
                ; (our own throw follows the batter's ok, 7614, which already moved the game on to 784 = 2)
                if (in local12[1] [7801 7613 8120]) {
                    local11 = 0
                    while (global784 != 1 && not (local12[1] == 8120 && global784 == 2) && local11 < 600) {
                        global540 = 10
                        break-here
                        inc local11
                        local17 = 1
                    }
                }
            }
            ; after a hold, move the clock so the events after this one keep their recorded spacing (else the
            ; swing and the pitch result land right after a held throw and the ball flight is never seen)
            if local17 {
                local3 = get-timer 1 - (local5 - local16)
            }
        }
        global778 = local7
        if (local6 == 2) {
            start-script scr353 local12
            local12 = 0
        } else if (local6 == 5) {
            undim local12
            local12 = 0
            inc local0
            local11 = 0
            while (global779 < local0 && local11 < 1800 && global788 != 2) {
                global540 = 10
                break-here
                inc local11
            }
            local3 = get-timer 1
            local16 = local5
        } else if (local6 == 4) {
            global775 = local12
            local12 = 0
        } else if (local6 == 1 && local12[0] == 7) {
            undim local12
            local12 = 0
        } else if (local6 == 1 || local6 == 3) {
            local17 = call-script scr352 local12[0] local12[1] local12[2] local12[3] local12[4] local12[5] local12[6] local12[7] local12[8] local12[9] (local6 == 3)
            if (local12[0] == 30 && local12[1] == 8120) {
                ; the throw: wait for the game to take it, then mark "not waiting" until its next pitch
                local11 = 0
                while (global784 == 1 && local11 < 120) {
                    global540 = 10
                    break-here
                    inc local11
                }
                global784 = 0
            }
            undim local12
            local12 = 0
        } else if (local6 == 7) {
            if (global782 && global783 != global21) {
                ; the screen changed: free the old pointer (it stayed drawn on the new screen)
                sprite.init global782
                sprite.at -500 -500
                start-script scr31 global782
                global782 = 0
            }
            if (local12[5] == global21) {
                if (not global782) {
                    global782 = call-script scr30
                    global783 = global21
                    if global782 {
                        sprite.init global782
                        sprite.new
                        sprite.image image5
                        sprite.state 0
                        sprite.animation-type 0
                        sprite.order 30000
                        sprite.update-type 2
                    }
                }
                if global782 {
                    sprite.init global782
                    if local12[4] {
                        sprite.image image4
                    } else {
                        sprite.image image5
                    }
                    sprite.at local12[0] local12[1]
                }
            }
            undim local12
            local12 = 0
        } else {
            undim local12
            local12 = 0
        }
        inc global776
    } until 0
    Lfe:
    close-file local1
    Lfd:
    if (global788 != 2) {
        do {
            global540 = 10
            break-here
        } until (get-timer 1 - local3 >= 6000 || global788 == 2)
    }
    ; replay over (end of the recording, the last at-bat asked for, or Esc): back to the main menu
    if global782 {
        start-script scr31 global782
        global782 = 0
    }
    global788 = 1
    global777 = 0
    global399 = 0
    global402 = 0
    global400 = 0
    global401 = 0
    current-room baseball
}
'''

START = r'''script scr453@453 {
    var local0 local1 local2 local3 local4 local5 local6 local7 local8 local9 local10 local11 local12

    ; BODLS: start a replay. local0 session, local1 game, local2 first at-bat, local3 last at-bat (0 = to the end)
    global785 = local0
    global786 = local1
    global780 = local2
    global787 = local3
    global788 = 0
    global779 = 0
    global776 = 0
    global775 = 0
    global782 = 0
    global784 = 0
    if global544 {
        undim global544
    }
    global544 = 0
    sprintf global544 "RPL%dx%dx%d" local0 local1 local2
    local4 = 0
    sprintf local4 "%sonline_%s_0.sav" global238 global544
    local5 = read-ini.i32 local4 "players" "host"
    local6 = read-ini.i32 local4 "players" "mehome"
    local7 = read-ini.i32 local4 "end" "ok"
    global390 = read-ini.i32 local4 "game" "field"
    undim local4
    local4 = 0
    if (local7 != 1) {
        global788 = 1
        stop-script 0
    }
    global399 = 1
    if local5 {
        global402 = 1
    } else {
        global402 = 2
    }
    ; the save's host flag doesn't say which network id the recording PC had: take it from the first batter marker
    ; (type 5; its sender is the recording PC)
    local8 = 0
    sprintf local8 "%sreplay_s%d_g%d.rpb" global238 local0 local1
    local9 = open-file local8 FOR-READ
    undim local8
    local8 = 0
    if (local9 >= 0) {
        local12 = 0
        do {
            local10 = read-file.i32 local9
            local10 = read-file.i32 local9
            local11 = read-file.i32 local9
            local8 = read-file.i32 local9
            if (local10 <= 0 || local8 < 0 || local8 > 100000) {
                local12 = 1
            } else if (local10 == 5) {
                if (local11 == 1 || local11 == 2) {
                    global402 = local11
                }
                local12 = 1
            } else {
                while (local8 > 0) {
                    local10 = read-file.i32 local9
                    dec local8
                }
            }
        } until local12
        close-file local9
    }
    global400 = global402
    global401 = 3 - global402
    global686 = 1
    global426 = 1
    global435 = 1
    if (local6 == 2) {
        global444 = 0
        global445 = 1
    } else {
        global444 = 1
        global445 = 0
    }
    global309 = -1
    global310[0][0] = 1
    global310[1][0] = 3
    start-script scr40
    start-script scr209
    global310[0][4] = global264
    global310[0][5] = global321
    global310[1][4] = global265
    global310[1][5] = global322
    global758 = 3
    global778 = global401
    global777 = 1
    ; stop the main-menu music (as the matchup screen does before a game)
    start-script scr4 0
    current-room batview
}
'''

if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
