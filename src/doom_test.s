; CINDERVAULT - main program (fixed bank $E000-$FFFF; music/tables bank at $C000)
; $8000 = room/frame data   $A000 = streaming code or sprite tables
.zp b8, bA, nmif, frame, vmode, phase, page, exreq, scrx, coldir, colreq, colpan, pbank, pzone
.zp fbank, fidx, p0 2, p1 2, p2 2, t0, t1, t2, t3, t4, t5, paldirty, mask
.zp pad, padp, padn, rng 2, qn, node, act, angl, angh, vel, dir, turnt, mode
.zp hp, ammo, ward, wardon, wpn, havearc, key, cool, gunfr, hurt, flash, shake, msgt, palid, palold
.zp cleared, wave, enck, live, spawnt, itemon, itemk, iteml, itemh, aimx, anim, posek, oamp, oamr, tgt
.zp e_on 3, e_hp 3, e_l 3, e_h 3, e_sz 3, e_tm 3, e_st 3, e_dr 3
.zp b_on 4, b_l 4, b_h 4, b_t 4, b_sp 4, b_y 4
.zp mus, mstep, mrow, mrp 2, mon, mage 5, sfxp 2, sfxon, noiseown, mvol 4, lasthi
.zp bosshp, bossst, bossfr, bossn, sx, sxh, sy, kind, strobe, cnt, attr, dead
.zp bkw, bka, bkd, bkg, oamleft, msgp 2, msgi, autow, wedge, bobi, rowp 2, nv, np, bkf, mt, wstep, wbase
.zp e_vs 3, back, bkx, bkd5, br_on 2, br_l 2, br_h 2, br_t 2, smpt, fzone, tgtl, itmt, kills, ammoa 2, hitf
.bss q_h 16, q_l 16, q_t 16, palbuf 32, done 20, brdone 20, dighp 1, digam 1, digwd 1, keys 1, lastthr 1, hpd 1, stat 1, idle 1
OAM = $200
Z_BOSS = 3


reset:
 sei
 cld
 ldx #$FF
 txs
 inx
 stx $2000
 stx $2001
 stx $4010
 lda #$40
 sta $4017
@v1: bit $2002
 bpl @v1
 lda #0
 tax
@clr: sta $00,x
 sta $100,x
 sta $200,x
 sta $300,x
 sta $400,x
 sta $500,x
 sta $600,x
 sta $700,x
 inx
 bne @clr
@v2: bit $2002
 bpl @v2
 lda #3
 sta $5100
 sta $5101
 lda #2
 sta $5102
 lda #1
 sta $5103
 lda #0
 sta $5113
 sta $5105
 sta $5200
 sta $5204
 lda #$80+B_SND
 sta $5116
 lda #$80+B_MAIN
 sta $5117
 lda #1
 sta $5104
 lda #3
 sta $5015
 lda #$0F
 sta $4015
 lda #$A7
 sta rng
 sta rng+1
 lda #$FF
 sta phase
 sta palold
 lda #3
 sta pzone
 lda #$A0
 sta $2000
 jmp title

; ---- banking -------------------------------------------------------------
set8: sta b8
 ora #$80
 sta $5114
 rts
setA: sta bA
 ora #$80
 sta $5115
 rts

; ---- interrupts ----------------------------------------------------------
irq: pha
 txa
 pha
 tya
 pha
 lda $5204
 lda $2002
 lda #0
 sta $2005
 sta $2005
 lda exreq
 beq @x
 lda #0
 sta exreq
 lda fbank
 ora #$80
 sta $5114
 lda #$80+B_EXC
 sta $5115
 ldy fidx
 jsr EXBLAST
 lda b8
 ora #$80
 sta $5114
 lda bA
 ora #$80
 sta $5115
@x: pla
 tay
 pla
 tax
 pla
 rti

nmi: pha
 txa
 pha
 tya
 pha
 lda #0
 sta $2003
 lda #2
 sta $4014
 lda $2002
 lda #$44
 sta $5105
 lda #3
 sta $5130
 lda bkg
 sta $5126
 lda pzone
 sta $5130
 ldx phase
 cpx #4
 bcs @nostr
 jsr nmistream
 jmp @tail
@nostr: bne @norm
 lda #$FF           ; phase 4: flip pages
 sta phase
 lda page
 eor #4
 sta page
 lda fzone
 sta pzone
@norm: lda kind
 sta $5130
 lda bkw
 sta $5120
 ora #1
 sta $5121
 lda bka
 sta $5122
 ora #1
 sta $5123
 lda bkd
 sta $5124
 lda bkd5
 sta $5125
 lda #3
 sta $5130
 lda bkf
 sta $5127
 lda pzone
 sta $5130
 lda colreq
 beq @nocol
 lda #0
 sta colreq
 jsr nmicol
@nocol: lda paldirty
 beq @nopal
 jsr nmipal
@nopal: lda qn
 beq @tail
 jsr nmiq
@tail: lda mask
 sta $2001
 lda #0
 ldx page
 beq @p0
 lda #$55
@p0: sta $5105
 lda #0
 sta $2006
 sta $2006
 lda scrx
 sta $2005
 lda #0
 sta $2005
 lda #$A0
 sta $2000
 lda #174
 sta $5203
 lda #$80
 sta $5204
 inc frame
 jsr music
 lda #1
 sta nmif
 pla
 tay
 pla
 tax
 pla
 rti

nmistream: lda #$A0
 sta $2000
 lda fbank
 ora #$80
 sta $5114
 lda #$80+B_NTC
 sta $5115
 lda page
 eor #4
 ora nthi,x
 sta $2006
 lda ntlo,x
 sta $2006
 lda chlo,x
 sta p2
 lda chhi,x
 sta p2+1
 ldy fidx
 jsr @go
 lda b8
 ora #$80
 sta $5114
 lda bA
 ora #$80
 sta $5115
 inc phase
 lda phase
 cmp #4
 bne @r
 lda #1
 sta exreq
@r: rts
@go: jmp (p2)
nthi: .byte $20,$20,$21,$22
ntlo: .byte $00,$B0,$60,$10
chlo: .byte <NTC0,<NTC1,<NTC2,<NTC3
chhi: .byte >NTC0,>NTC1,>NTC2,>NTC3

nmicol: lda #$A4
 sta $2000
 lda pbank
 ora #$80
 sta $5114
 lda #$20
 ora page
 sta $2006
 lda colpan
 and #31
 tay
 sty $2006
 lda #2
 sta $5104
 ldx colpan
COLCODE
 lda #1
 sta $5104
 lda b8
 ora #$80
 sta $5114
 lda #$A0
 sta $2000
 rts

nmipal: lda #0
 sta paldirty
 lda #$3F
 sta $2006
 lda #0
 sta $2006
PALCODE
 rts

