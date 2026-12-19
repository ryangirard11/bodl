#!/usr/bin/env python3
"""BODLS 3.2.5: a batter who strikes out on the pitch where a runner is caught stealing for the 3rd out
no longer leads off next inning. ContinueGame (batview lsc2221) steps the batting team's saved order back
one on any caught-stealing 3rd out with no ball hit (global427 && not global416); add `&& not global477`
(global477 = strike 3 on this pitch, set in lsc2218). Usage: kstealfix.py <extracted tree>"""
import sys, os
p = os.path.join(sys.argv[1], 'batview.scu')
s = open(p).read()
start = s.index('local-script lsc2221@2221 {')
end = s.index('\n}\n', start)
body = s[start:end]
old = '            if (global427 && not global416) {\n                local5 = global310[global294][6]'
new = ('            ; BODLS kstealfix: a batter who struck out on this pitch does not come back up\n'
       '            if (global427 && not global416 && not global477) {\n                local5 = global310[global294][6]')
if 'kstealfix' in body: sys.exit('already applied')
assert body.count(old) == 1, 'anchor not found'
s = s[:start] + body.replace(old, new) + s[end:]
open(p, 'w').write(s)
print('kstealfix applied to', p)
