#!/usr/bin/env python3
"""BODLS stats reporter: sends games to the league's Google Sheet.

When you click REPORT STATS on the final score screen, the game saves a report file in ScummVM's save folder
(the game can't go on the internet itself). This sends each new report, with that game's stats, to the sheet.

  python3 report_stats.py          keep running and send reports as they appear (leave it open while you play)
  python3 report_stats.py --once   send what's waiting, then stop
  python3 report_stats.py --test   show what the newest report would send, without sending
  python3 report_stats.py --test-save   show what the newest leftover online save would send (unfinished game)
  python3 report_stats.py --play   what "Play BODL (Mac).command" and "play_bodl.sh" (ChromeOS/Linux) run: starts
                                   ScummVM on this copy and sends reports until you quit ScummVM

Unfinished games: a finished online game deletes its saves (online_<opponent>_<n>.sav), so a save that is still
there belongs to a game that never reached the final out (a disconnect). Once nothing has been written to it for
30 minutes, or ScummVM is closed after "Play BODL", the newest such save is sent as an "unfinished" game. If the game
is resumed and finished later (or saved again further on), the sheet replaces the unfinished one.

Settings are in report_settings.txt next to this file (url= the sheet's web app link, key= the league key).
ChromeOS/Linux players: "Play BODL" in the launcher (the patcher adds it), or  bash play_bodl.sh  in this folder.
Mac players: double-click "Play BODL (Mac).command" in this folder (or the "Play BODL" file the patcher puts on
the Desktop). Windows players use the "Play BODLS" shortcut / "Start stats reporter.bat" (no Python needed)."""
import glob, gzip, hashlib, json, os, re, struct, subprocess, sys, time, urllib.request
from datetime import datetime, timezone

HELPER = 'py-3'
HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
SENT = os.path.join(HERE, 'sent_reports.txt')
TEAMS = {101: 'Bombers', 102: 'Fishes', 103: 'Hornets', 104: 'Melonheads', 105: 'Monsters', 106: 'Wombats',
         122: 'Angels', 123: 'Flippy Floppy Penguins', 124: 'Braves', 125: 'Edgar Allan Crows', 126: 'Red Sox', 127: 'Infield Flies',
         128: 'Bean Pushers', 129: 'Reds', 130: 'Goofy Goobers', 131: 'Magic Bats', 132: 'Guangdong Tigers', 133: 'Dreidel Ducks',
         134: 'Astros', 135: 'Royals', 136: 'Dodgers', 137: 'Beers', 138: 'Moldy Trees', 139: 'Rally Rompers', 140: 'Frickbear Funtimes',
         141: 'Mets', 142: 'The Feud', 143: 'Phillies', 144: "Average Joe's", 145: 'Lucky Duckies', 146: 'Major Monopolies',
         147: 'Delvecchio Dingers', 148: 'Cardinals', 149: 'Typhlosion', 150: 'Rainbow River Otters', 151: 'Blue Jays'}
STATS = ['G', 'AB', 'H', '1B', '2B', '3B', 'HR', 'RBI', 'R', 'BB', 'SO', 'SB', 'E',
         'BF', 'HA', 'RA', 'K', 'BBA', 'PT', 'B', 'S', 'OUTS']
PLACES = [os.path.expandvars(p) for p in (
    r'%APPDATA%\ScummVM\Saved games', r'%APPDATA%\ScummVM\Saves', r'%USERPROFILE%\Documents\ScummVM Savegames',
    r'%USERPROFILE%\Saved Games\ScummVM')] + [os.path.expanduser(p) for p in (
    '~/Library/Application Support/ScummVM/Savegames', '~/Documents/ScummVM Savegames', '~/.local/share/scummvm/saves',
    '~/.var/app/org.scummvm.ScummVM/data/scummvm/saves')]


def text(path):
    raw = open(path, 'rb').read()
    if raw[:2] == b'\x1f\x8b':
        raw = gzip.decompress(raw)
    return raw.replace(b'\x00', b'').decode('latin-1')


def settings():
    s = {}
    p = os.path.join(HERE, 'report_settings.txt')
    if os.path.exists(p):
        for line in open(p, encoding='utf-8-sig'):
            if '=' in line and not line.lstrip().startswith('#'):
                k, v = line.split('=', 1); s[k.strip().lower()] = v.strip()
    for d in s.get('savefolder', '').split(';'):
        if d.strip(): PLACES.insert(0, d.strip())
    return s


