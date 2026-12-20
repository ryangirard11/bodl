"""Collects the debug logs the Fields copy writes (ScummVM keeps them compressed in its save folder) and saves
them as plain text next to this file:
  desync log - session N.txt   the latest session's desync log (send this one for desync/crash checks)
  stats - session N game G.txt each finished game's stats for both teams, ready to paste into the league sheet
  outs_log.txt                 the outs log
Run show_logs.bat (or: python show_logs.py). Pass a folder to search there too, or a session number with -s N."""
import os, sys, gzip, glob, re

HERE = os.path.dirname(os.path.abspath(__file__))
GAME = os.path.dirname(HERE)
args = sys.argv[1:]
want = None
if '-s' in args:
    i = args.index('-s'); want = int(args[i + 1]); del args[i:i + 2]
places = args + [
    os.path.join(os.path.dirname(GAME), 'BODL'),
    *sorted(glob.glob(os.path.join(os.path.dirname(GAME), 'BODLS*')), reverse=True),
    GAME + '_Fields', GAME + '_Bugfix', GAME, HERE,
    os.path.expandvars(r'%APPDATA%\ScummVM\Saved games'),
    os.path.expandvars(r'%APPDATA%\ScummVM\Saves'),
    os.path.expandvars(r'%USERPROFILE%\Documents\ScummVM Savegames'),
    os.path.expandvars(r'%USERPROFILE%\Saved Games\ScummVM'),
]

def find(pattern):
    found = []
    for d in places:
        if os.path.isdir(d):
            found += glob.glob(os.path.join(d, pattern)) + glob.glob(os.path.join(d, '*', pattern))
    if not found:
        for root in (os.path.expandvars('%USERPROFILE%'), os.path.splitdrive(GAME)[0] + os.sep):
            for dp, dn, fn in os.walk(root):
                dn[:] = [x for x in dn if not x.startswith(('$', '.')) and x not in ('Windows', 'Program Files', 'Program Files (x86)', 'node_modules')]
                found += [os.path.join(dp, f) for f in fn if glob.fnmatch.fnmatch(f, pattern)]
            if found: break
    return found

def text(path):
    raw = open(path, 'rb').read()
    if raw[:2] == b'\x1f\x8b':
        raw = gzip.decompress(raw)
    return raw.replace(b'\x00', b'').decode('latin-1')

def opn(p):
    try: os.startfile(p)
    except Exception: pass

made = []
logs = find('*desync_s*_g*_h*.log')
if logs:
    by = {}
    for p in logs:
        m = re.search(r'desync_s(\d+)_g(\d+)_h(-?\d+)\.log$', p)
        if m: by.setdefault(int(m.group(1)), []).append(p)
    s = want if want is not None else max(by, key=lambda k: max(os.path.getmtime(p) for p in by[k]))
    if s not in by:
        raise SystemExit(f'No desync log for session {s}. Sessions found: {sorted(by)}')
    lines = []
    for p in by[s]:
        lines += [l.strip() for l in text(p).splitlines() if l.strip().startswith('#')]
    lines.sort(key=lambda l: int(l[1:].split()[0]))
    out = os.path.join(HERE, f'desync log - session {s}.txt')
    open(out, 'w', encoding='utf-8', newline='\r\n').write('\n'.join(lines) + '\n')
    print(f'Desync log: session {s} ({len(lines)} lines) -> {out}')
    print(f'  (other sessions on this computer: {sorted(k for k in by if k != s)}; pick one with: show_logs.bat -s N)')
    made.append(out)
else:
    print('No desync log found yet (play a game in the _Fields copy first).')