nmiq: ldx #0
@l: lda q_h,x
 sta $2006
 lda q_l,x
 sta $2006
 lda q_t,x
 sta $2007
 lda q_h,x
 ora #4
 sta $2006
 lda q_l,x
 sta $2006
 lda q_t,x
 sta $2007
 inx
 cpx #6
 beq @part
 cpx qn
 bne @l
 lda #0
 sta qn
 rts
@part: ldy #0          ; shift the rest down
@s: cpx qn
 bcs @e
 lda q_h,x
 sta q_h,y
 lda q_l,x
 sta q_l,y
 lda q_t,x
 sta q_t,y
 inx
 iny
 bne @s
@e: sty qn
 rts

; ---- frame helpers --------------------------------------------------------
waitn: lda #0
 sta nmif
@w: lda nmif
 beq @w
 rts

readpad: lda pad
 sta padp
@again: jsr rd1
 sta t0
 jsr rd1
 cmp t0
 bne @again
 sta pad
 eor padp
 and pad
 sta padn
 rts
rd1: ldx #1
 stx $4016
 dex
 stx $4016
 ldx #8
@l: lda $4016
 and #3
 cmp #1
 rol t1
 dex
 bne @l
 lda t1
 rts

rand: lda rng
 asl a
 rol rng+1
 bcc @n
 eor #$2D
@n: sta rng
 eor frame
 adc rng+1
 rts

; queue tile A at HUD address: X = low byte, always $22xx/$23xx given by t5
qput: ldy qn
 cpy #16
 bcs @full
 sta q_t,y
 lda t5
 sta q_h,y
 txa
 sta q_l,y
 inc qn
@full: rts

; start streaming frame A (0..) ; returns when idle slot accepted
frameptr: ldx #0
@d: cmp #5
 bcc @k
 sbc #5
 inx
 bne @d
@k: sta fidx
 txa
 clc
 adc #B_FRM
 sta fbank
 rts
stream: pha
@w: lda phase
 cmp #$FF
 beq @g
 jsr idlewait
 jmp @w
@g: pla
 jsr frameptr
 lda #0
 sta phase
 rts
idlewait: lda mode
 cmp #3
 bne @nh
 jsr hud
@nh: jsr drawall
 jmp waitn
streamend: lda phase
 cmp #$FF
 beq @r
 jsr idlewait
 jmp streamend
@r: rts

; full redraw with screen off. A = frame number, X = zone, Y = panel (0 HUD,1 title)
loadscr: pha
 stx pzone
 stx fzone
 sty t4
 jsr waitn
 lda #0
 sta mask
 sta colreq
 sta qn
 jsr waitn
 sei
 lda #0
 sta $2000
 sta $2001
 lda pzone
 sta $5130
 pla
 jsr frameptr
 lda #2
 sta $5104
 lda #$44
 sta $5105
 lda #0
 sta page
 jsr @both
 lda #4
 sta page
 jsr @both
 lda #0
 sta page
 lda #$80+B_EXC
 sta $5115
 lda fbank
 ora #$80
 sta $5114
 ldy fidx
 jsr EXBLAST
 ; panel attributes: bank | palette
 lda t4
 beq @hud
 lda #TITLEEX
 bne @f
@f: ldx #0
@fl: sta $5EC0,x
 inx
 bne @fl
 beq @dn
@hud: ldx #0
@fh: lda HUDEXT,x
 sta $5EC0,x
 inx
 bne @fh
@dn:
 lda #1
 sta $5104
 lda b8
 jsr set8
 lda bA
 jsr setA
 lda #$FF
 sta phase
 lda #0
 sta exreq
 lda #$A0
 sta $2000
 cli
 rts
@both: lda page
 ora #$20
 sta $2006
 lda #0
 sta $2006
 lda fbank
 ora #$80
 sta $5114
 lda #$80+B_NTC
 sta $5115
 ldy fidx
 jsr NTC0
 ldy fidx
 jsr NTC1
 ldy fidx
 jsr NTC2
 ldy fidx
 jsr NTC3
 lda t4
 bne @tp
 ldx #0
@h: lda HUDNT,x
 sta $2007
 inx
 bne @h
 rts
@tp: ldx #0
@h2: lda TITNT,x
 sta $2007
 inx
 bne @h2
 rts

; ---- palettes ------------------------------------------------------------
; variant A of the current scene: 0 normal 1 flash 2 ward 3 pain 4..6 fades 7 black
setpal: cmp palold
 beq @r
 sta palold
 sta t0
 lda act
 asl a
 asl a
 asl a
 ora t0          ; scene*8+variant
 sta t1
 lda #0
 sta p0+1
 lda t1
 asl a
 rol p0+1
 asl a
 rol p0+1
 asl a
 rol p0+1
 asl a
 rol p0+1
 clc
 adc #<PALS
 sta p0
 lda p0+1
 adc #>PALS
 sta p0+1
 ldy #15
@l: lda (p0),y
 sta palbuf,y
 dey
 bpl @l
 lda #1
 sta paldirty
@r: rts
setspal: ldx kind      ; sprite palette for the current monster family
 lda mul16,x
 tax
 ldy #0
@l: lda SPALS,x
 sta palbuf+16,y
 inx
 iny
 cpy #16
 bne @l
 lda #1
 sta paldirty
 rts
mul16: .byte 0,16,32

fadein: lda #7
 jsr palstep
 lda #6
 jsr palstep
 lda #5
 jsr palstep
 lda #4
 jsr palstep
 lda #0
palstep: jsr setpal
 ldx #5
@w: txa
 pha
 jsr idlewait
 pla
 tax
 dex
 bne @w
 rts
fadeout: lda #4
 jsr palstep
 lda #5
 jsr palstep
 lda #6
 jsr palstep
 lda #7
 jmp palstep

; ---- sprites ---------------------------------------------------------------
; draw metasprite list (p0) with origin sx(16-bit signed)/sy into the rotating pool
meta: ldy #0
 lda (p0),y
 beq @r
 sta cnt
 iny
@l: lda (p0),y
 bmi @neg
 clc
 adc sx
 sta t0
 lda sxh
 adc #0
 jmp @c
@neg: clc
 adc sx
 sta t0
 lda sxh
 adc #$FF
@c: bne @skip
 iny
 lda (p0),y
 clc
 adc sy
 cmp #168
 bcs @skip2
 ldx oamleft
 beq @r
 dec oamleft
 ldx oamp
 sta OAM,x
 iny
 lda (p0),y
 sta OAM+1,x
 iny
 lda (p0),y
 sta OAM+2,x
 iny
 lda t0
 sta OAM+3,x
 inx
 inx
 inx
 inx
 bne @nw
 ldx #144
@nw: stx oamp
 dec cnt
 bne @l
@r: rts
@skip: iny
@skip2: iny
 iny
 iny
 dec cnt
 bne @l
 rts

