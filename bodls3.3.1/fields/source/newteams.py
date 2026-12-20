"""BODLS 3.1.7: six new teams in place of the Pet Rocks and five MLB teams.

newteams.py <plain tree P> <tree T> <logos dir>

P is the plain game decompiled (used only to read the MLB teams' original pictures),
T is the Fields tree to change. Run once on a fresh tree (it refuses to run twice).
Changes: team names (scr266), cities (scr265), colour rows (scr285 / global597), the announcer
skip list (two places in baseball.scu), and 25 picture sets (logos, tiles, badges, name/city plates, banners).
"""
import sys, os, re, glob, pickle, collections
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

P, T, LOGOS = sys.argv[1:4]
HERE = os.path.dirname(os.path.abspath(__file__))
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'

# id: MLB slot replaced; colors: (main, second) in the game's kid-team colours 1 red 2 blue 3 yellow 4 green
# 5 purple 6 orange 7 pink 8 white 9 black; uni: global597 [7..10] = cap, trim, away shirt, home shirt
# (101+ are the MLB shades: 105 navy, 108 gold). icon: crop (fractions) used for the small pictures.
TEAMS = [
    dict(id=123, key='flippy_floppy_penguins', bg=5, city='Flippy Floppy', name='Penguins', colors=(5, 8), uni=(5, 8, 8, 5),
         icon=(0.20, 0.20, 0.80, 1.0), was='Arizona Diamondbacks'),
    dict(id=130, key='goofy_goobers', bg=3, city='Goofy', name='Goobers', colors=(3, 5), uni=(3, 5, 8, 3), was='Cleveland Indians'),
    dict(id=131, key='magic_bats', bg=16, city='Magic', name='Bats', colors=(5, 3), uni=(5, 3, 8, 5), was='Colorado Rockies'),
    dict(id=132, key='guangdong_tigers', bg=1, city='Guangdong', name='Tigers', colors=(1, 3), uni=(1, 3, 8, 1),
         icon=(0.06, 0.30, 0.80, 1.0), was='Pet Rocks (Detroit Tigers slot)'),
    dict(id=133, key='dreidel_ducks', bg=6, city='Dreidel', name='Ducks', colors=(3, 2), uni=(108, 105, 8, 108), was='Florida Marlins'),
    dict(id=142, key='the_feud', bg=4, city='The', name='Feud', colors=(4, 8), uni=(4, 8, 8, 4), was='Oakland Athletics'),
    # 3.1.9. Picker colours: 25 is the game's own brown shirt (MLB shade), cap green. Uniform 126 = brown (new, see BROWN)
    dict(id=135, key='moldy_trees', bg=4, city='Moldy', name='Trees', colors=(25, 4), uni=(126, 4, 8, 126),
         icon=(0.0, 0.0, 1.0, 0.62), was='Kansas City Royals'),
    dict(id=140, key='frickbear_funtimes', icon_key='frickbear_funtimes_mini', bg=9, city='Frickbear', name='Funtimes', colors=(9, 8), uni=(9, 8, 8, 9),
         was='New York Yankees'),
    # 3.1.11
    dict(id=144, key='average_joes', bg=6, city='Average', name="Joe's", colors=(1, 6), uni=(1, 6, 8, 1),
         icon=(0.0, 0.0, 1.0, 0.46), was='Pittsburgh Pirates'),
    # 3.1.12. Dingers: navy (picker shirt 21 = the Yankees' navy, uniform 105) and plain yellow; the face (icon_key)
    # goes on every small picture and on the team-select division logo (big_icon)
    dict(id=147, key='delvecchio_dingers', icon_key='delvecchio_dingers_face', bg=2, city='Delvecchio', name='Dingers',
         colors=(21, 3), uni=(105, 3, 8, 105), was='Seattle Mariners'),
    # Otters: picker shirt 35 = the game's grey, cap 46 = the Mariners' teal; uniform cap/trim 106 teal, home shirt 125 grey
    dict(id=150, key='rainbow_river_otters', icon_key='rainbow_river_otters_icon', big_icon=True, bg=14, city='Rainbow', name='River Otters',
         colors=(35, 46), uni=(106, 106, 8, 125), was='Texas Rangers'),
    dict(id=145, key='lucky_duckies', bg=4, city='Lucky', name='Duckies', colors=(4, 3), uni=(4, 3, 8, 4), was='San Diego Padres'),
]
# ONLY=144,... (environment): add just these teams to a tree that already has the earlier ones (3.1.11 builds on 3.1.10)
ONLY = {int(x) for x in os.environ.get('ONLY', '').split(',') if x}
if ONLY: TEAMS = [t for t in TEAMS if t['id'] in ONLY]
# a new uniform colour code for the Moldy Trees: 126 = brown, a 4-shade ramp in palette slots 116-119 of image 636
# (the MLB shades 101-125 use slots 16-115 there; scr274 maps a code to its slot)
BROWN = [(84, 50, 22), (110, 66, 30), (136, 82, 38), (165, 100, 47)]
AL = {130, 132, 142, 135, 140, 147, 150}     # 144 Pittsburgh is NL
TILE = {150: (154, 2), 147: (154, 1), 145: (155, 2), 144: (155, 9), 135: (154, 7), 140: (154, 11), 130: (154, 4), 132: (154, 6), 142: (154, 3), 131: (155, 0), 123: (155, 1), 133: (155, 15)}
BIG = {150: (299, 3), 147: (299, 2), 145: (302, 3), 144: (303, 4), 135: (300, 3), 140: (301, 2), 142: (299, 1), 130: (300, 1), 132: (300, 2), 123: (302, 0), 131: (302, 1), 133: (304, 1)}
TR = 5          # see-through colour index in every set


