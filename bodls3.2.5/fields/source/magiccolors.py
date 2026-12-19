#!/usr/bin/env python3
"""Magic Bats colours (BODLS 3.2.2): the original Arizona Diamondbacks purple instead of the kids' bright purple.
  magiccolors.py <tree>
Team 131 row in scr285 (global597):
  background (3) 16 (deep purple screen, image1118) -> 5 (the Diamondbacks' purple screen, image1107)
  team-picker shirt (4) 5 kid purple -> 37, a NEW shirt shade = the Diamondbacks purple (cap shade 55 stretched to the
      34-step shirt ramp), stored in palette slots 152-185 of image1419 (unused; shirt shades 33-36 use 16-151, each copies 33 colours)
  team-picker cap (5) 3 yellow: unchanged
  uniform cap, trim, away, home (7..10) 5 3 8 5 -> 122 3 8 122 (122 = the Diamondbacks' uniform purple)
scr277 (BBALLMISC_GetLogoSrcPalette) shirt range 19-36 -> 19-37 so shade 37 is found."""
import pathlib, sys
from PIL import Image

T = pathlib.Path(sys.argv[1])


def swap(f, old, new):
    s = f.read_text(encoding='latin-1')
    if s.count(old) != 1: sys.exit(f'magiccolors: anchor found {s.count(old)} times in {f.name}: {old}')
    f.write_text(s.replace(old, new), encoding='latin-1', newline='')


def ramp(img, start, n):
    g = list(T.glob(f'*/image{img}.bmp')) + list(T.glob(f'*/image{img}/*.bmp'))
    p = Image.open(sorted(g)[0]).getpalette()
    return [tuple(p[3 * i:3 * i + 3]) for i in range(start, start + n)]


# fit a per-channel gain that turns the kids' purple cap ramp (image163 slots 160-182) into the Diamondbacks cap
# ramp (shade 55: image1421 slots 200-222), then apply it to the kids' purple shirt ramp (image165 slots 16-49)
kid_cap, db_cap = ramp(163, 160, 23), ramp(1421, 200, 23)
gain = []
for ch in range(3):
    num = sum(a[ch] * b[ch] for a, b in zip(kid_cap, db_cap)); den = sum(a[ch] * a[ch] for a in kid_cap)
    gain.append(num / den if den else 0)
shirt = [tuple(min(255, round(c[ch] * gain[ch])) for ch in range(3)) for c in ramp(165, 16, 34)]
f = T / 'miscresources' / 'image1419.bmp'
im = Image.open(f); pal = im.getpalette()
# 152-153 hold two stray oranges no shade reads (shade 36 copies 118-150); 154-185 are white
if [tuple(pal[3 * i:3 * i + 3]) for i in range(152, 186)] != [(220, 67, 27), (251, 82, 31)] + [(255, 255, 255)] * 32:
    sys.exit('magiccolors: image1419 slots 152-185 are not free (already run?)')
for k, c in enumerate(shirt): pal[3 * (152 + k):3 * (152 + k) + 3] = c
# text first (it can refuse), then the picture
b = T / 'baseball.scu'
_s = b.read_text(encoding='latin-1')
if _s.count('global597 131 [5 2 1 16 5 3 40 5 3 8 5]') != 1 or _s.count('if (local1 >= 19 && local1 <= 36) {') != 1:
    sys.exit('magiccolors: baseball.scu anchors not found (already run?)')
swap(b, 'array-assign-row global597 131 [5 2 1 16 5 3 40 5 3 8 5]',
        'array-assign-row global597 131 [5 2 1 5 37 3 40 122 3 8 122]')
swap(b, 'if (local1 >= 19 && local1 <= 36) {', 'if (local1 >= 19 && local1 <= 37) {')
im.putpalette(pal); im.save(f)
print('magiccolors ok; gain', [round(g, 3) for g in gain], 'shirt', shirt[::8])
