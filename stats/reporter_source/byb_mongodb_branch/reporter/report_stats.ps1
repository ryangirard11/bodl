# BYB-SaveState stats reporter: sends finished online games to the league's MongoDB database.
#
# When you click REPORT STATS on the final score screen, the game saves a report file in ScummVM's save folder
# (the game can't go on the internet itself). This turns each new report and its stats file into one "Game" record
# and sends it to the league's web link, which saves it in MongoDB.
#
#   "Start stats reporter.bat"   keep running and send reports as they appear (leave it open while you play)
#   "Send stats now.bat"         send what's waiting, then stop
#   report_stats.ps1 -Test       show the Game record the newest report would send, without sending
#   report_stats.ps1 -Play       what the "Play BYB-SaveState" shortcut runs: starts ScummVM on this copy, sends
#                                reports while you play, sends anything left when you quit, then closes
#   report_stats.ps1 -MakeShortcut   puts the "Play BYB-SaveState" shortcut on the desktop (the patcher does this)
#
# Settings are in report_settings.txt next to this file (url= the league's web link, key= the league key).
# Needs only Windows PowerShell (built into Windows); does the same as report_stats.py.
param([switch]$Once, [switch]$Test, [switch]$Play, [switch]$MakeShortcut)
$ErrorActionPreference = 'Stop'
$HELPER = 'byb-ps-1'
$HERE = Split-Path -Parent $MyInvocation.MyCommand.Path
$GAME = Split-Path -Parent $HERE
$SENT = Join-Path $HERE 'sent_reports.txt'
try { [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12 } catch {}

$TEAM_NAMES = @{101='Bombers'; 102='Fishes'; 103='Hornets'; 104='Melonheads'; 105='Monsters'; 106='Wombats';
    122='Angels'; 123='Diamondbacks'; 124='Braves'; 125='Orioles'; 126='Red Sox'; 127='Cubs';
    128='White Sox'; 129='Reds'; 130='Indians'; 131='Rockies'; 132='Tigers'; 133='Marlins';
    134='Astros'; 135='Royals'; 136='Dodgers'; 137='Brewers'; 138='Twins'; 139='Expos'; 140='Yankees';
    141='Mets'; 142='Athletics'; 143='Phillies'; 144='Pirates'; 145='Padres'; 146='Giants';
    147='Mariners'; 148='Cardinals'; 149='Devil Rays'; 150='Rangers'; 151='Blue Jays'}
$FIELDS = @('Dirt Yards', 'Playground Commons', 'Cement Gardens', 'Eckman Acres', 'Big City Stadium', 'Super Colossal Dome',
    'Steele Stadium', 'Tin Can Alley', 'Parks Dept. Field #2', 'Sandy Flats')
# columns at the end of each stats row (the game writes them in this order)
$STATS = @('G','AB','H','1B','2B','3B','HR','RBI','R','BB','SO','SB','E','BF','HA','RA','K','BBA','PT','B','S','OUTS','POS')
$BATTING = @('G','AB','H','1B','2B','3B','HR','RBI','R','BB','SO','SB','E')
$PITCHING = [ordered]@{ BF='BF'; HA='H'; RA='R'; K='K'; BBA='BB'; PT='Pitches'; B='Balls'; S='Strikes'; OUTS='Outs' }
$POSITIONS = @('LF','CF','RF','3B','2B','1B','SS','C','P')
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

# the report and its stats file -> @{ game = the Game record; by = this coach's name } (throws if they can't be read;
# an offline game throws 'PRACTICE: ...')
function Build-Game($file) {
    $rep = @{}
    foreach ($line in (Read-GameText $file.FullName) -split "`r?`n") {
        $i = $line.IndexOf('=')
        if ($i -gt 0) { $rep[$line.Substring(0, $i).Trim()] = $line.Substring($i + 1).Trim() }
    }
    if ($rep['bodls_report'] -ne '1' -or $rep['end'] -ne '1') { throw 'report file is incomplete' }
    if (-not $rep['online'] -or $rep['online'] -eq '0') { throw 'PRACTICE: not an online game, so not sent' }
    $name = $file.Name
    $i = $name.LastIndexOf('report_')
    $statsPath = Join-Path $file.DirectoryName ($name.Substring(0, $i) + 'stats_' + $name.Substring($i + 7))
    if (-not (Test-Path -LiteralPath $statsPath)) { throw ('its stats file is missing: ' + (Split-Path -Leaf $statsPath)) }
    $rows = @((Read-GameText $statsPath) -split "`r?`n" | ForEach-Object { $_.Trim() } | Where-Object { $_ })
    if ($rows.Count -eq 0 -or -not $rows[0].Contains(',POS,')) { throw 'its stats file is from another version' }
    $kids = @{ away = [ordered]@{}; home = [ordered]@{} }; $canonRows = @()
    for ($r = 1; $r -lt $rows.Count; $r++) {
        $f = $rows[$r].Split(',')
        if ($f.Count -lt 4 + $NS) { continue }
        $tail = @($f[($f.Count - $NS)..($f.Count - 1)])
        $n = @{}; for ($k = 0; $k -lt $NS; $k++) { $n[$STATS[$k]] = [int]$tail[$k] }
        $side = $(if ($f[0] -eq '0') { 'away' } else { 'home' })
        $slot = [int]$f[1]
        $bat = [ordered]@{}; foreach ($k in $BATTING) { $bat[$k] = $n[$k] }
        $pit = [ordered]@{}; foreach ($k in $PITCHING.Keys) { $pit[$PITCHING[$k]] = $n[$k] }
        $pos = ''; if ($n['POS'] -ge 0 -and $n['POS'] -lt 9) { $pos = $POSITIONS[$n['POS']] }
        $kids[$side]['Kid' + $slot] = [ordered]@{ 'Name' = ($f[3..($f.Count - $NS - 1)] -join ','); 'Kid ID' = [int]$f[2];
            'Batting Order' = $slot; 'Position' = $pos; 'Batting' = $bat; 'Pitching' = $pit }
        $canonRows += ((@($f[0..2]) + $tail) -join ',')
    }
    if ($kids.away.Count -eq 0 -or $kids.home.Count -eq 0) { throw 'its stats file has no players' }
    $teams = Ints $rep['teams']; $runs = Ints $rep['runs']
    $hits = Ints $rep['hits']; if ($hits.Count -lt 2) { $hits = @(0, 0) }
    $errs = Ints $rep['errors']; if ($errs.Count -lt 2) { $errs = @(0, 0) }
    if ($teams.Count -ne 2 -or $runs.Count -ne 2) { throw 'report has no teams or score' }
    $line = Ints $rep['line']
    $side = ''; if ($rep['me'] -eq '0') { $side = 'away' } elseif ($rep['me'] -eq '1') { $side = 'home' }
    if (-not $side) { throw "report doesn't say which team was yours" }
    $coach = @{ away = ''; home = '' }
    $coach[$side] = "$($rep['mycoach'])"
    $coach[$(if ($side -eq 'away') { 'home' } else { 'away' })] = "$($rep['oppcoach'])"
    # the same game on both computers gets the same id: only numbers both games share, nothing local like names
    $canon = 'byb1|' + $rep['version'] + '|' + ($teams -join ' ') + '|' + ($runs -join ' ') + '|' + ($canonRows -join '|')
    $gid = Get-Sha1Id $canon
    $fno = 0; if ($rep['field']) { $fno = [int]$rep['field'] }
    $fieldName = "Field $fno"; if ($fno -ge 0 -and $fno -lt $FIELDS.Count) { $fieldName = $FIELDS[$fno] }
    $lines = @{ away = @(); home = @() }
    for ($k = 0; $k -lt $line.Count; $k++) { if ($k % 2 -eq 0) { $lines.away += $line[$k] } else { $lines.home += $line[$k] } }
    $stats = {
        param($s, $k)
        $tn = $TEAM_NAMES[$teams[$s]]; if (-not $tn) { $tn = "Team $($teams[$s])" }
        $o = [ordered]@{}
        foreach ($kk in $kids[$k].Keys) { $o[$kk] = $kids[$k][$kk] }
        $o['team'] = [ordered]@{ 'Name' = $tn; 'Team No' = $teams[$s]; 'Runs' = $runs[$s]; 'Hits' = $hits[$s];
                                 'Errors' = $errs[$s]; 'Line Score' = @($lines[$k]) }
        $o
    }
    $game = [ordered]@{
        'GameID' = $gid
        'Away Coach ID' = $coach.away
        'Home Coach ID' = $coach.home
        'Home Coach Stats' = (& $stats 1 'home')
        'Away Coach Stats' = (& $stats 0 'away')
        'Played' = (Get-Item -LiteralPath $statsPath).LastWriteTime.ToString('yyyy-MM-ddTHH:mm:sszzz')
        'Version' = "$($rep['version'])"
        'Field' = $fieldName
        'Innings' = [Math]::Max($lines.away.Count, $lines.home.Count)
    }
    return @{ game = $game; by = $coach[$side] }
}

function Send-Game([string]$url, [string]$key, $game, [string]$by) {
    $data = [ordered]@{ key = $key; helper = $HELPER; reportedBy = $by; game = $game }
    $body = [System.Text.Encoding]::UTF8.GetBytes((ConvertTo-Json $data -Depth 10 -Compress))
    return Invoke-RestMethod -Uri $url -Method Post -Body $body -ContentType 'application/json; charset=utf-8' -TimeoutSec 60
}

function Tag($f) { return $f.Name + '|' + [int64](($f.LastWriteTimeUtc - [datetime]'1970-01-01').TotalSeconds) }

function Get-SentTags {
    $t = @{}
    if (Test-Path -LiteralPath $SENT) {
        foreach ($l in [System.IO.File]::ReadAllLines($SENT)) { $p = $l.Split('|'); if ($p.Count -ge 3) { $t[$p[0] + '|' + $p[1]] = 1 } }
    }
    return $t
}

function Add-Sent($f, [string]$gid, [string]$result) {
    [System.IO.File]::AppendAllText($SENT, ('{0}|{1}|{2}|{3}' -f (Tag $f), $gid, $result, (Get-Date -Format s)) + "`r`n")
}

function Invoke-Once($cfg, [bool]$quiet) {
    $done = Get-SentTags
    foreach ($f in (Find-Reports)) {
        if ($done.ContainsKey((Tag $f))) { continue }
        try { $b = Build-Game $f }
        catch {
            $m = $_.Exception.Message
            if ($m.StartsWith('PRACTICE: ')) { Add-Sent $f '-' 'practice'; $m = $m.Substring(10) }
            if (-not $quiet) { Write-Host "Skipping $($f.Name): $m" }
            continue
        }
        $g = $b.game
        $a = $g['Away Coach Stats']['team']; $h = $g['Home Coach Stats']['team']
        $what = '{0} {1} at {2} {3}' -f $a['Name'], $a['Runs'], $h['Name'], $h['Runs']
        $now = Get-Date -Format 'HH:mm'
        try { $r = Send-Game $cfg['url'] $cfg['key'] $g $b.by }
        catch { Write-Host "$now Could not send $what (will try again): $($_.Exception.Message)" -ForegroundColor Yellow; continue }
        if (-not $r.ok) { Write-Host "$now The league database refused ${what}: $($r.error)" -ForegroundColor Red; continue }
        $msg = @{ new = 'sent'; confirmed = 'sent (the other coach had sent it too, so it now counts as confirmed)';
                  repeat = 'was already in the database' }[$r.result]
        if (-not $msg) { $msg = $r.result }
        Write-Host "$now $what - $msg (game $($g['GameID']))" -ForegroundColor Green
        Add-Sent $f $g['GameID'] $r.result
    }
}

# keep ScummVM's save folder small: the logs, stats and reports of the last $KEEP games only. A report that hasn't
# reached the league yet (and its stats) is never deleted. Online saves, ScummVM's own saves and settings aren't touched.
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

# ---------- the Play BYB-SaveState shortcut: ScummVM + the reporter together ----------
$PLAYCFG = Join-Path $HERE 'play_settings.txt'

function Get-ShortcutTarget([string]$lnk) {
    try { return (New-Object -ComObject WScript.Shell).CreateShortcut($lnk).TargetPath } catch { return $null }
}

function Find-ScummVM {
    # 1.1: the first time, ALWAYS ask which ScummVM to use (people can have several, old and new).
    # The choice is saved as "picked=" in play_settings.txt; old "scummvm=" lines (auto-found by 1.0)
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
    $msg = "Pick the ScummVM program you play BYB-SaveState with (scummvm.exe). You only need to do this once."
    if ($list) { $msg += "`n`nScummVM copies found on this computer:$list`n`nIf you have more than one, pick the newer one you set up for BYB-SaveState." }
    Add-Type -AssemblyName System.Windows.Forms
    [void][System.Windows.Forms.MessageBox]::Show($msg, 'Play BYB-SaveState - pick ScummVM')
    $dlg = New-Object System.Windows.Forms.OpenFileDialog
    $dlg.Title = 'Pick the scummvm.exe you play BYB-SaveState with'; $dlg.Filter = 'ScummVM (scummvm*.exe)|scummvm*.exe|Programs (*.exe)|*.exe'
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
    # "Play BYB-SaveState1.0" on the desktop: runs this script with -Play in a small minimized window
    $ver = 'BYB-SaveState'
    $vf = Join-Path $GAME 'VERSION.txt'
    if (Test-Path -LiteralPath $vf) { $ver = ([IO.File]::ReadAllLines($vf)[0]).Trim() }
    $label = 'Play ' + $ver
    $desk = [Environment]::GetFolderPath('Desktop')
    foreach ($old in @(Get-ChildItem -LiteralPath $desk -Filter 'Play BYB-SaveState*.lnk' -ErrorAction SilentlyContinue)) { Remove-Item -LiteralPath $old.FullName -Force }
    $ws = New-Object -ComObject WScript.Shell
    foreach ($where in @($desk, $GAME)) {
        $s = $ws.CreateShortcut((Join-Path $where ($label + '.lnk')))
        $s.TargetPath = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
        $s.Arguments = '-NoProfile -ExecutionPolicy Bypass -File "' + (Join-Path $HERE 'report_stats.ps1') + '" -Play'
        $s.WorkingDirectory = $HERE
        $s.WindowStyle = 7
        $ico = Join-Path $HERE 'bodls.ico'
        if (Test-Path -LiteralPath $ico) { $s.IconLocation = $ico }
        $s.Description = 'Starts ' + $ver + ' and sends REPORT STATS games to the league'
        $s.Save()
    }
    Write-Host "Made the '$label' shortcut on your desktop (and in $GAME)." -ForegroundColor Green
}

function Start-Play($cfg) {
    $host.UI.RawUI.WindowTitle = 'BYB-SaveState stats reporter (closes when you quit the game)'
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
        [void][System.Windows.Forms.MessageBox]::Show("ScummVM doesn't have this folder as a game yet:`n`n$GAME`n`nIn ScummVM click Add Game, pick that folder and keep 'Enable online competitive mods' on. After that, this shortcut starts the game directly.", 'Play BYB-SaveState')
        $proc = Start-Process -FilePath $exe -PassThru
    }
    $sends = "$($cfg['url'])".StartsWith('https://')
    if ($sends) { Write-Host 'Stats reporter is on: click REPORT STATS after an online game and it goes to the league.' }
    else { Write-Host 'No league link in report_settings.txt yet, so stats are not sent.' -ForegroundColor Yellow }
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
    try { ConvertTo-Json (Build-Game $reps[-1]).game -Depth 10 } catch { Write-Host "The newest report can't be sent: $($_.Exception.Message)"; exit 1 }
    exit 0
}
if (-not ("$($cfg['url'])".StartsWith('https://'))) {
    Write-Host "Put the league's web link in report_settings.txt (url=https://...) first." -ForegroundColor Red
    exit 1
}
if ($Once) { Invoke-Once $cfg $false; try { Clear-OldGameFiles } catch {}; exit 0 }
$host.UI.RawUI.WindowTitle = 'BYB-SaveState stats reporter'
Write-Host 'BYB-SaveState stats reporter is running. Click REPORT STATS after a game and it sends it. Close this window to stop.'
while ($true) {
    try { Invoke-Once $cfg $true } catch { Write-Host "Problem: $($_.Exception.Message)" -ForegroundColor Yellow }
    Start-Sleep -Seconds 5
}