def rd(p): return open(p, encoding='utf-8', newline='').read()
def wr(p, s): open(p, 'w', encoding='utf-8', newline='').write(s)


def setdir(tree, n):
    d = [x for x in glob.glob(f'{tree}/*/image{n}') if os.path.isdir(x)]
    assert len(d) == 1, (n, d)
    return d[0]


def frame_path(tree, n, f): return os.path.join(setdir(tree, n), f'{f:04d}.bmp')


ALLOWED = {}


def allowed(n):
    if n in ALLOWED:
        return ALLOWED[n]
    """palette and the colour indices this picture set already uses (so new art stays inside its colours)"""
    used = set()
    for tree in (P, T):
        for f in glob.glob(setdir(tree, n) + '/*.bmp'):
            used |= set(np.unique(np.array(Image.open(f))).tolist())
    pal = Image.open(sorted(glob.glob(setdir(T, n) + '/*.bmp'))[0]).getpalette()
    rgbs = os.path.join(setdir(T, n), 'RGBS.bin')
    if os.path.exists(rgbs):
        pal = list(open(rgbs, 'rb').read())
    used.discard(TR)
    idx = sorted(used)
    return pal, idx


def quant(rgba, pal, idx, bgidx=None):
    a = np.array(rgba.convert('RGBA')).astype(np.int32)
    cols = np.array([pal[3 * i:3 * i + 3] for i in idx], np.int32)
    rgb = a[..., :3].reshape(-1, 1, 3)
    w = np.array([3, 4, 2], np.int32)
    out = np.empty(rgb.shape[0], np.uint8)
    for s in range(0, rgb.shape[0], 20000):
        d = (((rgb[s:s + 20000] - cols[None]) ** 2) * w).sum(-1)
        out[s:s + 20000] = np.array(idx, np.uint8)[d.argmin(1)]
    out = out.reshape(a.shape[:2])
    out[a[..., 3] < 128] = TR if bgidx is None else bgidx
    return out


def save(n, f, arr, like):
    """write frame f of set n with the palette of the bmp it replaces"""
    p = frame_path(T, n, f)
    im = Image.fromarray(arr.astype(np.uint8), 'P')
    im.putpalette(Image.open(p if os.path.exists(p) else like).getpalette())
    im.save(p)


def fit(logo, w, h):
    lg = logo.copy()
    s = min(w / lg.width, h / lg.height)
    return lg.resize((max(1, round(lg.width * s)), max(1, round(lg.height * s))), Image.LANCZOS)


