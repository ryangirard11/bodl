#!/usr/bin/env python3
"""BODLS 3.2.5 replay screen (2026-12-15), applied after replayrec.py, replayrec2.py, replayplay.py.

  replayui.py <extracted tree>     (refuses a tree it is already in)

WHAT IT ADDS
  * A green "Replays" sign on the main menu (room baseball, under the Single Game window). Hover text in the bottom bar.
  * Click it: a panel lists your recorded online games (newest first, < > to switch game) and, for the game shown,
    every at-bat that has a checkpoint copy, 8 per page: "Top 1 - 0 outs - You 0, OPP 2 - CHICO PAPPAS (your team)".
    Click an at-bat: the replay (replayplay.py, scr453) starts there and runs to the end of the recording; Esc stops it.
  * The recorder keeps replay_index.ini in the save folder (written at each checkpoint copy) and keeps the newest 10
    games: when an 11th starts, the oldest one's .rpb, .rec text and checkpoint copies are deleted.

replay_index.ini:  [list] n = games ever indexed (slot numbers go up; only the last 10 slots are shown)
                   [g<slot>] s, g, opp (string), n = at-bats listed, and per listed at-bat j = 1..n:
                   a<j> at-bat, h<j> half, o<j> outs, r<j> runs (mine * 100 + theirs), b<j> batter kid, t<j> 1 = my team bats

NUMBERS: globals 792 (sign sprite), 793 (panel state array), 794 (text scratch), 795 (index slot of the game being
recorded), 796 (its key: session * 10000 + game), 797 (sign palette), 798-799 (sign pictures: normal, mouse over); global scripts 454 (panel), 455 (draw panel), 456 (click),
457 (element under the mouse), 458 (sign hover), 459 (put the sign up); index_MAXS 454 -> 460;
images 2313 (panel), 2314 (row), 2315 (arrows: older, newer), 2316 (highlight: row, arrow, button),
2317 (buttons: prev page, back, next page), 2318 (sign: normal, mouse over); index_MAXS images 2313 -> 2319.
Paint and file reads only; nothing here runs during an online game except the index writes.
"""
import pathlib, struct, sys

PW, PH = 560, 432
PX, PY = (640 - PW) // 2, (480 - PH) // 2
RX, RW = 20, 520
SUB_Y, SUB_H = 48, 28
AW = 40
ROW_Y0, ROW_STEP, ROW_H, ROWS = 84, 34, 30, 8
BY, BH, BW, BGAP = 368, 46, 160, 20
SIGN_X, SIGN_Y, SIGN_W, SIGN_H = 52, 318, 148, 38
KEEP = 10
TRANS, CREAM, TAN, BLACK, GREEN, WHITE, DTAN, YELLOW, DGREEN = 5, 49, 137, 205, 204, 15, 136, 251, 207
IMG = dict(panel=2313, row=2314, arrow=2315, hi=2316, btn=2317, sign=2318)
G_SIGN, G_ST, G_TXT, G_SLOT, G_KEY = 'global792', 'global793', 'global794', 'global795', 'global796'
INDEX = 'sprintf {v} "%sreplay_index.ini" global238'


def elem_box(e):
    """screen box of panel element e: 0-7 rows, 8 older game, 9 newer game, 10 prev page, 11 back, 12 next page"""
    if e < 8:
        return PX + RX, PY + ROW_Y0 + e * ROW_STEP, RW, ROW_H
    if e == 8:
        return PX + RX, PY + SUB_Y, AW, SUB_H
    if e == 9:
        return PX + RX + RW - AW, PY + SUB_Y, AW, SUB_H
    return PX + RX + (e - 10) * (BW + BGAP), PY + BY, BW, BH


