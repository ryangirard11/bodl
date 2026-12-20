# Collects the debug logs the Fields copy writes (ScummVM keeps them compressed in its save folder) and saves
# them as plain text next to this file:
#   desync log - session N.txt    the latest session's desync log (send this one for desync/crash checks)
#   stats - session N game G.txt  each finished game's stats for both teams, ready to paste into the league sheet
#   outs_log.txt                  the outs log
#   online save - NAME.txt        a Prince Rupert game against NAME that didn't finish (the online save)
# Run show_logs.bat. Pass a folder to search there too, or a session number with -s N.
# Needs only Windows PowerShell (built into Windows); same results as show_logs.py.
$ErrorActionPreference = 'Stop'
$HERE = Split-Path -Parent $MyInvocation.MyCommand.Path
$GAME = Split-Path -Parent $HERE
$want = $null
$extra = @()
for ($i = 0; $i -lt $args.Count; $i++) {
    if ($args[$i] -eq '-s' -and $i + 1 -lt $args.Count) { $want = [int]$args[$i + 1]; $i++ }
    elseif ("$($args[$i])".Trim()) { $extra += "$($args[$i])" }
}
$bodls = @(Join-Path (Split-Path -Parent $GAME) 'BODL') + @(Get-ChildItem -Directory -Path (Split-Path -Parent $GAME) -Filter 'BODLS*' -ErrorAction SilentlyContinue | Sort-Object Name -Descending | ForEach-Object { $_.FullName })
$places = $extra + $bodls + @(
    ($GAME + '_Fields'), ($GAME + '_Bugfix'), $GAME, $HERE,
    (Join-Path $env:APPDATA 'ScummVM\Saved games'),
    (Join-Path $env:APPDATA 'ScummVM\Saves'),
    (Join-Path $env:USERPROFILE 'Documents\ScummVM Savegames'),
    (Join-Path $env:USERPROFILE 'Saved Games\ScummVM')
)

function Find-Logs([string]$pattern) {
    $found = @()
    foreach ($d in $places) {
        if ($d -and (Test-Path -LiteralPath $d -PathType Container)) {
            $found += @(Get-ChildItem -LiteralPath $d -Filter $pattern -File -ErrorAction SilentlyContinue)
            foreach ($sub in @(Get-ChildItem -LiteralPath $d -Directory -ErrorAction SilentlyContinue)) {
                $found += @(Get-ChildItem -LiteralPath $sub.FullName -Filter $pattern -File -ErrorAction SilentlyContinue)
            }
        }
    }
    if ($found.Count -eq 0) {
        # last resort: search the user folder, then the game's drive
        foreach ($root in @($env:USERPROFILE, ([System.IO.Path]::GetPathRoot($GAME)))) {
            if (-not $root) { continue }
            $found += @(Get-ChildItem -LiteralPath $root -Filter $pattern -File -Recurse -ErrorAction SilentlyContinue |
                Where-Object { $_.FullName -notmatch '\\(Windows|Program Files|Program Files \(x86\)|node_modules|\$[^\\]*)\\' })
            if ($found.Count -gt 0) { break }
        }
    }
    return ,$found
}

function Read-LogText([string]$path) {
    $raw = [System.IO.File]::ReadAllBytes($path)
    if ($raw.Length -ge 2 -and $raw[0] -eq 0x1f -and $raw[1] -eq 0x8b) {
        $in = New-Object System.IO.MemoryStream(,$raw)
        $gz = New-Object System.IO.Compression.GZipStream($in, [System.IO.Compression.CompressionMode]::Decompress)
        $out = New-Object System.IO.MemoryStream
        $gz.CopyTo($out); $gz.Close()
        $raw = $out.ToArray()
    }
    $text = [System.Text.Encoding]::GetEncoding(28591).GetString($raw)
    return $text.Replace([string][char]0, '')
}

function Save-Text([string]$path, [string]$text, [bool]$crlf) {
    if ($crlf) { $text = ($text -replace "`r`n", "`n") -replace "`n", "`r`n" }
    [System.IO.File]::WriteAllText($path, $text, (New-Object System.Text.UTF8Encoding($false)))
}

