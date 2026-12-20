import sys, pathlib
D = pathlib.Path(sys.argv[1])
def sub(name, pairs):
    p = D / name; s = p.read_text(encoding='utf-8')
    for a, b in pairs:
        if s.count(a) != 1: sys.exit(f'{name}: {s.count(a)}x {a[:70]!r}')
        s = s.replace(a, b)
    p.write_text(s, encoding='utf-8', newline='')
    print(name, 'ok')

sub('patch.py', [
 ("copy of the plain online Backyard Baseball 2001 into the BODLS build in a new folder next to the game folder, and\nchanges nothing in the game folder.",
  "copy of the plain online Backyard Baseball 2001 into the BODLS build in a folder called BODL next to the game folder\n(the same name every version, so ScummVM keeps finding it), and changes nothing in the game folder."),
 ("VERSION = open(os.path.join(DATA, 'files', 'VERSION.txt')).readline().strip()\n",
  "VERSION = open(os.path.join(DATA, 'files', 'VERSION.txt')).readline().strip()\nFOLDER = 'BODL'   # the copy's folder name, the same for every version (the version shows in the game's watermark)\n"),
 ("def moved_path(", "def is_copy(n):\n    return n == FOLDER or n.startswith('BODLS')\n\n\ndef moved_path("),
 ('    """an older BODLS copy next to dst is renamed to dst (and then updated), instead of leaving a second folder"""',
  '    """an older numbered BODLS copy next to dst is renamed to BODL (and then updated), instead of leaving a second folder"""'),
 ("    par, me = os.path.dirname(dst), ver(VERSION)\n    olds = [n for n in os.listdir(par) if os.path.isdir(os.path.join(par, n)) and ver(n) and ver(n) < me]",
  "    par = os.path.dirname(dst)\n    olds = [n for n in os.listdir(par) if os.path.isdir(os.path.join(par, n)) and ver(n)]"),
 ('so {VERSION} is a new folder next to it.")\n        print(f\'Once {VERSION} works you can delete {old}.\')',
  'so {FOLDER} is a new folder next to it.")\n        print(f\'Once {FOLDER} works you can delete {old}.\')'),
 ("        if os.path.basename(c).startswith('BODLS') and os.path.isdir(c):", "        if is_copy(os.path.basename(c)) and os.path.isdir(c):"),
 ("    cands = [c for c in dict.fromkeys(cands) if not os.path.basename(c).startswith('BODLS')]", "    cands = [c for c in dict.fromkeys(cands) if not is_copy(os.path.basename(c))]"),
 ("if ver(os.path.basename(c)) and os.path.isfile", "if (ver(os.path.basename(c)) or os.path.basename(c) == FOLDER) and os.path.isfile"),
 ("    dst = os.path.join(os.path.dirname(inside or os.path.abspath(game)), VERSION)", "    dst = os.path.join(os.path.dirname(inside or os.path.abspath(game)), FOLDER)"),
 ("        dst = os.path.join(os.path.expanduser('~'), 'Documents', VERSION)", "        dst = os.path.join(os.path.expanduser('~'), 'Documents', FOLDER)"),
 ("        print(f'Updating your {old} folder: it is now called {VERSION}.')\n        print('If ScummVM still lists the old folder, select the game, click Edit Game and pick the new folder.')\n    elif os.listdir(dst): print(VERSION, 'already exists: its game files are made again from your originals.')",
  "        print(f'Updating your {old} folder to {VERSION}: it is now called {FOLDER}, and keeps that name for every update.')\n        print('If ScummVM still lists the old folder, select the game, click Edit Game and pick the BODL folder (only needed this once).')\n    elif os.listdir(dst): print(f'Updating your {FOLDER} folder to {VERSION}: its game files are made again from your originals.')"),
 ("            if n in SKIP or n.startswith('BODLS') or os.path.realpath(a) == here: continue", "            if n in SKIP or is_copy(n) or os.path.realpath(a) == here: continue"),
])

