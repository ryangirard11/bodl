# Cut each logo out of its background (flood fill from the edges) and crop to the logo.
from PIL import Image, ImageDraw
import numpy as np, sys, os, collections
def cutout(path, tol=38):
    im=Image.open(path).convert('RGBA'); a=np.array(im).astype(int)
    h,w=a.shape[:2]
    if (a[...,3]<250).mean()>0.02:      # already has transparency
        m=a[...,3]>=128
    else:
        rgb=a[...,:3]; seen=np.zeros((h,w),bool); bgmask=np.zeros((h,w),bool)
        from collections import deque
        q=deque([(y,x) for x in range(w) for y in (0,h-1)]+[(y,x) for y in range(h) for x in (0,w-1)])
        for y,x in q: seen[y,x]=True
        while q:
            y,x=q.popleft()
            if rgb[y,x].min()<255-tol: continue
            bgmask[y,x]=True
            for dy,dx in ((1,0),(-1,0),(0,1),(0,-1)):
                yy,xx=y+dy,x+dx
                if 0<=yy<h and 0<=xx<w and not seen[yy,xx]:
                    seen[yy,xx]=True; q.append((yy,xx))
        m=~bgmask
        a[...,3]=np.where(m,255,0)
    ys,xs=np.where(m); a=a[ys.min():ys.max()+1, xs.min():xs.max()+1]
    return Image.fromarray(a.astype(np.uint8),'RGBA')
for f in sorted(os.listdir('logos')):
    if f.endswith('_cut.png'): continue
    o=cutout('logos/'+f, 6 if 'penguin' in f else 38); n='logos/'+os.path.splitext(f)[0]+'_cut.png'; o.save(n); print(n,o.size)