def field_names():
    names = {}
    p = os.path.join(GAME, 'fields.txt')
    if os.path.exists(p):
        for line in open(p, encoding='latin-1'):
            m = re.match(r'\s*(\d+)\s{2,}(.+?)(\s{2,}\(.*\))?\s*$', line)
            if m: names[int(m.group(1))] = m.group(2).strip()
    return names


def find_reports():
    found = []
    for d in PLACES:
        if os.path.isdir(d):
            found += glob.glob(os.path.join(d, '*report_s*_g*.txt')) + glob.glob(os.path.join(d, '*', '*report_s*_g*.txt'))
    return sorted(set(found), key=os.path.getmtime)


def build(report_path, key=''):
    """The report and its stats file -> what gets sent. Raises ValueError if they can't be read."""
    rep = {}
    for line in text(report_path).splitlines():
        if '=' in line:
            k, v = line.split('=', 1); rep[k.strip()] = v.strip()
    if rep.get('bodls_report') != '1' or rep.get('end') != '1':
        raise ValueError('report file is incomplete')
    d, name = os.path.split(report_path)
    i = name.rindex('report_')
    stats_path = os.path.join(d, name[:i] + 'stats_' + name[i + len('report_'):])
    if not os.path.exists(stats_path):
        raise ValueError('its stats file is missing: ' + os.path.basename(stats_path))
    rows = [l.strip() for l in text(stats_path).splitlines() if l.strip()]
    players = []
    for r in rows[1:]:
        f = r.split(',')
        if len(f) < 3 + 1 + len(STATS): continue
        nums = [int(x) for x in f[-len(STATS):]]
        p = {'side': 'away' if f[0] == '0' else 'home', 'slot': int(f[1]), 'kid': int(f[2]),
             'name': ','.join(f[3:-len(STATS)])}
        p.update(zip(STATS, nums)); players.append(p)
    if not players:
        raise ValueError('its stats file has no players')
    ints = lambda k: [int(x) for x in rep.get(k, '').split()]
    teams, runs = ints('teams'), ints('runs')
    hits, errors = ints('hits') or [0, 0], ints('errors') or [0, 0]
    line = ints('line'); halves = int(rep.get('halves', '0') or 0)
    side = {'0': 'away', '1': 'home'}.get(rep.get('me', ''), '')
    online = rep.get('online', '0') not in ('', '0')
    coach = {'away': '', 'home': ''}
    if online and side:
        coach[side] = rep.get('mycoach', ''); coach['home' if side == 'away' else 'away'] = rep.get('oppcoach', '')
    # same game on both computers -> same id: the numbers both games share, nothing local like names
    canon = 'v1|%s|%s|%s|' % (rep.get('version', ''), ' '.join(map(str, teams)), ' '.join(map(str, runs)))
    canon += '|'.join('%s,%d,%d,%s' % (f.split(',')[0], int(f.split(',')[1]), int(f.split(',')[2]),
                                       ','.join(f.split(',')[-len(STATS):])) for f in rows[1:]
                      if len(f.split(',')) >= 3 + 1 + len(STATS))
    gid = hashlib.sha1(canon.encode('latin-1')).hexdigest()[:12].upper()
    fn = field_names(); fno = int(rep.get('field', '0') or 0)
    tm = lambda s: {'team': TEAMS.get(teams[s], 'Team %d' % teams[s]) if len(teams) == 2 else '?',
                    'teamNo': teams[s] if len(teams) == 2 else 0, 'runs': runs[s] if len(runs) == 2 else 0,
                    'hits': hits[s], 'errors': errors[s], 'coach': coach['away' if s == 0 else 'home']}
    away_line, home_line = line[0::2], line[1::2]
    played = datetime.fromtimestamp(os.path.getmtime(stats_path), timezone.utc).astimezone().isoformat(timespec='seconds')
    root = int(rep.get('root', '0') or 0)
    return {'key': key, 'schema': 1, 'helper': HELPER, 'gameId': gid, 'version': rep.get('version', ''),
            'played': played, 'lineage': lineage(teams, root), 'reporter': {'side': side, 'coach': rep.get('mycoach', '') if online else ''},
            'game': {'field': fno, 'fieldName': fn.get(fno, 'Field %d' % fno), 'online': online, 'halves': halves,
                     'innings': max(len(away_line), len(home_line)), 'line': {'away': away_line, 'home': home_line},
                     'away': tm(0), 'home': tm(1)},
            'players': players}


