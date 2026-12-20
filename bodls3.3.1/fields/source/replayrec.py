#!/usr/bin/env python3
"""BODLS 3.2.5 replay recorder (step 1 of the "one-play replay proof", 2026-12-15).

  replayrec.py <extracted tree>     (refuses a tree it is already in)

WHY. Ryan wants a video-style replay. Online, the two computers don't share random numbers: they stay in step by
sending each other results and clicks. So a replay has to be built from every message that crossed the network in
both directions, in order, with timing, plus the game state at the start of each at-bat. The desync log only keeps a
message number + 4 numbers and skips messages 12/13/21, which is not enough. This records everything, online only.

FILE  <save folder>/replay_s<session>_g<game>_h<half>.rec  (same session/game numbers as desync_*.log; h99 = before
the first pitch). Lines (ms = get-timer 1, n = line number in this game):
  S n ms mode sub msg a1..a9          message this computer sent            (scr350: mode 10/20/30/40, sub 1/2)
  R n ms from msg a1..a9              message received from the other computer (scr352)
  AS n ms mode ystart yend xstart xend / AR n ms from ystart yend xstart xend
     followed by one line per row "  v v v ..."  = array messages sent (scr351) / received (scr353)
  E n ms type a1 a2 a3 a4 | half outs balls strikes runsV runsH | me auth other bat home
     type = scr56 kinds: 1 game start, 2 batter up, 3 pitch, 4 hit, 5 play end, 6 half over
  CHECKPOINT n ms  followed by the whole online save text written at that at-bat (lsc2480, Prince Rupert games)
Lines collect in memory (global768, 40000 bytes, write position global769) and are written at each at-bat start,
play end, half end, checkpoint, game end and disconnect, so the file is not reopened for every message.

NUMBERS: globals 768-769 (free in the main line; the franchise branch uses them, so don't stack this on franchise),
global scripts 448 (recorder) and 449 (buffer + file writer); index_MAXS global script count 448 -> 450.
"""
import pathlib, struct, sys


