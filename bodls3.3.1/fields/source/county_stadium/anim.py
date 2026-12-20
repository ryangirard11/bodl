"""County Stadium's animations: the crowd's cheer frames (as at Fenway) and Bernie Beer's ride down the slide.

Renders every frame through render2 (the same scene, only the crowd's poses or the mascot change), brings them down
and sharpens them exactly as finish.py does, quantizes them all with ONE palette (built from frame 0 plus every
changed pixel), and cuts the pieces the game stamps: full-size pictures where colour 5 is see-through, like
Fenway's crowd.  Each piece of a set covers every pixel that changes anywhere in that set, so any piece can be
stamped after any other, and piece 0 puts the resting picture back.
"""
import os, sys, json, struct
import numpy as np
from multiprocessing import Pool
from PIL import Image, ImageFilter
sys.path.insert(0, '/tmp/claude-0/cs')

CLEAR = 5
LO, HI = 16, 143
OUT = '/tmp/claude-0/cs/anim_out'

# Bernie's ride: (pose, k) for each distinct frame; the step list below says which frame shows on each step
SLIDE_I = [2, 6, 10, 14, 18, 22, 26, 30, 34, 38]
MASCOT_FRAMES = [('wave', 0), ('standup', 0)] + [('slide', i) for i in SLIDE_I] + [('splash', 0), ('splash', 1), ('splash', 2), ('pop', 0)]
# one entry per step of the show (about 12 steps a second); numbers are frame numbers from 1, 0 puts the picture back
_W, _U = 1, 2
_SL = list(range(3, 3 + len(SLIDE_I)))
_SP = 3 + len(SLIDE_I)
_POP = _SP + 3
SHOW_STEPS = [_W, _W, _U, _U, _W, _W, _U, _U] + _SL + [_SP, _SP, _SP + 1, _SP + 1, _SP + 2] + [_POP] * 14 + [0]


def job(arg):
    view, frame, mascot = arg
    import render2 as r2
    r2.FRAME = frame; r2.MASCOT = mascot
    im = r2.scene_paint(view).convert('RGB')
    return arg, np.asarray(im)


def post(view, raw):
    import finish
    from scene import CAMS
    im = Image.fromarray(raw).resize((CAMS[view]['w'], CAMS[view]['h']), Image.BOX)
    if view == 'bat': im = finish.batview_fix(im)
    return im.filter(ImageFilter.UnsharpMask(0.8, 25, 3))