metaraw: ldx #238
 stx t5
 bne metago
metafix: ldx #166
 stx t5
metago: ldx t2        ; A/Y = list ptr; draws from OAM offset t2 upward (gun, crosshair)
 sta p0
 sty p0+1
 ldy #0
 lda (p0),y
 beq @r
 sta cnt
 iny
@l: lda (p0),y
 clc
 adc sx
 sta OAM+3,x
 iny
 lda (p0),y
 clc
 adc sy
 cmp t5
 bcc @ok
 lda #$F8
@ok: sta OAM,x
 iny
 lda (p0),y
 sta OAM+1,x
 iny
 lda (p0),y
 sta OAM+2,x
 iny
 inx
 inx
 inx
 inx
 dec cnt
 bne @l
 stx t2
@r: rts

clroam: ldx #0
 lda #$F8
@l: sta OAM,x
 sta OAM+64,x
 sta OAM+128,x
 sta OAM+192,x
 inx
 inx
 inx
 inx
 cpx #64
 bne @l
 rts

drawall: jsr clroam
 lda mode
 bne @go
 rts
@go: lda #B_SPR
 jsr setA
 lda #0
 sta t2
 ; --- weapon: 3 frames per gun, anchored like the original 320x200 screen
 lda wpn
 asl a
 adc wpn
 sta t3
 ldx gunfr
 beq @g0
 inc t3
 cpx #7
 bcs @g0
 inc t3
@g0: lda t3
 clc
 adc #SPRB+24
 sta bkg
 ldx wpn
 lda gunx,x
 sta sx
 lda #112
 sta sy
 lda mode
 cmp #3
 bne @still
 inc bobi
@still: lda bobi
 lsr a
 lsr a
 and #7
 tax
 lda sx
 clc
 adc gbob,x
 sta sx
 lda t3
 asl a
 tax
 lda FLTAB,x
 ldy FLTAB+1,x
 jsr metafix
 lda t3
 asl a
 tax
 lda GUNTAB,x
 ldy GUNTAB+1,x
 jsr metafix
 ; status bar face
 ldx #0
 lda hp
@fc: cmp #80
 bcs @fd
 adc #20
 inx
 cpx #4
 bne @fc
@fd: txa
 clc
 adc #SPRB+30
 sta bkf
 lda #156
 sta sx
 lda #200
 sta sy
 lda #<M_FACE
 ldy #>M_FACE
 jsr metaraw
 lda #128
 sta sx
 lda #84
 sta sy
 lda #<M_CROSS
 ldy #>M_CROSS
 jsr metafix
 lda lastthr
 and #1
 beq @a1
 lda #20
 sta sx
 lda #<M_LEFT
 ldy #>M_LEFT
 jsr metafix
@a1: lda lastthr
 and #4
 beq @a2
 lda #240
 sta sx
 lda #<M_RIGHT
 ldy #>M_RIGHT
 jsr metafix
@a2: lda lastthr
 and #2
 beq @a3
 lda frame
 and #16
 beq @a3
 lda #128
 sta sx
 lda #60
 sta sy
 lda #<M_AHEAD
 ldy #>M_AHEAD
 jsr metafix
@a3:
 ; --- pool
 lda #28
 sta oamleft
 lda frame
 and #7
 asl a
 asl a
 asl a
 asl a
 adc #144
 bcs @ow
 cmp #144
 bcs @os
@ow: lda #144
@os: sta oamp
 lda mode
 cmp #3
 bne @db
 rts
@db: jsr drawbolts
 jsr drawitem
 lda mode
 cmp #1
 bne @r
 jsr drawen
 jsr drawbar
@r: rts
gbob: .byte 0,1,2,3,3,2,1,0
gunx: .byte 96,92

drawbolts: ldx #3
@l: lda b_on,x
 beq @n
 stx t4
 jsr boltx
 lda b_y,x
 sta sy
 lda b_on,x
 cmp #2
 bne @nb
 lda #3
 bne @s
@nb: lda b_t,x
 lsr a
 lsr a
 lsr a
 lsr a
 cmp #3
 bcc @s
 lda #2
@s: asl a
 tax
 lda BOLTTAB,x
 sta p0
 lda BOLTTAB+1,x
 sta p0+1
 jsr meta
 ldx t4
@n: dex
 bpl @l
 rts

drawitem: lda itemon
 beq @r
 lda iteml
 sta sx
 lda itemh
 jsr relx
 lda frame
 lsr a
 lsr a
 lsr a
 and #7
 tax
 lda #132
 clc
 adc #0
 sta sy
 lda itemk
 asl a
 tax
 lda ITEMTAB,x
 sta p0
 lda ITEMTAB+1,x
 sta p0+1
 jmp meta
@r: rts

; sx=lo A=hi (pano px, centre) -> sx/sxh signed screen x
relx: sta sxh
 lda sx
 sec
 sbc angl
 sta sx
 lda sxh
 sbc angh
 and #3
 cmp #2
 bcc @p
 ora #$FC
@p: sta sxh
 rts
enx: lda e_l,x
 sta sx
 lda e_h,x
 jmp relx
boltx: lda b_l,x
 sta sx
 lda b_h,x
 jmp relx

drawen: lda frame
 and #3
 tay
 ldx rot3,y
 jsr @one
 ldx t4
 inx
 cpx #3
 bcc @k
 ldx #0
@k: jsr @one
 ldx t4
 inx
 cpx #3
 bcc @one
 ldx #0
@one: stx t4
 lda e_on,x
 beq @r
 lda e_st,x
 bne @vis
 lda frame       ; materialising: flicker in
 and #1
 beq @r
@vis: jsr enx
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
 sta sy
 lda kind
 cmp #9
 bne @nf
 lda frame
 lsr a
 lsr a
 lsr a
 and #7
 tay
 lda sy
 sec
 sbc gbob,y
 sta sy
@nf: lda e_st,x
 cmp #5
 beq @die
 cmp #4
 beq @die2
 cmp #2
 beq @att
 lda anim
 jmp @go
@att: lda #4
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
 adc #246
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
 asl a
 tay
 lda MTAB,y
 sta p0
 lda MTAB+1,y
 sta p0+1
 jmp meta
@r: rts
rot3: .byte 0,1,2,1
mul12: .byte 0,40,80
feety: .byte 115,121,129,140,152

; ---- sound -----------------------------------------------------------------
playsfx: asl a
 tax
 lda SFXTAB,x
 sta sfxp
 lda SFXTAB+1,x
 sta sfxp+1
 lda #1
 sta sfxon
 lda #$FF
 sta lasthi
 rts
; X = sample 0 pistol 1 shotgun 2 death
sample: lda #$0F
 sta $4015
 lda smr,x
 sta $4010
 lda sma,x
 sta $4012
 lda sml,x
 sta $4013
 lda #$1F
 sta $4015
 lda #26
 sta smpt
 rts
