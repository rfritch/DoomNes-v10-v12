"""Converts the user's doom1.wad into NES data: python art10.py world|ui"""
import sys, os, pickle, math, time, numpy as np
D = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(D, '..', os.environ.get('DOOM_BUILD', 'build')); os.makedirs(B, exist_ok=True)
sys.path.insert(0, r'D:\RetroGameIdeas\nes_v10_cindervault\src')
from PIL import Image
import codec
from codec import *
from wadview import *
from routes import *
import clean, test10
if test10.ON: Lut = test10.Lut
NF = 6
P0, P1 = [0x0F, 0x2D, 0x00, 0x10], [0x0F, 0x07, 0x17, 0x27]      # shared by every zone (status bar uses them)
def head(a, b): (x, y), (X, Y) = NODES[a], NODES[b]; return int(round(-math.atan2(Y - y, X - x) * F / 8)) % 128
def edges(): return [e for a, b in LINKS for e in ((a, b, head(a, b)), (b, a, head(b, a)))]
def grade(im): x = np.clip(im / 255., 0, 1); y = (x @ np.array([.3, .59, .11], np.float32))[..., None]; x = np.clip(y + (x - y) * 1.3, 0, 1); return (np.clip(x ** .66 * 1.14, 0, 1) * 255).astype(np.float32)
_feats = codec.feats
def _keep(pat, pi, pals):      # tile merging should not hop between sub-palettes
    return np.concatenate([_feats(pat, pi, pals), np.eye(4, dtype=np.float32)[pi] * .3], 1)