# ---------- unfinished games: stats from the online save (BODLS 3.2.4+) ----------

SAVE_IDLE_MINUTES = 30
# the stats file's columns, as numbers in the game's kid stats (global314): see scr315
SAVE_STATS = {'AB': 0, 'H': 1, '1B': 7, '2B': 8, '3B': 9, 'HR': 10, 'RBI': 15, 'R': 12, 'BB': 5, 'SO': 2, 'SB': 11,
              'E': 14, 'BF': 22, 'HA': 6, 'RA': 21, 'K': 17, 'BBA': 18, 'PT': 16, 'B': 20, 'S': 19}


def lineage(teams, root):
    """the same game on both computers and across resumes (root = checksum of its first save, carried along)"""
    if not root or len(teams) != 2: return ''
    return 'L' + hashlib.sha1(('l1|%d %d|%d' % (teams[0], teams[1], root)).encode()).hexdigest()[:11].upper()


def read_ini(path):
    secs, cur = {}, None
    for line in text(path).splitlines():
        line = line.strip()
        m = re.match(r'^\[(.+)\]$', line)
        if m: cur = secs.setdefault(m.group(1), {}); continue
        if cur is not None and '=' in line:
            k, v = line.split('=', 1); cur[k.strip()] = v.strip()
    return secs


def find_saves():
    """the newest online save per opponent (each game rotates through online_<opponent>_0/1/2.sav)"""
    newest = {}
    for d in PLACES:
        if not os.path.isdir(d): continue
        for p in glob.glob(os.path.join(d, '*online_*_[0-2].sav')) + glob.glob(os.path.join(d, '*', '*online_*_[0-2].sav')):
            if re.search(r'online_RPL(\d+x|tmp)', os.path.basename(p)): continue   # replay checkpoint copies (3.2.5), not games
            grp = p[:-6]
            if grp not in newest or os.path.getmtime(p) > os.path.getmtime(newest[grp]): newest[grp] = p
    return sorted(newest.values(), key=os.path.getmtime)


def build_from_save(path, key=''):
    """an online save -> the same message as a report, marked unfinished. Raises ValueError if it can't be used."""
    ini = read_ini(path)
    num = lambda sec, k: int(ini.get(sec, {}).get(k, '0') or 0)
    if ini.get('end', {}).get('ok') != '1': raise ValueError('save is incomplete')
    pl = ini.get('players', {})
    if not pl.get('build'): raise ValueError('save is from before BODLS 3.2.4 (no stats in it)')
    half, outs, cp = num('game', 'half'), num('game', 'outs'), num('game', 'checkpoint')
    teams = [num('visitor', 'team'), num('home', 'team')]
    runs = [num('visitor', 'runs'), num('home', 'runs')]
    # score by inning: the halves already played, then what the batting team has scored in the half going on
    line = [num('score', 'inn%d' % i) for i in range(min(half, 50))]
    bat = half % 2   # top halves are the visitors'
    line.append(max(0, runs[bat] - sum(line[bat::2])))
    last, base, root = num('extra', 'last'), num('extra', 'base'), num('extra', 'root')
    players, rows = [], []
    for s, sec in enumerate(('visitor', 'home')):
        for i in range(9):
            kid = num(sec, 'bat%d' % i)
            ks = ini.get('kid%d' % kid)
            if kid <= 0 or ks is None: continue
            g = lambda n: int(ks.get('s%d' % n, '0') or 0)
            p = {'side': 'away' if s == 0 else 'home', 'slot': i + 1, 'kid': kid, 'name': ks.get('name', 'Kid %d' % kid), 'G': 1}
            p.update({k: g(n) for k, n in SAVE_STATS.items()})
            o = int(ks.get('outs', '0') or 0)
            if kid == last and outs > base: o += outs - base     # outs since the last pitch, not credited yet
            p['OUTS'] = o
            players.append(p)
    if not players: raise ValueError('save has no players')
    side = {'2': 'home', '1': 'away'}.get(pl.get('mehome', ''), '')
    coach = {'away': '', 'home': ''}
    if side:
        coach[side] = pl.get('mycoach', ''); coach['home' if side == 'away' else 'away'] = pl.get('opponent', '')
    build = pl.get('build', '')
    gid = 'U' + hashlib.sha1(('u1|%s|%d %d|%d|%d|%d %d|%d|%d' % (build, teams[0], teams[1], root, cp, runs[0], runs[1],
                                                                half, outs)).encode()).hexdigest()[:11].upper()
    fn = field_names(); fno = num('game', 'field')
    tot = lambda s, k: sum(p[k] for p in players if p['side'] == s)
    tm = lambda s, side_: {'team': TEAMS.get(teams[s], 'Team %d' % teams[s]), 'teamNo': teams[s], 'runs': runs[s],
                           'hits': tot(side_, 'H'), 'errors': tot(side_, 'E'), 'coach': coach[side_]}
    away_line, home_line = line[0::2], line[1::2]
    played = datetime.fromtimestamp(os.path.getmtime(path), timezone.utc).astimezone().isoformat(timespec='seconds')
    return {'key': key, 'schema': 1, 'helper': HELPER, 'gameId': gid, 'version': build, 'played': played,
            'lineage': lineage(teams, root),
            'unfinished': {'checkpoint': cp, 'half': half, 'outs': outs, 'host': pl.get('host') == '1'},
            'reporter': {'side': side, 'coach': pl.get('mycoach', '')},
            'game': {'field': fno, 'fieldName': fn.get(fno, 'Field %d' % fno), 'online': True, 'halves': half + 1,
                     'innings': max(len(away_line), len(home_line)), 'line': {'away': away_line, 'home': home_line},
                     'away': tm(0, 'away'), 'home': tm(1, 'home')},
            'players': players}


