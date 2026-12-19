# BODLS stats reporter: sends games to the league's Google Sheet.
#
# When you click REPORT STATS on the final score screen, the game saves a report file in ScummVM's save folder
# (the game can't go on the internet itself). This sends each new report, with that game's stats, to the sheet.
#
#   "Start stats reporter.bat"   keep running and send reports as they appear (leave it open while you play)
#   "Send stats now.bat"         send what's waiting, then stop
#   report_stats.ps1 -Test       show what the newest report would send, without sending
#   report_stats.ps1 -Play       what the "Play BODLS" shortcut runs: starts ScummVM on this copy, sends reports
#                                while you play, sends anything left when you quit, then closes
#   report_stats.ps1 -MakeShortcut   puts the "Play BODLS" shortcut on the desktop (the patcher does this)
#
# Settings are in report_settings.txt next to this file (url= the sheet's web app link, key= the league key).
# Needs only Windows PowerShell (built into Windows); does the same as report_stats.py.
param([switch]$Once, [switch]$Test, [switch]$Play, [switch]$MakeShortcut)
$ErrorActionPreference = 'Stop'
$HELPER = 'ps-1'
$HERE = Split-Path -Parent $MyInvocation.MyCommand.Path
$GAME = Split-Path -Parent $HERE
$SENT = Join-Path $HERE 'sent_reports.txt'
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch {}

$TEAM_NAMES = @{101='Bombers'; 102='Fishes'; 103='Hornets'; 104='Melonheads'; 105='Monsters'; 106='Wombats';
    122='Angels'; 123='Flippy Floppy Penguins'; 124='Braves'; 125='Edgar Allan Crows'; 126='Red Sox'; 127='Cubs';
    128='Bean Pushers'; 129='Reds'; 130='Goofy Goobers'; 131='Magic Bats'; 132='Guangdong Tigers'; 133='Dreidel Ducks';
    134='Astros'; 135='Royals'; 136='Dodgers'; 137='Beers'; 138='Moldy Trees'; 139='Rally Rompers'; 140='Frickbear Funtimes';
    141='Mets'; 142='The Feud'; 143='Phillies'; 144='Average Joe''s'; 145='Lucky Duckies'; 146='Major Monopolies';
    147='Delvecchio Dingers'; 148='Cardinals'; 149='Typhlosion'; 150='Rainbow River Otters'; 151='Blue Jays'}
$STATS = @('G','AB','H','1B','2B','3B','HR','RBI','R','BB','SO','SB','E','BF','HA','RA','K','BBA','PT','B','S','OUTS')
$NS = $STATS.Count
$places = @(
    (Join-Path $env:APPDATA 'ScummVM\Saved games'),
    (Join-Path $env:APPDATA 'ScummVM\Saves'),
    (Join-Path $env:USERPROFILE 'Documents\ScummVM Savegames'),
    (Join-Path $env:USERPROFILE 'Saved Games\ScummVM')
)

function Read-GameText([string]$path) {
    $raw = [System.IO.File]::ReadAllBytes($path)
    if ($raw.Length -ge 2 -and $raw[0] -eq 0x1f -and $raw[1] -eq 0x8b) {
        $in = New-Object System.IO.MemoryStream(,$raw)
        $gz = New-Object System.IO.Compression.GZipStream($in, [System.IO.Compression.CompressionMode]::Decompress)
        $out = New-Object System.IO.MemoryStream
        $gz.CopyTo($out); $gz.Close()
        $raw = $out.ToArray()
    }
    return [System.Text.Encoding]::GetEncoding(28591).GetString($raw).Replace([string][char]0, '')
}

function Get-Settings {
    $s = @{}
    $p = Join-Path $HERE 'report_settings.txt'
    if (Test-Path -LiteralPath $p) {
        foreach ($line in [System.IO.File]::ReadAllLines($p)) {
            $t = $line.Trim()
            if ($t -and -not $t.StartsWith('#') -and $t.Contains('=')) {
                $i = $t.IndexOf('='); $s[$t.Substring(0, $i).Trim().ToLower()] = $t.Substring($i + 1).Trim()
            }
        }
    }
    if ($s['savefolder']) { $script:places = @($s['savefolder'].Split(';') | Where-Object { $_.Trim() }) + $script:places }
    return $s
}