sub('patch.ps1', [
 ("# BODLS patcher: turns a copy of the plain online Backyard Baseball 2001 into the BODLS build, in a new folder next\n# to the game folder.",
  "# BODLS patcher: turns a copy of the plain online Backyard Baseball 2001 into the BODLS build, in a folder called BODL\n# next to the game folder (the same name every version, so ScummVM keeps finding it)."),
 ("$VERSION = (Get-Content -LiteralPath (Join-Path $DATA 'files\\VERSION.txt') -TotalCount 1).Trim()\n",
  "$VERSION = (Get-Content -LiteralPath (Join-Path $DATA 'files\\VERSION.txt') -TotalCount 1).Trim()\n$FOLDER = 'BODL'   # the copy's folder name, the same for every version (the version shows in the game's watermark)\n"),
 ("# a path after the folder $old was renamed", "function Is-Copy([string]$n) { return ($n -eq $FOLDER) -or ($n -like 'BODLS*') }\n# a path after the folder $old was renamed"),
 ("    $par = Split-Path -Parent $dst; $me = Get-Ver $VERSION\n    $olds = @(Get-ChildItem -LiteralPath $par -Directory -ErrorAction SilentlyContinue | Where-Object { $v = Get-Ver $_.Name; ($v -ge 0) -and ($v -lt $me) } | Sort-Object { Get-Ver $_.Name } -Descending)",
  "    $par = Split-Path -Parent $dst\n    $olds = @(Get-ChildItem -LiteralPath $par -Directory -ErrorAction SilentlyContinue | Where-Object { (Get-Ver $_.Name) -ge 0 } | Sort-Object { Get-Ver $_.Name } -Descending)"),
 ('folder (a window or program may be using it), so $VERSION is a new folder next to it.") -ForegroundColor Yellow\n        Write-Host ("Once $VERSION works',
  'folder (a window or program may be using it), so $FOLDER is a new folder next to it.") -ForegroundColor Yellow\n        Write-Host ("Once $FOLDER works'),
 ("    if ((Split-Path -Leaf $c) -notlike 'BODLS*' -or -not", "    if (-not (Is-Copy (Split-Path -Leaf $c)) -or -not"),
 ("    if ((Split-Path -Leaf $c) -like 'BODLS*') { continue }", "    if (Is-Copy (Split-Path -Leaf $c)) { continue }"),
 ("    if ((Get-Ver (Split-Path -Leaf $c)) -ge 0 -and", "    if (((Get-Ver (Split-Path -Leaf $c)) -ge 0 -or (Split-Path -Leaf $c) -eq $FOLDER) -and"),
 ("if ($INSIDE) { $DST = Join-Path (Split-Path -Parent $INSIDE) $VERSION } else { $DST = Join-Path (Split-Path -Parent $GAME) $VERSION }",
  "if ($INSIDE) { $DST = Join-Path (Split-Path -Parent $INSIDE) $FOLDER } else { $DST = Join-Path (Split-Path -Parent $GAME) $FOLDER }"),
 ("    $DST = Join-Path ([Environment]::GetFolderPath('MyDocuments')) $VERSION", "    $DST = Join-Path ([Environment]::GetFolderPath('MyDocuments')) $FOLDER"),
 ('    Write-Host "Updating your $old folder: it is now called $VERSION." -ForegroundColor Yellow\n    Write-Host \'If ScummVM still lists the old folder, select the game, click Edit Game and pick the new folder.\' -ForegroundColor Yellow\n} elseif (@(Get-ChildItem -LiteralPath $DST -Force).Count) { Write-Host "$VERSION already exists: its game files are made again from your originals." }',
  '    Write-Host "Updating your $old folder to ${VERSION}: it is now called $FOLDER, and keeps that name for every update." -ForegroundColor Yellow\n    Write-Host \'If ScummVM still lists the old folder, select the game, click Edit Game and pick the BODL folder (only needed this once).\' -ForegroundColor Yellow\n} elseif (@(Get-ChildItem -LiteralPath $DST -Force).Count) { Write-Host "Updating your $FOLDER folder to ${VERSION}: its game files are made again from your originals." }'),
 ("        if ($SKIP -contains $item.Name -or $item.Name -like 'BODLS*' -or", "        if ($SKIP -contains $item.Name -or (Is-Copy $item.Name) -or"),
])