def send(url, data):
    body = json.dumps(data).encode('utf-8')
    req = urllib.request.Request(url, data=body, headers={'Content-Type': 'text/plain;charset=utf-8'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode('utf-8'))
    except Exception as e:
        # Python from python.org on a Mac has no web certificates until its "Install Certificates" step is run;
        # curl (built into macOS) has them, so send with curl instead
        if 'CERTIFICATE' not in str(e).upper() and 'SSL' not in str(e).upper():
            raise
        out = subprocess.run(['curl', '-sSL', '--max-time', '60', '-H', 'Content-Type: text/plain;charset=utf-8',
                              '--data-binary', '@-', url], input=body, capture_output=True)
        if out.returncode != 0:
            raise RuntimeError('curl: ' + out.stderr.decode('utf-8', 'replace').strip())
        return json.loads(out.stdout.decode('utf-8'))


def sheet_takes_unfinished(url):
    """only a sheet script that knows unfinished games gets them (an older one would file them as finished games)"""
    try:
        with urllib.request.urlopen(url, timeout=60) as r:
            return json.loads(r.read().decode('utf-8')).get('unfinished') is True
    except Exception as e:
        if 'CERTIFICATE' not in str(e).upper() and 'SSL' not in str(e).upper(): return False
        out = subprocess.run(['curl', '-sSL', '--max-time', '60', url], capture_output=True)
        try: return out.returncode == 0 and json.loads(out.stdout.decode('utf-8')).get('unfinished') is True
        except ValueError: return False


def sent_ids():
    if not os.path.exists(SENT): return set()
    return {l.split('|')[0] + '|' + l.split('|')[1] for l in open(SENT, encoding='utf-8') if l.count('|') >= 2}


def tag(p):
    return os.path.basename(p) + '|' + str(int(os.path.getmtime(p)))


def run_once(cfg, quiet=False, closing=False):
    """send new reports, then leftover saves of unfinished games (idle 30 minutes, or closing = ScummVM was closed)"""
    done = sent_ids()
    todo = [(p, build) for p in find_reports()]
    for p in find_saves():
        if closing or time.time() - os.path.getmtime(p) >= SAVE_IDLE_MINUTES * 60: todo.append((p, build_from_save))
    takes = None
    for p, maker in todo:
        if tag(p) in done: continue
        if maker is build_from_save:
            if takes is None: takes = sheet_takes_unfinished(cfg['url'])
            if not takes: continue      # the sheet's script needs updating first; try again later
        try:
            data = maker(p, cfg.get('key', ''))
        except (ValueError, OSError) as e:
            if not quiet and maker is build: print('Skipping', os.path.basename(p) + ':', e)
            if maker is build_from_save:   # not usable (older build): don't look at this save again
                with open(SENT, 'a', encoding='utf-8') as f:
                    f.write('%s|-|skipped|%s\n' % (tag(p), datetime.now().isoformat(timespec='seconds')))
            continue
        g = data['game']
        what = '%s %d at %s %d' % (g['away']['team'], g['away']['runs'], g['home']['team'], g['home']['runs'])
        if data.get('unfinished'):
            u = data['unfinished']
            what += ' (unfinished: %s of inning %d, %d out%s)' % ('top' if u['half'] % 2 == 0 else 'bottom', u['half'] // 2 + 1,
                                                                 u['outs'], '' if u['outs'] == 1 else 's')
        try:
            r = send(cfg['url'], data)
        except Exception as e:
            print(time.strftime('%H:%M'), 'Could not send', what, '(will try again):', e); continue
        if not r.get('ok'):
            print(time.strftime('%H:%M'), 'The sheet refused', what + ':', r.get('error')); continue
        msg = {'new': 'sent', 'confirmed': 'sent (the other coach had sent it too, so it now counts as confirmed)',
               'repeat': 'was already in the sheet', 'mismatch': 'sent, but the other coach\'s report of this game has different numbers',
               'unfinished': 'sent as an unfinished game', 'replaced': 'sent (it replaces an earlier unfinished report of this game)',
               'finished-already': 'not needed (this game was finished and reported already)',
               'older': 'not needed (a later save of this game is in the sheet already)'}
        print(time.strftime('%H:%M'), what, '-', msg.get(r.get('result'), r.get('result')), '(game', r.get('gameId') + ')')
        with open(SENT, 'a', encoding='utf-8') as f:
            f.write('%s|%s|%s|%s\n' % (tag(p), data['gameId'], r.get('result'), datetime.now().isoformat(timespec='seconds')))


def trim_logs():
    """the outs log and the resume log are added to every game and never start over: past 512 KB keep their last 2000 lines"""
    for d in PLACES:
        if not os.path.isdir(d): continue
        for f in glob.glob(os.path.join(d, '*outs.log')) + glob.glob(os.path.join(d, '*resume_log.txt')):
            try:
                if os.path.getsize(f) <= 512 * 1024: continue
                with open(f, 'rb') as h: lines = h.read().splitlines(True)
                if len(lines) > 2000:
                    with open(f, 'wb') as h: h.writelines(lines[-2000:])
                    print('Trimmed', os.path.basename(f), 'to its last 2000 lines.')
            except OSError:
                pass


# ---------- Mac / ChromeOS / Linux: "Play BODL" = ScummVM + the reporter together ----------

PLAYCFG = os.path.join(HERE, 'play_settings.txt')
# BODLS 3.2.5: Play BODL won't start a ScummVM older than this (daily builds, e.g. 2026.4.1git, count as newer)
MIN_SCUMMVM = (2026, 4, 0)
MIN_LABEL = '%d.%d.%d' % MIN_SCUMMVM


def too_old(v):
    """True if version text v (e.g. 2.9.0, 2026.4.0, 2026.4.1git) is older than MIN_SCUMMVM; unknown versions pass"""
    m = re.match(r'\s*(\d+)\.(\d+)(?:\.(\d+))?', v or '')
    if not m: return False
    return (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)) < MIN_SCUMMVM


