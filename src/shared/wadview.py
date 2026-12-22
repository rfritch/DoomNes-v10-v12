"""Fast cylindrical renderer for the user's DOOM1.WAD: real linedefs, sectors, textures, COLORMAP lighting and sky."""
import sys, math, numpy as np, numba as nb
sys.path.insert(0, r'D:\RetroGameIdeas\nes_doom_rail')
from wad_renderer import WadFile
import struct
WAD = r'D:\RetroGameIdeas\assets\doom1.wad'
F = 1024 / (2 * math.pi)          # panorama pixels per radian, 1024 = 360 degrees
class Level:
    def __init__(s, name='E1M1', open_doors=True):
        w = s.wad = WadFile(WAD); i = w.lump_map[name]; g = lambda k: w.get_bytes(i + k)
        s.things = np.frombuffer(g(1), '<i2').reshape(-1, 5); ld = np.frombuffer(g(2), '<i2').reshape(-1, 7).astype(np.int32); sd = g(3); s.vx = np.frombuffer(g(4), '<i2').reshape(-1, 2).astype(np.float64); sec = g(8)
        T = {}; tex = []; s.names = []
        def tid(n, d):
            n = n.split(b'\0')[0].decode().upper()
            if n in ('', '-') or n not in d: return -1
            k = (n, id(d))
            if k not in T: T[k] = len(tex); tex.append(np.maximum(d[n], 0).astype(np.uint8)); s.names.append(n)
            return T[k]
        S = []
        for k in range(len(sec) // 26):
            fh, ch, ff, cf, li, sp, tg = struct.unpack_from('<hh8s8shhh', sec, k * 26); sky = cf.startswith(b'F_SKY')
            S.append([fh, ch, tid(ff, w.flats), -2 if sky else tid(cf, w.flats), li, sp, tg])
        D = []
        for k in range(len(sd) // 30):
            xo, yo, up, lo, mi, se = struct.unpack_from('<hh8s8s8sh', sd, k * 30); D.append([xo, yo, tid(up, w.textures), tid(lo, w.textures), tid(mi, w.textures), se])
        s.sec = np.array(S, np.int32); s.sd = np.array(D, np.int32); s.ld = ld.astype(np.int32)
        s.doors = {}              # sector -> open ceiling height; closed until a view asks otherwise
        if open_doors:            # doors are drawn open so the route reads clearly
            for l in ld:
                if l[3] in (1, 26, 27, 28, 31, 117) and l[6] >= 0:
                    q = D[l[6]][5]; nb_ = [S[D[m[5 + e]][5]][1] for m in ld for e in (0, 1) if m[5] >= 0 and m[6] >= 0 and q in (D[m[5]][5], D[m[6]][5]) and D[m[5 + e]][5] != q]
                    if nb_: s.doors[q] = min(nb_) - 4
        s.sky = tid(b'SKY1', w.textures); H = max(t.shape[0] for t in tex); W = max(t.shape[1] for t in tex)
        s.tex = np.zeros((len(tex), H, W), np.uint8); s.dim = np.zeros((len(tex), 2), np.int32)
        for k, t in enumerate(tex): s.tex[k, :t.shape[0], :t.shape[1]] = t; s.dim[k] = t.shape
        s.pal = w.palette.astype(np.float32); s.cm = w.colormap
    def door(s, q, u): s.sec[q, 1] = s.sec[q, 0] + (s.doors[q] - s.sec[q, 0]) * u
    def sector(s, x, y):
        return _sector(x, y, s.vx, s.ld, s.sd)
    def floor(s, x, y): k = s.sector(x, y); return s.sec[k, 0] if k >= 0 else None
    def cyl(s, x, y, s0, w, h=176, hor=84, ss=2, bob=0., eye=41.):
        """s0: left edge in panorama pixels; column 128 of the window faces east when s0 = 0, turning right (clockwise)"""
        k = s.sector(x, y); out = np.zeros((h, w, 3), np.float32)
        _cyl(x, y, s.sec[k, 0] + eye + bob, k, float(s0), w, h, hor, ss, s.vx, s.ld, s.sd, s.sec, s.tex, s.dim, s.cm, s.pal, s.sky, out); return out
@nb.njit(cache=True)
def _sector(x, y, vx, ld, sd):
    best = 1e18; r = -1; ang = 0.1234; dx = math.cos(ang); dy = math.sin(ang)
    for l in ld:
        ax, ay = vx[l[0]]; bx, by = vx[l[1]]; ex = bx - ax; ey = by - ay; den = dx * ey - dy * ex
        if abs(den) < 1e-9: continue
        t = ((ax - x) * ey - (ay - y) * ex) / den; u = ((ax - x) * dy - (ay - y) * dx) / den
        if t > 1e-6 and 0 <= u <= 1 and t < best:
            side = 0 if den < 0 else 1
            best = t; r = sd[l[5 + side], 5] if l[5 + side] >= 0 else -1
    return r
@nb.njit(cache=True, fastmath=True)
def _shade(light, dist):
    v = (255 - light) / 8.0; s = v * 2 - 24 * 0 - 0.0; k = v * 1.35 + dist / 62.0 - 4.0; k = min(k, v * 1.35 + 14)
    return int(max(0, min(31, k)))
@nb.njit(parallel=True, cache=True)
def _cyl(px, py, pz, sec0, s0, w, h, hor, ss, vx, ld, sd, sec, tex, dim, cm, pal, sky, out):
    F = 1024 / (2 * math.pi); n = len(ld)
    for X in nb.prange(w):
        ts = np.empty(n); us = np.empty(n); ids = np.empty(n, np.int64); pr = np.zeros((2, 4), np.int64)
        for sx in range(ss):
            a = -(s0 + X + (sx + .5) / ss - 128) / F; dx = math.cos(a); dy = math.sin(a); m = 0
            for i in range(n):
                l = ld[i]; ax = vx[l[0], 0]; ay = vx[l[0], 1]; ex = vx[l[1], 0] - ax; ey = vx[l[1], 1] - ay; den = dx * ey - dy * ex
                if abs(den) < 1e-9: continue
                t = ((ax - px) * ey - (ay - py) * ex) / den
                if t <= .5: continue
                u = ((ax - px) * dy - (ay - py) * dx) / den
                if 0 <= u <= 1: ts[m] = t; us[m] = u; ids[m] = i; m += 1
            od = np.argsort(ts[:m]); H = h * ss; top = 0; bot = H; cur = sec0; Fs = F * ss; hz = hor * ss
            col = np.zeros((H, 3))
            for q in range(m + 1):
                if q < m: i = ids[od[q]]; t = ts[od[q]]; u = us[od[q]]
                else: t = 1e6; i = 0; u = 0.
                fh = sec[cur, 0]; ch = sec[cur, 1]; li = sec[cur, 4]
                yc = hz - (ch - pz) / t * Fs; yf = hz - (fh - pz) / t * Fs
                # ceiling
                e = int(min(max(math.ceil(yc - .5), top), bot))
                for y in range(top, e):
                    if sec[cur, 3] == -2:
                        c = tex[sky, int(max(0, min(127, (y / ss) * .78 + 8))), int((-a * F) * 1.0) % 256]; k = 0
                    else:
                        d = (ch - pz) / max((hz - y - .5) / Fs, 1e-6); fx = int(px + dx * d) & 63; fy = int(-(py + dy * d)) & 63; f = sec[cur, 3]
                        c = tex[f, fy, fx] if f >= 0 else 0; k = _shade(li, d)
                    c = cm[k, c]
                    for z in range(3): col[y, z] = pal[c, z]
                top = max(top, e); e = int(max(min(math.ceil(yf - .5), bot), top))
                for y in range(e, bot):
                    d = (pz - fh) / max((y + .5 - hz) / Fs, 1e-6); f = sec[cur, 2]; fx = int(px + dx * d) & 63; fy = int(-(py + dy * d)) & 63
                    c = cm[_shade(li, d), tex[f, fy, fx] if f >= 0 else 0]
                    for z in range(3): col[y, z] = pal[c, z]
                bot = min(bot, e)
                if q == m or top >= bot: break
                l = ld[i]; ax = vx[l[0], 0]; ay = vx[l[0], 1]; ex = vx[l[1], 0] - ax; ey = vx[l[1], 1] - ay
                side = 0 if dx * ey - dy * ex < 0 else 1; L = math.sqrt(ex * ex + ey * ey)
                if l[5 + side] < 0: side = 1 - side
                S = sd[l[5 + side]]; uo = (u if side == 0 else 1 - u) * L + S[0]; kk = _shade(li + (8 if abs(ex) < 1 else -8 if abs(ey) < 1 else 0), t); other = l[6 - side] if l[6] >= 0 else -1
                if other < 0:
                    pn = 1; pr[0, 0] = top; pr[0, 1] = bot; pr[0, 2] = S[4]; pr[0, 3] = (ch if not (l[2] & 16) else fh + dim[S[4], 0]) + S[1]
                    nt = nb_ = 0; ns = -1
                else:
                    ns = sd[other, 5]; nc = sec[ns, 1]; nf = sec[ns, 0]; pn = 0
                    nt = top; nb_ = bot
                    if nc < ch and not (sec[cur, 3] == -2 and sec[ns, 3] == -2):
                        nt = int(min(max(math.ceil(hz - (nc - pz) / t * Fs - .5), top), bot)); pr[pn, 0] = top; pr[pn, 1] = nt; pr[pn, 2] = S[2]; pr[pn, 3] = (ch if l[2] & 8 else nc + dim[S[2], 0]) + S[1]; pn += 1
                    if nf > fh:
                        nb_ = int(max(min(math.ceil(hz - (nf - pz) / t * Fs - .5), bot), nt)); pr[pn, 0] = nb_; pr[pn, 1] = bot; pr[pn, 2] = S[3]; pr[pn, 3] = (nf if not (l[2] & 16) else ch) + S[1]; pn += 1
                for z0 in range(pn):
                    y0 = pr[z0, 0]; y1 = pr[z0, 1]; tx = pr[z0, 2]; zt = pr[z0, 3]
                    for y in range(y0, y1):
                        c = 0
                        if tx >= 0: c = tex[tx, int(zt - (pz + (hz - y - .5) / Fs * t)) % dim[tx, 0], int(uo) % dim[tx, 1]]
                        c = cm[kk, c]
                        for z in range(3): col[y, z] = pal[c, z]
                if ns < 0: break
                top = nt; bot = nb_; cur = ns
                if top >= bot: break
            for y in range(H):
                for z in range(3): out[y // ss, X, z] += col[y, z] / (ss * ss)
