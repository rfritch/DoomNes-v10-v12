"""DOOM NES v12.0 — Links the 460-position E1M1 Hangar slice world, real 1993 DOOM1.WAD sprites,
TITLEPIC, 'At Doom's Gate' 6-channel music, and cycle-verified MMC5 engine into ../doom_v12_mmc5.nes!
Spec: Stock 1985 NES + 1990 Nintendo MMC5 (Mapper 5), 1 MB PRG + 1 MB CHR + 8 KB WRAM + 1 KB ExRAM!
"""
import sys, os, pickle, struct, math, numpy as np
sys.path.insert(0, 'D:/RetroGameIdeas/nes_v10_cindervault/src')
os.chdir(os.path.dirname(os.path.abspath(__file__)))
from codec import planar, NES
from asm import Asm
import music

U = pickle.load(open('../out/sprites.pkl', 'rb'))
W = pickle.load(open('../out/world.pkl', 'rb'))
T = pickle.load(open('../out/title.pkl', 'rb'))

C, PER, NB = W['cells'], 182, 128
B_LIB, B_MUS, B_TIT, B_POS, B_DEP, B_SPR, B_NTC, B_EXC, B_DAT, B_MAIN = 0, 84, 85, 86, 110, 122, 124, 125, 126, 127

prg = bytearray(b'\xff' * (NB * 8192))
chr_ = bytearray(1 << 20)


def putp(b, o, d):
    assert o + len(d) <= 8192, (b, o, len(d))
    prg[b * 8192 + o:b * 8192 + o + len(d)] = d


putc = lambda t, p: chr_.__setitem__(slice(t * 16, t * 16 + len(p) * 16), planar(p).tobytes())

# 3 Vertical CHR Zones (48,384 unique background tiles across rows 0..5, 6..11, 12..21!); Sprites & Title in Zone 1!
BZ = [0, 2, 3]
Q = 16384
for z, p in zip(BZ, W['chr']):
    assert len(p) <= 63 * 256, len(p)
    putc(z * Q, p)