def make_art(tree):
    from PIL import Image, ImageDraw, ImageFont
    pal = (tree / 'miscresources/image637/RGBS.bin').read_bytes()
    fonts = ['/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf',
             '/usr/share/fonts/truetype/dejavu/DejaVuSansCondensed-Bold.ttf', r'C:\Windows\Fonts\arialbd.ttf']
    fp = next(f for f in fonts if pathlib.Path(f).exists())

    def bmp(m):
        w, h = m.size
        st = (w + 3) & ~3
        px = m.tobytes()
        rows = b''.join(px[y * w:(y + 1) * w] + b'\0' * (st - w) for y in range(h))
        ptab = b''.join(bytes([pal[i * 3 + 2], pal[i * 3 + 1], pal[i * 3], 0]) for i in range(256))
        off = 14 + 40 + 1024
        return (b'BM' + struct.pack('<IHHI', off + len(rows), 0, 0, off) +
                struct.pack('<IiiHHIIiiII', 40, w, -h, 1, 8, 0, len(rows), 2835, 2835, 256, 0) + ptab + rows)

    def canvas(w, h):
        m = Image.new('P', (w, h), TRANS)
        return m, ImageDraw.Draw(m)

    def centered(d, w, h, text, size, fill, y=None):
        f = ImageFont.truetype(fp, size)
        tw = f.getlength(text)
        bb = f.getbbox(text)
        d.text(((w - tw) / 2, y if y is not None else (h - (bb[3] - bb[1])) / 2 - bb[1]), text, font=f, fill=fill)

    art = {}
    m, d = canvas(PW, PH)
    d.rounded_rectangle([0, 0, PW - 1, PH - 1], radius=18, fill=BLACK)
    d.rounded_rectangle([3, 3, PW - 4, PH - 4], radius=16, fill=TAN)
    d.rounded_rectangle([11, 11, PW - 12, PH - 12], radius=10, fill=CREAM)
    centered(d, PW, 0, 'REPLAYS', 24, GREEN, y=14)
    d.line([16, 43, PW - 17, 43], fill=WHITE, width=1)
    d.rounded_rectangle([RX + AW + 4, SUB_Y, RX + RW - AW - 5, SUB_Y + SUB_H - 1], radius=7, fill=DGREEN)
    art[IMG['panel']] = [bmp(m)]

    m, d = canvas(RW, ROW_H)
    d.rounded_rectangle([0, 0, RW - 1, ROW_H - 1], radius=8, fill=GREEN)
    d.rounded_rectangle([2, 2, RW - 3, ROW_H - 3], radius=6, fill=DGREEN)
    art[IMG['row']] = [bmp(m)]

    arrows = []
    for left in (1, 0):
        m, d = canvas(AW, SUB_H)
        d.rounded_rectangle([0, 0, AW - 1, SUB_H - 1], radius=7, fill=GREEN)
        cx, cy = AW / 2, SUB_H / 2
        pts = [(cx + 7, cy - 8), (cx + 7, cy + 8), (cx - 7, cy)] if left else [(cx - 7, cy - 8), (cx - 7, cy + 8), (cx + 7, cy)]
        d.polygon(pts, fill=WHITE)
        arrows.append(bmp(m))
    art[IMG['arrow']] = arrows

    his = []
    for w, h, r in ((RW, ROW_H, 8), (AW, SUB_H, 7), (BW, BH, 10)):
        m, d = canvas(w, h)
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=r, outline=YELLOW, width=3)
        his.append(bmp(m))
    art[IMG['hi']] = his

    btns = []
    for label in ('< PAGE', 'BACK', 'PAGE >'):
        m, d = canvas(BW, BH)
        d.rounded_rectangle([0, 0, BW - 1, BH - 1], radius=10, fill=DTAN)
        d.rounded_rectangle([2, 2, BW - 3, BH - 3], radius=8, fill=TAN)
        centered(d, BW, BH, label, 18, GREEN)
        btns.append(bmp(m))
    art[IMG['btn']] = btns

    signs = []
    for hover in (0, 1):
        m, d = canvas(SIGN_W, SIGN_H)
        d.rounded_rectangle([0, 0, SIGN_W - 1, SIGN_H - 1], radius=6, fill=YELLOW if hover else BLACK)
        d.rounded_rectangle([3, 3, SIGN_W - 4, SIGN_H - 4], radius=4, fill=GREEN)
        f = ImageFont.truetype(fp, 22)
        t = 'Replays'
        tw = f.getlength(t)
        bb = f.getbbox(t)
        x, y = (SIGN_W - tw) / 2, (SIGN_H - (bb[3] - bb[1])) / 2 - bb[1]
        for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1), (-1, 1), (1, -1)):
            d.text((x + dx, y + dy), t, font=f, fill=DGREEN)
        d.text((x, y), t, font=f, fill=YELLOW)
        signs.append(bmp(m))
    art[IMG['sign']] = signs
    return art


