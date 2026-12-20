# move an already-applied versioncheck (and the stats report's version=) from one BODLS version to the next
import sys, pathlib
tree, old, new = sys.argv[1:4]
def num(v): a, b, c = map(int, v[5:].split('.')); return a, b, c
oa, ob, oc = num(old); na, nb, nc = num(new)
f = pathlib.Path(tree) / 'netstuff.scu'; s = f.read_text(encoding='latin-1')
for a, b in [(f'scr350 30 1 80 {oa} {ob} {oc}', f'scr350 30 1 80 {na} {nb} {nc}'),
             (f'global720 != {oa*10000+ob*100+oc})', f'global720 != {na*10000+nb*100+nc})'),
             (f'You have {old} but', f'You have {new} but')]:
    k = s.count(a); assert k >= 1, (a, k); s = s.replace(a, b)
f.write_text(s, encoding='latin-1', newline='')
f = pathlib.Path(tree) / 'baseball.scu'; s = f.read_text(encoding='latin-1')
assert s.count(f'version={old}%c') == 1; f.write_text(s.replace(f'version={old}%c', f'version={new}%c'), encoding='latin-1', newline='')
print('vbump ok', old, '->', new)