def over(bg_rgb, size, logo, box, mask=None):
    """logo fitted into box (x0,y0,x1,y1), centred, over a flat colour; returns RGBA"""
    c = Image.new('RGBA', size, tuple(bg_rgb) + (255,))
    lg = fit(logo, box[2] - box[0], box[3] - box[1])
    c.alpha_composite(lg, (box[0] + (box[2] - box[0] - lg.width) // 2, box[1] + (box[3] - box[1] - lg.height) // 2))
    return c


def transparent_fit(logo, size, pad=1):
    c = Image.new('RGBA', size, (0, 0, 0, 0))
    lg = fit(logo, size[0] - 2 * pad, size[1] - 2 * pad)
    c.alpha_composite(lg, ((size[0] - lg.width) // 2, (size[1] - lg.height) // 2))
    return c


BGIMG = {**{k: 1102 + k for k in range(1, 11)}, 11: 1115, 12: 1113, 13: 1114, 14: 1116, 15: 1117, 16: 1118, 17: 1119, 18: 1120}


def disc_frame(n, f, logo, bg=None, tid=None):
    """circle pictures (round logo in a ring): repaint the inside of the ring and put the logo in it"""
    src = np.array(Image.open(frame_path(P, n, f)))
    pal, idx = allowed(n)
    if bg:      # the round badges: the game shows them with a screen palette, measured from screenshots of the 24 MLB badges
        import json
        meas = {int(k): v for k, v in json.load(open(os.path.join(HERE, 'badge_palette.json'))).items()}
        per = json.load(open(os.path.join(HERE, 'badge_palettes.json')))   # measured on this team's own badge spot (differs from MLB at 32 indices)
        if tid is not None:     # the six measured new-team badges all agree, so later teams use the first one's
            meas = {int(k): v for k, v in per.get(str(tid), per[sorted(per)[0]]).items()}
        pal = [0] * 768
        for k, v in meas.items(): pal[3 * k:3 * k + 3] = v
        idx = sorted(k for k in meas if k != TR)
    h, w = src.shape
    cy, cx = (h - 1) / 2, (w - 1) / 2
    yy, xx = np.mgrid[0:h, 0:w]
    rad = np.sqrt((yy - cy) ** 2 + (xx - cx) ** 2)
    R0 = min(w, h) / 2
    cnt = collections.Counter()
    for g in glob.glob(setdir(P, n) + '/*.bmp'):
        o = np.array(Image.open(g))
        if o.shape != src.shape: continue
        cnt.update(o[(rad > 0.55 * R0) & (rad < 0.72 * R0)].tolist())
    disc_idx = int(cnt.most_common(1)[0][0])
    r = rr = 0.55 * R0
    while rr < R0:
        ring = src[(rad >= rr) & (rad < rr + 1)]
        if (ring == disc_idx).mean() < 0.5 and rr > 0.7 * R0: break
        r = rr + 0.5; rr += 1
    yy, xx = np.mgrid[0:h, 0:w]
    inside = (yy - cy) ** 2 + (xx - cx) ** 2 <= r * r
    side = int(r * 2 * 0.80)
    c = over(pal[3 * disc_idx:3 * disc_idx + 3], (w, h), logo,
             (int(cx - side / 2), int(cy - side / 2), int(cx + side / 2) + 1, int(cy + side / 2) + 1))
    q = quant(c, pal, idx)
    out = src.copy()
    out[inside] = q[inside]
    # clear bits of the old logo that poked out past the disc: outside it, keep only the ring's own colours
    ringc = collections.Counter()
    for g in glob.glob(setdir(P, n) + '/*.bmp'):
        o = np.array(Image.open(g))
        if o.shape == src.shape: ringc.update(o[(rad > r + 1)].tolist())
    keep = {c for c, _ in ringc.most_common(6)} | {TR}
    for k in range(int(r), int(np.ceil(rad.max())) + 1):
        band = (rad >= k) & (rad < k + 1) & ~inside
        if not band.any(): continue
        vals = out[band]
        mode = collections.Counter(vals.tolist()).most_common(1)[0][0]
        bad = band & ~np.isin(out, list(keep))
        out[bad] = mode if mode in keep else disc_idx
    return out


def tile_frame(n, f, logo):
    src = np.array(Image.open(frame_path(P, n, f)))
    pal, idx = allowed(n)
    h, w = src.shape
    tan = collections.Counter(src[src != TR].tolist()).most_common(1)[0][0]
    c = over(pal[3 * tan:3 * tan + 3], (w, h), logo, (4, 4, w - 4, h - 4))
    q = quant(c, pal, idx)
    out = np.where(src == TR, TR, q)
    return out


def text_mask(text, W, H, squeeze_min=0.62):
    if not text: return np.zeros((H, W), bool)     # no city (Ryan: "Magic Bats", not "The Magic Bats")
    if text.isupper(): squeeze_min = 0.42     # city banners are tall and narrow
    """white text filling a W x H frame (left aligned, like the builder's): height first, then squeezed/shrunk to fit"""
    size = 200
    f = ImageFont.truetype(FONT, size)
    b = f.getbbox(text)
    im = Image.new('L', (b[2] - b[0] + 4, b[3] - b[1] + 4), 0)
    ImageDraw.Draw(im).text((2 - b[0], 2 - b[1]), text, font=f, fill=255)
    bb = im.getbbox(); im = im.crop(bb)
    s = H / im.height
    tw = im.width * s
    if tw > W:
        sq = W / tw
        if sq < squeeze_min:            # too long: shrink the whole word, then squeeze the rest
            s *= sq / squeeze_min; sq = squeeze_min
        nw, nh = max(1, int(im.width * s * sq)), max(1, int(im.height * s))
    else:
        nw, nh = max(1, int(round(tw))), H
    im = im.resize((min(nw, W), min(nh, H)), Image.LANCZOS)
    m = np.zeros((H, W), bool)
    y0 = (H - im.height) // 2
    m[y0:y0 + im.height, :im.width] = np.array(im) >= 128
    return m


def strip_pair(fill_set, outline_set, f, text):
    """name/city banners: a filled copy and an outline copy one pixel bigger all round, same sizes as before"""
    W, H = Image.open(frame_path(P, fill_set, f)).size
    m = text_mask(text, W, H)
    fill = np.where(m, 244, TR)
    big = np.zeros((H + 2, W + 2), bool); big[1:-1, 1:-1] = m
    dil = np.array(Image.fromarray(big.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 0
    W2, H2 = Image.open(frame_path(P, outline_set, f)).size
    ol = np.full((H2, W2), TR, np.uint8)
    edge = dil & ~big
    ol[:min(H2, H + 2), :min(W2, W + 2)][edge[:H2, :W2]] = 244
    save(fill_set, f, fill, frame_path(P, fill_set, f))
    save(outline_set, f, ol, frame_path(P, outline_set, f))


ATLAS = pickle.load(open(os.path.join(HERE, 'atlas.pkl'), 'rb'))


def glyph(ch):
    """one plate letter: its own columns plus one column of black outline each side"""
    if ch == 'J':       # no J on the game's plates: a mirrored L (block letters, so it reads as J)
        return glyph('L')[:, ::-1].copy()
    if ch == "'":       # the game's plates have no apostrophe: a small one drawn in their style
        i = glyph('I'); ink = i[10, 1]
        g = np.full((i.shape[0], 4), TR, np.uint8)
        for y, row in enumerate(['####', '#oo#', '#oo#', '#o##', '##..']):
            g[7 + y] = [0 if c == '#' else ink if c == 'o' else TR for c in row]
        return g
    WH = {172, 173, 244, 255, 15, 16}
    best = []
    for g in ATLAS[ch]:
        g = g[:28]
        wc = np.where(np.isin(g, list(WH)).any(0))[0]
        if len(wc): best.append((wc[-1] - wc[0], g, wc))
    widths = collections.Counter(b[0] for b in best).most_common(1)[0][0]
    _, g, wc = [b for b in best if b[0] == widths][0]
    ink = ((g != TR) & (g != 0)).any(0)
    x0, x1 = wc[0], wc[-1]
    while x0 > 0 and ink[x0 - 1] and x0 > wc[0] - 2: x0 -= 1
    while x1 < g.shape[1] - 1 and ink[x1 + 1] and x1 < wc[-1] + 2: x1 += 1
    g = g[:, max(x0 - 1, 0):x1 + 2]
    ink = ((g != TR) & (g != 0)).any(0)
    while g.shape[1] > 3 and not ink[0] and not ink[1]: g = g[:, 1:]; ink = ink[1:]
    while g.shape[1] > 3 and not ink[-1] and not ink[-2]: g = g[:, :-1]; ink = ink[:-1]
    return g


def plate_text(text, maxw):
    """compose plate lettering from the game's own plate letters (purple copy: see-through background)"""
    H = 28
    if not text.strip(): return np.full((H, 0), TR, np.uint8)
    words = []
    for w in text.upper().split(' '):
        words.append(np.concatenate([glyph(c) for c in w], 1))
    gap = np.full((H, 4), TR, np.uint8)
    parts = []
    for i, w in enumerate(words):
        if i: parts.append(gap)
        parts.append(w)
    a = np.concatenate(parts, 1)
    # too wide: first drop columns that repeat the column next to them (thick strokes), spread along the word
    while a.shape[1] > maxw:
        dup = [x for x in range(1, a.shape[1]) if (a[:, x] == a[:, x - 1]).all() and (a[:, x] != TR).any()]
        if not dup: break
        need = a.shape[1] - maxw
        pick = [dup[int(i)] for i in np.linspace(0, len(dup) - 1, min(need, len(dup)))]
        a = np.delete(a, sorted(set(pick)), 1)
    if a.shape[1] > maxw:
        keep = np.linspace(0, a.shape[1] - 1, maxw).round().astype(int)
        a = a[:, keep]
    return a


def plate(green_set, purple_set, f, text, copy_from=None):
    for n, green in ((green_set, True), (purple_set, False)):
        src = np.array(Image.open(frame_path(P, n, f)))
        h, w = src.shape
        if copy_from:
            out = np.array(Image.open(copy_from[green]))
        else:
            txt = plate_text(text, w - 8)
            purple_src = np.array(Image.open(frame_path(P, purple_set, f)))
            bgmask = purple_src == TR             # plate background (everything but the old lettering)
            if green:
                fillc = collections.Counter(src[bgmask & (src != TR)].tolist()).most_common(1)[0][0]
                out = src.copy(); out[~bgmask] = fillc
                out[3:h - 3, 6:w - 6] = fillc
            else:
                out = np.full_like(src, TR)
            x0 = (w - txt.shape[1]) // 2
            region = out[:, x0:x0 + txt.shape[1]]
            region[txt != TR] = txt[txt != TR]
        save(n, f, out, frame_path(P, n, f))


SHARED = [(154, 155), (1063, 1064)]     # sets the game draws with one palette (the first set's)


def prepare_palette(group, art):
    """sets with their own palette: give the new teams' colours the palette slots no other picture uses.
    group: [(set, frames being replaced)], all sharing one palette"""
    d0 = setdir(T, group[0][0]); rgbs0 = os.path.join(d0, 'RGBS.bin')
    if not os.path.exists(rgbs0): return
    pal = list(open(rgbs0, 'rb').read())
    used = set(range(10)) | set(range(246, 256)) | {TR}
    for n, frames in group:
        d = setdir(T, n)
        for g in glob.glob(d + '/*.bmp'):
            if int(os.path.basename(g)[:4]) in frames: continue
            used |= set(np.unique(np.array(Image.open(g))).tolist())
        # colours of the old pictures' templates we keep (tile tan, ring, disc) are in the frames being replaced too
        for f in frames:
            src = np.array(Image.open(frame_path(P, n, f)))
            border = np.concatenate([src[:3].ravel(), src[-3:].ravel(), src[:, :3].ravel(), src[:, -3:].ravel()])
            used |= set(np.unique(border).tolist())
    free = [i for i in range(10, 246) if i not in used]
    if len(free) >= 8:
        tiles = []
        for im in art:
            t = im.copy(); t.thumbnail((96, 96))
            bg = Image.new('RGBA', t.size, (0, 0, 0, 0)); bg.alpha_composite(t); tiles.append(bg)
        W = sum(t.width for t in tiles); H = max(t.height for t in tiles)
        sheet = Image.new('RGBA', (W, H), (0, 0, 0, 0)); x = 0
        for t in tiles: sheet.alpha_composite(t, (x, 0)); x += t.width
        a = np.array(sheet); px = a[a[..., 3] >= 128][:, :3]
        sample = Image.fromarray(px.reshape(1, -1, 3).astype(np.uint8), 'RGB')
        q = sample.quantize(colors=len(free), method=Image.Quantize.MEDIANCUT)
        qp = q.getpalette(); ncol = len(np.unique(np.array(q)))
        for k, i in enumerate(free[:ncol]):
            pal[3 * i:3 * i + 3] = qp[3 * k:3 * k + 3]
        free = free[:ncol]
    for n, _ in group:
        d = setdir(T, n); rgbs = os.path.join(d, 'RGBS.bin')
        if os.path.exists(rgbs): open(rgbs, 'wb').write(bytes(pal))
        for g in glob.glob(d + '/*.bmp'):
            im = Image.open(g); im.putpalette(pal); im.save(g)
        ALLOWED[n] = (pal, sorted((used - {TR} - set(range(10)) - set(range(246, 256))) | set(free)))
    print(f'  sets {[n for n, _ in group]}: {len(free)} palette slots for the new colours')


def d1543(base, tid):
    """image1543 (team-page disc) is picked by colour row [6] - 31, not by team id (Yankees 19, Mets 18, Mariners 30)"""
    return int(re.search(r'array-assign-row global597 %d \[([0-9 ]+)\]' % tid, base).group(1).split()[6]) - 31


def main():
    base = rd(os.path.join(T, 'baseball.scu'))
    if ('Frickbear' in base) != bool(ONLY):
        raise SystemExit('already applied' if not ONLY else 'ONLY needs a tree that already has the earlier teams')
    logos = {t['key']: Image.open(os.path.join(LOGOS, t['key'] + '_cut.png')).convert('RGBA') for t in TEAMS}
    icons = {}
    for t in TEAMS:
        lg = logos[t['key']]
        if 'icon_key' in t:
            lg = Image.open(os.path.join(LOGOS, t['icon_key'] + '_cut.png')).convert('RGBA')
        if 'icon' in t:
            x0, y0, x1, y1 = t['icon']
            lg = lg.crop((int(x0 * lg.width), int(y0 * lg.height), int(x1 * lg.width), int(y1 * lg.height)))
            lg = lg.crop(lg.getbbox())
        icons[t['key']] = lg

    # ---- scripts -------------------------------------------------------------------------------------
    for t in TEAMS:
        tid = t['id']
        # team name (scr266)
        pat = re.compile(r'(\n        %d \{\n            assign-string local2 ")([^"]*)(")' % tid)
        m = [mm for mm in pat.finditer(base)]
        # scr266 is the second script with that case number (scr265 has cities 22-51)
        s266 = base.index('script scr266@266 {')
        hits = [mm for mm in m if mm.start() > s266]
        assert hits, tid
        mm = hits[0]
        base = base[:mm.start(2)] + t['name'] + base[mm.end(2):]
        # city (scr265, case id-100)
        s265 = base.index('script scr265@265 {'); e265 = base.index('script scr266@266 {')
        pat = re.compile(r'(\n        %d \{\n            assign-string local2 ")([^"]*)(")' % (tid - 100))
        mm = pat.search(base, s265, e265)
        assert mm, tid
        base = base[:mm.start(2)] + t['city'] + base[mm.end(2):]
        # colours (scr285)
        pat = re.compile(r'array-assign-row global597 %d \[([0-9 ]+)\]' % tid)
        mm = pat.search(base); row = list(map(int, mm.group(1).split()))
        row[3] = t['bg']; row[4], row[5] = t['colors']; row[7:11] = t['uni']
        base = base[:mm.start(1)] + ' '.join(map(str, row)) + base[mm.end(1):]
    # announcer: don't say the old MLB team's name
    old = 'local1 != 125 && local1 != 128 && local1 != 132 && local1 != 137 && local1 != 139 && local1 != 146 && local1 != 149'
    # (3.2.1+: announcerrevert.py took every skip out, Ryan: old names are fine, announcer is off online -> nothing to add)
    reverted = base.count(old) == 0 and base.count(old.replace('local1', 'local0')) == 0
    assert reverted or (base.count(old) == 1 and base.count(old.replace('local1', 'local0')) == 1)
    extra = [t['id'] for t in TEAMS if t['id'] != 132]
    for v in (() if reverted else ('local1', 'local0')):
        o = old.replace('local1', v)
        if ONLY:    # after the earlier teams' additions
            o = re.search(re.escape(o) + r'( && %s != \d+)*' % v, base).group(0)
        base = base.replace(o, o + ''.join(f' && {v} != {i}' for i in extra))
    # brown uniform code 126
    old = '        125 {\n            local1 = 1112\n        }\n'
    assert base.count(old) == 1
    if '        126 {\n            local1 = 1116\n' in base: old = None     # already there (ONLY)
    if old: base = base.replace(old, old + '        126 {\n            local1 = 1116\n        }\n')
    im = Image.open(os.path.join(T, 'miscresources', 'image636.bmp')); pal = im.getpalette()
    for k, c in enumerate(BROWN): pal[3 * (116 + k):3 * (116 + k) + 3] = c
    im.putpalette(pal); im.save(os.path.join(T, 'miscresources', 'image636.bmp'))
    wr(os.path.join(T, 'baseball.scu'), base)

    # ---- pictures ------------------------------------------------------------------------------------
    jobs = collections.defaultdict(lambda: ([], []))
    for t in TEAMS:
        tid, key = t['id'], t['key']
        al = tid in AL
        li = int(re.search(r'array-assign-row global597 %d \[(\d+)' % tid, base).group(1)) - 1
        for n, f, art in [(1063, tid - 122, logos[key]), (1377, tid - 122, icons[key]), (644, tid - 122, icons[key]),
                          (1543, d1543(base, tid), icons[key]), (*TILE[tid], icons[key]), (*BIG[tid], icons[key] if t.get('big_icon') else logos[key])]:
            jobs[n][0].append(f); jobs[n][1].append(art)
    done = set()
    for n in sorted(jobs):
        if n in done: continue
        grp = next((g for g in SHARED if n in g), (n,))
        group = [(m, set(jobs[m][0]) if m in jobs else set()) for m in grp]
        art = [im for m in grp if m in jobs for im in jobs[m][1]]
        prepare_palette(group, art)
        done |= set(grp)
    for t in TEAMS:
        tid, key = t['id'], t['key']
        logo, icon = logos[key], icons[key]
        alpha = tid - 122
        al = tid in AL
        li = int(re.search(r'array-assign-row global597 %d \[(\d+)' % tid, base).group(1)) - 1
        # alphabetical sets: big team logo + its outline, small logos
        for n, kind in ((1063, 'logo'), (1377, 'icon'), (644, 'icon')):
            pal, idx = allowed(n)
            W, H = Image.open(frame_path(P, n, alpha)).size
            c = transparent_fit(logo if kind == 'logo' else icon, (W, H), pad=0 if n == 644 else 1)
            q = quant(c, pal, idx)
            save(n, alpha, q, frame_path(P, n, alpha))
            if n == 1063:
                m = q != TR
                W2, H2 = Image.open(frame_path(P, 1064, alpha)).size
                big = np.zeros((H + 2, W + 2), bool); big[1:-1, 1:-1] = m
                dil = np.array(Image.fromarray(big.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 0
                ol = np.full((H2, W2), TR, np.uint8)
                e = (dil & ~big)[:H2, :W2]
                ol[:e.shape[0], :e.shape[1]][e] = 15
                save(1064, alpha, ol, frame_path(P, 1064, alpha))
        a15 = d1543(base, tid); save(1543, a15, disc_frame(1543, a15, icon), frame_path(P, 1543, a15))
        # league tiles and badges
        n, f = TILE[tid]
        save(n, f, tile_frame(n, f, icon), frame_path(P, n, f))
        n, f = (157 if al else 160) + li // 6, li % 6
        save(n, f, disc_frame(n, f, icon, t['bg'], tid), frame_path(P, n, f))
        # division logos (team select)
        n, f = BIG[tid]
        pal, idx = allowed(n)
        W, H = Image.open(frame_path(P, n, f)).size
        save(n, f, quant(transparent_fit(icon if t.get('big_icon') else logo, (W, H)), pal, idx), frame_path(P, n, f))
        # name plates and banners
        gn, pn = (146 if al else 149) + li // 6, (315 if al else 318) + li // 6
        gc, pc = (138 if al else 141) + li // 5, (307 if al else 310) + li // 5
        if t['name'] == 'Tigers':     # the original Tigers lettering
            plate(gn, pn, li % 6, None, copy_from={True: frame_path(P, gn, li % 6), False: frame_path(P, pn, li % 6)})
            for n in (1069, 1070):
                a = np.array(Image.open(frame_path(P, n, alpha))); save(n, alpha, a, frame_path(P, n, alpha))
        else:
            plate(gn, pn, li % 6, t['name'])
            strip_pair(1069, 1070, alpha, t['name'].lower())
        plate(gc, pc, li % 5, t['city'])
        strip_pair(1067, 1068, alpha, t['city'].upper())
        print('done', tid, t['city'], t['name'])


if __name__ == '__main__':
    main()
