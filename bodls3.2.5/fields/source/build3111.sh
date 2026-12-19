set -e
S=/tmp/claude-0/-home-user/d1cb7e45-e37a-586c-ba5c-f8a8e8cf298a/scratchpad; B=$S/ext/baller/zig-out/bin/baller; V=3.1.11
cd $S
for kind in pre fin; do
  src=$([ $kind = pre ] && echo pre3110 || echo g3110); tree=T11$kind; out=${kind}3111
  rm -rf $tree $out; $B extract "$src/baseball 2001.he0" $tree --music=no >/dev/null
  ONLY=144 python3 tools/newteams.py P $tree logos 2>&1 | grep -v Warn | tail -2
  python3 tools/watermark_art.py "BODLS $V" $tree/miscresources/image2301.bmp
  python3 tools/vbump.py $tree BODLS3.1.10 BODLS$V
  mkdir $out; (cd $tree && $B build project.scu "$S/$out/baseball 2001.he0" | tail -1)
  cp $src/"baseball 2001.he4" $src/"baseball 2001.he9" $out/
done
