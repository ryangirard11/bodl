"""sandlot_deep.py <tree>: BODLS 3.1.14, Ryan's choice (2026-11-29). At the Sandlot (field slot 10) the three
"outfield in" shifts (2, 3, 4) brought the outfielders up to about second-base depth. Each outfielder in those
shifts keeps his direction from home plate but now stands at 90% of that fielder's normal-shift distance from home
(home plate is at 0,300). Run after sandlot_lf.py."""
import sys, pathlib, re, math
FRAC = 0.9
p = pathlib.Path(sys.argv[1]) / 'batview.scu'; s = p.read_text(encoding='latin-1')
a = s.index('    if (global390 == 10) {\n        case global421 {'); b = s.index('\n    if (global390 == 12)', a)
blk = s[a:b]
def case_span(k):
    i = blk.index(f'\n            {k} {{\n') + 1; j = blk.index('\n            }\n', i) + 1; return i, j
def vals(t): return {int(m.group(1)): int(m.group(2)) for m in re.finditer(r'global(\d+) = (-?\d+)', t)}
i, j = case_span('else'); nv = vals(blk[i:j])
norm = [math.hypot(nv[324 + 2 * f], nv[325 + 2 * f] - 300) for f in range(3)]
assert nv[324] == -826 and nv[325] == 2106, 'unexpected Sandlot normal spots'
for k in (2, 3, 4):
    i, j = case_span(k); t = blk[i:j]; v = vals(t)
    assert not (k == 2 and v[325] == 1024), 'run sandlot_lf.py first'
    for f in range(3):
        x, z = v[324 + 2 * f], v[325 + 2 * f]; L = math.hypot(x, z - 300); sc = FRAC * norm[f] / L
        if sc <= 1: continue
        nx, nz = round(x * sc), round(300 + (z - 300) * sc)
        t = t.replace(f'global{324 + 2 * f} = {x}\n', f'global{324 + 2 * f} = {nx}\n', 1).replace(f'global{325 + 2 * f} = {z}\n', f'global{325 + 2 * f} = {nz}\n', 1)
        print(f'shift {k} fielder {f}: ({x},{z}) -> ({nx},{nz})')
    blk = blk[:i] + t + blk[j:]
p.write_text(s[:a] + blk + s[b:], encoding='latin-1', newline='')
print('sandlot_deep ok')
