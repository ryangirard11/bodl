"""County Stadium, round 2: Fenway's Backyard-style fans, the barrel + chalet + slide into the mug (from Ryan's photos),
ad panels on the wall, the dark empty section in centre field, a scoreboard in right-centre, straight mowing stripes."""
import math, random, sys, inspect
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, '/tmp/claude-0/cs'); sys.path.insert(0, '/tmp/claude-0/cs/fen')
import render as R
from render import *            # scene helpers, fence_r, scale_at, cylinder, slide, backdrop ...
import bymodels as bm

GAP = (-9, 18)                 # the barrel and chalet deck, in centre field so the batter sees the barrel
EYE = (999, 999)               # (no dark batter's-eye section any more: the barrel stands there)
BOARD = (23, 39)                # scoreboard over the right-centre bleachers
DECK = 2                       # low, so the barrel and the mug show over the wall from home plate
R.DECK = DECK

# ---------------------------------------------------------------- Fenway's fans, in Beers colours
SHIRTS = ['navy', 'blue', 'white', 'yellow', 'blue', 'white', 'navy', 'sky', 'red', 'green']
CAPS = ['navy', 'blue', 'yellow', 'navy', 'white']
POSES = ['sit'] * 9 + ['clap'] * 3 + ['eat'] * 2 + ['wave', 'lean', 'cheer']
_cache = {}
FRAME = 0          # crowd: 0 at rest, 1 and 2 the cheer frames (arms up; alternate halves of the crowd hop)
MASCOT = None      # Bernie Beer on the slide: ('wave'|'standup', 0), ('slide', i on the slide's 0..40), ('splash', k), ('pop', 0)
STAY_PUT = 0.12    # share of the crowd that doesn't get up (as at Fenway)


def person(seed):
    r = random.Random(seed * 7919 + 13)
    c = dict(r.choice(bm.CAST)); c.pop('name')
    if r.random() < 0.55: c['shirt'] = r.choice(SHIRTS)
    if r.random() < 0.35 and not c.get('hat'): c['cap'] = r.choice(CAPS)
    rest = c.get('pose', 'sit')
    if r.random() < 0.6: rest = r.choice(POSES)
    if c.get('item') in ('hotdog', 'popcorn', 'cottoncandy') and rest not in ('eat', 'sit'): rest = 'eat'
    c['pose'] = rest
    return c, r.randint(0, 9999)


def cheer_of(seed):
    """(cheers, group): whether this fan gets up for a cheer, and which half of the crowd it hops with"""
    r = random.Random(seed * 104729 + 71)
    c, _ = person(seed)
    return (r.random() >= STAY_PUT and c['pose'] != 'binoc'), r.randrange(2)


def sprite(S, view, side, seed, turn=0, pose=None):
    key = (S, view, side, seed, turn, pose)
    if key not in _cache:
        c, sd = person(seed)
        if pose: c['pose'] = pose
        if c['pose'] == 'lean' and side: c['pose'] = 'sit'
        im = bm.fan(S, view, side=side, turn=turn, seed=sd, **c)
        big = im.resize((im.width * SS, im.height * SS), Image.NEAREST)
        _cache[key] = (big, im.width / 2 - side * 2.6 * S / 24, im.info['hip'])
    return _cache[key]


def facing(x_ft, y_ft, rnd):
    """front (outfield seats, facing the camera) or from behind turned to the field, like Fenway's crowd"""
    sx, sz = x_ft * FT, 300 + y_ft * FT
    fx, fz = 0 - sx, 900 - sz; L = math.hypot(fx, fz) or 1; fx, fz = fx / L, fz / L
    cx, cz = 0 - sx, -480 - sz; L = math.hypot(cx, cz) or 1; cx, cz = cx / L, cz / L
    dot = fx * cx + fz * cz
    rx, rz = -cz, cx
    lr = 1 if fx * rx + fz * rz > 0 else -1
    if dot > 0.45:
        if rnd.random() < 0.08: return 'front', rnd.choice([-1, 1])
        return 'front', 0
    if rnd.random() < 0.08: return 'back', rnd.choice([-1, 1])
    if dot < -0.93: return 'back', 0
    return 'back', lr


def put_fan(pa, p_world, x_ft, y_ft, seed, view=None, side=0):
    cam = pa.cam
    if cam.depth(p_world) < 60: return
    pxft = scale_at(cam, p_world) / SS
    S = int(max(9, min(40, round(11.5 * pxft))))
    rnd = random.Random(seed)
    if view is None: view, side = facing(x_ft, y_ft, rnd)
    turn = rnd.choice([-1, 0, 0, 0, 1]) if (view == 'front' and not side) else 0
    pose, hop = None, 0
    if FRAME:
        cheers, group = cheer_of(seed % 4000)
        if cheers:
            pose = 'cheer'
            if (group + FRAME) % 2 == 0: hop = max(1, int(round(S / 10)))
    big, ax, hip = sprite(S, view, side, seed % 4000, turn, pose)
    sx, sy = cam.pt(p_world)
    x0 = int(round((sx / SS - ax))) * SS; y0 = int(round((sy / SS - hip - hop))) * SS
    if x0 > pa.img.width or y0 > pa.img.height or x0 + big.width < 0 or y0 + big.height < 0: return
    pa.img.alpha_composite(big, (max(0, x0), max(0, y0)), (max(0, -x0), max(0, -y0)))


