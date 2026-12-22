"""DOOM NES v12.0 — Renders ALL ~618 walkable positions of REAL 1993 DOOM1.WAD E1M1 HANGAR!
Builds the 10,000-slice medoid library with Viterbi seam-matching + 3-band 48,384-tile MMC5 CHR codebook!
Saves NES-ready data (including E1M1 origin, start cell, & landmark spawn spots) to ../out/world.pkl!
"""
import os, sys, time, math, pickle
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from level import *
import torch, codec, clean, test10

codec.Lut = test10.Lut
codec.feats = test10.feats
t0 = time.time()
say = lambda *a: print(f'[{time.time()-t0:4.0f}s]', *a, flush=True)

# 4 Signature 1993 E1M1 Hangar NES Palettes (all sharing $0F pitch-black!):
#   Pal 0: Crisp UAC Steel / Concrete / SKY1 Phobos Mountains / Pillars
#   Pal 1: Iconic E1M1 Warm Tan & Rusted Brown (STARTAN3, BROWN1, Doomguy Face & HUD Digits!)
#   Pal 2: Glowing Radioactive Green Nukage Pit & SLADWALL (iconically E1M1!)
#   Pal 3: Electric Blue E1M1 Hangar Carpet (FLAT14) & UAC Computer Terminals (COMPSTA1/COMPUTE1)!
PAL = [
    [0x0F, 0x2D, 0x00, 0x10],  # Pal 0: Steel / Stone / Concrete / SKY1
    [0x0F, 0x2D, 0x17, 0x27],  # Pal 1: E1M1 Tan / Brown / Warm Amber
    [0x0F, 0x2D, 0x1A, 0x2A],  # Pal 2: Glowing Radioactive Green Nukage!
    [0x0F, 0x2D, 0x11, 0x3D],  # Pal 3: Electric Blue E1M1 Carpet & Computers!
]

OUT = sys.argv[1] if len(sys.argv) > 1 else '../out/world.pkl'
K, LIMIT = int(sys.argv[2]) if len(sys.argv) > 2 else 10000, 16128
BANDS = (0, 6, 12, 22)     # 3 vertical bands -> 3 x 256 KB CHR zones = 48,384 unique tiles!
EDGE = 0.8                 # wall-outline silhouette weight
FLOOR, CEIL = 79., 38.     # constant flat indoor gray floor/ceiling -> zero slice seams!


def walls(L, x, y):
    """Exact distance to the first blocking wall in each of the 128 panorama columns.
    Properly handles REAL E1M1 multi-elevation 2-sided stairs, windows, doors & nukage pits!
    """
    P, Q = L.vx[L.ld[:, 0]], L.vx[L.ld[:, 1]]
    solid = []
    for l in L.ld:
        if l[6] < 0:
            solid.append(True)
        else:
            s0 = L.sec[L.sd[l[5]][5]]
            s1 = L.sec[L.sd[l[6]][5]]
            open_h = min(s0[1], s1[1]) - max(s0[0], s1[0])
            solid.append(open_h < 32)
    solid = np.array(solid, dtype=bool)
    P, Q = P[solid], Q[solid]
    a = -(np.arange(512) * 2 + 1 - 128) / F
    dx, dy = np.cos(a)[:, None], np.sin(a)[:, None]
    e = Q - P
    den = dx * e[:, 1] - dy * e[:, 0]
    den = np.where(np.abs(den) < 1e-9, 1e-9, den)
    ax, ay = P[:, 0] - x, P[:, 1] - y
    t = (ax * e[:, 1] - ay * e[:, 0]) / den
    u = (ax * dy - ay * dx) / den
    t = np.where((t > .5) & (u >= -1e-6) & (u <= 1 + 1e-6), t, 1e5)
    return np.median(t.min(1).reshape(128, 4), 1)