def old_mark(v):
    return '  TOO OLD' if too_old(v) else ''


def refuse_old(v):
    """tell the player their ScummVM is too old, forget the pick (so the next start asks again)"""
    print('\nThis ScummVM is version %s. BODL needs ScummVM %s or newer (a daily build works too).' % (v, MIN_LABEL))
    print('Get the newest from https://www.scummvm.org/downloads/ (or a daily build from')
    print('https://buildbot.scummvm.org/#/dailybuilds), then open Play BODL again and pick the new one.')
    try: os.remove(PLAYCFG)
    except OSError: pass
INIS = [os.path.expanduser(p) for p in ('~/Library/Preferences/ScummVM Preferences',
        '~/.var/app/org.scummvm.ScummVM/config/scummvm/scummvm.ini', '~/.config/scummvm/scummvm.ini', '~/.scummvmrc')]
LINUX = sys.platform.startswith('linux')
FLATPAK = 'flatpak:org.scummvm.ScummVM'


def linux_command(pick):
    """ChromeOS/Linux: the command that starts the picked ScummVM (the Flathub app, or a scummvm program)"""
    if pick == FLATPAK:
        return ['flatpak', 'run', 'org.scummvm.ScummVM'] if flatpak_has_scummvm() else None
    return [pick] if os.path.isfile(pick) and os.access(pick, os.X_OK) else None