def seating(pa, front, outward, rows, depth, rise, base, seat_col, riser_col, seed, skip=None, front_col=None,
            empty=None, fill=0.88, view=None):
    """stepped seats along `front` (feet); every tread gets Backyard fans a seat apart.
    3.1.12: each piece (a row's tread + riser + its fans, or a piece of the front wall) is painted far to near from the
    camera, so stands the camera looks at from behind (the seats round home plate) no longer paint over their fans"""
    cam = pa.cam
    segs = list(range(len(front) - 1))
    items = []
    for r in range(rows - 1, -1, -1):
        for i in segs:
            a, b = front[i], front[i + 1]
            if skip and skip(a, b): continue
            na, nb = outward(i), outward(i + 1)
            oa, ob = r * depth, (r + 1) * depth
            A0 = (a[0] + na[0] * oa, a[1] + na[1] * oa); B0 = (b[0] + nb[0] * oa, b[1] + nb[1] * oa)
            A1 = (a[0] + na[0] * ob, a[1] + na[1] * ob); B1 = (b[0] + nb[0] * ob, b[1] + nb[1] * ob)
            h0, h1 = base + r * rise, base + (r + 1) * rise
            if min(cam.depth(W(*p, h1)) for p in (A0, B0, A1, B1)) < 60: continue
            c = W((A0[0] + B0[0] + A1[0] + B1[0]) / 4, (A0[1] + B0[1] + A1[1] + B1[1]) / 4, (h0 + h1) / 2)
            items.append((cam.depth(c), 1, (r, i, A0, B0, A1, B1, h0, h1, a, b)))
    for i in segs:
        a, b = front[i], front[i + 1]
        if skip and skip(a, b): continue
        c = W((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, base / 2)
        items.append((cam.depth(c), 0, (a, b)))
    items.sort(key=lambda it: -it[0])
    for _, kind, it in items:
        if kind == 0:
            a, b = it
            pa.poly([W(*a, 0), W(*b, 0), W(*b, base), W(*a, base)], shade(front_col or riser_col, face_light(a, b)) + (255,))
            continue
        r, i, A0, B0, A1, B1, h0, h1, a, b = it
        lt = face_light(A0, B0)
        dark = empty and empty(a, b)
        scol = (34, 62, 46) if dark else seat_col
        rcol = (28, 50, 38) if dark else riser_col
        behind = cam.depth(W(*A1, h1)) + cam.depth(W(*B1, h1)) < cam.depth(W(*A0, h1)) + cam.depth(W(*B0, h1))
        m0 = (A0[0] * 0.5 + A1[0] * 0.5, A0[1] * 0.5 + A1[1] * 0.5); m1 = (B0[0] * 0.5 + B1[0] * 0.5, B0[1] * 0.5 + B1[1] * 0.5)
        riser = lambda: pa.poly([W(*A0, h0), W(*B0, h0), W(*B0, h1), W(*A0, h1)], shade(rcol, lt) + (255,))
        if behind: riser()        # seen from behind, the riser is under the tread: paint it first
        pa.poly([W(*A0, h1), W(*B0, h1), W(*B1, h1), W(*A1, h1)], shade(scol, 0.94 + 0.08 * lt) + (255,))
        pa.d.line([cam.pt(W(*m0, h1 + 1.4)), cam.pt(W(*m1, h1 + 1.4))], fill=shade(scol, 0.72) + (255,),
                  width=max(2, int(scale_at(cam, W(*m0, h1)) * 0.8)))
        if not behind: riser()
        if dark: continue
        # fans: one every ~0.72 of a fan's width, sitting on the bench (seat at the row's middle)
        pm = W((m0[0] + m1[0]) / 2, (m0[1] + m1[1]) / 2, h1)
        pxft = scale_at(cam, pm) / SS
        S = max(9, min(40, 11.5 * pxft))
        Lft = math.hypot(m1[0] - m0[0], m1[1] - m0[1])
        n = max(1, int(Lft * pxft / (S * 0.74)))
        rr = random.Random(seed * 100003 + r * 977 + i)
        spots = []
        for k in range(n):
            if rr.random() > fill: rr.random(); continue
            t = (k + 0.5 + rr.uniform(-0.12, 0.12)) / n
            fx, fy = m0[0] + (m1[0] - m0[0]) * t, m0[1] + (m1[1] - m0[1]) * t
            spots.append((fx, fy, rr.randint(0, 10 ** 6)))
        spots.sort(key=lambda q: -cam.depth(W(q[0], q[1], h1)))       # far fan first within the row too
        for fx, fy, sd in spots:
            put_fan(pa, W(fx, fy, h1 + 0.3), fx, fy, sd, view, 0)


def ang_of(p, q):
    return math.degrees(math.atan2((p[0] + q[0]) / 2, (p[1] + q[1]) / 2))


BL_ROWS, BL_DEPTH, BL_RISE, BL_BASE = 6, 7.5, 4.0, 6


def bleachers(pa):
    angs = [a / 2 for a in range(-84, 85, 2)]
    front = [polar(fence_r(a) + 7, a) for a in angs]
    def out(i):
        a = math.radians(angs[i]); return (math.sin(a), math.cos(a))
    skip = lambda p, q: GAP[0] < ang_of(p, q) < GAP[1]
    empty = lambda p, q: EYE[0] < ang_of(p, q) < EYE[1]
    seating(pa, front, out, BL_ROWS, BL_DEPTH, BL_RISE, BL_BASE, (196, 200, 206), (118, 122, 130), 7, skip, (36, 70, 52), empty,
            0.9, None)


def grandstands(pa):
    # each side runs from the foul pole round behind home plate to the backstop, so the seats wrap the corner by the plate
    for side, chain in ((-1, FOUL_L + [BACKSTOP[0]]), (1, [BACKSTOP[1]] + FOUL_R)):
        pts = chain[:] if side < 0 else chain[::-1]
        front = []
        for i in range(len(pts) - 1):
            for k in range(6):
                t = k / 6; front.append((pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t))
        front.append(pts[-1])
        def seg_n(j, front=front):
            a, b = front[j], front[j + 1]
            nx, ny = (b[1] - a[1]), -(b[0] - a[0]); L = math.hypot(nx, ny); nx, ny = nx / L, ny / L
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            if nx * mx + ny * (my - 150) < 0: nx, ny = -nx, -ny
            return (nx, ny)
        def out(i, front=front):
            # corner points take the mitre of the two sides, so rows meet without steps or gaps
            ns = [seg_n(j) for j in (i - 1, i) if 0 <= j <= len(front) - 2]
            nx, ny = sum(n[0] for n in ns), sum(n[1] for n in ns); L = math.hypot(nx, ny); nx, ny = nx / L, ny / L
            c = max(0.5, nx * ns[0][0] + ny * ns[0][1])
            return (nx / c, ny / c)
        seating(pa, front, out, 11, 7.5, 3.4, STAND_H, (52, 112, 82), (150, 146, 136), 30 + side, None, (40, 74, 120), None, 0.86)


# ---------------------------------------------------------------- the deck, barrel, mug, chalet and slide
def deck(pa):
    a0, a1 = GAP
    angs = [a0 + (a1 - a0) * i / 10 for i in range(11)]
    front = [polar(fence_r(a) + 3, a) for a in angs]
    back = [polar(fence_r(a) + 3 + 50, a) for a in angs]
    for i in range(10):
        pa.poly([W(*front[i], DECK), W(*front[i + 1], DECK), W(*back[i + 1], DECK), W(*back[i], DECK)], shade((150, 108, 66), 0.95 + 0.03 * (i % 2)) + (255,))
    for k in range(1, 12):
        t = k / 12
        pts = [(f[0] + (b[0] - f[0]) * t, f[1] + (b[1] - f[1]) * t) for f, b in zip(front, back)]
        pa.d.line([pa.cam.pt(W(*p, DECK)) for p in pts], fill=(124, 88, 52, 255), width=1)
    for i in range(10):
        a, b = front[i], front[i + 1]
        pa.poly([W(*a, 0), W(*b, 0), W(*b, DECK), W(*a, DECK)], shade((44, 82, 60), face_light(a, b)) + (255,))
    top = BL_BASE + BL_ROWS * BL_RISE
    for a in (a0, a1):
        f = polar(fence_r(a) + 7, a); bk = polar(fence_r(a) + 7 + BL_ROWS * BL_DEPTH, a)
        pa.poly([W(*f, 0), W(*bk, 0), W(*bk, top), W(*f, BL_BASE)], shade((120, 124, 130), 0.86 if a == a0 else 0.7) + (255,))


def barrel_end_tex(R_ft):
    n = 900; t = Image.new('RGBA', (n, n), (0, 0, 0, 0)); d = ImageDraw.Draw(t); c = n / 2
    d.ellipse([0, 0, n, n], fill=(88, 52, 28, 255))                       # the rim (stave ends)
    d.ellipse([28, 28, n - 28, n - 28], fill=(156, 96, 50, 255))
    for k in range(-8, 9):                                                  # head boards
        x = c + k * n / 15
        d.line([(x, 0), (x, n)], fill=(128, 76, 40, 255), width=4)
    mask = Image.new('L', (n, n), 0); ImageDraw.Draw(mask).ellipse([28, 28, n - 28, n - 28], fill=255)
    rim = Image.new('RGBA', (n, n), (0, 0, 0, 0)); ImageDraw.Draw(rim).ellipse([0, 0, n, n], fill=(88, 52, 28, 255))
    rim.paste(t, (0, 0), mask); t = rim; d = ImageDraw.Draw(t)
    d.ellipse([62, 62, n - 62, n - 62], outline=(110, 64, 32, 255), width=10)   # inner ring like the photo
    # "GO BEERS" arched round the top in gold
    f = font(118, serif=True); word = 'GO BEERS'; rad = n * 0.33
    widths = [d.textbbox((0, 0), ch, font=f)[2] for ch in word]
    total = sum(widths) * 1.04; span = total / rad
    a = -math.pi / 2 - span / 2
    for ch, w in zip(word, widths):
        am = a + (w * 1.04 / 2) / rad
        g = Image.new('RGBA', (170, 170), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        bb = gd.textbbox((0, 0), ch, font=f)
        gd.text((85 - (bb[0] + bb[2]) / 2, 85 - (bb[1] + bb[3]) / 2), ch, font=f, fill=(250, 200, 40, 255), stroke_width=5, stroke_fill=(120, 60, 10, 255))
        g = g.rotate(-math.degrees(am + math.pi / 2), resample=Image.BICUBIC)
        t.alpha_composite(g, (int(c + rad * math.cos(am) - 85), int(c + rad * math.sin(am) - 85)))
        a += w * 1.04 / rad
    # plaque and tap in the middle
    d.rounded_rectangle([c - 90, c - 20, c + 90, c + 30], 10, fill=(236, 226, 196, 255), outline=(90, 60, 30, 255), width=4)
    fp = font(34); bb = d.textbbox((0, 0), 'MILWAUKEE', font=fp)
    d.text((c - (bb[0] + bb[2]) / 2, c + 5 - (bb[1] + bb[3]) / 2), 'MILWAUKEE', font=fp, fill=(26, 52, 118, 255))
    d.ellipse([c - 52, c + 50, c + 52, c + 150], fill=(196, 198, 204, 255), outline=(110, 112, 118, 255), width=5)
    d.rectangle([c - 14, c + 140, c + 14, c + 220], fill=(176, 178, 184, 255), outline=(110, 112, 118, 255), width=4)
    d.rectangle([c - 70, c + 80, c + 70, c + 112], fill=(214, 216, 222, 255), outline=(110, 112, 118, 255), width=4)
    return t


def barrel(pa, ang, r_near, rad, length, hc):
    """a giant barrel lying on its side, its end facing home plate (axis straight out from home)"""
    cam = pa.cam; a = math.radians(ang)
    u = (math.sin(a), math.cos(a))           # along the axis, away from home
    ph = (math.cos(a), -math.sin(a))         # across, to the right from home
    c0 = (u[0] * r_near, u[1] * r_near); c1 = (u[0] * (r_near + length), u[1] * (r_near + length))
    def P(c, t, k=1.0):
        bulge = rad * k
        return W(c[0] + ph[0] * bulge * math.cos(t), c[1] + ph[1] * bulge * math.cos(t), hc + bulge * math.sin(t))
    eye = cam.pos
    seg = 40
    strips = []
    for i in range(seg):
        t0, t1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg; tm = (t0 + t1) / 2
        n_w = (ph[0] * math.cos(tm) * FT, math.sin(tm) * HT, ph[1] * math.cos(tm) * FT)
        mid = P(((c0[0] + c1[0]) / 2, (c0[1] + c1[1]) / 2), tm)
        to_eye = (eye[0] - mid[0], eye[1] - mid[1], eye[2] - mid[2])
        if sum(n_w[k] * to_eye[k] for k in range(3)) <= 0: continue
        light = 0.55 + 0.45 * max(0, math.sin(tm) * 0.8 + math.cos(tm) * 0.3)
        strips.append((cam.depth(mid), i, t0, t1, light))
    strips.sort(key=lambda s: -s[0])
    for _, i, t0, t1, light in strips:
        base = (150, 92, 48) if i % 2 else (166, 104, 56)
        tex = Image.new('RGBA', (240, 24), shade(base, light) + (255,)); d = ImageDraw.Draw(tex)
        for hx in (0.08, 0.3, 0.7, 0.92):
            d.rectangle([240 * hx - 6, 0, 240 * hx + 6, 24], fill=shade((60, 60, 66), light + 0.1) + (255,))
        d.line([(0, 0), (240, 0)], fill=shade((96, 56, 28), light) + (255,), width=2)
        # quad: near-end edge at t0..t1 -> far end; bulge in the middle approximated by two quads
        pts_n0, pts_n1 = P(c0, t0, 0.94), P(c0, t1, 0.94)
        cm = ((c0[0] + c1[0]) / 2, (c0[1] + c1[1]) / 2)
        pts_m0, pts_m1 = P(cm, t0), P(cm, t1)
        pts_f0, pts_f1 = P(c1, t0, 0.94), P(c1, t1, 0.94)
        left, right = tex.crop((0, 0, 120, 24)), tex.crop((120, 0, 240, 24))
        pa.quad_tex(right.transpose(Image.ROTATE_90).transpose(Image.FLIP_TOP_BOTTOM), [pts_f1, pts_f0, pts_m0, pts_m1]) if False else None
        pa.quad_tex(left, [pts_n0, pts_m0, pts_m1, pts_n1])
        pa.quad_tex(right, [pts_m0, pts_f0, pts_f1, pts_m1])
    # the near end, facing home
    Rn = rad * 0.94
    corners = [W(c0[0] - ph[0] * Rn, c0[1] - ph[1] * Rn, hc + Rn), W(c0[0] + ph[0] * Rn, c0[1] + ph[1] * Rn, hc + Rn),
               W(c0[0] + ph[0] * Rn, c0[1] + ph[1] * Rn, hc - Rn), W(c0[0] - ph[0] * Rn, c0[1] - ph[1] * Rn, hc - Rn)]
    pa.quad_tex(barrel_end_tex(Rn), corners)
    # cradle under it
    for off in (0.25, 0.75):
        cc = (c0[0] + (c1[0] - c0[0]) * off, c0[1] + (c1[1] - c0[1]) * off)
        q = [W(cc[0] - ph[0] * rad * 0.8, cc[1] - ph[1] * rad * 0.8, DECK), W(cc[0] + ph[0] * rad * 0.8, cc[1] + ph[1] * rad * 0.8, DECK),
             W(cc[0] + ph[0] * rad * 0.55, cc[1] + ph[1] * rad * 0.55, hc - rad * 0.7), W(cc[0] - ph[0] * rad * 0.55, cc[1] - ph[1] * rad * 0.55, hc - rad * 0.7)]
        pa.poly(q, (70, 46, 28, 255))


def keg_side_tex(rad, length):
    """the keg's staves, hoops and lettering, unrolled: columns along the axis (left to right seen from home), rows
    round the keg (row 0 at the back, the middle row the front facing home, rows going down the front)"""
    pxf = 14; tw, th = int(length * pxf), int(2 * math.pi * rad * pxf)
    t = Image.new('RGBA', (tw, th), (160, 98, 52, 255)); d = ImageDraw.Draw(t)
    n = 44
    for k in range(n):                                       # staves
        y0, y1 = th * k / n, th * (k + 1) / n
        d.rectangle([0, y0, tw, y1], fill=(150, 92, 48, 255) if k % 2 else (168, 104, 56, 255))
        d.line([(0, y0), (tw, y0)], fill=(104, 62, 32, 255), width=2)
    for hx in (0.035, 0.30, 0.70, 0.965):                    # iron hoops
        d.rectangle([tw * hx - 0.55 * pxf, 0, tw * hx + 0.55 * pxf, th], fill=(58, 58, 64, 255))
        d.line([(tw * hx - 0.55 * pxf, 0), (tw * hx - 0.55 * pxf, th)], fill=(110, 110, 118, 255), width=2)
    # GO on the left of the mug, BEERS on the right, gold on the front
    for word, cx, room in (('GO', 0.1675, 0.20), ('BEERS', 0.8325, 0.22)):
        f = font(int(th * 0.12), serif=True)
        bb = d.textbbox((0, 0), word, font=f)
        s = min(1.0, room * tw / (bb[2] - bb[0]))
        f = font(int(th * 0.12 * s), serif=True); bb = d.textbbox((0, 0), word, font=f)
        x = tw * cx - (bb[0] + bb[2]) / 2; y = th * 0.43 - (bb[1] + bb[3]) / 2
        d.text((x, y), word, font=f, fill=(250, 200, 40, 255), stroke_width=max(3, int(th * 0.006)), stroke_fill=(110, 56, 10, 255))
    return t


def keg_across(pa, cx, cy, ang, rad, length, hc):
    """a giant keg lying on its side ACROSS the view (its axis square to the line from home), so it shows past both
    sides of the mug in front of it"""
    cam = pa.cam; a = math.radians(ang)
    u = (math.cos(a), -math.sin(a))          # along the axis: to the right seen from home
    ph = (math.sin(a), math.cos(a))          # away from home
    tex = keg_side_tex(rad, length); tw, th = tex.size
    def k_of(s): return 0.86 + 0.14 * (1 - (2 * s / length) ** 2)      # the bulge: a barrel, fat in the middle
    def P(s, t):
        r = rad * k_of(s)
        return W(cx + u[0] * s + ph[0] * r * math.cos(t), cy + u[1] * s + ph[1] * r * math.cos(t), hc + r * math.sin(t))
    seg, nax = 44, 10
    eye = cam.pos; quads = []
    for i in range(seg):
        t0, t1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg; tm = (t0 + t1) / 2
        n_w = (ph[0] * math.cos(tm) * FT, math.sin(tm) * HT, ph[1] * math.cos(tm) * FT)
        light = 0.42 + 0.62 * max(0.0, math.sin(tm) * 0.7 - math.cos(tm) * 0.55) ** 0.8
        for j in range(nax):
            s0, s1 = -length / 2 + length * j / nax, -length / 2 + length * (j + 1) / nax
            mid = P((s0 + s1) / 2, tm)
            to_eye = (eye[0] - mid[0], eye[1] - mid[1], eye[2] - mid[2])
            if sum(n_w[k] * to_eye[k] for k in range(3)) <= 0: continue
            quads.append((cam.depth(mid), i, j, s0, s1, t0, t1, light))
    quads.sort(key=lambda q: -q[0])
    for _, i, j, s0, s1, t0, t1, light in quads:
        x0, x1 = int(tw * j / nax), int(tw * (j + 1) / nax)
        y0, y1 = int(th * i / seg), max(int(th * i / seg) + 1, int(th * (i + 1) / seg))
        piece = tex.crop((x0, y0, x1, y1))
        arr = np.asarray(piece).astype(float); arr[..., :3] *= light
        piece = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), 'RGBA')
        pa.quad_tex(piece, [P(s0, t0), P(s1, t0), P(s1, t1), P(s0, t1)])
    for off in (-0.3, 0.3):                                   # cradles under it
        s = off * length
        bx, by = cx + u[0] * s, cy + u[1] * s
        for side in (-1, 1):
            q = [W(bx + ph[0] * side * rad * 0.85 - u[0] * 1.2, by + ph[1] * side * rad * 0.85 - u[1] * 1.2, DECK),
                 W(bx + ph[0] * side * rad * 0.85 + u[0] * 1.2, by + ph[1] * side * rad * 0.85 + u[1] * 1.2, DECK),
                 W(bx + ph[0] * side * rad * 0.6 + u[0] * 1.2, by + ph[1] * side * rad * 0.6 + u[1] * 1.2, hc - rad * 0.75),
                 W(bx + ph[0] * side * rad * 0.6 - u[0] * 1.2, by + ph[1] * side * rad * 0.6 - u[1] * 1.2, hc - rad * 0.75)]
            pa.poly(q, (70, 46, 28, 255))


