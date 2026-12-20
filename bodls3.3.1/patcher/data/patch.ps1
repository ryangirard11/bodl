# BODLS patcher: turns a copy of the plain online Backyard Baseball 2001 into the BODLS build, in a folder called BODL
# next to the game folder (the same name every version, so ScummVM keeps finding it). Nothing in the game folder is changed. Run it with "Patch BODLS.bat".
$ErrorActionPreference = 'Stop'
# exit codes: 0 done, 1 a problem (message shown), 2 PowerShell couldn't build the patcher's code (the .bat then tries Python)
$script:compiled = $false
trap {
    Write-Host ''
    if (-not $script:compiled) { Write-Host ('PowerShell problem: ' + $_) -ForegroundColor Yellow; exit 2 }
    Write-Host ('Something went wrong: ' + $_) -ForegroundColor Red; exit 1
}
$DATA = $PSScriptRoot
$HERE = Split-Path -Parent $DATA
$VERSION = (Get-Content -LiteralPath (Join-Path $DATA 'files\VERSION.txt') -TotalCount 1).Trim()
$FOLDER = 'BODL'   # the copy's folder name, the same for every version (the version shows in the game's watermark)
$PATCHES = [ordered]@{ 'baseball 2001.he0' = 'he0.bbrp'; 'baseball 2001.(a)' = 'a.bbrp'; 'baseball 2001.(b)' = 'b.bbrp'; 'baseball 2001.he4' = 'he4.bbrp'; 'baseball 2001.he9' = 'he9.bbrp' }
# folders in the game folder that are tool kits, not the game: not copied
$SKIP = @('fenway', 'bugfix', 'fields', 'Stadium Builder', '_fields_workspace')

Add-Type -Language CSharp -TypeDefinition @'
using System;
using System.IO;
public static class Bbrp {
    static uint[] table;
    static uint[] Table() {
        if (table == null) {
            table = new uint[256];
            for (uint i = 0; i < 256; i++) {
                uint c = i;
                for (int k = 0; k < 8; k++) c = ((c & 1) != 0) ? (0xEDB88320u ^ (c >> 1)) : (c >> 1);
                table[i] = c;
            }
        }
        return table;
    }
    public static uint Crc(byte[] b) {
        uint[] t = Table(); uint c = 0xFFFFFFFFu;
        for (int i = 0; i < b.Length; i++) c = t[(c ^ b[i]) & 0xFF] ^ (c >> 8);
        return c ^ 0xFFFFFFFFu;
    }
    static uint U32(byte[] p, long at) { return BitConverter.ToUInt32(p, (int)at); }
    // old length, new length, old crc, new crc
    public static uint[] Header(byte[] p) {
        if (p.Length < 22 || p[0] != 'B' || p[1] != 'B' || p[2] != 'R' || p[3] != 'P' || p[4] != '1') throw new Exception("bad patch file");
        return new uint[] { U32(p, 6), U32(p, 10), U32(p, 14), U32(p, 18) };
    }
    public static bool Matches(byte[] old, byte[] p) {
        uint[] h = Header(p);
        return old.LongLength == h[0] && Crc(old) == h[2];
    }
    public static byte[] Apply(byte[] old, byte[] p) {
        uint[] h = Header(p);
        if (old.LongLength != h[0] || Crc(old) != h[2]) throw new Exception("this game file is not the one the patch was made for");
        byte[] o = new byte[h[1]]; long w = 0; long q = 22;
        while (true) {
            byte t = p[q]; q++;
            if (t == 0) break;
            if (t == 1) {
                uint s = U32(p, q), n = U32(p, q + 4); q += 8;
                Buffer.BlockCopy(old, (int)s, o, (int)w, (int)n); w += n;
            } else if (t == 2) {
                uint n = U32(p, q); q += 4;
                Buffer.BlockCopy(p, (int)q, o, (int)w, (int)n); w += n; q += n;
            } else throw new Exception("bad patch file");
        }
        if (w != h[1] || Crc(o) != h[3]) throw new Exception("the patched file failed its check");
        return o;
    }
}
'@
$script:compiled = $true

# can we make (or write into) this folder?
function Can-Write([string]$dir) {
    try {
        if (-not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -ErrorAction Stop | Out-Null }
        $t = Join-Path $dir '.bodls_write_test'
        [IO.File]::WriteAllText($t, 'x'); Remove-Item -LiteralPath $t -Force
        return $true
    } catch { return $false }
}

# copy a folder's contents into $to (made if needed), merging with what is there
function Copy-Folder([string]$from, [string]$to) {
    if (-not (Test-Path -LiteralPath $to)) { New-Item -ItemType Directory -Path $to | Out-Null }
    foreach ($i in Get-ChildItem -LiteralPath $from -Force) {
        if ($i.PSIsContainer) { Copy-Folder $i.FullName (Join-Path $to $i.Name) }
        else { Copy-Item -LiteralPath $i.FullName -Destination (Join-Path $to $i.Name) -Force }
    }
}