sub('patch.pl', [
 ("# a new folder next to the game folder, and changes nothing in the game folder.\n",
  "# a folder called BODL next to the game folder (the same name every version, so ScummVM keeps finding it), and\n# changes nothing in the game folder.\n"),
 ("my $VERSION = <$vf>; close $vf; $VERSION =~ s/\\s+$//;\n",
  "my $VERSION = <$vf>; close $vf; $VERSION =~ s/\\s+$//;\nmy $FOLDER = 'BODL';   # the copy's folder name, the same for every version (the version shows in the game's watermark)\n"),
 ("sub ver { my ($n) = @_;", "sub is_copy { my ($n) = @_; return $n eq $FOLDER || $n =~ /^BODLS/; }\nsub ver { my ($n) = @_;"),
 ("    my $par = dirname($dst); my $me = ver($VERSION);", "    my $par = dirname($dst);"),
 ("grep { -d catfile($par, $_) && ver($_) >= 0 && ver($_) < $me } readdir $d;", "grep { -d catfile($par, $_) && ver($_) >= 0 } readdir $d;"),
 ('so $VERSION is a new folder next to it.\\nOnce $VERSION works', 'so $FOLDER is a new folder next to it.\\nOnce $FOLDER works'),
 ("    next unless basename($c) =~ /^BODLS/ && -d $c;", "    next unless is_copy(basename($c)) && -d $c;"),
 ("    next if $seen{$c}++ || basename($c) =~ /^BODLS/;", "    next if $seen{$c}++ || is_copy(basename($c));"),
 ("grep { ver(basename($_)) >= 0 && -f", "grep { (ver(basename($_)) >= 0 || basename($_) eq $FOLDER) && -f"),
 ("my $dst = catfile(dirname($inside || rel2abs($game)), $VERSION);", "my $dst = catfile(dirname($inside || rel2abs($game)), $FOLDER);"),
 ("    $dst = catfile($ENV{HOME} || '.', 'Documents', $VERSION);", "    $dst = catfile($ENV{HOME} || '.', 'Documents', $FOLDER);"),
 ('    print "Updating your $old folder: it is now called $VERSION.\\n";\n    print "If ScummVM still lists the old folder, select the game, click Edit Game and pick the new folder.\\n";',
  '    print "Updating your $old folder to $VERSION: it is now called $FOLDER, and keeps that name for every update.\\n";\n    print "If ScummVM still lists the old folder, select the game, click Edit Game and pick the BODL folder (only needed this once).\\n";'),
 ('  print "$VERSION already exists: its game files are made again from your originals.\\n" if @e; }',
  '  print "Updating your $FOLDER folder to $VERSION: its game files are made again from your originals.\\n" if @e; }'),
 ("        next if $SKIP{$n} || $n =~ /^BODLS/ || realpath($a) eq $here;", "        next if $SKIP{$n} || is_copy($n) || realpath($a) eq $here;"),
])
L = D / 'files' / 'logs'
def sub2(p, a, b):
    s = p.read_text(encoding='utf-8')
    if s.count(a) != 1: sys.exit(f'{p.name}: {s.count(a)}x')
    p.write_text(s.replace(a, b), encoding='utf-8', newline=''); print(p.name, 'ok')
sub2(L/'show_logs.ps1', "$bodls = @(Get-ChildItem -Directory -Path (Split-Path -Parent $GAME) -Filter 'BODLS*'",
     "$bodls = @(Join-Path (Split-Path -Parent $GAME) 'BODL') + @(Get-ChildItem -Directory -Path (Split-Path -Parent $GAME) -Filter 'BODLS*'")
sub2(L/'show_logs.py', "    *sorted(glob.glob(os.path.join(os.path.dirname(GAME), 'BODLS*')), reverse=True),",
     "    os.path.join(os.path.dirname(GAME), 'BODL'),\n    *sorted(glob.glob(os.path.join(os.path.dirname(GAME), 'BODLS*')), reverse=True),")
