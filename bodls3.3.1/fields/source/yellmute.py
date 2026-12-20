#!/usr/bin/env python3
"""Mute online yells (BODLS 3.2.1): THUMB YELLS ON / OFF buttons on the Online Play sign-in screen.

  yellmute.py <tree>     (refuses a tree it is already in)

The thumbs up/down buttons in online games send a "yell" (network message 38): a kid's cheer or boo voice clip, and
for the other player's yells also a big thumb picture in the middle of the screen. With THUMB YELLS set to OFF, this
computer neither plays nor shows any yell, from either team. It only changes this computer; your own buttons still
send yells to the other player.

Setting: ScummVM settings key BODLSYellsOff (1 = off; on unless turned off). Read each time a yell arrives, so a change
counts straight away.
Numbers: global766 (the buttons' sprites/images), netlogon local scripts 2490-2494. Same layout and button picture
(image1095) as the bench players test build's setting, which is not in the numbered builds.
"""
import pathlib, re, sys

def main(tree):
    tree = pathlib.Path(tree)
    rd = lambda f: (tree / f).read_text(encoding='latin-1')
    wr = lambda f, s: (tree / f).write_text(s, encoding='latin-1', newline='')

    def edit(f, old, new):
        s = rd(f)
        if s.count(old) != 1: sys.exit(f'yellmute: {f}: anchor found {s.count(old)} times:\n{old}')
        wr(f, s.replace(old, new))

    if 'BODLSYellsOff' in rd('netstuff.scu'): sys.exit('yellmute: already in this tree')
    if 'global766@' in rd('project.scu'): sys.exit('yellmute: global766 already declared')
    if re.search(r'^local-script lsc249[0-4]@', rd('netlogon.scu'), re.M): sys.exit('yellmute: netlogon 2490-2494 in use')

    edit('project.scu', 'var global765@765\n', 'var global765@765\nvar global766@766\n')

    # the yell itself (netstuff scr352, message 38)
    edit('netstuff.scu', '''        38 {
            if (local11 != global402) {
                start-script.rec scr346 local1 local2
            } else {
                start-script scr345 (local11 == global402) local1 local2
            }
        }
''', '''        38 {
            if (read-system-ini.i32 "BODLSYellsOff" != 1) {
                if (local11 != global402) {
                    start-script.rec scr346 local1 local2
                } else {
                    start-script scr345 (local11 == global402) local1 local2
                }
            }
        }
''')

    # the setting on the Online Play sign-in screen (netlogon)
    edit('netlogon.scu', '''    start-script lsc2092
    global669 = 2095
}
''', '''    start-script lsc2092
    global669 = 2095
    start-script lsc2490
}
''')
    edit('netlogon.scu', 'exit {\n    start-script lsc2072\n', 'exit {\n    start-script lsc2493\n    start-script lsc2072\n')
    s = rd('netlogon.scu'); m = re.search(r'^enter \{\n', s, re.M)
    code = '''local-script lsc2490@2490 {
    var local0 local1 local2

    start-script lsc2493
    dim-array.i16 global766 9
    global766[6] = call-script scr78
    palette.init global766[6]
    palette.from-image 1095 0
    palette.end
    global766[0] = call-script scr30
    global766[5] = call-script scr75
    global766[8] = call-script scr75
    image.init global766[5]
    image.new
    image.width 112
    image.height 20
    image.end
    image.init global766[5]
    image.draw-box 0 0 112 20 26251
    image.end
    assign-string local0 "THUMB YELLS"
    local1 = call-script scr45 local0 1239 global766[8] global766[6]
    undim local0
    image.init global766[8]
    image.at (56 - local1 / 2) 0
    image.render-target global766[5]
    image.flags 1
    image.draw
    image.end
    sprite.init global766[0]
    sprite.new
    sprite.image global766[5]
    sprite.update-type 0
    sprite.order 50
    sprite.at 494 337
    global766[1] = call-script scr30
    sprite.init global766[1]
    sprite.new
    sprite.image image1095
    sprite.animation-type 0
    sprite.update-type 2
    sprite.order 50
    sprite.palette global766[6]
    sprite.at (496 + 147) (362 + 41)
    global219[global766[1]][1] = 2491
    global219[global766[1]][3] = 2492
    global219[global766[1]][4] = 0
    start-script lsc2494
}

local-script lsc2494@2494 {
    if (not global766) {
        stop-script 0
    }
    sprite.init global766[1]
    if (read-system-ini.i32 "BODLSYellsOff" == 1) {
        sprite.state 1
    } else {
        sprite.state 0
    }
}

local-script lsc2491@2491 {
    var local0 local1

    if (not global766) {
        stop-script 0
    }
    local1 = iif (global523 == 3) global524 global13
    if (local1 < 476 + 52 + 8) {
        write-system-ini.i32 "BODLSYellsOff" 0
    } else {
        write-system-ini.i32 "BODLSYellsOff" 1
    }
    start-script lsc2494
    start-script lsc2492
}

local-script lsc2492@2492 {
    var local0 local1

    if (read-system-ini.i32 "BODLSYellsOff" == 1) {
        assign-string local0 "Thumb Yells: OFF"
    } else {
        assign-string local0 "Thumb Yells: ON"
    }
    assign-string local1 "The thumbs up and down cheers in online games, from both teams.  Only changes your computer."
    start-script scr86 local0 local1
    undim local0
    undim local1
}

local-script lsc2493@2493 {
    var local0

    if global766 {
        for local0 = 0 to 1 + {
            if global766[local0] {
                start-script scr31 global766[local0]
                global766[local0] = 0
            }
        }
        if global766[5] {
            start-script scr76 global766[5]
        }
        if global766[8] {
            start-script scr76 global766[8]
        }
        if global766[6] {
            start-script scr79 global766[6]
        }
        undim global766
        global766 = 0
    }
}
'''
    wr('netlogon.scu', s[:m.start()] + code + '\n' + s[m.start():])
    print('yellmute ok')

if __name__ == '__main__':
    main(sys.argv[1])
