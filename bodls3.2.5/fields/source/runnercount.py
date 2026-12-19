#!/usr/bin/env python3
"""Online save: count the runners the same way on both computers (BODLS 3.2.2, 2026-12-01).

  runnercount.py <tree>      (refuses a tree it is already in)

WHY. Ryan: the 3 saves often weren't identical on the two computers (a lot at inning switches), and once the resume
prompt didn't come up at all. In his resume_log every mismatch was the checksum off by 961 x 1, 2 or 3: a single
character two places from the end of the checked part of the save, the "count=" digit in [runners]. That is
global297 (runners in play), which only one computer keeps up to date between plays. When none of the 3 saves
matched there was nothing to offer, so no prompt.

FIX. batview lsc2480 writes count = the number of occupied runner slots (global295[n][0] != 999), which both
computers share (the rest of the runner tables already matched). Loading still sets global297 from it. No new
numbers. Older saves keep their checksums; new saves from both computers match.
"""
import pathlib, sys
f = pathlib.Path(sys.argv[1]) / 'batview.scu'
s = f.read_text(encoding='latin-1')
OLD = '        sprintf local1 "count=%d%c%c" global297 13 10\n'
if 'sprintf local1 "count=%d%c%c" local3 13 10' in s: sys.exit('runnercount: already in this tree')
if s.count(OLD) != 1: sys.exit(f'runnercount: anchor found {s.count(OLD)} times')
s = s.replace(OLD, '''        local3 = 0
        for local5 = 0 to 3 + {
            if (global295[local5][0] != 999) {
                inc local3
            }
        }
        sprintf local1 "count=%d%c%c" local3 13 10
''')
f.write_text(s, encoding='latin-1', newline='')
print('runnercount ok')