function Pick-Session($bySession) {
    if ($null -ne $want) { return $want }
    $best = $null; $bestTime = [datetime]::MinValue
    foreach ($k in $bySession.Keys) {
        $t = ($bySession[$k] | ForEach-Object { $_.LastWriteTime } | Measure-Object -Maximum).Maximum
        if ($t -gt $bestTime) { $bestTime = $t; $best = $k }
    }
    return $best
}

$made = @()

# ---- desync log
$logs = Find-Logs '*desync_s*_g*_h*.log'
if ($logs.Count -gt 0) {
    $by = @{}
    foreach ($p in $logs) {
        if ($p.Name -match 'desync_s(\d+)_g(\d+)_h(-?\d+)\.log$') {
            $s = [int]$Matches[1]
            if (-not $by.ContainsKey($s)) { $by[$s] = @() }
            $by[$s] += $p
        }
    }
    $s = Pick-Session $by
    if (-not $by.ContainsKey($s)) {
        Write-Host ("No desync log for session $s. Sessions found: " + (($by.Keys | Sort-Object) -join ', '))
        exit 1
    }
    $lines = New-Object System.Collections.Generic.List[string]
    foreach ($p in $by[$s]) {
        foreach ($l in ((Read-LogText $p.FullName) -split "`r?`n")) {
            $t = $l.Trim()
            if ($t.StartsWith('#')) { $lines.Add($t) }
        }
    }
    $sorted = $lines | Sort-Object { [long](($_.Substring(1) -split '\s+')[0]) }
    $out = Join-Path $HERE "desync log - session $s.txt"
    Save-Text $out ((($sorted) -join "`n") + "`n") $true
    Write-Host "Desync log: session $s ($($lines.Count) lines) -> $out"
    $others = ($by.Keys | Where-Object { $_ -ne $s } | Sort-Object) -join ', '
    Write-Host "  (other sessions on this computer: [$others]; pick one with: show_logs.bat -s N)"
    $made += $out
} else {
    Write-Host 'No desync log found yet (play a game in the _Fields copy first).'
}

# ---- stats
$TEAMS = @{101='Bombers';102='Fishes';103='Hornets';104='Melonheads';105='Monsters';106='Wombats';
    122='Angels';123='Diamondbacks';124='Braves';125='Edgar Allan Crows';126='Red Sox';127='Cubs';
    128='Bean Pushers';129='Reds';130='Indians';131='Rockies';132='Pet Rocks';133='Marlins';
    134='Astros';135='Royals';136='Dodgers';137='Beers';138='Twins';139='Rally Rompers';140='Yankees';
    141='Mets';142='Athletics';143='Phillies';144='Pirates';145='Padres';146='Major Monopolies';
    147='Mariners';148='Cardinals';149='Typhlosion';150='Rangers';151='Blue Jays'}
$BAT = @('G','AB','H','1B','2B','3B','HR','RBI','R','BB','SO','SB','E')
$PIT = @('BF','HA','RA','K','BBA','PT','B','S')

