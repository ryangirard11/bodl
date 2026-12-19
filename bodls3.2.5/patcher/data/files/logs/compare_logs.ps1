# Compares two players' desync logs and says where the games stopped matching.
#
# Usage: drag both players' "desync log" .txt files onto compare_logs.bat at the same time.
# Writes desync_report.txt next to this file and opens it.
#
# How it works: both computers write the same checkpoints (game start, each batter, each pitch, each ball in play,
# each play's end, each half-inning), each with a snapshot of the game: inning, outs, count, score, batter,
# runners, pitcher and his fatigue, and for balls in play the ball's speed and position. In a game that's in sync
# the two lists are identical. The first checkpoint where they differ is where the desync started; if one list
# just stops, that computer crashed or froze there. Network messages (sent/received) are listed around that point.
# Needs only Windows PowerShell (built into Windows); same report as compare_logs.py.
$ErrorActionPreference = 'Stop'
$KIDS = @{1='Med Machine'; 3='Angela Delvecchio'; 2='Maria Luna'; 4='Vicki Kawaguchi'; 5='Gretchen Hasselhoff'; 6='Sally Dobbs'; 7='Billy Jean Blackwood'; 8='Ashley Webber'; 9='Sidney Webber'; 10='Kiesha Phillips'; 11='Stephanie Morgan'; 12='Luanne Lui'; 13='Annie Frazier'; 14='Jocinda Smith'; 15='Lisa Crocket'; 16='Ronny Dobbs'; 17='Achmed Khan'; 18='Amir Khan'; 19='Kenny Kawaguchi'; 20='Pete Wheeler'; 21='Dmitri Petrovich'; 22='Ricky Johnson'; 23='Marky Dubois'; 24='Reese Worthington'; 25='Pablo Sanchez'; 26='Tony Delvecchio'; 27='Jorge Garcia'; 28='Dante Robinson'; 29='Ernie Steele'; 30='Mikey Thomas'; 31='Mo Vaughn'; 32='Randy Johnson'; 33='Chipper Jones'; 34='Cal Ripken Jr'; 35='Nomar Garciaparra'; 36='Sammy Sosa'; 37='Frank Thomas'; 38='Barry Larkin'; 39='Kenny Lofton'; 40='Larry Walker'; 41='Juan Gonzalez'; 42='Alex Gonzalez'; 43='Jeff Bagwell'; 44='Carlos Beltran'; 45='Raul Mondesi'; 46='Jeromy Burnitz'; 47='Marty Cordova'; 48='Vladimir Guerrero'; 49='Mike Piazza'; 50='Derek Jeter'; 51='Jason Giambi'; 52='Curt Schilling'; 53='Jason Kendall'; 54='Tony Gwynn'; 55='Barry Bonds'; 56='Ken Griffey Jr'; 57='Mark Mcgwire'; 58='Jose Canseco'; 59='Ivan Rodriguez'; 60='Shawn Green'; 61='Alex Rodriguez'; 62='Amy Bostwick'; 63='Arlene Perez'; 64='Betty Houstan'; 65='Cindy Chang'; 66='Clarice Reid'; 67='Colleen Klinker'; 68='Debby Nagasawa'; 69='Diana Hayes'; 70='Esther French'; 71='Francis Blewer'; 72='Gail Weinmann'; 73='Grace Tipton'; 74='Hannah Peavy'; 75='Heather Quinn'; 76='Holly Franklin'; 77='Isabelle Marelli'; 78='Jane Davis'; 79='Joella Minotti'; 80='Judy Abwunza'; 81='Julie Dunkel'; 82='Karen Donato'; 83='Katie Shankar'; 84='Krissy Mulligan'; 85='Lara Nunez'; 86='Leah Wayne'; 87='Lena Ng'; 88='Linda Potter'; 89='Liz Kinghorn'; 90='Marianna Rauf'; 91='Mary Reilly'; 92='Michiko Adachi'; 93='Molly May'; 94='Nancy Chin'; 95='Olga Tollefson'; 96='Olive Hussein'; 97='Petra Chekov'; 98='Ramona Bennett'; 99='Randi Uno'; 100='Serena Damonte'; 101='Sheila Basanti'; 102='Sonja Hagen'; 103='Stacy Gordon'; 104='Star Moonbeam'; 105='Tanya Uchida'; 106='Tiffany Bosworth'; 107='Tina Herrara'; 108='Vanna Steinman'; 109='Veronica Lee'; 110='Whitney Singh'; 111='Zena Fromme'; 112='Andres Ibsen'; 113='Artie Pimbleton'; 114='Bobby Bulgrien'; 115='Bret Olson'; 116='Carlos Ocampo'; 117='Chad Koppel'; 118='Chico Pappas'; 119='Chris Milton'; 120='Chucky Flinder'; 121='Davy Marian'; 122='Dominique Lowe'; 123='Earl Abbot'; 124='Eric Lebeaux'; 125='Felix Grant'; 126='Fernando Diaz'; 127='Franky Holly'; 128='Fred Benson'; 129='Gary Allen'; 130='George Coleman'; 131='Henri Deschenes'; 132='Horace Young'; 133='Ibrahim Mohamed'; 134='Isaac Drummond'; 135='Jack Joseph'; 136='Jay Green'; 137='Jim Kiley'; 138='Johnny Omar'; 139='Jordan Thorner'; 140='Mickey Oconnor'; 141='Murray Goldman'; 142='Nate Kowalski'; 143='Nicky Winston'; 144='Omar Stephano'; 145='Paco Kaufman'; 146='Pj Shareef'; 147='Rafael Hendrix'; 148='Ray Tran'; 149='Robby Bocko'; 150='Ryan Vanderhoek'; 151='Shane Smith'; 152='Stan Olafson'; 153='Stevie Lindt'; 154='Stuart Sullivan'; 155='Timmy Unger'; 156='Todd Xavier'; 157='Vic Soufle'; 158='Vladimir Womak'; 159='Wally Evans'; 160='Wing Kwan'; 161='Zenon Estrada'; 162='Alexis Weis'; 163='Angelique Harding'; 164='Catherine Asher'; 165='Clair Nelson'; 166='Courtney Valentino'; 167='Dana Sekula'; 168='Ellen Martinez'; 169='Erin Harris'; 170='Esmarelda Heimann'; 171='Ezra Travolta'; 172='Fabienne Callahan'; 173='Francesca Whitaker'; 174='Gloria Keitel'; 175='Heidi Thurman'; 176='Joan Mae'; 177='Jody Palmer'; 178='Katelyn Cain'; 179='Kathy Wolf'; 180='Lindsy Felgate'; 181='Lorelei Ikaye'; 182='Mamie Skiumsby'; 183='Mandy Coolidge'; 184='Rosanna Phelps'; 185='Ruth Proutt'; 186='Samantha Winslow'; 187='Tatiana Jackson'; 188='Tracy Hoban'; 189='Uma Morris'; 190='Vanessa Goodman'; 191='Victoria Shamberg'; 192='Adam Van'; 193='Alan Hulsman'; 194='Billy Mendelson'; 195='Brad Bender'; 196='Buddy Martin'; 197='Butch Sherrod'; 198='Cameron Haines'; 199='Chandler Huggins'; 200='Daniel Willis'; 201='Derek Mccattery'; 202='Donald Vogel'; 203='Guiseppe Pachasa'; 204='Ivan King'; 205='Jerry Mahoney'; 206='Jose Meisenheimer'; 207='Lance Lambert'; 208='Marsellus Marx'; 209='Matthew La'; 210='Maynard Mcelroy'; 211='Melvin Berger'; 212='Parker Collum'; 213='Peter Levine'; 214='Quentin Driver'; 215='Randolph Glueckert'; 216='Samuel Middleton'; 217='Scotty Roth'; 218='Terry Vega'; 219='Vincent Sweet'; 220='Walter Hall'; 221='Wayne Pitman'; 222='Rachel La'; 223='Kendra Yarbrough'; 224='Berit Greenwalt'; 225='Rose Fluegel'; 226='Maya Woodruff'; 227='Trent Sizemore'; 228='Perry Marx'; 229='Dominic Hoskins'; 230='Umberto Anders'; 231='Thor Herring'; 232='Alicia Blakely'; 233='Amanda Hellerman'; 234='Anna Goudreau'; 235='Barbara Jones'; 236='Brenda Markart'; 237='Cheryl Reynolds'; 238='Christina Beattie'; 239='Claudia Villarta'; 240='Dawn Cozart'; 241='Emily Lewbel'; 242='Fay Dawson'; 243='Gwen Sears'; 244='Hillary Vargas'; 245='Ingrid Dahlman'; 246='Jessica Wassersas'; 247='Jillian Paine'; 248='Kristen Sullivan'; 249='Kay Otoole'; 250='Libby Futterman'; 251='Marilyn Mcdonnell'; 252='Melissa Waters'; 253='Nan Porter'; 254='Pamela Kirkos'; 255='Raquel Cullen'; 256='Sarah Maxwell'; 257='Susan Gore'; 258='Sophie Meyer'; 259='Tonya Lesco'; 260='Wendy Parsons'; 261='Yvonne Carter'; 262='Zoe Mallory'; 263='Mr Clanky'}
$NET = @{1='NET-DIALOGUE'; 2='NET-SETROOM'; 3='NET-ASK-WHO-IS-MASTER'; 4='NET-I-AM-MASTER'; 5='NET-YELL'; 7='NET-WAITFLAG'; 8='NET-TEAMS-INFO'; 10='NET-SET-FIELDERS-SKEW'; 12='NET-PING'; 13='NET-PONG'; 14='NET-RUNNER-SCORED'; 15='NET-RUNNER-OUT'; 17='NET-PICK-FIRST'; 18='NET-PICKED-KID'; 19='NET-ZPLANE-ON'; 20='NET-RUNNER-CLICK'; 21='NET-SET-RUNNER-VARS'; 22='NET-BACK-FROM-TIMEOUT'; 23='NET-CALL-TIMEOUT'; 24='NET-SEND-STAT'; 25='NET-OV-PLAY-OVER'; 26='NET-OV-SFX'; 27='NET-REDUCE-FATIGUE'; 28='NET-SET-PLAYER-FATIGUE'; 29='NET-DRAW-BALL-DISTANCE-DECAL'; 30='NET-BATVIEW-MESSAGE'; 34='NET-CHECK-TEAM-SELECTION'; 35='NET-TEAM-INFO'; 38='NET-YELL-THUMB'; 39='NET-smth-pause-flag'; 42='NET-maybe-abort-game'; 53='NET-maybe-skip-picking-team'; 54='NET-smth-powerup'}
$CHECK = @('GAME','BATTER','PITCH','HIT','PLAYEND','HALF')
$PLAIN = @{GAME='game start'; BATTER='new batter'; PITCH='pitch'; HIT='ball in play'; PLAYEND='end of a play'; HALF='new half-inning'}
$FIELDS = @(@('half', 'half-inning'), @('outs', 'outs'), @('count', 'balls-strikes'), @('runs', 'score (away-home)'), @('homebat', 'home team batting'), @('order', 'batting-order spot'), @('batter', 'batter'), @('bases', 'runners on 1st/2nd/3rd'), @('teams', 'teams'), @('length', 'game length'), @('pitcher', 'pitcher'), @('fatigue', 'pitcher fatigue'), @('pitch', 'pitch type'), @('at', 'pitch aim'), @('slot', 'batting slot'), @('field', 'field slot'), @('fields', 'number of fields installed'), @('same', 'same batter again'), @('hit', 'ball was hit'), @('walk', 'walk'), @('swing', 'swing type'), @('vel', 'ball speed x/y/z'), @('pos', 'ball position x/y/z'))
$KEYS = @{}; foreach ($f in $FIELDS) { $KEYS[$f[0]] = $true }