def scripts():
    hit = ''.join(f'''    if (local0 >= {elem_box(e)[0]} && local0 < {elem_box(e)[0] + elem_box(e)[2]} && local1 >= {elem_box(e)[1]} && local1 < {elem_box(e)[1] + elem_box(e)[3]}) {{
        local3 = {e}
    }}
''' for e in range(13))
    hipos = ''.join(f'''            {e} {{
                sprite.at {elem_box(e)[0]} {elem_box(e)[1]}
            }}
''' for e in range(13))
    return f'''
script scr457@457 {{
    var local0 local1 local2 local3

    ; element of the replay panel under the mouse (-1 none; only the ones that are shown)
    local3 = -1
    if (not {G_ST}) {{
        return local3
    }}
    if (global523 == 3) {{
        local0 = global524
        local1 = global525
    }} else {{
        local0 = global13
        local1 = global14
    }}
{hit}    if (local3 >= 0) {{
        if (not {G_ST}[30 + local3]) {{
            local3 = -1
        }}
    }}
    return local3
}}

script scr455@455 {{
    var local0 local1 local2 local3 local4 local5 local6 local7 local8 local9 local10 local11 local12 local13 local14

    ; draw the replay panel for game slot {G_ST}[3], page {G_ST}[4] into a new picture, show it
    local0 = 0
    {INDEX.format(v='local0')}
    local1 = {G_ST}[3]
    local2 = 0
    sprintf local2 "g%d" local1
    {G_ST}[17] = read-ini.i32 local0 local2 "s"
    {G_ST}[18] = read-ini.i32 local0 local2 "g"
    {G_ST}[7] = read-ini.i32 local0 local2 "n"
    if {G_TXT} {{
        undim {G_TXT}
    }}
    {G_TXT} = read-ini.string local0 local2 "opp"
    local3 = {G_ST}[7] - 1
    local4 = local3 / {ROWS}
    if ({G_ST}[4] > local4) {{
        {G_ST}[4] = local4
    }}
    if ({G_ST}[4] < 0) {{
        {G_ST}[4] = 0
    }}
    for local5 = 0 to 12 + {{
        {G_ST}[30 + local5] = 0
    }}
    if {G_ST}[1] {{
        start-script scr76 {G_ST}[1]
    }}
    local6 = call-script scr75
    {G_ST}[1] = local6
    image.init local6
    image.new
    image.width {PW}
    image.height {PH}
    image.end
    image.init local6
    image.draw-box 0 0 {PW} {PH} 5
    image.end
    image.init image{IMG["panel"]}
    image.palette {G_ST}[11]
    image.at 0 0
    image.state 0
    image.render-target local6
    image.draw
    image.end
    local7 = 0
    if ({G_ST}[7] <= 0) {{
        assign-string local7 "No recorded online games yet"
    }} else {{
        local8 = {G_ST}[5] - local1 + 1
        if (local8 == 1) {{
            sprintf local7 "Newest game:  vs %s" {G_TXT}
        }} else {{
            sprintf local7 "%d games ago:  vs %s" (local8 - 1) {G_TXT}
        }}
    }}
    start-script scr441 local6 local7 {G_ST}[10] {RX + AW + 10} {SUB_Y + 4} {RW - 2 * AW - 20} {SUB_H - 8} 0
    undim local7
    local7 = 0
    if ({G_ST}[3] > 1 && {G_ST}[3] > {G_ST}[5] - {KEEP - 1}) {{
        {G_ST}[38] = 1
        image.init image{IMG["arrow"]}
        image.palette {G_ST}[11]
        image.at {RX} {SUB_Y}
        image.state 0
        image.render-target local6
        image.draw
        image.end
    }}
    if ({G_ST}[3] < {G_ST}[5]) {{
        {G_ST}[39] = 1
        image.init image{IMG["arrow"]}
        image.palette {G_ST}[11]
        image.at {RX + RW - AW} {SUB_Y}
        image.state 1
        image.render-target local6
        image.draw
        image.end
    }}
    for local9 = 0 to {ROWS - 1} + {{
        local10 = {G_ST}[4] * {ROWS} + local9 + 1
        {G_ST}[20 + local9] = 0
        if (local10 <= {G_ST}[7]) {{
            local11 = 0
            sprintf local11 "a%d" local10
            {G_ST}[20 + local9] = read-ini.i32 local0 local2 local11
            undim local11
            sprintf local11 "h%d" local10
            local12 = read-ini.i32 local0 local2 local11
            undim local11
            sprintf local11 "o%d" local10
            local13 = read-ini.i32 local0 local2 local11
            undim local11
            sprintf local11 "r%d" local10
            local14 = read-ini.i32 local0 local2 local11
            undim local11
            sprintf local11 "b%d" local10
            local5 = read-ini.i32 local0 local2 local11
            undim local11
            sprintf local11 "t%d" local10
            local8 = read-ini.i32 local0 local2 local11
            undim local11
            local11 = 0
            {G_ST}[30 + local9] = 1
            image.init image{IMG["row"]}
            image.palette {G_ST}[11]
            image.at {RX} ({ROW_Y0} + local9 * {ROW_STEP})
            image.state 0
            image.render-target local6
            image.draw
            image.end
            start-script scr229 local5
            local7 = 0
            if (local12 % 2) {{
                sprintf local7 "Bot %d - %d out - You %d  %s %d - %s" (local12 / 2 + 1) local13 (local14 / 100) {G_TXT} (local14 % 100) global263
            }} else {{
                sprintf local7 "Top %d - %d out - You %d  %s %d - %s" (local12 / 2 + 1) local13 (local14 / 100) {G_TXT} (local14 % 100) global263
            }}
            start-script scr441 local6 local7 {G_ST}[10] {RX + 12} ({ROW_Y0 + 6} + local9 * {ROW_STEP}) {RW - 24} {ROW_H - 10} 1
            undim local7
            local7 = 0
        }}
    }}
    for local9 = 0 to 2 + {{
        local10 = 0
        if (local9 == 0 && {G_ST}[4] > 0) {{
            local10 = 1
        }}
        if (local9 == 1) {{
            local10 = 1
        }}
        if (local9 == 2 && {G_ST}[4] < local4) {{
            local10 = 1
        }}
        if local10 {{
            {G_ST}[40 + local9] = 1
            image.init image{IMG["btn"]}
            image.palette {G_ST}[11]
            image.at ({RX} + local9 * {BW + BGAP}) {BY}
            image.state local9
            image.render-target local6
            image.draw
            image.end
        }}
    }}
    undim local2
    undim local0
    if (not {G_ST}[0]) {{
        {G_ST}[0] = call-script scr30
        sprite.init {G_ST}[0]
        sprite.new
        sprite.order 20000
        sprite.update-type 0
    }}
    sprite.init {G_ST}[0]
    sprite.image {G_ST}[1]
    sprite.at {PX} {PY}
    {G_ST}[8] = -1
    if {G_ST}[2] {{
        sprite.init {G_ST}[2]
        sprite.at -500 -500
    }}
}}

script scr456@456 {{
    var local0 local1

    ; click on the replay panel
    if (not {G_ST}) {{
        stop-script 0
    }}
    if {G_ST}[9] {{
        stop-script 0
    }}
    local1 = call-script scr457
    case local1 {{
        -1 {{
            stop-script 0
        }}
        8 {{
            {G_ST}[3] = {G_ST}[3] - 1
            {G_ST}[4] = 0
            start-script scr455
        }}
        9 {{
            {G_ST}[3] = {G_ST}[3] + 1
            {G_ST}[4] = 0
            start-script scr455
        }}
        10 {{
            {G_ST}[4] = {G_ST}[4] - 1
            start-script scr455
        }}
        11 {{
            {G_ST}[9] = -1
        }}
        12 {{
            {G_ST}[4] = {G_ST}[4] + 1
            start-script scr455
        }}
        else {{
            if ({G_ST}[20 + local1] > 0) {{
                {G_ST}[9] = {G_ST}[20 + local1]
            }}
        }}
    }}
    start-script scr13
}}

script scr454@454 {{
    var local0 local1 local2 local3 local4 local5 local6

    ; the replay panel (opened by the main menu sign)
    if {G_ST} {{
        stop-script 0
    }}
    dim-array.i32 {G_ST} 48
    for local0 = 0 to 48 + {{
        {G_ST}[local0] = 0
    }}
    local1 = 0
    {INDEX.format(v='local1')}
    {G_ST}[5] = read-ini.i32 local1 "list" "n"
    undim local1
    local1 = 0
    {G_ST}[3] = {G_ST}[5]
    {G_ST}[12] = global234
    {G_ST}[13] = global669
    {G_ST}[14] = global33
    {G_ST}[15] = global19
    {G_ST}[16] = global20
    local2 = call-script scr78
    palette.init local2
    palette.from-image {IMG["panel"]} 0
    palette.end
    local3 = call-script scr78
    palette.init local3
    palette.from-image 1240 0
    palette.end
    {G_ST}[11] = local2
    {G_ST}[10] = local3
    if {G_SIGN} {{
        sprite.init {G_SIGN}
        sprite.at -500 -500
    }}
    start-script scr455
    for local0 = 0 to 2 + {{
        local1 = call-script scr75
        {G_ST}[44 + local0] = local1
        image.init local1
        image.new
        if (local0 == 0) {{
            image.width {RW}
            image.height {ROW_H}
        }} else if (local0 == 1) {{
            image.width {AW}
            image.height {SUB_H}
        }} else {{
            image.width {BW}
            image.height {BH}
        }}
        image.end
        image.init local1
        image.draw-box 0 0 {BW + RW} {BH + ROW_H} 5
        image.end
        image.init image{IMG["hi"]}
        image.palette {G_ST}[11]
        image.at 0 0
        image.state local0
        image.render-target local1
        image.draw
        image.end
    }}
    local1 = 0
    {G_ST}[2] = call-script scr30
    sprite.init {G_ST}[2]
    sprite.new
    sprite.image {G_ST}[44]
    sprite.order 20002
    sprite.update-type 0
    sprite.at -500 -500
    global33 = 22
    if global578 {{
        stop-script global578
    }}
    start-script scr17
    global234 = 456
    global669 = 0
    userput-on
    if (global523 == 1) {{
        cursor-on
    }} else if (global20 == 0) {{
        stop-script scr33
        start-script scr31 global526
        global526 = 0
    }} else {{
        start-script scr34
    }}
    do {{
        local4 = call-script scr457
        if (local4 != {G_ST}[8]) {{
            sprite.init {G_ST}[2]
            case local4 {{
{hipos}                else {{
                    sprite.at -500 -500
                }}
            }}
            if (local4 >= 0 && local4 < 8) {{
                sprite.image {G_ST}[44]
            }} else if (local4 == 8 || local4 == 9) {{
                sprite.image {G_ST}[45]
            }} else {{
                sprite.image {G_ST}[46]
            }}
            {G_ST}[8] = local4
        }}
        break-here
    }} until {G_ST}[9]
    local5 = {G_ST}[9]
    local6 = {G_ST}[17] * 10000 + {G_ST}[18]
    for local0 = 0 to 2 + {{
        if {G_ST}[local0] {{
            if (local0 == 1) {{
                start-script scr76 {G_ST}[1]
            }} else {{
                start-script scr31 {G_ST}[local0]
            }}
        }}
    }}
    for local0 = 44 to 46 + {{
        if {G_ST}[local0] {{
            start-script scr76 {G_ST}[local0]
        }}
    }}
    start-script scr79 {G_ST}[10]
    start-script scr79 {G_ST}[11]
    global234 = {G_ST}[12]
    global669 = {G_ST}[13]
    global33 = {G_ST}[14]
    if global578 {{
        start-script global578
    }} else {{
        start-script scr17
    }}
    undim {G_ST}
    {G_ST} = 0
    if {G_TXT} {{
        undim {G_TXT}
        {G_TXT} = 0
    }}
    if {G_SIGN} {{
        sprite.init {G_SIGN}
        sprite.at {SIGN_X} {SIGN_Y}
    }}
    if (local5 > 0) {{
        start-script scr453 (local6 / 10000) (local6 % 10000) local5 0
    }}
}}

script scr458@458 {{
    var local0 local1 local2

    ; mouse over the Replays sign
    sprite.init local0
    sprite.image global799
    assign-string local1 "Replays"
    assign-string local2 "click here to watch your recorded online games again."
    start-script scr86 local1 local2
    undim local1
    undim local2
    while (global230 == local0 && global231 == 2) {{
        break-here
    }}
    if ({G_SIGN} == local0) {{
        sprite.init local0
        sprite.image global798
    }}
}}

script scr459@459 {{
    var local0 local1 local2

    ; local0 = 0: put the Replays sign on the main menu; else (sign clicked) open the panel
    if local0 {{
        if (not (script-running scr454)) {{
            start-script scr454
        }}
        stop-script 0
    }}
    if {G_SIGN} {{
        start-script scr31 {G_SIGN}
        {G_SIGN} = 0
    }}
    if global798 {{
        start-script scr76 global798
        start-script scr76 global799
        global798 = 0
        global799 = 0
    }}
    if global797 {{
        start-script scr79 global797
        global797 = 0
    }}
    local1 = call-script scr78
    palette.init local1
    palette.from-image {IMG["sign"]} 0
    palette.end
    for local0 = 0 to 1 + {{
        local2 = call-script scr75
        image.init local2
        image.new
        image.width {SIGN_W}
        image.height {SIGN_H}
        image.end
        image.init local2
        image.draw-box 0 0 {SIGN_W} {SIGN_H} 5
        image.end
        image.init image{IMG["sign"]}
        image.palette local1
        image.at 0 0
        image.state local0
        image.render-target local2
        image.draw
        image.end
        if local0 {{
            global799 = local2
        }} else {{
            global798 = local2
        }}
    }}
    local0 = 0
    {G_SIGN} = call-script scr30
    if (not {G_SIGN}) {{
        stop-script 0
    }}
    sprite.init {G_SIGN}
    sprite.new
    sprite.image global798
    sprite.animation-type 0
    sprite.order 1900
    sprite.update-type 2
    sprite.at {SIGN_X} {SIGN_Y}
    global219[{G_SIGN}][1] = 459
    global219[{G_SIGN}][3] = 458
    global797 = local1
}}
'''


