"""BODLS 3.2.2: the Kansas City Royals come back, and the Moldy Trees move to the Minnesota Twins' slot.

royalsback.py <plain tree P> <tree T> <logos dir>

P = the plain game decompiled, T = a 3.2.2 tree (Moldy Trees in the KC slot, team 135). Refuses to run twice.
1. Team 135 gets back the plain game's city, name, colour row and every picture newteams.py repainted
   (pictures whose set palette was changed since are re-coloured: the old colours get their palette slots back,
   or a free slot, or the nearest colour as a last resort).
2. The Moldy Trees (same logo, colours, brown uniform 126 and picker shirt as before) go into team 138 (Twins,
   AL Central like KC), painted with newteams.py's own code. Tile 154/8, division logo 300/4.
"""
import sys, os, re, glob, collections
import numpy as np
from PIL import Image

P, T, LOGOS = sys.argv[1:4]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.pop('ONLY', None)
import newteams as nt     # reads the same argv

KC, MIN = 135, 138
MOLDY = dict(nt.TEAMS[[t['id'] for t in nt.TEAMS].index(KC)], id=MIN, was='Minnesota Twins')
nt.TILE[MIN] = (154, 8); nt.BIG[MIN] = (300, 4); nt.AL.add(MIN)


def rgbs(d):
    p = os.path.join(d, 'RGBS.bin')
    return p if os.path.exists(p) else None


def restore_frames(jobs, replacing=()):
    """put back the plain frames [(set, frame)], fixing colours where the set's palette changed.
    replacing: frames about to be repainted (the Twins'), whose palette slots may be reused"""
    groups = collections.defaultdict(set)
    for n, f in jobs:
        grp = next((g for g in nt.SHARED if n in g), (n,))
        groups[grp].add((n, f))
    for grp, frames in groups.items():
        d0 = nt.setdir(T, grp[0]); r0 = rgbs(d0)
        if not r0:      # own palette per bmp: plain copy
            for n, f in frames:
                im = Image.open(nt.frame_path(P, n, f)); im.save(nt.frame_path(T, n, f))
            continue
        pal = list(open(r0, 'rb').read())
        # palette slots other pictures in the group use (these must keep their colour)
        used = set(range(10)) | set(range(246, 256)) | {nt.TR}
        for m in grp:
            for g in glob.glob(nt.setdir(T, m) + '/*.bmp'):
                if (m, int(os.path.basename(g)[:4])) in frames or (m, int(os.path.basename(g)[:4])) in replacing: continue
                used |= set(np.unique(np.array(Image.open(g))).tolist())
        free = [i for i in range(10, 246) if i not in used]
        newpix = {}
        for n, f in sorted(frames):
            dp = nt.setdir(P, n); pp = list(open(rgbs(dp), 'rb').read()) if rgbs(dp) else Image.open(nt.frame_path(P, n, f)).getpalette()
            a = np.array(Image.open(nt.frame_path(P, n, f))); out = a.copy()
            for i in np.unique(a).tolist():
                want = pp[3 * i:3 * i + 3]
                if pal[3 * i:3 * i + 3] == want: continue
                if i not in used:                       # nobody else needs this slot: give it the old colour back
                    pal[3 * i:3 * i + 3] = want; used.add(i); continue
                same = [k for k in range(256) if pal[3 * k:3 * k + 3] == want and (k in used)]
                if same: out[a == i] = same[0]; continue
                free = [k for k in free if k not in used]
                if free:
                    k = free.pop(0); pal[3 * k:3 * k + 3] = want; used.add(k); out[a == i] = k; continue
                cand = sorted(used - {nt.TR})
                k = min(cand, key=lambda c: sum((pal[3 * c + j] - want[j]) ** 2 for j in range(3)))
                print(f'  set {n} frame {f}: colour {want} -> nearest {pal[3*k:3*k+3]}')
                out[a == i] = k
            used |= set(np.unique(out).tolist())
            newpix[(n, f)] = out
        for m in grp:
            d = nt.setdir(T, m)
            if rgbs(d): open(rgbs(d), 'wb').write(bytes(pal))
            for g in glob.glob(d + '/*.bmp'):
                key = (m, int(os.path.basename(g)[:4]))
                im = Image.fromarray(newpix[key].astype(np.uint8), 'P') if key in newpix else Image.open(g)
                im.putpalette(pal); im.save(g)
        nt.ALLOWED.clear()
        print('  restored', sorted(frames))


