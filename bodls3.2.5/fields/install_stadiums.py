#!/usr/bin/env python3
"""Installs every .stadium in the stadiums folder into the Fields copy of Backyard Baseball 2001 as new
field slots (14, 15, 16, ...), selectable offline (Choose a Field) and online (the challenge room arrows).
Slots 0-9 are the game's own ten fields; 10-13 are the copy's own parks (the Sandlot, the Backyard lot, the
Polo Grounds, Fenway Park).

Runs from install_stadiums.bat. Needs only Python 3 and baller (the Backyard modding tool, included). It
works from <copy>\\_fields_workspace, a one-time extraction of the copy's game files (about 850 MB), and
rebuilds the copy's baseball 2001.he0, .(a), .(b) and .he9 each time. Run it again whenever you add or
remove a .stadium.

Slots go in alphabetical order of the .stadium file names, so two players with the same stadiums folder get
the same slots. Both players need the same set to play each other online (fields.txt shows a check code).
"""
import hashlib, io, json, os, pathlib, re, shutil, struct, subprocess, sys, wave, zipfile

HERE = pathlib.Path(__file__).resolve().parent
FIRST_SLOT, MAX_SLOT = 14, 63
# the game's own fields' crowd ambience and first ground-bounce sound (SetFieldVars)
AMBIENCE = {0: 1435, 1: 1434, 2: 1433, 3: 1434, 4: 1522, 5: 1529, 6: 1434, 7: 2097, 8: 1515, 9: 2096}
GROUND_SOUNDS = {2: 2022, 7: 2022, 9: 2093}
CROWD_SOUND_BASE = 4290             # a stadium's own crowd loop (crowd_audio): sound 4290 + slot, past the game's last sound (4281)
IMG_BASE = 1600                      # new pictures: 1600 + 10 * (slot - 10) + kind
# the copy's own parks in slots 10-13 (built into the copy's game files; the installer keeps their menu text)
PARKS = [(10, 'The Sandlot', 'A worn-out little league field known for its crazy hops.'),
         (11, 'Backyard Lot', 'A mowed backyard with a house, a giant oak and a garden.  Right field past the house is wide open.'),
         (12, 'Polo Grounds', 'Short down the lines and a long, long way to the clubhouse in center field.'),
         (13, 'Fenway Park', "Boston's old ballpark.  Fly balls to left field have to clear the Green Monster.")]
KINDS = ['batview', 'overhead', 'strategy', 'tmiA', 'tmiB', 'select', 'matchup_bg', 'scoreview_norm', 'scoreview_long']
# where each kind lives in the game, and the stock picture whose resource block it copies
WHERE = {'batview': ('miscresources', 288), 'overhead': ('ovresources', 485), 'strategy': ('strat-res', 1001),
         'tmiA': ('tmi-res', 1131), 'tmiB': ('tmi-res', 1121), 'select': ('miscres2', 172),
         'matchup_bg': ('miscresources', 286), 'scoreview_norm': ('scorview', 1309), 'scoreview_long': ('scorview', 1308)}
STOCK_FALLBACK = {'strategy': 997, 'tmiA': 1132, 'tmiB': 1122, 'select': 173, 'matchup_bg': 286, 'scoreview_norm': 1309, 'scoreview_long': 1308}
ACTOR_DEFAULT = [376, 83, 175, 85, 258, 70, 160, 317, 80]
# default outfield spots by fielder shift, and how far out each sits as a share of the distance to the wall
# at the standard parks (median of Dirt Yards, Playground Commons, Cement Gardens, Big City, Super Colossal Dome,
# Parks Dept. #2): new parks get their outfielders the same share of the way to their own wall
SPOTS = {-4: [(-820, 1800), (-350, 2500), (550, 2350)], -3: [(-732, 2200), (0, 2500), (732, 2200)], -2: [(-550, 2350), (480, 2400), (1000, 1700)],
         -1: [(-850, 1600), (-550, 2200), (550, 2100)], 1: [(-550, 2100), (550, 2200), (850, 1600)], 2: [(-700, 1400), (-300, 1750), (440, 1560)],
         3: [(-550, 1700), (0, 1900), (550, 1700)], 4: [(-440, 1560), (300, 1750), (700, 1400)], 0: [(-732, 1900), (0, 2300), (732, 1900)]}
RATIO = json.loads((HERE / 'fielder_ratios.json').read_text())
_EW = HERE / 'stadium_extra_walls.json'
EXTRA_WALLS = {k: v for k, v in json.loads(_EW.read_text()).items() if not k.startswith('_')} if _EW.exists() else {}
# animations (manifest "animations"): pictures stamped over the field pictures, like Fenway's cheering crowd
ANIM_OVER, ANIM_BAT = 435, 436       # the global scripts that play them on the fielding and batting screens
BAT_ANIM_BASE = 2200                 # the batting screen's animation pictures: 2200 + slot (the fielding screen's: kind 9)


def say(*a): print(*a, flush=True)


# ---------------------------------------------------------------- 8-bit BMP
def bmp_read(b):
    off, hs = struct.unpack_from('<I', b, 10)[0], struct.unpack_from('<I', b, 14)[0]
    w, h0, bpp = struct.unpack_from('<iiH', b, 18)[0], struct.unpack_from('<i', b, 22)[0], struct.unpack_from('<H', b, 28)[0]
    if b[:2] != b'BM' or bpp != 8: raise ValueError('not an 8-bit BMP')
    used = struct.unpack_from('<I', b, 46)[0] or 256
    pal = [(b[14 + hs + 4 * i + 2], b[14 + hs + 4 * i + 1], b[14 + hs + 4 * i]) if i < used else (0, 0, 0) for i in range(256)]
    h, st = abs(h0), (w + 3) & ~3
    px = [list(b[off + (y if h0 < 0 else h - 1 - y) * st: off + (y if h0 < 0 else h - 1 - y) * st + w]) for y in range(h)]
    return w, h, pal, px


def bmp_write(tpl, px):
    """an 8-bit picture laid out like `tpl` (same header and palette), with new pixels"""
    off, h0 = struct.unpack_from('<I', tpl, 10)[0], struct.unpack_from('<i', tpl, 22)[0]
    w, h = len(px[0]), len(px); st = (w + 3) & ~3
    head = bytearray(tpl[:off]); struct.pack_into('<iiI', head, 18, w, -h if h0 < 0 else h, struct.unpack_from('<I', head, 26)[0])
    struct.pack_into('<I', head, 34, st * h); struct.pack_into('<I', head, 2, off + st * h)
    rows = [bytes(r) + b'\0' * (st - w) for r in px]
    return bytes(head) + b''.join(rows if h0 < 0 else rows[::-1])


