"""DOOM NES v12.1 — 100% Authentic 1993 DOOM1.WAD E1M1 Enemies (Zombiemen + Imps) + Dark Gunmetal Shotgun + Real STBAR HUD!
  - Real 1993 E1M1 Zombieman (POSSA1..POSSL0, Marine Green Armor + Rifle + Muzzle Flash!) x 5 scales = 50 sheets (banks 0..99)
  - Real 1993 E1M1 Imp (TROOA1..TROOM0, Classic Demon Brown + Fireball Throw!) x 5 scales = 50 sheets (banks 100..199)
  - Real 1993 Imp Fireball / Bolt (BAL1A0) x 5 scales = 5 sheets (banks 200..209)
  - Real 1993 PITCH-BLACK / DARK GUNMETAL Shotgun (SHTGA0) + Blazing Muzzle Blast (SHTFA0) = 2 sheets (banks 210..213)
  - Authentic 1993 DOOM STBAR Riveted Steel Status Bar:
      AMMO (left) | HEALTH (mid-left) | DOOMGUY FACE STFST01 (dead center!) | ARMS 2 3 | KILLS (right)
      + REAL 1993 DOOM1.WAD STTNUM0..9 chunky beveled digits!
Saves ../out/sprites.pkl + ../out/sprites.png.
"""
import os, sys, pickle, numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, 'D:/RetroGameIdeas/nes_doom_rail')
sys.path.insert(0, 'D:/RetroGameIdeas/nes_v10_cindervault/src')
from wad_renderer import WadFile
from codec import NES, lin
from PIL import Image, ImageDraw, ImageFont

R = 'D:/RetroGameIdeas/nes_doom_v12/'
W = WadFile('D:/RetroGameIdeas/assets/doom1.wad')
PAL = W.palette.astype(np.float32)

# 4 OAM Sprite Palettes covering Zombiemen, Imps, Pitch-Black Shotgun, and Blazing Fire/Blood:
#   SP[0]: Pitch-Black Gunmetal ($0F opaque black, $2D dark charcoal, $10 crisp steel highlight) -> Shotgun & Zombieman Rifle!
#   SP[1]: Authentic 1993 E1M1 Zombieman Marine Green Armor ($0A deep green, $1A military green, $2A bright highlight)!
#   SP[2]: Warm Tan ($07 dark brown, $17 mid tan/brown, $27 skin/spikes) -> Shotgun Hands + Zombieman Skin + Classic Imp Hide!
#   SP[3]: Blazing Crimson/Orange/Gold ($06 blood red, $16 fire orange, $28 bright gold) -> Muzzle Blast, Rifle Flash, Fireball, Blood!
SP = [
    [0x0F, 0x0F, 0x2D, 0x10],  # Pal 0: Pitch-Black / Dark Gunmetal (Shotgun + Zombieman Rifle)
    [0x0F, 0x09, 0x19, 0x29],  # Pal 1: Authentic E1M1 Zombieman Olive/Military Green Hair & Combat Gear!
    [0x0F, 0x07, 0x17, 0x27],  # Pal 2: Warm Tan (Hands + Zombieman Skin + Classic Brown Imp)
    [0x0F, 0x06, 0x16, 0x28],  # Pal 3: Blazing Fire / Muzzle Blast / Imp Fireball / Blood!
]

# 5 Smooth Distance Scales (50 Zombieman sheets + 50 Imp sheets + 5 Fireball sheets = 105 sheets = 210 1KB banks!)
SCALES = (1.30, 0.96, 0.70, 0.48, 0.32)
HALF = (24, 20, 16, 12, 8)

# Exact 10-frame state animation sequences matching combat.s (0..3 walk, 4..5 attack, 6 hurt, 7..8 fall, 9 dead):
Z_FRAMES = ('POSSA1', 'POSSB1', 'POSSC1', 'POSSD1', 'POSSE1', 'POSSF1', 'POSSG1', 'POSSH0', 'POSSJ0', 'POSSL0')
I_FRAMES = ('TROOA1', 'TROOB1', 'TROOC1', 'TROOD1', 'TROOE1', 'TROOG1', 'TROOH1', 'TROOI0', 'TROOK0', 'TROOM0')


