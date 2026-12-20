#!/usr/bin/env python3
"""Online resume fix (BODLS 3.2.0): the save prompt never showed because the two computers' saves never "matched".

  resumefix.py <tree>      (the Fields/BODLS source with olsave + savepicker in it; refuses a tree it is already in)

WHY. The resume only offers a save that both computers have with the same checksum. The checksum covered:
  - the "rules" line, which included global345, each computer's own announcer on/off setting (CommentaryOff).
    If one player has commentary off and the other on, no save ever matched.
  - every kid's game stats (global314) and fatigue. Online, only the host's computer records stats as they happen;
    the guest gets them in batches, so at the moment of a save the two copies can differ.
When nothing matches, the host quietly starts a new game, which is exactly what Ryan saw.

FIX.
  1. "rules" no longer includes the announcer setting.
  2. the checksum now covers only the game situation both computers must agree on (inning, outs, length, field,
     teams, runs, batting order, lineups, batter, pitcher, score by inning, runners). The kids' stats and fatigue
     are still saved and loaded, just written after the checksum.
  3. a log of every resume check, resume_log.txt in ScummVM's save folder (both computers), so a failure can be
     traced: which saves each side had, what matched, what was picked and answered.
Saves from older builds have the old checksum, so they only match other old saves (both players need this build).

Numbers: global script 443 (append a line to resume_log.txt). No new globals, messages or pictures.
"""
import pathlib, re, struct, sys

LOG = 443


def logline(fmt, *args, ind=4):
    p = ' ' * ind
    a = (' ' + ' '.join(args)) if args else ''
    op = 'sprintf' if args else 'assign-string'
    return f'{p}{op} local9 "{fmt}"{a}\n{p}start-script scr{LOG} local9\n{p}undim local9\n{p}local9 = 0\n'


