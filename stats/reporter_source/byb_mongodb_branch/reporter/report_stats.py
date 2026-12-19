"""BYB-SaveState stats reporter: sends finished online games to the league's MongoDB database.

When you click REPORT STATS on the final score screen, the game saves a report file in ScummVM's save folder
(the game can't go on the internet itself). This turns each new report and its stats file into one "Game" record
and sends it to the league's web link, which saves it in MongoDB.

  python3 report_stats.py          keep running and send reports as they appear (leave it open while you play)
  python3 report_stats.py --once   send what's waiting, then stop
  python3 report_stats.py --test   show the Game record the newest report would send, without sending

Settings are in report_settings.txt next to this file (url= the league's web link, key= the league key).
Windows players use the "Play BYB-SaveState" shortcut instead (same thing, no Python needed)."""
import glob, gzip, hashlib, json, os, re, sys, time, urllib.request
from datetime import datetime, timezone

HELPER = 'byb-py-1'
HERE = os.path.dirname(os.path.abspath(__file__))
SENT = os.path.join(HERE, 'sent_reports.txt')
# the clean game's teams (team numbers as the game stores them)
TEAMS = {101: 'Bombers', 102: 'Fishes', 103: 'Hornets', 104: 'Melonheads', 105: 'Monsters', 106: 'Wombats',
         122: 'Angels', 123: 'Diamondbacks', 124: 'Braves', 125: 'Orioles', 126: 'Red Sox', 127: 'Cubs',
         128: 'White Sox', 129: 'Reds', 130: 'Indians', 131: 'Rockies', 132: 'Tigers', 133: 'Marlins',
         134: 'Astros', 135: 'Royals', 136: 'Dodgers', 137: 'Brewers', 138: 'Twins', 139: 'Expos', 140: 'Yankees',
         141: 'Mets', 142: 'Athletics', 143: 'Phillies', 144: 'Pirates', 145: 'Padres', 146: 'Giants',
         147: 'Mariners', 148: 'Cardinals', 149: 'Devil Rays', 150: 'Rangers', 151: 'Blue Jays'}
FIELDS = ['Dirt Yards', 'Playground Commons', 'Cement Gardens', 'Eckman Acres', 'Big City Stadium', 'Super Colossal Dome',
          'Steele Stadium', 'Tin Can Alley', 'Parks Dept. Field #2', 'Sandy Flats']
# columns at the end of each stats row (the game writes them in this order)
STATS = ['G', 'AB', 'H', '1B', '2B', '3B', 'HR', 'RBI', 'R', 'BB', 'SO', 'SB', 'E',
         'BF', 'HA', 'RA', 'K', 'BBA', 'PT', 'B', 'S', 'OUTS', 'POS']
BATTING = ['G', 'AB', 'H', '1B', '2B', '3B', 'HR', 'RBI', 'R', 'BB', 'SO', 'SB', 'E']
PITCHING = {'BF': 'BF', 'HA': 'H', 'RA': 'R', 'K': 'K', 'BBA': 'BB', 'PT': 'Pitches', 'B': 'Balls', 'S': 'Strikes', 'OUTS': 'Outs'}
POSITIONS = ['LF', 'CF', 'RF', '3B', '2B', '1B', 'SS', 'C', 'P']
PLACES = [os.path.expandvars(p) for p in (
    r'%APPDATA%\ScummVM\Saved games', r'%APPDATA%\ScummVM\Saves', r'%USERPROFILE%\Documents\ScummVM Savegames',
    r'%USERPROFILE%\Saved Games\ScummVM')] + [os.path.expanduser(p) for p in (
    '~/Library/Application Support/ScummVM/Savegames', '~/Documents/ScummVM Savegames', '~/.local/share/scummvm/saves')]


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


def find_reports():
    found = []
    for d in PLACES:
        if os.path.isdir(d):
            found += glob.glob(os.path.join(d, '*report_s*_g*.txt')) + glob.glob(os.path.join(d, '*', '*report_s*_g*.txt'))
    return sorted(set(found), key=os.path.getmtime)


class Practice(ValueError):
    pass


