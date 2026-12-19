"""Compares two players' desync logs and says where the games stopped matching.

Usage: drag both players' "desync log" .txt files onto compare_logs.bat (or: python compare_logs.py A.txt B.txt).
Writes desync_report.txt next to this file and opens it.

How it works: both computers write the same checkpoints (game start, each batter, each pitch, each ball in play,
each play's end, each half-inning), each with a snapshot of the game: inning, outs, count, score, batter,
runners, pitcher and his fatigue, and for balls in play the ball's speed and position. In a game that's in sync
the two lists are identical. The first checkpoint where they differ is where the desync started; if one list
just stops, that computer crashed or froze there. Network messages (sent/received) are listed around that point.
"""
import os, re, sys, subprocess
KIDS = {1: 'Med Machine', 3: 'Angela Delvecchio', 2: 'Maria Luna', 4: 'Vicki Kawaguchi', 5: 'Gretchen Hasselhoff', 6: 'Sally Dobbs', 7: 'Billy Jean Blackwood', 8: 'Ashley Webber', 9: 'Sidney Webber', 10: 'Kiesha Phillips', 11: 'Stephanie Morgan', 12: 'Luanne Lui', 13: 'Annie Frazier', 14: 'Jocinda Smith', 15: 'Lisa Crocket', 16: 'Ronny Dobbs', 17: 'Achmed Khan', 18: 'Amir Khan', 19: 'Kenny Kawaguchi', 20: 'Pete Wheeler', 21: 'Dmitri Petrovich', 22: 'Ricky Johnson', 23: 'Marky Dubois', 24: 'Reese Worthington', 25: 'Pablo Sanchez', 26: 'Tony Delvecchio', 27: 'Jorge Garcia', 28: 'Dante Robinson', 29: 'Ernie Steele', 30: 'Mikey Thomas', 31: 'Mo Vaughn', 32: 'Randy Johnson', 33: 'Chipper Jones', 34: 'Cal Ripken Jr', 35: 'Nomar Garciaparra', 36: 'Sammy Sosa', 37: 'Frank Thomas', 38: 'Barry Larkin', 39: 'Kenny Lofton', 40: 'Larry Walker', 41: 'Juan Gonzalez', 42: 'Alex Gonzalez', 43: 'Jeff Bagwell', 44: 'Carlos Beltran', 45: 'Raul Mondesi', 46: 'Jeromy Burnitz', 47: 'Marty Cordova', 48: 'Vladimir Guerrero', 49: 'Mike Piazza', 50: 'Derek Jeter', 51: 'Jason Giambi', 52: 'Curt Schilling', 53: 'Jason Kendall', 54: 'Tony Gwynn', 55: 'Barry Bonds', 56: 'Ken Griffey Jr', 57: 'Mark Mcgwire', 58: 'Jose Canseco', 59: 'Ivan Rodriguez', 60: 'Shawn Green', 61: 'Alex Rodriguez', 62: 'Amy Bostwick', 63: 'Arlene Perez', 64: 'Betty Houstan', 65: 'Cindy Chang', 66: 'Clarice Reid', 67: 'Colleen Klinker', 68: 'Debby Nagasawa', 69: 'Diana Hayes', 70: 'Esther French', 71: 'Francis Blewer', 72: 'Gail Weinmann', 73: 'Grace Tipton', 74: 'Hannah Peavy', 75: 'Heather Quinn', 76: 'Holly Franklin', 77: 'Isabelle Marelli', 78: 'Jane Davis', 79: 'Joella Minotti', 80: 'Judy Abwunza', 81: 'Julie Dunkel', 82: 'Karen Donato', 83: 'Katie Shankar', 84: 'Krissy Mulligan', 85: 'Lara Nunez', 86: 'Leah Wayne', 87: 'Lena Ng', 88: 'Linda Potter', 89: 'Liz Kinghorn', 90: 'Marianna Rauf', 91: 'Mary Reilly', 92: 'Michiko Adachi', 93: 'Molly May', 94: 'Nancy Chin', 95: 'Olga Tollefson', 96: 'Olive Hussein', 97: 'Petra Chekov', 98: 'Ramona Bennett', 99: 'Randi Uno', 100: 'Serena Damonte', 101: 'Sheila Basanti', 102: 'Sonja Hagen', 103: 'Stacy Gordon', 104: 'Star Moonbeam', 105: 'Tanya Uchida', 106: 'Tiffany Bosworth', 107: 'Tina Herrara', 108: 'Vanna Steinman', 109: 'Veronica Lee', 110: 'Whitney Singh', 111: 'Zena Fromme', 112: 'Andres Ibsen', 113: 'Artie Pimbleton', 114: 'Bobby Bulgrien', 115: 'Bret Olson', 116: 'Carlos Ocampo', 117: 'Chad Koppel', 118: 'Chico Pappas', 119: 'Chris Milton', 120: 'Chucky Flinder', 121: 'Davy Marian', 122: 'Dominique Lowe', 123: 'Earl Abbot', 124: 'Eric Lebeaux', 125: 'Felix Grant', 126: 'Fernando Diaz', 127: 'Franky Holly', 128: 'Fred Benson', 129: 'Gary Allen', 130: 'George Coleman', 131: 'Henri Deschenes', 132: 'Horace Young', 133: 'Ibrahim Mohamed', 134: 'Isaac Drummond', 135: 'Jack Joseph', 136: 'Jay Green', 137: 'Jim Kiley', 138: 'Johnny Omar', 139: 'Jordan Thorner', 140: 'Mickey Oconnor', 141: 'Murray Goldman', 142: 'Nate Kowalski', 143: 'Nicky Winston', 144: 'Omar Stephano', 145: 'Paco Kaufman', 146: 'Pj Shareef', 147: 'Rafael Hendrix', 148: 'Ray Tran', 149: 'Robby Bocko', 150: 'Ryan Vanderhoek', 151: 'Shane Smith', 152: 'Stan Olafson', 153: 'Stevie Lindt', 154: 'Stuart Sullivan', 155: 'Timmy Unger', 156: 'Todd Xavier', 157: 'Vic Soufle', 158: 'Vladimir Womak', 159: 'Wally Evans', 160: 'Wing Kwan', 161: 'Zenon Estrada', 162: 'Alexis Weis', 163: 'Angelique Harding', 164: 'Catherine Asher', 165: 'Clair Nelson', 166: 'Courtney Valentino', 167: 'Dana Sekula', 168: 'Ellen Martinez', 169: 'Erin Harris', 170: 'Esmarelda Heimann', 171: 'Ezra Travolta', 172: 'Fabienne Callahan', 173: 'Francesca Whitaker', 174: 'Gloria Keitel', 175: 'Heidi Thurman', 176: 'Joan Mae', 177: 'Jody Palmer', 178: 'Katelyn Cain', 179: 'Kathy Wolf', 180: 'Lindsy Felgate', 181: 'Lorelei Ikaye', 182: 'Mamie Skiumsby', 183: 'Mandy Coolidge', 184: 'Rosanna Phelps', 185: 'Ruth Proutt', 186: 'Samantha Winslow', 187: 'Tatiana Jackson', 188: 'Tracy Hoban', 189: 'Uma Morris', 190: 'Vanessa Goodman', 191: 'Victoria Shamberg', 192: 'Adam Van', 193: 'Alan Hulsman', 194: 'Billy Mendelson', 195: 'Brad Bender', 196: 'Buddy Martin', 197: 'Butch Sherrod', 198: 'Cameron Haines', 199: 'Chandler Huggins', 200: 'Daniel Willis', 201: 'Derek Mccattery', 202: 'Donald Vogel', 203: 'Guiseppe Pachasa', 204: 'Ivan King', 205: 'Jerry Mahoney', 206: 'Jose Meisenheimer', 207: 'Lance Lambert', 208: 'Marsellus Marx', 209: 'Matthew La', 210: 'Maynard Mcelroy', 211: 'Melvin Berger', 212: 'Parker Collum', 213: 'Peter Levine', 214: 'Quentin Driver', 215: 'Randolph Glueckert', 216: 'Samuel Middleton', 217: 'Scotty Roth', 218: 'Terry Vega', 219: 'Vincent Sweet', 220: 'Walter Hall', 221: 'Wayne Pitman', 222: 'Rachel La', 223: 'Kendra Yarbrough', 224: 'Berit Greenwalt', 225: 'Rose Fluegel', 226: 'Maya Woodruff', 227: 'Trent Sizemore', 228: 'Perry Marx', 229: 'Dominic Hoskins', 230: 'Umberto Anders', 231: 'Thor Herring', 232: 'Alicia Blakely', 233: 'Amanda Hellerman', 234: 'Anna Goudreau', 235: 'Barbara Jones', 236: 'Brenda Markart', 237: 'Cheryl Reynolds', 238: 'Christina Beattie', 239: 'Claudia Villarta', 240: 'Dawn Cozart', 241: 'Emily Lewbel', 242: 'Fay Dawson', 243: 'Gwen Sears', 244: 'Hillary Vargas', 245: 'Ingrid Dahlman', 246: 'Jessica Wassersas', 247: 'Jillian Paine', 248: 'Kristen Sullivan', 249: 'Kay Otoole', 250: 'Libby Futterman', 251: 'Marilyn Mcdonnell', 252: 'Melissa Waters', 253: 'Nan Porter', 254: 'Pamela Kirkos', 255: 'Raquel Cullen', 256: 'Sarah Maxwell', 257: 'Susan Gore', 258: 'Sophie Meyer', 259: 'Tonya Lesco', 260: 'Wendy Parsons', 261: 'Yvonne Carter', 262: 'Zoe Mallory', 263: 'Mr Clanky'}
NET = {1: 'NET-DIALOGUE', 2: 'NET-SETROOM', 3: 'NET-ASK-WHO-IS-MASTER', 4: 'NET-I-AM-MASTER', 5: 'NET-YELL', 7: 'NET-WAITFLAG', 8: 'NET-TEAMS-INFO', 10: 'NET-SET-FIELDERS-SKEW', 12: 'NET-PING', 13: 'NET-PONG', 14: 'NET-RUNNER-SCORED', 15: 'NET-RUNNER-OUT', 17: 'NET-PICK-FIRST', 18: 'NET-PICKED-KID', 19: 'NET-ZPLANE-ON', 20: 'NET-RUNNER-CLICK', 21: 'NET-SET-RUNNER-VARS', 22: 'NET-BACK-FROM-TIMEOUT', 23: 'NET-CALL-TIMEOUT', 24: 'NET-SEND-STAT', 25: 'NET-OV-PLAY-OVER', 26: 'NET-OV-SFX', 27: 'NET-REDUCE-FATIGUE', 28: 'NET-SET-PLAYER-FATIGUE', 29: 'NET-DRAW-BALL-DISTANCE-DECAL', 30: 'NET-BATVIEW-MESSAGE', 34: 'NET-CHECK-TEAM-SELECTION', 35: 'NET-TEAM-INFO', 38: 'NET-YELL-THUMB', 39: 'NET-smth-pause-flag', 42: 'NET-maybe-abort-game', 53: 'NET-maybe-skip-picking-team', 54: 'NET-smth-powerup'}
CHECK = ('GAME', 'BATTER', 'PITCH', 'HIT', 'PLAYEND', 'HALF')
PLAIN = {'GAME': 'game start', 'BATTER': 'new batter', 'PITCH': 'pitch', 'HIT': 'ball in play',
         'PLAYEND': 'end of a play', 'HALF': 'new half-inning'}
