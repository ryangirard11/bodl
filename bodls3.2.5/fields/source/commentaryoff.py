#!/usr/bin/env python3
"""Commentary off online (BODLS 3.2.1): announcer play-by-play and commentary never play in online games.

  commentaryoff.py <tree>     (refuses a tree it is already in)

WHY. Whether the announcer talks depends on global345 (CommentaryOff). Each computer sets it from its own ScummVM
setting and from the coach's saved options, so it differs between computers and between games. On top of that the
announcer's lines are sent over the network (message 1 runs scr144 on the other computer), so one player's setting
could make the other player hear play-by-play. Result: sometimes on, sometimes off.

FIX. The three announcer entry points also stop when the game is online (global399): scr144 (all play-by-play,
including lines sent from the other computer), matchup lsc2078 (commentary), batview's "Time out" line. The saved
setting isn't changed, so offline games still follow it. No new numbers.
"""
import pathlib, sys

def main(tree):
    tree = pathlib.Path(tree)
    rd = lambda f: (tree / f).read_text(encoding='latin-1')
    wr = lambda f, s: (tree / f).write_text(s, encoding='latin-1', newline='')
    OFF = '    if global345 {\n        stop-script 0\n    }\n'
    ON = '    if (global345 || global399) {\n        stop-script 0\n    }\n'

    def fix_block(f, head, old, new):
        s = rd(f)
        if s.count(head) != 1: sys.exit(f'commentaryoff: {head!r} found {s.count(head)} times')
        i = s.index(head); j = s.index('\n}\n', i) + 3
        b = s[i:j]
        if b.count(new): sys.exit('commentaryoff: already in this tree')
        if b.count(old) != 1: sys.exit(f'commentaryoff: {f} {head.strip()}: anchor found {b.count(old)} times')
        wr(f, s[:i] + b.replace(old, new) + s[j:])

    fix_block('baseball.scu', 'script scr144@144 {\n', OFF, ON)
    fix_block('matchup.scu', 'local-script lsc2078@2078 {\n', OFF, ON)
    s = rd('batview.scu')
    old = '    if (not global345) {\n        if (random 1) {\n            say-line.start 1\n            say-line.at 0 0\n            say-line.string "\\x7fT51078111,7576\\x7fTime out."'
    if s.count(old) != 1: sys.exit(f'commentaryoff: batview time-out anchor found {s.count(old)} times')
    wr('batview.scu', s.replace(old, old.replace('if (not global345) {', 'if (not global345 && not global399) {')))
    print('commentaryoff ok')

if __name__ == '__main__':
    main(sys.argv[1])