def main():
    base = nt.rd(os.path.join(T, 'baseball.scu')); plain = nt.rd(os.path.join(P, 'baseball.scu'))
    if '"Moldy"' not in base or re.search(r'array-assign-row global597 %d \[([0-9 ]+)\]' % MIN, base).group(1) != \
            re.search(r'array-assign-row global597 %d \[([0-9 ]+)\]' % MIN, plain).group(1):
        raise SystemExit('already applied (or not a 3.2.2 tree)')

    def text_at(src, script, end, case):
        s = src.index(f'script {script} {{'); e = src.index(f'script {end} {{')
        m = re.compile(r'(\n        %d \{\n            assign-string local2 ")([^"]*)(")' % case).search(src, s, e)
        assert m, (script, case)
        return m

    def put(script, end, case, value):
        nonlocal base
        m = text_at(base, script, end, case); base = base[:m.start(2)] + value + base[m.end(2):]

    def nxt(script):     # the script after scr265 / scr266 in the file
        s = base.index(f'script {script} {{'); return re.search(r'\nscript (\S+) \{', base[s + 10:]).group(1)

    # ---- 1. Royals back (plain text and colour row) ----
    for script, case in (('scr265@265', KC - 100), ('scr266@266', KC)):
        put(script, nxt(script), case, text_at(plain, script, nxt(script), case).group(2))
    rowp = re.search(r'array-assign-row global597 %d \[([0-9 ]+)\]' % KC, plain).group(1)
    m = re.search(r'array-assign-row global597 %d \[([0-9 ]+)\]' % KC, base); base = base[:m.start(1)] + rowp + base[m.end(1):]
    # ---- 2. Moldy Trees into the Twins' slot ----
    t = MOLDY
    put('scr266@266', nxt('scr266@266'), MIN, t['name'])
    put('scr265@265', nxt('scr265@265'), MIN - 100, t['city'])
    m = re.search(r'array-assign-row global597 %d \[([0-9 ]+)\]' % MIN, base); row = list(map(int, m.group(1).split()))
    row[3] = t['bg']; row[4], row[5] = t['colors']; row[7:11] = t['uni']
    base = base[:m.start(1)] + ' '.join(map(str, row)) + base[m.end(1):]
    assert '        126 {\n            local1 = 1116\n' in base       # brown uniform code stays
    nt.wr(os.path.join(T, 'baseball.scu'), base)

    # ---- pictures: Royals back ----
    li = int(rowp.split()[0]) - 1; al = True; a = KC - 122
    gn, pn = 146 + li // 6, 315 + li // 6; gc, pc = 138 + li // 5, 307 + li // 5
    kc_jobs = [(1063, a), (1064, a), (1377, a), (644, a), (1543, nt.d1543(base, KC)), nt.TILE[KC],
               (157 + li // 6, li % 6), nt.BIG[KC], (gn, li % 6), (pn, li % 6), (gc, li % 5), (pc, li % 5),
               (1069, a), (1070, a), (1067, a), (1068, a)]
    am = MIN - 122
    restore_frames(kc_jobs, {(1063, am), (1064, am), (1377, am), (644, am), (1543, nt.d1543(base, MIN)), nt.TILE[MIN], nt.BIG[MIN]})

    # ---- pictures: Moldy Trees on 138 (newteams.py's picture code) ----
    logo = Image.open(os.path.join(LOGOS, t['key'] + '_cut.png')).convert('RGBA')
    x0, y0, x1, y1 = t['icon']
    icon = logo.crop((int(x0 * logo.width), int(y0 * logo.height), int(x1 * logo.width), int(y1 * logo.height)))
    icon = icon.crop(icon.getbbox())
    tid = MIN; alpha = tid - 122
    jobs = collections.defaultdict(lambda: ([], []))
    for n, f, art in [(1063, alpha, logo), (1377, alpha, icon), (644, alpha, icon), (1543, nt.d1543(base, tid), icon),
                      (*nt.TILE[tid], icon), (*nt.BIG[tid], logo)]:
        jobs[n][0].append(f); jobs[n][1].append(art)
    done = set()
    for n in sorted(jobs):
        if n in done: continue
        grp = next((g for g in nt.SHARED if n in g), (n,))
        nt.prepare_palette([(m, set(jobs[m][0]) if m in jobs else set()) for m in grp],
                           [im for m in grp if m in jobs for im in jobs[m][1]])
        done |= set(grp)
    li = int(re.search(r'array-assign-row global597 %d \[(\d+)' % tid, base).group(1)) - 1
    for n, kind in ((1063, 'logo'), (1377, 'icon'), (644, 'icon')):
        pal, idx = nt.allowed(n)
        W, H = Image.open(nt.frame_path(P, n, alpha)).size
        c = nt.transparent_fit(logo if kind == 'logo' else icon, (W, H), pad=0 if n == 644 else 1)
        q = nt.quant(c, pal, idx)
        nt.save(n, alpha, q, nt.frame_path(P, n, alpha))
        if n == 1063:
            from PIL import ImageFilter
            mm = q != nt.TR
            W2, H2 = Image.open(nt.frame_path(P, 1064, alpha)).size
            big = np.zeros((H + 2, W + 2), bool); big[1:-1, 1:-1] = mm
            dil = np.array(Image.fromarray(big.astype(np.uint8) * 255).filter(ImageFilter.MaxFilter(3))) > 0
            ol = np.full((H2, W2), nt.TR, np.uint8)
            e = (dil & ~big)[:H2, :W2]
            ol[:e.shape[0], :e.shape[1]][e] = 15
            nt.save(1064, alpha, ol, nt.frame_path(P, 1064, alpha))
    a15 = nt.d1543(base, tid); nt.save(1543, a15, nt.disc_frame(1543, a15, icon), nt.frame_path(P, 1543, a15))
    n, f = nt.TILE[tid]; nt.save(n, f, nt.tile_frame(n, f, icon), nt.frame_path(P, n, f))
    n, f = 157 + li // 6, li % 6
    nt.save(n, f, nt.disc_frame(n, f, icon, t['bg'], KC), nt.frame_path(P, n, f))   # badge palette measured for 135's spot
    n, f = nt.BIG[tid]
    pal, idx = nt.allowed(n)
    W, H = Image.open(nt.frame_path(P, n, f)).size
    nt.save(n, f, nt.quant(nt.transparent_fit(logo, (W, H)), pal, idx), nt.frame_path(P, n, f))
    gn, pn = 146 + li // 6, 315 + li // 6; gc, pc = 138 + li // 5, 307 + li // 5
    nt.plate(gn, pn, li % 6, t['name']); nt.strip_pair(1069, 1070, alpha, t['name'].lower())
    nt.plate(gc, pc, li % 5, t['city']); nt.strip_pair(1067, 1068, alpha, t['city'].upper())
    print('done: Royals back on 135, Moldy Trees on 138')


if __name__ == '__main__':
    main()