# an older BODLS copy next to the new one is updated and renamed, instead of leaving a second, older folder
function Get-Ver([string]$n) {
    if ($n -match '^BODLS(\d+)\.(\d+)\.(\d+)$') { return [int]$matches[1] * 1000000 + [int]$matches[2] * 1000 + [int]$matches[3] }
    return -1
}
function Is-Copy([string]$n) { return ($n -eq $FOLDER) -or ($n -like 'BODLS*') }
# a path after the folder $old was renamed to $new (the patcher may sit inside the copy it renames)
function Moved-Path([string]$p, [string]$old, [string]$new) {
    if ($p -eq $old -or $p.StartsWith($old + '\', [StringComparison]::OrdinalIgnoreCase)) { return $new + $p.Substring($old.Length) }
    return $p
}
function Upgrade([string]$dst, [string]$prefer) {
    if (@(Get-ChildItem -LiteralPath $dst -Force -ErrorAction SilentlyContinue).Count) { return $null }
    $par = Split-Path -Parent $dst
    $olds = @(Get-ChildItem -LiteralPath $par -Directory -ErrorAction SilentlyContinue | Where-Object { (Get-Ver $_.Name) -ge 0 } | Sort-Object { Get-Ver $_.Name } -Descending)
    if (-not $olds.Count) { return $null }
    $old = $olds[0]
    if ($prefer) { $p = @($olds | Where-Object { $_.Name -eq (Split-Path -Leaf $prefer) }); if ($p.Count) { $old = $p[0] } }
    try {
        if (Test-Path -LiteralPath $dst) { Remove-Item -LiteralPath $dst -Force -ErrorAction Stop }
        Rename-Item -LiteralPath $old.FullName -NewName (Split-Path -Leaf $dst) -ErrorAction Stop
        $script:DATA = Moved-Path $script:DATA $old.FullName $dst
        $script:HERE = Moved-Path $script:HERE $old.FullName $dst
        return $old.Name
    } catch {
        if (-not (Test-Path -LiteralPath $dst)) { New-Item -ItemType Directory -Path $dst | Out-Null }
        Write-Host ("Couldn't rename your " + $old.Name + " folder (a window or program may be using it), so $FOLDER is a new folder next to it.") -ForegroundColor Yellow
        Write-Host ("Once $FOLDER works you can delete " + $old.Name + '.') -ForegroundColor Yellow
        return $null
    }
}

function Fail([string]$msg) { Write-Host ''; Write-Host $msg -ForegroundColor Red; exit 1 }

# find the game: the folder this patcher sits in, or one next to it
function Is-Game([string]$dir) {
    $f = Join-Path $dir 'baseball 2001.he0'
    if (-not (Test-Path -LiteralPath $f)) { return $false }
    $p = [IO.File]::ReadAllBytes((Join-Path $DATA 'he0.bbrp'))
    return [Bbrp]::Matches([IO.File]::ReadAllBytes($f), $p)
}
$GAME = $null
$parent = Split-Path -Parent $HERE
$candidates = @($parent, $HERE) + @(Get-ChildItem -LiteralPath $parent -Directory -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
# run from inside a BODLS copy: look where that copy's plain game was (plain_game.txt), and next to the copy
foreach ($c in @($HERE, $parent)) {
    if (-not (Is-Copy (Split-Path -Leaf $c)) -or -not (Test-Path -LiteralPath $c -PathType Container)) { continue }
    $pg = Join-Path $c 'plain_game.txt'
    if (Test-Path -LiteralPath $pg) {
        $l = (Get-Content -LiteralPath $pg -TotalCount 1)
        if ($l -and (Test-Path -LiteralPath $l.Trim() -PathType Container)) { $candidates = @($l.Trim()) + $candidates }
    }
    $up = Split-Path -Parent $c
    $candidates += @($up) + @(Get-ChildItem -LiteralPath $up -Directory -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName })
}
$seen = @()
foreach ($c in $candidates) {
    if ($seen -contains $c) { continue }; $seen += $c
    if (Is-Copy (Split-Path -Leaf $c)) { continue }
    if (Is-Game $c) { $GAME = $c; break }
}
if (-not $GAME) {
    $any = @($candidates | Where-Object { Test-Path -LiteralPath (Join-Path $_ 'baseball 2001.he0') })
    if ($any.Count) {
        Fail ("Found the game in " + ($any -join ', ') + ", but it is not the plain online version this patcher was made for.`nPatch a fresh copy of the plain online game (not a modded copy).")
    }
    Fail "Couldn't find the game. Put this patcher folder inside your Backyard Baseball online folder (next to 'baseball 2001.he0'), or next to that folder, and run it again."
}
# run from inside a BODLS copy (the patcher folder in it, or its files unzipped into it): that copy is the one updated
$INSIDE = $null
foreach ($c in @($HERE, $parent)) {
    if (((Get-Ver (Split-Path -Leaf $c)) -ge 0 -or (Split-Path -Leaf $c) -eq $FOLDER) -and (Test-Path -LiteralPath (Join-Path $c 'baseball 2001.he0'))) { $INSIDE = $c; break }
}
if ($INSIDE) { $DST = Join-Path (Split-Path -Parent $INSIDE) $FOLDER } else { $DST = Join-Path (Split-Path -Parent $GAME) $FOLDER }
$moved = $false
if (-not (Can-Write $DST)) {
    # e.g. the game is in Program Files, where Windows doesn't let programs make folders: use Documents instead
    $DST = Join-Path ([Environment]::GetFolderPath('MyDocuments')) $FOLDER
    $moved = $true
    if (-not (Can-Write $DST)) { Fail "Couldn't make the new copy next to the game or in Documents ($DST)." }
}
Write-Host "Game folder : $GAME"
Write-Host "Build       : $VERSION"
Write-Host "New copy    : $DST"
if ($moved) {
    Write-Host ''
    Write-Host 'Windows does not allow new folders next to the game (it is in a protected folder such as Program Files),' -ForegroundColor Yellow
    Write-Host "so the new copy goes in your Documents folder instead. ScummVM can play it from there." -ForegroundColor Yellow
}
Write-Host ''

# every game file must be the expected one before anything is written
foreach ($name in $PATCHES.Keys) {
    $src = Join-Path $GAME $name
    if (-not (Test-Path -LiteralPath $src)) { Fail "Missing from the game folder: $name" }
    $p = [IO.File]::ReadAllBytes((Join-Path $DATA $PATCHES[$name]))
    if (-not [Bbrp]::Matches([IO.File]::ReadAllBytes($src), $p)) {
        Fail "$name is not the plain online version this patcher was made for. Patch a fresh copy of the plain online game."
    }
}

# copy the game folder (without the tool kits, older BODLS copies or this patcher)
$old = Upgrade $DST $INSIDE
$patcherFull = $HERE
$dataFull = $DATA
$loose = ((Get-Item -LiteralPath $GAME).FullName.TrimEnd('\') -eq (Get-Item -LiteralPath $HERE).FullName.TrimEnd('\'))   # patcher files unzipped straight into the game folder
if ($old) {
    Write-Host "Updating your $old folder to ${VERSION}: it is now called $FOLDER, and keeps that name for every update." -ForegroundColor Yellow
    Write-Host 'If ScummVM still lists the old folder, select the game, click Edit Game and pick the BODL folder (only needed this once).' -ForegroundColor Yellow
} elseif (@(Get-ChildItem -LiteralPath $DST -Force).Count) { Write-Host "Updating your $FOLDER folder to ${VERSION}: its game files are made again from your originals." }
Write-Host 'Copying the game folder...'
foreach ($item in Get-ChildItem -LiteralPath $GAME -Force) {
    if ($loose -and ($item.Name -like 'Patch BODLS*' -or $item.Name -eq 'patch_chromeos.sh' -or $item.Name -eq 'READ ME.txt')) { continue }
    if ($item.PSIsContainer) {
        if ($SKIP -contains $item.Name -or (Is-Copy $item.Name) -or (Test-Path -LiteralPath (Join-Path $item.FullName 'baseball 2001.he0')) -or $item.FullName -eq $patcherFull -or $item.FullName -eq $dataFull) { continue }
        Copy-Folder $item.FullName (Join-Path $DST $item.Name)
    } else {
        Copy-Item -LiteralPath $item.FullName -Destination (Join-Path $DST $item.Name) -Force
    }
}

foreach ($name in $PATCHES.Keys) {
    Write-Host "Patching $name..."
    $new = [Bbrp]::Apply([IO.File]::ReadAllBytes((Join-Path $GAME $name)), [IO.File]::ReadAllBytes((Join-Path $DATA $PATCHES[$name])))
    $tmp = Join-Path $DST ($name + '.tmp')
    [IO.File]::WriteAllBytes($tmp, $new)
    Move-Item -LiteralPath $tmp -Destination (Join-Path $DST $name) -Force
}
Write-Host 'Adding the online scripts, logs tools and notes...'
Copy-Folder (Join-Path $DATA 'files') $DST
# so a later patcher run from inside this copy finds the game
[IO.File]::WriteAllText((Join-Path $DST 'plain_game.txt'), $GAME + "`r`n")

$rs = Join-Path $DST 'stats\report_stats.ps1'
if (Test-Path -LiteralPath $rs) {
    try { & powershell -NoProfile -ExecutionPolicy Bypass -File $rs -MakeShortcut } catch { Write-Host "Couldn't make the desktop shortcut: $($_.Exception.Message)" -ForegroundColor Yellow }
}

Write-Host ''
Write-Host "Done. Play from $DST" -ForegroundColor Green
Write-Host 'In ScummVM: Add Game, pick that folder (or point your existing entry at it).'
if (Test-Path -LiteralPath $rs) { Write-Host 'Then play with the "Play BODLS" shortcut on your desktop: it starts the game and sends REPORT STATS games to the league sheet.' -ForegroundColor Green }
