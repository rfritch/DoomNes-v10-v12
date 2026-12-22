"""Renders every room, camera move, monster and gun, then compiles them to NES tiles. -> build/art.pkl"""
import os, pickle, time, numpy as np
from PIL import Image, ImageDraw
from rl import cyl, spr, fits
from codec import *
D = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(D, '..', 'build')
NF = 8
NODES = {1: [(0, 0), (0, 11), (0, 20.5), (11.5, 11)], 2: [(0, 0), (0, 12), (0, 24), (-12.5, 12)], 3: [(0, 0), (0, 12), (0, 22), (12.5, 12)]}
SIDE = {1: 1, 2: 3, 3: 1}     # heading of the key room as seen from node 1
GATE = {1: 1, 2: 0, 3: 0}     # heading of the locked vault in node 2
def edges(a): s = SIDE[a]; return [(0, 1, 0), (1, 2, 0), (2, 1, 2), (1, 3, s), (3, 1, s ^ 2)]
SEED = {1: [[0x0C,0x1C,0x2C],[0x2D,0x00,0x10],[0x07,0x17,0x27],[0x01,0x11,0x31]], 2: [[0x07,0x17,0x27],[0x06,0x16,0x37],[0x2D,0x00,0x10],[0x0C,0x1C,0x2C]],
        3: [[0x03,0x13,0x23],[0x04,0x14,0x34],[0x0C,0x1C,0x2C],[0x07,0x17,0x37]], 4: [[0x03,0x13,0x23],[0x05,0x15,0x35],[0x07,0x17,0x27],[0x00,0x10,0x37]], 5: [[0x07,0x17,0x27],[0x06,0x16,0x26],[0x17,0x28,0x38],[0x2D,0x00,0x10]]}
FONT = {}
_f = """ 0000000000 A7E1111117E B7F49494936 C3E41414122 D7F4141221C E7F49494941 F7F09090901 G3E4149497A H7F0808087F I00417F4100 J2040413F01 K7F08142241 L7F40404040 M7F020C027F N7F0408107F O3E4141413E P7F09090906 Q3E4151215E R7F09192946 S4649494931 T01017F0101 U3F4040403F V1F2040201F W3F4038403F X6314081463 Y0708700807 Z6151494543 03E5149453E 100427F4000 24261514946 32141454B31 41814127F10 52745454539 63C4A494930 70171090503 83649494936 906494929_E .0060600000 -0808080808 !00005F0000 '0005030000 :0036360000 ,0050300000 /2010080402 ?0201510906 +08083E0808 %2313086462"""
for ln in _f.split('\n'):
    for tok in ln.split(' '):
        if len(tok) == 11: FONT[tok[0]] = tok[1:].replace('_', '1')
FONT[' '] = '0000000000'
CHARS = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.-!':,/?+%"
def glyph(c):
    h = FONT[c]; g = np.zeros((8, 8), np.uint8)
    for x in range(5):
        v = int(h[x*2:x*2+2], 16)
        for y in range(7): g[y, x + 1] = v >> y & 1
    return g
def text(im, x, y, s, v, sc=1):
    for c in s:
        g = np.kron(glyph(c), np.ones((sc, sc), np.uint8)); H, W = g.shape; sub = im[y:y+H, x:x+W]; sub[g[:sub.shape[0], :sub.shape[1]] > 0] = v; x += (6 if sc > 1 else 8) * sc