smr: .byte SR_0,SR_1,SR_2
sma: .byte SA_0,SA_1,SA_2
sml: .byte SL_0,SL_1,SL_2
; A = song
playmus: ldy #0
 sty mon
 sta mus
 asl a
 tax
 lda SONGTAB,x
 sta mrp
 lda SONGTAB+1,x
 sta mrp+1
 lda mus
 asl a
 asl a
 tax
 lda SONGVOL,x
 sta mvol+3
 lda SONGVOL+1,x
 sta mvol
 lda SONGVOL+2,x
 sta mvol+1
 lda SONGVOL+3,x
 sta mvol+2
 lda #1
 sta mstep
 lda #0
 sta mrow
 lda #1
 sta mon
 rts
stopmus: lda #0
 sta mon
 lda #$30
 sta $4000
 sta $4004
 sta $5000
 lda #$80
 sta $4008
 rts

music: lda smpt
 beq @sm
 dec smpt
@sm: lda mon
 bne @on
 jmp sfx
@on: dec mstep
 beq @row
 jmp envs
@row: lda mvol+3
 sta mstep
 ldy #0
 lda (mrp),y
 beq @c1
 ldx #0
 stx mage
 cmp #1
 bne @n0
 lda #60
 sta mage
 bne @c1
@n0: tax
 lda PERLO-2,x
 sta $4002
 lda PERHI-2,x
 sta $4003
 lda #0
 sta $4001
@c1: iny
 lda (mrp),y
 beq @c2
 ldx #0
 stx mage+1
 cmp #1
 bne @n1
 lda #60
 sta mage+1
 bne @c2
@n1: tax
 lda PERLO-2,x
 sta $4006
 lda PERHI-2,x
 sta $4007
 lda #0
 sta $4005
@c2: iny
 lda (mrp),y
 beq @c3
 tax
 lda #$FF
 sta $4008
 lda TRILO-2,x
 sta $400A
 lda TRIHI-2,x
 sta $400B
@c3: iny
 lda (mrp),y
 beq @c4
 tax
 lda #0
 sta mage+2
 lda PERLO-2,x
 sta $5002
 lda PERHI-2,x
 sta $5003
@c4: iny
 lda (mrp),y
 beq @c5
 tax
 lda drv-1,x
 sta nv
 lda drp-1,x
 sta np
 cpx #3
 bcs @c5
 lda smpt
 bne @c5
 lda #$0F
 sta $4010
 sta $4015
 lda dra-1,x
 sta $4012
 lda drl-1,x
 sta $4013
 lda #$1F
 sta $4015
@c5: lda mrp
 clc
 adc #5
 sta mrp
 bcc @nc
 inc mrp+1
@nc: inc mrow
 bpl envs
 lda #0
 sta mrow
 lda mus
 asl a
 tax
 lda SONGTAB,x
 sta mrp
 lda SONGTAB+1,x
 sta mrp+1
envs: ldx #1
@l: lda mage,x
 cmp #60
 bcs @old
 inc mage,x
@old: lsr a
 lsr a
 lsr a
 sta mt
 lda mvol,x
 and #$0F
 sec
 sbc mt
 bcs @ok
 lda #0
@ok: sta mt
 lda mvol,x
 and #$C0
 ora #$30
 ora mt
 ldy envreg,x
 sta $4000,y
 dex
 bpl @l
 lda mage+2
 cmp #60
 bcs nzz
 inc mage+2
nzz: lda mage+2
 lsr a
 lsr a
 lsr a
 sta mt
 lda mvol+2
 and #$0F
 sec
 sbc mt
 bcs @o
 lda #0
@o: ora #$70
 sta $5000
 lda nv
 beq @z
 dec nv
@z: ora #$30
 sta $400C
 lda np
 sta $400E
 lda #0
 sta $400F
sfx: lda sfxon
 beq @r
 ldy #0
 lda (sfxp),y
 cmp #$FF
 beq @end
 ora #$30
 sta $5004
 iny
 lda (sfxp),y
 sta $5006
 iny
 lda (sfxp),y
 cmp lasthi
 beq @same
 sta lasthi
 sta $5007
@same: iny
 lda (sfxp),y
 beq @nn
 ora #$30
 sta $400C
 iny
 lda (sfxp),y
 sta $400E
 lda #0
 sta $400F
@nn: lda sfxp
 clc
 adc #5
 sta sfxp
 bcc @r
 inc sfxp+1
@r: rts
@end: lda #0
 sta sfxon
 lda #$30
 sta $5004
 sta $400C
 rts
envreg: .byte 0,4,0
drv: .byte 5,9,4,6
drp: .byte 13,6,2,1
dra: .byte DP_K,DP_S
drl: .byte DL_K,DL_S

; ---- HUD -------------------------------------------------------------------
say: ldx #0            ; A = message number (30 tiles each)
 stx msgi
 sta t0
 lda #<MSGS
 sta msgp
 lda #>MSGS
 sta msgp+1
 ldx t0
 beq @r
@l: lda msgp
 clc
 adc #30
 sta msgp
 bcc @n
 inc msgp+1
@n: dex
 bne @l
@r: rts

; big digit A at low address X (row 24 -> $2300+X)
bigdig: asl a
 asl a
 sta t0
 stx t1
 ldx t1
 ldy t0
 lda DIGT,y
 jsr qput
 inx
 ldy t0
 lda DIGT+1,y
 jsr qput
 txa
 clc
 adc #31
 tax
 ldy t0
 lda DIGT+2,y
 jsr qput
 inx
 ldy t0
 lda DIGT+3,y
 jmp qput
; value A as three digits at X
num3: stx t2
 ldx #0
@h: cmp #100
 bcc @t0
 sbc #100
 inx
 bne @h
@t0: sta t3
 txa
 bne @hz
 lda #10
@hz: ldx t2
 pha
 lda t3
 pha
 tsx
 lda $102,x
 ldx t2
 cmp #10
 bne @d
 lda #11
@d: jsr bigdig
 pla
 ldx #0
@t: cmp #10
 bcc @u
 sbc #10
 inx
 bne @t
@u: sta t3
 txa
 pha
 lda t2
 clc
 adc #2
 tax
 pla
 jsr bigdig
 pla
 lda t2
 clc
 adc #4
 tax
 lda t3
 jmp bigdig
; bar value A (0..64) at X, 8 tiles, row 26
bar8: sta t2
 ldy #8
 sty t3
@l: lda t2
 cmp #8
 bcc @p
 lda #8
@p: tay
 lda BART,y
 jsr qput
 inx
 lda t2
 sec
 sbc #8
 bcs @k
 lda #0
@k: sta t2
 dec t3
 bne @l
 rts
