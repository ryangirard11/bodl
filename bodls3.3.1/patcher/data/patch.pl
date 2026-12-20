#!/usr/bin/perl
# BODLS patcher, Mac version (run by "Patch <version> (Mac).command"; uses only the Perl that comes with macOS).
# Same steps as patch.ps1 / patch.py: turns a copy of the plain online Backyard Baseball 2001 into the BODLS build in
# a folder called BODL next to the game folder (the same name every version, so ScummVM keeps finding it), and
# changes nothing in the game folder.
use strict; use warnings;
use File::Basename qw(dirname basename);
use File::Spec::Functions qw(catfile rel2abs);
use File::Copy qw(copy move);
use File::Path qw(make_path);
use Cwd qw(realpath);
use Compress::Zlib qw(crc32);

my $DATA = dirname(rel2abs($0));
my $HERE = dirname($DATA);
open(my $vf, '<', catfile($DATA, 'files', 'VERSION.txt')) or die "VERSION.txt missing\n";
my $VERSION = <$vf>; close $vf; $VERSION =~ s/\s+$//;
my $FOLDER = 'BODL';   # the copy's folder name, the same for every version (the version shows in the game's watermark)
my @NAMES = ('baseball 2001.he0', 'baseball 2001.(a)', 'baseball 2001.(b)', 'baseball 2001.he4', 'baseball 2001.he9');
my %PATCH = ('baseball 2001.he0' => 'he0.bbrp', 'baseball 2001.(a)' => 'a.bbrp', 'baseball 2001.(b)' => 'b.bbrp',
             'baseball 2001.he4' => 'he4.bbrp', 'baseball 2001.he9' => 'he9.bbrp');
my %SKIP = map { $_ => 1 } ('fenway',
                            'bugfix', 'fields', 'Stadium Builder', '_fields_workspace');

sub rd { my ($p) = @_; open(my $f, '<:raw', $p) or die "can't read $p\n"; local $/; my $d = <$f>; close $f; return $d; }
sub fail { print "\n$_[0]\n"; exit 1; }
sub header {
    my ($p) = @_;
    die "bad patch file\n" unless substr($p, 0, 5) eq 'BBRP1';
    return unpack('V4', substr($p, 6, 16));
}
sub matches {
    my ($old, $p) = @_;
    my ($on, $nn, $oc, $nc) = header($p);
    return length($old) == $on && crc32($old) == $oc;
}
sub apply {
    my ($old, $p) = @_;
    my ($on, $nn, $oc, $nc) = header($p);
    die "this game file is not the one the patch was made for\n" unless length($old) == $on && crc32($old) == $oc;
    my $out = ''; my $q = 22;
    while (1) {
        my $t = ord(substr($p, $q, 1)); $q++;
        last if $t == 0;
        if ($t == 1) { my ($s, $n) = unpack('V2', substr($p, $q, 8)); $q += 8; $out .= substr($old, $s, $n); }
        elsif ($t == 2) { my $n = unpack('V', substr($p, $q, 4)); $q += 4; $out .= substr($p, $q, $n); $q += $n; }
        else { die "bad patch file\n"; }
    }
    die "the patched file failed its check\n" unless length($out) == $nn && crc32($out) == $nc;
    return $out;
}
sub copy_folder {
    my ($from, $to) = @_;
    make_path($to);
    opendir(my $d, $from) or die "can't read $from\n";
    for my $n (grep { $_ ne '.' && $_ ne '..' } readdir $d) {
        my ($a, $b) = (catfile($from, $n), catfile($to, $n));
        if (-d $a) { copy_folder($a, $b) } else { copy($a, $b) or die "can't copy $a: $!\n" }
    }
    closedir $d;
}
sub can_write {
    my ($d) = @_;
    eval { make_path($d) }; return 0 unless -d $d;
    my $t = catfile($d, '.bodls_write_test');
    open(my $f, '>', $t) or return 0; print $f 'x'; close $f; unlink $t; return 1;
}
sub is_copy { my ($n) = @_; return $n eq $FOLDER || $n =~ /^BODLS/; }
sub ver { my ($n) = @_; return $n =~ /^BODLS(\d+)\.(\d+)\.(\d+)$/ ? $1 * 1000000 + $2 * 1000 + $3 : -1; }
# an older BODLS copy next to the new one is renamed to it (and then updated), instead of leaving a second folder
# a path after the folder $old was renamed to $new (the patcher may sit inside the copy it renames)
sub moved_path { my ($p, $old, $new) = @_; return ($p eq $old || index($p, "$old/") == 0) ? $new . substr($p, length $old) : $p; }
sub upgrade {
    my ($dst, $prefer) = @_;
    if (-d $dst) { opendir(my $dd, $dst); my @e = grep { $_ ne '.' && $_ ne '..' } readdir $dd; closedir $dd; return undef if @e; }
    my $par = dirname($dst);
    opendir(my $d, $par) or return undef;
    my @o = sort { ver($b) <=> ver($a) } grep { -d catfile($par, $_) && ver($_) >= 0 } readdir $d;
    closedir $d;
    return undef unless @o;
    my $old = $o[0];
    $old = basename($prefer) if $prefer && grep { $_ eq basename($prefer) } @o;
    rmdir $dst if -d $dst;
    if (rename(catfile($par, $old), $dst)) {
        ($DATA, $HERE) = map { moved_path($_, catfile($par, $old), $dst) } ($DATA, $HERE);
        return $old;
    }
    make_path($dst);
    print "Couldn't rename your $old folder (a window or program may be using it), so $FOLDER is a new folder next to it.\nOnce $FOLDER works you can delete $old.\n";
    return undef;
}
sub subdirs {
    my ($p) = @_; opendir(my $d, $p) or return ();
    my @r = sort map { catfile($p, $_) } grep { $_ ne '.' && $_ ne '..' && -d catfile($p, $_) } readdir $d;
    closedir $d; return @r;
}