def patch(n):
    n = n if n in W.lump_map else n[:5] + '0'
    return W.decode_patch(n)


def scaled(n, s, gain=1.35):
    """Premultiplied area scaling; returns colour, coverage, and foot anchor."""
    w, h, l, t, a = patch(n)
    m = (a >= 0).astype(np.float32)
    c = PAL[np.maximum(a, 0)] * m[..., None]
    tw, th = max(1, round(w * s)), max(1, round(h * s))
    f = lambda x: np.asarray(Image.fromarray(x).resize((tw, th), Image.BOX), np.float32)
    M = f(m)
    C = np.stack([f(c[..., i].astype(np.float32)) for i in range(3)], -1) / np.maximum(M, 1e-3)[..., None]
    return np.clip(C * gain, 0, 255), M, l * s


def tuck(C, M, l, half):
    """Pull reaching arms in against the body so the creature stays within 8 sprites/line."""
    w = M.shape[1]
    e = max(l, w - l)
    if e <= half:
        return C, M, l
    core = half * .62
    k = (e - core) / (half - core)
    X = np.arange(2 * int(half)) + .5 - half
    out = lambda x: np.sign(x) * np.where(abs(x) < core, abs(x), core + (abs(x) - core) * k) + l
    a, b = out(X - .5), out(X + .5)
    P = C * M[..., None]
    c, m = [np.zeros((len(M), len(X)) + q) for q in ((3,), ())]
    for i, (u, v) in enumerate(zip(a, b)):
        u, v = int(np.floor(u + .5)), int(np.floor(v + .5))
        v = max(v, u + 1)
        u, v = max(0, u), min(w, v)
        if v <= u:
            continue
        n = M[:, u:v].max(1)
        m[:, i] = n
        q = M[:, u:v].sum(1)
        c[:, i] = P[:, u:v].sum(1) / np.maximum(q, 1e-3)[:, None]
    return c.astype(np.float32), m.astype(np.float32), half


BAY = np.array([[0, 2], [3, 1]], np.float32) / 4 - .375


class Sheet:
    """One 2 KB 8x16 sprite bank (up to 64 sprites) with optimal horizontal column-shift packing."""
    def __init__(s):
        s.t = []

    def add(s, C, M, ox, oy, pals, least=5):
        def cost(k):
            m = np.pad(M, ((-len(M) % 16, 0), (k, -(M.shape[1] + k) % 8))) > .5
            n = m.reshape(-1, 16, m.shape[1] // 8, 8).sum((1, 3)) >= least
            return n.sum(1).max(), n.sum()
        k = min(range(8), key=cost)
        return s.cut(
            np.pad(C, ((0, 0), (k, 0), (0, 0))),
            np.pad(M, ((0, 0), (k, 0))),
            ox + k, oy, pals, least
        )

    def cut(s, C, M, ox, oy, pals, least):
        h, w = M.shape
        pw, ph = -w % 8, -h % 16
        C = np.pad(C, ((ph, 0), (0, pw), (0, 0)))
        M = np.pad(M, ((ph, 0), (0, pw)))
        cols = []
        for x in range(0, w + pw, 8):
            col = []
            for y in range(0, h + ph, 16):
                m = M[y:y + 16, x:x + 8] > .5
                if m.sum() < least:
                    continue
                c = np.clip(C[y:y + 16, x:x + 8] + np.tile(BAY, (8, 4))[..., None] * 34, 0, 255)
                best = None
                for p in pals:
                    d = ((lin(c)[:, :, None] - lin(NES[SP[p][1:]])[None, None]) ** 2).sum(-1)
                    e = d.min(-1)[m].sum()
                    if best is None or e < best[0]:
                        best = (e, p, np.where(m, d.argmin(-1) + 1, 0))
                k = best[2].astype(np.uint8)
                b = k.tobytes()
                if b not in s.t:
                    s.t.append(b)
                col.append((y - ph - round(oy), s.t.index(b) * 2, best[1]))
            if col:
                cols.append((x - round(ox), col))
        return cols

    def data(s):
        assert len(s.t) <= 64, len(s.t)
        return np.array([np.frombuffer(b, np.uint8).reshape(2, 8, 8) for b in s.t]).reshape(-1, 8, 8)


def show(cols, pats, cv, x, y):
    for dx, col in cols:
        for dy, t, p in col:
            for q in range(2):
                a = pats[t + q]
                r = NES[SP[p]][a]
                Y, X = y + dy + q * 8, x + dx
                if Y < 0 or X < 0 or Y + 8 > cv.shape[0] or X + 8 > cv.shape[1]:
                    continue
                v = cv[Y:Y + 8, X:X + 8]
                v[a > 0] = r[a > 0]


def _quant_patch(name, pal_nes, size=None):
    """Decodes a DOOM1.WAD patch and quantizes opaque pixels to a 4-color NES palette (index 0..3)."""
    w, h, _, _, a = patch(name)
    m = (a >= 0)
    rgb = np.zeros((h, w, 3), np.float32)
    rgb[m] = PAL[a[m]]
    if size is not None:
        rgb = np.asarray(Image.fromarray(rgb.astype(np.uint8)).resize(size, Image.Resampling.BILINEAR), np.float32)
        m = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize(size, Image.Resampling.NEAREST)) > 127
    p = NES[np.array(pal_nes, np.uint8)].astype(np.float32)
    idx = ((lin(rgb)[:, :, None] - lin(p)[None, None]) ** 2).sum(-1).argmin(-1).astype(np.uint8)
    idx[~m] = 0
    return idx, m


