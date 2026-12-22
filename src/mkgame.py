"""Derives the Doom game program from the streaming engine source."""
import os
E = r'D:\RetroGameIdeas\nes_v10_cindervault\src' + '\\'
g = open(E + 'game.s').read(); h = open(E + 'game2.s').read()
def cut(s, a, b, new): i = s.index(a); j = s.index(b, i); return s[:i] + new + s[j:]
def R(s, *ps):
    for a, b in ps:
        assert a in s, a
        s = s.replace(a, b, 1)
    return s
# ---------------- engine
g = R(g, ('.bss q_h 16', '.zp bkd5, br_on 2, br_l 2, br_h 2, br_t 2, fzone, tgtl, itmt, kills, ammoa 2, hitf\n.bss q_h 16'), ('done 12', 'done 20, brdone 20'), ('sta $5104\n lda #3\n sta $5015', 'sta $5104\n lda #3\n sta $5015'),
 (' lda page\n eor #4\n sta page\n@norm', ' lda page\n eor #4\n sta page\n lda fzone\n sta pzone\n@norm'), (' lda bkd\n sta $5124\n ora #1\n sta $5125', ' lda bkd\n sta $5124\n lda bkd5\n sta $5125'), (' lda #SPRB+30\n sta $5127', ' lda bkf\n sta $5127'), ('mt, wstep', 'bkf, mt, wstep'), (' lda #176\n sta $5203', ' lda #174\n sta $5203'),
 (' stx pzone\n sty t4', ' stx pzone\n stx fzone\n sty t4'),
 ('@hud: ldx act\n lda hudex,x\n@f: ldx #0\n@fl: sta $5EC0,x\n inx\n bne @fl', '@f: ldx #0\n@fl: sta $5EC0,x\n inx\n bne @fl\n beq @dn\n@hud: ldx #0\n@fh: lda HUDEXT,x\n sta $5EC0,x\n inx\n bne @fh\n@dn:'))
# ---------------- game: drop acts, ward, boss
h = cut(h, '; ---- boss: the Kiln', 'ending: lda #0', '')
h = R(h, (' lda #3\n@go: sta t0', ' lda #3\n@go: sta t0'), ('@vis: jsr enx\n ldy e_sz,x\n lda feety,y\n sta sy\n lda kind\n cmp #1', '@vis: jsr enx\n ldy e_sz,x\n lda feety,y\n sta sy\n lda kind\n cmp #9'))
i = h.index('nodeix: lda act'); j = h.index('; ---- title')
h = h[:i] + 'nodeix: lda node\n rts\n\n' + h[j:]
# weapon drawing
h = cut(h, ' ; --- weapon', ' ; --- pool', ''' ; --- weapon: 3 frames per gun, anchored like the original 320x200 screen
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
''')
h = R(h, ('metafix: ldx t2', '''metaraw: ldx #238
 stx t5
 bne metago
metafix: ldx #166
 stx t5
metago: ldx t2'''), (' adc sy\n cmp #166\n bcc @ok', ' adc sy\n cmp t5\n bcc @ok'), (' lda mode\n cmp #3\n beq @r\n jsr drawbolts', ' lda mode\n cmp #3\n bne @db\n rts\n@db: jsr drawbolts'),
 ('gbob: .byte 0,1,2,3,3,2,1,0', 'gbob: .byte 0,1,2,3,3,2,1,0\ngunx: .byte 96,92'), (' lda #36\n sta oamleft', ' lda #28\n sta oamleft'), (' adc #112\n sta oamp', ' adc #144\n bcs @ow\n cmp #144\n bcs @os\n@ow: lda #144\n@os: sta oamp'), (' ldx #112\n@nw', ' ldx #144\n@nw'))
