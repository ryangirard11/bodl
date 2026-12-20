#!/usr/bin/env python3
"""Freeze logging (BODLS 3.2.1): WAIT lines in the desync log at every point where the end of a play waits.

  freezelog.py <tree>     (refuses a tree it is already in)

WHY. Online freezes (2026-11-29 and 2026-11-30) happen at the end of a play: one computer finishes the play and the
other never does, so both time out and disconnect. The desync log shows messages and runner clicks, but not which
"wait until" step a computer is stuck in. This adds a WAIT line before and after each of them.

Each line:  #N WAIT step S phase P | ended E dead-play D auth A other O me M got25 G got95 F syncs Y busy B ready R x X
  phase 0 = started waiting, 1 = done waiting. The last WAIT line with phase 0 and no phase 1 after it is where a
  computer froze.
  step 1  play script started (overhed lsc2109)          x = 1 if this computer runs the fielders (authority)
  step 2  authority: waiting for the play to be dead (global301)
  step 3  authority: waiting for fielders/runners to settle (global323, lsc2074, global349)   x = lsc2074 running
  step 4  waiting for the play itself to finish (lsc2113)
  step 5  authority: sent "play over" (msg 25)
  step 6  waiting for "play over" from the other computer (msg 25 -> global503)
  step 7  other computer: waiting for the fatigue list (array 95 -> global698)
  step 8  waiting until nothing is busy (global323)
  step 9  waiting for the other computer's "ready" (msg 7/98 -> global486)
  step 10 hit: waiting for the other computer's play state before entering the field (global504)
Numbers: uses the existing desync logger (global script 56) with a new kind 9. No new globals, scripts or messages.
"""
import pathlib, sys

def main(tree):
    tree = pathlib.Path(tree)
    rd = lambda f: (tree / f).read_text(encoding='latin-1')
    wr = lambda f, s: (tree / f).write_text(s, encoding='latin-1', newline='')

    def sub(s, old, new, what, count=1):
        if s.count(old) != count: sys.exit(f'freezelog: {what}: anchor found {s.count(old)} times:\n{old}')
        return s.replace(old, new)

    def block(s, head):
        if s.count(head) != 1: sys.exit(f'freezelog: {head!r} found {s.count(head)} times')
        i = s.index(head)
        return i, s.index('\n}\n', i) + 3

    W = lambda ind, step, ph, x='0': f'{" " * ind}start-script scr56 9 {step} {ph} {x} 0 0\n'

    # ---- logger: kind 9 = WAIT line (baseball.scu scr56)
    b = rd('baseball.scu')
    if ' WAIT step ' in b: sys.exit('freezelog: already in this tree')
    i, j = block(b, 'script scr56@56 {\n')
    s = b[i:j]
    s = sub(s, '    if (local0 >= 7) {\n        if (local0 == 7) {\n',
            '    if (local0 == 9) {\n'
            '        sprintf local8 "#%d WAIT step %d phase %d | ended %d dead-play %d auth %d other %d me %d" global743 local1 local2 global318 global301 global400 global401 global402\n'
            '        write-file.array.u8 local7 local8\n'
            '        undim local8\n'
            '        sprintf local8 " got25 %d got95 %d syncs %d busy %d ready %d x %d%c%c" global503 global698 global486 global323 global349 local3 13 10\n'
            '        write-file.array.u8 local7 local8\n'
            '        undim local8\n'
            '        close-file local7\n'
            '        stop-script 0\n'
            '    }\n'
            '    if (local0 >= 7) {\n        if (local0 == 7) {\n', 'scr56 kind 9')
    b = b[:i] + s + b[j:]
    wr('baseball.scu', b)

    # ---- overhed: scr302 (hit -> field) and lsc2109 (the play / end of play)
    o = rd('overhed.scu')
    i, j = block(o, 'script scr302@302 {\n')
    s = o[i:j]
    s = sub(s, '        break-until global504\n', W(8, 10, 0) + '        break-until global504\n' + W(8, 10, 1), 'global504')
    o = o[:i] + s + o[j:]

    i, j = block(o, 'local-script lsc2109@2109 {\n')
    s = o[i:j]
    s = sub(s, '    if (in global318 [3 1 2 9 4 5 6 7]) {\n',
            W(4, 1, 0, '(global402 == global400)') + '    if (in global318 [3 1 2 9 4 5 6 7]) {\n', 'start')
    s = sub(s, '        break-until global301\n        break-until (not global323 && not (script-running lsc2074) && global349)\n',
            W(8, 2, 0) + '        break-until global301\n' + W(8, 2, 1) +
            W(8, 3, 0, '(script-running lsc2074)') +
            '        break-until (not global323 && not (script-running lsc2074) && global349)\n' +
            W(8, 3, 1, '(script-running lsc2074)'), 'dead-play waits')
    old = '            start-script lsc2113\n            break-until (not (script-running lsc2113))\n'
    s = sub(s, old, W(12, 4, 0) + old + W(12, 4, 1), 'lsc2113 online')
    old = '        start-script.rec scr350 30 1 25\n        global503 = 1\n'
    s = sub(s, old, old + W(8, 5, 0), 'send 25')
    s = sub(s, '    if global399 {\n        global486 = 0\n',
            '    if global399 {\n        global486 = 0\n' + W(8, 6, 0, '(global402 == global401)'), '503 wait start')
    s = sub(s, '        global503 = 0\n        start-script lsc2071\n',
            W(8, 6, 1) + '        global503 = 0\n        start-script lsc2071\n', '503 wait end')
    s = sub(s, '            break-until global698\n',
            W(12, 7, 0) + '            break-until global698\n' + W(12, 7, 1), '698 wait')
    s = sub(s, '    break-until (not global323)\n    if (global415 == 1) {\n',
            W(4, 8, 0) + '    break-until (not global323)\n' + W(4, 8, 1) + '    if (global415 == 1) {\n', '323 wait')
    old = '        do {\n            break-here\n        } until global486\n        dec global486\n'
    s = sub(s, old, W(8, 9, 0) + old + W(8, 9, 1), '98 wait')
    o = o[:i] + s + o[j:]
    wr('overhed.scu', o)
    print('freezelog ok')

if __name__ == '__main__':
    main(sys.argv[1])