INDEX_WRITE = f'''                ; replay index for the Replays panel (replayui.py)
                local17 = global740 * 10000 + global741
                local15 = 0
                {INDEX.format(v='local15')}
                if ({G_KEY} != local17) {{
                    {G_KEY} = local17
                    {G_SLOT} = read-ini.i32 local15 "list" "n"
                    inc {G_SLOT}
                    write-ini.i32 local15 "list" "n" {G_SLOT}
                    local18 = 0
                    sprintf local18 "g%d" {G_SLOT}
                    write-ini.i32 local15 local18 "s" global740
                    write-ini.i32 local15 local18 "g" global741
                    write-ini.i32 local15 local18 "n" 0
                    write-ini.string local15 local18 "opp" global544
                    undim local18
                    local18 = 0
                    if ({G_SLOT} > {KEEP}) {{
                        ; keep the newest {KEEP} games: delete the files of the game {KEEP} slots back
                        sprintf local18 "g%d" ({G_SLOT} - {KEEP})
                        local16 = read-ini.i32 local15 local18 "s"
                        local19 = read-ini.i32 local15 local18 "g"
                        local14 = read-ini.i32 local15 local18 "n"
                        undim local18
                        local18 = 0
                        if (local16 || local19) {{
                            sprintf local18 "%sreplay_s%d_g%d.rpb" global238 local16 local19
                            delete-file local18
                            undim local18
                            for local13 = -1 to 41 + {{
                                if (local13 == 41) {{
                                    local14 = 99
                                }} else {{
                                    local14 = local13
                                }}
                                local18 = 0
                                sprintf local18 "%sreplay_s%d_g%d_h%d.rec" global238 local16 local19 local14
                                delete-file local18
                                undim local18
                            }}
                            for local13 = 1 to 150 + {{
                                local18 = 0
                                sprintf local18 "%sonline_RPL%dx%dx%d_0.sav" global238 local16 local19 local13
                                delete-file local18
                                undim local18
                            }}
                            local18 = 0
                        }}
                    }}
                }}
                local18 = 0
                sprintf local18 "g%d" {G_SLOT}
                local14 = read-ini.i32 local15 local18 "n"
                inc local14
                write-ini.i32 local15 local18 "n" local14
                local19 = 0
                sprintf local19 "a%d" local14
                write-ini.i32 local15 local18 local19 global772
                undim local19
                sprintf local19 "h%d" local14
                write-ini.i32 local15 local18 local19 global309
                undim local19
                sprintf local19 "o%d" local14
                write-ini.i32 local15 local18 local19 global291
                undim local19
                local13 = 0
                local16 = 0
                if global310 {{
                    local13 = global310[0][7]
                    local16 = global310[1][7]
                }}
                sprintf local19 "r%d" local14
                write-ini.i32 local15 local18 local19 (local13 * 100 + local16)
                undim local19
                sprintf local19 "b%d" local14
                write-ini.i32 local15 local18 local19 global292
                undim local19
                sprintf local19 "t%d" local14
                write-ini.i32 local15 local18 local19 (global294 == 0)
                undim local19
                undim local18
                undim local15
'''


