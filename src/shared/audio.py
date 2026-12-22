"""Original CINDERVAULT score + sound effects, as data for the in-game driver.
Song = 128 rows x 5 channels: pulse1, pulse2, triangle, MMC5 pulse, drums.  0 hold, 1 off, n>=2 note (n-2 = semitones above A1)."""
import numpy as np
CPU = 1789773
def period(n, div=16): return int(round(CPU / (div * 55.0 * 2 ** (n / 12)) - 1))
PER = [min(2047, max(8, period(n))) for n in range(72)]
TRI = [min(2047, max(2, period(n, 32))) for n in range(72)]
K, S, H, O = 1, 2, 3, 4   # kick snare hat open-hat
def song(speed, root, prog, bassline, arpf, leadf, drumf, vols):
    """prog: 8 chords of (semitone offset, minor?) each lasting 16 rows"""
    R = np.zeros((128, 5), np.uint8)
    for r in range(128):
        o, q = prog[r // 16]; b = r % 16; tri = (0, 3 if q else 4, 7, 12)
        x = bassline(b, r); R[r, 2] = 0 if x is None else 1 if x < 0 else 2 + root + o + x
        x = arpf(b, r, tri); R[r, 0] = 0 if x is None else 1 if x < 0 else 2 + root + 24 + o + x
        x = leadf(r); R[r, 1] = 0 if x is None else 1 if x < 0 else 2 + root + 24 + x
        R[r, 3] = (2 + root + 12 + o + (0 if (r // 4) % 2 == 0 else 7)) if r % 4 == 0 else 0
        R[r, 4] = drumf(b, r)
    return speed, vols, R
def lead(phr):   # list of (row, semitone)
    d = dict(phr); return lambda r: d.get(r)
def songs():
    L = []
    # title: slow, vast, D-phrygian feel
    L.append(song(9, 5, [(0,1),(0,1),(1,0),(1,0),(-2,1),(-2,1),(-4,0),(-5,1)], lambda b, r: 0 if b == 0 else 12 if b == 10 else None,
        lambda b, r, t: t[(0, 1, 2, 3, 2, 1)[(b // 2) % 6]] if b % 2 == 0 else None,
        lead([(0,12),(12,15),(16,13),(28,12),(32,17),(48,13),(56,8),(64,10),(76,13),(80,12),(92,5),(96,8),(108,12),(112,7),(120,11)]),
        lambda b, r: K if b == 0 else H if b in (8, 12) else S if r % 64 == 60 else 0, (0x86, 0x47, 0x43)))
    # act 1: cold machine pulse
    L.append(song(6, 7, [(0,1),(0,1),(3,0),(-2,0),(0,1),(0,1),(-4,0),(-5,1)], lambda b, r: (0, None, 0, 12, None, 0, None, 10)[b % 8],
        lambda b, r, t: (t[0], t[2], t[3], t[1])[b % 4] + (12 if b >= 12 else 0) if r % 2 == 0 or r >= 64 else None,
        lead([(8,12),(14,15),(20,14),(24,10),(40,7),(46,10),(52,12),(56,15),(64,19),(72,17),(78,15),(84,12),(90,14),(96,15),(104,8),(112,7),(118,11),(124,2)]),
        lambda b, r: K if b in (0, 6, 8) else S if b in (4, 12) else H if b % 2 == 0 else 0, (0x45, 0x86, 0x42)))
    # act 2: hammer rhythm
    L.append(song(5, 2, [(0,1),(0,1),(1,0),(0,1),(5,1),(5,1),(1,0),(-1,0)], lambda b, r: (0, 0, 12, 0, 1, 0, 12, 13)[b % 8],
        lambda b, r, t: (t[0], None, t[0], t[2], None, t[0], t[3], None)[b % 8],
        lead([(0,24),(6,25),(12,24),(16,19),(28,20),(32,22),(38,20),(44,19),(48,13),(64,17),(70,20),(76,24),(80,25),(92,24),(96,20),(102,19),(108,17),(112,23),(120,20)]),
        lambda b, r: (K, H, H, K, S, H, K, H, K, H, K, H, S, H, H, S if r % 64 > 48 else H)[b], (0x05, 0x46, 0x03)))
    # act 3: glassy choir
    L.append(song(7, 8, [(0,1),(-4,0),(3,0),(-2,0),(0,1),(5,1),(-4,0),(7,0)], lambda b, r: 0 if b == 0 else 7 if b == 6 else 12 if b == 11 else None,
        lambda b, r, t: (t[0], t[1], t[2], t[3], t[2], t[1], t[2], t[3])[b % 8] + 12,
        lead([(0,7),(8,12),(16,15),(24,14),(32,15),(44,19),(48,17),(56,14),(64,12),(72,15),(80,20),(92,17),(96,15),(104,12),(112,14),(120,11)]),
        lambda b, r: K if b in (0, 10) else S if b == 8 else H if b % 4 == 2 else 0, (0x84, 0x86, 0x43)))
    # boss
    L.append(song(4, 5, [(0,1),(0,1),(1,0),(1,0),(0,1),(3,0),(6,0),(5,0)], lambda b, r: (0, 12, 0, 0, 12, 0, 1, 13)[b % 8],
        lambda b, r, t: (t[0], t[0], t[1], t[0], t[2], t[0], t[1], t[3])[b % 8],
        lead([(0,24),(4,23),(8,24),(16,27),(24,24),(32,25),(36,24),(40,25),(48,28),(56,25),(64,24),(68,27),(72,30),(80,27),(88,22),(96,30),(104,24),(112,29),(116,28),(120,26),(124,25)]),
        lambda b, r: (K, H, K, H, S, H, K, K, H, K, K, H, S, H, S, H)[b], (0x46, 0x87, 0x03)))
    return L
# sfx: list of (mmc5 pulse vol/duty, period, noise vol, noise period)
def sfx():
    F = []
    F.append([(0x9F, 180 + i * i * 22, max(0, 15 - i), min(15, 3 + i)) for i in range(12)])                       # 0 rivet
    F.append([(0x5D - i // 2, 90 + (i % 3) * 45 + i * 8, max(0, 8 - i), 1) for i in range(10)])                    # 1 arc lance
    F.append([(0x9C - i, 500 + (i & 1) * 160 + i * 20, 10 - i, 9) for i in range(8)])                              # 2 enemy hurt
    F.append([(0x1F - i // 2, 260 + i * 50 + (i % 4) * 70, max(0, 15 - i // 2), 6 + i // 4) for i in range(28)])   # 3 enemy die
    F.append([(0x57 + i // 4, 1500 - i * 48, i // 3, 12 - i // 3) for i in range(28)])                             # 4 materialise
    F.append([(0x9F - i, 900 + i * 40, 15 - i, 13) for i in range(14)])                                            # 5 player hurt
    F.append([(0x9A, [213, 169, 142, 106][i // 4], 0, 0) for i in range(16)] + [(0x98 - i, 106, 0, 0) for i in range(8)])  # 6 pickup
    F.append([(0x16, 1200 + (i & 3) * 120 - i * 6, 6 + (i & 1), 14) for i in range(40)])                           # 7 vault door
    F.append([(0x5B - i // 2, 300 - i * 12, 5, 2) for i in range(10)])                                             # 8 ward block
    F.append([(0x1C, 700 - i * 14 + (i & 3) * 90, 8, 10 - i // 5) for i in range(22)])                             # 9 bolt launch
    F.append([(0x9F, 300 + i * 26 + (i * 97) % 300, 15 - i // 7, 8 + (i % 6)) for i in range(90)])                 # 10 boss death
    return F
def dpcm():
    """synthesised kick & snare -> 1-bit delta"""
    sr = 33144.; r = np.random.default_rng(3); out = []
    t = np.arange(int(sr * .11)) / sr; k = np.sin(2 * np.pi * (48 * t + 9 * (1 - np.exp(-t * 34)))) * np.exp(-t * 17) * 58
    t2 = np.arange(int(sr * .10)) / sr; s = (np.sin(2 * np.pi * 185 * t2) * 24 * np.exp(-t2 * 26) + np.convolve(r.normal(0, 38, len(t2)), [.3, .4, .3], 'same') * np.exp(-t2 * 30))
    for w in (k, s):
        n = ((len(w) // 8) // 16) * 16 + 1; lv = 0; bits = []
        for i in range(n * 8):
            b = (w[i] if i < len(w) else 0) > lv; lv += 2 if b else -2; lv = max(-60, min(60, lv)); bits.append(b)
        out.append(np.packbits(np.array(bits, np.uint8), bitorder='little').tobytes())
    return out
