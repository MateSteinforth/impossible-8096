#!/usr/bin/env python3
"""PETSCII tower for PETs with 8K or 16K: builds tower8k.prg. The same picture as ../petscii (see tables.py there), one step
every two pictures. What the big version keeps in unrolled code and tables is worked out here, and the setup code lies where
the map of the tower goes later."""
import math,os,sys
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.dirname(HERE),os.path.dirname(HERE)+'/petscii']
from asm6502 import assemble
from tables import *
import importlib.util
_s=importlib.util.spec_from_file_location('big',os.path.dirname(HERE)+'/petscii/build.py'); big=importlib.util.module_from_spec(_s); _s.loader.exec_module(big)
scr,keys,HD0,HDC,HDC6,CRT,MACHINE,POSE,SCO,HIS,LIV,HUD,MSG,sc=big.scr,big.keys,big.HD,big.HDC,big.HDC6,big.CRT,big.MACHINE,big.POSE,big.SCO,big.HIS,big.LIV,big.HUD,big.MSG,big.sc
SPEED=2                                                                # pictures a step
JV=[a+b for a,b in zip(big.JV[::2],big.JV[1::2])]; FV=[a+b for a,b in zip(big.FV[:24:2],big.FV[1:24:2])]; FV+=[6] if FV[-1]!=6 else []
SF=[0,150,130,112,98,86,76,0,230,0,90,60,90,60,45,0,200,250,180,250,220,250,240,250,0,119,94,79,59,79,59,47,59,47,39,39,39,0]
SJ,SL,SPT,SHIT,ST=1,8,10,16,25
HMIN=big.HMIN; HD,HDC,HDC6=HD0+8,HDC+9,HDC6+9;                      # the middle of the window that works (petscii/test.py timing)
FR=[16640,20000,16650]
B0=0x027a; B=lambda kind,cell=0:B0+kind*W+cell                         # buffers in the cassette buffers: 4 rows of stones, sky, 6 * 2 platform rows
MG=0x100; MANG=0x3f0; MJ=0x3f5; assert B(17)<=MANG
# ---- tables
masks=[[0]*96 for _ in range(5)]                                       # [sector][cell*16+phase] pixels beside the tower, near or far
for j,c in enumerate(OUTC):
    sg=1 if c>=C1 else -1; base=2 if sg>0 else -6
    for p in range(16):
        for i in range(8):
            x=c*8+i+.5
            if abs(x-160)>RP: continue
            a=ang(x,RP)
            for s in (math.floor((a+p)/16)-base,math.floor((sg*128-a+p)/16)-base): masks[s][j*16+p]|=1<<(7-i)
def runclass(b):                                                       # what the 6502 does
    if not b: return BLANK
    k=0
    if b&128:
        while b<<k&128: k+=1
        return LEFT-1+k
    while b>>k&1: k+=1
    return RIGHT+k
for j in range(6):
    for p in range(16):
        for m in range(32):
            b=0
            for i in range(5): b|=masks[i][j*16+p] if m>>i&1 else 0
            assert runclass(b)==OT[(j*16+p)*32+m]
SC=[((SA[i]+8)%16-8+6)<<3|CI[i]>>2 for i in range(256)]
TS=[TT[i*64+c] for i in range(16) for c in range(48)]
mt=lambda v,p,k,i:MTAB[v*256+p*32+k*4+i]
E0=[mt(v,p,k,0) for v in range(3) for p in range(8) for k in range(8)]; E3=[mt(v,p,k,3) for v in range(3) for p in range(8) for k in range(8)]
EM=[mt(v,p,0,1) for v in range(3) for p in range(8)]; assert all(mt(v,p,k,i)==EM[v*8+p] for v in range(3) for p in range(8) for k in range(8) for i in (1,2))
QS=[round(RM*math.sin(i/U)) for i in range(65)]
def mx(i):
    j=i&127; j=128-j if j>64 else j; return 148-QS[j] if i&128 else 148+QS[j]
for i in range(256):
    assert mx(i)==MX[i]; v=1 if not (i+63)&128 else 128 if mx(i)<96 or mx(i)>200 else 0; assert v==MVIS[i],(i,v,MVIS[i])