def main(tree):
    tree = pathlib.Path(tree)
    rd = lambda f: (tree / f).read_text(encoding='latin-1')
    wr = lambda f, s: (tree / f).write_text(s, encoding='latin-1', newline='')

    def sub(s, old, new, what, count=1):
        if s.count(old) != count:
            sys.exit(f'replayrec: {what}: anchor found {s.count(old)} times:\n{old}')
        return s.replace(old, new)

    def block(s, head):
        if s.count(head) != 1:
            sys.exit(f'replayrec: {head!r} found {s.count(head)} times')
        i = s.index(head)
        return i, s.index('\n}\n', i) + 3

    p = rd('project.scu')
    if 'global768@768' in p:
        sys.exit('replayrec: already in this tree (global768 declared)')
    p = sub(p, 'var global767@767\n', 'var global767@767\nvar global768@768\nvar global769@769\n', 'globals')
    wr('project.scu', p)

    m = tree / 'index_MAXS.bin'
    d = bytearray(m.read_bytes())
    v = list(struct.unpack('<%dH' % (len(d) // 2), d))
    if v[10] != 448:
        sys.exit(f'replayrec: index_MAXS global script count is {v[10]}, expected 448')
    v[10] = 450
    m.write_bytes(struct.pack('<%dH' % len(v), *v))

    # ---- netstuff: hooks in send/receive (msg + array)
    n = rd('netstuff.scu')
    i, j = block(n, 'script scr350@350 {\n')
    s = n[i:j]
    s = sub(s, '    if (not (in local2 [12 13 21])) {\n        start-script scr56 7 local2 local3 local4 local5 local6\n    }\n',
            '    if (not (in local2 [12 13 21])) {\n        start-script scr56 7 local2 local3 local4 local5 local6\n    }\n'
            '    if (global399 && local2 != 12 && local2 != 13) {\n'
            '        start-script scr448 1 local0 local1 local2 local3 local4 local5 local6 local7 local8 local9 local10 local11\n'
            '    }\n', 'scr350 hook')
    n = n[:i] + s + n[j:]

    i, j = block(n, 'script scr351@351 {\n')
    s = n[i:j]
    s = sub(s, '    if (local0 >= 30) {\n        local3 = 14\n',
            '    if global399 {\n        start-script scr448 3 local0 local2\n    }\n'
            '    if (local0 >= 30) {\n        local3 = 14\n', 'scr351 hook')
    n = n[:i] + s + n[j:]

    i, j = block(n, 'script scr352@352 {\n')
    s = n[i:j]
    s = sub(s, '    if (not local10) {\n        if (not (in local0 [12 13 21])) {\n',
            '    if (global399 && not local10 && local0 != 12 && local0 != 13) {\n'
            '        start-script scr448 2 local11 local0 local1 local2 local3 local4 local5 local6 local7 local8 local9\n'
            '    }\n'
            '    if (not local10) {\n        if (not (in local0 [12 13 21])) {\n', 'scr352 hook')
    s = sub(s, '        42 {\n            if (not (script-running scr372)) {\n',
            '        42 {\n            start-script scr449 0 42\n            if (not (script-running scr372)) {\n', 'msg 42 flush')
    n = n[:i] + s + n[j:]

    i, j = block(n, 'script scr353@353 {\n')
    s = n[i:j]
    s = sub(s, '    global540 = 10\n    if global507 {\n',
            '    global540 = 10\n    if global399 {\n        start-script scr448 4 local3 local0\n    }\n    if global507 {\n', 'scr353 hook')
    n = n[:i] + s + n[j:]
    wr('netstuff.scu', n)

    # ---- baseball: event hook in scr56 + the two new scripts
    b = rd('baseball.scu')
    i, j = block(b, 'script scr56@56 {\n')
    s = b[i:j]
    s = sub(s, '    inc global743\n',
            '    inc global743\n'
            '    if (global399 && local0 >= 1 && local0 <= 6) {\n'
            '        start-script scr448 5 local0 local1 local2 local3 local4\n'
            '    }\n', 'scr56 hook')
    b = b[:i] + s + b[j:]
    b = b.rstrip('\n') + '\n\n' + RECORDER + '\n' + WRITER
    wr('baseball.scu', b)

    # ---- batview: checkpoint copy (lsc2480) and game-end flush (lsc2215)
    v_ = rd('batview.scu')
    i, j = block(v_, 'local-script lsc2480@2480 {\n')
    s = v_[i:j]
    s = sub(s, '        if (local0 >= 0) {\n            write-file.array.u8 local0 local1\n            close-file local0\n        }\n',
            '        if (local0 >= 0) {\n            write-file.array.u8 local0 local1\n            close-file local0\n        }\n'
            '        start-script scr448 7 local1\n', 'lsc2480 checkpoint')
    v_ = v_[:i] + s + v_[j:]
    i, j = block(v_, 'local-script lsc2215@2215 {\n')
    s = v_[i:j]
    s = sub(s, '    start-script lsc2481\n', '    start-script scr449 0 6\n    start-script lsc2481\n', 'lsc2215 flush')
    v_ = v_[:i] + s + v_[j:]
    wr('batview.scu', v_)
    print('replayrec applied to', tree)


RECORDER = r'''script scr448@448 {
    var local0 local1 local2 local3 local4 local5 local6 local7 local8 local9 local10 local11 local12 local13 local14 local15 local16 local17 local18

    ; BODLS replay recorder: one line per network message / game event (see replayrec.py)
    local14 = get-timer 1
    if (not global768) {
        start-script scr449 0 0
    }
    if (local0 == 1) {
        sprintf local15 "S %d %d %d %d %d %d %d %d %d %d %d %d %d %d%c%c" global743 local14 local1 local2 local3 local4 local5 local6 local7 local8 local9 local10 local11 local12 13 10
        start-script scr449 local15 0
        undim local15
        stop-script 0
    }
    if (local0 == 2) {
        sprintf local15 "R %d %d %d %d %d %d %d %d %d %d %d %d %d%c%c" global743 local14 local1 local2 local3 local4 local5 local6 local7 local8 local9 local10 local11 13 10
        start-script scr449 local15 0
        undim local15
        stop-script 0
    }
    if (local0 == 3 || local0 == 4) {
        if (not local2) {
            stop-script 0
        }
        local3 = array-get-y-start local2
        local4 = array-get-y-end local2
        local5 = array-get-x-start local2
        local6 = array-get-x-end local2
        if (local0 == 3) {
            sprintf local15 "AS %d %d %d %d %d %d %d%c%c" global743 local14 local1 local3 local4 local5 local6 13 10
        } else {
            sprintf local15 "AR %d %d %d %d %d %d %d%c%c" global743 local14 local1 local3 local4 local5 local6 13 10
        }
        start-script scr449 local15 0
        undim local15
        if (local4 - local3 > 40 || local6 - local5 > 200) {
            stop-script 0
        }
        for local7 = local3 to local4 + {
            for local8 = local5 to local6 + {
                local9 = local2[local7][local8]
                sprintf local15 " %d" local9
                start-script scr449 local15 0
                undim local15
            }
            sprintf local15 "%c%c" 13 10
            start-script scr449 local15 0
            undim local15
        }
        stop-script 0
    }
    if (local0 == 5) {
        sprintf local15 "E %d %d %d %d %d %d %d | %d %d %d %d" global743 local14 local1 local2 local3 local4 local5 global309 global291 global289 global290
        start-script scr449 local15 0
        undim local15
        local16 = 0
        local17 = 0
        if global310 {
            local16 = global310[global445][7]
            local17 = global310[global444][7]
        }
        sprintf local15 " %d %d | %d %d %d %d %d%c%c" local16 local17 global402 global400 global401 global294 global444 13 10
        start-script scr449 local15 0
        undim local15
        if (in local1 [2 5 6]) {
            start-script scr449 0 local1
        }
        stop-script 0
    }
    if (local0 == 7) {
        if (not local1) {
            stop-script 0
        }
        sprintf local15 "CHECKPOINT %d %d%c%c" global743 local14 13 10
        start-script scr449 local15 0
        undim local15
        start-script scr449 local1 8
    }
}
'''

WRITER = r'''script scr449@449 {
    var local0 local1 local2 local3 local4 local5 local6

    ; BODLS replay recorder buffer: local0 = text to add (0 = none), local1 = why to write the buffer out
    ; (0 = only when nearly full, 8 = write local0 straight to the file after the buffer)
    ; a buffer that was freed (and maybe its number reused by a smaller list) reads as x-end 0 or small: start a new one
    if (global768 && array-get-x-end global768 < 39000) {
        global768 = 0
    }
    if (not global768) {
        dim-array.u8 global768 40000
        global769 = 0
    }
    if (local0 && local1 != 8) {
        local2 = 0
        local4 = array-get-length local0
        do {
            local3 = local0[local2]
            if (local3 && global769 < 39990) {
                global768[global769] = local3
                inc global769
            }
            inc local2
        } until (local3 == 0 || local2 >= local4)
    }
    if (global769 > 36000 || local1) {
        local6 = 99
        if global742 {
            local6 = global309
        }
        sprintf local5 "%sreplay_s%d_g%d_h%d.rec" global238 global740 global741 local6
        local4 = open-file local5 FOR-APPEND
        undim local5
        if (local4 >= 0) {
            if (global769 > 0) {
                ; local2 still holds a count from above: zero it, or dim-array frees the array with that number
                local2 = 0
                dim-array.u8 local2 (global769 - 1)
                array-assign-slice local2 global768 0 0 0 (global769 - 1) 0 0 0 (global769 - 1)
                write-file.array.u8 local4 local2
                undim local2
                local2 = 0
            }
            if (local1 == 8 && local0) {
                write-file.array.u8 local4 local0
            }
            close-file local4
        }
        global769 = 0
    }
}
'''

if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
