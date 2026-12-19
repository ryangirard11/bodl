#!/usr/bin/env python3
"""BODLS patcher (Python version; the .bat uses it only if PowerShell has trouble). Same steps as patch.ps1: turns a
copy of the plain online Backyard Baseball 2001 into the BODLS build in a folder called BODL next to the game folder
(the same name every version, so ScummVM keeps finding it), and changes nothing in the game folder.

  patch.py [game folder]
"""
import os, re, shutil, struct, sys, zlib

DATA = os.path.dirname(os.path.abspath(__file__))
HERE = os.path.dirname(DATA)
VERSION = open(os.path.join(DATA, 'files', 'VERSION.txt')).readline().strip()
FOLDER = 'BODL'   # the copy's folder name, the same for every version (the version shows in the game's watermark)
PATCHES = {'baseball 2001.he0': 'he0.bbrp', 'baseball 2001.(a)': 'a.bbrp', 'baseball 2001.(b)': 'b.bbrp',
           'baseball 2001.he4': 'he4.bbrp', 'baseball 2001.he9': 'he9.bbrp'}
SKIP = {'fenway', 'bugfix', 'fields',
        'Stadium Builder', '_fields_workspace'}


def rd(p):
    with open(p, 'rb') as f: return f.read()


def header(p):
    if p[:5] != b'BBRP1': raise SystemExit('bad patch file')
    return struct.unpack_from('<4I', p, 6)


def matches(old, p):
    on, nn, oc, nc = header(p)
    return len(old) == on and zlib.crc32(old) == oc


def apply(old, p):
    on, nn, oc, nc = header(p)
    if len(old) != on or zlib.crc32(old) != oc: raise SystemExit('this game file is not the one the patch was made for')
    out = bytearray(); q = 22
    while True:
        t = p[q]; q += 1
        if t == 0: break
        if t == 1:
            s, n = struct.unpack_from('<2I', p, q); q += 8; out += old[s:s + n]
        elif t == 2:
            n = struct.unpack_from('<I', p, q)[0]; q += 4; out += p[q:q + n]; q += n
        else: raise SystemExit('bad patch file')
    if len(out) != nn or zlib.crc32(bytes(out)) != nc: raise SystemExit('the patched file failed its check')
    return bytes(out)


def can_write(d):
    try:
        os.makedirs(d, exist_ok=True)
        t = os.path.join(d, '.bodls_write_test'); open(t, 'w').write('x'); os.remove(t)
        return True
    except OSError:
        return False


def ver(n):
    m = re.fullmatch(r'BODLS(\d+)\.(\d+)\.(\d+)', n)
    return tuple(map(int, m.groups())) if m else None


def is_copy(n):
    return n == FOLDER or n.startswith('BODLS')


def moved_path(p, old, new):
    """p after the folder old was renamed to new (the patcher may sit inside the copy it renames)"""
    po, pn = os.path.normcase(os.path.abspath(p)), os.path.normcase(os.path.abspath(old))
    return new + os.path.abspath(p)[len(old):] if po == pn or po.startswith(pn + os.sep) else p


def upgrade(dst, prefer=None):
    """an older numbered BODLS copy next to dst is renamed to BODL (and then updated), instead of leaving a second folder"""
    global DATA, HERE
    if os.path.isdir(dst) and os.listdir(dst): return None
    par = os.path.dirname(dst)
    olds = [n for n in os.listdir(par) if os.path.isdir(os.path.join(par, n)) and ver(n)]
    if not olds: return None
    old = os.path.basename(prefer) if prefer and os.path.basename(prefer) in olds else max(olds, key=ver)
    try:
        if os.path.isdir(dst): os.rmdir(dst)
        os.rename(os.path.join(par, old), dst)
        DATA, HERE = moved_path(DATA, os.path.join(par, old), dst), moved_path(HERE, os.path.join(par, old), dst)
        return old
    except OSError:
        os.makedirs(dst, exist_ok=True)
        print(f"Couldn't rename your {old} folder (a window or program may be using it), so {FOLDER} is a new folder next to it.")
        print(f'Once {FOLDER} works you can delete {old}.')
        return None


def fail(msg):
    print('\n' + msg); sys.exit(1)


def copy_folder(src, dst):
    os.makedirs(dst, exist_ok=True)
    for n in os.listdir(src):
        a, b = os.path.join(src, n), os.path.join(dst, n)
        if os.path.isdir(a): copy_folder(a, b)
        else: shutil.copy2(a, b)