body=[HERO[k][y][c] for k in ('stand','stand_l') for c in range(4) for y in range(11)]; legs=[HERO[k][y][c] for k in POSE for c in range(4) for y in range(11,16)]
for k in POSE: assert HERO[k][:11]==HERO['stand_l' if k.endswith('_l') else 'stand'][:11]
data=dict(TS=TS,SC=SC,BT=BT,E0=E0,E3=E3,EM=EM,QS=QS,BODY=body,LEGS=legs,LVL=[b for L in LEVS for f in range(ROOF,BASE+1) for b in (L[f]&255,L[f]>>8)],
  MSGT=sc(''.join(MSG)),SF=SF,JV=JV,FV=FV,HLT=HLT,WF=[1,0,2,0],MF4=[4*f-1 for f in MF],MFLO=[f*32&255 for f in MF],MFHI=[f*32>>8 for f in MF],MA0=MA0,MSD=[v&255 for l in MSPD for v in l],
  KROW=[k[0] for k in keys],KBIT=[1<<k[1] for k in keys],KACT=[k[2] for k in keys],KLO=[B(k)&255 for k in range(17)],KHI=[B(k)>>8 for k in range(17)],**{f'MK{i}':m for i,m in enumerate(masks)})
once=dict(STR=[scr(r,c)-0x8000&255 for r,c in STARS],STH=[scr(r,c)>>8 for r,c in STARS],HUDT=sc(HUD),CRT=CRT[0]+CRT[1])      # only for the setup
zp='''a yl yh kn inj gnd jt fr lt an st tim tow sfx late warm n ph sec p r0 fs f sl ml tmp floor knp prs inv lives num topf mhd dl mb mi mr3 mc mk mv t t2 hpose raced crtc
er eh cl i ps sb kd'''.split()
syms={z:2+i for i,z in enumerate(zp)}; q=2+len(zp)
for nm,k in dict(dp=2,pp=2,tu=2,tl=2,lm=2,RS=ROWS,RMO=ROWS,SZ=16).items(): syms[nm]=q; q+=k
assert q<=0x90,hex(q); q=0x92
for nm,k in dict(HB=64,CZ=16,PL=17).items(): syms[nm]=q; q+=k
assert q<=0x100
syms.update({'d_'+k:v for k,v in (*data.items(),*once.items())}); syms.update(MG=MG,MANG=MANG,MJ=MJ)
def race(row,n):
    """8 scanlines of 64 cycles, or 50 with a crtc"""
    return f' ldx #8\nra{n}:\n'+''.join(f' lda HB+{c*16},y\n sta {scr(row,HX+c)}\n' for c in range(4))+f' iny\n lda crtc\n bne rb{n}\n jsr rare\n bit $00\nrb{n}: nop\n bit $00\n dex\n bne ra{n}\n'
nl='\n'
def inner():
    """the 16 cells before the tower, both rows of a platform. x = slot * 44"""
    s=''
    for i in range(16):
        o=C0-X0+i
        s+=f' ldy SZ+{i}\n lda (pp),y\n and #3\n ora CZ+{i}\n tay\n lda (tu),y\n bne su{i}\n lda {B(3,o)}\nsu{i}: sta {B(5,o)},x\n lda (tl),y\n bne sv{i}\n lda {B(0,o)}\nsv{i}: sta {B(6,o)},x\n'
    return s
