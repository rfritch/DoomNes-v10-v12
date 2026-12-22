"""The 4-tone look: textures keep a few strong tones plus their hard edges; darker blacks, more colour. Used when DOOM_LOOK=clean."""
import os, numpy as np
from codec import lin
ON = os.environ.get('DOOM_LOOK') in ('clean', 'test')
PEN = .13 if ON else .09
def flatten(L, tones=4):
    from scipy.ndimage import median_filter
    from scipy.cluster.vq import kmeans2
    for t in range(len(L.tex)):
        h, w = L.dim[t]; a = L.pal[L.tex[t, :h, :w]]; b = median_filter(a, (3, 3, 1), mode='wrap')
        a = np.where(np.abs(lin(a) - lin(b)).sum(-1, keepdims=True) > .16, a, b)
        X = lin(a.reshape(-1, 3)); k = min(tones, len(np.unique(X.round(3), axis=0)))
        if k < 2: continue
        _, m = kmeans2(X, k, minit='++', seed=1, iter=25); px = a.reshape(-1, 3); mu = px.mean(0); out = np.zeros(len(X), np.uint8)
        for q in range(k):
            if (m == q).any():
                c = px[m == q].mean(0); out[m == q] = ((lin(L.pal) - lin(np.clip(mu + (c - mu) * 1.3, 0, 255))) ** 2).sum(1).argmin()
        L.tex[t, :h, :w] = out.reshape(h, w)
def grade(im, sat=1.25):
    x = np.clip(im / 255., 0, 1); y = (x @ np.array([.3, .59, .11], np.float32))[..., None]; g = np.clip(y ** .72 * 1.3 - .035, 0, 1)
    if os.environ.get('DOOM_LOOK') == 'test':       # dots now mix like light, so shadows need lifting; near-grey stays grey
        g = np.clip(y ** .63 * 1.24 - .02, 0, 1); c = np.abs(x - y).max(-1, keepdims=True) / np.maximum(y, .03); sat = sat * np.clip((c - .22) / .3, 0, 1)
    return (np.clip(g + (x - y) * (g / np.maximum(y, .03)) * sat, 0, 1) * 255).astype(np.float32)
# free sub-palettes per zone, fixed by eye: the automatic search drifted to olive, teal and pink on this art
PALS = {0: [[15, 0x02, 0x2D, 0x17], [15, 0x17, 0x10, 0x20]], 1: [[15, 0x2D, 0x00, 0x17], [15, 0x02, 0x09, 0x2D]],
        2: [[15, 0x17, 0x00, 0x20], [15, 0x08, 0x2D, 0x19]], 3: [[15, 0x07, 0x0C, 0x2D], [15, 0x17, 0x10, 0x30]]}