FIELDS = [('half', 'half-inning'), ('outs', 'outs'), ('count', 'balls-strikes'), ('runs', 'score (away-home)'),
          ('homebat', 'home team batting'), ('order', 'batting-order spot'), ('batter', 'batter'),
          ('bases', 'runners on 1st/2nd/3rd'), ('teams', 'teams'), ('length', 'game length'),
          ('pitcher', 'pitcher'), ('fatigue', 'pitcher fatigue'), ('pitch', 'pitch type'), ('at', 'pitch aim'),
          ('slot', 'batting slot'), ('field', 'field slot'), ('fields', 'number of fields installed'), ('same', 'same batter again'), ('hit', 'ball was hit'), ('walk', 'walk'),
          ('swing', 'swing type'), ('vel', 'ball speed x/y/z'), ('pos', 'ball position x/y/z')]

def kid(n):
    n = int(n)
    return KIDS.get(n, str(n)) if n else '-'

def parse(path):
    raw = open(path, 'rb').read().replace(b'\x00', b'').decode('latin-1')
    ev = []
    for line in raw.splitlines():
        line = line.strip()
        m = re.match(r'#(\d+) (\w+) (.*)', line)
        if not m:
            continue
        seq, kind, rest = int(m.group(1)), m.group(2), m.group(3)
        e = {'seq': seq, 'kind': kind, 'line': line}
        if kind in ('SEND', 'RECV'):
            mm = re.match(r'msg (\d+) args (-?\d+) (-?\d+) (-?\d+) (-?\d+)', rest)
            if mm:
                e['msg'] = int(mm.group(1)); e['args'] = tuple(int(x) for x in mm.groups()[1:])
            ev.append(e); continue
        if kind not in CHECK:
            continue
        state, _, ctx = rest.partition('||')
        toks = state.replace('|', ' ').split()
        f = {}; i = 0
        keys = {k for k, _ in FIELDS}
        while i < len(toks):
            if toks[i] in keys:
                k = toks[i]; j = i + 1; vals = []
                while j < len(toks) and toks[j] not in keys:
                    vals.append(toks[j]); j += 1
                f[k] = ' '.join(vals); i = j
            else:
                i += 1
        e['f'] = f; e['ctx'] = ctx.strip()
        ev.append(e)
    ev.sort(key=lambda e: e['seq'])
    return ev