def main():
    he0 = rd(os.path.join(DATA, 'he0.bbrp'))
    is_game = lambda d: os.path.isfile(os.path.join(d, 'baseball 2001.he0')) and matches(rd(os.path.join(d, 'baseball 2001.he0')), he0)
    parent = os.path.dirname(HERE)
    subdirs = lambda p: sorted(os.path.join(p, n) for n in os.listdir(p) if os.path.isdir(os.path.join(p, n)))
    cands = [parent, HERE] + subdirs(parent)
    # run from inside a BODLS copy: look where that copy's plain game was (plain_game.txt), and next to the copy
    for c in (HERE, parent):
        if is_copy(os.path.basename(c)) and os.path.isdir(c):
            try: cands.insert(0, open(os.path.join(c, 'plain_game.txt'), encoding='utf-8').readline().strip())
            except OSError: pass
            cands += [os.path.dirname(c)] + subdirs(os.path.dirname(c))
    cands = sys.argv[1:] or [c for c in cands if c and os.path.isdir(c)]
    cands = [c for c in dict.fromkeys(cands) if not is_copy(os.path.basename(c))]
    game = next((c for c in cands if is_game(c)), None)
    if not game:
        found = [c for c in cands if os.path.isfile(os.path.join(c, 'baseball 2001.he0'))]
        if found:
            fail(f"Found the game in {', '.join(found)}, but it is not the plain online version this patcher was made for.\n"
                 'Patch a fresh copy of the plain online game (not a modded copy).')
        fail("Couldn't find the game. Put this patcher folder inside your Backyard Baseball online folder (next to "
             "'baseball 2001.he0'), or next to that folder, and run it again.")
    # run from inside a BODLS copy (the patcher folder in it, or its files unzipped into it): that copy is the one updated
    inside = next((os.path.abspath(c) for c in (HERE, parent) if (ver(os.path.basename(c)) or os.path.basename(c) == FOLDER) and os.path.isfile(os.path.join(c, 'baseball 2001.he0'))), None)
    dst = os.path.join(os.path.dirname(inside or os.path.abspath(game)), FOLDER)
    moved = not can_write(dst)
    if moved:
        dst = os.path.join(os.path.expanduser('~'), 'Documents', FOLDER)
        if not can_write(dst): fail(f"Couldn't make the new copy next to the game or in Documents ({dst}).")
    print('Game folder :', game); print('Build       :', VERSION); print('New copy    :', dst)
    if moved: print('\nNew folders are not allowed next to the game (it is in a protected folder),\nso the new copy goes in your Documents folder instead. ScummVM can play it from there.')
    print()
    for name, pf in PATCHES.items():
        src = os.path.join(game, name)
        if not os.path.isfile(src): fail('Missing from the game folder: ' + name)
        if not matches(rd(src), rd(os.path.join(DATA, pf))):
            fail(f'{name} is not the plain online version this patcher was made for. Patch a fresh copy of the plain online game.')
    old = upgrade(dst, inside)
    if old:
        print(f'Updating your {old} folder to {VERSION}: it is now called {FOLDER}, and keeps that name for every update.')
        print('If ScummVM still lists the old folder, select the game, click Edit Game and pick the BODL folder (only needed this once).')
    elif os.listdir(dst): print(f'Updating your {FOLDER} folder to {VERSION}: its game files are made again from your originals.')
    print('Copying the game folder...')
    here, data = os.path.realpath(HERE), os.path.realpath(DATA)
    loose = os.path.realpath(game) == here   # patcher files unzipped straight into the game folder
    for n in os.listdir(game):
        a = os.path.join(game, n)
        if loose and (n.startswith('Patch BODLS') or n in ('patch_chromeos.sh', 'READ ME.txt')): continue
        if os.path.isdir(a):
            if n in SKIP or is_copy(n) or os.path.isfile(os.path.join(a, 'baseball 2001.he0')) or os.path.realpath(a) in (here, data): continue
            copy_folder(a, os.path.join(dst, n))
        else: shutil.copy2(a, os.path.join(dst, n))
    for name, pf in PATCHES.items():
        print(f'Patching {name}...')
        new = apply(rd(os.path.join(game, name)), rd(os.path.join(DATA, pf)))
        tmp = os.path.join(dst, name + '.tmp')
        with open(tmp, 'wb') as f: f.write(new)
        os.replace(tmp, os.path.join(dst, name))
    print('Adding the online scripts, logs tools and notes...')
    copy_folder(os.path.join(DATA, 'files'), dst)
    with open(os.path.join(dst, 'plain_game.txt'), 'w', encoding='utf-8') as f: f.write(os.path.abspath(game) + '\n')   # so a later patcher run from inside this copy finds the game
    if os.name != 'nt':   # Mac/Linux: give the double-click .command files and the Python scripts their "can run" mark
        for sub in ('stats', 'logs'):
            d = os.path.join(dst, sub)
            for n in (os.listdir(d) if os.path.isdir(d) else []):
                if n.endswith(('.command', '.py')): os.chmod(os.path.join(d, n), 0o755)
    print('\nDone. Play from', dst)
    print('In ScummVM: Add Game, pick that folder (or point your existing entry at it).')
    if sys.platform.startswith('linux'): linux_launcher(dst)


def linux_launcher(dst):
    """ChromeOS (Linux) / Linux: put "Play BODL" in the app launcher (ChromeOS lists it under Linux apps). It opens a
    Terminal window that starts ScummVM and the stats reporter together, like the Windows shortcut."""
    play = os.path.join(dst, 'stats', 'play_bodl.sh')
    if not os.path.isfile(play): return
    q = lambda t: '"' + t.replace('\\', '\\\\').replace('"', '\\"').replace('`', '\\`').replace('$', '\\$') + '"'
    entry = ('[Desktop Entry]\nType=Application\nName=Play BODL\n'
             'Comment=Backyard Baseball (BODLS) with the stats reporter\n'
             'Exec=/bin/bash %s\nPath=%s\nIcon=%s\nTerminal=true\nCategories=Game;\n'
             % (q(play), os.path.dirname(play), os.path.join(dst, 'stats', 'bodl.png')))
    try:
        apps = os.path.join(os.path.expanduser('~'), '.local', 'share', 'applications')
        os.makedirs(apps, exist_ok=True)
        with open(os.path.join(apps, 'bodl-play.desktop'), 'w', encoding='utf-8') as f: f.write(entry)
        print('\nAdded "Play BODL" to your app launcher (on a Chromebook: in the Linux apps folder). It starts the game')
        print('and sends REPORT STATS games to the league sheet. Leave its Terminal window open while you play.')
    except OSError as e:
        print("\nCouldn't add Play BODL to the launcher (%s). Play with:  bash %s" % (e, q(play)))


if __name__ == '__main__':
    main()
