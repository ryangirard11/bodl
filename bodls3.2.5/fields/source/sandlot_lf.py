"""sandlot_lf.py <tree>: BODLS 3.1.14 fix. Sandlot (field slot 10) had two broken left-field spots in its
fielder-shift table (batview lsc2145): the 'shift left' spot was home plate (0,300) and the 'outfield in, shade left'
spot was at infield depth (-461,1024). Each is replaced by the mirror of its counterpart on the other side
(shift right's RF spot 963,1774; shade right's RF spot 799,1555)."""
import sys, pathlib
p = pathlib.Path(sys.argv[1]) / 'batview.scu'; s = p.read_text(encoding='latin-1')
a = s.index('    if (global390 == 10) {\n        case global421 {'); b = s.index('\n    if (global390 == 12)', a)
blk = s[a:b]
for old, new in [('            -1 {\n                global324 = 0\n                global325 = 300\n',
                  '            -1 {\n                global324 = -963\n                global325 = 1774\n'),
                 ('            2 {\n                global324 = -461\n                global325 = 1024\n',
                  '            2 {\n                global324 = -799\n                global325 = 1555\n')]:
    assert blk.count(old) == 1, old; blk = blk.replace(old, new)
p.write_text(s[:a] + blk + s[b:], encoding='latin-1', newline='')
print('sandlot_lf ok')