def hud():
    """Authentic 1993 DOOM STBAR Riveted Steel Status Bar (256x64, rows 22..29, Bank 63):
    Exact 1993 DOOM order:
      AMMO (cols 0..6, digits 1..6) | HEALTH (cols 7..13, digits 8..13) |
      DOOMGUY FACE STFST01 (dead center cols 14..17!) | ARMS 2 3 (cols 18..23) |
      KILLS (cols 24..31, digits 25..30)
    Uses REAL DOOM1.WAD STBAR riveted steel texture, STFST01 portrait, STARMS numbers, and STTNUM0..9 chunky digits!
    """
    # Gameplay BG palettes: Pal 0 = Steel [0F, 2D, 00, 10], Pal 1 = Warm Amber/Tan [0F, 2D, 17, 27]
    STEEL_PAL = [0x0F, 0x2D, 0x00, 0x10]
    AMBER_PAL = [0x0F, 0x2D, 0x17, 0x27]

    # Sample an authentic 8x8 repeating riveted metallic tile from DOOM1.WAD STBAR!
    sw, sh, _, _, sa = patch('STBAR')
    srgb = PAL[np.maximum(sa, 0)]
    st_idx = ((lin(srgb)[:, :, None] - lin(NES[np.array(STEEL_PAL, np.uint8)].astype(np.float32))[None, None]) ** 2).sum(-1).argmin(-1).astype(np.uint8)
    # Grab a clean textured steel strip (rows 4..11, cols 8..15) and tile it cleanly so tile count stays tiny!
    tile_steel = st_idx[4:12, 8:16].copy()
    arr = np.tile(tile_steel, (8, 32)).astype(np.uint8)

    # Top metallic bevel & riveted seam (y=0..7)
    arr[0:2, :] = 0      # crisp black separation from 3D viewport
    arr[2, :] = 3        # bright steel top highlight
    arr[3, :] = 2        # mid steel bevel
    arr[4, :] = 1        # dark seam groove
    arr[5, 4::16] = 3    # authentic STBAR rivets along top steel plate!
    arr[6, 4::16] = 0

    # Bottom riveted steel trim (y=50..63, safe for CRT overscan)
    arr[49, :] = 0
    arr[50, :] = 3
    arr[51, :] = 2
    arr[52:62, :] = 1
    arr[55, 4::16] = 2
    arr[56, 4::16] = 0
    arr[62:64, :] = 0

    # Authentic DOOM vertical steel panel dividers between AMMO | HEALTH | FACE | ARMS | KILLS!
    # Keep dividers strictly inside Pal 0 columns (56, 110, 144, 192) so Doomguy's Pal 1 frame (112..143) has zero color bleed!
    for vx in (56, 110, 144, 192):
        arr[4:49, vx - 1] = 0
        arr[4:49, vx] = 3
        if vx + 1 < 256:
            arr[4:49, vx + 1] = 1

    # Crisp 5x7 DOOM-style block pixel font helper for labels (AMMO, HEALTH, ARMS, KILLS)
    im_lbl = Image.new('L', (256, 64), 0)
    dr = ImageDraw.Draw(im_lbl)
    ft = ImageFont.load_default()

    def put_label(text, cx, y0, col=3):
        t = Image.new('1', (64, 14), 0)
        ImageDraw.Draw(t).text((0, 0), text, fill=1, font=ft)
        bb = t.getbbox()
        crop = np.asarray(t.crop(bb), bool)
        h_, w_ = crop.shape
        x0 = cx - w_ // 2
        # Dark drop-shadow + crisp steel/silver text just like 1993 DOOM STBAR!
        arr[y0 + 1:y0 + 1 + h_, x0 + 1:x0 + 1 + w_][crop] = 0
        arr[y0:y0 + h_, x0:x0 + w_][crop] = col

    # 3 Recessed Black Digit Wells at local rows 2..3 (y=16..31) — exact rows updated by combat.s nmihud!
    #   AMMO   -> cols 1..6   (x=8..55)
    #   HEALTH -> cols 8..13  (x=64..111)
    #   KILLS  -> cols 25..30 (x=200..247)
    lay = {'AMMO': (1, 2), 'HEALTH': (8, 2), 'KILLS': (25, 2)}
    for name, (cx_tile, cy_tile) in lay.items():
        x0, y0 = cx_tile * 8, cy_tile * 8
        # Recessed dark frame around 48x16 digit well (y=16..31 stays pure 0 so all 36 static tiles share 1 tile!)
        arr[y0:y0 + 16, x0:x0 + 48] = 0
        arr[y0 - 2, x0 - 1:x0 + 49] = 0
        arr[y0 - 1, x0 - 1:x0 + 49] = 1
        arr[y0 + 16, x0 - 1:x0 + 49] = 3
        arr[y0 + 17, x0 - 1:x0 + 49] = 2
        arr[y0 - 1:y0 + 17, x0 - 1] = 0
        if x0 + 48 < 256:
            arr[y0 - 1:y0 + 17, x0 + 48] = 3
        put_label(name, x0 + 24, 36, col=3)

    # DEAD-CENTER REAL 1993 DOOMGUY PORTRAIT (STFST01, 24x32 at x=116..139, y=10..41 inside cols 14..17, rows 1..5)!
    # Fill entire cols 14..17 (x=112..143, y=8..47) with pure 0/1 ($0F/$2D shared identically by Pal 0 & Pal 1!) -> ZERO border clash!
    arr[8:48, 112:144] = 1
    arr[9:46, 113:143] = 0
    arr[9, 113:143] = 1
    arr[45, 113:143] = 1
    fidx, fm = _quant_patch('STFST01', AMBER_PAL, size=(24, 32))
    arr[11:43, 116:140][fm] = fidx[fm]

    # AUTHENTIC 1993 DOOM "ARMS" PANEL (cols 18..23, x=144..191): lit 2 & 3 (Pistol + Shotgun!) + dim 4 5 6 7!
    arr[10:33, 148:188] = 0
    arr[9, 148:188] = 1
    arr[33, 148:188] = 3
    arr[10:33, 147] = 0
    arr[10:33, 188] = 3
    # Place real DOOM1.WAD STYSNUM2/3 (lit gold in Pal 1!) and STGNUM4..7 (dim gray in Pal 0!)
    arms_pos = [
        ('STYSNUM2', 152, 13, AMBER_PAL),
        ('STYSNUM3', 165, 13, AMBER_PAL),
        ('STGNUM4',  178, 13, STEEL_PAL),
        ('STGNUM5',  152, 23, STEEL_PAL),
        ('STGNUM6',  165, 23, STEEL_PAL),
        ('STGNUM7',  178, 23, STEEL_PAL),
    ]
    for pname, px, py, ppal in arms_pos:
        pidx, pm = _quant_patch(pname, ppal)
        ph_, pw_ = pidx.shape
        # Boost bright pixels so tiny 4x6 numbers pop sharply
        pidx = np.where(pm & (pidx < 2), 2, pidx)
        arr[py:py + ph_, px:px + pw_][pm] = pidx[pm]
    put_label('ARMS', 168, 36, col=3)

    # Deduplicate static HUD tiles (must be <= 200 to leave tiles 200..239 for 10 x 2x2 STTNUM digits!)
    T = arr.reshape(8, 8, 32, 8).swapaxes(1, 2).reshape(-1, 64)
    u, inv = np.unique(T, axis=0, return_inverse=True)
    assert len(u) <= 200, f'HUD static tiles {len(u)} > 200!'

    # REAL 1993 DOOM1.WAD STTNUM0..9 chunky beveled digits (14x16 -> centered inside 16x16 = 2x2 tiles -> 40 tiles at 200..239!)
    # Note: STTNUM0..9 in DOOM1.WAD is bright crimson red (high R channel, low G/B), so threshold on max RGB / Red channel!
    G = []
    for dig in range(10):
        dw, dh, _, _, da = patch(f'STTNUM{dig}')
        dm = (da >= 0)
        drgb = np.zeros((dh, dw, 3), np.float32)
        drgb[dm] = PAL[da[dm]]
        peak = drgb.max(-1)
        g = np.zeros((16, 16), np.uint8)
        xoff = (16 - dw) // 2
        yoff = (16 - dh) // 2
        sub = np.zeros((dh, dw), np.uint8)
        sub[dm] = np.where(peak[dm] > 175, 3, np.where(peak[dm] > 105, 2, 1))
        g[yoff:yoff + dh, xoff:xoff + dw] = sub
        G.append(g.reshape(2, 8, 2, 8).swapaxes(1, 2).reshape(4, 8, 8))

    # ExRAM attributes (Bank 63):
    #   Pal 0 (0<<6): Riveted gray steel STBAR frame & text labels
    #   Pal 1 (1<<6): Warm DOOM amber/gold for AMMO/HEALTH/KILLS digits, Doomguy Face STFST01, & active ARMS 2/3!
    ex = np.full((8, 32), 63, np.uint8)
    for x, y in lay.values():
        ex[y:y + 2, x:x + 6] = 63 | (1 << 6)
    ex[1:6, 14:18] = 63 | (1 << 6)  # Centered Doomguy Face STFST01!
    ex[1:3, 19:21] = 63 | (1 << 6)  # Lit golden "2 3" ONLY in ARMS panel (4 5 6 7 stay dim steel gray!)

    return dict(tiles=u.reshape(-1, 8, 8), nt=inv.reshape(8, 32).astype(np.uint8),
                ex=ex, digits=np.concatenate(G), lay=lay)