function Get-FieldNames {
    $names = @{}
    $p = Join-Path $GAME 'fields.txt'
    if (Test-Path -LiteralPath $p) {
        foreach ($line in [System.IO.File]::ReadAllLines($p)) {
            if ($line -match '^\s*(\d+)\s{2,}(.+?)(\s{2,}\(.*\))?\s*$') { $names[[int]$matches[1]] = $matches[2].Trim() }
        }
    }
    return $names
}

function Find-Reports {
    $found = @()
    foreach ($d in $places) {
        if ($d -and (Test-Path -LiteralPath $d -PathType Container)) {
            $found += @(Get-ChildItem -LiteralPath $d -Filter '*report_s*_g*.txt' -File -ErrorAction SilentlyContinue)
            foreach ($sub in @(Get-ChildItem -LiteralPath $d -Directory -ErrorAction SilentlyContinue)) {
                $found += @(Get-ChildItem -LiteralPath $sub.FullName -Filter '*report_s*_g*.txt' -File -ErrorAction SilentlyContinue)
            }
        }
    }
    return ,@($found | Sort-Object FullName -Unique | Sort-Object LastWriteTimeUtc)
}

function Ints([string]$s) {
    if (-not $s) { return ,@() }
    return ,@($s.Split(' ', [System.StringSplitOptions]::RemoveEmptyEntries) | ForEach-Object { [int]$_ })
}

function Get-Sha1Id([string]$s) {
    $sha = [System.Security.Cryptography.SHA1]::Create()
    $h = $sha.ComputeHash([System.Text.Encoding]::GetEncoding(28591).GetBytes($s))
    return (-join ($h | ForEach-Object { $_.ToString('x2') })).Substring(0, 12).ToUpper()
}