def encode_smooth(img, pals, pen=.09, lam=.16):
    """like codec.encode, but neighbouring tiles prefer the same sub-palette, so surfaces stay one colour"""
    gi = gidx(img); h, w = gi.shape; gt = gi.reshape(h//8, 8, w//8, 8).swapaxes(1, 2); L = [Lut(p, pen) for p in pals]
    E = np.stack([l.e[gt].sum((2, 3)) for l in L]); p = E.argmin(0); wrap = w == 1024; odd = np.add.outer(np.arange(h//8), np.arange(w//8)) % 2
    for it in range(12):
        o = np.eye(4, dtype=np.float32)[p].transpose(2, 0, 1); n = np.zeros_like(o); n[:, 1:] += o[:, :-1]; n[:, :-1] += o[:, 1:]
        r, l = np.roll(o, 1, 2), np.roll(o, -1, 2)
        if not wrap: r[:, :, 0] = 0; l[:, :, -1] = 0
        q = (E - lam * (n + r + l)).argmin(0); p = np.where(odd == it % 2, q, p)
    pi = p.ravel().astype(np.uint8); gt = gt.reshape(-1, 8, 8); th = np.tile(BAYER, (2, 2)); out = np.zeros(gt.shape, np.uint8)
    for k, l in enumerate(L): m = pi == k; g = gt[m]; out[m] = np.where(l.l[g] * 2 > th, l.b[g], l.a[g])
    return out, pi
def palettes(imgs, seeds):
    """two locked sub-palettes, two free ones optimised for the zone"""
    T = np.concatenate([tiles_of(i) for i in imgs]); T = T[np.random.default_rng(0).permutation(len(T))[:5000]].reshape(-1, 4, 2, 4, 2, 3).mean((2, 4)); gi = gidx(T).reshape(len(T), -1)
    u, inv = np.unique(gi, return_inverse=True); inv = inv.reshape(gi.shape); gu = GRID[u]; C = {}
    def err(p):
        k = tuple(sorted(p))
        if k not in C:
            n = len(gu); a = np.zeros(n, np.uint8); e = np.zeros(n, np.float32); codec._lut(gu, lin(NES[[15] + list(k)]), a, a.copy(), a.copy(), e, .09); C[k] = e[inv].sum(1)
        return C[k]
    L = np.minimum(err(P0[1:]), err(P1[1:])); P = [list(s) for s in seeds]; best = np.minimum(L, np.min([err(p) for p in P], 0)).sum()
    cols = [c for c in range(0x3D) if (c & 15) < 13 and c not in (0x08, 0x18, 0x28, 0x38, 0x26, 0x25, 0x15, 0x05, 0x04, 0x14)] + [0x2D]
    for it in range(4):
        ch = False
        for i in (0, 1):
            o = np.minimum(L, err(P[1 - i]))
            for k in range(3):
                for c in cols:
                    if c in P[i]: continue
                    q = P[i].copy(); q[k] = c; e = np.minimum(o, err(q)).sum()
                    if e < best - 1e-4: best = e; P[i] = q; ch = True
        if not ch: break
    lum = lambda c: float(NES[c] @ np.array([.3, .59, .11])); return [P0, P1] + [[15] + sorted(p, key=lum) for p in P]
def reach(L, x, y, s):
    """clear walking distance and floor offsets along panorama column centre s"""
    a = -s / F; dx, dy = math.cos(a), math.sin(a); f0 = L.floor(x, y); out = []; k = L.sector(x, y); d = 0; lastf = f0
    while d < 300:
        d += 8; q = L.sector(x + dx * d, y + dy * d)
        if q < 0 or abs(L.sec[q, 0] - lastf) > 24 or L.sec[q, 1] - L.sec[q, 0] < 56 or L.sec[q, 0] < f0 - 26: break
        lastf = L.sec[q, 0]; out.append(abs(int(lastf) - int(f0)) <= 16)
    return out
def world():
    codec.feats = test10.feats if test10.ON else _keep
    t0 = time.time(); L = Level(); E = edges(); grade = clean.grade if clean.ON else globals()['grade']; clean.ON and clean.flatten(L); pan = [grade(L.cyl(float(x), float(y), 0, 1024)) for x, y in NODES]; R = {}; mv = {}; dr = {}
    def crossed(a, b): (x, y), (X, Y) = NODES[a], NODES[b]; return {q for q in (L.sector(x + (X - x) * k / 200, y + (Y - y) * k / 200) for k in range(201)) if q in L.doors}
    for e, (a, b, c) in enumerate(E):
        (x, y), (X, Y) = NODES[a], NODES[b]; f0, f1 = L.floor(x, y), L.floor(X, Y); pf = f0
        ds = crossed(a, b)
        if ds:                    # the door rises before the walk starts
            for i, u in enumerate((.45, 1.)):
                for q in ds: L.door(q, u)
                dr[e, i] = grade(L.cyl(float(x), float(y), c * 8, 256))
        nf = NF if not test10.ON or math.hypot(X - x, Y - y) > test10.LONG else 4
        for k in range(1, nf):
            u = k / nf; qx, qy = x + (X - x) * u, y + (Y - y) * u; fl = L.floor(qx, qy); mv[e, k - 1] = grade(L.cyl(qx, qy, c * 8, 256, bob=2.5 * math.sin(u * 12.6)))
        for q in ds: L.door(q, 0)
    print('rendered', round(time.time() - t0, 1))
    seeds = {0: [[0x01,0x11,0x3D],[0x08,0x18,0x37]], 1: [[0x01,0x02,0x12],[0x06,0x16,0x1A]], 2: [[0x0A,0x1A,0x2A],[0x09,0x08,0x18]], 3: [[0x0A,0x09,0x19],[0x06,0x16,0x30]]}
    for z in range(4):
        N = [i for i in range(len(NODES)) if ZONE[i] == z]; M = [(e, k) for e in range(len(E)) if ZONE[E[e][1]] == z for k in range(NF - 1) if (e, k) in mv]
        pal = [P0, P1] + clean.PALS[z] if clean.ON else palettes([pan[i] for i in N], seeds[z]); DR = [m for m in dr if ZONE[E[m[0]][0]] == z]; enc = [encode_smooth(i, pal, clean.PEN) for i in [pan[i] for i in N] + [mv[m] for m in M] + [dr[m] for m in DR]]
        w = np.concatenate([np.full(len(x[0]), 2. if k < len(N) else .6, np.float32) for k, x in enumerate(enc)])
        cp, ix, pk = codebook(np.concatenate([x[0] for x in enc]), np.concatenate([x[1] for x in enc]), pal, test10.LIM[z] if test10.ON else 12800 if z == 3 else 16128, w); o = 0; r = []
        for x in enc: n = len(x[0]); r.append((ix[o:o+n].astype(np.int32), pk[o:o+n])); o += n
        R[z] = dict(pal=pal, chr=cp, pano=dict(zip(N, r)), move=dict(zip(M, r[len(N):])), door=dict(zip(DR, r[len(N) + len(M):]))); print(z, [[hex(c)[2:] for c in p] for p in pal], round(time.time() - t0, 1))
        Image.fromarray(np.concatenate([decode(cp[R[z]['pano'][n][0]], R[z]['pano'][n][1], pal, 1024) for n in N])).save(os.path.join(B, f'zone{z}.png'))
    clear = np.zeros((len(NODES), 64), np.uint8)
    for i, (x, y) in enumerate(NODES):
        for s in range(64):
            v = reach(L, x, y, s * 16 - 128 + 0)      # panorama px of a sprite centre is s*16; column 128 faces heading 0
            for k, d in enumerate((215, 148, 98)):
                j = d // 8; clear[i, s] |= (len(v) > j + 2 and v[j]) << k
    print('floor cover', [(clear & 1 << k > 0).mean().round(2) for k in range(3)], 'per node', (clear > 0).sum(1))
    spots = []                                   # where the WAD's own monsters stand, as seen from each viewpoint
    for i, (x, y) in enumerate(NODES):
        v = {0: [], 1: [], 2: []}
        for t in L.things:
            k = {3004: 0, 9: 1, 3001: 2}.get(int(t[3]))
            if k is None: continue
            d = math.hypot(t[0] - x, t[1] - y); z = int(round(-math.atan2(t[1] - y, t[0] - x) * F / 16)) % 64
            if not 60 < d < 900: continue
            see = len(reach(L, x, y, z * 16 - 0)) * 8; s = 2 if d < 125 else 1 if d < 185 else 0
            while s < 3 and not clear[i, (z + 8) % 64] >> s & 1: s += 1
            if s < 3 and see >= min(d, 280) - 40: v[k].append((d, (z + 8) % 64, s))
        spots.append({k: [(z, s) for d, z, s in sorted(q)] for k, q in v.items()})
    bars = []
    for i, (x, y) in enumerate(NODES):
        v = []
        for t in L.things:
            if t[3] != 2035: continue
            d = math.hypot(t[0] - x, t[1] - y); px = -math.atan2(t[1] - y, t[0] - x) * F
            if 70 < d < 520 and len(reach(L, x, y, px)) * 8 >= min(d, 290) - 30: v.append((d, int(round(px + 128)) % 1024, int(d < 190)))
        bars.append([(p, s) for d, p, s in sorted(v)][:2])
    print('doors', sorted({m[0] for m in dr}), 'barrels', bars, [tuple(map(int, t[:2])) for t in L.things if t[3] == 2035])
    print('WAD spots', [sum(map(len, s.values())) for s in spots])
    pickle.dump(dict(zones=R, clear=clear, edges=E, spots=spots, bars=bars, doors=sorted({m[0] for m in dr})), open(os.path.join(B, 'world.pkl'), 'wb'))
# ---- sprites, straight from the WAD ----
W = None
def patch(n):
    w, h, lo, to, im = W.decode_patch(n); a = np.zeros((h, w, 4), np.float32); m = im >= 0; a[m, :3] = W.palette[im[m]]; a[m, 3] = 1; return a, lo, to
def place(items, w, h, ax, ay, k, kx=None, gain=1.25):
    """draw WAD patches so their hot-spot lands on (ax, ay) in a w x h canvas, scaled by k"""
    S = 4; o = np.zeros((h, w, 4), np.float32); kx = kx or k
    for n in items:
        p, lo, to = patch(n); H, Wd = p.shape[:2]; Y, X = np.mgrid[0:h * S, 0:w * S]; u = np.floor(((X + .5) / S - ax) / kx + lo).astype(int); v = np.floor(((Y + .5) / S - ay) / k + to).astype(int)
        ok = (u >= 0) & (u < Wd) & (v >= 0) & (v < H); q = np.zeros((h * S, w * S, 4), np.float32); q[ok] = p[v[ok], u[ok]]; q[..., :3] *= q[..., 3:]
        q = q.reshape(h, S, w, S, 4).mean((1, 3)); c = np.where(q[..., 3:] > 0, q[..., :3] / np.maximum(q[..., 3:], 1e-6), 0); m = q[..., 3] > .4; o[m, :3] = np.clip(c[m] * gain, 0, 255); o[m, 3] = 1
    return o
def ui():
    global W; import art; W = WadFile(WAD); R = {'mon': {}, 'gun': [], 'fx': {}, 'fxchr': [], 'item': []}; q3 = art.quant_spr
    G, FX, IT = [0x0F, 0x00, 0x10], [0x07, 0x27, 0x37], [0x0F, 0x1A, 0x30]; MON = {0: [0x0F, 0x08, 0x10], 1: [0x0F, 0x06, 0x10], 2: [0x07, 0x17, 0x27]}
    R['pals'] = [[15] + G + [15] + MON[k] + [15] + FX + [15] + IT for k in range(3)]
    def nm(base, fr):       # frame may be stored as X0 or X1
        for s in (fr + '1', fr + '0'):
            if base + s in W.lump_map: return base + s
        return next(n for n in W.lump_map if n.startswith(base + fr + '1') or (n.startswith(base) and n[6:8] == fr + '1'))
    if test10.ON: R['mon5'] = test10.monsters(place, nm, q3, art.Bank, MON, FX, IT, G)
    for k, (base, fr) in enumerate((('POSS', 'ACFJ'), ('SPOS', 'ACFJ'), ('TROO', 'ACGK'))):
        for pose, f in enumerate(fr):
            bk = art.Bank((0, 0, 2, 4)[pose], 2); ms = []
            for w, h, s in ((24, 32, .52), (40, 64, .92), (56, 96, 1.42)):
                im = place([nm(base, f)], w, h, w / 2, h - 2, s); ms.append(bk.meta(q3(im, [MON[k], FX], [1, 2], .15), w // 2, h - 2))
            if pose == 3:             # barrels share the spare half of the death-frame bank
                assert len(bk.o) <= 44
                while len(bk.o) < 44: bk.o.append(np.zeros((16, 8), np.uint8))
                R['bar'] = [bk.meta(q3(place(['BAR1A0'], w, h, w / 2, h, s, gain=1.4), [IT, G, FX], [3, 0, 2], .1), w // 2, h) for w, h, s in ((16, 32, .55), (24, 32, .92))]
            R['mon'][k, pose] = (ms, bk.data()); print(base, f, len(bk.o))
    guns = ((['PISGA0'], None), (['PISGB0'], 'PISFA0'), (['PISGC0'], None), (['SHTGA0'], None), (['SHTGA0'], 'SHTFA0'), (['SHTGB0'], None))
    for names, fl in guns:       # weapon patches are positioned on Doom's 320x200 screen
        bk = art.Bank(6, 1); w = 64 if names[0] < 'S' else 72; im = place(names, w, 64, -(160 - w / 1.6) * .8, 64 - 168 * .8 + 0, .8, gain=1.35)
        f = bk.meta(q3(place([fl], w, 64, -(160 - w / 1.6) * .8, 64 - 168 * .8, .8), [FX], [2], 0), 0, 0) if fl else []
        try: m = bk.meta(q3(im, [G, FX], [0, 2], .2), 0, 0)
        except AssertionError: print('gun big', names); raise
        R['gun'].append((m, f, bk.data(), w)); print(names, len(bk.o), len(m), len(f))
    for face in range(5):
        fx = art.Bank(7, 1); r = {}
        for n, (nmz, w, h, s) in dict(bolt0=('BAL1A0', 8, 16, .55), bolt1=('BAL1B0', 16, 16, 1.), bolt2=('BAL1A0', 32, 32, 2.), boom=('BEXPC0', 32, 32, .8)).items():
            p, lo, to = patch(nmz); im = place([nmz], w, h, w / 2 + (lo - p.shape[1] / 2) * s, h / 2 + (to - p.shape[0] / 2) * s, s, gain=1.9 if n == 'boom' else 1.25); r[n] = fx.meta(q3(im, [FX], [2], 0), w // 2, h // 2)
        c = np.zeros((16, 8), np.uint8); c[3:6, 3] = 3; c[9:12, 3] = 3; c[7, 0:2] = 3; c[7, 5:7] = 3; r['cross'] = fx.meta([(0, 0, c, 3)], 4, 8)
        Y, X = np.mgrid[0:16, 0:8]
        for n, m in (('left', (np.abs(Y - 7.5) < X + .6)), ('right', (np.abs(Y - 7.5) < 7.6 - X)), ('ahead', (np.abs(X - 3.5) < (Y - 3) * .6) & (Y < 11))): r[n] = fx.meta([(0, 0, np.where(m, 3, 0).astype(np.uint8), 3)], 4, 8)
        p, lo, to = patch(f'STFST{face}1'); s = .95; r['face'] = fx.meta(q3(place([f'STFST{face}1'], 24, 32, 12 + (lo - p.shape[1] / 2) * s, 16 + (to - p.shape[0] / 2) * s, s), [FX], [2], .3), 12, 16)
        R['fx'] = r; R['fxchr'].append(fx.data())
    print('fx', len(fx.o)); it = art.Bank(4, 1)
    for n in ('ARM1A0', 'MEDIA0', 'CLIPA0', 'SHOTA0'):
        p, lo, to = patch(n); s = min(1.4, 30 / p.shape[1]); im = place([n], 32, 32, 16 + (lo - p.shape[1] / 2) * s, 28 + (to - p.shape[0]) * s, s); R['item'].append(it.meta(q3(im, [IT, FX, G], [3, 2, 0], .2), 16, 16))
    R['itemchr'] = it.data(); print('items', len(it.o))
    # status bar: STBAR artwork re-laid for 256 pixels
    st, _, _ = patch('STBAR'); st = st[..., :3]; P = art.Panel(); font = [P.add(art.glyph(c) * 3) for c in art.CHARS]; g0 = lin(NES[P0]); g1 = lin(NES[P1]); th = np.tile(BAYER, (8, 64))[:32, :256] / 16. - .47
    bar = np.concatenate([st[:, 250:314], st[:, 250:314], st[:, 250:314], st[:, 250:314]], 1)[:, :256].copy()
    def crop(x0, x1, X): bar[:, X:X + x1 - x0] = st[:, x0:x1]
    crop(0, 48, 8); crop(48, 104, 72); crop(178, 236, 184); bar[:, 136:176] = 0; bar[1:31, 137:175] = 25
    q = ((lin(np.clip(bar * 1.35 + th[..., None] * 40, 0, 255))[:, :, None] - g0) ** 2).sum(-1).argmin(-1).astype(np.uint8); full = np.zeros((64, 256), np.uint8); full[10:42] = q; dig = []
    for d in list(range(10)) + ['-', ' ']:
        c = np.zeros((16, 16), np.uint8)
        if d != ' ':
            n = 'STTMINUS' if d == '-' else f'STTNUM{d}'; p, lo, to = patch(n); im = place([n], 16, 16, 1 + lo, to + (16 - p.shape[0]) // 2, 1.0, gain=1.0); l = im[..., 0]; c[im[..., 3] > 0] = 1; c[l > 90] = 2; c[l > 170] = 3
        dig.append(P.addimg(c).ravel().tolist())
    nt = P.addimg(full); pal = np.zeros((8, 32), np.uint8); pal[0] = 1
    for X in (1, 9, 23): pal[2:4, X:X + 6] = 1; nt[2:4, X:X + 6] = 0
    print('hud tiles', len(P.t)); assert len(P.t) <= 256; R['hud'] = dict(tiles=P.t, nt=nt, pal=pal, dig=dig)
    tp, _, _ = patch('TITLEPIC'); im = Image.fromarray(tp[..., :3].astype(np.uint8)).resize((256, 176), Image.LANCZOS); im = grade(np.array(im).astype(np.float32))
    pal, _ = choose_palettes([im], [[0x06,0x16,0x27],[0x07,0x17,0x37],[0x0C,0x1C,0x2C],[0x2D,0x00,0x10]]); pt, pi = encode(im, pal); Q = art.Panel(); t = np.zeros((64, 256), np.uint8)
    art.text(t, 88, 8, 'PRESS START', 3); art.text(t, 24, 24, 'ARROWS MOVE AND LOOK', 2); art.text(t, 24, 34, 'A FIRE     SELECT WEAPON', 2)
    nt = Q.addimg(t); R['title'] = dict(pal=pal, chr=pt, pi=pi, pnt=nt, ptiles=Q.t); Image.fromarray(decode(pt, pi, pal, 256)).save(os.path.join(B, 'title.png')); pickle.dump(R, open(os.path.join(B, 'ui.pkl'), 'wb'))
if __name__ == '__main__': (world if sys.argv[1] == 'world' else ui)()