function Kid($n) {
    $n = [int]$n
    if (-not $n) { return '-' }
    if ($KIDS.ContainsKey($n)) { return $KIDS[$n] }
    return "$n"
}
function NetName($m) { if ($NET.ContainsKey([int]$m)) { return $NET[[int]$m] } return "$m" }

function Parse-Log([string]$path) {
    $raw = [System.IO.File]::ReadAllBytes($path)
    $text = [System.Text.Encoding]::GetEncoding(28591).GetString($raw).Replace([string][char]0, '')
    $ev = New-Object System.Collections.Generic.List[object]
    foreach ($l in ($text -split "`r?`n")) {
        $line = $l.Trim()
        if ($line -notmatch '^#(\d+) (\w+) (.*)$') { continue }
        $seq = [long]$Matches[1]; $kind = $Matches[2]; $rest = $Matches[3]
        $e = @{ seq = $seq; kind = $kind; line = $line }
        if ($kind -eq 'SEND' -or $kind -eq 'RECV') {
            if ($rest -match '^msg (\d+) args (-?\d+) (-?\d+) (-?\d+) (-?\d+)') {
                $e.msg = [int]$Matches[1]
                $e.args = "$($Matches[2]) $($Matches[3]) $($Matches[4]) $($Matches[5])"
            }
            $ev.Add($e); continue
        }
        if ($CHECK -notcontains $kind) { continue }
        $i = $rest.IndexOf('||')
        if ($i -ge 0) { $state = $rest.Substring(0, $i); $ctx = $rest.Substring($i + 2).Trim() } else { $state = $rest; $ctx = '' }
        $toks = @(($state.Replace('|', ' ') -split '\s+') | Where-Object { $_ })
        $f = [ordered]@{}; $j = 0
        while ($j -lt $toks.Count) {
            if ($KEYS.ContainsKey($toks[$j])) {
                $k = $toks[$j]; $j2 = $j + 1; $vals = @()
                while ($j2 -lt $toks.Count -and -not $KEYS.ContainsKey($toks[$j2])) { $vals += $toks[$j2]; $j2++ }
                $f[$k] = ($vals -join ' '); $j = $j2
            } else { $j++ }
        }
        $e.f = $f; $e.ctx = $ctx
        $ev.Add($e)
    }
    return ,@($ev | Sort-Object { $_.seq })
}