def flatpak_has_scummvm():
    try:
        return subprocess.run(['flatpak', 'info', 'org.scummvm.ScummVM'], capture_output=True, timeout=20).returncode == 0
    except Exception:
        return False


def linux_version(pick):
    try:
        cmd = ['flatpak', 'info', 'org.scummvm.ScummVM'] if pick == FLATPAK else [pick, '--version']
        out = subprocess.run(cmd, capture_output=True, timeout=20).stdout.decode('utf-8', 'replace')
        m = re.search(r'(?:Version:\s*|ScummVM\s+)(\d[\w.]*)', out)
        return m.group(1) if m else '?'
    except Exception:
        return '?'


def find_scummvm_linux():
    if os.path.exists(PLAYCFG):
        for l in open(PLAYCFG, encoding='utf-8-sig'):
            if l.startswith('picked=') and linux_command(l[7:].strip()): return l[7:].strip()
    found = [FLATPAK] if flatpak_has_scummvm() else []
    for d in os.environ.get('PATH', '').split(os.pathsep) + ['/usr/games', '/usr/local/games']:
        p = os.path.join(d, 'scummvm')
        if os.path.isfile(p) and os.access(p, os.X_OK) and os.path.realpath(p) not in [os.path.realpath(f) for f in found]:
            found.append(p)
    if not found:
        print("Couldn't find ScummVM in Linux. Install it in the Terminal with these two lines (Return after each):\n")
        print('  sudo apt install -y flatpak')
        print('  sudo flatpak remote-add --if-not-exists flathub https://dl.flathub.org/repo/flathub.flatpakrepo && sudo flatpak install -y flathub org.scummvm.ScummVM\n')
        print('Then start Play BODL again.')
        return None
    if len(found) == 1:
        pick = found[0]
    else:
        print('Pick the ScummVM you play BODL with. You only need to do this once.\n')
        for i, f in enumerate(found, 1):
            v = linux_version(f)
            print('  %d  %s  (version %s)%s' % (i, 'ScummVM from Flathub' if f == FLATPAK else f, v, old_mark(v)))
        print('\nType its number and press Return (pick the newer one).')
        while True:
            try: ans = input('> ').strip()
            except EOFError: return None
            if ans.isdigit() and 1 <= int(ans) <= len(found): pick = found[int(ans) - 1]; break
    with open(PLAYCFG, 'w', encoding='utf-8') as f: f.write('picked=%s\n' % pick)
    return pick


def app_version(app):
    try:
        import plistlib
        with open(os.path.join(app, 'Contents', 'Info.plist'), 'rb') as f:
            return plistlib.load(f).get('CFBundleShortVersionString', '?')
    except Exception:
        return '?'


def app_binary(app):
    app = app.rstrip('/')
    if os.path.isfile(app) and os.access(app, os.X_OK):
        return app
    b = os.path.join(app, 'Contents', 'MacOS', 'scummvm')
    if os.path.isfile(b): return b
    d = os.path.join(app, 'Contents', 'MacOS')
    for n in (sorted(os.listdir(d)) if os.path.isdir(d) else []):
        if n.lower().startswith('scummvm'): return os.path.join(d, n)
    return None