def show(e):
    if 'f' not in e:
        if 'msg' in e:
            return f"{'sent' if e['kind'] == 'SEND' else 'got '} {NET.get(e['msg'], e['msg'])} {' '.join(map(str, e['args']))}"
        return e['line']
    f = e['f']
    s = f"{PLAIN[e['kind']]}: half {f.get('half')} outs {f.get('outs')} count {f.get('count')} score {f.get('runs')}"
    if 'batter' in f: s += f", batter {kid(f['batter'])}"
    if 'bases' in f: s += ', on base ' + '/'.join(kid(x) for x in f['bases'].split())
    if f.get('pitcher') not in (None, '0'): s += f", pitcher {kid(f['pitcher'])} (fatigue {f.get('fatigue')})"
    if e['kind'] == 'HIT': s += f", ball speed {f.get('vel')}"
    return s

def describe(k, v):
    if k in ('batter', 'pitcher'): return kid(v)
    if k == 'bases': return '/'.join(kid(x) for x in v.split())
    return v

def main(a_path, b_path):
    A, B = parse(a_path), parse(b_path)
    na, nb = os.path.basename(a_path), os.path.basename(b_path)
    out = []
    w = out.append
    w(f'Desync report\n  Log A: {na}  ({len(A)} lines)\n  Log B: {nb}  ({len(B)} lines)\n')
    ca = [e for e in A if 'f' in e]; cb = [e for e in B if 'f' in e]
    if not ca or not cb:
        w('One of the logs has no game checkpoints in it (was it from an online game in the _Fields copy?).')
        return out
    n = min(len(ca), len(cb)); bad = None
    for i in range(n):
        if ca[i]['kind'] != cb[i]['kind'] or ca[i]['f'] != cb[i]['f']:
            bad = i; break
    def context(events, upto, cnt=12):
        idx = next(k for k, e in enumerate(events) if e is upto)
        return events[max(0, idx - cnt):idx + 1]
    if bad is None and len(ca) == len(cb):
        w(f'IN SYNC: all {n} checkpoints match.')
        last_a, last_b = ca[-1], cb[-1]
        w(f'  Both logs end at: {show(last_a)}')
        w('  If the game crashed anyway, the crash came after this point; the network messages at the end of each log are below.')
        tail_a, tail_b = A[-15:], B[-15:]
    elif bad is None:
        short, long_, sname, lname = (ca, cb, 'A', 'B') if len(ca) < len(cb) else (cb, ca, 'B', 'A')
        w(f'IN SYNC until log {sname} STOPS: the first {n} checkpoints match, then log {sname} has nothing more.')
        w(f'  Log {sname} stops after: {show(short[-1])}')
        w(f'  Log {lname} carries on with: {show(long_[n])}')
        w(f'  That usually means computer {sname} crashed, froze, or was quit at that point.')
        tail_a, tail_b = A[-15:], B[-15:]
    else:
        ea, eb = ca[bad], cb[bad]
        w(f'DESYNC at checkpoint {bad + 1} (the {bad} before it match).')
        prev = ca[bad - 1] if bad else None
        if prev: w(f'  Last checkpoint that matched: {show(prev)}')
        if ea['kind'] != eb['kind']:
            w(f'  The two computers were at different points in the game:')
            w(f'    A: {show(ea)}'); w(f'    B: {show(eb)}')
        else:
            w(f'  Both were at: {PLAIN[ea["kind"]]}')
            w(f'  What differs:')
            for k, label in FIELDS:
                va, vb = ea['f'].get(k), eb['f'].get(k)
                if va != vb:
                    w(f'    {label:24s} A: {describe(k, va) if va else "-":30s} B: {describe(k, vb) if vb else "-"}')
            w(f'  A: {show(ea)}'); w(f'  B: {show(eb)}')
        tail_a, tail_b = context(A, ea), context(B, eb)
    # messages one side sent that the other never got, from the last matching checkpoint on
    w('')
    start = (bad if bad is not None else n) - 1
    sa = ca[start]['seq'] if start >= 0 else 0; sb = cb[start]['seq'] if start >= 0 else 0
    for name, S, R, ss, rs in (('A', A, B, sa, sb), ('B', B, A, sb, sa)):
        sent = [(e['msg'], e['args']) for e in S if e['kind'] == 'SEND' and e['seq'] > ss and 'msg' in e]
        got = [(e['msg'], e['args']) for e in R if e['kind'] == 'RECV' and e['seq'] > rs and 'msg' in e]
        missing = []
        for m in sent:
            if m in got: got.remove(m)
            else: missing.append(m)
        other = 'B' if name == 'A' else 'A'
        if missing:
            w(f'Messages {name} sent after that point that {other} never got ({len(missing)}):')
            for m, args in missing[:20]:
                w(f'    {NET.get(m, m)} {" ".join(map(str, args))}')
        else:
            w(f'Every message {name} sent after that point reached {other}.')
    for name, tail in (('A', tail_a), ('B', tail_b)):
        w(f'\nLog {name}, the lines leading up to it:')
        for e in tail:
            w(f'    #{e["seq"]:<6} {show(e)}')
    return out

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if a.strip()]
    if len(args) != 2:
        raise SystemExit('Drag exactly two desync log files onto compare_logs.bat (one from each player).')
    report = '\n'.join(main(*args)) + '\n'
    here = os.path.dirname(os.path.abspath(__file__))
    out = os.path.join(here, 'desync_report.txt')
    open(out, 'w', encoding='utf-8').write(report)
    print(report)
    try:
        os.startfile(out)
    except Exception:
        pass