def bmp_full_palette(b, stock):
    """baller needs a 256-colour palette in every picture: fill a short one from the game's own picture of that kind"""
    used = struct.unpack_from('<I', b, 46)[0]; hs = struct.unpack_from('<I', b, 14)[0]
    if b[:2] != b'BM' or struct.unpack_from('<H', b, 28)[0] != 8: raise ValueError('a picture is not an 8-bit BMP')
    if used in (0, 256) and hs == 40: return b
    off = struct.unpack_from('<I', b, 10)[0]; shs = struct.unpack_from('<I', stock, 14)[0]
    pal = bytearray(stock[14 + shs:14 + shs + 1024])
    pal[:4 * used] = b[14 + hs:14 + hs + 4 * used]
    head = bytearray(b[:54]); struct.pack_into('<I', head, 14, 40); struct.pack_into('<I', head, 46, 0); struct.pack_into('<I', head, 50, 0)
    px = b[off:]; struct.pack_into('<I', head, 10, 54 + 1024); struct.pack_into('<I', head, 2, 54 + 1024 + len(px))
    return bytes(head) + bytes(pal) + px


# a small pixel font for generated name plates: 5 rows wide at most, 7 tall
FONT = {
 'A': ['0110', '1001', '1001', '1111', '1001', '1001', '1001'], 'B': ['1110', '1001', '1001', '1110', '1001', '1001', '1110'],
 'C': ['0110', '1001', '1000', '1000', '1000', '1001', '0110'], 'D': ['1110', '1001', '1001', '1001', '1001', '1001', '1110'],
 'E': ['1111', '1000', '1000', '1110', '1000', '1000', '1111'], 'F': ['1111', '1000', '1000', '1110', '1000', '1000', '1000'],
 'G': ['0110', '1001', '1000', '1011', '1001', '1001', '0111'], 'H': ['1001', '1001', '1001', '1111', '1001', '1001', '1001'],
 'I': ['111', '010', '010', '010', '010', '010', '111'], 'J': ['0011', '0001', '0001', '0001', '1001', '1001', '0110'],
 'K': ['1001', '1010', '1100', '1100', '1010', '1001', '1001'], 'L': ['1000', '1000', '1000', '1000', '1000', '1000', '1111'],
 'M': ['10001', '11011', '10101', '10101', '10001', '10001', '10001'], 'N': ['1001', '1101', '1101', '1011', '1011', '1001', '1001'],
 'O': ['0110', '1001', '1001', '1001', '1001', '1001', '0110'], 'P': ['1110', '1001', '1001', '1110', '1000', '1000', '1000'],
 'Q': ['0110', '1001', '1001', '1001', '1011', '1001', '0111'], 'R': ['1110', '1001', '1001', '1110', '1010', '1001', '1001'],
 'S': ['0111', '1000', '1000', '0110', '0001', '0001', '1110'], 'T': ['11111', '00100', '00100', '00100', '00100', '00100', '00100'],
 'U': ['1001', '1001', '1001', '1001', '1001', '1001', '0110'], 'V': ['10001', '10001', '10001', '10001', '01010', '01010', '00100'],
 'W': ['10001', '10001', '10001', '10101', '10101', '11011', '10001'], 'X': ['1001', '1001', '0110', '0110', '0110', '1001', '1001'],
 'Y': ['10001', '10001', '01010', '00100', '00100', '00100', '00100'], 'Z': ['1111', '0001', '0010', '0100', '1000', '1000', '1111'],
 '0': ['0110', '1001', '1011', '1101', '1001', '1001', '0110'], '1': ['010', '110', '010', '010', '010', '010', '111'],
 '2': ['0110', '1001', '0001', '0010', '0100', '1000', '1111'], '3': ['1110', '0001', '0001', '0110', '0001', '0001', '1110'],
 '4': ['0010', '0110', '1010', '1111', '0010', '0010', '0010'], '5': ['1111', '1000', '1110', '0001', '0001', '1001', '0110'],
 '6': ['0110', '1000', '1000', '1110', '1001', '1001', '0110'], '7': ['1111', '0001', '0010', '0010', '0100', '0100', '0100'],
 '8': ['0110', '1001', '1001', '0110', '1001', '1001', '0110'], '9': ['0110', '1001', '1001', '0111', '0001', '0001', '0110'],
 '.': ['0', '0', '0', '0', '0', '0', '1'], '#': ['01010', '11111', '01010', '01010', '11111', '01010', '00000'],
 '-': ['000', '000', '000', '111', '000', '000', '000'], "'": ['1', '1', '0', '0', '0', '0', '0'], '&': ['0100', '1010', '1010', '0100', '1011', '1010', '0101'],
 '!': ['1', '1', '1', '1', '1', '0', '1'], ' ': ['00', '00', '00', '00', '00', '00', '00']}


