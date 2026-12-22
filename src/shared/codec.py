"""Turns rendered RGB into real NES data: 4 sub-palettes, 2-bpp tiles, and a shared
tile codebook that fits a 256 KB MMC5 ExGrafix zone."""
import numpy as np, numba as nb
NES = np.array([
 [102,102,102],[0,42,136],[20,18,167],[59,0,164],[92,0,126],[110,0,64],[108,6,0],[86,29,0],[51,53,0],[11,72,0],[0,82,0],[0,79,8],[0,64,77],[0,0,0],[0,0,0],[0,0,0],
 [173,173,173],[21,95,217],[66,64,255],[117,39,254],[160,26,204],[183,30,123],[181,49,32],[153,78,0],[107,109,0],[56,135,0],[12,147,0],[0,143,50],[0,124,141],[0,0,0],[0,0,0],[0,0,0],
 [255,254,255],[100,176,255],[146,144,255],[198,118,255],[243,106,255],[254,110,204],[254,129,112],[234,158,34],[188,190,0],[136,216,0],[92,228,48],[69,224,130],[72,205,222],[79,79,79],[0,0,0],[0,0,0],
 [255,254,255],[192,223,255],[211,210,255],[232,200,255],[251,194,255],[254,196,234],[254,204,197],[247,216,165],[228,229,148],[207,239,150],[189,244,171],[179,243,204],[181,235,242],[184,184,184],[0,0,0],[0,0,0]], np.float32)
BAYER = np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]], np.int32)
def lin(c):  # work in a mildly linear perceptual opponent space
    c = np.asarray(c, np.float32) / 255.
    y = c @ np.array([.30, .59, .11], np.float32); u = c[..., 0] - y; w = c[..., 2] - y
    return np.stack([y * 1.35, u * 1.0, w * .75], -1).astype(np.float32)
PAIRS = [(0,1),(0,2),(0,3),(1,2),(1,3),(2,3)]
LV = 8   # dither levels per pair (0..8 of 8)

@nb.njit(parallel=True, fastmath=True, cache=True)
def _lut(grid, pal, out_a, out_b, out_l, out_e, pen):
    n = grid.shape[0]; pa = np.array([0,0,0,1,1,2]); pb = np.array([1,2,3,2,3,3])
    for i in nb.prange(n):
        be = 1e9
        for k in range(6):
            a = pal[pa[k]]; b = pal[pb[k]]
            c = (a[0]-b[0])**2 + ((a[1]-b[1])**2 + (a[2]-b[2])**2) * .6
            for l in range(LV + 1):
                f = l / LV; e = 0.
                for z in range(3):
                    d = a[z] + (b[z]-a[z]) * f - grid[i, z]; e += d * d
                e += pen * c * f * (1 - f) * 4
                if e < be:
                    be = e; out_a[i] = pa[k]; out_b[i] = pb[k]; out_l[i] = l
        out_e[i] = be
G = 32
_g = np.stack(np.meshgrid(*[np.arange(G)] * 3, indexing='ij'), -1).reshape(-1, 3) * 255. / (G - 1)
GRID = lin(_g)
def gidx(img):
    q = np.clip((img * (G - 1) / 255. + .5), 0, G - 1).astype(np.int32)
    return (q[..., 0] * G + q[..., 1]) * G + q[..., 2]
class Lut:
    def __init__(s, sub, pen=.05):
        n = len(GRID); s.a = np.zeros(n, np.uint8); s.b = s.a.copy(); s.l = s.a.copy(); s.e = np.zeros(n, np.float32)
        _lut(GRID, lin(NES[list(sub)]), s.a, s.b, s.l, s.e, pen)