if __name__ == '__main__':
    mon = []
    most = 0
    # Contact sheet showing BOTH E1M1 Zombiemen (top 5 rows), Imps (next 5 rows), Fireball, Shotgun, AND real STBAR HUD!
    cv = np.full((1180, 1010, 3), 55, np.uint8)

    # 1. Sheets 0..49: Real 1993 E1M1 Zombieman (POSS: Marine Green Armor + Rifle + Muzzle Blast!)
    y = 10
    for i, s in enumerate(SCALES):
        y += int(s * 68) + 10
        for j, fname in enumerate(Z_FRAMES):
            sh = Sheet()
            C, M, l = scaled(fname, s, 1.32)
            C, M, l = tuck(C, M, l, HALF[i])
            m = sh.add(C, M, l, M.shape[0], [0, 1, 2, 3], 2)
            most = max(most, sum(len(c[1]) for c in m))
            mon.append((m, sh.data()))
            show(m, mon[-1][1], cv, 48 + j * 92, y)

    # 2. Sheets 50..99: Real 1993 E1M1 Imp (TROO: Classic Demon Brown + Fiery Eyes/Claws!)
    y += 18
    for i, s in enumerate(SCALES):
        y += int(s * 68) + 10
        for j, fname in enumerate(I_FRAMES):
            sh = Sheet()
            C, M, l = scaled(fname, s, 1.30)
            C, M, l = tuck(C, M, l, HALF[i])
            m = sh.add(C, M, l, M.shape[0], [2, 3], 2)
            most = max(most, sum(len(c[1]) for c in m))
            mon.append((m, sh.data()))
            show(m, mon[-1][1], cv, 48 + j * 92, y)

    # 3. Sheets 100..104: Shared Fireball / Bolt (BAL1A0) across all 5 scales!
    for i, s in enumerate(SCALES):
        sh = Sheet()
        C, M, l = scaled('BAL1A0', s, 1.15)
        m = sh.add(C, M, M.shape[1] / 2, M.shape[0] / 2, [3], 2)
        mon.append((m, sh.data()))
        show(m, mon[-1][1], cv, 955, 650 + i * 75)

    assert len(mon) == 105, len(mon)

    # 4. Real 1993 DOOM1.WAD Pitch-Black / Dark Gunmetal Shotgun (SHTGA0) + Blazing Muzzle Blast (SHTFA0)!
    gun = []
    for f in (0, 1):
        sh = Sheet()
        C, M, l = scaled('SHTGA0', 0.80, 1.10)
        C, M = C[:40], M[:40]
        g = []
        fl = []
        if f:
            c2, m2, _ = scaled('SHTFA0', 0.92, 1.65)
            c2, m2 = c2[:16], m2[:16]
            fl = sh.add(c2, m2, m2.shape[1] / 2, m2.shape[0] + M.shape[0] - 8, [3])
        # Pal 0 = Pitch-Black Dark Gunmetal, Pal 2 = Warm Tan Doomguy Hands!
        g += sh.add(C, M, M.shape[1] / 2, M.shape[0], [0, 2])
        x = np.zeros((16, 8), np.float32)
        x[[4, 5, 9, 10], 3] = 1
        x[7, [0, 1, 5, 6]] = 1
        cross = sh.add(np.full((16, 8, 3), 255, np.float32), x, 0, 0, [3])
        gun.append((g, cross, sh.data(), fl))
        show(fl, sh.data(), cv, 120 + f * 120, 1145)
        show(g, sh.data(), cv, 120 + f * 120, 1145)
        print('DOOM gun sprites:', sum(len(c[1]) for c in g))

    H = hud()
    # Render a crisp 2x preview of the authentic STBAR HUD right onto sprites.png (with live 050 / 100 / 004 digits!)
    hpal = [NES[np.array([0x0F, 0x2D, 0x00, 0x10])], NES[np.array([0x0F, 0x2D, 0x17, 0x27])]]
    himg = np.zeros((64, 256, 3), np.uint8)
    nt_demo = H['nt'].copy()
    for val, (cx, cy) in ((50, H['lay']['AMMO']), (100, H['lay']['HEALTH']), (4, H['lay']['KILLS'])):
        for k, ch in enumerate(f'{val:03d}'):
            d0 = 200 + int(ch) * 4
            nt_demo[cy, cx + k * 2] = d0
            nt_demo[cy, cx + k * 2 + 1] = d0 + 1
            nt_demo[cy + 1, cx + k * 2] = d0 + 2
            nt_demo[cy + 1, cx + k * 2 + 1] = d0 + 3
    all_ht = np.zeros((256, 8, 8), np.uint8)
    all_ht[:len(H['tiles'])] = H['tiles']
    all_ht[200:240] = H['digits']
    for r in range(8):
        for c in range(32):
            pidx = (int(H['ex'][r, c]) >> 6) & 1
            himg[r * 8:r * 8 + 8, c * 8:c * 8 + 8] = hpal[pidx][all_ht[nt_demo[r, c]]]
    hprev = np.asarray(Image.fromarray(himg).resize((512, 128), Image.Resampling.NEAREST))
    cv[1035:1163, 440:952] = hprev

    Image.fromarray(cv).save(R + 'out/sprites.png')
    print(f'E1M1 Sprites packed: {len(mon)} sheets (50 Zombiemen + 50 Imps + 5 Fireballs), max sprites/sheet={most}, STBAR HUD tiles={len(H["tiles"])}/200')
    pickle.dump(
        dict(mon=mon, gun=gun, hud=H, pals=SP, scales=SCALES, nf=10),
        open(R + 'out/sprites.pkl', 'wb')
    )
