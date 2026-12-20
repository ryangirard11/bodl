"""mkwm.py <tree> <old label> <new label>: regenerate the corner watermark (image2301), checking the tree has the old one"""
import sys, struct, pathlib
import numpy as np
from PIL import Image, ImageDraw, ImageFont
TRANS, BLACK, WHITE = 5, 0, 15
def art(label):
    f = ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf', 11)
    W, H = int(f.getlength(label)) + 4, 14
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).text((2, 0), label, font=f, fill=255)
    a = np.array(m) > 120; o = np.zeros_like(a)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1): o |= np.roll(np.roll(a, dy, 0), dx, 1)
    px = np.full((H, W), TRANS, np.uint8); px[o] = BLACK; px[a] = WHITE
    return px
tree, old, new = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
p = tree / 'miscresources/image2301.bmp'
cur = np.asarray(Image.open(p))
exp = art(old)
assert cur.shape == exp.shape and (cur == exp).all(), 'tree does not carry the old watermark ' + old
px = art(new); h, w = px.shape; st = (w + 3) & ~3
b = bytearray(p.read_bytes()); off = struct.unpack_from('<I', b, 10)[0]
rows = b''.join(bytes(r) + b'\0' * (st - w) for r in px)
hdr = bytearray(b[:off]); struct.pack_into('<I', hdr, 2, off + len(rows)); struct.pack_into('<ii', hdr, 18, w, -h); struct.pack_into('<I', hdr, 34, len(rows))
p.write_bytes(bytes(hdr) + rows)
print('watermark', old, '->', new)