# sounds: DPCM samples from the WAD win over drums
h = R(h, (' cpx #3\n bcs @c5\n lda #$0F\n sta $4010', ' cpx #3\n bcs @c5\n lda smpt\n bne @c5\n lda #$0F\n sta $4010'), ('music: lda mon', 'music: lda smpt\n beq @sm\n dec smpt\n@sm: lda mon'),
 ('; A = song', '''; X = sample 0 pistol 1 shotgun 2 death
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
; A = song'''))
g = R(g, ('fzone, tgtl', 'smpt, fzone, tgtl'))
# HUD
i = h.index('@nomsg: lda hp'); j = h.index('; bit0 hostile left'); h = h[:i] + '''@nomsg: lda hp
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
''' + h[j:]
h = h.replace(' adc #$81\n tax', ' adc #$C1\n tax').replace(' lda #$23\n sta t5\n lda msgi\n cmp #30\n bcs @nomsg', ' lda #$22\n sta t5\n lda msgi\n cmp #30\n bcs @nm23').replace('@mr: rts\n@nomsg', '@mr: rts\n@nm23: lda #$23\n sta t5\n@nomsg')
i = h.index('; big digit A at'); h = h[:i] + h[i:]
h = cut(h, '; link under the current heading', 'nodeix: lda node', '''; link nearest the view heading: A = edge, $FE exit, $FF none
facing: lda angh
 sta t0
 lda angl
 lsr t0
 ror a
 lsr t0
 ror a
 lsr a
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
''')
# title / start
h = R(h, ('@l: inc bossn\n lda bossn\n and #7\n clc\n adc #F_TITLE\n jsr tstream\n', '@l: jsr waitn\n jsr rand\n jsr readpad\n'), (' lda #40\n sta ammo\n lda #0\n sta wpn', ' lda #50\n sta ammoa\n lda #0\n sta ammoa+1\n sta kills\n sta wpn'), (' ldx #11\n@c: sta done,x', ' ldx #19\n@c: sta done,x'))
h = cut(h, 'startact: lda #0', ' jsr hudall\n jsr waitn', '''startact: ldx #0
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
''')
h = R(h, (' lda act\n asl a\n asl a\n sta pbank\n lda act\n clc\n adc #1\n jsr playmus', ' lda #0\n sta pbank\n lda #1\n jsr playmus'), (' jsr fadein\n lda act\n jsr say', ' jsr fadein\n lda #0\n jsr say'))
i = h.index('@l: jsr waitn', h.index('died: jsr stopmus')); j = h.index('; ---- looking around')
h = h[:i] + '''@l: jsr waitn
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

''' + h[j:]
# aligning to any heading
h = R(h, ('@auto: lda angl\n bne @a1\n lda angh\n cmp tgt', '@auto: lda angl\n cmp tgtl\n bne @a1\n lda angh\n cmp tgt'), (' lda #0          ; delta = tgt*256 - ang ; sign gives direction\n sec', ' lda tgtl\n sec'))
i = h.index('@it: lda itemon'); j = h.index('actexit: lda #7')
h = h[:i] + '''@it: jsr facing
 cmp #$FF
 beq @no
 cmp #$FE
 bne @edge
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
 lda #1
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
 lda fzone          ; new palette lands on the same vblank as the first page flip
 cmp act
 beq @np
 sta act
 lda #$FF
 sta palold
 lda #0
 jsr setpal
@np: ldx wstep
 inx
 txa
 cpx #6
 bne @l
 jsr streamend
 lda node
 sta pbank
 lda #1
 sta mode
 jmp enter

''' + h[j:]
h = cut(h, 'actexit: lda #7', '; ---- encounters', '')
h = R(h, (' lda #40\n sta spawnt\n lda #6\n jsr say\n@r: rts', ' lda #14\n sta spawnt\n@r: rts'), ('@none: jmp roomclear', '@none: lda wave\n bne @cl\n lda #1\n sta cleared\n lda node\n tax\n lda #1\n sta done,x\n rts\n@cl: jmp roomclear'), (' lda #28\n sta strobe\n', ''),
 (' lda #4\n jsr playsfx\n ldx live', ' lda #6\n jsr say\n lda #9\n jsr playsfx\n ldx live'), ('khp: .byte 9,7,13', 'khp: .byte 6,9,16'), (' ldx kind\n cpx #1\n bne @g', ' ldx kind\n cpx #9\n bne @g'),
 (' lda #34\n sta e_tm,x\n lda #1\n sta e_on,x', ' lda #16\n sta e_tm,x\n lda #1\n sta e_on,x'),
 ('@strike: lda #1\n sta e_st,x\n lda #60\n sta e_tm,x\n', '''@strike: lda #1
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
@imp: '''), ('; drift sideways', 'hitch: .byte 70,110,160\nhdmg: .byte 6,9\n; drift sideways'), (' lda #60\n cmp', ' lda #60\n cmp') if ' lda #60\n cmp' in h else ('drift: lda e_dr,x', 'drift: lda e_dr,x'))
h = R(h, ('spawn: stx t4\n', """spawn: stx t4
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
"""))
h = h.replace(" clc\n adc #2\n sta bkd\n jmp setspal", " clc\n adc #2\n sta bkd\n ora #1\n sta bkd5\n jmp setspal")
assert 'sta bkd5' in h
h = R(h, (' jsr drawen\n@r: rts', ' jsr drawen\n jsr drawbar\n@r: rts'), (' jsr items\n', ' jsr items\n jsr updbar\n'), ('enter: lda #1\n sta mode\n', 'enter: lda #1\n sta mode\n jsr loadbar\n'),
 ('@miss: rts\nehw:', '@miss: jmp shotbar\nehw:'), (' sta ward\n sta lastthr\n', ' sta ward\n sta lastthr\n ldx #19\n@bd: sta brdone,x\n dex\n bpl @bd\n'), ('; ---- encounters', """dwait: ldx #12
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
; ---- encounters"""))
# clear message + drop
i = h.index('roomclear: lda #1'); j = h.index('enemies: lda frame'); h = h[:i] + '''roomclear: lda #1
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

''' + h[j:]
h = R(h, (' lda #92\n clc\n adc gbob,x', ' lda #132\n clc\n adc #0'))
# armor soaks a third
i = h.index('damage: sta t0'); j = h.index('; ---- weapons & ward'); h = h[:i] + '''damage: sta t0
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

''' + h[j:]
i = h.index('@g: lda #0\n sta wardon'); j = h.index(' ; bolts first'); h = h[:i] + '''@g: lda cool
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
''' + h[j:]
h = R(h, (' lda mode\n cmp #4\n bne @en\n jmp bosshit\n@en:', ' \n'), ('wdmg: .byte 3,4', 'wdmg: .byte 3,12\nwcool: .byte 15,34'), ('@kill: lda #5\n sta e_st,x', '''@kill: inc kills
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
 sta e_st,x'''), ('ehw: .byte', 'drop: .byte 5,4\nehw: .byte'))
i = h.index('@snd: lda #2\n jmp playsfx') ; h = h[:i] + h[i:]
h = R(h, (' lda #24\n sta e_tm,x\n lda #3\n jmp playsfx', ' lda #30\n sta e_tm,x\n rts'))
# exit
i = h.index('ending: lda #0'); h = h[:i] + '''ending: lda #7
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
'''
h = h.replace(' jsr weapons\n jsr enemies', ' jsr weapons\n jsr enemies')
import test10
open('doom_test.s' if test10.ON else 'doom.s', 'w').write(test10.patch(g + h) if test10.ON else g + h)