arrow: asl a            ; A = tile group*? (0..5), X = address
 asl a
 tay
 sty t0
 lda ARRT,y
 jsr qput
 inx
 ldy t0
 lda ARRT+1,y
 jsr qput
 txa
 clc
 adc #31
 tax
 ldy t0
 lda ARRT+2,y
 jsr qput
 inx
 ldy t0
 lda ARRT+3,y
 jmp qput

hudall: ldx #7
 lda #$FF
@l: sta dighp,x
 dex
 bpl @l
 rts
hud: lda qn
 beq @go
 rts
@go: lda #$22
 sta t5
 lda msgi
 cmp #30
 bcs @nm23
@mg: tay
 clc
 adc #$C1
 tax
 lda (msgp),y
 jsr qput
 inc msgi
 lda qn
 cmp #6
 bcs @mr
 lda msgi
 cmp #30
 bcc @mg
@mr: rts
@nm23: lda #$23
 sta t5
@nomsg: lda hp
 cmp dighp
 beq @a
 sta dighp
 ldx #$09
 jmp num3
@a: ldx wpn
 lda ammoa,x
 cmp digam
 beq @c
 sta digam
 ldx #$01
 jmp num3
@c: lda ward
 cmp digwd
 beq @e
 sta digwd
 ldx #$17
 jmp num3
@e: jsr threat
 sta lastthr
 rts
; bit0 hostile left, bit1 way ahead, bit2 hostile right
threat: lda #0
 sta attr
 ldx #2
@l: lda e_on,x
 beq @n
 jsr enx
 jsr @side
@n: dex
 bpl @l
 lda itemon
 beq @ni
 lda iteml
 sta sx
 lda itemh
 jsr relx
 jsr @side
@ni: lda cleared
 beq @r
 jsr facing
 cmp #$FF
 beq @r
 lda attr
 ora #2
 sta attr
@r: lda attr
 rts
@side: lda sxh
 beq @o
 bmi @lf
 lda attr
 ora #4
 bne @st
@lf: lda attr
 ora #1
@st: sta attr
@o: rts

; link nearest the view heading: A = edge, $FE exit, $FF none
facing: lda #0
facex: sta bkx
 lda angh
 sta t0
 lda angl
 lsr t0
 ror a
 lsr t0
 ror a
 lsr a
 eor bkx
 sta t3
 lda node
 asl a
 asl a
 tay
 ldx #4
@l: lda LINKS,y
 cmp #$FF
 beq @n
 cmp #$FE
 bne @re
 lda #EXITC
 bne @rf
@re: stx t4
 tax
 lda EDGEC,x
 ldx t4
@rf:
 sec
 sbc t3
 clc
 adc #9
 and #127
 cmp #19
 bcc @hit
@n: iny
 dex
 bne @l
 lda #$FF
 rts
@hit: lda LINKS,y
 rts
nodeix: lda node
 rts

; ---- title -----------------------------------------------------------------
title: lda #0
 sta mode
 sta itemon
 sta kind
 jsr setkind
 jsr clroam
 lda #4
 sta act
 lda #F_TITLE
 ldx #Z_BOSS
 ldy #1
 jsr loadscr
 lda #$FF
 sta palold
 lda #7
 jsr setpal
 jsr waitn
 lda #$1E
 sta mask
 lda #0
 sta scrx
 jsr playmus
 jsr fadein
 lda #0
 sta bossn
@l: jsr waitn
 jsr rand
 jsr readpad
 lda pad
 and #$10
 beq @l
 lda #6
 jsr playsfx
 jsr streamend
 jsr fadeout
 lda #100
 sta hp
 lda #50
 sta ammoa
 lda #0
 sta ammoa+1
 sta kills
 sta wpn
 sta havearc
 sta act
 ldx #19
@c: sta done,x
 dex
 bpl @c
 jmp startact
tstream: pha
@w: jsr waitn
 jsr rand
 jsr readpad
 lda phase
 cmp #$FF
 bne @w
 pla
 jsr frameptr
 lda #0
 sta phase
 rts

; ---- act start ---------------------------------------------------------------
startact: ldx #0
 txa
 sta mode
 sta node
 sta act
 sta vel
 sta autow
 sta itemon
 sta cleared
 sta hurt
 sta flash
 sta strobe
 sta wardon
 sta gunfr
 sta cool
 sta live
 sta e_on
 sta e_on+1
 sta e_on+2
 sta b_on
 sta b_on+1
 sta b_on+2
 sta b_on+3
 sta ward
 sta lastthr
 ldx #19
@bd: sta brdone,x
 dex
 bpl @bd
 lda #<A_START
 sta angl
 sta scrx
 lda #>A_START
 sta angh
 lda #128
 sta aimx
 jsr clroam
 lda #F_START
 ldx #0
 ldy #0
 jsr loadscr
 lda #0
 sta kind
 jsr setkind
 lda #$FF
 sta palold
 lda #7
 jsr setpal
 jsr hudall
 jsr waitn
 lda #$18
 sta mask
 lda #0
 sta pbank
 lda #1
 jsr playmus
 lda #30
 sta msgi
 lda #2
 sta mode
 ldx #20
@h: txa
 pha
 jsr hud
 jsr waitn
 pla
 tax
 dex
 bne @h
 jsr fadein
 lda #0
 jsr say
 ldx #100
@h2: txa
 pha
 jsr hud
 jsr idlewait
 pla
 tax
 dex
 bne @h2
 jsr enter

; ---- main loop ---------------------------------------------------------------
play: jsr waitn
 jsr readpad
 lda padn
 and #$10
 beq @np
 jsr pause
@np: jsr turning
 jsr weapons
 jsr enemies
 jsr bolts
 jsr items
 jsr updbar
 jsr effects
 jsr hud
 jsr drawall
 lda hp
 bne play
 jmp died

pause: lda #12
 jsr say
 lda #4
 jsr setpal
@l: jsr waitn
 jsr hud
 jsr readpad
 lda padn
 and #$10
 beq @l
 lda #13
 jmp say

died: jsr stopmus
 lda #10
 jsr playsfx
 lda #9
 jsr say
 lda #3
 jsr setpal
 jsr clroam
 lda #0
 sta mode
 ldx #90
@h: txa
 pha
 jsr hud
 jsr waitn
 pla
 tax
 dex
 bne @h
 lda #5
 jsr setpal
@l: jsr waitn
 jsr hud
 jsr readpad
 lda padn
 and #$90
 beq @l
 jsr fadeout
 lda #100
 sta hp
 lda #50
 sta ammoa
 lda #0
 sta ammoa+1
 sta havearc
 sta wpn
 sta kills
 ldx #19
@c: sta done,x
 dex
 bpl @c
 jmp startact

; ---- looking around ----------------------------------------------------------
turning: lda angl
 and #7
 beq @dec
 jmp @move
@dec: lda autow
 bne @auto
 lda pad
 and #12
 beq @nw
 and #4
 asl a
 asl a
 asl a
 asl a
 sta back
 lda #0
 sta vel
 sta turnt
 jmp trywalk
