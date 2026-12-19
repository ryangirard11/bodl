#!/usr/bin/env python3
"""Adds the REPORT STATS button to the game-over screen (the matchup room after a game).

Clicking it writes <save folder>/report_s<session>_g<game>.txt next to the stats file the stats log already writes
(stats_s<session>_g<game>.txt). The stats reporter (report_stats.ps1) sees that file and sends the game to the
league's Google Sheet. The game itself can't reach the internet, so the file is the hand-off.

Needs statslog.py (in the patches already). Usage: python3 reportstats.py <tree> <VERSION>
Uses: globals 750 (button sprite) and 751 (clicked flag), global scripts 445 (click) and 446 (make button),
image 2300 (the button, 3 states)."""
import pathlib, struct, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

tree = pathlib.Path(sys.argv[1]); VERSION = sys.argv[2]
rd = lambda f: (tree / f).read_text(encoding='latin-1')
def wr(f, s): (tree / f).write_text(s, encoding='latin-1')
def edit(f, old, new):
    s = rd(f)
    if s.count(old) != 1: sys.exit(f'reportstats {f}: anchor found {s.count(old)} times:\n{old}')
    wr(f, s.replace(old, new))

if 'scr445@445' in rd('baseball.scu'):
    sys.exit('reportstats: already applied')

# where the button sits on the 640x480 game-over screen (top-left corner)
BX, BY, BW, BH = 230, 228, 180, 32

# ---------------- the button picture: 0 normal, 1 mouse over, 2 saved ----------------
HERE = pathlib.Path(__file__).resolve().parent
ART = HERE / 'reportstats_art'          # ready-made button pictures (used when present, so no font is needed)
FONTS = ['/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf',
         r'C:\Windows\Fonts\arialbd.ttf']
# colours are indices in the game-over screen's palette (the low system colours other than 0/14/15 don't show true)
TRANS, BLACK, YELLOW, WHITE, GREEN, LGREEN, GOLD, BLUE = 5, 0, 14, 15, 213, 212, 177, 205
SYS = {0: (0, 0, 0), 5: (255, 0, 255), 14: (255, 255, 87), 15: (255, 255, 255), 213: (4, 136, 0), 212: (4, 180, 0),
       177: (248, 240, 0), 205: (0, 120, 200)}


def bmp_topdown(px):
    h, w = px.shape; st = (w + 3) & ~3
    rows = b''.join(bytes(r) + b'\0' * (st - w) for r in px)
    ptab = b''.join(bytes([*SYS.get(i, (0, 0, 0))[::-1], 0]) for i in range(256))
    off = 14 + 40 + 1024
    return (b'BM' + struct.pack('<IHHI', off + len(rows), 0, 0, off) +
            struct.pack('<IiiHHIIiiII', 40, w, -h, 1, 8, 0, len(rows), 2835, 2835, 256, 0) + ptab + rows)


def button(text, fill, edge, ink):
    W, H = BW, BH
    m = Image.new('P', (W, H), TRANS)
    d = ImageDraw.Draw(m)
    d.rounded_rectangle([0, 0, W - 1, H - 1], radius=9, fill=BLACK)
    d.rounded_rectangle([2, 2, W - 3, H - 3], radius=7, fill=edge)
    d.rounded_rectangle([4, 4, W - 5, H - 5], radius=5, fill=fill)
    f = ImageFont.truetype(next(x for x in FONTS if pathlib.Path(x).exists()), 16)
    tw = f.getlength(text); x = (W - tw) / 2; y = (H - 18) / 2
    for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1), (1, 1)):
        d.text((x + dx, y + dy), text, font=f, fill=BLACK)
    d.text((x, y), text, font=f, fill=ink)
    return np.array(m, dtype=np.uint8)


d = tree / 'miscresources' / 'image2300'; d.mkdir(parents=True, exist_ok=True)
if (ART / '0000.bmp').exists():
    pics = [(ART / f'{i:04d}.bmp').read_bytes() for i in range(3)]
else:
    pics = [bmp_topdown(px) for px in (button('REPORT STATS', GREEN, GOLD, WHITE),
                                       button('REPORT STATS', LGREEN, WHITE, YELLOW),
                                       button('STATS SAVED', BLUE, WHITE, WHITE))]
    ART.mkdir(exist_ok=True)
    for i, b in enumerate(pics): (ART / f'{i:04d}.bmp').write_bytes(b)
parts = []
for i, b in enumerate(pics):
    (d / f'{i:04d}.bmp').write_bytes(b)
    parts.append(f'    awiz {{\n        wizh\n        wizd 1 "miscresources/image2300/{i:04d}.bmp"\n    }}\n')
wr('miscresources.scu', rd('miscresources.scu').rstrip('\n') + '\n' +
   'mult image2300@2300 {\n' + ''.join(parts) + '    indices [0 1 2]\n}\n')

# ---------------- globals ----------------
edit('project.scu', 'var global746@746\n', 'var global746@746\nvar global750@750\nvar global751@751\n')

