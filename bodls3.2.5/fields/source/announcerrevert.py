#!/usr/bin/env python3
"""Announcer team-name lines back to the plain game's (BODLS 3.2.1, Ryan 2026-12-01).

  announcerrevert.py <tree>     (refuses a tree that has none of the skips)

Earlier builds skipped the announcer's recorded MLB team-name lines for the custom teams (scr200, scr203 in
baseball; lsc2180-2182 in batview; lsc2064-2066, 2068-2070 in matchup). Ryan: remove all of those changes; the old
names are fine since the announcer is off online anyway. This takes out every "team != 1xx" guard, so each of those
11 scripts reads exactly as in the plain game again. Nothing else is touched (the announcer-off-online check stays).
"""
import pathlib, re, sys

GUARD = re.compile(r'^( *)if \(((?:local\d+|global310\[room0\]\[2\])) != 1[2-5]\d(?: && \2 != 1[2-5]\d)+\) \{\n', re.M)   # team numbers 122-151 only
INLINE = re.compile(r'(?: && (local\d+) != 1\d\d)+')

def unwrap(s):
    n = 0
    while True:
        m = GUARD.search(s)
        if not m: return s, n
        ind = m.group(1); close = '\n' + ind + '}\n'
        j = s.index(close, m.end() - 1)
        body = s[m.end():j + 1]
        body = ''.join(l[4:] if l.startswith(ind + '    ') else l for l in body.splitlines(True))
        s = s[:m.start()] + body + s[j + len(close):]; n += 1

def main(tree):
    tree = pathlib.Path(tree); total = 0
    for f in ('baseball.scu', 'batview.scu', 'matchup.scu'):
        p = tree / f; s = p.read_text(encoding='latin-1')
        s, n = unwrap(s)
        # inline chains in a condition (lsc2182, lsc2070)
        s2, k = re.subn(r'(\(local0 >= 122 && local0 <= 151)(?: && local0 != 1\d\d)+', r'\1', s)
        s2, k2 = re.subn(r'(random 1)(?: && local0 != 1\d\d)+(\))', r'\1\2', s2)
        p.write_text(s2, encoding='latin-1', newline='')
        print(f, 'guards', n, 'inline', k + k2); total += n + k + k2
    if not total: sys.exit('announcerrevert: nothing to revert (already done?)')
    print('announcerrevert ok')

if __name__ == '__main__':
    main(sys.argv[1])