@nw: lda pad
 and #3
 beq @stop
 cmp #3
 beq @stop
 ldx turnt
 cpx #30
 bcs @x
 inc turnt
@x: cpx #6
 ldx #4
 bcc @v
 ldx #8
@v: stx vel
 lsr a
 lda #0
 rol a
 sta dir          ; 1 = right
 jmp @col
@stop: lda #0
 sta vel
 sta turnt
 rts
@auto: lda angl
 cmp tgtl
 bne @a1
 lda angh
 cmp tgt
 bne @a1
 jmp dowalk
@a1: lda #8
 sta vel
 lda tgtl
 sec
 sbc angl
 lda tgt
 sbc angh
 and #3
 cmp #2
 lda #0
 bcs @a2
 lda #1
@a2: sta dir
@col: lda angh
 sta t0
 lda angl
 lsr t0
 ror a
 lsr t0
 ror a
 lsr a
 ldx dir
 beq @cl
 clc
 adc #32
@cl: and #127
 sta colpan
 lda #1
 sta colreq
@move: lda dir
 beq @ml
 lda angl
 clc
 adc vel
 sta angl
 lda angh
 adc #0
 jmp @s
@ml: lda angl
 sec
 sbc vel
 sta angl
 lda angh
 sbc #0
@s: and #3
 sta angh
 lda angl
 sta scrx
 rts

deny: tax
 lda padn
 and #12
 beq @r
 txa
 jmp say
@r: rts
trywalk: lda cleared
 bne @it
 lda #4
 bne deny
@it: lda back
 jsr facex
 cmp #$FF
 beq @no
 cmp #$FE
 bne @edge
 lda back
 bne @no
 pla
 pla
 jmp ending
@edge: sta wedge
 tax
 lda #0
 sta tgt
 lda EDGEC,x
 asl a
 asl a
 rol tgt
 asl a
 rol tgt
 sta tgtl
 lda back
 beq @fw
 lda tgt
 eor #2
 sta tgt
@fw: lda #1
 sta autow
@no: rts

dowalk: lda #0
 sta gunfr
 sta autow
 sta vel
 sta itemon
 sta lastthr
 lda #3
 sta mode
 ldx wedge
 lda back
 bne @bk
 lda DOORF,x
 beq @nodoor
 sta wbase
 lda #7
 jsr playsfx
 lda wbase
 jsr stream
 jsr dwait
 ldx wbase
 inx
 txa
 jsr stream
 jsr dwait
@nodoor: ldx wedge
 lda EDGETO,x
 sta node
 tax
 lda NODEZ,x
 sta fzone
 lda wedge
 asl a
 adc wedge
 asl a
 sta wbase
 lda #0
@l: sta wstep
 clc
 adc wbase
 jsr stream
 lda wstep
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
 jsr streamend
 lda node
 sta pbank
 lda #1
 sta mode
 jmp enter

newpal: lda fzone     ; new palette lands on the same vblank as the page flip
 cmp act
 beq @r
 sta act
 lda #$FF
 sta palold
 lda #0
 jmp setpal
@r: rts
dwait: ldx #12
@l: txa
 pha
 jsr idlewait
 pla
 tax
 dex
 bne @l
 rts
; ---- barrels: state 1 standing, 2 exploding, 3 fuse lit by a neighbour
loadbar: lda node
 asl a
 asl a
 tay
 ldx #0
@l: lda BARS,y
 sta br_l,x
 lda BARS+1,y
 sta br_h,x
 iny
 iny
 lda #0
 sta br_on,x
 lda br_h,x
 bmi @n
 stx t0
 ldx node
 lda brdone,x
 ldx t0
 and brbit,x
 bne @n
 lda #1
 sta br_on,x
@n: inx
 cpx #2
 bne @l
 rts
brbit: .byte 1,2
brx: lda br_l,x
 sta sx
 lda br_h,x
 jmp relx
brsize: lda br_h,x
 lsr a
 lsr a
 rts
drawbar: ldx #1
@l: lda br_on,x
 beq @n
 stx t4
 jsr brx
 jsr brsize
 tay
 lda br_on,x
 cmp #2
 beq @boom
 lda bary,y
 sta sy
 tya
 asl a
 tay
 lda BARTAB,y
 sta p0
 lda BARTAB+1,y
 jmp @d
@boom: lda bary,y
 sec
 sbc #14
 sta sy
 lda BOLTTAB+6
 sta p0
 lda BOLTTAB+7
@d: sta p0+1
 jsr meta
 ldx t4
@n: dex
 bpl @l
 rts
bary: .byte 115,129
shotbar: ldx #1
@l: lda br_on,x
 cmp #1
 bne @n
 jsr brx
 lda sxh
 bne @n
 lda sx
 sec
 sbc #112
 cmp #32
 bcc blow
@n: dex
 bpl @l
 rts
blow: lda #2
 sta br_on,x
 lda #16
 sta br_t,x
 ldy node
 lda brdone,y
 ora brbit,x
 sta brdone,y
 stx t4
 lda #4
 sta flash
 jsr brsize
 beq @far
 lda #12
 jsr damage
@far: lda #10
 jsr playsfx
 ldx #2
@e: lda e_on,x
 beq @en
 lda e_st,x
 beq @en
 cmp #5
 beq @en
 ldy t4
 lda e_l,x
 sec
 sbc br_l,y
 sta t0
 lda e_h,x
 sbc br_h,y
 jsr near
 bcs @en
 lda e_hp,x
 sec
 sbc #14
 beq @k
 bcc @k
 sta e_hp,x
 bcs @en
@k: inc kills
 lda #5
 sta e_st,x
 lda #30
 sta e_tm,x
@en: dex
 bpl @e
 lda t4              ; light the neighbour
 eor #1
 tax
 lda br_on,x
 cmp #1
 bne @r
 ldy t4
 lda br_l,x
 sec
 sbc br_l,y
 sta t0
 lda br_h,x
 sbc br_h,y
 jsr near
 bcs @r
 lda #3
 sta br_on,x
 lda #10
 sta br_t,x
@r: rts
near: sta t1          ; C clear when the 10-bit difference t1:t0 is within 90 px
 lda t0
 clc
 adc #90
 sta t0
 lda t1
 adc #0
 and #3
 bne @f
 lda t0
 cmp #180
 rts
@f: sec
 rts
updbar: ldx #1
@l: lda br_on,x
 cmp #2
 bcc @n
 dec br_t,x
 bne @n
 cmp #3
 beq @fuse
 lda #0
 sta br_on,x
@n: dex
 bpl @l
 rts
@fuse: jmp blow
; ---- encounters ----------------------------------------------------------------
enter: lda #1
 sta mode
 jsr loadbar
 lda #0
 sta wave
 sta spawnt
 jsr nodeix
 tax
 lda done,x
 sta cleared
 bne @r
 lda #14
 sta spawnt