# ---------------- scripts ----------------
p = tree / 'baseball.scu'
p.write_text(rd('baseball.scu').rstrip('\n') + r'''

; ===== REPORT STATS button (reportstats.py) =====
; makes the button on the game-over screen
script scr446@446 {
    ; after the announcers' wrap-up (it plays over this screen), and only if still on the final score screen
    break-here.multi 2
    break-until (not (script-running 2089))
    if (global21 != 8 || not global470) {
        stop-script 0
    }
    if global750 {
        start-script scr31 global750
        global750 = 0
    }
    global751 = 0
    global750 = call-script scr30
    if (not global750) {
        stop-script 0
    }
    sprite.init global750
    sprite.new
    sprite.image image2300
    sprite.state 0
    sprite.animation-type 0
    sprite.order 1900
    sprite.update-type 2
    sprite.at %(BX)d %(BY)d
    global219[global750][1] = 445
    global219[global750][3] = 83
}

; the click: writes report_s<session>_g<game>.txt for the stats reporter
script scr445@445 {
    var local0 local1 local2 local3 local4

    if (global751 || not global750) {
        stop-script 0
    }
    global751 = 1
    sprite.init global750
    sprite.state 2
    sprintf local1 "%%sreport_s%%d_g%%d.txt" global238 global740 global741
    local2 = open-file local1 FOR-WRITE
    undim local1
    if (local2 < 0) {
        global751 = 0
        sprite.init global750
        sprite.state 0
        stop-script 0
    }
    local3 = -1
    if (global310[global445][0] == 1) {
        local3 = 0
    } else if (global310[global444][0] == 1) {
        local3 = 1
    }
    sprintf local1 "bodls_report=1%%c%%cversion=%(VERSION)s%%c%%csession=%%d%%c%%cgame=%%d%%c%%c" 13 10 13 10 global740 13 10 global741 13 10
    write-file.array.u8 local2 local1
    undim local1
    sprintf local1 "field=%%d%%c%%conline=%%d%%c%%cme=%%d%%c%%ccontrol=%%d %%d%%c%%c" global390 13 10 global399 13 10 local3 13 10 global310[global445][0] global310[global444][0] 13 10
    write-file.array.u8 local2 local1
    undim local1
    sprintf local1 "teams=%%d %%d%%c%%cruns=%%d %%d%%c%%chits=%%d %%d%%c%%cerrors=%%d %%d%%c%%c" global310[global445][2] global310[global444][2] 13 10 global310[global445][7] global310[global444][7] 13 10 global316[58] global316[59] 13 10 global316[60] global316[61] 13 10
    write-file.array.u8 local2 local1
    undim local1
    local4 = global309
    if (local4 > 50) {
        local4 = 50
    }
    sprintf local1 "halves=%%d%%c%%cline=" global309 13 10
    write-file.array.u8 local2 local1
    undim local1
    if (local4 > 0) {
        for local0 = 0 to (local4 - 1) + {
            sprintf local1 "%%d " global316[local0]
            write-file.array.u8 local2 local1
            undim local1
        }
    }
    sprintf local1 "%%c%%c" 13 10
    write-file.array.u8 local2 local1
    undim local1
    if global399 {
        if global543 {
            sprintf local1 "mycoach=%%s%%c%%c" global543 13 10
            write-file.array.u8 local2 local1
            undim local1
        }
        if global544 {
            sprintf local1 "oppcoach=%%s%%c%%c" global544 13 10
            write-file.array.u8 local2 local1
            undim local1
        }
    }
    sprintf local1 "end=1%%c%%c" 13 10
    write-file.array.u8 local2 local1
    undim local1
    close-file local2
}
''' % dict(BX=BX, BY=BY, VERSION=VERSION), encoding='latin-1')

# the button appears with the final score, and goes away when the screen is left
edit('matchup.scu', '''        start-script lsc2101
        local1 = 2
        start-script lsc2087
''', '''        start-script lsc2101
        local1 = 2
        start-script lsc2087
        start-script scr446
''')
edit('matchup.scu', '''exit {
    start-script scr84
''', '''exit {
    start-script scr84
    if global750 {
        start-script scr31 global750
        global750 = 0
    }
''')
# its tooltip, in the same strip the other buttons use
edit('matchup.scu', '''    case local1 {
        2 {
            case local0 {
                global595[1][0] {''', '''    if (local1 == 2 && global750 && local0 == global750) {
        if global751 {
            assign-string local2 "Stats saved"
            assign-string local3 "The stats reporter will send this game to the league sheet"
        } else {
            assign-string local2 "Report stats"
            assign-string local3 "click here to send this game's stats to the league sheet"
        }
    }
    case local1 {
        2 {
            case local0 {
                global595[1][0] {''')

# resource limits: global scripts up to 446, images up to 2300
mx = bytearray((tree / 'index_MAXS.bin').read_bytes()); v = list(struct.unpack('<22H', mx))
v[10] = max(v[10], 447); v[15] = max(v[15], 2301)
(tree / 'index_MAXS.bin').write_bytes(struct.pack('<22H', *v))
print('reportstats: REPORT STATS button added')
