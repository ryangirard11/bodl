"""BODLS 3.2.5: the Infield Flies (the fly from the game's own INFIELD FLY pop-up, image500) in the Chicago Cubs slot.

infieldflies.py <plain tree P> <tree T> <logos dir>     (logos dir has infield_flies_cut.png)

Team 127 (Cubs, NL Central): city "Infield", name "Flies"; keeps the Cubs' blue/red colours
(picker shirt 32, cap 47; uniform cap 101 blue, trim 110 red, away 8, home 101). Tile 155/5, division logo 303/0.
Painted with newteams.py's own code (ONLY mode). Refuses to run twice.
"""
import sys, os
os.environ['ONLY'] = '127'
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import newteams as nt     # reads the same argv

FLIES = dict(id=127, key='infield_flies', bg=2, city='Infield', name='Flies', colors=(32, 47), uni=(101, 110, 8, 101),
             was='Chicago Cubs')
nt.TEAMS[:] = [FLIES]
nt.ONLY = {127}
nt.TILE[127] = (155, 5); nt.BIG[127] = (303, 0)

if __name__ == '__main__':
    base = nt.rd(os.path.join(nt.T, 'baseball.scu'))
    if '"Flies"' in base: raise SystemExit('already applied')
    nt.main()