def mug_tex(r, h):
    circ = 2 * math.pi * r; pxf = 14; tw, th = int(circ * pxf), int(h * pxf)
    t = Image.new('RGBA', (tw, th), (236, 170, 34, 255)); d = ImageDraw.Draw(t)
    for y in range(th):                                      # beer: lighter at the top
        k = y / th; d.line([(0, y), (tw, y)], fill=(int(246 - 30 * k), int(196 - 60 * k), int(52 - 20 * k), 255))
    rr = random.Random(3)
    for _ in range(140):                                     # bubbles
        x, y = rr.uniform(0, tw), rr.uniform(th * 0.1, th); s = rr.uniform(2, 6)
        d.ellipse([x - s, y - s, x + s, y + s], outline=(255, 236, 150, 255), width=2)
    for k in range(12):                                      # glass facets
        x = tw * k / 12; d.line([(x, 0), (x, th)], fill=(255, 226, 120, 255), width=3)
    d.rectangle([0, th - 24, tw, th], fill=(214, 220, 214, 255))      # thick glass base
    d.rectangle([0, 0, tw, 10], fill=(250, 246, 230, 255))
    # label facing home (angle -pi/2 -> u = 3/4)
    cx, cy = tw * 0.75, th * 0.5
    d.ellipse([cx - th * 0.36, cy - th * 0.2, cx + th * 0.36, cy + th * 0.2], fill=(26, 52, 118, 255), outline=(250, 250, 250, 255), width=5)
    f = font(th * 0.15, serif=True); bb = d.textbbox((0, 0), 'BEERS', font=f)
    d.text((cx - (bb[0] + bb[2]) / 2, cy - (bb[1] + bb[3]) / 2), 'BEERS', font=f, fill=(250, 250, 250, 255))
    return t