@r: rts

setkind: lda #230
 sta bkw
 lda #238
 sta bka
 lda #246
 sta bkd
 lda #247
 sta bkd5
 jmp setspal

nextwave: jsr nodeix     ; 5-byte records: kind,count,kind,count,item
 sta t0
 asl a
 asl a
 adc t0
 ldx wave
 beq @w0
 clc
 adc #2
@w0: tay
 lda ENC+1,y
 beq @none
 sta live
 lda ENC,y
 sta kind
 jsr setkind
 inc wave
 lda #6
 jsr say
 lda #9
 jsr playsfx
 ldx live
 dex
@l: jsr spawn
 dex
 bpl @l
 rts
@none: lda wave
 bne @cl
 lda #1
 sta cleared
 lda node
 tax
 lda #1
 sta done,x
 rts
@cl: jmp roomclear

spawn: stx t4
 lda node
 asl a
 adc node
 asl a
 ldy wave
 dey
 beq @w1
 clc
 adc #3
@w1: clc
 adc t4
 tay
 lda SPWN,y
 cmp #$FF
 beq @rnd
 pha
 and #63
 sta t2
 pla
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 lsr a
 tay
 ldx t4
 jmp @ok
@rnd:
 lda #60
 sta t3
@try: jsr rand
 and #31
 sec
 sbc #15
 sta t0
 lda angh           ; zone at view centre = (ang+128)/16
 sta t1
 lda angl
 clc
 adc #128
 bcc @n
 inc t1
@n: lsr t1
 ror a
 lsr t1
 ror a
 lsr a
 lsr a
 clc
 adc t0
 and #63
 sta t2
 jsr clearat
 ldx t4
 ldy #0
 lda t3
 cmp #25
 bcs @far
 iny
 cmp #8
 bcs @far
 iny
@far: lda t5
 and szbit,y
 bne @ok
 dec t3
 bne @try
@ok: tya
 sta e_sz,x
 asl a
 sta e_vs,x
 lda t2
 asl a
 asl a
 asl a
 asl a
 sta e_l,x
 lda t2
 lsr a
 lsr a
 lsr a
 lsr a
 sta e_h,x
 lda #0
 sta e_st,x
 lda #16
 sta e_tm,x
 lda #1
 sta e_on,x
 ldy kind
 lda khp,y
 sta e_hp,x
 jsr rand
 and #1
 ldx t4
 sta e_dr,x
 rts
szbit: .byte 1,2,4
khp: .byte 6,9,16
; clearance bits for zone t2 -> t5 (bit0 far, 1 mid, 2 near)
clearat: stx t1
 jsr nodeix
 sta t0
 lda #0
 sta p0
 lda t0
 lsr a
 ror p0
 lsr a
 ror p0
 clc
 adc #>CLEAR
 sta p0+1
 ldy t2
 lda (p0),y
 ldx kind
 cpx #9
 bne @g
 lsr a
 lsr a
 lsr a
 lsr a
@g: sta t5
 ldx t1
 rts

roomclear: lda #1
 sta cleared
 ldx node
 sta done,x
 txa
 asl a
 asl a
 adc node
 tay
 lda ENC+4,y
 cmp #$FF
 beq @none
 sta itemk
 lda #1
 sta itemon
 lda #50
 sta itmt
 lda angl
 clc
 adc #160
 sta iteml
 lda angh
 adc #0
 and #3
 sta itemh
 lda #SPRB+35
 sta bkd
@none: lda #14
 jmp say

enemies: lda frame
 lsr a
 lsr a
 lsr a
 lsr a
 and #3
 sta anim
 lda spawnt
 beq @run
 dec spawnt
 bne @r
 jmp nextwave
@run: lda live
 beq @r
 lda anim             ; walk cycle banks
 asl a
 clc
 adc #230
 sta bkw
 adc #8
 sta bka
 ldx #2
@l: lda e_on,x
 beq @n
 stx t4
 jsr think
 ldx t4
@n: dex
 bpl @l
@r: rts

think: lda e_tm,x
 beq @act
 dec e_tm,x
 lda e_st,x
 cmp #1
 bne @r
 lda frame
 and #1
 beq drift
@r: rts
@act: lda e_st,x
 cmp #5
 bne @nd
 lda #0               ; dying finished
 sta e_on,x
 dec live
 bne @r
 lda wave
 cmp #2
 bcs @clr
 lda #45
 sta spawnt
 rts
@clr: jmp roomclear
@nd: cmp #2
 beq @strike
 cmp #1
 beq @decide
 lda #1                ; spawn / hurt / recover -> walk
 sta e_st,x
 jsr rand
 and #31
 clc
 adc #24
 sta e_tm,x
 rts
@decide: jsr rand
 cmp #110
 bcs @wind
 jsr advance
 bcs @wind
 lda #40
 sta e_tm,x
 rts
@wind: lda #2
 sta e_st,x
 lda #30
 sta e_tm,x
 rts
@strike: lda #1
 sta e_st,x
 lda #60
 sta e_tm,x
 lda kind
 cmp #2
 beq @imp
 jsr rand          ; zombies are hitscan: closer means deadlier
 ldx t4
 ldy e_sz,x
 cmp hitch,y
 bcs @miss
 ldy kind
 lda hdmg,y
 jmp damage
@miss: lda #0
 jmp playsfx
@imp:  lda e_sz,x
 cmp #2
 beq @melee
 jmp shoot
@melee: lda #14
 jmp damage

hitch: .byte 70,110,160
hdmg: .byte 6,9
; drift sideways, staying on open floor
drift: lda e_dr,x
 bne @rt
 lda e_l,x
 sec
 sbc #1
 sta t0
 lda e_h,x
 sbc #0
 jmp @c
@rt: lda e_l,x
 clc
 adc #1
 sta t0
 lda e_h,x
 adc #0
@c: and #3
 sta t3
 asl a
 asl a
 asl a
 asl a
 sta t2
 lda t0
 lsr a
 lsr a
 lsr a
 lsr a
 ora t2
 sta t2
 jsr clearat
 ldy e_sz,x
 lda t5
 and szbit,y
 beq @flip
 lda t0+0
 lda e_dr,x
 bne @r2
 lda e_l,x
 bne @l1
 dec e_h,x
@l1: dec e_l,x
 jmp @w
@r2: inc e_l,x
 bne @w
 inc e_h,x
@w: lda e_h,x
 and #3
 sta e_h,x
 rts
@flip: lda e_dr,x
 eor #1
 sta e_dr,x
 rts
; step closer if there is room: C clear when moved
advance: lda e_sz,x
 cmp #2
 bcs @no
 sta t3
 inc t3
 ldy #2                ; one body per depth to respect the 8-sprite limit