def draw(L, C, ox, oy):
    """Renders 1024x176 2x-supersampled cylindrical panoramas of REAL 1993 E1M1 + exact wall masks!"""
    M = Level()
    M.tex[:] = 0
    white = int(M.pal.sum(1).argmax())
    black = int(M.pal.sum(1).argmin())
    # Mark flats & sky as black (non-wall), wall textures as white!
    flat_names = set(M.wad.flats.keys()) | {'SKY1'}
    for k, nm in enumerate(M.names):
        M.tex[k] = black if nm in flat_names else white
    I, W = [], []
    for c in C:
        wx, wy = (c[0] + ox) * ST + 1., (c[1] + oy) * ST + 1.
        a = clean.grade(L.cyl(wx, wy))
        m = M.cyl(wx, wy).max(-1) > 24
        h = m.sum(0).astype(int)
        u, v = h - np.roll(h, 2), h - np.roll(h, -2)
        for x in np.flatnonzero((u * v > 0) & (np.minimum(abs(u), abs(v)) > 5)):
            a[:, x] = a[:, x - 2]
            m[:, x] = m[:, x - 2]
        # Only flatten neutral-gray indoor ceilings/floors; keep colored E1M1 blue carpet, green nukage & SKY1 intact!
        plain = ~m & (a.max(-1) - a.min(-1) < 22)
        # Also don't overwrite bright SKY1 clouds/mountains (rows 0..76 with luma > 95)!
        sky_px = (a.mean(-1) > 92) & (~m)
        a[:84][plain[:84] & ~sky_px[:84]] = CEIL
        a[84:][plain[84:]] = FLOOR
        I.append(a.astype(np.uint8))
        W.append(m)
    return np.stack(I), np.stack(W)


def pick_e1m1_spots(C, ox, oy):
    """Picks 6 AUTHENTIC E1M1 enemy spawn positions matching real 1993 DOOM1.WAD E1M1 THINGS:
      Entities 0..3 = REAL 1993 ZOMBIEMEN (POSSA1..POSSM0, green uniform & rifle!):
        0: Hangar Blue Carpet / Pillars (right ahead of spawn!)
        1: Top of West Curved Armor Staircase / Green Armor Room (fixed staircase!)
        2: Computer Control Room
        3: East Corridor / Courtyard overlook
      Entities 4..5 = REAL 1993 IMPS (TROOA1..TROOM0, brown fire-throwing demons!):
        4: Zig-Zag Nukage Bridge Room (exact E1M1 Imp ambush!)
        5: Exit Antechamber (exact E1M1 Exit Imp!)
    """
    targets = [
        (1056, -3200),  # 0 (Zombieman): Hangar Blue Carpet Pillars
        ( -64, -3200),  # 1 (Zombieman): West Green Armor Balcony (top of fixed curved staircase!)
        (1344, -2880),  # 2 (Zombieman): Computer Control Room
        (2464, -2432),  # 3 (Zombieman): Courtyard / North Tech Hall
        (2176, -2944),  # 4 (Imp):       Zig-Zag Nukage Bridge Room!
        (3008, -4416),  # 5 (Imp):       Exit Antechamber!
    ]
    spots = []
    for tx, ty in targets:
        best = min(C, key=lambda c: ((c[0] + ox) * ST - tx) ** 2 + ((c[1] + oy) * ST - ty) ** 2)
        spots.append(best)
    return spots