# Pack column-wise Slice Library into PRG Banks 0..54 (182 slices/bank)
ti, tk = W['ti'], W['tk']
n = ti.shape[1]
nt = (ti & 255).astype(np.uint8)
ex = ((ti >> 8) | (tk.astype(np.int64) << 6)).astype(np.uint8)
dep = np.clip(W['sdepth'] / 8, 1, 255).astype(np.uint8)
assert -(-n // PER) <= B_MUS, f'Too many slice banks: {-(-n // PER)} > {B_MUS}'
for b in range(-(-n // PER)):
    q = np.zeros((45, PER), np.uint8)
    s = slice(b * PER, min(n, (b + 1) * PER))
    k = s.stop - s.start
    q[:22, :k] = nt[:, s]
    q[22:44, :k] = ex[:, s]
    q[44, :k] = dep[s]
    putp(B_LIB + b, 0, q.tobytes())

# Pack 460 Position Lists (256 B each: 128 slice index bytes + 128 bank bytes) into PRG Banks 94..109
assert -(-len(C) // 32) <= B_DEP - B_POS
for i, l in enumerate(W['lists']):
    putp(B_POS + i // 32, i % 32 * 256,
         bytes((l % PER).astype(np.uint8)) + bytes((l // PER + B_LIB).astype(np.uint8)))

# Generate Unrolled Nametable Copy (Bank 124, 5 chunks x 141 bytes = 704 bytes) & Unrolled ExRAM Copy (Bank 125)
c = bytearray()
at = []
for i in range(704):
    if i % 141 == 0:
        at.append(0xA000 + len(c))
    c += struct.pack('<BHBH', 0xAD, 0x6000 + i, 0x8D, 0x2007)
    if i % 141 == 140 or i == 703:
        c.append(0x60)
putp(B_NTC, 0, c)
putp(B_EXC, 0, b''.join(struct.pack('<BHBH', 0xAD, 0x6300 + i, 0x8D, 0x5C00 + i) for i in range(704)) + b'\x60')

# Build 2D Grid Lookup Table (GW x GH, tight 0-based fit for 668-cell E1M1!)
GW, GH = max(c[0] for c in C) + 1, max(c[1] for c in C) + 1
GS = -(-GW * GH // 256) * 256
g = np.full((2, GS), 255, np.uint8)
for i, (x, y) in enumerate(C):
    g[0, y * GW + x] = i & 255
    g[1, y * GW + x] = i >> 8

STARTX, STARTY = W['start']
sym = dict(
    B_LIB=B_LIB, B_POS=B_POS, B_DEP=B_DEP, B_SPR=B_SPR, B_NTC=B_NTC, B_EXC=B_EXC, B_DAT=B_DAT, B_MAIN=B_MAIN,
    GW=GW, GH=GH, GSIZE=GS,
    STARTX=STARTX, STARTY=STARTY, STARTA=768,  # Exact 1993 E1M1 Player 1 Spawn facing North!
    SDEP=0x8000 + 44 * PER,
    SPLIT1=W['bands'][1] * 8 - 1,
    SPLIT2=W['bands'][2] * 8 - 1,
    **{f'NTC{i}': a for i, a in enumerate(at)},
)

d = bytearray(g.tobytes())


def S(k, v):
    sym[k] = 0xC000 + len(d)
    d.extend(bytes(x & 255 for x in v))


row = [0xC000 + y * GW for y in range(GH)]
S('ROWL', row)
S('ROWH', [r >> 8 for r in row])

dx = [round(256 * math.cos(i * math.pi / 64)) for i in range(128)]
dy = [round(-256 * math.sin(i * math.pi / 64)) for i in range(128)]
for k, v in (('DXL', dx), ('DXH', [a >> 8 for a in dx]), ('DYL', dy), ('DYH', [a >> 8 for a in dy])):
    S(k, v)

PA = len(d)
S('PALS', [0] * 64)

# Per-Position Wall Distance Tables (128 bytes/position, PRG Banks 110..121) for per-column Z-buffer & AI LOS!
assert -(-len(C) // 64) <= B_SPR - B_DEP
for i, q in enumerate(W['depth']):
    putp(B_DEP + i // 64, i % 64 * 128, bytes(np.clip(q / 8, 1, 255).astype(np.uint8)))

# Copy Bank-63 DOOM Status Bar + Doomguy Face + Digits into ALL 4 CHR Zones (always visible regardless of $5130!)
Z1 = 16384
H = U['hud']
for z in (0, Z1, 2 * Q, 3 * Q):
    putc(z + 63 * 256, H['tiles'])
    putc(z + 63 * 256 + 200, H['digits'])

# Pack 5-Scale E1M1 Zombieman (0..99) + Imp (100..199) + Fireball (200..209) + Dark Gunmetal Shotgun (210..213) into Zone 1!
for i, (m, t) in enumerate(U['mon']):
    putc(Z1 + i * 128, t)
gb = [210, 212]
assert len(U['mon']) * 2 <= 210
for b, (g_, x_, t_) in zip(gb, [q[:3] for q in U['gun']]):
    putc(Z1 + b * 64, t_)

# Pack Column-Form Sprite Layouts into PRG Bank 122
e = bytearray()


def ml(m):
    a = 0x8000 + len(e)
    e.append(len(m))
    for dx_, col in m:
        e.extend((dx_ & 255, len(col)))
        for y, t, p in col:
            e.extend((y & 255, t, p))
    assert len(e) - (a - 0x8000) < 256
    return a


ma = [ml(m) for m, t in U['mon']]
ga = [ml(q[0]) for q in U['gun']]
ca = [ml(q[1]) for q in U['gun']]
fa = ml(U['gun'][1][3])
putp(B_SPR, 0, e)
print('DOOM v12 sprite lists:', len(e), 'bytes')

for k, v in (
    ('MONL', ma), ('MONH', [a >> 8 for a in ma]),
    ('GUNL', ga), ('GUNH', [a >> 8 for a in ga]),
    ('GUNB', gb), ('FLL', [fa]), ('FLH', [fa >> 8]),
    ('CRL', ca), ('CRH', [a >> 8 for a in ca]),
):
    S(k, v)

dd = [max(1, i) * 8 for i in range(256)]
sc = U['scales']
S('SIZET', [min(range(len(sc)), key=lambda j: abs(math.log(sc[j] * q / 163))) for q in dd])
S('FOOT',  [min(160, round(84 + 41 * 163 / q)) for q in dd])
S('BOLTY', [min(130, round(84 + 8 * 163 / q)) for q in dd])
S('HALFW', [round(20 * s + 4) for s in sc])
S('ATAN',  [round(math.atan(i / 256) * 512 / math.pi) for i in range(256)])
S('HYP',   [round((math.sqrt(1 + (i / 256) ** 2) - 1) * 256) for i in range(256)])
S('DX8',   [round(16 * math.cos(i * math.pi / 64)) for i in range(128)])
S('DY8',   [round(-16 * math.sin(i * math.pi / 64)) for i in range(128)])

# 6 Iconic Real E1M1 Imp Spawn Spots (Blue Carpet Pillars, Armor Stairs, Computer Room, Nukage Bridge, Courtyard, Exit)!
SPOT = W['spots']
assert all(s in C for s in SPOT), [s for s in SPOT if s not in C]
S('SPX', [s[0] for s in SPOT])
S('SPY', [s[1] for s in SPOT])

# Explicit HUDX order matching combat.s .zp (X=0: hp/HEALTH, X=1: ammo/AMMO, X=2: kills/KILLS)!
HX = [H['lay']['HEALTH'][0], H['lay']['AMMO'][0], H['lay']['KILLS'][0]]
S('HUDX',  [q for q in HX])
S('HUDNT', H['nt'].ravel())
S('HUDEX', H['ex'].ravel())  # Preserves Doomguy Face STFST01 + HEALTH/AMMO/KILLS Pal 1 warm amber!
S('BOBX',  [128, 129, 131, 132, 132, 131, 129, 128])
S('SPALS', [x for p in U['pals'] for x in p])

# 4 Gameplay BG Palette Sets: Normal, Hurt-Red, Muzzle-Flash Brightened, Death Dark-Red!
up = lambda c: {0x0F: 0x0F, 0x2D: 0x00, 0x00: 0x10, 0x10: 0x20, 0x3D: 0x20}.get(c, c + 0x10 if c < 0x20 else 0x30)
red = lambda c: 0x0F if c == 0x0F else 0x06 if NES[c].mean() < 85 else 0x16 if NES[c].mean() < 130 else 0x26
base = [x for p in W['pal'] for x in p]
dk = [0x0F if c == 0x0F else 0x06 if NES[c].mean() < 130 else 0x16 for c in base]
i0 = sym['PALS']
assert i0 == 0xC000 + PA
d[PA:PA + 64] = bytes(base + [red(c) for c in base] + [up(c) for c in base] + dk)
putp(B_DAT, 0, d)
print('DOOM v12 data bank:', len(d), 'bytes')

# Generate unrolled column/view copy macros for eng.s
R = range(22)
L = lambda r: 0x8000 + r * PER
rep = dict(
    COLCOPY=''.join(f' lda {L(r)},x\n sta {0x6620 + r}\n lda {L(22 + r)},x\n sta {0x6640 + r}\n' for r in R),
    VIEWCOPY=''.join(f' lda {L(r)},x\n sta {0x6000 + r * 32},y\n lda {L(22 + r)},x\n sta {0x6300 + r * 32},y\n' for r in R),
    EXCOL=''.join(f' lda {0x6640 + r}\n sta {0x5C00 + r * 32},y\n' for r in R),
    NTCOL=''.join(f' lda {0x6620 + r}\n sta $2007\n' for r in R),
)

# Pack Real 1993 DOOM1.WAD TITLEPIC into Zone 1 + PRG Bank 93
t0, t1, t2 = T['base']
assert t0 == (gb[1] + 2) * 64
for a_t, q_t in ((t0, T['spr']), (t1, T['txt']), (t2, T['pic'])):
    putc(Z1 + a_t, q_t)
putp(B_TIT, 0, T['nt'].tobytes() + bytes(64) + T['ex'].tobytes() +
     bytes([x for p in T['pal'] for x in p] + T['spal'] * 4 + [0] * 32))
r, k, m_, x_ = T['press']
sym.update(B_MUS=B_MUS, B_TIT=B_TIT, T_SPRB=t0 // 64, TXT=x_, TLEN=m_, TPOS=(r * 32 + k) & 255)
assert r // 8 == 3

# Assemble Main Engine + Combat + Title (PRG Bank 127 @ $E000-$FFFF)
src = open('eng.s').read() + open('combat.s').read() + open('title.s').read()
for k_, v_ in rep.items():
    assert src.count(k_ + '\n') == 1, k_
    src = src.replace(k_ + '\n', v_)
A = Asm(sym)
code = A.run(src, 0xE000, 0x1FFA)
putp(B_MAIN, 0, code + struct.pack('<3H', A.sym['nmi'], A.sym['reset'], A.sym['irq']))

# Assemble 6-Channel 'At Doom's Gate' Music Player + Data (PRG Bank 92 @ $A000)
mus, ms, k_p = music.pack(0xA200)
PL = Asm({**A.sym, **ms})
putp(B_MUS, 0, PL.run(open('player.s').read(), 0xA000, 0x200) + mus)
print('DOOM v12 music:', len(mus), 'bytes; player:', PL.used, 'bytes')

# Write iNES Mapper 5 (1 MB PRG + 1 MB CHR + 8 KB WRAM) ROM!
hdr = b'NES\x1a' + bytes((NB // 2, 128, 0x50, 0, 1)) + bytes(7)
out_rom = '../doom_v12_mmc5.nes'
open(out_rom, 'wb').write(hdr + prg + chr_)
pickle.dump(A.sym, open('../out/sym.pkl', 'wb'))
print(f'SUCCESS! Built {out_rom} (2 MB stock MMC5: code={A.used}B, zp={A.zp}B, slices={n}, positions={len(C)}, grid={GW}x{GH})')
