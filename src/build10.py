"""Links WAD-derived art + engine into doom_v10.nes (MMC5, 512K PRG + 1M CHR)."""
import sys, os, pickle, struct, runpy, numpy as np
D = os.path.dirname(os.path.abspath(__file__)); os.chdir(D); B = os.path.join(D, '..', os.environ.get('DOOM_BUILD', 'build'))
sys.path.insert(0, r'D:\RetroGameIdeas\nes_v10_cindervault\src')
sys.path.insert(0, r'D:\RetroGameIdeas\nes_doom_rail')
from codec import *
from asm import Asm
import audio, art, test10
from routes import *
runpy.run_path('mkgame.py')
W = pickle.load(open(B + '/world.pkl', 'rb')); U = pickle.load(open(B + '/ui.pkl', 'rb')); Z, E, NN = W['zones'], W['edges'], len(NODES)
for i in range(len(art.CHARS)): U['hud']['tiles'][i] = np.roll(U['hud']['tiles'][i], 1, 0)      # keep text clear of the raster split
prg = bytearray(b'\xff' * (512 * 1024)); chr_ = bytearray(1024 * 1024)
BANKS = dict(B_FRM=17, B_NTC=60, B_EXC=61, B_SPR=59, B_SND=62, B_MAIN=63); F_START, F_TITLE = 192, 193; SPRB = 212
def putp(bank, off, data): assert off + len(data) <= 8192, (bank, len(data)); prg[bank*8192+off:bank*8192+off+len(data)] = data
def putc(zone, tile, pats): d = planar(pats).tobytes(); o = zone * 262144 + tile * 16; chr_[o:o+len(d)] = d
def cell(ix, pk, base=0): t = ix + base; return (t & 255).astype(np.uint8), ((t >> 8) | (pk.astype(np.int32) << 6)).astype(np.uint8)
def frame(n, nt, ex): b = np.concatenate([nt, ex]); o = (17 + n // 5) * 8192 + n % 5; prg[o:o + 5 * 1408:5] = b.tobytes()
def rot(c): return lambda x: x.reshape(22, 32)[:, (np.arange(32) - c) % 32].ravel()      # screen column -> nametable column
def win(n, c): return [x.reshape(22, 128)[:, (np.arange(32) + c) % 128].ravel() for x in Z[ZONE[n]]['pano'][n]]
for z in range(4):
    putc(z, 0, Z[z]['chr']); putc(z, 63 * 256, np.array(U['hud']['tiles']))
    for n, (ix, pk) in Z[z]['pano'].items(): nt, ex = cell(ix, pk); putp(n, 0, nt.tobytes()); putp(n, 0xB00, ex.tobytes())
for e, (a, b, c) in enumerate(E):
    for s in range(6):
        if s == 5 or (e, s) in Z[ZONE[b]]['move']: frame(e * 6 + s, *map(rot(c), cell(*(Z[ZONE[b]]['move'][e, s] if s < 5 else win(b, c)))))
if test10.ON:      # arrival views for stepping back sit in the slots short walks leave empty
    NSTEP = [max(s for s in range(5) if (e, s) in Z[ZONE[b]]['move']) for e, (a, b, c) in enumerate(E)]; free = [e * 6 + s for e, n in enumerate(NSTEP) if n == 2 for s in (3, 4)]; BACKF = free[:len(E)]
    assert len(BACKF) == len(E) and all(E[e ^ 1][:2] == (b, a) and (E[e ^ 1][2] - c) % 128 == 64 for e, (a, b, c) in enumerate(E)); print('short walks', NSTEP.count(2), 'of', len(E))
    for e, (a, b, c) in enumerate(E): frame(BACKF[e], *map(rot(c), cell(*win(a, c))))
for i, e in enumerate(W['doors']):
    for s in (0, 1): frame(194 + i * 2 + s, *map(rot(E[e][2]), cell(*Z[ZONE[E[e][0]]]['door'][e, s])))
assert 194 + 2 * len(W['doors']) <= 210
C0 = E[0][2]; frame(F_START, *map(rot(C0), cell(*win(0, C0)))); TB = 50 * 256; T = U['title']
putc(3, TB, T['chr'][:0] if 0 else np.unique(T['chr'].reshape(-1, 64), axis=0).reshape(-1, 8, 8)); uq, inv = np.unique(T['chr'].reshape(-1, 64), axis=0, return_inverse=True)
assert len(uq) <= 768 and len(Z[3]['chr']) <= TB, len(uq); frame(F_TITLE, *cell(inv.ravel().astype(np.int32), T['pi'], TB)); putc(3, 62 * 256, np.array(T['ptiles']))
def pc(k, d): o = 3 * 262144 + (SPRB + k) * 1024; chr_[o:o+len(d)] = d
if test10.ON:
    for k, q in U['mon5'].items():
        assert len(Z[k]['chr']) <= test10.MB * 64
        for i, d in enumerate(q['data']): o = k * 262144 + (test10.MB + i * 2) * 1024; chr_[o:o+len(d)] = d
    U['bar'] = U['mon5'][0]['bar']
else:
    for (k, p), (ms, d) in U['mon'].items(): pc((k * 4 + p) * 2, d)
for i, q in enumerate(U['gun']): pc(24 + i, q[2])
for i, q in enumerate(U['fxchr']): pc(30 + i, q)
pc(35, U['itemchr'])
c = bytearray()
for i in range(704):
    c += struct.pack('<BHBH', 0xB9, 0x8000 + 5 * i, 0x8D, 0x2007)
    if i % 176 == 175: c.append(0x60)
sym = dict(BANKS, F_TITLE=F_TITLE, F_START=F_START, SPRB=SPRB, EXBLAST=0xA000, A_START=C0 * 8, **{f'NTC{i}': 0xA000 + i * 1057 for i in range(4)}); putp(60, 0, c)
putp(61, 0, b''.join(struct.pack('<BHBH', 0xB9, 0x8000 + 5 * (704 + i), 0x8D, 0x5C00 + i) for i in range(704)) + b'\x60')
d = bytearray()
def ml(m):
    a = 0xA000 + len(d); d.append(len(m))
    for o in m: d.extend(o)
    return a
pm = [ml(m) for k in range(3) for t in U['mon5'][k]['tab'] for m in t] if test10.ON else [ml(U['mon'][k, p][0][z]) for k in range(3) for p in range(4) for z in range(3)]; gm = [ml(q[0]) for q in U['gun']]; fm = [ml(q[1]) for q in U['gun']]
bt = [ml(U['fx'][k]) for k in ('bolt0', 'bolt1', 'bolt2', 'boom')]; im = [ml(m) for m in U['item']]
for k in ('cross', 'face', 'left', 'right', 'ahead'): sym['M_' + k.upper()] = ml(U['fx'][k])
for n, t in (('MTAB', pm), ('GUNTAB', gm), ('FLTAB', fm), ('BOLTTAB', bt), ('ITEMTAB', im), ('BARTAB', [ml(m) for m in U['bar']])): sym[n] = 0xA000 + len(d); d += struct.pack(f'<{len(t)}H', *t)
putp(59, 0, d); print('sprite tables', len(d))
s = bytearray()
def S(n): sym[n] = 0xC000 + len(s)
from wad_renderer import WadFile
wad = WadFile(r'D:\RetroGameIdeas\assets\doom1.wad')
def dmc(lump, secs, rate):       # WAD sound effect -> 1-bit delta samples
    r = wad.get_lump(lump); sr = struct.unpack_from('<H', r, 2)[0]; x = np.frombuffer(r[8:], np.uint8).astype(float) - 128; hz = {15: 33144., 12: 21307., 10: 16884., 8: 14090.}[rate]
    n = int(min(secs, len(x) / sr) * hz); y = np.interp(np.arange(n) / hz * sr, np.arange(len(x)), x); y *= 58 / np.abs(y).max(); y *= np.minimum(1, np.linspace(6, 0, n)); lv = 0; b = []
    for i in range((n // 128 * 16 + 1) * 8): u = (y[i] if i < n else 0) > lv; lv = max(-60, min(60, lv + (2 if u else -2))); b.append(u)
    return np.packbits(np.array(b, np.uint8), bitorder='little').tobytes()
K = audio.dpcm(); smp = [('DP_K', 'DL_K', K[0], 0), ('DP_S', 'DL_S', K[1], 0)] + [(f'SA_{i}', f'SL_{i}', dmc(l, t, r), r) for i, (l, t, r) in enumerate((('DSPISTOL', .28, 10), ('DSSHOTGN', .45, 10), ('DSPODTH1', .42, 10)))]
for n, l, w, r in smp:
    s += b'\x55' * (-len(s) % 64); sym[n] = len(s) // 64; sym[l] = (len(w) - 1) // 16; s += w
    if r: sym['SR_' + n[-1]] = r
print('samples', len(s)); s += bytes(-len(s) % 256); S('CLEAR'); s += W['clear'].tobytes(); H = U['hud']
S('HUDNT'); s += H['nt'].astype(np.uint8).tobytes(); S('HUDEXT'); s += (63 | (H['pal'] << 6)).astype(np.uint8).tobytes(); S('TITNT'); s += T['pnt'].astype(np.uint8).tobytes()
# level music: the note table from the v1 rail builder, read straight from that file
import ast
v1 = next(ast.literal_eval(q.value) for q in ast.parse(open(r'D:\RetroGameIdeas\nes_doom_rail\playable_rom_builder.py', encoding='utf-8').read()).body if isinstance(q, ast.Assign) and getattr(q.targets[0], 'id', '') == 'E1M1_NOTES')
raw = sorted(set(v1)); base1 = 2 + len(audio.PER); song1 = np.zeros((128, 5), np.uint8)
for i in range(128): song1[i, 1] = song1[i, 2] = base1 + raw.index(v1[i % len(v1)])      # pulse 2 + triangle, as in v1
for n, t in (('PER', audio.PER + raw), ('TRI', audio.TRI + raw)):
    S(n + 'LO'); s += bytes(x & 255 for x in t); S(n + 'HI'); s += bytes(x >> 8 for x in t)
st = [0xC000 + len(s)] * 2; s += song1.tobytes(); vo = bytes((8, 0x40, 0x49, 0x40)) * 2
S('SONGTAB'); s += struct.pack('<2H', *st); S('SONGVOL'); s += vo; sf = []
for f in audio.sfx(): sf.append(0xC000 + len(s)); f = f[:26]; s += b''.join(bytes((a & 255, p & 255, p >> 8, max(0, nv), q & 15)) for a, p, nv, q in f) + b'\xff'
S('SFXTAB'); s += struct.pack(f'<{len(sf)}H', *sf)

if test10.ON: S('EDGEN'); s += bytes(NSTEP); S('BACKF'); s += bytes(BACKF)
print('data bank', len(s)); putp(62, 0, s)
lum = lambda c: float(NES[c] @ np.array([.3, .59, .11])); pals = [Z[z]['pal'] for z in range(4)] + [T['pal']]; m = bytearray(); lab = {}
def dark(c, n):
    for _ in range(n): c = 0x0F if c < 0x10 or c in (0x1D, 0x2D, 0x0F) else c - 0x10
    return c
def up(c): return {0x0F: 0x0F, 0x2D: 0x10, 0x3D: 0x20, 0x00: 0x10, 0x10: 0x20}.get(c, c if c >= 0x20 else c + 0x10)
def tint(c, r): l = lum(c); return 0x0F if l < 12 else r[0] if l < 60 else r[1] if l < 125 else r[2]
def Q(n): lab[n] = len(m)
Q('PALS')
for p in pals:
    f = [int(c) for q in p for c in q]
    for v in (f, [up(c) for c in f], f, [tint(c, (0x06, 0x16, 0x26)) for c in f], [dark(c, 1) for c in f], [dark(c, 2) for c in f], [dark(c, 3) for c in f], [15] * 16): m += bytes(v)
Q('SPALS')
for p in U['pals']: m += bytes(p)
Q('DIGT')
for x in H['dig']: m += bytes(x)
Q('LINKS')
for n in range(NN): l = [e for e, (a, b, c) in enumerate(E) if a == n] + ([0xFE] if n == 15 else []); m += bytes((l + [255] * 4)[:4]); assert len(l) <= 4
Q('EDGETO'); m += bytes(e[1] for e in E); sym['EXITC'] = 32; Q('EDGEC'); m += bytes(e[2] for e in E); Q('NODEZ'); m += bytes(ZONE); Q('ENC')
ENCT = ((0,0,0,0,255),(0,0,0,0,255),(0,1,0,0,2),(0,2,1,1,2),(0,2,1,1,3),(0,2,1,2,1),(0,3,0,0,2),(0,2,1,1,0),(0,2,1,1,255),(1,2,2,1,1),(2,1,0,2,2),(0,3,0,0,255),(1,2,0,0,1),(0,3,2,1,2),(1,2,2,2,1),(2,2,0,0,255),(1,2,1,1,0))
for e in ENCT: m += bytes(e)
Q('DOORF'); m += bytes(194 + 2 * W['doors'].index(e) if e in W['doors'] else 0 for e in range(len(E)))
Q('BARS')
for v in W['bars']:
    for p, s in (v + [None, None])[:2] and [(q if q else (0x3FF, 63)) for q in (v + [None, None])[:2]]: m += bytes((p & 255, p >> 8 | s << 2))
Q('SPWN'); hits = 0
for n, e in enumerate(ENCT):
    pool = {k: list(v) for k, v in W['spots'][n].items()}
    for k, c in ((e[0], e[1]), (e[2], e[3])):
        used = []; row = []
        for i in range(3):
            q = next((q for q in pool[k] if i < c and all(min((q[0] - u) % 64, (u - q[0]) % 64) > 1 for u in used)), None)
            if q: pool[k].remove(q); used.append(q[0]); row.append(q[0] | q[1] << 6); hits += 1
            else: row.append(255)
        m += bytes(row)
print('enemies on WAD spots', hits, 'of', sum(e[1] + e[3] for e in ENCT))
MS = ['E1M1 - HANGAR'] + [' '] * 5 + [' ', ' ', ' ', 'YOU DIED - PRESS START', 'PICKED UP THE ARMOR', 'YOU GOT THE SHOTGUN!', 'PAUSED', ' ', 'ALL CLEAR', 'PICKED UP A MEDIKIT', 'PICKED UP A CLIP', 'E1M1 FINISHED', 'E1M1 FINISHED - PRESS START']
Q('MSGS')
for t in MS: m += bytes(art.CHARS.index(c) for c in t[:30].center(30))
base = 0xFFFA - len(m); sym.update({k: base + v for k, v in lab.items()})
sym['TITLEEX'] = 62 | max(range(4), key=lambda i: lum(T['pal'][i][3])) << 6
sym.update({n: 0 for n in ('BART', 'ARRT')}); sym['Z_BOSS'] = 3
col = ''.join(f' lda $8000+{r*128},x\n sta $2007\n' for r in range(22)) + ''.join(f' lda $8B00+{r*128},x\n sta $5C00+{r*32},y\n' for r in range(22)); pal = ''.join(f' lda palbuf+{i}\n sta $2007\n' for i in range(32))
A = Asm(sym); code = A.run(open('doom_test.s' if test10.ON else 'doom.s').read().replace('COLCODE\n', col).replace('PALCODE\n', pal), 0xE000, base - 0xE000); print('code', A.used, 'free', base - 0xE000 - A.used, 'zp', A.zp, 'bss', hex(A.bss))
putp(63, 0, code + bytes(m) + struct.pack('<3H', A.sym['nmi'], A.sym['reset'], A.sym['irq']))
open(os.path.join(D, '..', os.environ.get('DOOM_ROM', 'doom_v10.nes')), 'wb').write(b'NES\x1a' + bytes((32, 128, 0x50, 0)) + bytes(8) + prg + chr_)
pickle.dump({k: v for k, v in A.sym.items() if '__' not in k}, open(B + '/sym.pkl', 'wb')); print('ok')
