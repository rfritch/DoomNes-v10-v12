"""Test-ROM features (DOOM_LOOK=test): linear-light dither, 3/5-frame walks, 5 monster sizes + 4 walk + 3 fall frames, stepping back."""
import os, numpy as np, codec
from codec import NES, GRID, lin
ON = os.environ.get('DOOM_LOOK') == 'test'
MB = 230                    # 1 KB sprite banks 230-251 of zone k hold monster k
LIM = {0: 14720, 1: 14720, 2: 14720, 3: 12800}; LONG = 400
WALK, FALL = ('ABCD',) * 3, ('HJL', 'HJL', 'IKM'); HIT = 'FFG'
SC = (.52, .70, .92, 1.15, 1.42); DIM = ((24, 32), (32, 48), (40, 64), (48, 80), (56, 96)); NEAR = (0, 0, 2, 2, 4)
tol = lambda c: (np.asarray(c, np.float32) / 255.) ** 2.2
tog = lambda c: np.clip(c, 0, 1) ** (1 / 2.2) * 255.
class Lut:                  # like codec.Lut, but dots mix the way light does
    def __init__(s, sub, pen=.13):
        P = NES[list(sub)]; g = lin(P); T = tol(P); C = []; I = []
        for a, b in codec.PAIRS:
            c = ((g[a] - g[b]) ** 2 * (1, .6, .6)).sum()
            for l in range(9):
                f = l / 8; C.append(np.append(lin(tog(T[a] * (1 - f) + T[b] * f)), pen * c * f * (1 - f) * 4)); I.append((a, b, l))
        C = np.array(C, np.float32); I = np.array(I, np.uint8); e = ((GRID[:, None] - C[None, :, :3]) ** 2 * np.array([1, 3, 3], np.float32)).sum(-1) + C[None, :, 3]; k = e.argmin(1)
        s.a, s.b, s.l = I[k].T; s.e = e[np.arange(len(k)), k].astype(np.float32)
def feats(pat, pi, pals):
    P = NES[np.array(pals)]; c = tol(P)[pi[:, None, None], pat]; y = lin(P)[..., 0][pi[:, None, None], pat]
    lo = c.reshape(-1, 4, 2, 4, 2, 3).mean((2, 4)); v = lo.reshape(-1, 2, 2, 2, 2, 3).mean((2, 4)); n = len(pat)
    return np.concatenate([lin(tog(lo)).reshape(n, -1), lin(tog(v)).reshape(n, -1) * 2, y.reshape(n, -1) * .22, np.eye(4, dtype=np.float32)[pi] * .3], 1).astype(np.float32)