def text_mask(text, scale=1):
    cols = []
    for ch in text.upper():
        g = FONT.get(ch, FONT[' '])
        for x in range(len(g[0])): cols.append([g[y][x] == '1' for y in range(7)])
        cols.append([False] * 7)
    cols = cols[:-1] if cols else cols
    return [[c[y // scale] for c in cols for _ in range(scale)] for y in range(7 * scale)]


def nearest(pal, idxs, rgb):
    return min(idxs, key=lambda i: (pal[i][0] - rgb[0]) ** 2 * 2 + (pal[i][1] - rgb[1]) ** 2 * 3 + (pal[i][2] - rgb[2]) ** 2)


def plate(tpl_bmp, name):
    """a name plate made from one of the game's own (its bar colour), with this name lettered in white"""
    w, h, pal, px = bmp_read(tpl_bmp)
    from collections import Counter
    cnt = Counter(v for r in px for v in r); clear = px[0][0]
    bar = max((v for v in cnt if v != clear), key=lambda v: cnt[v])
    light = max(cnt, key=lambda v: sum(pal[v]))
    out = [[clear if v == clear else bar for v in r] for r in px]
    for scale in (2, 1):
        m = text_mask(name, scale)
        if m and len(m[0]) <= w - 10: break
    tw = len(m[0]) if m else 0; x0 = (w - tw) // 2; y0 = (h - len(m)) // 2
    for y, row in enumerate(m):
        for x, on in enumerate(row):
            if on and 0 <= x0 + x < w and out[y0 + y][x0 + x] != clear: out[y0 + y][x0 + x] = light
    return bmp_write(tpl_bmp, out)


def lobby_thumb(tpl_bmp, used, select_bmp, name):
    """the challenge room's 90 x 60 field picture: the field's menu picture, and its name on the purple bar"""
    w, h, pal, px = bmp_read(tpl_bmp)          # pal = the lobby pictures' shared palette
    out = [r[:] for r in px]
    bar_y = next(y for y in range(h) if all(v == px[y][0] for v in px[y]) and y > h // 2)
    if select_bmp:
        sw, sh, spal, spx = bmp_read(select_bmp)
        k = sw / w; ch = bar_y * k; top = max(0, (sh - ch) / 2)
        cache = {}
        for y in range(bar_y):
            for x in range(w):
                v = spx[min(sh - 1, int(top + y * k))][min(sw - 1, int(x * k))]
                if v not in cache: cache[v] = nearest(pal, used, spal[v])
                out[y][x] = cache[v]
    bar = px[bar_y][0]
    for y in range(bar_y, h): out[y] = [bar] * w
    text_c = nearest(pal, used, (0, 200, 60))
    m = text_mask(name)
    while m and len(m[0]) > w - 2 and ' ' in name:      # squeeze: drop the shortest word gaps
        name = name.replace(' ', '', 1); m = text_mask(name)
    tw = len(m[0]) if m else 0; x0 = max(0, (w - tw) // 2); y0 = bar_y + (h - bar_y - 7 + 1) // 2
    for y, row in enumerate(m):
        for x, on in enumerate(row):
            if on and x0 + x < w and y0 + y < h: out[y0 + y][x0 + x] = text_c
    return bmp_write(tpl_bmp, out)


# ---------------------------------------------------------------- the game's walls (he9 records)
def boxes_of(rec):
    n = struct.unpack_from('<H', rec, 0)[0]
    return [struct.unpack_from('<32i', rec, 2 + 128 * i) for i in range(min(n, 64))]


def wall_dist(walls, x, z):
    import math
    dx, dz = x, z - 300; L = math.hypot(dx, dz); dx /= L; dz /= L; best = None
    for x1, z1, x2, z2 in walls:
        ex, ez = x2 - x1, z2 - z1; den = dx * ez - dz * ex
        if abs(den) < 1e-9: continue
        t = (x1 * ez - (z1 - 300) * ex) / den; u = (x1 * dz - (z1 - 300) * dx) / den
        if t > 1200 and 0 <= u <= 1 and (best is None or t < best): best = t
    return best


# ---------------------------------------------------------------- the walls' cell grid
# The game only tests a ball against the walls listed in the 16x16 grid of cells (2900 units each) at the end of
# a field's he9 record. Some stadium files ship with that grid empty, and then the ball goes straight through every
# wall. This rebuilds the grid from the walls, step for step the way the game's own (unused) builder does it
# (smth_he9_fill_cells and smth_he9_update_cells in baseball.scu): it gives the same grid, byte for byte, as the
# game's own fields and the stadium files that have one.
def _w(v):
    v &= 0xffffffff
    return v - (1 << 32) if v & 0x80000000 else v
def _div(a, b):
    q = abs(a) // abs(b)
    return _w(q if (a >= 0) == (b >= 0) else -q)
def _mul(a, b): return _w(a * b)
def _sub(a, b): return _w(a - b)
def _add(a, b): return _w(a + b)
_MASK = [0, 63, 8064, 516096, 33030144, 2113929216]
def _count(v):
    for n in (5, 4, 3, 2):
        if v & _MASK[n]: return n
    return 1
def _dec(s, v): return (v & _MASK[s]) // (1, 1, 128, 8192, 524288, 33554432)[s]
def _enc(s, b): return b * (0, 1, 128, 8192, 524288, 33554432)[s] if s <= 5 else 0


def wall_cells(rec, skip=()):
    n = struct.unpack_from('<H', rec, 0)[0]
    B = [None] + [struct.unpack_from('<32i', rec, 2 + 128 * i) for i in range(n)]
    C = [[0] * 16 for _ in range(16)]

    def put(i, j, b):
        if not (0 <= i < 16 and 0 <= j < 16): return
        v = C[i][j]
        if not v: C[i][j] = b
        elif b not in [_dec(s, v) for s in range(1, _count(v) + 1)]: C[i][j] = _add(_enc(_count(v) + 1, b), v)

    def line(p, q, r, t):        # z on the line through (p, r)-(q, t) at x (or x at z, with the roles swapped)
        return lambda a: _add(_div(_sub(_mul(t, a), _mul(r, a)), _sub(q, p)), _sub(t, _div(_sub(_mul(t, q), _mul(r, q)), _sub(q, p))))
    l15 = 0
    for b in range(1, n + 1):
        if b in skip: continue
        o = B[b]
        for x1, x2, z1, z2 in ((o[0], o[7], o[2], o[9]), (o[0], o[4], o[2], o[6]), (o[7], o[10], o[9], o[12]), (o[4], o[10], o[6], o[12])):
            l10, l11, l12, l13 = _div(x1, 2900), _div(x2, 2900), _div(z1, 2900), _div(z2, 2900)
            if l10 > l11: l10, l11, x1, x2, z1, z2 = l11, l10, x2, x1, z2, z1
            for l4 in range(l10, l11 + 1):
                X = l4 * 2900
                if _sub(x2, x1) != 0 and x1 <= X <= x2: Z = line(x1, x2, z1, z2)(X)
                else: Z = z2 if X >= x2 else z1
                i, j = _div(X, 2900), _div(Z, 2900)
                put(i, j, b)
                if i != l10: put(i - 1, j, b)
            if z1 > z2: l8, l9, x1, x2, z1, z2 = l13, l12, x2, x1, z2, z1
            else: l15, l8, l9 = 1, l12, l13
            for l4 in range(l8, l9 + 1):
                Z = l4 * 2900
                if _sub(z1, z2) == 0: X = x1
                elif l15:
                    if z1 <= Z <= z2: X = line(z1, z2, x1, x2)(Z)
                    else: X = x2 if Z >= z2 else x1
                elif z2 <= Z <= z1: X = line(z1, z2, x1, x2)(Z); Z -= 2900
                else: X = x2 if Z <= z2 else x1
                i, j = _div(X, 2900), _div(Z, 2900)
                put(i, j, b)
                if j != l8: put(i, j - 1, b)
    for b in range(1, n + 1):          # fill each wall's run between its first and last cell down every column
        for c in range(16):
            rows = [r for r in range(16) if C[r][c] and b in [_dec(s, C[r][c]) for s in range(1, _count(C[r][c]) + 1)]]
            if len(rows) < 2 or rows[-1] == 0: continue
            for r in range(rows[0] + 1, rows[-1] + 1):
                v = C[r][c]
                if not v: C[r][c] = b
                elif _count(v) < 5 and b not in [_dec(s, v) for s in range(1, _count(v) + 1)]: C[r][c] = _add(v, _enc(_count(v) + 1, b))
    return rec[:-1024] + struct.pack('<256i', *[C[i][j] for i in range(16) for j in range(16)])


def wall_box(x1, z1, x2, z2, h):
    """one he9 wall from ground point (x1, z1) to (x2, z2) in game inches, h inches tall, laid out like the stadium
    files' own walls: corners A/B at the start, C/D at the end (1 unit apart), side normals (-dz, dx), dir, -dir, -n"""
    import math
    L = math.hypot(x2 - x1, z2 - z1); dx, dz = round(100 * (x2 - x1) / L), round(100 * (z2 - z1) / L)
    X = lambda x: round((x + 2320) * 10); Z = lambda z: round(z * 10); H = round(h * 10)
    return struct.pack('<32i', X(x1), 0, Z(z1), 0, X(x1) + 1, 0, Z(z1) + 1, X(x2), H, Z(z2), X(x2) + 1, H, Z(z2) + 1,
                       -dz, 0, dx, dx, 0, dz, -dx, 0, -dz, dz, 0, -dx, 0, -100, 0, 50, 3181, 0, 1)


def add_walls(rec, walls):
    """append the extra walls (stadium_extra_walls.json) to a field's he9 record (64 walls at most)"""
    n = struct.unpack_from('<H', rec, 0)[0]; rec = bytearray(rec)
    for w in walls:
        p = w['points']
        for (x1, z1), (x2, z2) in zip(p, p[1:]):
            if n >= 64: raise ValueError('more than 64 walls')
            rec[2 + 128 * n:2 + 128 * (n + 1)] = wall_box(x1, z1, x2, z2, w['height']); n += 1
    struct.pack_into('<H', rec, 0, n)
    return bytes(rec)


def infield_blockers(rec):
    """walls (at least 2 units tall) standing on fair ground within 90 ft of home plate: every batted ball would hit
    them (the Metrodome file has one, a solid block over the whole infield, maybe meant as its roof)"""
    def inside(poly, x, z):
        c = False
        for i in range(len(poly)):
            (x1, z1), (x2, z2) = poly[i], poly[i - 1]
            if (z1 > z) != (z2 > z) and x < (x2 - x1) * (z - z1) / (z2 - z1) + x1: c = not c
        return c
    import math
    pts = [(r * 12 * math.sin(math.radians(a)), 300 + r * 12 * math.cos(math.radians(a))) for r in range(3, 91, 3) for a in range(-44, 45, 4)]
    out = []
    for i, b in enumerate(boxes_of(rec), 1):
        if max(b[5], b[8], b[11]) < 200: continue
        poly = [(b[k] / 10 - 2320, b[k + 2] / 10) for k in (0, 4, 10, 7)]
        if any(inside(poly, x, z) for x, z in pts): out.append(i)
    return out


def roof_of(b):
    """a roof over the wall's own outline, at its top: height, sound material, the corners (world units)"""
    corners = [v for k in (0, 4, 10, 7) for v in (round(b[k] / 10) - 2320, round(b[k + 2] / 10))]
    return [round(max(b[5], b[8], b[11]) / 10), b[29]] + corners


ROOF_SCRIPT = '''
script scr429@429 {
    var local0 local1 local2 local3 local4

    if (not global763) {
        stop-script 0
    }
    if (not global763[global390][0]) {
        stop-script 0
    }
    if local0 {
        stop-script 0
    }
    if (global285 <= 0 || global532 < global763[global390][1]) {
        stop-script 0
    }
    local4 = 0
    for local1 = 0 to 3 + {
        local2 = local1 + 1
        if (local2 > 3) {
            local2 = 0
        }
        local3 = (global763[global390][3 + local2 * 2] - global763[global390][3 + local1 * 2]) * (global533 - global763[global390][4 + local1 * 2]) - (global763[global390][4 + local2 * 2] - global763[global390][4 + local1 * 2]) * (global531 - global763[global390][3 + local1 * 2])
        if (local3 > 0) {
            inc local4
        } else if (local3 < 0) {
            dec local4
        }
    }
    if (local4 != 4 && local4 != -4) {
        stop-script 0
    }
    global282 = global763[global390][1] * 1000
    global532 = global763[global390][1]
    global285 = 0 - global285 * 6 / 10
    if (not local0) {
        local1 = call-script scr206 global763[global390][2]
        start-script scr12 local1
    }
}
'''


def add_roof_code(src):
    """A roof: a rising ball that reaches it inside its outline drops back down at 60% of its speed, like a ball off
    the top of a wall. Checked every step of the ball's real flight (FlightEngine). The landing-spot prediction
    (the fielders' run and the fielding circle) ignores the roof on purpose: they go where the ball was hit, and the
    player has to adjust when it comes off the roof. Only for fields with a roof. Integer only, no random numbers:
    online-safe."""
    p = src / 'project.scu'; s = rd(p)
    if 'var global763@763' not in s:
        a = 'var global762@762\n'
        if s.count(a) != 1: raise SystemExit('project.scu: global762 not found (is this the Fields copy?)')
        wr(p, s.replace(a, a + 'var global763@763\n'))
    p = src / 'baseball.scu'; s = rd(p)
    if 'script scr429@429' not in s: wr(p, s.rstrip('\n') + '\n' + ROOF_SCRIPT)
    p = src / 'overhed.scu'; s = rd(p)
    a = '        global533 = global283 / 1000\n        room16 = line-length.2d'
    if s.count(a) != 1: raise SystemExit('overhed.scu: the ball-flight step was not found (is this the Fields copy?)')
    if 'start-script scr429 local3' not in s:
        s = s.replace(a, '        global533 = global283 / 1000\n        start-script scr429 local3\n        room16 = line-length.2d')
    wr(p, s)


ANIM_RUNS = 'global310[global445][7] + global310[global444][7]'


def _runs(steps):
    """a step list as (last step, frame) runs, for an if-chain"""
    out = []
    for i, v in enumerate(steps, 1):
        if out and out[-1][1] == v: out[-1][0] = i
        else: out.append([i, v])
    return out


def _stamp(iid, state, ind, pal=False):
    p = ' ' * ind
    return (f'{p}image.init image{iid}\n{p}image.state {state}\n' + (f'{p}image.palette room68\n' if pal else '')
            + f'{p}image.at 0 0\n{p}image.draw\n{p}image.end\n')


def _cheer(counter, iid, pal=False):
    return (f'            if ({counter} > 0) {{\n'
            f'                {counter} -= 1\n'
            '                local5 = 2\n'
            f'                if ({counter} == 0) {{\n                    local5 = 0\n'
            f'                }} else if ({counter} % 2) {{\n                    local5 = 1\n                }}\n'
            + _stamp(iid, 'local5', 16, pal) + '            }\n')


def anim_scripts(anims):
    """scr435 (fielding screen) and scr436 (batting screen) for every slot that has animations.

    Fielding screen: the crowd cheers when the ball leaves the park (40 steps) and whenever a run scores (22), as at
    Fenway; the home-run show (a mascot's ride) plays when the HOME team hits one out (bottom of an inning).
    Batting screen: after runs scored, the crowd is still on its feet for a moment (14 steps).
    Only paint: the scripts read the score, the inning and the play's result, change nothing (global762 is only
    this screen's own memory of the runs, as Fenway's batting screen uses it) and use no random numbers, so both
    players stay in step online."""
    over_cases, bat_cases = [], []
    for slot, a in sorted(anims.items()):
        body = ''
        oid = IMG_BASE + 10 * (slot - 10) + 9
        if a.get('crowd_over'): body += _cheer('local2', oid)
        if a.get('steps'):
            chain = ''
            for j, (last, v) in enumerate(_runs(a['steps'])):
                chain += ('                if' if j == 0 else ' else if') + f' (local3 <= {last}) {{\n                    local5 = {v}\n                }}'
            body += ('            if (local3 > 0) {\n                local5 = 0\n' + chain + '\n'
                     + _stamp(oid, f"({a['show_off']} + local5)", 16) +
                     f'                local3 += 1\n                if (local3 > {len(a["steps"])}) {{\n                    local3 = 0\n                }}\n            }}\n')
        if body: over_cases.append((slot, body))
        if a.get('bat'): bat_cases.append((slot, _cheer('local1', BAT_ANIM_BASE + slot, True)))

    def cases(cs):
        if not cs: return '    stop-script 0\n', ''
        head = f'    if (in global390 [{" ".join(str(s) for s, _ in cs)}]) {{\n    }} else {{\n        stop-script 0\n    }}\n'
        body = '        case global390 {\n' + ''.join(f'            {s} {{\n' + ''.join('    ' + l + '\n' for l in b.rstrip('\n').split('\n')) + '            }\n' for s, b in cs) + '        }\n'
        return head, body
    oh, ob = cases(over_cases)
    bh, bb = cases(bat_cases)
    over = (f'\nscript scr{ANIM_OVER}@{ANIM_OVER} {{\n    var local0 local1 local2 local3 local4 local5\n\n' + oh +
            f'    local0 = {ANIM_RUNS}\n    local1 = 0\n    if (global318 == 1) {{\n        local1 = 1\n    }}\n'
            '    local2 = 0\n    local3 = 0\n    break-here\n    do {\n'
            f'        local4 = {ANIM_RUNS}\n        if (local4 > local0) {{\n            local2 = 22\n        }}\n        local0 = local4\n'
            '        if (global318 == 1) {\n            if (local1 == 0) {\n                local1 = 1\n                local2 = 40\n'
            '                if (global309 % 2 == 1) {\n                    local3 = 1\n                }\n            }\n'
            '        } else {\n            local1 = 0\n        }\n' + ob +
            '        break-here.multi 5\n    } until (global21 != 3)\n}\n')
    bat = (f'\nscript scr{ANIM_BAT}@{ANIM_BAT} {{\n    var local0 local1 local5\n\n' + bh +
           f'    local1 = 0\n    local0 = {ANIM_RUNS}\n    if (local0 < global762) {{\n        global762 = local0\n    }}\n'
           '    if (local0 > global762) {\n        global762 = local0\n        local1 = 14\n    }\n'
           '    break-here\n    do {\n' + bb + '        break-here.multi 6\n    } until (global21 != 4)\n}\n')
    return over, bat


def add_anim_code(src, anims):
    """the two scripts, started next to Fenway's own (when the field picture is drawn), for slots 14 and up"""
    over, bat = anim_scripts(anims)
    for f, sc, txt, old in (('overhed.scu', ANIM_OVER, over, '            if (global390 == 13) {\n                start-script scr378\n            }\n'),
                            ('batview.scu', ANIM_BAT, bat, '    if (global390 == 13) {\n        start-script scr379\n    }\n')):
        p = src / f; s = rd(p)
        if s.count(old) != 2: raise SystemExit(f'{f}: where Fenway starts its crowd was not found (is this the Fields copy?)')
        ind = old[:len(old) - len(old.lstrip(' '))]
        s = s.replace(old, old + f'{ind}if (global390 >= {FIRST_SLOT}) {{\n{ind}    start-script scr{sc}\n{ind}}}\n')
        if f == 'batview.scu':
            # the between-innings scoreboard is drawn over the field in this same room: the batting screen's animation
            # stops while it is up (lsc2164 starts it again when the field comes back)
            m = re.search(r'local-script lsc2128@2128 \{\n(    var [^\n]*\n\n)?', s)
            if not m: raise SystemExit('batview.scu: the scoreboard script (lsc2128) was not found')
            s = s[:m.end()] + f'    stop-script scr{ANIM_BAT}\n' + s[m.end():]
        wr(p, s.rstrip('\n') + '\n' + txt)


def read_anims(z, man, pics):
    """manifest "animations": {"crowd_cheer": {"overhead": [rest, up 1, up 2], "batview": [rest, up 1, up 2]},
    "home_run_show": {"overhead": [rest, frame 1, frame 2, ...], "steps": [frame per step, ..., 0]}}
    Every picture is a full-size 8-bit BMP in its field picture's colours, where colour 5 is see-through."""
    an = man.get('animations') or {}
    if not an: return None
    def size(b): return struct.unpack_from('<i', b, 18)[0], abs(struct.unpack_from('<i', b, 22)[0])
    def load(paths, kind, n=None):
        if not paths: return []
        if n and len(paths) != n: raise ValueError(f'animations: {kind} needs {n} pictures')
        out = [z.read(p) for p in paths]
        for b in out:
            if b[:2] != b'BM' or struct.unpack_from('<H', b, 28)[0] != 8: raise ValueError('animations: a picture is not an 8-bit BMP')
            if size(b) != size(pics[kind]): raise ValueError(f'animations: a {kind} picture is not the size of the {kind} picture')
        return out
    cc, hs = an.get('crowd_cheer') or {}, an.get('home_run_show') or {}
    crowd = load(cc.get('overhead'), 'overhead', 3)
    show = load(hs.get('overhead'), 'overhead')
    steps = [int(v) for v in hs.get('steps') or []] if show else []
    if show and (len(show) < 2 or not steps or len(steps) > 300 or any(v < 0 or v >= len(show) for v in steps)):
        raise ValueError('animations: home_run_show needs a rest picture, frames, and steps that name them')
    if steps and steps[-1] != 0: steps.append(0)
    a = {'over': crowd + show, 'crowd_over': bool(crowd), 'show_off': len(crowd), 'steps': steps,
         'bat': load(cc.get('batview'), 'batview', 3)}
    return a if (a['over'] or a['bat']) else None


# where the game draws its own panels into the field picture: the animations never paint there, or they would show
# through them (the batting screen's "ON THE MOUND" pitcher panel, lsc2156 at 472,0; the fielding screen's score,
# outs and team panel, objects 78-86 at the bottom left, and its two corner buttons, image549 at 8,400 and 496,400)
KEEP_CLEAR = {'ovresources': [(0, 396, 164, 480), (492, 396, 640, 480)], 'miscresources': [(466, 0, 614, 68)]}


def clear_panels(b, rects):
    w, h, pal, px = bmp_read(b)
    for x0, y0, x1, y1 in rects:
        for y in range(max(0, y0), min(h, y1)):
            row = px[y]
            for x in range(max(0, x0), min(w, x1)): row[x] = 5
    return bmp_write(b, px)


def add_anim_pictures(src, slot, a, appended):
    for room, iid, states in (('ovresources', IMG_BASE + 10 * (slot - 10) + 9, a['over']), ('miscresources', BAT_ANIM_BASE + slot, a['bat'])):
        if not states: continue
        (src / room / f'image{iid}').mkdir(exist_ok=True)
        blocks = []
        states = [clear_panels(b, KEEP_CLEAR[room]) for b in states]
        for i, b in enumerate(states):
            (src / room / f'image{iid}' / f'{i:04d}.bmp').write_bytes(b)
            blocks.append(f'    awiz {{\n        wizh\n        wizd 1 "{room}/image{iid}/{i:04d}.bmp"\n    }}\n')
        appended.setdefault(room, []).append(f'mult image{iid}@{iid} {{\n' + ''.join(blocks) + f'    indices [{" ".join(str(i) for i in range(len(states)))}]\n}}\n')


def fielder_spots(rec):
    import math
    walls = [(b[0] / 10 - 2320, b[2] / 10, b[7] / 10 - 2320, b[9] / 10) for b in boxes_of(rec) if b[8] >= 200]
    out = {}
    for skew, spots in SPOTS.items():
        row = []
        for i, (x, z) in enumerate(spots):
            d = wall_dist(walls, x, z); L = math.hypot(x, z - 300)
            s = 1.0 if d is None else max(0.6, min(1.25, RATIO[str(skew)][i] * d / L))
            row.append((round(x * s), round(300 + (z - 300) * s)))
        out[skew] = row
    return out


# ---------------------------------------------------------------- source edits
def rd(p):
    with open(p, encoding='latin-1', newline='') as f: return f.read().replace('\r\n', '\n')
def wr(p, s):                       # keep the extraction's own line endings (no Windows CRLF)
    with open(p, 'w', encoding='latin-1', newline='') as f: f.write(s)


def block(s, head):
    """text of the top-level block that starts with `head` (e.g. 'awiz image288@288 {')"""
    a = s.index('\n' + head) + 1; b = s.index('\n}\n', a) + 3
    return a, b


def replace_script(p, num, text):
    s = rd(p); m = re.search(rf'^script \S+@{num} \{{\n', s, re.M)
    if not m: raise SystemExit(f'{p.name}: script {num} not found (is this the Fields copy?)')
    b = s.index('\n}\n', m.end() - 1) + 3
    wr(p, s[:m.start()] + text + s[b:])


def check_crowd_wav(data):
    """a crowd loop the game can play as it is: 8-bit mono 11,025 Hz PCM, at most a minute"""
    try: w = wave.open(io.BytesIO(data))
    except Exception: raise ValueError('its crowd_audio is not a WAV file')
    if (w.getnchannels(), w.getsampwidth(), w.getframerate()) != (1, 1, 11025):
        raise ValueError('its crowd_audio must be 8-bit mono 11025 Hz (like the game\'s own crowd sounds)')
    if not 0 < w.getnframes() <= 60 * 11025: raise ValueError('its crowd_audio must be under a minute long')

def add_mult_state(src, scu, mult, folder, data, want_index):
    p = src / f'{scu}.scu'; s = rd(p); a, b = block(s, f'mult image{mult}@{mult} {{')
    blk = s[a:b]
    m = re.search(r'\n    indices \[([0-9 ]*)\]\n', blk)
    idx = [int(v) for v in m.group(1).split()]
    if len(idx) != want_index: raise SystemExit(f'image{mult} has {len(idx)} pictures; expected {want_index} (fields out of order?)')
    states = re.findall(r'\n    awiz \{\n.*?\n    \}', blk, re.S)
    tpl = states[-1]
    fn = f'{folder}/image{mult}/f{want_index:04d}.bmp'
    new = re.sub(r'wizd 1 "[^"]+"', f'wizd 1 "{fn}"', tpl)
    (src / fn).write_bytes(data)
    blk = blk[:m.start()] + new + f'\n    indices [{" ".join(map(str, idx + [want_index]))}]\n' + blk[m.end():]
    wr(p, s[:a] + blk + s[b:])


# BODLS 3.1.7: field player boosts/nerfs are switched off for now. Set True (or run with --field-boosts) to put them back.
FIELD_BOOSTS = False


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', help='the copy folder (default: the folder named in VERSION, next to the game folder)')
    ap.add_argument('--stadiums', default=str(HERE / 'stadiums'))
    ap.add_argument('--baller', default=str(HERE / 'tools' / ('baller.exe' if os.name == 'nt' else 'baller')))
    ap.add_argument('--field-boosts', action='store_true', help='put the stadium player boosts back (3.1.7 leaves them off)')
    a = ap.parse_args()
    global FIELD_BOOSTS
    FIELD_BOOSTS = FIELD_BOOSTS or a.field_boosts
    if not a.game:
        a.game = str(HERE.parent.parent / (HERE / 'VERSION').read_text().strip())
    game = pathlib.Path(a.game); ws = game / '_fields_workspace'; src = ws / 'src'; pristine = ws / 'pristine'
    he0 = game / 'baseball 2001.he0'
    if not (ws / 'base.he9').exists():
        say('First run: unpacking the game into', ws, '(once; about a minute)')
        if src.exists(): shutil.rmtree(src)
        ws.mkdir(exist_ok=True)
        subprocess.run([a.baller, 'extract', str(he0), str(src), '--music=no'], check=True, stdout=subprocess.DEVNULL)
        pristine.mkdir(exist_ok=True)
        for f in list(src.glob('*.scu')) + [src / 'index_MAXS.bin']: shutil.copy2(f, pristine / f.name)
        shutil.copy2(game / 'baseball 2001.he9', ws / 'base.he9')
    for f in pristine.iterdir(): shutil.copy2(f, src / f.name)      # start from the game as it was before any stadiums
    base_he9 = (ws / 'base.he9').read_bytes()[:FIRST_SLOT * 9218]
    if f'global710 = {FIRST_SLOT}' not in rd(src / 'helogo.scu') or len(base_he9) != FIRST_SLOT * 9218:
        raise SystemExit('This copy was made by an older version (or is not a Fields copy): run make_fields_copy.bat first.')

    files = sorted(pathlib.Path(a.stadiums).glob('*.stadium'), key=lambda p: p.name.lower())
    fields = []; roofs = {}; anims_of = {}; crowd_wavs = {}
    for f in files:
        try:
            z = zipfile.ZipFile(f); man = json.loads(z.read('manifest.json').decode('utf-8'))
            rec = z.read(man.get('he9_data', 'he9_data.bin'))
            if len(rec) != 9218: raise ValueError('its walls (he9_data.bin) are the wrong size')
            skip = infield_blockers(rec)
            for i in skip: say(f'  {f.name}: wall {i} stands on the infield in front of home plate; made it a roof the ball bounces down off')
            if skip: roofs[f.name] = roof_of(boxes_of(rec)[skip[0] - 1])
            if wall_cells(rec) != rec:
                say(f'  {f.name}: its walls had no (or a wrong) cell grid, so the ball would go through them; rebuilt it')
            # walls 0 tall (Quantum Field's two lines just outside the foul lines): the ball rolls over them, but the
            # fielders' wall check (scr221) ignores height, so they stopped fielders dead. Left out of the grid (3.2.5).
            flat = [i for i, b in enumerate(boxes_of(rec), 1) if max(b[5], b[8], b[11]) == 0 and i not in skip]
            for i in flat: say(f'  {f.name}: wall {i} is 0 tall (the ball rolls over it); left it out so fielders can cross it too')
            ew = EXTRA_WALLS.get(f.name)
            if ew:
                rec = add_walls(rec, ew)
                say(f'  {f.name}: added {sum(len(w["points"]) - 1 for w in ew)} walls from stadium_extra_walls.json')
            rec = wall_cells(rec, skip + flat)
            ia = man.get('image_assets', {}); pics = {}
            for k in KINDS:
                if ia.get(k):
                    try: pics[k] = z.read(ia[k])
                    except KeyError: pass
            if 'batview' not in pics or 'overhead' not in pics: raise ValueError('it has no batting or fielding picture')
            plates = {}
            for path, target in ([] if man.get('sb_letter_nameplates') else man.get('assets', [])):
                if 'image298' in target: plates['matchup'] = z.read(path)
                elif 'image171' in target: plates['select'] = z.read(path)
            an = read_anims(z, man, pics)
            if an: anims_of[f.name] = an
            if man.get('crowd_audio'):
                wav = z.read(man['crowd_audio']); check_crowd_wav(wav); crowd_wavs[f.name] = wav
            fields.append((f, man, rec, pics, plates))
        except Exception as e:
            say(f'  skipped {f.name}: {e}')
    if len(fields) > MAX_SLOT - FIRST_SLOT + 1: raise SystemExit(f'Too many stadiums: at most {MAX_SLOT - FIRST_SLOT + 1}.')

    tables, boosts, fielders, texts, listing = [], [], [], [], []
    stock_blocks = {}
    for kind, (room, sid) in WHERE.items():
        s = rd(src / f'{room}.scu'); x, y = block(s, f'awiz image{sid}@{sid} {{'); stock_blocks[kind] = s[x:y]
    appended = {}
    anims = {}
    if anims_of and any(re.search(rf'^script \S+@({ANIM_OVER}|{ANIM_BAT}) {{', rd(p), re.M) for p in src.glob('*.scu')):
        say(f'  this copy already uses scripts {ANIM_OVER}-{ANIM_BAT}: animations are left out'); anims_of = {}
    t171 = (src / 'miscres2/image171/0001.bmp').read_bytes(); t298 = (src / 'miscresources/image298/0012.bmp').read_bytes()
    t1562 = (src / 'network-res/image1562/0001.bmp').read_bytes()
    used1562 = sorted({v for i in range(10) for r in bmp_read((src / f'network-res/image1562/{i:04d}.bmp').read_bytes())[3] for v in r})
    for k, (f, man, rec, pics, plates) in enumerate(fields):
        slot = FIRST_SLOT + k; name = (man.get('display_name') or man.get('name') or f.stem).strip()
        say(f'  slot {slot}: {name}  ({f.name})')
        ids = {}
        for j, kind in enumerate(KINDS):
            if kind not in pics: ids[kind] = STOCK_FALLBACK[kind]; continue
            room, sid = WHERE[kind]; iid = IMG_BASE + 10 * (slot - 10) + j; ids[kind] = iid
            (src / room / f'image{iid}.bmp').write_bytes(bmp_full_palette(pics[kind], (src / room / f'image{sid}.bmp').read_bytes()))
            blk = stock_blocks[kind].replace(f'image{sid}@{sid}', f'image{iid}@{iid}').replace(f'"{room}/image{sid}.bmp"', f'"{room}/image{iid}.bmp"')
            appended.setdefault(room, []).append(blk)
        if f.name in anims_of:
            anims[slot] = anims_of[f.name]; add_anim_pictures(src, slot, anims[slot], appended)
        # name plates: the stadium's own, or lettered from the game's
        add_mult_state(src, 'miscres2', 171, 'miscres2', plates.get('select') or plate(t171, name), slot - 1)
        add_mult_state(src, 'miscresources', 298, 'miscresources', plates.get('matchup') or plates.get('select') or plate(t298, name), 11 + slot)
        add_mult_state(src, 'network-res', 1562, 'network-res', lobby_thumb(t1562, used1562, pics.get('select'), name), slot)
        bp = man.get('bounce_physics') or {}
        ap_ = man.get('batview_actor_positions') or {}
        act = ACTOR_DEFAULT[:]
        for key, at in [('2B', 0), ('SS', 2), ('CF', 4), ('runner', 7)]:
            v = ap_.get(key) or {}
            if 'x' in v: act[at] = int(v['x'])
            if 'y' in v: act[at + 1] = int(v['y'])
            if key == 'CF' and 'scale' in v: act[6] = int(v['scale'])
        # one table per field (global711): [0..8] pictures in KINDS order, [9] [10] bounce, [11] run speed, [12..20] fielders,
        # [21] random hops (0 none, 1 + the game's own field whose rule to use)
        tables += [f'    global711[{slot}][{j}] = {ids[kd]}' for j, kd in enumerate(KINDS)]
        tables += [f'    global711[{slot}][9] = {int(bp.get("vert_dampen", 57))}', f'    global711[{slot}][10] = {int(bp.get("horiz_dampen", 70))}',
                   f'    global711[{slot}][11] = {int(man.get("run_speed_offset", 0))}']
        tables += [f'    global711[{slot}][{12 + i}] = {v}' for i, v in enumerate(act)]
        hops = int(man.get('random_hops', 0))
        if hops < 0 or hops > 10: raise SystemExit(f'{f.name}: random_hops must be 0 to 10')
        if hops: tables += [f'    global711[{slot}][21] = {hops}']
        # crowd and ground: [22] ambience, [23] first ground-bounce sound, [24] crowd cheers, [25] no sliding
        amb = man.get('crowd_ambience'); gs = man.get('ground_sounds'); ch = int(man.get('crowd_cheers') or 0)
        if f.name in crowd_wavs:     # its own crowd loop, added to the game as a sound of its own
            sid = CROWD_SOUND_BASE + slot
            if any(re.search(rf'^sound \S+ sound{sid}@{sid} ', rd(q), re.M) for q in src.glob('*.scu')): raise SystemExit(f'sound {sid} is already in use')
            (src / 'bkidcos' / f'sound{sid}.wav').write_bytes(crowd_wavs[f.name])
            appended.setdefault('bkidcos', []).append(f'sound DIGI sound{sid}@{sid} {{\n    raw-block HSHD `00008080ffff112b0000000000000000`\n    sdat "bkidcos/sound{sid}.wav"\n}}\n')
            tables += [f'    global711[{slot}][22] = {sid}']
        elif amb is not None:
            if int(amb) not in AMBIENCE: raise SystemExit(f'{f.name}: crowd_ambience must be a game field, 0 to 9')
            tables += [f'    global711[{slot}][22] = {AMBIENCE[int(amb)]}']
        if gs is not None:
            if not 0 <= int(gs) <= 9: raise SystemExit(f'{f.name}: ground_sounds must be a game field, 0 to 9')
            tables += [f'    global711[{slot}][23] = {GROUND_SOUNDS.get(int(gs), 1999)}']
        if ch:
            if ch not in (4, 5, 8): raise SystemExit(f'{f.name}: crowd_cheers must be 4 (Big City), 5 (Super Colossal Dome) or 8 (Parks Dept.)')
            tables += [f'    global711[{slot}][24] = {ch}']
        if man.get('no_slide'): tables += [f'    global711[{slot}][25] = 1']
        # [26] plays like a game field: 1 + that field. Only Cement Gardens (2) has rules of its own in the game's code
        # (fielders never dive, the ball skips lower off a glove, the computer batter's choices, the ball's landing puff)
        pl = man.get('plays_like')
        if pl is not None:
            if int(pl) != 2: raise SystemExit(f'{f.name}: plays_like can only be 2 (Cement Gardens)')
            tables += [f'    global711[{slot}][26] = {int(pl) + 1}']
        if f.name in roofs:     # a roof (global763): [0] on, [1] height, [2] sound material, [3..10] its corners x, z
            tables += [f'    global763[{slot}][{j}] = {v}' for j, v in enumerate([1] + roofs[f.name])]
        # player boosts
        lines = []
        for b in (man.get('player_boosts') or []) if FIELD_BOOSTS else []:
            kid = int(b['kid_id'])      # as BASE writes them: the deltas are added, and the kid gets the field-boost mark
            body = '\n'.join(f'                    global261[{kid}][{int(st)}] = global261[{kid}][{int(st)}] + {int(d)}' for st, d in (b.get('stat_deltas') or {}).items())
            if body:
                body += f'''
                    if (global261[{kid}][33] == 0) {{
                        global261[{kid}][33] = 128
                    }}
                    global261[{kid}][33] = global261[{kid}][33] + 2'''
            if body:
                lines.append(f'''            for local1 = 0 to 8 + {{
                if (local0[local1] == {kid}) {{
{body}
                }}
            }}''')
        if lines: boosts.append(f'        {slot} {{\n' + '\n'.join(lines) + '\n        }')
        # outfielders
        sp = fielder_spots(rec)
        cases = []
        for skew, row in sp.items():
            (lx, lz), (cx, cz), (rx, rz) = row
            cases.append(f'''            {skew} {{
                global324 = {lx}
                global325 = {lz}
                global326 = {cx}
                global327 = {cz}
                global328 = {rx}
                global329 = {rz}
            }}''')
        fielders.append(f'        {slot} {{\n            case local0 {{\n' + '\n'.join(cases) + '\n            }\n        }')
        clean = lambda t: re.sub(r'["\\\x7f]', "'", t)[:200]
        texts.append(f'''        {slot - 1} {{
            assign-string local1 "{clean(name)}"
            assign-string local2 "{clean(man.get("description") or "")}"
        }}''')
        listing.append((slot, name, f.name, hashlib.sha1(f.read_bytes()).hexdigest()[:8]))

    for room, blks in appended.items():
        p = src / f'{room}.scu'; wr(p, rd(p).rstrip('\n') + '\n' + ''.join(blks))
    # the scripts the base game leaves for this
    s = rd(src / 'helogo.scu'); m = re.search(r'^script \S+@380 \{\n', s, re.M); b = s.index('\n}\n', m.end() - 1)
    body = s[m.end():b].replace(f'global710 = {FIRST_SLOT}', f'global710 = {FIRST_SLOT + len(fields)}')
    body = re.sub(r'\n    ; slots.*', '', body, flags=re.S)
    if roofs: tables.insert(0, f'    dim-array-2d.i32 global763 {MAX_SLOT} 10')
    replace_script(src / 'helogo.scu', 380, s[m.start():m.end()] + body.rstrip('\n') + '\n' + '\n'.join(tables) + ('\n' if tables else '') + '}\n')
    add_roof_code(src)
    if anims: add_anim_code(src, anims)
    replace_script(src / 'baseball.scu', 381, 'script scr381@381 {\n    var local0 local1\n\n' +
                   ('    case global390 {\n' + '\n'.join(boosts) + '\n    }\n' if boosts else '') + '}\n')
    replace_script(src / 'helogo.scu', 382, 'script scr382@382 {\n    var local0\n\n' +
                   ('    case global390 {\n' + '\n'.join(fielders) + '\n    }\n' if fielders else '') + '}\n')
    clean = lambda t: re.sub(r'["\\\x7f]', "'", t)[:200]
    texts = [f'''        {slot - 1} {{
            assign-string local1 "{clean(name)}"
            assign-string local2 "{clean(desc)}"
        }}''' for slot, name, desc in PARKS] + texts
    # field names for screens that list them (menus that show field names): script 430, if the copy has it
    if re.search(r'^script \S+@430 \{', rd(src / 'helogo.scu'), re.M):
        nm = ['Dirt Yards', 'Playground Commons', 'Cement Gardens', 'Eckman Acres', 'Big City Stadium', 'Super Colossal Dome',
              'Steele Stadium', 'Tin Can Alley', 'Parks Dept. #2', 'Sandy Flats'] + [n for _, n, _ in PARKS] + [n for _, n, *_ in listing]
        cs = ''.join(f'        {i} {{\n            assign-string global786 "{clean(n)[:40]}"\n        }}\n' for i, n in enumerate(nm))
        replace_script(src / 'helogo.scu', 430, 'script scr430@430 {\n    var local0\n\n    case local0 {\n' + cs +
                       '        else {\n            sprintf global786 "Field %d" local0\n        }\n    }\n}\n')
    replace_script(src / 'helogo.scu', 392, 'script scr392@392 {\n    var local0 local1 local2\n\n' +
                   ('    case local0 {\n' + '\n'.join(texts) + '\n    }\n' if texts else '') + '''    if (local1 || local2) {
        start-script scr86 local1 local2
        if local1 {
            undim local1
        }
        if local2 {
            undim local2
        }
    }
}
''')
    # room for the new pictures in the game's resource limits
    mx = bytearray((src / 'index_MAXS.bin').read_bytes()); v = list(struct.unpack('<22H', mx))
    v[4] = max(v[4], 512); v[15] = max(v[15], IMG_BASE + 10 * (FIRST_SLOT - 10 + len(fields))); v[18] = max(v[18], 16384)
    v[10] = max(v[10], 430)                                   # global scripts: room for the roof's (429)
    if anims:
        v[10] = max(v[10], ANIM_BAT + 1)                    # and the animations' (435, 436)
        v[15] = max(v[15], BAT_ANIM_BASE + MAX_SLOT + 1)
    if crowd_wavs: v[11] = max(v[11], CROWD_SOUND_BASE + MAX_SLOT + 1)   # sounds: room for the stadiums' crowd loops
    (src / 'index_MAXS.bin').write_bytes(struct.pack('<22H', *v))

    say('Building the game (a minute or two)...')
    tmp = ws / 'build'; tmp.mkdir(exist_ok=True)
    r = subprocess.run([a.baller, 'build', 'project.scu', str(tmp / 'baseball 2001.he0')], cwd=src, capture_output=True, text=True)
    if r.returncode != 0 or not (tmp / 'baseball 2001.he0').exists():
        say(r.stdout[-3000:], r.stderr[-3000:]); raise SystemExit('The build failed; the game was not changed.')
    for e in ['he0', '(a)', '(b)', 'he9']:
        try: os.chmod(game / f'baseball 2001.{e}', 0o666)      # a read-only game file can't be replaced
        except OSError: pass
    for e in ['he0', '(a)', '(b)']:
        shutil.copy2(tmp / f'baseball 2001.{e}', game / f'baseball 2001.{e}')
    (game / 'baseball 2001.he9').write_bytes(base_he9 + b''.join(r_ for _, _, r_, _, _ in fields))
    code = hashlib.sha1(('crowd8' + ''.join(h for *_, h in listing)).encode()).hexdigest()[:6].upper()   # slots14: the copy's own parks in slots 10-13
    # 3.1.7: Backyard Lot run speed 0 and the field boosts off change play, so the code changes too (3.1.6 was 4B9B66)
    code = hashlib.sha1((code + 'lot0' + ('fb' if FIELD_BOOSTS else 'nofb')).encode()).hexdigest()[:6].upper()
    txt = [f'Fields in this copy (check code {code}: both players need the same code to play each other online)', '']
    txt += ['   0-9  the game\'s own ten fields']
    txt += [f'  {s:4}  {n}' for s, n, _ in PARKS]
    txt += [f'  {s:4}  {n}   ({fn})' for s, n, fn, _ in listing]
    (game / 'fields.txt').write_text('\n'.join(txt) + '\n', encoding='utf-8')
    say('\n'.join(txt))
    say('\nDone.')


if __name__ == '__main__':
    main()
