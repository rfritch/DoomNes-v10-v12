"""DOOM NES v12.0 — Real 1993 DOOM1.WAD TITLEPIC Title Screen -> ../out/title.pkl + ../out/title.png!
Uses Slagheart's linear-light Bayer4 2-color dithering + blinking PRESS START + floating ember sparks!
"""
import os, sys, pickle, numpy as np
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from level import *
import codec, clean, test10
from PIL import Image, ImageDraw, ImageFont

codec.Lut = test10.Lut
R = 'D:/RetroGameIdeas/nes_doom_v12/'

# 4 Authentic 1993 DOOM TITLEPIC Palettes (compatible with title.s fire flicker & molten pulse!):
#   Pal 0: Fiery Red/Orange Hell Sky & Flames (palbuf+3 flickers $27/$37/$17!)
#   Pal 1: Doomguy Marine Green Armor & Warm Tan/Skin
#   Pal 2: Classic Electric Blue DOOM Logo Top + Crisp White Text ("PRESS START")!
#   Pal 3: Blazing Molten Gold/Red DOOM Logo Lower Half (palbuf+14/15 pulse!)
PAL = [
    [0x0F, 0x06, 0x16, 0x27],  # Pal 0: Hell Fire / Mars Sky
    [0x0F, 0x09, 0x1A, 0x27],  # Pal 1: Doomguy Marine Armor + Warm Tan
    [0x0F, 0x01, 0x11, 0x30],  # Pal 2: Electric Blue Logo Top + Crisp White Text!
    [0x0F, 0x16, 0x27, 0x37],  # Pal 3: Molten Gold/Orange Logo & Muzzle Flash!
]
SPR = [0x0F, 0x06, 0x16, 0x28]  # Floating fiery ember sparks
T_SPR, T_TXT, T_PIC = 13696, 13952, 14208  # Zone 1 tile offsets (after 210 monster + 4 shotgun banks = 214*64)!


def picture():
    """Decodes real 1993 DOOM1.WAD TITLEPIC (320x200) -> vibrant 256x240 canvas (rows 0..24 art, 25..29 footer)."""
    w = WadFile(WAD)
    p = w.decode_patch('TITLEPIC')
    assert p is not None, 'TITLEPIC missing from DOOM1.WAD!'
    tw, th, _, _, pimg = p
    rgb = np.zeros((th, tw, 3), dtype=np.uint8)
    m = pimg >= 0
    rgb[m] = w.palette[pimg[m]]

    # Fit 320x200 TITLEPIC into top 196 px with clean dark vignette into bottom footer
    im256 = np.asarray(Image.fromarray(rgb).resize((256, 196), Image.Resampling.LANCZOS), np.float32)
    # Vivid arcade gamma/saturation lift for NES 2C02 clarity
    f = np.clip((im256 + 6.0) / 261.0, 0.0, 1.0)
    f = np.power(f, 0.84) * 255.0
    luma = 0.299 * f[:, :, 0:1] + 0.587 * f[:, :, 1:2] + 0.114 * f[:, :, 2:3]
    f = np.clip(luma + (f - luma) * 1.28, 0.0, 255.0)

    canvas = np.zeros((240, 256, 3), np.float32)
    canvas[0:196, :, :] = f
    # Smooth fade at rows 188..196 into pitch black footer
    for y in range(188, 196):
        canvas[y] *= (196 - y) / 8.0
    return canvas


def text(s, w, col=3):
    """8-pixel-high crisp bitmap line centered on w tiles."""
    ft = ImageFont.load_default()
    t = Image.new('L', (300, 14))
    ImageDraw.Draw(t).text((0, 0), s, fill=255, font=ft)
    b = t.getbbox()
    a = np.asarray(t.crop(b)) > 100
    o = np.zeros((16, w * 8), np.uint8)
    x = (w * 8 - a.shape[1]) // 2
    o[3:3 + a.shape[0], x:x + a.shape[1]] = a * col
    return o


if __name__ == '__main__':
    im = picture()
    L = [test10.Lut(p, .05) for p in PAL]
    gi = codec.gidx(im)
    pi = np.zeros((30, 32), np.uint8)
    nt = np.zeros((30, 32), int)
    pats = {}
    th = np.tile(codec.BAYER, (2, 2))

    # Quantize every 8x8 tile picking the best of our 4 authentic DOOM TITLEPIC palettes!
    for r in range(30):
        for c in range(32):
            s = np.s_[r * 8:r * 8 + 8, c * 8:c * 8 + 8]
            k = min((0, 1, 2, 3), key=lambda q: L[q].e[gi[s]].sum())
            l = L[k]
            g = gi[s]
            pi[r, c] = k
            q = np.where(l.l[g] * 2 > th, l.b[g], l.a[g]).astype(np.uint8)
            nt[r, c] = T_PIC + pats.setdefault(q.tobytes(), len(pats))

    TX = np.zeros((256, 8, 8), np.uint8)
    put = lambda a, t: TX.__setitem__(
        slice(t, t + a.shape[1] // 4),
        a.reshape(2, 8, -1, 8).swapaxes(1, 2).reshape(-1, 8, 8)
    )
    lines = [
        (25, 'PRESS START', 12, 32, 3),
        (27, 'DOOM NES V12 - STOCK MMC5', 26, 64, 3),
    ]
    for r, s, w, t, col in lines:
        put(text(s, w, col), t)
        c = (32 - w) // 2
        pi[r:r + 2, c:c + w] = 2
        nt[r:r + 2, c:c + w] = T_TXT + t + np.arange(2 * w).reshape(2, w)

    P = np.frombuffer(b''.join(pats), np.uint8).reshape(-1, 8, 8)
    assert len(P) <= 960, len(P)

    # Fiery floating ember sparks (3 cooling sizes)
    e = np.zeros((64, 8, 8), np.uint8)
    e[0][3:5, 3:5] = 3
    e[0][2, 3] = e[0][5, 4] = 2
    e[2][3, 3:5] = 2
    e[2][4, 3] = 1
    e[4][3, 3] = 1

    allp = {T_TXT + i: q for i, q in enumerate(TX)} | {T_PIC + i: q for i, q in enumerate(P)}
    pic = np.zeros((240, 256, 3), np.uint8)
    C = codec.NES[np.array(PAL)].astype(np.uint8)
    for r in range(30):
        for c in range(32):
            pic[r * 8:r * 8 + 8, c * 8:c * 8 + 8] = C[pi[r, c]][allp[nt[r, c]]]
    Image.fromarray(pic).resize((768, 720), 0).save(R + 'out/title.png')
    print('DOOM TITLEPIC unique tiles:', len(P))
    pickle.dump(
        dict(
            pic=P, txt=TX, spr=e,
            nt=(nt & 255).astype(np.uint8),
            ex=((nt >> 8) | pi.astype(int) << 6).astype(np.uint8),
            pal=PAL, spal=SPR,
            base=(T_SPR, T_TXT, T_PIC),
            press=(lines[0][0], (32 - lines[0][2]) // 2, lines[0][2], (T_TXT + 32) & 255)
        ),
        open(R + 'out/title.pkl', 'wb')
    )
