#!/usr/bin/env python3
"""BODLS 3.2.5 replays: show the bat you picked and your stance locator (Ryan, 2026-12-16), after replayui.py.

  replaybats.py <extracted tree>     (refuses a tree it is already in)

The bat menu (POWER, LINE DRIVE, ...) and the pitch menu are local to the batting / pitching PC: picking one runs
batview lsc2203 and sends nothing, so v2 recordings didn't have it. Now:
  * the recorder writes type 9 events (sender = this PC): menu sprite, value, kind (1 bat menu, 0 pitch menu),
    every time lsc2203 runs in an online game
  * the replay player runs lsc2203 again for a bat pick (sets global387 + the menu highlight, as in the game) and
    only moves the highlight for a pitch pick (lsc2203 with local3 = 77: no pitch is started; the pitch itself
    comes from the recorded messages)
  * stance locator (sprite 13, 3 positions in the box): moving it sends 7802 with an echo, so replays already set
    global447 and the batter, but only the PC that moved it redraws sprite 13. In a replay, the recording PC's own
    7802 now redraws sprite 13 as well.
  * clicks and keys (except Esc) are ignored during a replay (helogo scr22), so a click can't start a real pitch
    or swing that stalls the replay.
No new globals or scripts. Older recordings play as before (no type 9 events in them).
"""
import pathlib, sys


def main(tree):
    tree = pathlib.Path(tree)
    rd = lambda f: (tree / f).read_text(encoding='latin-1')
    wr = lambda f, s: (tree / f).write_text(s, encoding='latin-1', newline='')

    def sub(s, old, new, what, count=1):
        if s.count(old) != count:
            sys.exit(f'replaybats: {what}: anchor found {s.count(old)} times:\n{old}')
        return s.replace(old, new)

    b = rd('baseball.scu')
    if 'script scr459@459' not in b:
        sys.exit('replaybats: apply replayrec.py, replayrec2.py, replayplay.py and replayui.py first')
    if '(local6 == 9)' in b:
        sys.exit('replaybats: already in this tree')
    b = sub(b, '''    if (local0 == 8) {
        local13 = 2
    }
''', '''    if (local0 == 8) {
        local13 = 2
    }
    if (local0 == 9) {
        local13 = 3
    }
''', 'scr450 count')
    b = sub(b, '''        } else if (local6 == 7) {''', '''        } else if (local6 == 9) {
            if (global21 == 4) {
                if local12[2] {
                    start-script 2203 local12[0] local12[1] 1
                } else {
                    start-script 2203 local12[0] local12[1] 0 77
                }
            }
            undim local12
            local12 = 0
        } else if (local6 == 7) {''', 'feeder type 9')
    wr('baseball.scu', b)

    h = rd('helogo.scu')
    h = sub(h, '''script scr22@22 {
    var local0 local1 local2 local3 local4

''', '''script scr22@22 {
    var local0 local1 local2 local3 local4

    if global777 {
        if (local0 != 4 || local1 != 27) {
            stop-script 0
        }
    }
''', 'scr22 input off')
    wr('helogo.scu', h)

    v = rd('batview.scu')
    i = v.index('local-script lsc2203@2203 {\n')
    k = v.index('\n\n', i) + 2
    v = v[:k] + '''    if (global777 && local3 == 77) {
        sprite.init room22
        sprite.state 0
        sprite.init local0
        sprite.state 1
        room22 = local0
        stop-script 0
    }
    if (global399 && not global777) {
        start-script scr450 9 global402 0 local0 local1 local2
    }
''' + v[k:]
    # older recordings have no menu picks: light the thrown pitch in the pitch menu when our own throw (8120,
    # local2 = pitch type) is replayed
    v = sub(v, '''        8120 {
            room50 = 2
''', '''        8120 {
            room50 = 2
            if (global777 && global778 == global402) {
                for local7 = 0 to room21 + {
                    if (global319[1 - global294][local7 + 1] / 10 == local2) {
                        sprite.init room22
                        sprite.state 0
                        sprite.init (1 + local7)
                        sprite.state 1
                        room22 = 1 + local7
                    }
                }
            }
''', '8120 pitch highlight')
    # batview's own click/key handlers (they bypass helogo scr22) and its keyboard/joystick poll: off in a replay
    for name in ('lsc2053@2053', 'lsc2082@2082', 'lsc2204@2204'):
        i = v.index('local-script %s {\n' % name)
        k = v.index('\n\n', i) + 2
        v = v[:k] + '    if (global777 && local1 != 27) {\n        stop-script 0\n    }\n' + v[k:]
    i = v.index('local-script lsc2165@2165 {\n')
    k = v.index('\n\n', i) + 2
    v = v[:k] + '    if global777 {\n        stop-script 0\n    }\n' + v[k:]
    v = sub(v, '''        7802 {
            global447 = local2
''', '''        7802 {
            global447 = local2
            if (global777 && room17) {
                sprite.init 13
                sprite.state (global447 - 1 + 3 * (room0 == 2))
            }
''', 'stance sprite')
    # the pitch/swing aim circle (lsc2070 draws image438 at room46/47 from the live mouse): Ryan asked to leave it
    # out of replays (2026-12-19)
    v = sub(v, '''        if (room25 && room17 && object-get-class 95 [32]) {
            if (global19 == 0 && global518 == 1) {''', '''        if (room25 && room17 && object-get-class 95 [32] && not global777) {
            if (global19 == 0 && global518 == 1) {''', 'aim circle off')
    wr('batview.scu', v)
    print('replaybats applied to', tree)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