my $he0 = rd(catfile($DATA, 'he0.bbrp'));
my $parent = dirname($HERE);
my (@cands, %seen);
my @look = ($parent, $HERE, subdirs($parent));
# run from inside a BODLS copy: look where that copy's plain game was (plain_game.txt), and next to the copy
for my $c ($HERE, $parent) {
    next unless is_copy(basename($c)) && -d $c;
    if (open(my $pf, '<', catfile($c, 'plain_game.txt'))) { my $l = <$pf>; close $pf; if (defined $l) { $l =~ s/\s+$//; unshift @look, $l; } }
    push @look, dirname($c), subdirs(dirname($c));
}
for my $c (@ARGV ? @ARGV : grep { length && -d } @look) {
    next if $seen{$c}++ || is_copy(basename($c));
    push @cands, $c;
}
my ($game) = grep { -f catfile($_, 'baseball 2001.he0') && matches(rd(catfile($_, 'baseball 2001.he0')), $he0) } @cands;
unless ($game) {
    my @found = grep { -f catfile($_, 'baseball 2001.he0') } @cands;
    fail("Found the game in " . join(', ', @found) . ", but it is not the plain online version this patcher was made for.\n"
       . "Patch a fresh copy of the plain online game (not a modded copy).") if @found;
    fail("Couldn't find the game. Put this patcher folder inside your Backyard Baseball online folder (next to "
       . "'baseball 2001.he0'), or next to that folder, and run it again.");
}
# run from inside a BODLS copy (the patcher folder in it, or its files unzipped into it): that copy is the one updated
my ($inside) = grep { (ver(basename($_)) >= 0 || basename($_) eq $FOLDER) && -f catfile($_, 'baseball 2001.he0') } ($HERE, $parent);
my $dst = catfile(dirname($inside || rel2abs($game)), $FOLDER);
my $moved = !can_write($dst);
if ($moved) {
    $dst = catfile($ENV{HOME} || '.', 'Documents', $FOLDER);
    fail("Couldn't make the new copy next to the game or in Documents ($dst).") unless can_write($dst);
}
print "Game folder : $game\nBuild       : $VERSION\nNew copy    : $dst\n";
print "\nNew folders are not allowed next to the game (it is in a protected folder),\nso the new copy goes in your Documents folder instead. ScummVM can play it from there.\n" if $moved;
print "\n";
for my $name (@NAMES) {
    my $src = catfile($game, $name);
    fail("Missing from the game folder: $name") unless -f $src;
    fail("$name is not the plain online version this patcher was made for. Patch a fresh copy of the plain online game.")
        unless matches(rd($src), rd(catfile($DATA, $PATCH{$name})));
}
my $old = upgrade($dst, $inside);
if ($old) {
    print "Updating your $old folder to $VERSION: it is now called $FOLDER, and keeps that name for every update.\n";
    print "If ScummVM still lists the old folder, select the game, click Edit Game and pick the BODL folder (only needed this once).\n";
} else { opendir(my $dd, $dst); my @e = grep { $_ ne '.' && $_ ne '..' } readdir $dd; closedir $dd;
  print "Updating your $FOLDER folder to $VERSION: its game files are made again from your originals.\n" if @e; }
print "Copying the game folder...\n";
my $here = realpath($HERE); my $data = realpath($DATA);
my $loose = (realpath($game) eq $here);   # patcher files unzipped straight into the game folder
opendir(my $gd, $game) or die "can't read $game\n";
for my $n (sort grep { $_ ne '.' && $_ ne '..' } readdir $gd) {
    my $a = catfile($game, $n);
    next if $loose && ($n =~ /^Patch BODLS/ || $n eq 'patch_chromeos.sh' || $n eq 'READ ME.txt');
    if (-d $a) {
        next if $SKIP{$n} || is_copy($n) || -f catfile($a, 'baseball 2001.he0') || realpath($a) eq $here || realpath($a) eq $data;
        copy_folder($a, catfile($dst, $n));
    } else { copy($a, catfile($dst, $n)) or die "can't copy $a: $!\n"; }
}
closedir $gd;
for my $name (@NAMES) {
    print "Patching $name...\n";
    my $new = apply(rd(catfile($game, $name)), rd(catfile($DATA, $PATCH{$name})));
    my $tmp = catfile($dst, "$name.tmp");
    open(my $f, '>:raw', $tmp) or die "can't write $tmp\n"; print $f $new; close $f or die "can't write $tmp\n";
    move($tmp, catfile($dst, $name)) or die "can't write $name: $!\n";
}
print "Adding the online scripts, logs tools and notes...\n";
copy_folder(catfile($DATA, 'files'), $dst);
# so a later patcher run from inside this copy finds the game
if (open(my $pg, '>', catfile($dst, 'plain_game.txt'))) { print $pg rel2abs($game) . "\n"; close $pg; }
# Mac: copies lose the "can run" mark, so give it back to the double-click .command files and the Python scripts,
# then put "Play BODL" on the Desktop (it starts ScummVM and the stats reporter together, like the Windows shortcut)
for my $sub ('stats', 'logs') {
    my $sd = catfile($dst, $sub);
    opendir(my $xd, $sd) or next;
    for my $n (grep { /\.(command|py)$/ } readdir $xd) {
        my $f = catfile($sd, $n); chmod 0755, $f;
        system('/usr/bin/xattr', '-d', 'com.apple.quarantine', $f) if -x '/usr/bin/xattr';
    }
    closedir $xd;
}
my $playcmd = catfile($dst, 'stats', 'Play BODL (Mac).command');
if (-f $playcmd && $ENV{HOME} && -d catfile($ENV{HOME}, 'Desktop')) {
    my $lnk = catfile($ENV{HOME}, 'Desktop', 'Play BODL.command');
    (my $q = $playcmd) =~ s/'/'\\''/g;
    if (open(my $lf, '>', $lnk)) {
        print $lf "#!/bin/bash\n# Play BODL: starts ScummVM and the BODLS stats reporter together (made by the BODLS patcher).\nexec '$q'\n";
        close $lf; chmod 0755, $lnk;
        print "\nPut \"Play BODL\" on your Desktop: double-click it to play. It starts the game and sends REPORT STATS games\nto the league sheet. Leave its Terminal window open while you play.\n";
    } else { print "\nCouldn't put \"Play BODL\" on your Desktop. Play with \"Play BODL (Mac).command\" in $dst/stats instead.\n"; }
}
print "\nDone. Play from $dst\nIn ScummVM: Add Game, pick that folder (or point your existing entry at it).\n";
