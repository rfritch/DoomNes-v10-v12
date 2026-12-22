import sys, time, numpy as np
from PIL import Image, ImageDraw
from wadview import *
L = Level(sys.argv[2] if len(sys.argv) > 2 else 'E1M1'); O = sys.argv[1] + '/'
lo = L.vx.min(0) - 64; hi = L.vx.max(0) + 64; k = 1900 / max(hi - lo); P = lambda x, y: ((x - lo[0]) * k, (hi[1] - y) * k)
im = Image.new('RGB', (int((hi[0] - lo[0]) * k), int((hi[1] - lo[1]) * k)), (0, 0, 0)); d = ImageDraw.Draw(im)
for g in range(int(lo[0] // 256) * 256, int(hi[0]), 256): d.line([P(g, lo[1]), P(g, hi[1])], fill=(40, 40, 40)); d.text(P(g, hi[1]), str(g), fill=(120, 120, 120))
for g in range(int(lo[1] // 256) * 256, int(hi[1]), 256): d.line([P(lo[0], g), P(hi[0], g)], fill=(40, 40, 40)); d.text(P(lo[0], g), str(g), fill=(120, 120, 120))
for l in L.ld: d.line([P(*L.vx[l[0]]), P(*L.vx[l[1]])], fill=(255, 60, 60) if l[6] < 0 else (0, 200, 255) if l[3] else (150, 120, 60), width=2)
for t in L.things:
    c = {1: (0, 255, 0), 3004: (255, 255, 0), 9: (255, 160, 0), 3001: (255, 0, 255)}.get(int(t[3]), (110, 110, 255)); x, y = P(t[0], t[1]); d.ellipse([x-3, y-3, x+3, y+3], fill=c)
im.save(O + 'map.png'); print(im.size, lo, hi, [tuple(t) for t in L.things if t[3] in (1, 3004, 9, 3001)])
s = [t for t in L.things if t[3] == 1][0]; t0 = time.time(); a = L.cyl(float(s[0]), float(s[1]), 0, 1024); print('pano', time.time() - t0); t0 = time.time(); L.cyl(s[0] + 9., s[1] + 9., 0, 1024); print(time.time() - t0)
Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(O + 'pano.png')
