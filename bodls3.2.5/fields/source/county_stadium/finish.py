"""Turn the renders into the stadium's pictures (8-bit, palettes laid out the way the game's pictures are)."""
import struct, sys
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, '/tmp/claude-0/cs')
import render2 as render
from scene import CAMS, DIRT, DIRT_D, CHALK, hash_noise

TPL = '/tmp/claude-0/s/metrodome/assets/'     # a BASE stadium: its batting-screen home-plate layout and palette layouts

# 3.1.10: where Ben's booth is in each picture (it gets palette slots of its own)
BOOTH_BOX = {'overhead': (266, 22, 302, 66), 'batview': (248, 0, 284, 30), 'matchup_bg': (10, 200, 150, 340), 'select': (104, 8, 119, 26)}
BOOTH_K = 16


def with_booth(img, n, box, base=None):
    """n colours: n - BOOTH_K for the picture (or for `base`, a stack standing in for it) and BOOTH_K for the booth's box"""
    a = np.asarray(img); x0, y0, x1, y1 = box
    qm = (base if base is not None else img).quantize(colors=n - BOOTH_K, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE, kmeans=2)
    qb = Image.fromarray(np.ascontiguousarray(a[y0:y1, x0:x1])).quantize(colors=BOOTH_K, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE, kmeans=5)
    pm = np.array(qm.getpalette()[:3 * (n - BOOTH_K)]).reshape(-1, 3); pb = np.array(qb.getpalette()[:3 * BOOTH_K]).reshape(-1, 3)
    return np.concatenate([pm, pb])


def nearest(img, pal):
    a = np.asarray(img).reshape(-1, 3).astype(np.int32)
    cols, inv = np.unique(a, axis=0, return_inverse=True)
    d = ((cols[:, None, :] - pal[None].astype(np.int32)) ** 2).sum(-1)
    return d.argmin(1)[inv.reshape(-1)].reshape(np.asarray(img).shape[:2])


def bmp_read(path):
    b = open(path, 'rb').read()
    off, hs = struct.unpack_from('<I', b, 10)[0], struct.unpack_from('<I', b, 14)[0]
    pal = [(b[14 + hs + 4 * i + 2], b[14 + hs + 4 * i + 1], b[14 + hs + 4 * i]) for i in range(256)]
    return pal


def to_bmp8(img_rgb, tpl_name, lo, hi, out_path, keep=None):
    """quantize into palette slots lo..hi (inclusive); every other slot keeps the template picture's colour"""
    tpl_pal = bmp_read(TPL + tpl_name + '.bmp')
    n = hi - lo + 1
    if not BOOTH_BOX.get(tpl_name):
        q = img_rgb.quantize(colors=n, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
        qp = q.getpalette()[:3 * n]
        idx = np.asarray(q, dtype=np.uint8).astype(int) + lo
    else:     # 3.1.10: BOOTH_K of the slots go to Ben's booth, which is small next to all the fans and cars
        pal = with_booth(img_rgb, n, BOOTH_BOX[tpl_name])
        qp = [int(v) for c in pal for v in c]
        idx = nearest(img_rgb, pal) + lo
    pal = list(tpl_pal)
    for i in range(n):
        pal[lo + i] = tuple(qp[3 * i:3 * i + 3]) if 3 * i + 2 < len(qp) else (0, 0, 0)
    h, w = idx.shape; st = (w + 3) & ~3
    head = bytearray(54)
    head[0:2] = b'BM'
    struct.pack_into('<IHHI', head, 2, 54 + 1024 + st * h, 0, 0, 54 + 1024)
    struct.pack_into('<IiiHHIIiiII', head, 14, 40, w, -h, 1, 8, 0, st * h, 2835, 2835, 256, 0)
    palb = b''.join(bytes((c[2], c[1], c[0], 0)) for c in pal)
    rows = [bytes(idx[y].astype(np.uint8)) + b'\0' * (st - w) for y in range(h)]   # top-down, as baller wants
    open(out_path, 'wb').write(bytes(head) + palb + b''.join(rows))
    return Image.fromarray(np.array(pal, np.uint8)[idx])


def batview_fix(img):
    """the game's batters stand on the home-plate layout every batting picture shares: use it below the infield"""
    t = np.asarray(Image.open(TPL + 'batview.bmp').convert('RGB')).astype(int)
    a = np.asarray(img).astype(float)
    H, Wd = a.shape[:2]
    chalk = (t[..., 0] > 230) & (t[..., 1] > 230) & (t[..., 2] > 230)
    dirt = (t[..., 0] > 150) & (t[..., 1] < 170) & ~chalk
    yy, xx = np.mgrid[0:H, 0:Wd].astype(float)
    n = hash_noise(xx / 3, yy / 2, 1.0, 4) * 0.5 + hash_noise(xx / 9, yy / 5, 1.0, 5) * 0.5
    dirt_c = np.asarray(DIRT, float)[None, None] * (1 - n[..., None]) + np.asarray(DIRT_D, float)[None, None] * n[..., None]
    # grass from the render itself where it is grass; else a grass colour
    mine_green = (a[..., 1] > a[..., 0] + 10)
    grass_c = np.where(mine_green[..., None], a, np.asarray((70, 138, 48), float) * (0.92 + 0.12 * n[..., None]))
    mine_dirt = (a[..., 0] > a[..., 1] + 30)
    grass_c = np.where(mine_dirt[..., None], a, grass_c)
    new = np.where(chalk[..., None], np.asarray(CHALK, float), np.where(dirt[..., None], dirt_c, grass_c))
    w = np.clip((yy - 196) / 14, 0, 1)[..., None]
    a = a * (1 - w) + new * w
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def main(out='/tmp/claude-0/cs/assets'):
    import os; os.makedirs(out, exist_ok=True)
    over = render.scene_paint('over').convert('RGB').resize((640, 480), Image.BOX)
    bat = render.scene_paint('bat').convert('RGB').resize((640, 400), Image.BOX)
    bat = batview_fix(bat)
    over = over.filter(ImageFilter.UnsharpMask(0.8, 25, 3)); bat = bat.filter(ImageFilter.UnsharpMask(0.8, 25, 3))
    prev = {}
    prev['overhead'] = to_bmp8(over, 'overhead', 16, 143, f'{out}/overhead.bmp')
    prev['batview'] = to_bmp8(bat, 'batview', 16, 143, f'{out}/batview.bmp')
    prev['select'] = to_bmp8(over.resize((251, 188), Image.LANCZOS), 'select', 17, 239, f'{out}/select.bmp')
    prev['strategy'] = to_bmp8(over.crop((28, 40, 612, 405)).resize((369, 231), Image.LANCZOS), 'strategy', 16, 237, f'{out}/strategy.bmp')
    prev['tmiA'] = to_bmp8(bat.crop((351, 0, 537, 185)), 'tmiA', 16, 165, f'{out}/tmiA.bmp')
    prev['tmiB'] = to_bmp8(bat.crop((123, 24, 501, 268)), 'tmiB', 16, 165, f'{out}/tmiB.bmp')
    close = render.scene_paint('close').convert('RGB').resize((640, 480), Image.BOX)
    prev['matchup_bg'] = to_bmp8(close, 'matchup_bg', 16, 143, f'{out}/matchup_bg.bmp')
    for k, im in prev.items(): im.save(f'{out}/{k}.png')
    return prev


if __name__ == '__main__':
    main()