function Same-Fields($a, $b) {
    if ($a.Count -ne $b.Count) { return $false }
    foreach ($k in $a.Keys) { if (-not $b.Contains($k) -or $a[$k] -ne $b[$k]) { return $false } }
    return $true
}

function Show($e) {
    if (-not $e.ContainsKey('f')) {
        if ($e.ContainsKey('msg')) {
            $verb = 'got '; if ($e.kind -eq 'SEND') { $verb = 'sent' }
            return "$verb $(NetName $e.msg) $($e.args)"
        }
        return $e.line
    }
    $f = $e.f
    $s = "$($PLAIN[$e.kind]): half $($f['half']) outs $($f['outs']) count $($f['count']) score $($f['runs'])"
    if ($f.Contains('batter')) { $s += ", batter $(Kid $f['batter'])" }
    if ($f.Contains('bases')) { $s += ', on base ' + ((($f['bases'] -split '\s+') | Where-Object { $_ } | ForEach-Object { Kid $_ }) -join '/') }
    if ($f.Contains('pitcher') -and $f['pitcher'] -ne '0') { $s += ", pitcher $(Kid $f['pitcher']) (fatigue $($f['fatigue']))" }
    if ($e.kind -eq 'HIT') { $s += ", ball speed $($f['vel'])" }
    return $s
}