def build(report_path):
    """The report and its stats file -> (the Game record, this coach's name). Raises ValueError if they can't be read."""
    rep = {}
    for line in text(report_path).splitlines():
        if '=' in line:
            k, v = line.split('=', 1); rep[k.strip()] = v.strip()
    if rep.get('bodls_report') != '1' or rep.get('end') != '1':
        raise ValueError('report file is incomplete')
    if rep.get('online', '0') in ('', '0'):
        raise Practice('not an online game, so not sent')
    d, name = os.path.split(report_path)
    i = name.rindex('report_')
    stats_path = os.path.join(d, name[:i] + 'stats_' + name[i + len('report_'):])
    if not os.path.exists(stats_path):
        raise ValueError('its stats file is missing: ' + os.path.basename(stats_path))
    rows = [l.strip() for l in text(stats_path).splitlines() if l.strip()]
    if not rows or ',POS,' not in rows[0]:
        raise ValueError('its stats file is from another version')
    kids = {'away': {}, 'home': {}}; canon_rows = []
    for r in rows[1:]:
        f = r.split(',')
        if len(f) < 4 + len(STATS): continue
        n = dict(zip(STATS, (int(x) for x in f[-len(STATS):])))
        side = 'away' if f[0] == '0' else 'home'
        slot = int(f[1])
        kids[side]['Kid%d' % slot] = {
            'Name': ','.join(f[3:-len(STATS)]), 'Kid ID': int(f[2]), 'Batting Order': slot,
            'Position': POSITIONS[n['POS']] if 0 <= n['POS'] < 9 else '',
            'Batting': {k: n[k] for k in BATTING},
            'Pitching': {v: n[k] for k, v in PITCHING.items()}}
        canon_rows.append(','.join(f[:3] + f[-len(STATS):]))
    if not kids['away'] or not kids['home']:
        raise ValueError('its stats file has no players')
    ints = lambda k: [int(x) for x in rep.get(k, '').split()]
    teams, runs = ints('teams'), ints('runs')
    hits, errors = ints('hits') or [0, 0], ints('errors') or [0, 0]
    if len(teams) != 2 or len(runs) != 2:
        raise ValueError('report has no teams or score')
    line = ints('line')
    side = {'0': 'away', '1': 'home'}.get(rep.get('me', ''), '')
    if not side:
        raise ValueError("report doesn't say which team was yours")
    coach = {side: rep.get('mycoach', ''), ('home' if side == 'away' else 'away'): rep.get('oppcoach', '')}
    # the same game on both computers gets the same id: only numbers both games share, nothing local like names
    canon = 'byb1|%s|%s|%s|%s' % (rep.get('version', ''), ' '.join(map(str, teams)), ' '.join(map(str, runs)), '|'.join(canon_rows))
    gid = hashlib.sha1(canon.encode('latin-1')).hexdigest()[:12].upper()
    fno = int(rep.get('field', '0') or 0)
    lines = {'away': line[0::2], 'home': line[1::2]}

    def stats(s, k):
        t = {'Name': TEAMS.get(teams[s], 'Team %d' % teams[s]), 'Team No': teams[s], 'Runs': runs[s],
             'Hits': hits[s], 'Errors': errors[s], 'Line Score': lines[k]}
        return {**dict(sorted(kids[k].items(), key=lambda kv: kv[1]['Batting Order'])), 'team': t}

    played = datetime.fromtimestamp(os.path.getmtime(stats_path), timezone.utc).astimezone().isoformat(timespec='seconds')
    return {
        'GameID': gid,
        'Away Coach ID': coach['away'],
        'Home Coach ID': coach['home'],
        'Home Coach Stats': stats(1, 'home'),
        'Away Coach Stats': stats(0, 'away'),
        'Played': played, 'Version': rep.get('version', ''),
        'Field': FIELDS[fno] if 0 <= fno < len(FIELDS) else 'Field %d' % fno,
        'Innings': max(len(lines['away']), len(lines['home'])),
    }, coach[side]


def send(url, key, game, by):
    body = json.dumps({'key': key, 'helper': HELPER, 'reportedBy': by, 'game': game}).encode('utf-8')
    req = urllib.request.Request(url, data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode('utf-8'))


def sent_ids():
    if not os.path.exists(SENT): return set()
    return {l.split('|')[0] + '|' + l.split('|')[1] for l in open(SENT, encoding='utf-8') if l.count('|') >= 2}


def tag(p):
    return os.path.basename(p) + '|' + str(int(os.path.getmtime(p)))


def note(p, gid, result):
    with open(SENT, 'a', encoding='utf-8') as f:
        f.write('%s|%s|%s|%s\n' % (tag(p), gid, result, datetime.now().isoformat(timespec='seconds')))


def run_once(cfg, quiet=False):
    done = sent_ids()
    for p in find_reports():
        if tag(p) in done: continue
        try:
            game, me = build(p)
        except Practice as e:
            note(p, '-', 'practice')
            if not quiet: print('Skipping', os.path.basename(p) + ':', e)
            continue
        except (ValueError, OSError) as e:
            if not quiet: print('Skipping', os.path.basename(p) + ':', e)
            continue
        a, h = game['Away Coach Stats']['team'], game['Home Coach Stats']['team']
        what = '%s %d at %s %d' % (a['Name'], a['Runs'], h['Name'], h['Runs'])
        try:
            r = send(cfg['url'], cfg.get('key', ''), game, me)
        except Exception as e:
            print(time.strftime('%H:%M'), 'Could not send', what, '(will try again):', e); continue
        if not r.get('ok'):
            print(time.strftime('%H:%M'), 'The league database refused', what + ':', r.get('error')); continue
        msg = {'new': 'sent', 'confirmed': 'sent (the other coach had sent it too, so it now counts as confirmed)',
               'repeat': 'was already in the database'}
        print(time.strftime('%H:%M'), what, '-', msg.get(r.get('result'), r.get('result')), '(game', game['GameID'] + ')')
        note(p, game['GameID'], r.get('result'))


def main():
    cfg = settings()
    if '--test' in sys.argv:
        reps = find_reports()
        if not reps: sys.exit('No reports found yet. Click REPORT STATS after a game first.')
        try:
            print(json.dumps(build(reps[-1])[0], indent=1))
        except ValueError as e:
            sys.exit('The newest report can\'t be sent: %s' % e)
        return
    if not cfg.get('url', '').startswith('https://'):
        sys.exit('Put the league\'s web link in report_settings.txt (url=https://...) first.')
    if '--once' in sys.argv:
        run_once(cfg); return
    print('BYB-SaveState stats reporter is running. Click REPORT STATS after a game and it sends it. Close this window to stop.')
    while True:
        run_once(cfg, quiet=True)
        time.sleep(5)


if __name__ == '__main__':
    main()