def find_scummvm():
    """the first time, ask which ScummVM to use (people can have several); remembered as picked= in play_settings.txt"""
    if os.path.exists(PLAYCFG):
        for l in open(PLAYCFG, encoding='utf-8-sig'):
            if l.startswith('picked='):
                app = l[len('picked='):].strip()
                if app_binary(app): return app
    found = []
    for a in ('/Applications/ScummVM.app', os.path.expanduser('~/Applications/ScummVM.app')):
        if os.path.isdir(a): found.append(a)
    try:
        out = subprocess.run(['mdfind', "kMDItemCFBundleIdentifier == 'org.scummvm.scummvm'"],
                             capture_output=True, timeout=20).stdout.decode('utf-8', 'replace')
        found += [l.strip() for l in out.splitlines() if l.strip().endswith('.app')]
    except Exception:
        pass
    found = [a for i, a in enumerate(found) if a not in found[:i] and app_binary(a)]
    print('Pick the ScummVM you play BODL with. You only need to do this once.\n')
    for i, a in enumerate(found, 1):
        print('  %d  %s  (version %s)%s' % (i, a, app_version(a), old_mark(app_version(a))))
    if found:
        print('\nIf you have more than one, pick the newer one you set up for BODL (%s or newer).' % MIN_LABEL)
        print('Type its number and press Return, or drag a different ScummVM app into this window and press Return.')
    else:
        print("Couldn't find ScummVM. Drag the ScummVM app (from Applications in Finder) into this window and press Return.")
    while True:
        try:
            ans = input('> ').strip()
        except EOFError:
            return None
        if not ans: continue
        if ans.isdigit() and 1 <= int(ans) <= len(found):
            app = found[int(ans) - 1]
        else:
            app = ans.strip('\'"').replace('\\ ', ' ').rstrip()
        if app_binary(app):
            with open(PLAYCFG, 'w', encoding='utf-8') as f: f.write('picked=%s\n' % app)
            return app
        print("That isn't a ScummVM app. Try again (or close this window to stop).")


def find_game_target():
    """the ScummVM game entry whose folder is this copy (that entry has the online settings turned on)"""
    me = os.path.normcase(os.path.realpath(GAME)).rstrip('/').lower()
    for ini in INIS:
        if os.path.exists(ini):
            t = target_in(ini, me)
            if t: return t
    return None


def target_in(ini, me):
    sec = None
    for l in open(ini, encoding='utf-8', errors='replace'):
        l = l.strip()
        m = re.match(r'^\[(.+)\]$', l)
        if m: sec = m.group(1); continue
        if sec and sec != 'scummvm' and l.startswith('path='):
            p = l[5:].strip()
            try: p = os.path.realpath(p)
            except Exception: pass
            if os.path.normcase(p).rstrip('/').lower() == me: return sec
    return None


def play(cfg):
    if LINUX:
        pick = find_scummvm_linux()
        cmd = linux_command(pick) if pick else None
        ver = linux_version(pick) if cmd else ''
    else:
        app = find_scummvm()
        cmd = [app_binary(app)] if app else None
        ver = app_version(app) if cmd else ''
    if not cmd:
        print('No ScummVM picked, so nothing to start.'); return
    if too_old(ver):
        refuse_old(ver); return
    target = find_game_target()
    args = cmd + ([target] if target else [])
    if not target:
        print("\nScummVM doesn't have this folder as a game yet:\n  %s\n"
              "In ScummVM click Add Game, pick that folder and keep 'Enable online competitive mods' on.\n"
              "After that, Play BODL starts the game directly.\n" % GAME)
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sending = cfg.get('url', '').startswith('https://')
    if sending:
        print('BODLS stats reporter is running alongside the game. Leave this window open: click REPORT STATS after a game')
        print('and it sends it. It stops by itself when you quit ScummVM.')
    else:
        print("No sheet link in report_settings.txt, so stats won't be sent.")
    while proc.poll() is None:
        if sending: run_once(cfg, quiet=True)
        time.sleep(5)
    if sending: run_once(cfg, quiet=True, closing=True)
    print('ScummVM closed. Reporter stopped.')


RPB = re.compile(r'^(.*?)(replay_(.+)_vs_(.+)_s(\d+)_g(\d+)\.rpb)$')


def replay_rows(path):
    """the Replays list rows of a one-file replay (3.3.1 .rpb): one per at-bat checkpoint save inside it (event 10)"""
    d = open(path, 'rb').read()
    if d[:2] == b'\x1f\x8b': d = gzip.decompress(d)
    rows, p = [], 0
    while p + 16 <= len(d):
        ms, ty, se, n = struct.unpack_from('<4i', d, p)
        if ty <= 0 or n < 0 or p + 16 + 4 * n > len(d): break
        if ty == 10 and n >= 2:
            ab, ln = struct.unpack_from('<2i', d, p + 16)
            t = d[p + 24:p + 24 + ln].replace(b'\x00', b'').decode('latin-1')
            sec, v = None, {}
            for line in t.splitlines():
                m = re.match(r'^\[(.+)\]$', line.strip())
                if m: sec = m.group(1); continue
                if '=' in line and sec in ('players', 'game', 'home', 'visitor'):
                    k, x = line.split('=', 1); v[sec + '.' + k.strip()] = x.strip()
            try:
                home = v.get('players.mehome') == '2'
                hr, vr = int(v.get('home.runs', 0)), int(v.get('visitor.runs', 0))
                mine, theirs = (hr, vr) if home else (vr, hr)
                rows.append((ab, int(v['game.half']), int(v['game.outs']), mine * 100 + theirs, int(v['game.batter']),
                             int((v.get('game.homebatting') == '1') == home)))
            except (KeyError, ValueError):
                pass
        p += 16 + 4 * n
    return rows