def tiles_of(img):
    h, w = img.shape[:2]; return img.reshape(h//8, 8, w//8, 8, -1).swapaxes(1, 2).reshape(-1, 8, 8, img.shape[-1])

def choose_palettes(imgs, seeds, bg=0x0F, nsub=4, iters=4, pen=.05, sample=6000, rng=0, banned=()):
    """coordinate descent over NES colours; every sub-palette sorted dark->bright"""
    r = np.random.default_rng(rng)
    T = np.concatenate([tiles_of(i) for i in imgs]); T = T[r.permutation(len(T))[:sample]]
    # average 2x2 for speed
    T = T.reshape(-1, 4, 2, 4, 2, 3).mean((2, 4)); GI = gidx(T).reshape(len(T), -1)
    u, inv = np.unique(GI, return_inverse=True); inv = inv.reshape(GI.shape); gu = GRID[u]
    cols = [c for c in range(64) if (c & 15) < 13 and c not in (0x30,) + tuple(banned)] + [0x2D, 0x3D]
    cache = {}
    def err(sub):
        k = tuple(sorted(sub))
        if k not in cache:
            n = len(gu); a = np.zeros(n, np.uint8); e = np.zeros(n, np.float32)
            _lut(gu, lin(NES[[bg] + list(k)]), a, a.copy(), a.copy(), e, pen); cache[k] = e[inv].sum(1)
        return cache[k]
    P = [list(s) for s in seeds]; best = np.min([err(p) for p in P], 0).sum()
    for it in range(iters):
        ch = False
        for i in range(nsub):
            oth = np.min([err(P[j]) for j in range(nsub) if j != i], 0) if nsub > 1 else np.full(len(T), 1e9)
            for k in range(3):
                for c in cols:
                    if c in P[i]: continue
                    q = P[i].copy(); q[k] = c; e = np.minimum(oth, err(q)).sum()
                    if e < best - 1e-4: best = e; P[i] = q; ch = True
        if not ch: break
    lum = lambda c: NES[c] @ np.array([.3, .59, .11])
    return [[bg] + sorted(p, key=lum) for p in P], best / len(T)

def encode(img, pals, pen=.05):
    """-> (pattern tiles [n,8,8] of 0..3, palette index [n])"""
    gi = gidx(img); h, w = gi.shape; gt = gi.reshape(h//8, 8, w//8, 8).swapaxes(1, 2).reshape(-1, 8, 8)
    L = [Lut(p, pen) for p in pals]; E = np.stack([l.e[gt].sum((1, 2)) for l in L]); pi = E.argmin(0).astype(np.uint8)
    th = np.tile(BAYER, (2, 2)); out = np.zeros(gt.shape, np.uint8)
    for k, l in enumerate(L):
        m = pi == k; g = gt[m]; out[m] = np.where(l.l[g] * 2 > th, l.b[g], l.a[g])
    return out, pi
def decode(pat, pi, pals, w):
    P = NES[np.array(pals)]; t = P[pi[:, None, None], pat]; n = w // 8
    return t.reshape(-1, n, 8, 8, 3).swapaxes(1, 2).reshape(-1, w, 3).astype(np.uint8)

def feats(pat, pi, pals):
    """perceptual descriptor: blurred 4x4 colour + a little full-res luma"""
    c = lin(NES[np.array(pals)])[pi[:, None, None], pat]
    lo = c.reshape(-1, 4, 2, 4, 2, 3).mean((2, 4)); vlo = lo.reshape(-1, 2, 2, 2, 2, 3).mean((2, 4))
    return np.concatenate([lo.reshape(len(pat), -1) * 1.0, vlo.reshape(len(pat), -1) * 2.0, c[..., 0].reshape(len(pat), -1) * .22], 1).astype(np.float32)

def codebook(pat, pi, pals, limit, weight=None, log=print, iters=6):
    """lossy-merge tiles until only `limit` patterns remain; returns (patterns, index, pal)"""
    import torch
    n = len(pat); key = pat.reshape(n, -1); w = np.ones(n, np.float32) if weight is None else weight
    full = np.concatenate([key, pi[:, None]], 1); uq, first, inv = np.unique(full, axis=0, return_index=True, return_inverse=True); inv = inv.ravel()
    cw = np.bincount(inv, w); up = pat[first]; upi = pi[first]
    ptn, pfirst, pinv = np.unique(key[first], axis=0, return_index=True, return_inverse=True); pinv = pinv.ravel()
    log(f'  cells {n}  unique {len(uq)}  unique patterns {len(ptn)}  limit {limit}')
    if len(ptn) <= limit: return pat[first][pfirst], pinv[inv], pi
    dev = 'cuda' if torch.cuda.is_available() else 'cpu'
    X = torch.tensor(feats(up, upi, pals), device=dev); W = torch.tensor(cw, device=dev, dtype=torch.float32)
    g = torch.Generator(device='cpu').manual_seed(1)
    # seeding: farthest-ish by weighted sampling refinement
    c = torch.multinomial(W.cpu().clamp(max=20), limit // 2, generator=g).to(dev)
    def assign(C, X=X):
        bi = []; bd = []
        for s in range(0, len(X), 4096):
            d = torch.cdist(X[s:s+4096], C); a, b = d.min(1); bd.append(a); bi.append(b)
        return torch.cat(bi), torch.cat(bd)
    while len(c) < limit:
        _, d = assign(X[c]); k = min(limit - len(c), max(limit // 8, 1)); s = (d * d * W.clamp(max=30)).cpu(); s[c.cpu()] = 0
        c = torch.cat([c, torch.multinomial(s + 1e-12, k, generator=g).to(dev)])
    C = X[c].clone()
    for it in range(iters):
        a, d = assign(C); S = torch.zeros_like(C).index_add_(0, a, X * W[:, None]); N = torch.zeros(len(C), device=dev).index_add_(0, a, W)
        C = torch.where(N[:, None] > 0, S / N.clamp(min=1e-6)[:, None], C)
    # snap to real tiles (medoids)
    m, _ = assign(X, C); med = torch.unique(m).cpu().numpy(); cp = np.unique(up[med].reshape(len(med), -1), axis=0).reshape(-1, 8, 8)
    if len(cp) < limit:  # spend leftovers on worst errors
        a, d = assign(X[torch.tensor(med, device=dev)]); o = (d * d * W).argsort(descending=True).cpu().numpy()
        have = {x.tobytes() for x in cp}; ex = []
        for i in o:
            if len(cp) + len(ex) >= limit: break
            b = up[i].tobytes()
            if b not in have: have.add(b); ex.append(up[i])
        if ex: cp = np.concatenate([cp, np.array(ex)])
    # final: each cell may pick any tile with any sub-palette
    allp = np.concatenate([cp] * 4); allk = np.repeat(np.arange(4, dtype=np.uint8), len(cp))
    a, d = assign(torch.tensor(feats(allp, allk, pals), device=dev)); a = a.cpu().numpy(); d = d.cpu().numpy()
    log(f'  -> {len(cp)} tiles, rms err {np.sqrt((d*d*cw).sum()/cw.sum()):.3f}')
    return cp, (a % len(cp))[inv], allk[a][inv]
def planar(pat):
    p = np.asarray(pat, np.uint8).reshape(-1, 8, 8)
    return np.concatenate([np.packbits(p & 1, axis=2)[..., 0], np.packbits(p >> 1, axis=2)[..., 0]], 1).astype(np.uint8)