def main(tree):
    tree = pathlib.Path(tree)
    rd = lambda f: (tree / f).read_text(encoding='latin-1')
    wr = lambda f, s: (tree / f).write_text(s, encoding='latin-1', newline='')

    def block(s, head):
        if s.count(head) != 1: sys.exit(f'resumefix: {head!r} found {s.count(head)} times')
        i = s.index(head)
        return i, s.index('\n}\n', i) + 3

    def sub(body, old, new, what):
        if body.count(old) != 1: sys.exit(f'resumefix: {what}: anchor found {body.count(old)} times:\n{old}')
        return body.replace(old, new)

    b = rd('baseball.scu')
    if f'script scr{LOG}@{LOG}' in b: sys.exit('resumefix: already in this tree')
    if 'script scr437@437' not in b: sys.exit('resumefix: needs savepicker in the tree first')
    if re.search(rf'^script \S+@{LOG} ', ''.join(rd(p.name) for p in tree.glob('*.scu')), re.M):
        sys.exit(f'resumefix: global script {LOG} is already used')

    # ---------------------------------------------------------------- saving (batview lsc2480)
    v = rd('batview.scu')
    i, j = block(v, 'local-script lsc2480@2480 {\n')
    s = v[i:j]
    s = sub(s, 'sprintf local1 "rules=%d %d %d %d%c%c" global689 global686 global434 global345 13 10',
            'sprintf local1 "rules=%d %d %d%c%c" global689 global686 global434 13 10', 'rules line')
    SUM = '''    local2 = 0
    local4 = global756 - 1
    for local3 = local9 to local4 + {
        local2 = (local2 * 31 + global755[local3]) % 65521
    }
'''
    s = sub(s, SUM, '', 'checksum')
    s = sub(s, '    dim-array.u8 local6 273\n', SUM + '    dim-array.u8 local6 273\n', 'kids block')
    # the kids block must not touch local2 (it now holds the checksum until [end] is written)
    k0 = s.index('    dim-array.u8 local6 273\n'); k1 = s.index('    undim local6\n', k0)
    if re.search(r'\blocal2\b', s[k0:k1]): sys.exit('resumefix: kids block uses local2')
    v = v[:i] + s + v[j:]
    wr('batview.scu', v)

    # ---------------------------------------------------------------- the log, and log lines in the resume check
    log_script = f'''
script scr{LOG}@{LOG} {{
    var local0 local1 local2 local3 local4

    local1 = 0
    sprintf local1 "%sresume_log.txt" global238
    local2 = open-file local1 FOR-APPEND
    undim local1
    local1 = 0
    if (local2 < 0) {{
        stop-script 0
    }}
    sprintf local1 "%s%c%c" local0 13 10
    local3 = string-length local1
    dim-array.u8 local4 (local3 - 1)
    array-assign-slice local4 local1 0 0 0 (local3 - 1) 0 0 0 (local3 - 1)
    write-file.array.u8 local2 local4
    close-file local2
    undim local4
    undim local1
}}
'''
    i, j = block(b, 'script scr431@431 {\n')
    h = b[i:j]
    h = re.sub(r'^    var [^\n]*\n', '    var local0 local1 local2 local3 local4 local5 local6 local7 local8 local9\n', h, count=1, flags=re.M)
    h = sub(h, '''    global758 = 0
    if (not (global399 && global686 == 1)) {
        stop-script 0
    }
    start-script scr430
    if (not (global753[0] || global753[2] || global753[4])) {
        stop-script 0
    }
''', '''    global758 = 0
    if (not (global399 && global686 == 1)) {
''' + logline('host: not a Prince Rupert game (online %d, computer picks %d), no resume check', 'global399', 'global686', ind=8) + '''        stop-script 0
    }
    start-script scr430
''' + logline('host: resume check vs Coach %s, my saves %d/%d %d/%d %d/%d', 'global544', 'global753[0]', 'global753[1]', 'global753[2]', 'global753[3]', 'global753[4]', 'global753[5]') + '''    if (not (global753[0] || global753[2] || global753[4])) {
        stop-script 0
    }
''', 'host start')
    h = sub(h, '''    if (not global754[0]) {
        undim local0
        stop-script 0
    }
''', '''    if (not global754[0]) {
''' + logline('host: no answer from the guest (older build?), new game', ind=8) + '''        undim local0
        stop-script 0
    }
''' + logline('host: guest saves %d/%d %d/%d %d/%d', 'global754[2]', 'global754[3]', 'global754[4]', 'global754[5]', 'global754[6]', 'global754[7]'), 'host reply')
    h = sub(h, '''    undim local0
    local4 = 0
''', '''    undim local0
''' + logline('host: saves both have (same checksum) %d %d %d', 'local6[0]', 'local6[1]', 'local6[2]') + '''    local4 = 0
''', 'host common')
    h = sub(h, '''    if (not local4) {
        stop-script 0
    }
    local5 = 1
''', logline('host: picked %d (0 = new game)', 'local4') + '''    if (not local4) {
        stop-script 0
    }
    local5 = 1
''', 'host pick')
    h = sub(h, '''    if (local5 == 1 && global754[10] == 1) {''', logline('host: guest answered %d (1 = yes)', 'global754[10]') + '''    if (local5 == 1 && global754[10] == 1) {''', 'host answer')
    b = b[:i] + h + b[j:]

    i, j = block(b, 'script scr432@432 {\n')
    g = b[i:j]
    g = re.sub(r'^    var [^\n]*\n', '    var local0 local1 local2 local3 local4 local5 local6 local7 local8 local9\n', g, count=1, flags=re.M)
    g = sub(g, '''    start-script scr430
    start-script.rec scr350 30 1 62''', '''    start-script scr430
''' + logline('guest: Coach %s asked for my saves: %d/%d %d/%d %d/%d', 'global544', 'global753[0]', 'global753[1]', 'global753[2]', 'global753[3]', 'global753[4]', 'global753[5]') + '''    start-script.rec scr350 30 1 62''', 'guest start')
    g = sub(g, '''    if (not global754[8] || global754[9] <= 0) {
        stop-script 0
    }
''', logline('guest: host picked %d (heard back %d, saw list %d)', 'global754[9]', 'global754[8]', 'local5') + '''    if (not global754[8] || global754[9] <= 0) {
        stop-script 0
    }
''', 'guest pick')
    g = sub(g, '''    start-script.rec scr350 30 1 64 local0 local4
''', '''    start-script.rec scr350 30 1 64 local0 local4
''' + logline('guest: I answered %d (1 = yes)', 'local4'), 'guest answer')
    b = b[:i] + g + b[j:]
    wr('baseball.scu', b.rstrip('\n') + '\n' + log_script)

    m = tree / 'index_MAXS.bin'
    mv = list(struct.unpack('<22H', m.read_bytes())); mv[10] = max(mv[10], LOG + 1)
    if m.is_symlink(): m.unlink()
    m.write_bytes(struct.pack('<22H', *mv))
    print('resumefix: done')


if __name__ == '__main__':
    main(sys.argv[1])