def monsters(place, nm, q3, Bank, MON, FX, IT, G):
    R = {}
    for k, base in enumerate(('POSS', 'SPOS', 'TROO')):
        def add(bk, f, i):
            (w, h), s = DIM[i], SC[i]; return bk.meta(q3(place([nm(base, f)], w, h, w / 2, h - 2, s), [MON[k], FX], [1, 2], .15), w // 2, h - 2)
        T = [[None] * 5 for _ in range(8)]; D = [None] * 11; cnt = []
        for f in range(4):
            a, b = Bank(0, 2), Bank(2, 2); hit = {i: add(b, HIT[k], i) for i in (0, 2, 4)}; T[4] = [hit[i] for i in NEAR]
            for i in (0, 1, 2, 4): T[f][i] = add(a, WALK[k][f], i)
            T[f][3] = add(b, WALK[k][f], 3); D[f], D[4 + f] = a.data(), b.data(); cnt += [len(a.o), len(b.o)]
        for d in range(3):
            c = Bank(4, 2)
            bar = [c.meta(q3(place(['BAR1A0'], w, h, w / 2, h, s, gain=1.4), [IT, G, FX], [3, 0, 2], .1), w // 2, h) for w, h, s in ((16, 32, .55), (24, 32, .92))]
            m = {i: add(c, FALL[k][d], i) for i in (0, 2, 4)}; T[5 + d] = [m[i] for i in NEAR]; D[8 + d] = c.data(); cnt.append(len(c.o))
        R[k] = dict(tab=T, data=D, bar=bar); print(base, 'objects per bank (max 64)', cnt)
    assert R[0]['bar'] == R[1]['bar'] == R[2]['bar']; return R
def patch(s):
    def r(a, b):
        nonlocal s; assert s.count(a) == 1, (s.count(a), a); s = s.replace(a, b)
    r('.zp bkd5, br_on 2', '.zp e_vs 3, back, bkx, bkd5, br_on 2')
    # --- banks: monster k lives in zone k
    r('@norm: lda #3\n sta $5130\n lda bkw', '@norm: lda kind\n sta $5130\n lda bkw')
    r(' sta $5125\n lda bkf\n', ' sta $5125\n lda #3\n sta $5130\n lda bkf\n')
    i = s.index('setkind: lda kind'); j = s.index(' jmp setspal', i)
    s = s[:i] + f'setkind: lda #{MB}\n sta bkw\n lda #{MB+8}\n sta bka\n lda #{MB+16}\n sta bkd\n lda #{MB+17}\n sta bkd5\n' + s[j:]
    r(' and #1\n sta anim\n', ' and #3\n sta anim\n')
    i = s.index(' lda kind             ; walk cycle bank'); j = s.index(' ldx #2\n@l: lda e_on,x', i)
    s = s[:i] + f' lda anim             ; walk cycle banks\n asl a\n clc\n adc #{MB}\n sta bkw\n adc #8\n sta bka\n' + s[j:]
    # --- drawn size glides towards the logical one
    r('@vis: jsr enx\n ldy e_sz,x\n lda feety,y\n', '''@vis: jsr enx
 lda frame
 and #7
 bne @gl
 lda e_sz,x
 asl a
 cmp e_vs,x
 beq @gl
 inc e_vs,x
@gl: ldy e_vs,x
 lda feety,y
''')
    r('feety: .byte 115,129,152', 'feety: .byte 115,121,129,140,152'); r('mul12: .byte 0,12,24', 'mul12: .byte 0,40,80')
    r('@ok: tya\n sta e_sz,x\n', '@ok: tya\n sta e_sz,x\n asl a\n sta e_vs,x\n')
    i = s.index('@att: lda #2\n bne @go\n@die2:'); j = s.index(' asl a\n tay\n lda MTAB,y', i)
    s = s[:i] + f'''@att: lda #4
 bne @go
@die2: lda frame
 and #2
 bne @r
 lda #4
 bne @go
@die: lda e_tm,x       ; three falling frames, the last one drawn picks the bank
 ldy #0
 cmp #21
 bcs @d
 iny
 cmp #12
 bcs @d
 iny
@d: tya
 asl a
 adc #{MB+16}
 sta bkd
 ora #1
 sta bkd5
 tya
 clc
 adc #5
@go: sta t0
 asl a
 asl a
 adc t0
 ldy kind
 clc
 adc mul12,y
 clc
 adc e_vs,x
''' + s[j:]
    # --- stepping back
    r('facing: lda angh\n', 'facing: lda #0\nfacex: sta bkx\n lda angh\n')
    i = s.index('facex:'); j = s.index(' sta t3\n', i); s = s[:j] + ' eor bkx\n' + s[j:]
    r(' lda pad\n and #8\n beq @nw\n lda #0\n sta vel', ' lda pad\n and #12\n beq @nw\n and #4\n asl a\n asl a\n asl a\n asl a\n sta back\n lda #0\n sta vel')
    r('deny: tax\n lda padn\n and #8', 'deny: tax\n lda padn\n and #12')
    r('@it: jsr facing\n cmp #$FF\n beq @no\n cmp #$FE\n bne @edge\n', '@it: lda back\n jsr facex\n cmp #$FF\n beq @no\n cmp #$FE\n bne @edge\n lda back\n bne @no\n')
    r(' asl a\n rol tgt\n sta tgtl\n lda #1\n sta autow\n', ' asl a\n rol tgt\n sta tgtl\n lda back\n beq @fw\n lda tgt\n eor #2\n sta tgt\n@fw: lda #1\n sta autow\n')
    r(' ldx wedge\n lda DOORF,x\n beq @nodoor\n', ' ldx wedge\n lda back\n bne @bk\n lda DOORF,x\n beq @nodoor\n')
    i = s.index(' lda wstep\n bne @np\n lda fzone'); j = s.index(' jsr streamend\n lda node\n sta pbank', i)
    s = s[:i] + ''' lda wstep
 bne @np
 jsr newpal
@np: ldx wedge
 lda wstep
 cmp EDGEN,x        ; short walks skip to the arrival view
 bcc @nx
 cmp #5
 beq @fin
 lda #4
@nx: adc #1
 bcc @l
@bk: lda EDGETO,x
 sta node
 txa
 eor #1
 sta wedge
 asl a
 adc wedge
 asl a
 sta wbase
 ldx wedge
 lda EDGEN,x
@bl: sta wstep
 clc
 adc wbase
 jsr stream
 dec wstep
 lda wstep
 bpl @bl
 jsr streamend
 ldx node
 lda NODEZ,x
 sta fzone
 ldx wedge
 lda BACKF,x
 jsr stream
 jsr newpal
@fin:
''' + s[j:]
    r('dwait: ldx #12', '''newpal: lda fzone     ; new palette lands on the same vblank as the page flip
 cmp act
 beq @r
 sta act
 lda #$FF
 sta palold
 lda #0
 jmp setpal
@r: rts
dwait: ldx #12''')
    return s