TEAMS = {101: 'Bombers', 102: 'Fishes', 103: 'Hornets', 104: 'Melonheads', 105: 'Monsters', 106: 'Wombats',
         122: 'Angels', 123: 'Diamondbacks', 124: 'Braves', 125: 'Edgar Allan Crows', 126: 'Red Sox', 127: 'Cubs',
         128: 'Bean Pushers', 129: 'Reds', 130: 'Indians', 131: 'Rockies', 132: 'Pet Rocks', 133: 'Marlins',
         134: 'Astros', 135: 'Royals', 136: 'Dodgers', 137: 'Beers', 138: 'Twins', 139: 'Rally Rompers', 140: 'Yankees',
         141: 'Mets', 142: 'Athletics', 143: 'Phillies', 144: 'Pirates', 145: 'Padres', 146: 'Major Monopolies',
         147: 'Mariners', 148: 'Cardinals', 149: 'Typhlosion', 150: 'Rangers', 151: 'Blue Jays'}
BAT = ['G', 'AB', 'H', '1B', '2B', '3B', 'HR', 'RBI', 'R', 'BB', 'SO', 'SB', 'E']
PIT = ['BF', 'HA', 'RA', 'K', 'BBA', 'PT', 'B', 'S']

def stats_report(path):
    rows = [l.strip() for l in text(path).splitlines() if l.strip()]
    head = rows[0].split(','); cols = head[:26]
    score = next((h for h in head if h.startswith('score')), 'score ?').split()[1]
    teams = next((h for h in head if h.startswith('teams')), 'teams 0 0').split()[1:]
    kids = [dict(zip(cols, r.split(','))) for r in rows[1:]]
    out = [f'Final score (away-home): {score}', '',
           'Paste-ready: tab-separated, same column order as the league sheet (select the block, copy, paste into',
           'the first stat cell of the player\'s row). IP is outs recorded while pitching / 3.', '']
    for side, label in (('0', 'AWAY'), ('1', 'HOME')):
        noun = int(teams[int(side)]) if len(teams) == 2 else 0
        team = [k for k in kids if k['side'] == side]
        out.append(f'===== {label}: {TEAMS.get(noun, "team " + str(noun))} =====')
        out.append('BATTING')
        out.append('\t'.join(['Player Name'] + BAT))
        for k in team:
            out.append('\t'.join([k['name']] + [k[c] for c in BAT]))
        out.append('')
        out.append('PITCHING (kids who pitched)')
        out.append('\t'.join(['Player Name', 'BF', 'HA', 'RA', 'K', 'BB', 'PT', 'B', 'S', 'IP']))
        for k in team:
            if int(k['BF']) or int(k['PT']):
                ip = round(int(k['OUTS']) / 3, 2)
                out.append('\t'.join([k['name']] + [k[c] for c in PIT] + [f'{ip:.2f}']))
        out.append('')
    out.append('Raw (CSV):')
    out += rows
    return '\n'.join(out) + '\n'

stats = find('*stats_s*_g*.txt')
if stats:
    by = {}
    for p in stats:
        m = re.search(r'stats_s(\d+)_g(\d+)\.txt$', p)
        if m: by.setdefault(int(m.group(1)), []).append((int(m.group(2)), p))
    s = want if want is not None else max(by, key=lambda k: max(os.path.getmtime(p) for _, p in by[k]))
    for g, p in sorted(by.get(s, [])):
        out = os.path.join(HERE, f'stats - session {s} game {g}.txt')
        open(out, 'w', encoding='utf-8', newline='\r\n').write(stats_report(p))
        print(f'Stats: session {s} game {g} -> {out}')
        made.append(out)
else:
    print('No stats yet (they are written when a game ends in the _Fields copy).')

outs = find('*outs.log')
if outs:
    outs.sort(key=os.path.getmtime)
    t = text(outs[-1])
    out = os.path.join(HERE, 'outs_log.txt')
    open(out, 'w', encoding='utf-8', newline='').write(t)
    print(f'Outs log -> {out}')
    made.append(out)
for p in sorted({os.path.realpath(x) for x in find('*online_*.sav')}):
    name = re.sub(r'\.sav$', '', re.sub(r'^.*online_', '', os.path.basename(p)))
    out = os.path.join(HERE, f'online save - {name}.txt')
    open(out, 'w', encoding='utf-8', newline='\r\n').write(text(p).replace('\r\n', '\n'))
    print(f'Online save (vs {name}) -> {out}')

for p in made:
    opn(p)