src=f"""
 .word nxt
 .word 2026
 .byte $9e,49,48,51,55,0
nxt: .word 0
entry: jmp init
; ================= one step every two pictures
start: jsr newtow
 lda #0
 sta st
 jsr setmsg
 jsr compose
 lda #2
 sta raced
main: lda raced             ; the race of the second picture is over?
 cmp #2
 bcc main
 bne ma0                 ; too slow: the third picture has begun
 lda $e845
hdc: cmp #0
 bcs ma1
ma0: lda warm
 beq ma1
 inc late
ma1: lda #1
 sta warm
 lda $e812
ma2: lda $e813              ; retrace
 bpl ma2
 lda $e812
pic: ; the last picture is complete
hd0: lda #0                 ; timer 1: to the hero's first line, then again after exactly one picture
 sta $e844
hd1: lda #0
 sta $e845
fr0: lda #0
 sta $e846
fr1: lda #0
 sta $e847
 lda #0
 sta raced
 lda inv                 ; hit: he blinks
 and #4
 asl
 asl
 asl
 asl
 asl
 sta hpose
 bne ma3
; the sprite for this pose: 11 lines of body, 5 of legs, column by column
 ldx #0
 lda fr
 cmp #4
 bcc po1
 ldx #44
po1: asl
 asl
 adc fr
 asl
 asl
 sta t
 ldy #0
po2: lda #11
 sta n
po3: lda BODY,x
 sta HB,y
 inx
 iny
 dec n
 bne po3
 stx t2
 ldx t
 lda #5
 sta n
po4: lda LEGS,x
 sta HB,y
 inx
 iny
 dec n
 bne po4
 stx t
 ldx t2
 cpy #64
 bne po2
; the picture, top to bottom, ahead of the beam
ma3: lda #<{scr(0,X0)}
 sta dp
 lda #>{scr(0,X0)}
 sta dp+1
 ldx #0
bl1: ldy RS,x
 lda KLO,y
 sta pp
 lda KHI,y
 sta pp+1
 ldy #{W-1}
{''.join(f' lda (pp),y{nl} sta (dp),y{nl}'+(' dey'+nl if i<W-1 else '') for i in range(W))} ldy RMO,x
 bmi bl4
 lda #4                  ; a monster in this row
 sta n
 lda MG,y
 sta mc
bl2: iny
 lda MG,y
 beq bl3
 sty t
 ldy mc
 sta (dp),y
 ldy t
bl3: inc mc
 dec n
 bne bl2
bl4: lda dp
 clc
 adc #40
 sta dp
 bcc bl5
 inc dp+1
bl5: inx
 cpx #{ROWS}
 bne bl1
shown: jsr logic
 jsr compose
 lda raced
 sta er
 lda $e845
 sta eh
 jmp main
; ================= the hero, against the beam. the kernal has saved a, x and y
 .align 256
irq: bit $e844
 inc raced
 ldy hpose
 bmi ir1
{race(FEET-2,0)}{race(FEET-1,1)}ir1: pla
 tay
 pla
 tax
 pla
 rti
rare: rts
irqe:
; ================= logic
logic: ldx #{len(keys)-1}
 lda inj
 sta kn
lk1: lda KROW,x
 sta $e810
 lda $e812
 and KBIT,x
 bne lk2
 lda KACT,x
 ora kn
 sta kn
lk2: dex
 bpl lk1
 lda kn                  ; new presses only
 tax
 eor knp
 and kn
 and #64
 sta prs
 stx knp
 ldx sfx
 beq ls2
 lda SF,x
 sta $e848
 beq ls1
 inc sfx
 lda #$0f
 bne ls0
ls1: sta sfx
ls0: sta $e84a
ls2: lda inv
 beq ls4
 dec inv
ls4: ldx st                ; 0 waiting for space, 1 playing, 2 at the top
 dex
 beq play
 bmi ls5
 dec tim
 bne ls3
 inc num
 ldx tow                 ; next tower, faster monsters; after the third they keep their speed
 inx
 cpx #3
 bcc ls6
 ldx #0
ls6: stx tow
 lda mhd
 cmp #10
 beq ls7
 adc #5
 sta mhd
ls7: jmp newtow
ls5: lda prs
 beq ls3
 ldx #5                  ; new game
 lda #48
ls8: sta {SCO},x
 dex
 bpl ls8
 lda #51
 sta {LIV}
 lda #3
 sta lives
 lda #0
 sta tow
 sta mhd
 lda #1
 sta num
 jmp newtow
ls3: lda #0                ; no control over the hero
 sta kn
play: ldx #0
 lda kn
 and #12
 beq lw3
 cmp #12
 beq lw3
 cmp #4
 bne lw1
 sta lt
 dec a
 dec a
 jmp lw2
lw1: stx lt
 inc a
 inc a
lw2: inc an
 lda an
 lsr
 and #3
 tay
 ldx WF,y
lw3: stx fr
 lda gnd
 beq lair
 jsr under
 bne lg1
 sta gnd                 ; walked off the edge
 lda #{len(JV)}
 sta jt
 bne lair
lg1: lda kn
 and #64
 beq lend
 lda #0
 sta gnd
 sta jt
 lda #{SJ}
 sta sfx
lair: ldx jt
 cpx #{len(JV)}
 bcs lfall
 inc jt
 lda yl
 sec
 sbc JV,x
 sta yl
 bcs la1
 dec yh
la1: lda yh
 bne lj9
 lda yl
 cmp #{HMIN}
 bcs lj9
 lda #{HMIN}             ; the roof is solid
 sta yl
 lda #{len(JV)}
 sta jt
 bne lj9
lfall: lda FV-{len(JV)},x
 sta n
 cpx #{len(JV)+len(FV)-1}
 bcs lf1
 inc jt
lf1: lda n
 beq lj9
lf2: lda yl
 and #31
 bne lf3
 jsr under
 beq lf3
 lda #1
 sta gnd
 lda #{SL}
 sta sfx
 jsr floors
 jmp lend
lf3: inc yl
 bne lf4
 inc yh
lf4: dec n
 bne lf2
lj9: lda #3
 sta fr
lend: lda fr
 ora lt
 sta fr
; ================= monsters: move, hit, points
 ldx #{NM-1}
mo1: txa
 clc
 adc mhd
 tay
 lda MANG,x
 clc
 adc MSD,y
 sta MANG,x
 lda st
 cmp #1
 bne mo9
 lda MFLO,x              ; dl = how high his feet are above the monster's platform
 sec
 sbc yl
 sta dl
 lda MFHI,x
 sbc yh
 beq mo2
 cmp #$ff
 bne mo8
 lda dl
 cmp #245                ; he comes from below: only his head counts
 bcc mo8
 jsr close
 bcs mo8
 bcc mo4
mo2: lda dl
 cmp #32
 bcs mo8
 jsr close
 bcs mo8
 lda dl
 cmp #8
 bcs mo5
mo4: lda inv
 bne mo9
 lda #75                 ; hit
 sta inv
 lda #{SHIT}
 sta sfx
 dec {LIV}
 dec lives
 bne mo9
 lda lives
 sta st                  ; game over
 lda #3
 stx mi
 jsr setmsg
 ldx mi
 jmp mo9
mo5: lda gnd
 ora MJ,x                ; in the air above it: points, once per pass
 bne mo9
 inc MJ,x
 lda #{SPT}
 sta sfx
 stx mi
 ldx #4
 lda #5
 jsr points
 ldx mi
 jmp mo9
mo8: lda MANG,x            ; far enough away: may score again
 sec
 sbc a
 clc
 adc #24
 cmp #49
 bcc mo9
 lda #0
 sta MJ,x
mo9: dex
 bpl mo1
 rts
; carry clear: monster x is right where he is
close: lda MANG,x
 sec
 sbc a
 clc
 adc #8
 cmp #17
 rts
; add a to digit x of the score, keep the high score
points: clc
 adc {SCO},x
pn1: cmp #58
 bcc pn2
 sbc #10
 sta {SCO},x
 dex
 bmi pn3
 lda {SCO},x
 adc #0                  ; carry is set
 jmp pn1
pn2: sta {SCO},x
pn3: ldx #0
pn4: lda {SCO},x
 cmp {HIS},x
 bcc pn6
 bne pn5
 inx
 cpx #6
 bne pn4
 rts
pn5: ldx #5
pn7: lda {SCO},x
 sta {HIS},x
 dex
 bpl pn7
pn6: rts
; anything to stand on? z = no
under: lda yh              ; floor = y / 32
 asl
 asl
 asl
 sta f
 lda yl
 lsr
 lsr
 lsr
 lsr
 lsr
 ora f
 sta f
 jsr fmap
 lda a
 sec
 sbc #4
 jsr un1
 bne un2
 lda a
 clc
 adc #4
un1: lsr
 lsr
 lsr
 lsr
 tay
 lda (pp),y
 and #1
un2: rts
; a = floor -> pp = its sectors: 24 bytes, each with this sector and the next four
fmap: sec
 sbc #{ROOF}
 cmp #16
 bcc mp1
 lda #16                 ; nothing there
mp1: asl
 asl
 asl
 sta t
 ldx #0
 stx pp+1
 asl
 rol pp+1
 adc t                   ; (carry is clear)
 bcc mp2
 inc pp+1
 clc
mp2: adc #<LV
 sta pp
 lda pp+1
 adc #>LV
 sta pp+1
 rts
floors: lda st             ; landed: a new floor?
 cmp #1
 bne fl4
 lda f
 cmp topf
 bcs fl4
 sta topf
 lda #{BASE}
 sec
 sbc f
 sta floor
 ldx #48
fl1: cmp #10
 bcc fl2
 sbc #10
 inx
 bne fl1
fl2: ora #48
 sta {scr(24,7)}
 stx {scr(24,6)}
 lda floor
 cmp #{BASE-GOAL}
 beq fl5
 ldx #3
 lda #1
 jmp points              ; 100
fl5: inc st                ; the top: 1000
 lda #75
 sta tim
 lda #{ST}
 sta sfx
 lda #2
 jsr setmsg
 ldx #2
 lda #1
 jmp points
; message a
setmsg: tax
 lda #<MSGT
 sta dp
 lda #>MSGT
 sta dp+1
sm1: dex
 bmi sm2
 lda dp
 clc
 adc #40
 sta dp
 bcc sm1
 inc dp+1
 bne sm1
sm2: ldy #39
sm3: lda (dp),y
 sta {scr(24,0)},y
 dey
 bpl sm3
fl4: rts
newtow: lda #<{BASE*32}
 sta yl
 lda #>{BASE*32}
 sta yh
 lda #0
 sta a
 sta fr
 sta lt
 sta inv
 sta warm                ; this step may take longer
 lda #1
 sta gnd
 sta st
 lda #{BASE}
 sta topf
 ldx #{NM-1}
nt4: lda MA0,x
 sta MANG,x
 lda #0
 sta MJ,x
 dex
 bpl nt4
 lda tow                 ; the map: 16 floors of 16 sectors
 asl
 asl
 asl
 asl
 asl
 sta n
 lda #{ROOF}
 sta f
nt5: lda f
 jsr fmap
 ldx n
 lda LVL,x
 sta t
 lda LVL+1,x
 sta t2
 inx
 inx
 stx n
 ldy #31
 lda #0
 sta tmp
nt6: lda t2                ; next sector, backwards round the tower
 asl
 rol t
 rol t2
 lda t
 lsr
 rol tmp
 lda tmp
 and #31
 cpy #24
 bcs nt7
 sta (pp),y
nt7: dey
 bpl nt6
 inc f
 lda f
 cmp #{BASE+1}
 bne nt5
 jsr fmap                 ; and one empty floor
 ldy #23
 lda #0
nt8: sta (pp),y
 dey
 bpl nt8
 lda #1
 jsr setmsg
 lda num
 cmp #10
 bcc nt3
 lda #9
nt3: ora #48
 sta {scr(24,24)}
 rts
; ================= compose the next picture: rows of stones and platforms in buffers, one kind of row for each screen row
compose: lda yl
 sec
 sbc #{FEET*8}
 sta tmp
 lda yh
 sbc #0
 sta n
 lda tmp
 and #7
 sta p
 lda n
 lsr
 ror tmp
 lsr
 ror tmp
 lsr
 ror tmp
 lda tmp
 sta r0
 clc
 adc #3
 lsr
 lsr
 sta fs
 sta f
 lda a
 and #15
 sta ph
 lda a
 lsr
 lsr
 lsr
 lsr
 sta sec
 sec
 sbc #6
 and #15
 sta sb
; the four rows of a floor: joints a and b, and the line between two courses, at any height
 ldx p
 lda HLT,x
 sta kd
 lda #<{B(0,3)}
 cpx #5
 bcs co1
 adc #{W}
co1: sta co5+1
 clc
 adc #{2*W}
 sta co6+1
 lda #<{B(0,3)}
 cpx #5
 bcc co2
 adc #{W-1}
co2: sta co7+1
 clc
 adc #{2*W}
 sta co8+1
 lda ph
 ora #240
 tax
 ldy #15
co4: lda SC,x              ; where the sector edges are in this phase
 and #7
 asl
 asl
 sta CZ,y
 lda SC,x
 lsr
 lsr
 lsr
 clc
 adc sb
 sta SZ,y
 lda BT,x
co5: sta $0200,y
 txa
 eor #8
 tax
 lda BT,x
co6: sta $0200,y
 lda kd
co7: sta $0200,y
co8: sta $0200,y
 txa
 eor #8
 sec
 sbc #16
 tax
 dey
 bpl co4
; kinds of rows
 lda #{4*ROOF}
 ldx p
 beq kr0
 lda #{4*ROOF-1}
kr0: sta t
 lda r0
 sta t2
 ldx #0
kr1: lda #$ff
 sta RMO,x
 lda t2
 cmp t
 lda #4                  ; sky
 bcc kr3
 lda t2
 and #3
 beq kr2
 cmp #3
 bne kr3
 ldy p
 beq kr3
 dey
 ldy #5
 bne kr4
kr2: ldy #6
kr4: sty tmp
 ldy t2
 iny
 tya
 lsr
 lsr
 sec
 sbc fs
 asl
 adc tmp                 ; (carry is clear)
kr3: sta RS,x
 inc t2
 inx
 cpx #{ROWS}
 bne kr1
; tables for this height: tu = TS + p*48, tl = 384 further
 lda #0
 sta tu+1
 lda p
 asl
 asl
 asl
 asl
 sta t
 asl
 adc t                   ; (carry is clear)
 bcc tb1
 inc tu+1
 clc
tb1: adc #<TS
 sta tu
 lda tu+1
 adc #>TS
 sta tu+1
 lda tu
 clc
 adc #<384
 sta tl
 lda tu+1
 adc #>384
 sta tl+1
; six platforms
 lda #0
 sta sl
pl0: lda f
 jsr fmap
 inc f
 ldx sl
{inner()} lda sb               ; beside the tower: put the pixels of the sectors together
 sta t
 lda ph
 sta i
 lda #<{B(5)}
 clc
 adc sl
 sta dp
 lda #>{B(5)}
 adc #0
 sta dp+1
 lda #0
 sta cl
pl1: ldy t
 lda (pp),y
 sta ml
 ldy i
 lda #0
{''.join(f' lsr ml{nl} bcc pm{b}{nl} ora MK{b},y{nl}pm{b}:{nl}' for b in range(5))} ldy #{BLANK}
 tax
 beq pl5
 bpl pl3
 ldy #{LEFT-1}
pl2: iny
 asl
 bcs pl2
 dey
 bcc pl5
pl3: iny
 lsr
 bcs pl3
 dey
pl5: sty ps
 lda (tu),y
 ldy cl
 sta (dp),y
 ldy ps
 lda (tl),y
 pha
 lda cl
 clc
 adc #{W}
 tay
 pla
 sta (dp),y
 lda i
 clc
 adc #16
 sta i
 inc cl
 lda cl
 cmp #3
 bne pl6
 lda #{W-3}
 sta cl
 lda t                   ; the right side sees other sectors
 adc #7                  ; (carry is set)
 sta t
pl6: lda cl
 cmp #{W}
 bne pl1
 lda sl
 clc
 adc #{2*W}
 sta sl
 cmp #{12*W}&255
 beq mn0
 jmp pl0
; monsters
mn0: lda #0
 sta mb
 ldx #{NM-1}
mn1: stx mi
 lda MF4,x
 sec
 sbc r0
 cmp #{ROWS}
 bcs mn9
 sta mr3
 lda MANG,x
 sec
 sbc a
 sta t                   ; angle seen from us. x = 148 + 76 sin
 and #127
 cmp #65
 bcc mn2
 eor #127
 adc #0                  ; 128 - angle (carry is set)
mn2: tay
 lda QS,y
 bit t
 bpl mn3
 eor #$ff
 sec
 adc #148
 jmp mn4
mn3: clc
 adc #148
mn4: tay
 lda t
 clc
 adc #63
 and #128
 sta mv                  ; 128 = behind the tower
 bpl mn5
 cpy #96
 bcc mn5
 cpy #201
 bcc mn9
mn5: tya
 lsr
 lsr
 lsr
 sec
 sbc #{X0}
 sta mc
 lda p                   ; mk = p*8 + shift
 asl
 asl
 asl
 sta mk
 tya
 and #7
 ora mk
 sta mk
 ldy #0                  ; upper half
 ldx mr3
 beq mn6
 dex
 jsr mput
mn6: ldy #1                 ; lower half: over a platform or not?
 lda mv
 bmi mn7
 ldx mi
 lda MF4,x
 lsr
 lsr
 adc #0                  ; (carry is set)
 jsr fmap
 ldx mi
 lda MANG,x
 jsr un1
 tay
 iny
mn7: ldx mr3
 jsr mput
mn9: ldx mi
 dex
 bpl mn1
 rts
; four characters for row x: y = 0 upper half, 1 lower half, 2 lower half over a platform
mput: lda mb
 sta RMO,x
 tya
 asl
 asl
 asl
 sta t
 asl
 asl
 asl
 ora mk
 tay
 ldx mb
 lda mc
 sta MG,x
 lda E0,y
 sta MG+1,x
 lda E3,y
 sta MG+4,x
 lda t
 ora p
 tay
 lda EM,y
 sta MG+2,x
 sta MG+3,x
 ldy #4
 lda mc
 sta t
mu1: lda mv                ; behind the tower: only beside it
 bpl mu2
 lda t
 sec
 sbc #{C0-X0}
 cmp #{C1-C0}
 bcs mu2
 lda #0
 sta MG+1,x
mu2: inc t
 inx
 dey
 bne mu1
 inx
 stx mb
 rts
"""
for k in data: src+=f'{k}: .data d_{k}\n'
src+=f"""LV:
init: sei
 cld
 ldx #$ff
 txs
 lda #0
 ldx #$fd
in1: sta $01,x
 dex
 bne in1
 lda #12                 ; graphics character set
 sta $e84c
 lda #$3c                ; no kernal interrupt: we only look at its flag
 sta $e813
 lda #$7f
 sta $e84e
 lda #$c0
 sta $e84e
 lda #<irq
 sta $90
 sta $0219               ; the first rom
 lda #>irq
 sta $91
 sta $021a
 lda #$10
 sta $e84b
{MACHINE} beq in7
 lda #$55                ; 80 columns (8016)? then its screen has 2K, and $8400 is not $8000 again
 sta $8000
 asl
 sta $8400
 eor $8000
 beq in7
 inx
 inx
 lda #1                  ; 40 columns in the middle: 20 pairs of characters a line
 sta $e880
 lda #20
 sta $e881
 lda #2
 sta $e880
 lda #31
 sta $e881
in7: lda hdl,x
 sta hd0+1
 lda hdh,x
 sta hd1+1
 sta hdc+1
 inc hdc+1
 lda frl,x
 sta fr0+1
 lda frh,x
 sta fr1+1
 lda #$50                ; shift register = sound, timer 1 free running
 sta $e84b
 ldx #0
 lda #32
in2: sta $8000,x
 sta $8100,x
 sta $8200,x
 sta $8300,x
 sta {B0},x
 sta {MANG-256},x
 inx
 bne in2
 ldx #{len(STARS)-1}
in3: lda STR,x
 sta dp
 lda STH,x
 sta dp+1
 ldy #0
 lda #$2e
 sta (dp),y
 dex
 bpl in3
 ldx #39
in4: lda HUDT,x
 sta {scr(23,0)},x
 dex
 bpl in4
 lda #1
 sta num
 lda $e844
 cli
 jmp start
hdl: .byte {','.join(str(v&255) for v in (HD,HDC,HDC6,HDC-9,HDC6-9))}
hdh: .byte {','.join(str(v>>8) for v in (HD,HDC,HDC6,HDC-9,HDC6-9))}
frl: .byte {','.join(str(v-2&255) for v in FR+FR[1:])}
frh: .byte {','.join(str(v-2>>8) for v in FR+FR[1:])}
"""
for k in once: src+=f'{k}: .data d_{k}\n'
src+='END:\n'
code,s=assemble(src,0x401,syms); TOPMEM=max(s['END'],s['LV']+17*24)
if __name__=='__main__':
    print('ends at',hex(s['END']),'with the map',hex(TOPMEM),'free',0x2000-TOPMEM)
    assert s['irq']>>8==s['irqe']>>8; assert TOPMEM<=0x2000
    open(f'{HERE}/tower8k.prg','wb').write(b'\x01\x04'+code)
    open(f'{HERE}/tower8k.lbl','w').write(''.join(f'al {v:06x} .{k}\n' for k,v in s.items() if isinstance(v,int) and v>=0x3f0 or k in zp))