def mug(pa, cx, cy, r, h0, h1):
    cam = pa.cam
    # handle on the left (screen) side, drawn first so the glass covers its inner end
    hx0, hx1 = W(cx - r * 1.0, cy, h0 + (h1 - h0) * 0.78), W(cx - r * 1.75, cy, h0 + (h1 - h0) * 0.5)
    hx2 = W(cx - r * 1.0, cy, h0 + (h1 - h0) * 0.2)
    w = max(3, int(scale_at(cam, hx1) * 2.2))
    pa.d.line([cam.pt(hx0), cam.pt(hx1), cam.pt(hx2)], fill=(214, 220, 214, 255), width=w, joint='curve')
    pa.d.line([cam.pt(hx0), cam.pt(hx1), cam.pt(hx2)], fill=(248, 250, 248, 255), width=max(1, w // 3), joint='curve')
    def top(cx, cy, r, h):
        rr = random.Random(9)
        pa.poly([W(cx + r * math.cos(t), cy + r * math.sin(t), h) for t in np.linspace(0, 2 * math.pi, 48)], (250, 248, 236, 255))
        for t in np.linspace(0, 2 * math.pi, 26, endpoint=False):      # a foam head heaped over the rim
            q = rr.uniform(0.55, 1.05)
            p = W(cx + r * q * math.cos(t), cy + r * q * math.sin(t), h + rr.uniform(0.5, 3.0)); s = scale_at(cam, p); sx, sy = cam.pt(p)
            k = s * rr.uniform(2.2, 3.4)
            pa.d.ellipse([sx - k, sy - k * 0.8, sx + k, sy + k * 0.7], fill=(252, 250, 240, 255), outline=(222, 216, 198, 255))
        for t in np.linspace(math.pi * 1.2, math.pi * 1.8, 4):          # drips
            p0 = W(cx + r * math.cos(t), cy + r * math.sin(t), h); p1 = W(cx + r * math.cos(t), cy + r * math.sin(t), h - rr.uniform(2, 4))
            ww = max(2, int(scale_at(cam, p0) * 1.4)); a, b = cam.pt(p0), cam.pt(p1)
            pa.d.line([a, b], fill=(252, 250, 240, 255), width=ww); pa.d.ellipse([b[0] - ww * 0.6, b[1] - ww * 0.6, b[0] + ww * 0.6, b[1] + ww * 0.6], fill=(252, 250, 240, 255))
    cylinder(pa, cx, cy, r, h0, h1, mug_tex(r, h1 - h0), top, seg=36)


# the chalet, from render.chalet: steel scaffold tower, brown shingles, slide from the balcony's left end
_src = inspect.getsource(R.chalet)
_src = _src.replace('def chalet(', 'def chalet2(')
_src = _src.replace("return P(wdt / 2 - 2, dep / 2 + 4), floor", "return P(-wdt / 2 + 1, dep / 2 + 3), floor")
_src = _src.replace("(176, 62, 44, 255)", "(112, 76, 50, 255)").replace("(120, 44, 34, 255)", "(84, 56, 38, 255)").replace("(140, 46, 34, 255)", "(90, 60, 40, 255)")
_src = _src.replace("fill=(84, 52, 30, 255)", "fill=(150, 154, 160, 255)").replace("fill=(96, 60, 34, 255)", "fill=(130, 134, 140, 255)")
_src = _src.replace("wdt, dep, floor, wallh, roofh = 30, 19, DECK + 35, 12, 9", "wdt, dep, floor, wallh, roofh = 24, 16, DECK + 33, 11, 8")
exec(compile(_src, 'chalet2', 'exec'), R.__dict__)
chalet2 = R.chalet2


def scaffold(pa, cx, cy, face_ang, w, d, h0, h1):
    """a steel scaffold tower like the photo's: four legs, a grid of cross braces"""
    cam = pa.cam; fa = math.radians(face_ang)
    ux, uy = math.cos(fa), -math.sin(fa); nx, ny = -math.sin(fa), -math.cos(fa)
    P = lambda a, b: (cx + ux * a + nx * b, cy + uy * a + ny * b)
    legs = [P(-w / 2, d / 2), P(w / 2, d / 2), P(w / 2, -d / 2), P(-w / 2, -d / 2)]
    col = (170, 174, 180, 255); dark = (120, 124, 130, 255)
    lw = lambda p: max(1, int(scale_at(cam, W(*p, h0)) * 0.7))
    for p in legs[2:]:
        pa.d.line([cam.pt(W(*p, h0)), cam.pt(W(*p, h1))], fill=dark, width=lw(p))
    levels = np.linspace(h0, h1, 6)
    for (pa_, pb) in ((legs[0], legs[1]), (legs[0], legs[3]), (legs[1], legs[2])):
        for k in range(5):
            ha, hb = levels[k], levels[k + 1]
            pa.d.line([cam.pt(W(*pa_, ha)), cam.pt(W(*pb, hb))], fill=dark, width=1)
            pa.d.line([cam.pt(W(*pb, ha)), cam.pt(W(*pa_, hb))], fill=dark, width=1)
            pa.d.line([cam.pt(W(*pa_, hb)), cam.pt(W(*pb, hb))], fill=col, width=1)
    for p in legs[:2]:
        pa.d.line([cam.pt(W(*p, h0)), cam.pt(W(*p, h1))], fill=col, width=lw(p) + 1)


def landmark(pa):
    # centre field: the barrel dead ahead of the batter, the mug in front and to its right, the chalet to the right
    a_m = 0.5
    mpos = polar(fence_r(a_m) + 8, a_m)
    rad, length = 17.5, 26                      # the keg on its side, its round GO BEERS end facing home, right behind the mug
    rb = fence_r(a_m) + 8 + 6.6 + 1.4           # (Ryan: big like 3.0.14, even if the batter only sees part of it)
    hc = DECK + rad
    a_c = 12
    cpos = polar(fence_r(a_c) + 14, a_c)
    # far to near: chalet tower (behind), barrel, slide, mug
    scaffold(pa, cpos[0], cpos[1], a_c, 20, 12, DECK, DECK + 33)
    ben_booth(pa)
    s0, hs = chalet2(pa, cpos[0], cpos[1], a_c)
    barrel(pa, a_m, rb, rad, length, hc)
    m_top = DECK + 15
    end = (mpos[0] + 1.0, mpos[1] + 0.5)
    c1 = polar(fence_r(a_c - 3.6) + 10, a_c - 3.6); c2 = polar(fence_r(a_m + 2.6) + 7, a_m + 2.6)
    pts = R.slide(pa, s0, hs + 0.5, end, m_top + 2.5, ((c1, hs - 6), (c2, m_top + 6)))
    if MASCOT and MASCOT[0] in ('wave', 'standup', 'slide'): bernie_on(pa, MASCOT, pts, s0, hs)
    mug(pa, mpos[0], mpos[1], 6.6, DECK, m_top)
    if MASCOT and MASCOT[0] in ('splash', 'pop'): bernie_on(pa, MASCOT, pts, s0, hs, (mpos, m_top))
    rr = random.Random(41)
    for k in range(0):
        a = GAP[0] + 1.5 + (GAP[1] - GAP[0] - 3) * (k + 0.5) / 14
        if abs(a - a_b) < 5.5: continue
        p = polar(fence_r(a) + 5.5, a)
        put_fan(pa, W(*p, DECK + 0.2), p[0], p[1], rr.randint(0, 10 ** 6), 'front', 0)


# Ben's broadcast booth (the Stadium Builder's "Ben's broadcast booth" stamp, props/booth.png), on a short scaffold on the
# deck to the left of the barrel, facing home plate (Ryan, 3.1.10)
BOOTH_IMG = Image.open('/tmp/claude-0/cs/assets_booth.png').convert('RGBA')
BOOTH_A, BOOTH_W, BOOTH_LIFT, BOOTH_BACK = -4.3, 24.0, 5.0, 20.0


def ben_booth(pa):
    a = BOOTH_A; c = polar(fence_r(a) + BOOTH_BACK, a)
    ra = math.radians(a); ux, uy = math.cos(ra), -math.sin(ra)       # across, square to the line from home
    h = BOOTH_W * BOOTH_IMG.height / BOOTH_IMG.width
    l = (c[0] - ux * BOOTH_W / 2, c[1] - uy * BOOTH_W / 2); r = (c[0] + ux * BOOTH_W / 2, c[1] + uy * BOOTH_W / 2)
    z0 = DECK + BOOTH_LIFT
    scaffold(pa, c[0], c[1] + 0.0, a, BOOTH_W * 0.8, 8, DECK, z0)
    pa.quad_tex(BOOTH_IMG, [W(*l, z0 + h), W(*r, z0 + h), W(*r, z0), W(*l, z0)])


def bernie_on(pa, what, pts, s0, hs, mug_at=None):
    """Bernie Beer at his spot for this frame of the ride (beerguy.py), game-pixel sprite doubled like the fans"""
    import beerguy
    cam = pa.cam
    kind, k = what
    if kind in ('wave', 'standup'):
        p = W(s0[0] + 1.2, s0[1] - 0.6, hs + 0.5)
        im = beerguy.bernie(MASCOT_S, kind if kind == 'wave' else 'standup', face=0)
        ax, ay = im.info['cx'], im.height - 3
    elif kind == 'slide':
        x, y, h = pts[k]
        p = W(x, y, h + 0.4)
        im = beerguy.bernie(MASCOT_S, 'slide', face=-1)
        ax, ay = im.info['cx'], im.info['hip']
    elif kind == 'pop':
        (mx, my), mt = mug_at
        p = W(mx, my, mt + 1.6)
        im = beerguy.bernie(MASCOT_S, 'pop', face=0)
        ax, ay = im.info['cx'], im.info['hip'] - int(round(3.4 * MASCOT_S / 24))
        a = np.array(im); a[int(ay) + 1:, :, 3] = 0; im = Image.fromarray(a)   # waist-deep in the foam
    else:
        (mx, my), mt = mug_at
        p = W(mx, my, mt + 1.2)
        im = beerguy.splash(MASCOT_S, k)
        ax, ay = im.width / 2, im.info['base']
    big = im.resize((im.width * SS, im.height * SS), Image.NEAREST)
    sx, sy = cam.pt(p)
    x0 = int(round(sx / SS - ax)) * SS; y0 = int(round(sy / SS - ay)) * SS
    pa.img.alpha_composite(big, (max(0, x0), max(0, y0)), (max(0, -x0), max(0, -y0)))


MASCOT_S = 17


# ---------------------------------------------------------------- wall ads, scoreboard
ADS = [('BEERS', (26, 52, 118), (250, 250, 250)), ('BRATS', (200, 44, 36), (250, 230, 60)), ('CHEESE', (250, 200, 40), (120, 60, 10)),
       ('CUSTARD', (240, 240, 232), (26, 52, 118)), ('HIT IT HERE', (40, 120, 70), (250, 250, 250)), ('POLKA!', (230, 120, 30), (250, 250, 250)),
       ('KRINGLE', (130, 70, 150), (250, 220, 120)), ('SAUSAGES', (250, 250, 250), (200, 44, 36)), ('LAKE BREEZE', (60, 140, 210), (250, 250, 250))]


def ad_wall_texture(a, b, k, label=None):
    L = math.hypot(b[0] - a[0], b[1] - a[1]); pxf = 12; tw, th = max(8, int(L * pxf)), int(FENCE_H * pxf)
    t = Image.new('RGBA', (tw, th), WALL_BLUE + (255,)); d = ImageDraw.Draw(t)
    d.rectangle([0, 0, tw, int(0.9 * pxf)], fill=WALL_YEL + (255,))
    if label is None:
        txt, bg, fg = ADS[k % len(ADS)]
        m = int(0.8 * pxf)
        d.rectangle([m, int(1.6 * pxf), tw - m, th - int(1.1 * pxf)], fill=bg + (255,), outline=(14, 30, 72, 255), width=3)
        f = font(th * 0.42)
        while d.textbbox((0, 0), txt, font=f)[2] > tw - 4 * m and f.size > 10: f = font(f.size - 4)
        bb = d.textbbox((0, 0), txt, font=f)
        d.text(((tw - (bb[0] + bb[2])) / 2, th * 0.56 - (bb[1] + bb[3]) / 2), txt, font=f, fill=fg + (255,))
    else:
        f = font(th * 0.55); bb = d.textbbox((0, 0), label, font=f)
        d.text(((tw - (bb[0] + bb[2])) / 2, th * 0.56 - (bb[1] + bb[3]) / 2), label, font=f, fill=(250, 250, 250, 255))
    d.rectangle([0, th - int(0.5 * pxf), tw, th], fill=(14, 30, 72, 255))
    return t


def fence(pa):
    cam = pa.cam
    marks = {-45: '315', -25: '377', 0: '402', 20: '377', 40: '315'}
    segs = [(FENCE[i], FENCE[i + 1], -45 + 5 * i) for i in range(len(FENCE) - 1)]
    segs.sort(key=lambda s: -cam.depth(W((s[0][0] + s[1][0]) / 2, (s[0][1] + s[1][1]) / 2, 5)))
    for a, b, ang in segs:
        tex = ad_wall_texture(a, b, ang // 5 + 9, marks.get(ang))
        pa.quad_tex(tex, [W(*a, FENCE_H), W(*b, FENCE_H), W(*b, 0), W(*a, 0)])
    for sd in (-1, 1):
        p = FENCE[0] if sd < 0 else FENCE[-1]
        pa.d.line([cam.pt(W(*p, 0)), cam.pt(W(*p, 75))], fill=(240, 210, 40, 255), width=max(2, int(scale_at(cam, W(*p, 0)) * 1.4)))


def board_tex(w, h):
    pxf = 12; tw, th = int(w * pxf), int(h * pxf)
    t = Image.new('RGBA', (tw, th), (24, 26, 30, 255)); d = ImageDraw.Draw(t)
    d.rectangle([0, 0, tw - 1, th - 1], outline=(200, 160, 40, 255), width=8)
    d.rectangle([0, 0, tw, th * 0.24], fill=(26, 52, 118, 255))
    f = font(th * 0.16, serif=True); bb = d.textbbox((0, 0), 'COUNTY STADIUM', font=f)
    d.text(((tw - (bb[0] + bb[2])) / 2, th * 0.12 - (bb[1] + bb[3]) / 2), 'COUNTY STADIUM', font=f, fill=(250, 200, 40, 255))
    # a lit "video" panel and the line score
    d.rectangle([tw * 0.05, th * 0.32, tw * 0.42, th * 0.9], fill=(40, 90, 150, 255), outline=(10, 10, 10, 255), width=4)
    fb = font(th * 0.14); bb = d.textbbox((0, 0), 'BEERS!', font=fb)
    d.text((tw * 0.235 - (bb[0] + bb[2]) / 2, th * 0.61 - (bb[1] + bb[3]) / 2), 'BEERS!', font=fb, fill=(250, 250, 250, 255))
    fl = font(th * 0.09)
    for row, name in enumerate(('VISITORS', 'BEERS')):
        y = th * (0.38 + 0.2 * row)
        d.text((tw * 0.47, y), name, font=fl, fill=(250, 200, 40, 255))
        for k in range(9):
            x = tw * (0.66 + 0.035 * k)
            d.rectangle([x, y, x + tw * 0.026, y + th * 0.11], fill=(12, 12, 14, 255))
    d.text((tw * 0.47, th * 0.78), 'BALL  STRIKE  OUT', font=fl, fill=(250, 250, 250, 255))
    return t


def scoreboard(pa):
    a0, a1 = BOARD
    r = lambda a: fence_r(a) + 7 + BL_ROWS * BL_DEPTH + 2
    p0, p1 = polar(r(a0), a0), polar(r(a1), a1)
    hb, ht = BL_BASE + BL_ROWS * BL_RISE - 10, BL_BASE + BL_ROWS * BL_RISE + 18
    cam = pa.cam
    for t in (0.15, 0.85):     # posts
        p = (p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t)
        pa.d.line([cam.pt(W(*p, 0)), cam.pt(W(*p, hb))], fill=(70, 70, 76, 255), width=max(2, int(scale_at(cam, W(*p, hb)) * 2)))
    L = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    pa.quad_tex(board_tex(L, ht - hb), [W(*p0, ht), W(*p1, ht), W(*p1, hb), W(*p0, hb)])


def scene_paint(cam_name):
    cam = Cam(cam_name); pa = Painter(cam)
    R.backdrop(pa)
    scoreboard(pa)
    grandstands(pa)
    bleachers(pa)
    deck(pa)
    landmark(pa)
    fence(pa)
    return pa.img


if __name__ == '__main__':
    for n in sys.argv[1:] or ('over', 'bat'):
        im = scene_paint(n).convert('RGB')
        im.save(f'raw2_{n}.png')
        im.resize((CAMS[n]['w'], CAMS[n]['h']), Image.BOX).save(f'out2_{n}.png')