def main():
    L = Level()
    L.tidy(clean.flatten)
    C, ox, oy, start_norm = L.grid_info()
    n = len(C)
    say(f'REAL 1993 E1M1 Hangar positions: {n} (origin={ox},{oy}, start={start_norm})')
    assert n <= 704, f'Too many positions {n} > 704'

    img, wall = draw(L, C, ox, oy)
    say('rendered all 360-deg REAL E1M1 panoramas')

    D = np.stack([walls(L, (c[0] + ox) * ST + 1., (c[1] + oy) * ST + 1.) for c in C])

    X = np.stack([codec.lin(i.reshape(88, 2, 512, 2, 3).astype(np.float32).mean((1, 3))) for i in img])
    X = np.concatenate(
        [X, wall.reshape(n, 88, 2, 512, 2).mean((2, 4), dtype=np.float32)[..., None] * EDGE], -1
    ).reshape(n, 88, 128, 4, 4).transpose(0, 2, 1, 3, 4).reshape(-1, 1408)
    X = torch.tensor(X, device='cuda' if torch.cuda.is_available() else 'cpu')
    say('clustering E1M1 slices on', X.device)

    def asg(c):
        r = [torch.cdist(X[s:s + 4096], c).min(1) for s in range(0, len(X), 4096)]
        return torch.cat([q[0] for q in r]), torch.cat([q[1] for q in r])

    g = torch.Generator().manual_seed(1)
    c = X[torch.randperm(len(X), generator=g)[:K // 3].to(X.device)]
    while len(c) < K:
        d, _ = asg(c)
        c = torch.cat([c, X[torch.multinomial((d * d).cpu(), min(K - len(c), K // 6), generator=g).to(X.device)]])
    for _ in range(8):
        d, a = asg(c)
        S = torch.zeros_like(c).index_add_(0, a, X)
        m_cnt = torch.bincount(a, minlength=len(c))[:, None]
        c = torch.where(m_cnt > 0, S / m_cnt.clamp(min=1), c)

    m = torch.unique(torch.cat([torch.cdist(c[s:s + 512], X).argmin(1) for s in range(0, len(c), 512)]))
    B = X[m].reshape(len(m), 88, 4, 4)
    say('E1M1 medoid slice library:', len(m))

    def join(cell, M=12, w=1.5):
        T = X[cell * 128:(cell + 1) * 128].reshape(128, 88, 4, 4)
        dv, di = (torch.cdist(T.reshape(128, -1), B.reshape(len(m), -1)) ** 2).topk(M, largest=False)
        lf, rt = B[:, :, 0][di], B[:, :, 3][di]
        J = rt[:, :, None] - lf.roll(-1, 0)[:, None] - (T[:, :, 3] - T[:, :, 0].roll(-1, 0))[:, None, None]
        J = ((J ** 2).sum((-1, -2)) * w).cpu().numpy()
        dv, di = dv.cpu().numpy(), di.cpu().numpy()
        cost = dv[0]
        bk = []
        for i in range(1, 128):
            q = cost[:, None] + J[i - 1]
            bk.append(q.argmin(0))
            cost = q.min(0) + dv[i]
        r = [int(cost.argmin())]
        for q in bk[::-1]:
            r.append(int(q[r[-1]]))
        return di[np.arange(128), r[::-1]]

    lists = np.stack([join(i) for i in range(n)])
    say('Viterbi slice lists built for all', n, 'E1M1 positions')

    mm = m.cpu().numpy()
    lib = img.reshape(n, 176, 128, 8, 3)[mm // 128, :, mm % 128]
    strip = np.concatenate([lib, np.zeros((-len(lib) % 128, 176, 8, 3), np.uint8)]).transpose(1, 0, 2, 3).reshape(176, -1, 3)

    p, q = codec.encode(strip.astype(np.float32), PAL, clean.PEN)
    use = np.bincount(lists.ravel(), minlength=strip.shape[1] // 8).astype(np.float32)
    p, q = p.reshape(22, -1, 8, 8), q.reshape(22, -1)
    w1 = (1 + np.minimum(use, 40) * 0.1).astype(np.float32)
    ti, tk = np.zeros(q.shape, np.int64), np.zeros(q.shape, np.uint8)
    cp = []
    for a_r, b_r in zip(BANDS, BANDS[1:]):
        u, t, k = codec.codebook(
            p[a_r:b_r].reshape(-1, 8, 8), q[a_r:b_r].ravel(), PAL, LIMIT, np.tile(w1, b_r - a_r), log=say
        )
        ti[a_r:b_r] = t.reshape(b_r - a_r, -1)
        tk[a_r:b_r] = k.reshape(b_r - a_r, -1)
        cp.append(u)

    ti, tk = ti[:, :len(mm)], tk[:, :len(mm)]
    spots = pick_e1m1_spots(C, ox, oy)
    say('E1M1 Imp spots:', spots)
    pickle.dump(
        dict(cells=C, origin=(ox, oy), start=start_norm, spots=spots,
             lists=lists, depth=D, sdepth=D.reshape(-1)[mm],
             ti=ti, tk=tk, chr=cp, pal=PAL, bands=BANDS),
        open(OUT, 'wb')
    )
    say('saved', OUT)


if __name__ == '__main__':
    main()