# the report and its stats file -> what gets sent (throws if they can't be read)
function Build-Report($file, [string]$key) {
    $rep = @{}
    foreach ($line in (Read-GameText $file.FullName) -split "`r?`n") {
        $i = $line.IndexOf('=')
        if ($i -gt 0) { $rep[$line.Substring(0, $i).Trim()] = $line.Substring($i + 1).Trim() }
    }
    if ($rep['bodls_report'] -ne '1' -or $rep['end'] -ne '1') { throw 'report file is incomplete' }
    $name = $file.Name
    $i = $name.LastIndexOf('report_')
    $statsPath = Join-Path $file.DirectoryName ($name.Substring(0, $i) + 'stats_' + $name.Substring($i + 7))
    if (-not (Test-Path -LiteralPath $statsPath)) { throw ('its stats file is missing: ' + (Split-Path -Leaf $statsPath)) }
    $rows = @((Read-GameText $statsPath) -split "`r?`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    $players = @(); $canonRows = @()
    for ($r = 1; $r -lt $rows.Count; $r++) {
        $f = $rows[$r].Split(',')
        if ($f.Count -lt 4 + $NS) { continue }
        $nums = @($f[($f.Count - $NS)..($f.Count - 1)] | ForEach-Object { [int]$_ })
        $p = [ordered]@{ side = $(if ($f[0] -eq '0') { 'away' } else { 'home' }); slot = [int]$f[1]; kid = [int]$f[2];
                         name = ($f[3..($f.Count - $NS - 1)] -join ',') }
        for ($k = 0; $k -lt $NS; $k++) { $p[$STATS[$k]] = $nums[$k] }
        $players += $p
        $canonRows += ('{0},{1},{2},{3}' -f $f[0], [int]$f[1], [int]$f[2], ($f[($f.Count - $NS)..($f.Count - 1)] -join ','))
    }
    if ($players.Count -eq 0) { throw 'its stats file has no players' }
    $teams = Ints $rep['teams']; $runs = Ints $rep['runs']
    $hits = Ints $rep['hits']; if ($hits.Count -lt 2) { $hits = @(0, 0) }
    $errs = Ints $rep['errors']; if ($errs.Count -lt 2) { $errs = @(0, 0) }
    $line = Ints $rep['line']
    $halves = 0; if ($rep['halves']) { $halves = [int]$rep['halves'] }
    $side = ''; if ($rep['me'] -eq '0') { $side = 'away' } elseif ($rep['me'] -eq '1') { $side = 'home' }
    $online = ($rep['online'] -and $rep['online'] -ne '0')
    $coach = @{ away = ''; home = '' }
    if ($online -and $side) {
        $coach[$side] = "$($rep['mycoach'])"
        $coach[$(if ($side -eq 'away') { 'home' } else { 'away' })] = "$($rep['oppcoach'])"
    }
    # same game on both computers -> same id: the numbers both games share, nothing local like names
    $canon = 'v1|' + $rep['version'] + '|' + ($teams -join ' ') + '|' + ($runs -join ' ') + '|' + ($canonRows -join '|')
    $gid = Get-Sha1Id $canon
    $fn = Get-FieldNames
    $fno = 0; if ($rep['field']) { $fno = [int]$rep['field'] }
    $fieldName = $fn[$fno]; if (-not $fieldName) { $fieldName = "Field $fno" }
    $tm = {
        param($s)
        $no = 0; $tn = '?'
        if ($teams.Count -eq 2) { $no = $teams[$s]; $tn = $TEAM_NAMES[$no]; if (-not $tn) { $tn = "Team $no" } }
        $rr = 0; if ($runs.Count -eq 2) { $rr = $runs[$s] }
        [ordered]@{ team = $tn; teamNo = $no; runs = $rr; hits = $hits[$s]; errors = $errs[$s];
                    coach = $coach[$(if ($s -eq 0) { 'away' } else { 'home' })] }
    }
    $awayLine = @(); $homeLine = @()
    for ($k = 0; $k -lt $line.Count; $k++) { if ($k % 2 -eq 0) { $awayLine += $line[$k] } else { $homeLine += $line[$k] } }
    $myCoach = ''; if ($online) { $myCoach = "$($rep['mycoach'])" }
    return [ordered]@{
        key = $key; schema = 1; helper = $HELPER; gameId = $gid; version = "$($rep['version'])"
        played = (Get-Item -LiteralPath $statsPath).LastWriteTime.ToString('yyyy-MM-ddTHH:mm:sszzz')
        reporter = [ordered]@{ side = $side; coach = $myCoach }
        game = [ordered]@{ field = $fno; fieldName = $fieldName; online = [bool]$online; halves = $halves
                           innings = [Math]::Max($awayLine.Count, $homeLine.Count)
                           line = [ordered]@{ away = $awayLine; home = $homeLine }
                           away = (& $tm 0); home = (& $tm 1) }
        players = $players
    }
}

function Send-Report([string]$url, $data) {
    $body = [System.Text.Encoding]::UTF8.GetBytes((ConvertTo-Json $data -Depth 6 -Compress))
    return Invoke-RestMethod -Uri $url -Method Post -Body $body -ContentType 'text/plain; charset=utf-8' -TimeoutSec 60
}

function Tag($f) { return $f.Name + '|' + [int64](($f.LastWriteTimeUtc - [datetime]'1970-01-01').TotalSeconds) }

function Get-SentTags {
    $t = @{}
    if (Test-Path -LiteralPath $SENT) {
        foreach ($l in [System.IO.File]::ReadAllLines($SENT)) { $p = $l.Split('|'); if ($p.Count -ge 3) { $t[$p[0] + '|' + $p[1]] = 1 } }
    }
    return $t
}

function Invoke-Once($cfg, [bool]$quiet) {
    $done = Get-SentTags
    foreach ($f in (Find-Reports)) {
        if ($done.ContainsKey((Tag $f))) { continue }
        try { $data = Build-Report $f $cfg['key'] }
        catch { if (-not $quiet) { Write-Host "Skipping $($f.Name): $($_.Exception.Message)" }; continue }
        $g = $data.game
        $what = '{0} {1} at {2} {3}' -f $g.away.team, $g.away.runs, $g.home.team, $g.home.runs
        $now = Get-Date -Format 'HH:mm'
        try { $r = Send-Report $cfg['url'] $data }
        catch { Write-Host "$now Could not send $what (will try again): $($_.Exception.Message)" -ForegroundColor Yellow; continue }
        if (-not $r.ok) { Write-Host "$now The sheet refused ${what}: $($r.error)" -ForegroundColor Red; continue }
        $msg = @{ new = 'sent'; confirmed = 'sent (the other coach had sent it too, so it now counts as confirmed)';
                  repeat = 'was already in the sheet'; mismatch = "sent, but the other coach's report of this game has different numbers" }[$r.result]
        if (-not $msg) { $msg = $r.result }
        Write-Host "$now $what - $msg (game $($r.gameId))" -ForegroundColor Green
        [System.IO.File]::AppendAllText($SENT, ('{0}|{1}|{2}|{3}' -f (Tag $f), $data.gameId, $r.result, (Get-Date -Format s)) + "`r`n")
    }
}

# keep ScummVM's save folder small: the logs, stats and reports of the last $KEEP games only. A report that hasn't
# reached the sheet yet (and its stats) is never deleted. Online saves, ScummVM's own saves and settings aren't touched.
$KEEP = 5
function Clear-OldGameFiles {
    $done = Get-SentTags
    foreach ($d in $places) {
        if (-not ($d -and (Test-Path -LiteralPath $d -PathType Container))) { continue }
        $files = @(Get-ChildItem -LiteralPath $d -File -ErrorAction SilentlyContinue |
            Where-Object { $_.Name -match '(desync_s\d+_g\d+_h-?\d+\.log|stats_s\d+_g\d+\.txt|report_s\d+_g\d+\.txt)$' })
        if ($files.Count -eq 0) { continue }
        $games = @{}
        foreach ($f in $files) {
            if ($f.Name -match '_s(\d+)_g(\d+)') {
                $k = "$($matches[1])_$($matches[2])"
                if (-not $games.ContainsKey($k)) { $games[$k] = @() }
                $games[$k] += $f
            }
        }
        $newest = @{}
        foreach ($k in $games.Keys) { $newest[$k] = ($games[$k] | ForEach-Object { $_.LastWriteTimeUtc.Ticks } | Measure-Object -Maximum).Maximum }
        $order = @($games.Keys | Sort-Object { $newest[$_] } -Descending)
        $gone = 0
        for ($i = $KEEP; $i -lt $order.Count; $i++) {
            $g = $games[$order[$i]]
            $unsent = @($g | Where-Object { $_.Name -match 'report_s\d+_g\d+\.txt$' -and -not $done.ContainsKey((Tag $_)) })
            if ($unsent.Count) { continue }
            foreach ($f in $g) { try { Remove-Item -LiteralPath $f.FullName -Force; $gone++ } catch {} }
        }
        if ($gone) { Write-Host "Tidied the save folder: removed $gone old log/stats files (kept the last $KEEP games)." }
    }
    if (Test-Path -LiteralPath $SENT) {
        $lines = [IO.File]::ReadAllLines($SENT)
        if ($lines.Count -gt 300) { [IO.File]::WriteAllLines($SENT, $lines[($lines.Count - 300)..($lines.Count - 1)]) }
    }
    # the outs log and the resume log are added to every game and never start over: past 512 KB keep their last 2000 lines
    foreach ($d in $places) {
        if (-not ($d -and (Test-Path -LiteralPath $d -PathType Container))) { continue }
        foreach ($f in @(Get-ChildItem -LiteralPath $d -File -ErrorAction SilentlyContinue | Where-Object { $_.Name -match '(outs\.log|resume_log\.txt)$' -and $_.Length -gt 512KB })) {
            try {
                $lines = [IO.File]::ReadAllLines($f.FullName)
                if ($lines.Count -gt 2000) { [IO.File]::WriteAllLines($f.FullName, $lines[($lines.Count - 2000)..($lines.Count - 1)]); Write-Host "Trimmed $($f.Name) to its last 2000 lines." }
            } catch {}
        }
    }
}

# ---------- the Play BODLS shortcut: ScummVM + the reporter together ----------
$PLAYCFG = Join-Path $HERE 'play_settings.txt'

function Get-ShortcutTarget([string]$lnk) {
    try { return (New-Object -ComObject WScript.Shell).CreateShortcut($lnk).TargetPath } catch { return $null }
}

function Find-ScummVM {
    # 3.2.4: the first time, ALWAYS ask which ScummVM to use (people can have several, old and new).
    # The choice is saved as "picked=" in play_settings.txt; old "scummvm=" lines (auto-found by 3.2.3 and before)
    # are ignored, so everyone picks once. Delete play_settings.txt to pick again.
    if (Test-Path -LiteralPath $PLAYCFG) {
        foreach ($l in [IO.File]::ReadAllLines($PLAYCFG)) {
            if ($l -match '^picked=(.+)$' -and (Test-Path -LiteralPath $matches[1].Trim())) { return $matches[1].Trim() }
        }
    }
    # look around only to list what's on this computer and open the picker in a sensible folder
    $cands = @()
    foreach ($b in @($env:ProgramFiles, ${env:ProgramFiles(x86)}, (Join-Path $env:LOCALAPPDATA 'Programs'))) {
        if ($b) { $cands += (Join-Path $b 'ScummVM\scummvm.exe') }
    }
    foreach ($d in @([Environment]::GetFolderPath('Desktop'), [Environment]::GetFolderPath('CommonDesktopDirectory'),
                     [Environment]::GetFolderPath('StartMenu'), [Environment]::GetFolderPath('CommonStartMenu'))) {
        if ($d -and (Test-Path -LiteralPath $d)) {
            foreach ($l in @(Get-ChildItem -LiteralPath $d -Filter '*.lnk' -Recurse -ErrorAction SilentlyContinue | Where-Object { $_.Name -match 'scummvm|backyard' })) {
                $t = Get-ShortcutTarget $l.FullName
                if ($t -and $t -match 'scummvm[^\\]*\.exe$') { $cands += $t }
            }
        }
    }
    $found = @($cands | Where-Object { $_ -and (Test-Path -LiteralPath $_) } | Select-Object -Unique)
    $list = ''
    foreach ($f in $found) {
        $v = ''
        try { $v = (Get-Item -LiteralPath $f).VersionInfo.ProductVersion } catch {}
        if (-not $v) { $v = '?' }
        $list += "`n  - $f  (version $v)"
    }
    $msg = "Pick the ScummVM program you play BODL with (scummvm.exe). You only need to do this once."
    if ($list) { $msg += "`n`nScummVM copies found on this computer:$list`n`nIf you have more than one, pick the newer one you set up for BODL." }
    Add-Type -AssemblyName System.Windows.Forms
    [void][System.Windows.Forms.MessageBox]::Show($msg, 'Play BODLS - pick ScummVM')
    $dlg = New-Object System.Windows.Forms.OpenFileDialog
    $dlg.Title = 'Pick the scummvm.exe you play BODL with'; $dlg.Filter = 'ScummVM (scummvm*.exe)|scummvm*.exe|Programs (*.exe)|*.exe'
    if ($found.Count -gt 0) { $dlg.InitialDirectory = Split-Path -Parent $found[0] }
    if ($dlg.ShowDialog() -eq 'OK') { return $dlg.FileName }
    return $null
}

function Find-GameTarget([string]$exe) {
    # the ScummVM game entry whose folder is this copy (that entry has the online settings turned on)
    $want = $GAME.TrimEnd('\').ToLower()
    foreach ($ini in @((Join-Path (Split-Path -Parent $exe) 'scummvm.ini'), (Join-Path $env:APPDATA 'ScummVM\scummvm.ini'))) {
        if (-not (Test-Path -LiteralPath $ini)) { continue }
        $sec = $null
        foreach ($l in [IO.File]::ReadAllLines($ini)) {
            if ($l -match '^\[(.+)\]\s*$') { $sec = $matches[1] }
            elseif ($sec -and $sec -ne 'scummvm' -and $l -match '^path=(.+)$') {
                if ($matches[1].Trim().TrimEnd('\').ToLower() -eq $want) { return $sec }
            }
        }
    }
    return $null
}

function New-PlayShortcut {
    # "Play BODLS x.y.z" on the desktop: runs this script with -Play in a small minimized window
    $ver = 'BODLS'
    $vf = Join-Path $GAME 'VERSION.txt'
    if (Test-Path -LiteralPath $vf) { $ver = ([IO.File]::ReadAllLines($vf)[0]).Trim() }
    $label = 'Play ' + ($ver -replace '^BODLS', 'BODLS ')
    $desk = [Environment]::GetFolderPath('Desktop')
    foreach ($old in @(Get-ChildItem -LiteralPath $desk -Filter 'Play BODLS*.lnk' -ErrorAction SilentlyContinue)) { Remove-Item -LiteralPath $old.FullName -Force }
    $ws = New-Object -ComObject WScript.Shell
    foreach ($where in @($desk, $GAME)) {
        $s = $ws.CreateShortcut((Join-Path $where ($label + '.lnk')))
        $s.TargetPath = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
        $s.Arguments = '-NoProfile -ExecutionPolicy Bypass -File "' + (Join-Path $HERE 'report_stats.ps1') + '" -Play'
        $s.WorkingDirectory = $HERE
        $s.WindowStyle = 7
        $ico = Join-Path $HERE 'bodls.ico'
        if (Test-Path -LiteralPath $ico) { $s.IconLocation = $ico }
        $s.Description = 'Starts ' + $ver + ' and sends REPORT STATS games to the league sheet'
        $s.Save()
    }
    Write-Host "Made the '$label' shortcut on your desktop (and in $GAME)." -ForegroundColor Green
}

function Start-Play($cfg) {
    $host.UI.RawUI.WindowTitle = 'BODLS stats reporter (closes when you quit the game)'
    $exe = Find-ScummVM
    if (-not $exe) { Write-Host 'No ScummVM picked, so nothing to start.' -ForegroundColor Red; Start-Sleep 5; return }
    [IO.File]::WriteAllText($PLAYCFG, "picked=$exe`r`n")
    try { Clear-OldGameFiles } catch {}
    $target = Find-GameTarget $exe
    if ($target) {
        Write-Host "Starting $(Split-Path -Leaf $GAME)..."
        $proc = Start-Process -FilePath $exe -ArgumentList $target -PassThru
    } else {
        Add-Type -AssemblyName System.Windows.Forms
        [void][System.Windows.Forms.MessageBox]::Show("ScummVM doesn't have this folder as a game yet:`n`n$GAME`n`nIn ScummVM click Add Game, pick that folder and keep 'Enable online competitive mods' on. After that, this shortcut starts the game directly.", 'Play BODLS')
        $proc = Start-Process -FilePath $exe -PassThru
    }
    $sends = "$($cfg['url'])".StartsWith('https://')
    if ($sends) { Write-Host 'Stats reporter is on: click REPORT STATS after a game and it goes to the league sheet.' }
    else { Write-Host 'No sheet link in report_settings.txt, so stats are not sent.' -ForegroundColor Yellow }
    while (-not $proc.HasExited) {
        if ($sends) { try { Invoke-Once $cfg $true } catch { Write-Host "Problem: $($_.Exception.Message)" -ForegroundColor Yellow } }
        Start-Sleep -Seconds 5
    }
    if ($sends) {
        Start-Sleep -Seconds 1
        try { Invoke-Once $cfg $true } catch { Write-Host "Problem: $($_.Exception.Message)" -ForegroundColor Yellow; Start-Sleep 10 }
    }
    try { Clear-OldGameFiles } catch {}
    Start-Sleep -Seconds 2
    [Environment]::Exit(0)
}

$cfg = Get-Settings
if ($Play) { Start-Play $cfg; exit 0 }
if ($MakeShortcut) { New-PlayShortcut; exit 0 }
if ($Test) {
    $reps = Find-Reports
    if ($reps.Count -eq 0) { Write-Host 'No reports found yet. Click REPORT STATS after a game first.'; exit 1 }
    ConvertTo-Json (Build-Report $reps[-1] '(hidden)') -Depth 6
    exit 0
}
if (-not ("$($cfg['url'])".StartsWith('https://'))) {
    Write-Host "Put the sheet's web app link in report_settings.txt (url=https://...) first." -ForegroundColor Red
    exit 1
}
if ($Once) { Invoke-Once $cfg $false; try { Clear-OldGameFiles } catch {}; exit 0 }
$host.UI.RawUI.WindowTitle = 'BODLS stats reporter'
Write-Host 'BODLS stats reporter is running. Click REPORT STATS after a game and it sends it. Close this window to stop.'
while ($true) {
    try { Invoke-Once $cfg $true } catch { Write-Host "Problem: $($_.Exception.Message)" -ForegroundColor Yellow }
    Start-Sleep -Seconds 5
}