function Describe($k, $v) {
    if ($k -eq 'batter' -or $k -eq 'pitcher') { return (Kid $v) }
    if ($k -eq 'bases') { return ((($v -split '\s+') | Where-Object { $_ } | ForEach-Object { Kid $_ }) -join '/') }
    return $v
}

function Compare-Logs([string]$aPath, [string]$bPath) {
    $A = Parse-Log $aPath; $B = Parse-Log $bPath
    $na = Split-Path -Leaf $aPath; $nb = Split-Path -Leaf $bPath
    $out = New-Object System.Collections.Generic.List[string]
    $out.Add("Desync report`n  Log A: $na  ($($A.Count) lines)`n  Log B: $nb  ($($B.Count) lines)`n")
    $ca = @($A | Where-Object { $_.ContainsKey('f') }); $cb = @($B | Where-Object { $_.ContainsKey('f') })
    if ($ca.Count -eq 0 -or $cb.Count -eq 0) {
        $out.Add('One of the logs has no game checkpoints in it (was it from an online game in the _Fields copy?).')
        return $out
    }
    $n = [Math]::Min($ca.Count, $cb.Count); $bad = $null
    for ($i = 0; $i -lt $n; $i++) {
        if ($ca[$i].kind -ne $cb[$i].kind -or -not (Same-Fields $ca[$i].f $cb[$i].f)) { $bad = $i; break }
    }
    function Context($events, $upto) {
        $idx = 0
        for ($k = 0; $k -lt $events.Count; $k++) { if ([object]::ReferenceEquals($events[$k], $upto)) { $idx = $k; break } }
        return @($events[([Math]::Max(0, $idx - 12))..$idx])
    }
    function Tail($events) { return @($events | Select-Object -Last 15) }
    if ($null -eq $bad -and $ca.Count -eq $cb.Count) {
        $out.Add("IN SYNC: all $n checkpoints match.")
        $out.Add("  Both logs end at: $(Show $ca[-1])")
        $out.Add('  If the game crashed anyway, the crash came after this point; the network messages at the end of each log are below.')
        $tailA = Tail $A; $tailB = Tail $B
    } elseif ($null -eq $bad) {
        if ($ca.Count -lt $cb.Count) { $short = $ca; $long = $cb; $sname = 'A'; $lname = 'B' } else { $short = $cb; $long = $ca; $sname = 'B'; $lname = 'A' }
        $out.Add("IN SYNC until log $sname STOPS: the first $n checkpoints match, then log $sname has nothing more.")
        $out.Add("  Log $sname stops after: $(Show $short[-1])")
        $out.Add("  Log $lname carries on with: $(Show $long[$n])")
        $out.Add("  That usually means computer $sname crashed, froze, or was quit at that point.")
        $tailA = Tail $A; $tailB = Tail $B
    } else {
        $ea = $ca[$bad]; $eb = $cb[$bad]
        $out.Add("DESYNC at checkpoint $($bad + 1) (the $bad before it match).")
        if ($bad -gt 0) { $out.Add("  Last checkpoint that matched: $(Show $ca[$bad - 1])") }
        if ($ea.kind -ne $eb.kind) {
            $out.Add('  The two computers were at different points in the game:')
            $out.Add("    A: $(Show $ea)"); $out.Add("    B: $(Show $eb)")
        } else {
            $out.Add("  Both were at: $($PLAIN[$ea.kind])")
            $out.Add('  What differs:')
            foreach ($fl in $FIELDS) {
                $k = $fl[0]; $label = $fl[1]
                $va = $ea.f[$k]; $vb = $eb.f[$k]
                if ($va -ne $vb) {
                    $da = '-'; if ($va) { $da = Describe $k $va }
                    $db = '-'; if ($vb) { $db = Describe $k $vb }
                    $out.Add(('    {0,-24} A: {1,-30} B: {2}' -f $label, $da, $db))
                }
            }
            $out.Add("  A: $(Show $ea)"); $out.Add("  B: $(Show $eb)")
        }
        $tailA = Context $A $ea; $tailB = Context $B $eb
    }
    # messages one side sent that the other never got, from the last matching checkpoint on
    $out.Add('')
    if ($null -ne $bad) { $start = $bad - 1 } else { $start = $n - 1 }
    $sa = 0; $sb = 0
    if ($start -ge 0) { $sa = $ca[$start].seq; $sb = $cb[$start].seq }
    foreach ($side in @(@('A', $A, $B, $sa, $sb), @('B', $B, $A, $sb, $sa))) {
        $name = $side[0]; $S = $side[1]; $R = $side[2]; $ss = $side[3]; $rs = $side[4]
        $sent = @($S | Where-Object { $_.kind -eq 'SEND' -and $_.seq -gt $ss -and $_.ContainsKey('msg') } | ForEach-Object { "$($_.msg)|$($_.args)" })
        $got = New-Object System.Collections.Generic.List[string]
        foreach ($e in $R) { if ($e.kind -eq 'RECV' -and $e.seq -gt $rs -and $e.ContainsKey('msg')) { $got.Add("$($e.msg)|$($e.args)") } }
        $missing = @()
        foreach ($m in $sent) { if (-not $got.Remove($m)) { $missing += $m } }
        $other = 'A'; if ($name -eq 'A') { $other = 'B' }
        if ($missing.Count -gt 0) {
            $out.Add("Messages $name sent after that point that $other never got ($($missing.Count)):")
            foreach ($m in ($missing | Select-Object -First 20)) { $p = $m.Split('|'); $out.Add("    $(NetName $p[0]) $($p[1])") }
        } else {
            $out.Add("Every message $name sent after that point reached $other.")
        }
    }
    foreach ($pair in @(@('A', $tailA), @('B', $tailB))) {
        $out.Add("`nLog $($pair[0]), the lines leading up to it:")
        foreach ($e in $pair[1]) { $out.Add(('    #{0,-6} {1}' -f $e.seq, (Show $e))) }
    }
    return $out
}

$files = @($args | Where-Object { "$_".Trim() })
if ($files.Count -ne 2) {
    Write-Host 'Drag exactly two desync log files onto compare_logs.bat (one from each player).'
    exit 1
}
$report = ((Compare-Logs $files[0] $files[1]) -join "`n") + "`n"
$HERE = Split-Path -Parent $MyInvocation.MyCommand.Path
$outPath = Join-Path $HERE 'desync_report.txt'
[System.IO.File]::WriteAllText($outPath, $report, (New-Object System.Text.UTF8Encoding($false)))
Write-Host $report
try { Invoke-Item -LiteralPath $outPath } catch { }