def palette_for(frames, view=None):
    """128 colours from frame 0 and every pixel that differs in the other frames (so they get their own colours)"""
    f0 = np.asarray(frames[0])
    extra = [np.asarray(f)[np.any(np.asarray(f) != f0, -1)] for f in frames[1:]]
    extra = np.concatenate(extra) if extra else np.zeros((0, 3), np.uint8)
    w = f0.shape[1]
    n = (len(extra) + w - 1) // w
    pad = np.zeros((n * w, 3), np.uint8); pad[:len(extra)] = extra
    if len(extra): pad[len(extra):] = extra[0]
    stack = np.concatenate([f0, pad.reshape(n, w, 3)]) if n else f0
    if view:      # 3.1.10: some slots for Ben's booth (finish.BOOTH_BOX)
        import finish
        return finish.with_booth(frames[0], HI - LO + 1, finish.BOOTH_BOX[view], Image.fromarray(stack))
    q = Image.fromarray(stack).quantize(colors=HI - LO + 1, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    pal = np.array(q.getpalette()[:3 * (HI - LO + 1)]).reshape(-1, 3)
    return pal


def index(img, pal):
    """nearest of the 128 colours, per pixel; the same colour always gets the same index"""
    a = np.asarray(img).reshape(-1, 3).astype(np.int32)
    cols, inv = np.unique(a, axis=0, return_inverse=True)
    d = ((cols[:, None, :] - pal[None].astype(np.int32)) ** 2).sum(-1)
    best = d.argmin(1) + LO
    return best[inv.reshape(-1)].reshape(np.asarray(img).shape[:2]).astype(np.uint8)


def write_bmp8(idx, pal256, path):
    h, w = idx.shape; st = (w + 3) & ~3
    head = bytearray(54)
    head[0:2] = b'BM'
    struct.pack_into('<IHHI', head, 2, 54 + 1024 + st * h, 0, 0, 54 + 1024)
    struct.pack_into('<IiiHHIIiiII', head, 14, 40, w, -h, 1, 8, 0, st * h, 2835, 2835, 256, 0)
    palb = b''.join(bytes((c[2], c[1], c[0], 0)) for c in pal256)
    rows = [bytes(idx[y]) + b'\0' * (st - w) for y in range(h)]
    open(path, 'wb').write(bytes(head) + palb + b''.join(rows))


def full_palette(tpl_name, pal):
    import finish
    p = list(finish.bmp_read(finish.TPL + tpl_name + '.bmp'))
    for i, c in enumerate(pal): p[LO + i] = tuple(int(v) for v in c)
    return p


def pieces(idx_frames, base=0):
    """one piece per frame over the union of everything that changes; piece for idx_frames[0] = the rest picture"""
    f0 = idx_frames[base]
    union = np.zeros_like(f0, bool)
    for f in idx_frames: union |= f != f0
    out = []
    for f in idx_frames:
        p = np.full_like(f0, CLEAR); p[union] = f[union]; out.append(p)
    return out, union


def main():
    os.makedirs(OUT, exist_ok=True)
    jobs = [('over', 0, None), ('over', 1, None), ('over', 2, None), ('bat', 0, None), ('bat', 1, None), ('bat', 2, None)]
    jobs += [('over', 0, m) for m in MASCOT_FRAMES]
    only = os.environ.get('ONLY')
    if only == 'mascot': jobs = [jobs[0]] + jobs[6:]
    with Pool(4) as pool:
        res = dict(pool.map(job, jobs))
    got = {k: post(k[0], v) for k, v in res.items()}
    for k, im in got.items(): im.save(f'{OUT}/{k[0]}_{k[1]}_{k[2][0] + str(k[2][1]) if k[2] else "-"}.png')
    info = {}
    # ---- fielding screen: crowd + mascot share one palette
    over = [got[('over', 0, None)]] + ([got[('over', 1, None)], got[('over', 2, None)]] if only != 'mascot' else []) \
        + [got[('over', 0, m)] for m in MASCOT_FRAMES]
    pal = palette_for(over, 'overhead')
    pal256 = full_palette('overhead', pal)
    idx = [index(f, pal) for f in over]
    write_bmp8(idx[0], pal256, f'{OUT}/overhead.bmp')
    Image.fromarray(np.array(pal256, np.uint8)[idx[0]]).save(f'{OUT}/overhead_q.png')
    nc = 0 if only == 'mascot' else 2
    states = []
    if nc:
        cp, cu = pieces(idx[:3])
        states += cp
        info['over_crowd_px'] = int(cu.sum())
    mp, mu = pieces([idx[0]] + idx[1 + nc:])
    states += mp
    info['mascot_px'] = int(mu.sum())
    if nc: info['overlap_px'] = int((cu & mu).sum())
    for i, p in enumerate(states):
        write_bmp8(p, pal256, f'{OUT}/over_{i:02d}.bmp')
    info['over_states'] = len(states)
    if only != 'mascot':
        bat = [got[('bat', k, None)] for k in range(3)]
        palb = palette_for(bat, 'batview'); palb256 = full_palette('batview', palb)
        idb = [index(f, palb) for f in bat]
        write_bmp8(idb[0], palb256, f'{OUT}/batview.bmp')
        bp, bu = pieces(idb)
        for i, p in enumerate(bp): write_bmp8(p, palb256, f'{OUT}/bat_{i:02d}.bmp')
        info['bat_crowd_px'] = int(bu.sum())
    info['show_steps'] = SHOW_STEPS
    json.dump(info, open(f'{OUT}/info.json', 'w'))
    print(info)


if __name__ == '__main__':
    main()