function Stats-Report([string]$path) {
    $rows = @(((Read-LogText $path) -split "`r?`n") | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    $head = $rows[0].Split(',')
    $cols = $head[0..([Math]::Min(25, $head.Count - 1))]
    $scoreH = $head | Where-Object { $_.StartsWith('score') } | Select-Object -First 1
    if (-not $scoreH) { $scoreH = 'score ?' }
    $score = ($scoreH -split '\s+')[1]
    $teamsH = $head | Where-Object { $_.StartsWith('teams') } | Select-Object -First 1
    if (-not $teamsH) { $teamsH = 'teams 0 0' }
    $teamIds = @(($teamsH -split '\s+') | Select-Object -Skip 1)
    $kids = @()
    foreach ($r in ($rows | Select-Object -Skip 1)) {
        $v = $r.Split(','); $k = @{}
        for ($i = 0; $i -lt $cols.Count -and $i -lt $v.Count; $i++) { $k[$cols[$i]] = $v[$i] }
        $kids += $k
    }
    $o = New-Object System.Collections.Generic.List[string]
    $o.Add("Final score (away-home): $score"); $o.Add('')
    $o.Add('Paste-ready: tab-separated, same column order as the league sheet (select the block, copy, paste into')
    $o.Add("the first stat cell of the player's row). IP is outs recorded while pitching / 3."); $o.Add('')
    foreach ($pair in @(@('0','AWAY'), @('1','HOME'))) {
        $side = $pair[0]; $label = $pair[1]
        $noun = 0
        if ($teamIds.Count -eq 2) { $noun = [int]$teamIds[[int]$side] }
        $tname = $TEAMS[$noun]; if (-not $tname) { $tname = "team $noun" }
        $team = @($kids | Where-Object { $_['side'] -eq $side })
        $o.Add("===== ${label}: $tname =====")
        $o.Add('BATTING')
        $o.Add((@('Player Name') + $BAT) -join "`t")
        foreach ($k in $team) { $o.Add((@($k['name']) + ($BAT | ForEach-Object { $k[$_] })) -join "`t") }
        $o.Add('')
        $o.Add('PITCHING (kids who pitched)')
        $o.Add((@('Player Name','BF','HA','RA','K','BB','PT','B','S','IP')) -join "`t")
        foreach ($k in $team) {
            if ([int]$k['BF'] -or [int]$k['PT']) {
                $ip = ([Math]::Round([int]$k['OUTS'] / 3.0, 2)).ToString('0.00', [System.Globalization.CultureInfo]::InvariantCulture)
                $o.Add((@($k['name']) + ($PIT | ForEach-Object { $k[$_] }) + @($ip)) -join "`t")
            }
        }
        $o.Add('')
    }
    $o.Add('Raw (CSV):')
    foreach ($r in $rows) { $o.Add($r) }
    return (($o -join "`n") + "`n")
}

$stats = Find-Logs '*stats_s*_g*.txt'
if ($stats.Count -gt 0) {
    $by = @{}
    foreach ($p in $stats) {
        if ($p.Name -match 'stats_s(\d+)_g(\d+)\.txt$') {
            $s = [int]$Matches[1]
            if (-not $by.ContainsKey($s)) { $by[$s] = @() }
            $by[$s] += $p
        }
    }
    $s = Pick-Session $by
    if ($by.ContainsKey($s)) {
        $games = $by[$s] | Sort-Object { if ($_.Name -match 'stats_s\d+_g(\d+)\.txt$') { [int]$Matches[1] } else { 0 } }
        foreach ($p in $games) {
            $null = $p.Name -match 'stats_s\d+_g(\d+)\.txt$'; $g = [int]$Matches[1]
            $out = Join-Path $HERE "stats - session $s game $g.txt"
            Save-Text $out (Stats-Report $p.FullName) $true
            Write-Host "Stats: session $s game $g -> $out"
            $made += $out
        }
    }
} else {
    Write-Host 'No stats yet (they are written when a game ends in the _Fields copy).'
}

# ---- outs log
$outs = Find-Logs '*outs.log'
if ($outs.Count -gt 0) {
    $latest = $outs | Sort-Object LastWriteTime | Select-Object -Last 1
    $out = Join-Path $HERE 'outs_log.txt'
    Save-Text $out (Read-LogText $latest.FullName) $false
    Write-Host "Outs log -> $out"
    $made += $out
}
# ---- online saves (Prince Rupert): one per opponent, written at every at-bat, deleted when the game finishes
$saves = Find-Logs '*online_*.sav'
foreach ($p in @($saves | Sort-Object FullName -Unique)) {
    $name = $p.Name -replace '^.*online_', '' -replace '\.sav$', ''
    $out = Join-Path $HERE "online save - $name.txt"
    Save-Text $out (Read-LogText $p.FullName) $false
    Write-Host "Online save (vs $name, $($p.LastWriteTime)) -> $out"
}
foreach ($p in $made) { try { Invoke-Item -LiteralPath $p } catch { } }
