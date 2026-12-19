"""anim.py's quantize and cut step again, from the frames anim.py saved (no re-render)"""
import anim, numpy as np
from PIL import Image
OUT = anim.OUT
def fake_pool_map(jobs):
    res = {}
    for k in jobs:
        view, frame, m = k
        name = f'{OUT}/{view}_{frame}_{m[0] + str(m[1]) if m else "-"}.png'
        res[k] = np.asarray(Image.open(name).convert('RGB'))
    return res
class P:
    def __init__(self, n): pass
    def __enter__(self): return self
    def __exit__(self, *a): pass
    def map(self, fn, jobs): return list(fake_pool_map(jobs).items())
anim.Pool = P
anim.post = lambda view, raw: Image.fromarray(raw)
anim.main()