def main(tree):
    tree = pathlib.Path(tree)
    rd = lambda f: (tree / f).read_text(encoding='latin-1')
    wr = lambda f, s: (tree / f).write_text(s, encoding='latin-1', newline='')

    def sub(s, old, new, what, count=1):
        if s.count(old) != count:
            sys.exit(f'replayui: {what}: anchor found {s.count(old)} times:\n{old}')
        return s.replace(old, new)

    p = rd('project.scu')
    if 'global775@775' not in p:
        sys.exit('replayui: apply replayrec.py, replayrec2.py and replayplay.py first')
    if 'global792@792' in p:
        sys.exit('replayui: already in this tree (global792 declared)')
    p = sub(p, 'var global791@791\n', 'var global791@791\n' + ''.join(f'var global{k}@{k}\n' for k in range(792, 800)),
            'globals')
    wr('project.scu', p)

    m = tree / 'index_MAXS.bin'
    d = bytearray(m.read_bytes())
    v = list(struct.unpack('<%dH' % (len(d) // 2), d))
    if v[10] != 454 or v[15] != 2313:
        sys.exit(f'replayui: index_MAXS scripts {v[10]} images {v[15]}, expected 454 and 2313')
    v[10] = 460
    v[15] = 2319
    if m.is_symlink():
        m.unlink()
    m.write_bytes(struct.pack('<%dH' % len(v), *v))

    art = make_art(tree)
    mr = rd('miscresources.scu').rstrip('\n') + '\n'
    for num, pics in art.items():
        if f'image{num}@{num}' in mr:
            sys.exit(f'replayui: image {num} already used')
        dd = tree / 'miscresources' / f'image{num}'
        dd.mkdir(parents=True, exist_ok=True)
        (dd / 'RGBS.bin').write_bytes((tree / 'miscresources/image637/RGBS.bin').read_bytes())
        parts = []
        for i, data in enumerate(pics):
            (dd / f'{i:04d}.bmp').write_bytes(data)
            parts.append(f'    awiz {{\n        wizh\n        wizd 1 "miscresources/image{num}/{i:04d}.bmp"\n    }}\n')
        mr += (f'mult image{num}@{num} {{\n    raw-block DEFA {{\n        raw-block RGBS "miscresources/image{num}/RGBS.bin"\n    }}\n'
               + ''.join(parts) + '    indices [' + ' '.join(str(i) for i in range(len(pics))) + ']\n}\n')
    wr('miscresources.scu', mr)

    b = rd('baseball.scu')
    # the index line at each checkpoint copy (replayrec2's block in scr448)
    b = sub(b, '''                start-script scr450 8 global402 0 global772 global757
''', '''                start-script scr450 8 global402 0 global772 global757
''' + INDEX_WRITE, 'index write')
    # main menu: put the sign up on enter, take it down on exit
    b = sub(b, '    start-script scr300\n', '    start-script scr300\n    start-script scr459 0\n', 'menu enter')
    i = b.index('exit {\n    global640 = 0\n    start-script scr84\n    start-script scr31 room1\n')
    b = b[:i] + 'exit {\n    if global793 {\n        global793[9] = -1\n    }\n    if global792 {\n        start-script scr31 global792\n        global792 = 0\n    }\n    if global797 {\n        start-script scr79 global797\n        global797 = 0\n    }\n    if global798 {\n        start-script scr76 global798\n        start-script scr76 global799\n        global798 = 0\n        global799 = 0\n    }\n' + b[i + len('exit {\n'):]
    b = b.rstrip('\n') + '\n' + scripts()
    wr('baseball.scu', b)
    print('replayui applied to', tree)


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