class Panel:
    """64-pixel tall status panel, <=256 tiles"""
    def __init__(s): s.t = []; s.ix = {}
    def add(s, t):
        k = t.tobytes()
        if k not in s.ix: s.ix[k] = len(s.t); s.t.append(t.copy())
        return s.ix[k]
    def addimg(s, im): return np.array([s.add(t[..., 0]) for t in tiles_of(im[..., None])], np.int32).reshape(im.shape[0]//8, -1)

def hud():
    p = Panel(); r = {}
    r['font'] = [p.add(glyph(c) * 3) for c in CHARS]            # font first: tile == char index
    assert r['font'] == list(range(len(CHARS)))
    # big digits 16x16
    r['dig'] = []
    for d in '0123456789-':
        im = np.zeros((16, 16), np.uint8); g = np.kron(glyph(d)[:7, 1:6], np.ones((2, 2), np.uint8))
        q = np.zeros((18, 18), np.uint8); q[2:16, 4:14] = g; im[(q[0:16, 1:17] > 0)] = 1; im[(q[1:17, 2:18] > 0)] = 3
        im[8:][im[8:] == 3] = 2; im[7:9][im[7:9] == 2] = 3
        r['dig'].append(p.addimg(im).ravel().tolist())
    r['bar'] = []
    for k in range(9):
        im = np.zeros((8, 8), np.uint8); im[1:7] = 1; im[1:6, :k] = 2; im[2:4, :k] = 3; im[:, 7] = np.where(im[:, 7] > 1, 1, im[:, 7]); r['bar'].append(p.add(im))
    r['arr'] = []
    for w in range(3):
        for st in range(2):
            im = np.zeros((16, 16), np.uint8)
            for y in range(16):
                for x in range(16):
                    a, b = (x, abs(y - 7.5)) if w == 0 else (y, abs(x - 7.5)) if w == 1 else (15 - x, abs(y - 7.5))
                    if 2 <= a <= 13 and b <= (a - 1) * .55 + .6: im[y, x] = (3 if a < 12 else 2) if st else 1
            r['arr'].append(p.addimg(im).ravel().tolist())
    k0 = np.zeros((16, 16), np.uint8); k1 = k0.copy(); Y, X = np.mgrid[0:16, 0:16]; rr = np.hypot(X - 4.5, Y - 7.5)
    m = ((rr < 4.6) & (rr > 2)) | ((abs(Y - 7.5) < 1.1) & (X > 8) & (X < 15)) | ((X > 10) & (X < 13) & (Y > 7) & (Y < 12)); k0[m] = 1; k1[m] = 3
    r['key'] = [p.addimg(k).ravel().tolist() for k in (k0, k1)]
    im = np.zeros((64, 256), np.uint8); im[0:2] = 1; im[2] = 2; im[3] = 1; im[44:46] = 1
    for x0, x1 in ((8, 88), (92, 164), (168, 248)):
        im[6, x0+2:x1-2] = 2; im[42, x0+2:x1-2] = 1; im[8:41, x0] = 2; im[8:41, x1 - 1] = 1; im[7, x0+1] = 2; im[7, x1-2] = 1
    r['nt'] = p.addimg(im)
    def put(row, col, s_):
        for i, c in enumerate(s_): r['nt'][row, col + i] = CHARS.index(c)
    put(1, 2, 'VITAL'); put(1, 13, 'THREAT'); put(1, 22, 'ARC')
    r['tiles'] = p.t; print('hud tiles', len(p.t)); assert len(p.t) <= 256
    return r

def title_panel():
    """logo panel, own 256-tile bank: indices only; coloured through the ember palette"""
    W, H = 256, 64; from PIL import ImageFont
    big = np.zeros((H, W), np.uint8)
    S = {'C': ["01111","11111","11000","11000","11000","11111","01111"], 'I': ["11","11","11","11","11","11","11"], 'N': ["11001","11101","11101","11111","11011","11011","11001"], 'D': ["11110","11111","11001","11001","11001","11111","11110"],
         'E': ["11111","11111","11000","11110","11000","11111","11111"], 'R': ["11110","11111","11001","11110","11100","11110","11011"], 'V': ["11001","11001","11001","11011","11010","01110","00100"], 'A': ["00100","01110","01010","11011","11111","11001","11001"],
         'U': ["11001","11001","11001","11001","11001","11111","01110"], 'L': ["11000","11000","11000","11000","11000","11111","11111"], 'T': ["11111","11111","01100","01100","01100","01100","01100"]}
    word = 'CINDERVAULT'; x = 4
    mask = np.zeros((H, W), bool)
    for ch in word:
        g = np.array([[int(c) for c in r] for r in S[ch]]); g = np.kron(g, np.ones((5, 4), int)) > 0
        mask[4:39, x:x + g.shape[1]] |= g; x += g.shape[1] + 3
    x0 = (W - x + 4) // 2; mask = np.roll(mask, x0 - 2, 1)
    Y = np.arange(H)[:, None] * np.ones((1, W)); e = lambda dx, dy: np.roll(np.roll(mask, dy, 0), dx, 1)
    big[(e(1, 1) | e(2, 2) | e(-1, 0) | e(0, -1)) & ~mask] = 1
    th = np.tile(BAYER, (16, 64)) / 16.; f = np.clip((Y - 6) / 32., 0, 1) * 2     # molten vertical gradient 3->1
    lv = np.where(f < 1, 3 - (f > th), 2 - ((f - 1) * .8 > th)).astype(np.uint8); big[mask] = lv[mask]; big[mask & ~e(0, 1)] = 3
    p = Panel();
    text(big, 40, 42, 'PRESS START TO DESCEND', 3); text(big, 32, 51, 'A FIRE  B WARD  SEL WEAPON', 2)
    nt = p.addimg(big); print('title panel tiles', len(p.t)); assert len(p.t) <= 256
    return {'nt': nt, 'tiles': p.t}

# --- sprites ---------------------------------------------------------------
P_GUN, P_FX, P_ICE = [0x0F, 0x00, 0x10], [0x17, 0x27, 0x38], [0x0F, 0x1C, 0x3C]
MON = {10: [0x0F, 0x16, 0x36], 11: [0x0F, 0x00, 0x30], 12: [0x0F, 0x14, 0x36]}
def quant_spr(rgba, pals, ids, soft=.35):
    """-> list of (x,y,pattern 16x8, palette id) for non-empty 8x16 objects"""
    h, w = rgba.shape[:2]; out = []; th = (np.tile(BAYER, (h//4, w//4)) / 16. - .47)
    a = rgba[..., 3] > .45; col = rgba[..., :3]; L = [lin(NES[p]) for p in pals]; c = lin(np.clip(col + th[..., None] * 60 * soft, 0, 255))
    for y in range(0, h, 16):
        for x in range(0, w, 8):
            m = a[y:y+16, x:x+8]
            if m.sum() < 3: continue
            best = None
            for P, i in zip(L, ids):
                d = ((c[y:y+16, x:x+8, None] - P) ** 2).sum(-1); k = d.argmin(-1); e = (d.min(-1) * m).sum()
                if best is None or e < best[0]: best = (e, k, i)
            out.append((x, y, np.where(m, best[1] + 1, 0).astype(np.uint8), best[2]))
    return out
class Bank:
    def __init__(s, slot, n): s.slot = slot; s.n = n; s.o = []; s.ix = {}
    def add(s, pat):
        k = pat.tobytes()
        if k not in s.ix:
            s.ix[k] = len(s.o); s.o.append(pat)
            assert len(s.o) <= s.n * 32, f'sprite bank full slot {s.slot}'
        o = s.ix[k]; sl = s.slot + o // 32; return ((sl & 3) * 64 + (o % 32) * 2) | (sl >> 2)
    def meta(s, objs, cx, cy):
        return [((x - cx) & 255, (y - cy) & 255, s.add(p), i) for x, y, p, i in objs]
    def data(s): return b''.join(planar(np.concatenate([o[:8][None], o[8:][None]])).tobytes() for o in s.o).ljust(s.n * 1024, b'\0')
SIZES = [(24, 32, .41), (40, 64, .64), (56, 80, 1.0)]
def outline(q):
    a = q[..., 3] > .45; e = a & ~(np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1)); q = q.copy(); q[e, :3] *= .3; return q
def sprites():
    R = {'mon': {}, 'chr': []}; prev = []
    for sc, base, ty in ((10, 35, 1.04), (11, 38, 1.40), (12, 31, .78)):
        for pose, (t, a, b) in enumerate(((-1, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1))):
            bk = Bank((0, 0, 2, 4)[pose], 2); ms = []
            for w, h, k in SIZES:
                q = spr(sc, (0, 1.5, -4), (0, ty + (0 if k == 1 else (h - 80 * k) * .0), 0), base * k, w, h, t=t, a=a, b=b)
                if k > .5: q = outline(q)
                prev.append(q); ob = quant_spr(q, *(([MON[sc], P_ICE], [1, 3]) if sc == 12 else ([MON[sc], P_FX], [1, 2])))
                ground = h / 2 + ty * base * k if sc != 11 else h / 2 + ty * base * k
                ms.append(bk.meta(ob, w // 2, int(round(ground))))
            R['mon'][(sc - 10, pose)] = (ms, bk.data()); print('mon', sc, pose, 'objs', len(bk.o), [len(m) for m in ms])
    R['gun'] = []
    for sc, pal in ((20, 2), (21, 3)):
        for fr, a in enumerate((0, 1.0, .45)):
            bk = Bank(6, 1); q = spr(sc, (.24, .80, -1.55), (.03, -.10, .47), 60, 40, 64, a=a); q = outline(q); prev.append(q)
            m = bk.meta(quant_spr(q, [P_GUN, P_FX if pal == 2 else P_ICE], [0, pal], .25), 0, 0)
            fl = np.zeros((32, 32, 4), np.float32); Y, X = np.mgrid[0:32, 0:32] - 15.5; r = np.hypot(X, Y); an = np.arctan2(Y, X); s = 1 - r / (9 + 6 * np.abs(np.cos(an * 4 + .4)) ** 3)
            fl[..., 3] = s > 0; fl[..., :3] = np.where(s[..., None] > .45, 255, np.where(s[..., None] > .2, [234, 158, 34], [153, 78, 0])) if pal == 2 else np.where(s[..., None] > .4, [181, 235, 242], [0, 124, 141])
            f = bk.meta(quant_spr(fl, [P_FX if pal == 2 else P_ICE], [pal], 0), 16, 16) if fr == 1 else []
            R['gun'].append((m, f, bk.data())); print('gun', sc, fr, len(bk.o))
    fx = Bank(7, 1); R['fx'] = {}
    def disc(n, rad, seed=0, star=0):
        Y, X = np.mgrid[0:n, 0:n] - (n - 1) / 2; r = np.hypot(X, Y); an = np.arctan2(Y, X); R0 = rad * (1 + star * (.22 * np.cos(an * 7 + seed) + .16 * np.cos(an * 11 - seed * 2))); s = 1 - r / R0
        q = np.zeros((n, n, 4), np.float32); q[..., 3] = s > 0; q[..., :3] = np.where(s[..., None] > .5, [254, 240, 170], np.where(s[..., None] > .2, [234, 158, 34], [153, 78, 0])); return q
    for nm, q, c in (('bolt0', disc(16, 4.5), 8), ('bolt1', disc(16, 7.5, 1, .4), 8), ('bolt2', disc(32, 14, 2, .5), 16), ('boom', disc(32, 15, 4, 1), 16)):
        R['fx'][nm] = fx.meta(quant_spr(q, [P_FX], [2], 0), c, c)
    cr = np.zeros((16, 16), np.uint8); cr[7:9, 1:5] = 3; cr[7:9, 11:15] = 3; cr[1:5, 7:9] = 3; cr[11:15, 7:9] = 3; cr[7:9, 7:9] = 2
    R['fx']['cross'] = fx.meta([(0, 0, cr[:, :8], 3), (8, 0, cr[:, 8:], 3)], 8, 8)
    R['fxchr'] = fx.data(); print('fx', len(fx.o))
    it = Bank(4, 1); R['item'] = []
    for k in range(4):
        q = outline(spr(30 + k, (0, .5, -3), (0, 0, 0), 25, 24, 32)); prev.append(q); R['item'].append(it.meta(quant_spr(q, [P_GUN, P_FX, P_ICE], [0, 2, 3]), 12, 16))
    R['itemchr'] = it.data(); print('item', len(it.o)); return R

def save(n, o): pickle.dump(o, open(os.path.join(B, f'art_{n}.pkl'), 'wb'))
GRADE = {1: (1.45, 1.30, 1.10), 2: (1.15, 1.15, 1.05), 3: (1.20, 1.20, 1.12), 4: (1.15, 1.15, 1.05)}
def grade(im, a):   # gamma, saturation, gain: deep blacks, hot highlights
    g, sat, k = GRADE[a]; x = np.clip(im / 255., 0, 1); y = (x @ np.array([.3, .59, .11], np.float32))[..., None]
    x = y + (x - y) * sat; return (np.clip(np.clip(x, 0, 1) ** g * k, 0, 1) * 255).astype(np.float32)
def world(act):
    A = {'act': {}}; t0 = time.time()
    if 1:
        N = NODES[act]; pan = [cyl(act, (x, 1.6, z), 0, 1024, a=float(i > 0)) for i, (x, z) in enumerate(N)]; mv = []
        for (i, j, h) in edges(act):
            for k in range(1, NF):
                u = k / NF; bob = .05 * np.sin(u * 6.283 * 2); p = [N[i][0] + (N[j][0] - N[i][0]) * u, 1.6 + bob, N[i][1] + (N[j][1] - N[i][1]) * u]
                mv.append(cyl(act, p, h * 256, 256, a=float(i > 0)))
        print('act', act, 'rendered', round(time.time() - t0, 1))
        pan = [grade(i, act) for i in pan]; mv = [grade(i, act) for i in mv]; pal, e = choose_palettes(pan, SEED[act], banned=(0x01, 0x11, 0x21, 0x31, 0x02, 0x12, 0x22) if act == 1 else ()); ims = pan + mv; enc = [encode(i, pal) for i in ims]
        pat = np.concatenate([x[0] for x in enc]); pi = np.concatenate([x[1] for x in enc]); w = np.concatenate([np.full(len(x[0]), 2.0 if k < 4 else .6, np.float32) for k, x in enumerate(enc)])
        cp, ix, pk = codebook(pat, pi, pal, 16384 - 256, w)
        o = 0; res = []
        for x in enc: n = len(x[0]); res.append((ix[o:o+n].astype(np.int32), pk[o:o+n])); o += n
        A['act'][act] = dict(pal=pal, chr=cp, pano=res[:4], move=res[4:]); print(' pal', [[hex(c) for c in p] for p in pal], round(time.time() - t0, 1))
        Image.fromarray(np.concatenate([decode(cp[r[0]], r[1], pal, 1024) for r in res[:4]])).save(os.path.join(B, f'act{act}_nes.png'))
        clear = np.zeros((4, 64), np.uint8)
        for i, (x, z) in enumerate(N):
            for s in range(64):
                for k, d in enumerate((8.5, 5.8, 3.8)):
                    for fly in (0, 1): clear[i, s] |= fits(act, float(i > 0), x, z, float(s * 16 - 128), d, fly) << (k + 4 * fly)
        A['act'][act]['clear'] = clear; print(' walk%', [(clear & 1 << k > 0).mean().round(2) for k in range(7)])
    save(f'act{act}', A['act'][act])
def bosstitle():
    A = {}
    bf = [dict(t=i / 8) for i in range(8)] + [dict(t=i / 8 * .5, a=a) for i, a in enumerate((.35, .8, 1, 1, .7, .25))] + [dict(t=.4, a=.5 * (1 - i / 7), b=(i + 1) / 8) for i in range(8)]
    bos = [cyl(4, (0, 1.6, 0), 0, 256, **k) for k in bf]; tit = [cyl(5, (0, 1.6, 0), 0, 256, t=i / 8) for i in range(8)]
    bos = [grade(i, 4) for i in bos]; pb, _ = choose_palettes(bos, SEED[4]); pt, _ = choose_palettes(tit, SEED[5])
    eb = [encode(i, pb) for i in bos]; et = [encode(i, pt) for i in tit]
    cb, ib, kb = codebook(np.concatenate([x[0] for x in eb]), np.concatenate([x[1] for x in eb]), pb, 9984)
    ct, it, kt = codebook(np.concatenate([x[0] for x in et]), np.concatenate([x[1] for x in et]), pt, 3840)
    A['boss'] = dict(pal=pb, chr=cb, fr=[(ib[i*704:i*704+704].astype(np.int32), kb[i*704:i*704+704]) for i in range(len(bos))])
    A['title'] = dict(pal=pt, chr=ct, fr=[(it[i*704:i*704+704].astype(np.int32), kt[i*704:i*704+704]) for i in range(8)])
    for k in ('boss', 'title'):
        q = A[k]; F = [decode(q['chr'][a], b, q['pal'], 256) for a, b in q['fr']]; print(k, [[hex(c) for c in p] for p in q['pal']])
        Image.fromarray(np.concatenate([np.concatenate(F[i:i+4], 1) for i in range(0, len(F) // 4 * 4, 4)])).save(os.path.join(B, k + '_nes.png'))
    save('boss', A)
def ui(): save('ui', dict(hud=hud(), tpanel=title_panel(), spr=sprites()))
if __name__ == '__main__':
    import sys; os.makedirs(B, exist_ok=True); p = sys.argv[1]
    world(int(p)) if p in '123' else bosstitle() if p == 'boss' else ui()
