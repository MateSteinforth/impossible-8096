#!/usr/bin/env python3
"""PETSCII tower for PETs without a CRTC (3032): builds petscii.prg and petscii.lbl
One step per picture, 60 a second. retrace -> blit the picture composed last time, top to bottom, ahead of the beam ->
keys, sound, logic -> compose the next picture in buffers. A timer interrupt in between races the beam for 16 scanlines:
it changes the four characters under the hero on every line."""
import math,os,sys
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.dirname(HERE)]
from asm6502 import assemble
from tables import *
scr=lambda r,c: 0x8000+r*40+c
up=24; h=[round(44*(1-(1-t/up)**2)) for t in range(up+1)]; JV=[h[t+1]-h[t] for t in range(up)]; FV=[min(3,v) for v in JV[::-1]]+[3]
keys=[(4,0,4),(4,1,8),(9,2,64),(4,6,4),(4,7,8),(8,6,64),       # graphics keyboard: A D space, 4 6 0 on the number pad
  (3,0,4),(3,1,8),(8,2,64),(5,7,4),(3,7,8),(7,4,64)]           # the same on the business keyboard. both at once: no key means two things
CRT=[[49,40,41,15,49,0,25,37,0,7],[49,40,41,15,40,5,25,33,0,7]]      # what the rom sets up for rows of 8 lines at 50 and 60 Hz
MACHINE='''; which machine? the cursor registers of a crtc can be read back. crtc: 0 none, 1 50 Hz, 2 60 Hz
 lda #0
 sta crtc
 ldx #14
 stx $e880
 lda #$2a
 sta $e881
 ldy $e881
 cpy #$2a
 bne mc3
 lda #$15
 sta $e881
 ldy $e881
 cpy #$15
 bne mc3
 lda $e812                ; how long is a picture? 20000 cycles at 50 Hz
mc1: lda $e813
 bpl mc1
 lda #$ff
 sta $e845
 lda $e812
mc2: lda $e813
 bpl mc2
 inc crtc
 lda $e845
 cmp #$ff-$48
 ldx #9
 bcc mc4
 inc crtc
 ldx #19
mc4: ldy #9                 ; rows of 8 lines, at the speed that the machine has
mc5: sty $e880
 lda CRT,x
 sta $e881
 dex
 dey
 bpl mc5
mc3: ldx crtc
'''
def sc(s): return [ord(c)&63 for c in s]
HUD='SCORE 000000    HIGH 000000    LIVES 3  '; SCO,HIS,LIV=scr(23,6),scr(23,21),scr(23,37)
MSG=['PRESS SPACE TO CLIMB.  A/D OR 4/6 WALK  ','FLOOR 00 OF 14    TOWER 1               ','YOU MADE IT! 1000 POINTS.  NEXT TOWER   ','GAME OVER.  PRESS SPACE TO TRY AGAIN    ']; assert {len(m) for m in MSG+[HUD]}=={40}
POSE=[k+f for f in ('','_l') for k in ('stand','w1','w2','jump')]; HP=[HERO[k][y][c] for c in range(4) for k in POSE for y in range(16)]     # by column, pose, line
dbl=lambda l:[v for v in l for _ in (0,1)]
SF=[0]+dbl([150,130,112,98,86,76])+[0,230,250,0]+dbl([90,60,90,60,45])+[0]+dbl([200,250,180,250,220,250,240,250])+[0]+dbl([119,94,79,59,79,59,47,59,47,39,39,39])+[0]   # jump, landing, points, hit, top
SJ,SL,SPT,SHIT,ST=1,14,17,28,45; assert all(SF[i-1]==0 and SF[i] for i in (SJ,SL,SPT,SHIT,ST))
HMIN=(ROOF*32+8)+16
HDC=9484                                             # the same for a 4032 with a crtc, measured in VICE
HDC6=HDC-1750                                        # and at 60 Hz
TOP=3840+(FEET-2)*64*8-44; ENTRY=63                 # cycles from the retrace to the first write for the hero, and from the timer to there
HD=TOP-ENTRY+8                                           # + 8: the middle of the 36 cycles that work (test.py timing)
data=dict(TT=TT,HP=HP,MTAB=MTAB,BT=BT,OT=OT,LV=[v for L in LEVS for v in tabs(L)+[0]*128],MX=MX,MVIS=MVIS,KT=KT,HLT=HLT,FU=[TT[p*64+FULL] for p in range(8)],FL=[TT[(8+p)*64+FULL] for p in range(8)],SF=SF,JV=JV,FV=FV,
  KTL=[k*ROWS for k in range(8)],WF=[1,0,2,0],HUD=sc(HUD),MSGT=sc(''.join(MSG)),STR=[scr(r,c)-0x8000&255 for r,c in STARS],STH=[scr(r,c)>>8 for r,c in STARS],
  MF4=[4*f-1 for f in MF],MFLO=[f*32&255 for f in MF],MFHI=[f*32>>8 for f in MF],MA0=MA0,
  MSD=[(v if abs(v)==1 and st==i&1 else v//2 if abs(v)==2 else 0)&255 for st in (0,1) for l in MSPD for i,v in enumerate(l)],     # by step & 1, speed, monster
  KROW=[k[0] for k in keys],KBIT=[1<<k[1] for k in keys],KACT=[k[2] for k in keys],CRT=CRT[0]+CRT[1])
zp=['a','yl','yh','kn','inj','gnd','jt','fr','lt','an','st','tim','tow','sfx','late','usl','ush','warm','n','ph','sec','p','r0','fs','f','sl','lvh','ml','mr','tmp','floor','step','knp','prs','inv','lives','num','topf','mhd','hof','dl','mb','mi','mr3','mc','mv','bot','hpose','fu','fl','raced','crtc']
syms={z:2+i for i,z in enumerate(zp)}; q=2+len(zp)
for nm,k in dict(dp=2,tp=2,pp=2,mp=2,tu=2,tl=2,up_=2,kp=2,oc=12,RV=ROWS).items(): syms[nm]=q; q+=k
assert q<0x100
syms.update({'d_'+k:v for k,v in data.items()}); syms.update(HD=HD,HDC=HDC,HDC6=HDC6,BB=0x7c00,PB=0x7d00,MANG=0x7f00,MJ=0x7f08)
def blit():
    s=''
    for r in range(ROWS):
        s+=f'b{r}: ldx RV+{r}\n txa\n lsr\n bcs bp{r}\n'+''.join(f' lda BB+{c-X0},x\n sta {scr(r,c)}\n' for c in range(X0,X1))+f' jmp bn{r}\n'
        s+=f'bp{r}:\n'+''.join(f' lda PB-1+{c-X0},x\n sta {scr(r,c)}\n' for c in range(X0,X1))+f'bn{r}:\n'
    return s
def slab(ph):
    """one platform into the buffers at x, for one phase: upper row, lower row. y -> sector flags. runs of whole cells, one edge cell between them"""
    segs=[[]]; bnd=[]; secs=[SA[ph]]
    for i in range(16):
        k=CI[i*16+ph]
        if SA[i*16+ph]!=secs[-1]: bnd.append(None); segs.append([]); secs.append(SA[i*16+ph])
        if k: bnd.append((i,k)); segs.append([]); secs.append((secs[-1]+1)%16)
        else: segs[-1].append(i)
    o=C0-X0; two=lambda i:f' sta PB+{o+i},x\n'
    stone=lambda i:f' lda BB+{3*W+o+i}\n sta PB+{o+i},x\n lda BB+{o+i}\n sta PB+{W+o+i},x\n'
    full=lambda l:(' lda fu\n'+''.join(f' sta PB+{o+i},x\n' for i in l)+' lda fl\n'+''.join(f' sta PB+{W+o+i},x\n' for i in l)) if l else ''
    def edge(b,v,nv):
        if b is None: return ''
        i,k=b
        if v==nv: return full([i]) if v else stone(i)
        return f' ldy #{k|v|nv<<1}\n lda (tu),y\n sta PB+{o+i},x\n lda (tl),y\n sta PB+{W+o+i},x\n'
    test=lambda q:f' ldy #{q}\n lda (pp),y\n lsr\n'
    s=f'sl{ph}: {test(secs[0])} bcs s1_{ph}_0\n'
    for v in (0,1):
        for j,l in enumerate(segs):
            s+=f's{v}_{ph}_{j}:\n'+(full(l) if v else ''.join(stone(i) for i in l))
            if j==len(segs)-1: s+=' rts\n'; continue
            s+=test(secs[j+1])+f" {'bcs' if v else 'bcc'} t{v}_{ph}_{j}\n{edge(bnd[j],v,1-v)} jmp s{1-v}_{ph}_{j+1}\nt{v}_{ph}_{j}:\n{edge(bnd[j],v,v)}"
    return s
def sides():
    s=''
    for j,c in enumerate(OUTC):
        o=c-X0
        if j%3==0: s+=f' ldy #{OBASE[j//3]}\n lda (pp),y\n sta ml\n'
        s+=f' ldy ml\n lda (oc+{2*j}),y\n tay\n lda (tu),y\n sta PB+{o},x\n lda (tl),y\n sta PB+{W+o},x\n'
    return s
def race(row,n,cyc):
    """8 scanlines of 64 (or 50) cycles. y = line of the sprite. four writes in 32 cycles, somewhere between two passes of the beam"""
    pad={64:' jsr rare\n'+' nop\n'*5+' bit $00\n',50:' nop\n'*4+' bit $00\n'}[cyc]
    return f' ldx #8\nra{n}:\n'+''.join(f' lda HP+{c*128},y\n sta {scr(row,HX+c)}\n' for c in range(4))+f' iny\n{pad} dex\n bne ra{n}\n'
src=f"""
 .word nxt
 .word 2026
 .byte $9e,49,48,51,55,0
nxt: .word 0
entry: sei
 cld
 ldx #$ff
 txs
 lda #0
 ldx #$fd
clz: sta $01,x
 dex
 bne clz
 lda #12                 ; graphics character set
 sta $e84c
 lda #$3c                ; no kernal interrupt: we only look at its flag
 sta $e813
 lda #$7f
 sta $e84e
 lda #$c0                ; timer 1 = interrupt just before the hero's first line
 sta $e84e
 lda #<irq
 sta $90
 sta $0219               ; the first rom
 lda #>irq
 sta $91
 sta $021a
{MACHINE} lda hdl,x
 sta hdt
 lda hdh,x
 sta hdt+1
lda #$10                ; shift register = sound, timer 1 one shot
 sta $e84b
 lda #0
 sta $e84a
 ldx #0
cl1: lda #32
 sta $8000,x
 sta $8100,x
 sta $8200,x
 sta $8300,x
 sta BB,x
 sta PB,x
 inx
 bne cl1
 ldx #{len(STARS)-1}
st1: lda STR,x
 sta dp
 lda STH,x
 sta dp+1
 ldy #0
 lda #$2e
 sta (dp),y
 dex
 bpl st1
 ldx #39
hu1: lda HUD,x
 sta {scr(23,0)},x
 dex
 bpl hu1
 lda #1
 sta num
 jsr newtow
 lda #0
 sta st
 jsr setmsg
 jsr compose
 lda $e844
 lda $e812               ; forget old retraces
 cli
; ================= one step per picture
main: lda $e813            ; has the next retrace come already? then we were too slow
 bpl ma1
 lda warm
 beq ma1
 inc late
ma1: lda $e813
 bpl ma1
 lda $e812
pic: lda hdt              ; the last picture is complete
 sta $e844
 lda hdt+1
 sta $e845
 lda fr                  ; the pose that belongs to this picture
 asl
 asl
 asl
 asl
 sta hpose
 lda inv                 ; hit: he blinks
 and #4
 beq ma3
 lda #128
 sta hpose
ma3: lda #0
 sta raced
 jsr blit
shown: jsr logic
 jsr compose
 lda hdt+1               ; cycles used, in pages: the timer starts again after the interrupt
 ldx raced
 beq ma4
 asl
ma4: sec
 sbc $e845
 cmp ush
 bcc ma2
 ldx warm
 beq ma2
 sta ush
ma2: lda #1
 sta warm
 inc step
 jmp main
blit:
{blit()} rts
; ================= the hero, against the beam. the kernal has saved a, x and y
 .align 256
irq: bit $e844
 inc raced
 ldy hpose
 bmi ir1
 lda crtc
 bne ir2
{race(FEET-2,0,64)}{race(FEET-1,1,64)}ir1: pla
 tay
 pla
 tax
 pla
 rti
ir2:
{race(FEET-2,2,50)}{race(FEET-1,3,50)} jmp ir1
rare: rts
hdt: .word HD
hdl: .byte {','.join(str(v&255) for v in (HD,HDC,HDC6))}
hdh: .byte {','.join(str(v>>8) for v in (HD,HDC,HDC6))}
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
ls4: lda st                ; 0 waiting for space, 1 playing, 2 at the top
 cmp #1
 beq play
 cmp #2
 bne ls5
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
 lda #4
 sta lt
 dec a
 jmp lw2
lw1: lda #0
 sta lt
 inc a
lw2: inc an
 lda an
 lsr
 lsr
 and #3
 tay
 ldx WF,y
lw3: stx fr
 lda gnd
 beq lair
 jsr under
 bne lg1
 lda #0                  ; walked off the edge
 sta gnd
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
 bne lland
lf3: inc yl
 bne lf4
 inc yh
lf4: dec n
 bne lf2
lj9: lda #3
 sta fr
 bne lend
lland: jsr floors
lend: lda fr
 ora lt
 sta fr
; ================= monsters: move, hit, points
 lda step
 lsr
 lda mhd
 bcc mo0
 adc #14                 ; + 15 with the carry
mo0: sta hof
 ldx #{NM-1}
mo1: txa
 clc
 adc hof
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
 lda #150                ; hit
 sta inv
 lda #{SHIT}
 sta sfx
 dec lives
 dec {LIV}
 lda lives
 bne mo9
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
po1: cmp #58
 bcc po2
 sbc #10
 sta {SCO},x
 dex
 bmi po3
 lda {SCO},x
 adc #0                  ; carry is set
 jmp po1
po2: sta {SCO},x
po3: ldx #0
po4: lda {SCO},x
 cmp {HIS},x
 bcc po6
 bne po5
 inx
 cpx #6
 bne po4
 rts
po5: ldx #5
po7: lda {SCO},x
 sta {HIS},x
 dex
 bpl po7
po6: rts
; anything to stand on? z = no
under: lda a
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
 sta tmp
 lda yh                  ; floor = y / 32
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
 jsr lvp
 ldy tmp
 lda (up_),y
 and #1
un2: rts
; a = floor -> up_ = its sector flags
lvp: sta f
 lsr
 lsr
 lsr
 clc
 adc lvh
 sta up_+1
 lda f
 asl
 asl
 asl
 asl
 asl
 sta up_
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
 lda #150
 sta tim
 lda #{ST}
 sta sfx
 lda #2
 jsr setmsg
 ldx #2
 lda #1
 jmp points
fl4: rts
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
 rts
newtow: lda #<{BASE*32}
 sta yl
 lda #>{BASE*32}
 sta yh
 lda #0
 sta a
 sta fr
 sta lt
 sta inv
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
 ldx tow                 ; 4 pages a tower
 lda #>LV
nt1: dex
 bmi nt2
 clc
 adc #4
 bne nt1
nt2: sta lvh
 lda #1
 jsr setmsg
 lda num
 cmp #10
 bcc nt3
 lda #9
nt3: ora #48
 sta {scr(24,24)}
 rts
; ================= compose the next picture: rows of bricks and platforms in buffers, one kind of row for each screen row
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
 lda a
 and #15
 sta ph
 tax
 lda a
 lsr
 lsr
 lsr
 lsr
 sta sec
; stones: buffers for the four rows of a floor. two of them show the line between two courses, at any height
 ldx ph
 lda SLL,x
 sta co8+1
 lda SLH,x
 sta co8+2
 txa                     ; the other course is 8 units further
 eor #8
 tay
 lda p
 cmp #5
 bcs co7
{''.join(f' lda BT+{i*16},x{chr(10)} sta BB+{1*W+C0-X0+i}{chr(10)} lda BT+{i*16},y{chr(10)} sta BB+{3*W+C0-X0+i}{chr(10)}' for i in range(16))} ldy p
 lda HLT,y
{''.join(f' sta BB+{q*W+C0-X0+i}{chr(10)}' for q in (0,2) for i in range(16))} jmp co9
co7: 
{''.join(f' lda BT+{i*16},x{chr(10)} sta BB+{C0-X0+i}{chr(10)} lda BT+{i*16},y{chr(10)} sta BB+{2*W+C0-X0+i}{chr(10)}' for i in range(16))} ldy p
 lda HLT,y
{''.join(f' sta BB+{q*W+C0-X0+i}{chr(10)}' for q in (1,3) for i in range(16))}co9: ldx p                  ; whole cells of the two platform rows
 lda FU,x
 sta fu
 lda FL,x
 sta fl
 ldx ph
 txa                     ; oc = OT + cell*512 + phase*32
 lsr
 lsr
 lsr
 clc
 adc #>OT
 sta oc+1
{''.join(f' adc #2{chr(10)} sta oc+{2*j+1}{chr(10)}' for j in range(1,6))}
 txa
 asl
 asl
 asl
 asl
 asl
{''.join(f' sta oc+{2*j}{chr(10)}' for j in range(6))}
 ldx p
 txa                     ; tu = TT + p*64, tl = 512 further
 lsr
 lsr
 clc
 adc #>TT
 sta tu+1
 adc #2
 sta tl+1
 lda p
 lsr
 ror
 ror
 and #$c0
 sta tu
 sta tl
 lda r0                  ; kinds of rows
 and #3
 asl
 cpx #1                  ; carry: p > 0
 adc #0
 tay
 lda KTL,y
 sta kp
 lda #>KT
 sta kp+1
 ldy #{ROWS-1}
co1: lda (kp),y
 sta RV,y
 dey
 bpl co1
 lda #{ROOF*4}             ; sky above the roof
 sec
 sbc r0
 ldx p
 beq co2
 sbc #1
co2: tax
 bmi co4
 beq co4
 lda #{KS}
co3: cpx #{ROWS+1}
 bcs co3a
 sta RV-1,x
co3a: dex
 bne co3
co4: lda #0
 sta sl
co5: lda fs
 jsr lvp
 lda up_
 clc
 adc sec
 sta pp
 lda up_+1
 sta pp+1
 inc fs
 ldx sl
co8: jsr sl0
{sides()} lda sl
 clc
 adc #{2*W}
 sta sl
 cmp #{12*W}&255
 beq co6
 jmp co5
; monsters: their rows get buffers of their own, or lie in a platform row
co6: lda #0
 sta mb
 ldx #{NM-1}
cm1: lda MF4,x
 sec
 sbc r0
 cmp #{ROWS}
 bcs cm2
 sta mr3
 lda MANG,x
 sec
 sbc a
 tay
 lda MVIS,y
 bne cm3
cm2: dex
 bpl cm1
 rts
cm3: sta mv
 stx mi
 lda MX,y
 pha
 lsr
 lsr
 lsr
 sec
 sbc #{X0}
 sta mc
 pla                     ; tp = table + p*32 + shift*4
 and #7
 asl
 asl
 sta tp
 lda p
 asl
 asl
 asl
 asl
 asl
 ora tp
 sta tp
 lda #>MTAB+256          ; which lower half: over a platform or not
 sta bot
 lda mv
 bmi cm4
 lda MANG,x
 lsr
 lsr
 lsr
 lsr
 sta tmp
 lda MF4,x
 lsr
 lsr
 adc #0                  ; carry is set
 jsr lvp
 ldy tmp
 lda (up_),y
 lsr
 bcc cm4
 inc bot
cm4: ldy mr3
 beq cm5                 ; upper half is above the screen
 ldx mb
{''.join(f' lda BB+{2*W+i}{chr(10)} sta BB+{KM+i},x{chr(10)}' for i in range(W))} txa
 clc
 adc #{KM}
 sta RV-1,y
 adc mc
 sta dp
 lda #>BB
 sta dp+1
 lda #>MTAB
 sta tp+1
 jsr put
cm5: lda bot
 sta tp+1
 ldy mr3
 lda p
 beq cm6
 lda RV,y                ; the row with the top of the platform. rv = slot + 1
 clc
 adc mc
 sta dp
 lda #>PB
 adc #0
 sta dp+1
 lda dp
 bne cm8
 dec dp+1
cm8: dec dp
 jmp cm7
cm6: ldx mb
{''.join(f' lda BB+{3*W+i}{chr(10)} sta BB+{KM+W+i},x{chr(10)}' for i in range(W))} txa
 clc
 adc #{KM+W}
 sta RV,y
 adc mc
 sta dp
 lda #>BB
 sta dp+1
cm7: jsr put
 lda mb
 clc
 adc #{2*W}
 sta mb
 ldx mi
 jmp cm2
put: ldy #3
 bit mv
 bmi pu3
pu1: lda (tp),y
 beq pu2
 sta (dp),y
pu2: dey
 bpl pu1
 rts
pu3: tya                   ; behind the tower: only beside it
 clc
 adc mc
 sec
 sbc #{C0-X0}
 cmp #{C1-C0}
 bcc pu4
 lda (tp),y
 beq pu4
 sta (dp),y
pu4: dey
 bpl pu3
 rts
{''.join(slab(ph) for ph in range(16))}SLL: .byte {','.join(f'<sl{k}' for k in range(16))}
SLH: .byte {','.join(f'>sl{k}' for k in range(16))}
 .align 256
"""
for k in data: src+=f'{k}: .data d_{k}\n'
src+='END:\n'
code,s=assemble(src,0x401,syms)
assert s['END']<=0x7c00,hex(s['END']); assert s['irq']>>8==s['irqe']>>8 and not s['HP']&255; assert not (s['TT']|s['MTAB']|s['BT']|s['OT']|s['LV']|s['KT'])&255; assert KM+6*W<=256
if __name__=='__main__':
    open(f'{HERE}/petscii.prg','wb').write(b'\x01\x04'+code)
    open(f'{HERE}/petscii.lbl','w').write(''.join(f'al {v:06x} .{k}\n' for k,v in s.items() if isinstance(v,int) and v>=0x400 or k in zp))
    print('ok, ends at',hex(s['END']))