@o: lda e_on,y
 beq @on
 lda e_sz,y
 cmp t3
 beq @no2
@on: dey
 bpl @o
 lda e_h,x
 asl a
 asl a
 asl a
 asl a
 sta t2
 lda e_l,x
 lsr a
 lsr a
 lsr a
 lsr a
 ora t2
 sta t2
 jsr clearat
 ldy t3
 lda t5
 and szbit,y
 beq @no2
 lda t3
 sta e_sz,x
 clc
 rts
@no2: sec
@no: rts

shoot: ldy #3
@f: lda b_on,y
 beq @g
 dey
 bpl @f
 rts
@g: lda #1
 sta b_on,y
 lda e_l,x
 sta b_l,y
 lda e_h,x
 sta b_h,y
 lda #0
 sta b_t,y
 sta b_sp,y
 lda #94
 sta b_y,y
 stx t3
 lda #9
 jsr playsfx
 ldx t3
 rts

bolts: ldx #3
@l: lda b_on,x
 beq @n
 cmp #2
 bne @fly
 dec b_t,x
 bne @n
 lda #0
 sta b_on,x
 beq @n
@fly: inc b_t,x
 lda b_t,x
 and #1
 bne @ny
 lda b_l,x
 clc
 adc b_sp,x
 sta b_l,x
 lda b_t,x
 and #3
 bne @ny
 inc b_y,x
@ny: lda b_t,x
 cmp #58
 bcc @n
 lda #2
 sta b_on,x
 lda #6
 sta b_t,x
 stx t4
 lda wardon
 beq @hit
 lda #8
 jsr playsfx
 lda ward
 sec
 sbc #6
 bcs @w
 lda #0
@w: sta ward
 jmp @b
@hit: lda #9
 jsr damage
@b: ldx t4
@n: dex
 bpl @l
 rts

damage: sta t0
 lda ward
 beq @d
 lsr t0
 sec
 sbc t0
 bcs @w
 lda #0
@w: sta ward
@d: lda hp
 sec
 sbc t0
 bcs @k
 lda #0
@k: sta hp
 lda #14
 sta hurt
 lda #5
 jmp playsfx

items: lda itemon
 beq @r
 lda itmt
 beq @go
 dec itmt
@r: rts
@go: lda iteml
 sta sx
 lda itemh
 jsr relx
 lda sxh
 bne @r
 lda #0
 sta itemon
 lda #6
 jsr playsfx
 ldx itemk
 beq @arm
 dex
 beq @heal
 dex
 beq @clip
 lda #1
 sta havearc
 sta wpn
 ldx #1
 lda #16
 jsr addam
 lda #11
 jmp say
@arm: lda #100
 sta ward
 lda #10
 jmp say
@heal: lda hp
 clc
 adc #40
 cmp #100
 bcc @h
 lda #100
@h: sta hp
 lda #15
 jmp say
@clip: ldx #0
 lda #20
 jsr addam
 ldx #1
 lda #6
 jsr addam
 lda #16
 jmp say
addam: clc
 adc ammoa,x
 cmp #200
 bcc @a
 lda #200
@a: sta ammoa,x
 rts

; ---- weapons & ward ---------------------------------------------------------------
weapons: lda padn
 and #$20
 beq @ns
 lda havearc
 beq @ns
 lda wpn
 eor #1
 sta wpn
@ns: lda gunfr
 beq @g
 dec gunfr
@g: lda cool
 beq @rdy
 dec cool
@r: rts
@rdy: lda ammoa+1        ; never left with nothing: a round turns up now and then
 ora ammoa
 bne @hv
 lda frame
 and #63
 bne @hv
 inc ammoa
@hv: lda pad
 and #$80
 beq @r
 ldx wpn
 lda ammoa,x
 bne @sh
 txa
 eor #1
 tay
 lda ammoa,y
 beq @r
 cpy #1
 bne @sw
 lda havearc
 beq @r
@sw: sty wpn
 rts
@sh: dec ammoa,x
 lda wcool,x
 sta cool
 lda #11
 sta gunfr
 jsr sample
 lda #3
 sta flash
 ; bolts first
 ldx #3
@b: lda b_on,x
 cmp #1
 bne @bn
 stx t4
 jsr boltx
 lda sxh
 bne @bn
 lda sx
 sec
 sbc aimx
 clc
 adc #18
 cmp #36
 bcs @bn
 lda #2
 sta b_on,x
 lda #7
 sta b_t,x
 rts
@bn: dex
 bpl @b
 
 lda #$FF
 sta t3
 ldx #2
@l: lda e_on,x
 beq @n
 lda e_st,x
 beq @n
 cmp #5
 beq @n
 jsr enx
 lda sxh
 bne @n
 ldy e_sz,x
 lda sx
 sec
 sbc #128
 clc
 adc ehw,y
 cmp ehw2,y
 bcs @n
 ldy t3
 bmi @take
 lda e_sz,x
 cmp e_sz,y
 bcc @n
@take: stx t3
@n: dex
 bpl @l
 ldx t3
 bmi @miss
 lda e_hp,x
 ldy wpn
 sec
 sbc wdmg,y
 beq @kill
 bcc @kill
 sta e_hp,x
 lda e_st,x
 cmp #2               ; hits interrupt a wind-up only half the time
 bne @st
 jsr rand
 ldx t3
 cmp #128
 bcs @snd
@st: lda #4
 sta e_st,x
 lda #10
 sta e_tm,x
@snd: lda #2
 jmp playsfx
@kill: inc kills
 txa
 pha
 ldx kind          ; the fallen drop ammunition
 cpx #2
 beq @nd
 lda drop,x
 jsr addam
@nd: ldx #2
 jsr sample
 pla
 tax
 lda #5
 sta e_st,x
 lda #30
 sta e_tm,x
 rts
@miss: jmp shotbar
drop: .byte 5,4
ehw: .byte 11,16,24
ehw2: .byte 22,32,48
wdmg: .byte 3,12
wcool: .byte 15,34

effects: ldx #0
 lda strobe
 beq @a
 dec strobe
 and #4
 beq @a
 ldx #3
@a: lda wardon
 beq @b
 ldx #2
@b: lda flash
 beq @c
 dec flash
 ldx #1
@c: lda hurt
 beq @d
 dec hurt
 ldx #3
@d: txa
 jmp setpal

ending: lda #7
 jsr playsfx
 lda #0
 sta lastthr
 sta gunfr
 lda #2
 sta mode
 jsr drawall
 lda #17
 jsr say
 lda #0
 jsr playmus
 ldx #90
@h: txa
 pha
 jsr hud
 jsr waitn
 pla
 tax
 dex
 bne @h
 lda #18
 jsr say
@l: jsr waitn
 jsr hud
 jsr readpad
 lda padn
 and #$90
 beq @l
 jsr fadeout
 jmp title