def add_shared_replays():
    """a shared one-file replay dropped in the save folder: give it this game's file name start and list it in
    replay_index.ini, so it shows in the game's Replays panel (the game itself can't look through the folder)"""
    target = find_game_target()
    for d in PLACES:
        if not os.path.isdir(d): continue
        names = os.listdir(d)
        pfxs = [target + '-'] if target else [n[:-len('replay_index.ini')] for n in names if n.endswith('replay_index.ini')]
        if len(pfxs) != 1: continue
        pfx = pfxs[0]
        for n in names:
            m = RPB.match(n)
            if m and m.group(1) != pfx and not os.path.exists(os.path.join(d, pfx + m.group(2))):
                try: os.replace(os.path.join(d, n), os.path.join(d, pfx + m.group(2)))
                except OSError: pass
        idx = os.path.join(d, pfx + 'replay_index.ini')
        t = text(idx) if os.path.exists(idx) else '[list]\r\nn=0\r\n'
        listed = set(re.findall(r'^f=(.+?)\s*$', t, re.M))
        added = 0
        for n in sorted(os.listdir(d), key=lambda n: os.path.getmtime(os.path.join(d, n))):
            m = RPB.match(n)
            if not m or m.group(1) != pfx or m.group(2) in listed: continue
            try: rows = replay_rows(os.path.join(d, n))
            except (OSError, ValueError, struct.error, EOFError): continue
            if not rows: continue
            k = re.search(r'^\[list\]\s*^n=(\d+)', t, re.M)
            slot = (int(k.group(1)) if k else 0) + 1
            t = re.sub(r'^(\[list\]\s*^n=)\d+', lambda x: x.group(1) + str(slot), t, count=1, flags=re.M) if k else '[list]\r\nn=%d\r\n' % slot + t
            sec = ['[g%d]' % slot, 's=%d' % (100000 + slot), 'g=' + m.group(6), 'n=%d' % len(rows), 'opp=' + m.group(4),
                   'f=' + m.group(2), 'me=' + m.group(3), 'you=' + m.group(3)]
            for j, r in enumerate(rows, 1):
                sec += ['%s%d=%d' % (c, j, x) for c, x in zip('ahorbt', r)]
            t = t.rstrip('\r\n') + '\r\n' + '\r\n'.join(sec) + '\r\n'
            listed.add(m.group(2)); added += 1
        if added:
            open(idx, 'wb').write(t.encode('latin-1'))
            print('Added %d shared replay%s to the Replays list.' % (added, '' if added == 1 else 's'))


def main():
    cfg = settings()
    trim_logs()
    try: add_shared_replays()
    except Exception as e: print('Shared replays: %s' % e)
    if '--test' in sys.argv:
        reps = find_reports()
        if not reps: sys.exit('No reports found yet. Click REPORT STATS after a game first.')
        print(json.dumps(build(reps[-1], '(hidden)'), indent=1)); return
    if '--test-save' in sys.argv:
        saves = find_saves()
        if not saves: sys.exit('No online saves found (a finished game deletes its saves).')
        print(json.dumps(build_from_save(saves[-1], '(hidden)'), indent=1)); return
    if '--play' in sys.argv:
        play(cfg); return
    if not cfg.get('url', '').startswith('https://'):
        sys.exit('Put the sheet\'s web app link in report_settings.txt (url=https://...) first.')
    if '--once' in sys.argv:
        run_once(cfg, closing=True); return
    print('BODLS stats reporter is running. Click REPORT STATS after a game and it sends it. Close this window to stop.')
    while True:
        run_once(cfg, quiet=True)
        time.sleep(5)


if __name__ == '__main__':
    main()
