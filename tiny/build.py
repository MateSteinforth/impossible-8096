#!/usr/bin/env python3
"""PETSCII tower for the PET 2001-4: builds tower4k.prg. Program, tables and all have to fit in 3071 bytes, so everything in the
picture is worked out from one sine table: joints, platforms and monsters. Edges move in steps of two pixels.
A 4K PET has no crtc: 64 cycles a line, 260 lines, always."""
import math,os,sys
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.dirname(HERE),os.path.dirname(HERE)+'/petscii']
from asm6502 import assemble
import tables as T
from tables import G,VL,HL,HERO,LEVS,MF,MSPD,MA0,NM,ROOF,GOAL,BASE,block
FR=16640; ROWS,FEET,TOPR=19,11,2                                      # tower rows, row of the hero's feet, first row on the screen
X0,W,HX=9,22,18                                                       # columns 9..30: 3 beside the tower, 16 of the tower, 3 beside it
scr=lambda r,c:0x8000+r*40+c
S=[math.floor(64*math.sin(i*2*math.pi/128)+1e-9) for i in range(33)]  # 64 * sine, every other of 256 angles
# ---- characters. a pattern is 4 columns of 2 pixels, 8 = left
row=lambda P:sum(3<<(6-2*i) for i in range(4) if P>>(3-i)&1)
VB=[0]+[block(bytes([row(P)]*8)) for P in range(1,16)]
KM=[15,8,12,14]                                                       # sector edge at column k of a cell: what belongs to the left one
half=lambda P:(2 if P&12==12 else 0)|(1 if P&3==3 else 0)
def quarter(h,v): return block(bytes((0xf0 if h&2 else 0)|(15 if h&1 else 0) if v&(2 if y<4 else 1) else 0 for y in range(8))) if h and v else 0
Q=[quarter(h,v) for h in range(4) for v in range(4)]
VLO=[3,3,2,2,2,2,0,0]; VUP=[0,0,1,1,1,1,3,3]                         # which halves of a cell the lower and the upper row of a platform fill, at height p
ROWT=[0xa0]+[block(bytes([255]*(8-p)+[0]*p)) for p in range(1,8)]; ROWB=[0]+[block(bytes([0]*(8-p)+[255]*p)) for p in range(1,8)]
HLT=T.HLT; EYES=0xd7
MP=[15>>k for k in range(4)]+[15&~(15>>k) for k in range(4)]+[15>>k+2 for k in range(4)]+[15&~(15>>max(0,k-2)) for k in range(4)]   # monster: first and last cell, body and head
# ---- picture model, the same sums as the 6502
def sine(th):
    i=th&127; i=128-i if i>64 else i; return 64-S[i>>1] if th&128 else 64+S[i>>1]
def chars(p):
    if not p: return [0]*16,VB
    cu=[Q[half(P)*4+VUP[p]] for P in range(15)]+[ROWB[p]]; return cu,[Q[half(P)*4+VLO[p]] for P in range(15)]+[ROWT[p]]
def picture(L,a,y,mon=()):
    """ROWS rows of 22 characters"""
    p=y&7; r0=(y>>3)-FEET; fs=(r0+3)>>2; ph=a&15; sec=a>>4; cu,cl=chars(p)
    F=[];ML=[15]*23; sk=sec-4; th=-48-ph
    while len(F)<88:
        v=sine(min(th,64)&255); e=v+(v>>2)+(v>>3)>>1; ML[e>>2]=KM[e&3]; F+=[sk&15]*(e-len(F)); sk+=1; th+=16
    sky=[32]*W; st=[[32]*3+[HLT[p]]*16+[32]*3,list(sky),list(sky)]
    for q,f in ((2,ph),(1,ph^8)):
        for th in range(-48-f,65,16):
            v=sine(th&255)
            if v<128: st[q][3+(v>>3)]=VL[v&7]
    for q in (1,2): st[q][3]=VL[0]; st[q][18]=VL[7]
    kind=lambda q:0 if q&1==(p>4) else 1+(q>>1)
    rows=[]
    lev=lambda f:L[f] if ROOF<=f<=BASE else 0
    def slab(f,low):
        lit=lambda s:lev(f)>>(s&15)&1; o=[]; bg=st[kind(0 if low else 3)]; ch=cl if low else cu
        for c in range(W):
            if 3<=c<19: s=F[4*c]; P=(ML[c] if lit(s) else 0)|(15^ML[c] if lit(s+1) else 0); o.append(ch[P] or bg[c])
            elif p: P=[0,3,12,15][sum((lit(F[4*c+i])|lit(F[87-4*c-i]+8))<<(1-i//2) for i in (1,3))]; o.append(ch[P] or 32)
            else: P=sum((lit(F[4*c+i])|lit(F[87-4*c-i]+8))<<(3-i) for i in range(4)); o.append(ch[P] or 32)
        return o
    for r in range(ROWS):
        R=r0+r; q=R&3
        rows.append(list(sky) if R+(p>0)<4*ROOF else slab(R>>2,1) if q==0 else slab(R+1>>2,0) if q==3 and p else list(st[kind(q)]))
    for i in reversed(range(len(mon))):
        r=4*MF[i]-1-r0; th=(mon[i]-a)&255
        if not 0<r<ROWS: continue
        v=sine(th); x=v+(v>>3)+(v>>4); c,k=x>>3,x>>1&3; back=(th+63)&128
        for low in (0,1):
            for j in range(4):
                if back and 3<=c+j<19: continue
                if j in (1,2): g=EYES if (p<4)==bool(low) else 0xa0 if low or p>=2 else 0x62
                else:
                    P=MP[k+(4 if j else 0)+(8 if not low and p<4 else 0)]
                    g=(cl[P] if low else Q[half(P)*4+(1 if p<2 else 3)])
                    if low and p and g and rows[r][c+j]==cu[15]: g=0xa0
                if g: rows[r-1+low][c+j]=g
    return rows
# ---- the game
keys=[(4,0,4),(4,1,8),(9,2,64),(4,6,4),(4,7,8),(8,6,64)]
dbl=lambda l:[a+b for a,b in zip(l[::2],l[1::2])]
import importlib.util
_s=importlib.util.spec_from_file_location('big',os.path.dirname(HERE)+'/petscii/build.py'); big=importlib.util.module_from_spec(_s); _s.loader.exec_module(big)
JV=dbl(big.JV); FV=dbl(big.FV[:24]); FV+=[6] if FV[-1]!=6 else []
POSE=big.POSE; HMIN=big.HMIN
SF=[0,150,130,112,98,86,76,0,230,0,90,60,90,60,45,0,200,250,180,250,220,250,240,250,0,119,94,79,59,79,59,47,59,47,39,39,39,0]
SJ,SL,SPT,SHIT,ST=1,8,10,16,25
sc=lambda s:[ord(c)&63 for c in s]
HUD='SCORE 000000   HIGH 000000   LIVES 3'; HR,HC=22,2; SCO,HIS,LIV=(scr(HR,HC+HUD.index(k)+len(k)+1) for k in ('SCORE','HIGH','LIVES'))
MSG=['PRESS SPACE.  A/D OR 4/6 WALK','FLOOR 00 OF 14   TOWER 1','YOU MADE IT!  1000 POINTS','GAME OVER.  PRESS SPACE']; MR,MC=23,2; MLEN=30
MO=[sum(len(m)+1 for m in MSG[:i]) for i in range(4)]
STARS=[(0,4),(2,34),(4,38),(5,1),(8,6),(9,33),(11,36),(12,3),(14,7),(16,38),(18,32),(19,1)]
st=[[r*40+c-256*g for r,c in STARS if (r*40+c)>>8==g] for g in range(4)]; assert not st[3]; NS=max(map(len,st)); st=[(l+l[:1]*NS)[:NS] for l in st[:3]]
B0=0x21b; NK=4+10+4; B=lambda k,c=0:B0+k*W+c; assert B(NK)<=0x400   # kinds of rows: line, joints, joints, sky, 5 * 2 platform, 2 * 2 monster
line=lambda l:list(l)
data=dict(S=S,VB=VB,KM=KM,HT=[half(P)*4 for P in range(16)],HP=[0,3,12,15],Q=Q,VLO=VLO,VUP=VUP,ROWT=ROWT,ROWB=ROWB,HLT=HLT,VLT=VL,MPT=MP,BODY=[c for k in ('stand','stand_l') for l in HERO[k][:11] for c in l],LEGS=[c for k in POSE for l in HERO[k][11:] for c in l],
  LVL=[b for L in LEVS for f in range(ROOF,BASE+1) for b in (L[f]&255,L[f]>>8)],MSGT=[c for m in MSG for c in sc(m)+[0]],HUDT=sc(HUD),SF=SF,JV=JV,FV=FV,WF=[1,0,2,0],MF4=[4*f-1 for f in MF],
  MFLO=[f*32+11&255 for f in MF],MFHI=[f*32+11>>8 for f in MF],MA0=MA0,MSD=[v&255 for l in MSPD for v in l],KROW=[k[0] for k in keys],KBIT=[1<<k[1] for k in keys],KACT=[k[2] for k in keys],STR=[v for l in st for v in l])
zp='''a yl yh kn inj gnd jt fr lt an st tim tow sfx n n1 n2 ph p pg r0 fs f k sk th e c t t2 knp prs inv lives num topf mhd mi mk mv sv hpose raced pad pat lo j mid mh ex'''.split()
syms={z:2+i for i,z in enumerate(zp)}; q=2+len(zp)
for nm,k in dict(dp=2,pp=2,SZ=22,ML=23,LIT=24,CU=16,CL=16,RS=ROWS,KL=NK,KH=NK,kq=4,MANG=5,MJ=5).items():
    if q<0x92 and q+k>0x90: q=0x92                                     # the interrupt vector of the later roms
    syms[nm]=q; q+=k
assert q<=0x100,hex(q)
HB,F,GG,STACK=0x100,0x140,0x198,0xe3                                  # sprite, sectors in front, sectors behind (columns 0..11 and 76..87, the stack lies between them)
syms.update({'d_'+k_:v for k_,v in data.items()}); syms.update(HB=HB,F=F,GG=GG)
HD0=3840+11*512-44-63                                                 # cycles from the retrace to the interrupt
HD=HD0+int(os.environ.get('HDOFF','0'))
nl='\n'
def race(r,n): return f"""ra{n}: pla
 tax
 pla
 tay
 pla
 sta {scr(r,HX+2)}
 stx {scr(r,HX)}
 sty {scr(r,HX+1)}
 pla
 sta {scr(r,HX+3)}
 inc pad
 inc pad
 inc pad
 inc pad
 dec n{n}
 bne ra{n}
"""
irq=f"""irq: bit $e844              ; the hero, against the beam: his characters lie on the stack page, four a line. the kernal has saved a, x and y
 inc raced
 ldy hpose
 bmi ir1
 lda #8
 sta n1
 sta n2
 tsx
 stx sv
 ldx #$ff
 txs
{race(TOPR+FEET-2,1)}{race(TOPR+FEET-1,2)}irqe: ldx sv
 txs
ir1: pla
 tay
 pla
 tax
 pla
 rti
"""
src=f"""
 .word nxt
 .word 2026
 .byte $9e,49,48,51,55,0
nxt: .word 0
entry: sei
 ldx #{STACK}
 txs
 ldx #$fd
 lda #0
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
 lda #$50                ; shift register = sound, timer 1 free running
 sta $e84b
 lda #<irq
 sta $90
 sta $0219               ; the first rom
 lda #>irq
 sta $91
 sta $021a
 ldy #>{B0}               ; where the rows are
 lda #<{B0}
in2: sta KL,x
 sty KH,x
 clc
 adc #{W}
 bcc in3
 iny
in3: inx
 cpx #{NK}
 bne in2
 ldx #0
 lda #32
in4: sta $8000,x
 sta $8100,x
 sta $8200,x
 sta $8300,x
 sta {B0},x
 sta {B(NK)-256},x
 inx
 bne in4
 ldx #{NS-1}
in5: lda #$2e
 ldy STR,x
 sta $8000,y
 ldy STR+{NS},x
 sta $8100,y
 ldy STR+{2*NS},x
 sta $8200,y
 dex
 bpl in5
 ldx #{len(HUD)-1}
in6: lda HUDT,x
 sta {scr(HR,HC)},x
 dex
 bpl in6
 inc num
 lda $e812               ; timer 1 is set once, and from then on it runs exactly as long as a picture
in7: lda $e813
 bpl in7
hd0: lda #<{HD}
 sta $e844
hd1: lda #>{HD}
 sta $e845
 lda #<{FR-2}
 sta $e846
 lda #>{FR-2}
 sta $e847
 jsr newtow
 dec st
 ldx #{MO[0]}
 jsr msg
 cli
 jmp shown
; ================= one step every two pictures
main: lda raced             ; the race of the second picture is over?
 lsr
 beq main
 lda $e812
ma2: lda $e813              ; retrace
 bpl ma2
pic: lda #0                 ; the last picture is complete
 sta raced
 lda inv                 ; hit: he blinks
 and #4
 beq ma3
 lda #128
ma3: sta hpose
; the sprite for this pose: 11 lines of body, 5 of legs
 ldy #0
 ldx #0
 lda fr
 cmp #4
 bcc po1
 ldx #44
po1: lda BODY,x
 sta HB,y
 inx
 iny
 cpy #44
 bne po1
 lda fr
 asl
 asl
 sta t
 asl
 asl
 adc t
 tax
po2: lda LEGS,x
 sta HB,y
 inx
 iny
 cpy #64
 bne po2
; the picture, top to bottom, ahead of the beam
 lda #<{scr(TOPR,X0)}
 sta dp
 lda #>{scr(TOPR,X0)}
 sta dp+1
 ldx #0
bl1: ldy RS,x
 lda KL,y
 sta pp
 lda KH,y
 sta pp+1
 ldy #{W-1}
bl2:
{(' lda (pp),y'+nl+' sta (dp),y'+nl+' dey'+nl)*11} bpl bl2
 lda dp
 clc
 adc #40
 sta dp
 bcc bl3
 inc dp+1
bl3: inx
 cpx #{ROWS}
 bne bl1
shown: jsr logic
 jsr compose
done: jmp main
%IRQ%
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
 ldx #0
 stx tow
 stx mhd
 inx
 stx num
 jmp newtow
ls3: lda #0                ; no control over the hero
 sta kn
play: ldx #0
 lda kn
 and #12
 beq lw3
 cmp #8
 beq lw1
 bcs lw3
 sta lt
 dec a
 dec a
 bcc lw2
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
 inc gnd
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
 lda MANG,x              ; t = how far away he is, 0..16 = close
 sec
 sbc a
 clc
 adc #8
 sta t
 lda MFLO,x              ; how high his feet are above the monster's platform, + 11
 sec
 sbc yl
 tay
 lda MFHI,x
 sbc yh
 bne mo8
 lda t
 cmp #17
 bcs mo8
 cpy #43
 bcs mo8
 cpy #19
 bcs mo5
 lda inv
 bne mo9
 lda #75                 ; hit
 sta inv
 lda #{SHIT}
 sta sfx
 dec {LIV}
 dec lives
 bne mo9
 dec st                  ; game over
 stx mi
 ldx #{MO[3]}
 jsr msg
 ldx mi
 bpl mo9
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
 bpl mo9
mo8: lda t                 ; far enough away: may score again
 clc
 adc #16
 cmp #49
 bcc mo9
 lda #0
 sta MJ,x
mo9: dex
 bpl mo1
 rts
; add a to digit x of the score, keep the high score
points: clc
 adc {SCO},x
pn1: cmp #58
 bcc pn2
 sbc #10
 sta {SCO},x
 dex
 lda {SCO},x
 adc #0                  ; carry is set
 bne pn1
pn2: sta {SCO},x
 ldx #0
pn4: lda {SCO},x
 cmp {HIS},x
 bcc pn6
 bne pn5
 inx
 cpx #6
 bne pn4
pn6: rts
pn5: ldx #5
pn7: lda {SCO},x
 sta {HIS},x
 dex
 bpl pn7
 rts
; anything to stand on? z = no
under: lda yh              ; floor = y / 32
 sta t
 lda yl
 lsr t
 ror
 lsr t
 ror
 lsr
 lsr
 lsr
 sta f
 jsr getf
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
 lda LIT,y
un2: rts
; the 16 sectors of floor f, and the first 8 again
getf: lda #0
 sta t
 sta t2
 lda f
 sec
 sbc #{ROOF}
 cmp #16
 bcs gf1                 ; nothing there
 sta t
 lda tow
 asl
 asl
 asl
 asl
 ora t
 asl
 tax
 lda LVL,x
 sta t
 lda LVL+1,x
 sta t2
gf1: ldx #7
gf2: asl t
 lda #0
 rol
 sta LIT,x
 sta LIT+16,x
 asl t2
 lda #0
 rol
 sta LIT+8,x
 dex
 bpl gf2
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
 ldx #48
 cmp #10
 bcc fl2
 sbc #10
 inx
fl2: ora #48
 sta {scr(MR,MC+7)}
 stx {scr(MR,MC+6)}
 ldx #3
 lda f
 cmp #{GOAL}
 bne fl5
 inc st                  ; the top: 1000
 lda #75
 sta tim
 lda #{ST}
 sta sfx
 ldx #{MO[2]}
 jsr msg
 ldx #2
fl5: lda #1                ; a floor: 100
 jmp points
; message that starts at x
msg: ldy #0
ms1: lda MSGT,x
 beq ms2
 sta {scr(MR,MC)},y
 inx
 iny
 bne ms1
ms2: lda #32
ms3: sta {scr(MR,MC)},y
 iny
 cpy #{MLEN}
 bcc ms3
fl4: rts
newtow: ldx #0
 stx a
 stx fr
 stx lt
 stx inv
 inx
 stx gnd
 stx st
 lda #<{BASE*32}
 sta yl
 lda #>{BASE*32}
 sta yh
 lda #{BASE}
 sta topf
 ldx #{NM-1}
nt4: lda MA0,x
 sta MANG,x
 lda #0
 sta MJ,x
 dex
 bpl nt4
 ldx #{MO[1]}
 jsr msg
 lda num
 cmp #10
 bcc nt3
 lda #9
nt3: ora #48
 sta {scr(MR,MC+MSG[1].index('TOWER')+6)}
 rts
; ================= compose the next picture: one buffer for each kind of row
; 64 + 64 * sine of angle a
sine: sta t
 and #127
 cmp #65
 bcc si1
 eor #127
 adc #0                  ; 128 - angle (carry is set)
si1: lsr
 tax
 lda #64
 bit t
 bmi si2
 clc
 adc S,x
 rts
si2: sec
 sbc S,x
 rts
; a = 0..128 across the tower -> y = its cell, a = line there
joint: pha
 lsr
 lsr
 lsr
 tay
 pla
 and #7
 tax
 lda VLT,x
 rts
; a = t + a + a / 2
scale: sta t2
 lsr
 clc
 adc t2
 clc
 adc t
 rts
; stones: row 0..3 of a floor -> kind of row: 0 = line, 1, 2 = joints
stone: lsr
 tay
 lda #0
 rol
 eor pg
 beq so1
 iny
 tya
so1: rts
compose: lda yh
 sta t
 lda yl
 and #7
 sta p
 ldx #0
 cmp #5
 bcc cm1
 inx
cm1: stx pg
 lda yl
 lsr t
 ror
 lsr t
 ror
 lsr
 sec
 sbc #{FEET}
 sta r0
 adc #2                  ; + 3 (carry is set)
 lsr
 lsr
 sta fs
 sta f
 lda a
 and #15
 sta ph
pr1: ; platforms: which sector is in front of each of the 88 columns, and where its edges are
 ldy p                   ; empty rows of stones
 ldx #22
cf1: lda #15
 sta ML,x
 cpx #16
 bcs cf0
 lda HLT,y
 sta {B(0,3)},x
 lda #32
 sta {B(1,3)},x
 sta {B(2,3)},x
cf0: dex
 bpl cf1
 lda a
 lsr
 lsr
 lsr
 lsr
 sec
 sbc #4
 sta sk
 lda #{256-48}
 sec
 sbc ph
 sta th
 ldx #0
cf2: stx c
 lda th
 bmi cf3
 cmp #64
 bcc cf3
 lda #64
cf3: jsr sine
 pha
 jsr joint
 sta {B(2,3)},y
 pla
 sta t
 lsr
 lsr
 jsr scale
 lsr
 sta e
 pha
 lsr
 lsr
 tay
 pla
 and #3
 tax
 lda KM,x
 sta ML,y
 ldx c
 lda sk
 and #15
cf4: cpx e
 bcs cf5
 sta F,x
 inx
 bne cf4
cf5: inc sk
 lda th
 clc
 adc #16
 sta th
 cpx #88
 bcc cf2
 ldy #18
 ldx #72
cf6: lda F,x
 sta SZ,y
 dex
 dex
 dex
 dex
 dey
 cpy #3
 bcs cf6
 ldx #11                 ; and which one is behind it, beside the tower
 ldy #76
cf7: lda F,y
 sta GG,x
 lda F,x
 sta GG,y
 iny
 dex
 bpl cf7
pr2: ; the characters for all patterns at this height
 ldx #15
ch1: ldy p
 bne ch2
 lda VB,x
 sta CL,x
 tya
 beq ch4
ch2: cpx #15
 bne ch3
 lda ROWT,y
 sta CL,x
 lda ROWB,y
 bne ch4
ch3: lda HT,x
 ora VLO,y
 tay
 lda Q,y
 sta CL,x
 ldy p
 lda HT,x
 ora VUP,y
 tay
 lda Q,y
ch4: sta CU,x
 dex
 bpl ch1
pr3: lda ph                  ; the joints of the other course
 eor #8
 sta t
 lda #{256-48}
 sec
 sbc t
 sta th
 lda #8
 sta n
st2: lda th
 jsr sine
 jsr joint
 sta {B(1,3)},y
 lda th
 clc
 adc #16
 sta th
 dec n
 bne st2
 lda #32
 sta {B(1,19)}
 sta {B(2,19)}
 lda #{VL[0]}
 sta {B(1,3)}
 sta {B(2,3)}
 lda #{VL[7]}
 sta {B(1,18)}
 sta {B(2,18)}
pr4: ; kinds of rows: those of one floor in kq, a platform moves on by two for every floor
 lda #2
 jsr stone
 sta kq+2
 lda #3
 jsr stone
 sta kq+3
 tay
 lda KL,y
 clc
 adc #3
 sta bgu+1
 lda #0
 jsr stone
 tay
 lda KL,y
 clc
 adc #3
 sta bgl+1
 lda #1
 jsr stone
 sta kq+1
 lda r0
 and #3
 tay                     ; y = row of the floor
 lda #5                  ; the lower row of the first platform
 sta kq
 lda p
 beq kr2
 lda #4                  ; the upper row, or that of the second one
 cpy #1
 bcs kr1
 lda #6
kr1: sta kq+3
kr2: lda #{4*ROOF}          ; sky down to here
 ldx p
 beq kr3
 lda #{4*ROOF-1}
kr3: sec
 sbc r0
 bcs kr3b
 lda #0
kr3b: sta c
 ldx #0
kr4: cpx c
 lda #3
 bcc kr5
 lda kq,y
kr5: sta RS,x
 lda kq,y
 cmp #4
 bcc kr6
 adc #1                  ; + 2 (carry is set)
 sta kq,y
kr6: iny
 cpy #4
 bcc kr7
 ldy #0
kr7: inx
 cpx #{ROWS}
 bne kr4
pr5: ; five platforms
 lda #4
 sta k
pl0: ldx k
 lda KL,x
 sta pp
 sta oup+1
 clc
 adc #3
 sta iup+1
 lda KH,x
 sta oup+2
 adc #0
 sta iup+2
 lda KL+1,x
 sta olw+1
 clc
 adc #3
 sta ilw+1
 lda KH+1,x
 sta olw+2
 adc #0
 sta ilw+2
 jsr getf
 inc f
 ldx #15
 lda p
 cmp #1                  ; carry = upper rows needed (it stays through the loop)
pi1: ldy SZ+3,x
 lda LIT,y
 beq pi2
 lda ML+3,x
pi2: sta t
 lda LIT+1,y
 beq pi3
 lda ML+3,x
 eor #15
pi3: ora t
 tay
 bcc pi4
 lda CU,y
 bne iup
bgu: lda $0200,x
iup: sta $0200,x
pi4: lda CL,y
 bne ilw
bgl: lda $0200,x
ilw: sta $0200,x
 dex
 bpl pi1
 ldx #0                  ; beside the tower: near and far platforms, column by column
 stx c
po3: lda p
 bne po6
 lda #$10
 sta pat
po4: ldy F,x
 lda LIT,y
 ldy GG,x
 ora LIT+8,y
 lsr
 rol pat
 inx
 bcc po4
 stx sk
 ldy pat
 ldx c
 bpl po8
po6: lda #$40                ; between two rows only half cells count
 sta pat
po7: ldy F+1,x
 lda LIT,y
 ldy GG+1,x
 ora LIT+8,y
 lsr
 rol pat
 inx
 inx
 bcc po7
 stx sk
 ldx pat
 ldy HP,x
 ldx c
 lda CU,y
 bne oup
 lda #32
oup: sta $0200,x
po8: lda CL,y
 bne olw
 lda #32
olw: sta $0200,x
 inc c
 lda #19
 ldx sk
 cpx #12
 bne po5
 sta c
 ldx #76
po5: cpx #88
 bne po3
 inc k
 inc k
 lda yl
 and #31
 cmp #1
 lda k
 bcs pl9
 adc #2
pl9: cmp #14
 bcc pl0
pr6: ; monsters: k = the next free row
 ldx #{NM-1}
mn1: stx mi
 lda MF4,x
 clc
 sbc r0                  ; the row above his feet row
 cmp #{ROWS-1}
 bcs mn9
 sta c
 lda MANG,x
 sec
 sbc a
 pha
 clc
 adc #63
 sta mv
 pla
 jsr sine
 sta t
 lsr
 lsr
 lsr
 jsr scale
 sta e
 lsr
 and #3
 sta mk
 ldy #1                  ; upper row: head, or body when it is high enough
 lda #$62
 ldx p
 cpx #2
 bcc mn2
 ldy #3
 lda #$a0
mn2: sty ex
 ldy #8
 cpx #4
 bcc mn3
 lda #{EYES}
 ldy #0
mn3: sty mh
 ldy #0
 jsr mrow
 inc c
 lda #{EYES}
 ldx p
 cpx #4
 bcc mn4
 lda #$a0
mn4: ldy #0
 sty mh
 iny
 jsr mrow
mn9: ldx mi
 dex
 bpl mn1
 rts
; one of his two rows, on a copy of the row that is there
mrow: sta mid
 sty lo
 ldx c
 ldy RS,x
 lda KL,y
 sta pp
 lda KH,y
 sta pp+1
 cpy #4
 lda pp
 sta dp
 lda pp+1
 bcs mr0b
 ldy k
 sty RS,x
 lda KL,y
 sta dp
 inc k
 ldx KH,y
 ldy #{W-1}
 stx dp+1
mr0: lda (pp),y
 sta (dp),y
 dey
 bpl mr0
 bmi mr0c
mr0b: sta dp+1
mr0c:
 lda e
 lsr
 lsr
 lsr
 tay
 lda #0
 sta j
mr1: bit mv                 ; behind the tower: only beside it
 bpl mr2
 cpy #3
 bcc mr2
 cpy #19
 bcc mr9
mr2: lda j
 beq mr3
 cmp #3
 beq mr3
 lda mid
 bne mr8
mr3: cmp #3
 lda mk
 bcc mr4
 adc #3                  ; + 4 (carry is set)
mr4: clc
 adc mh
 tax
 lda MPT,x
 tax
 lda lo
 bne mr5
 lda HT,x
 ora ex
 tax
 lda Q,x
 bpl mr7
 bmi mr8
mr5: lda (dp),y             ; over a platform there is no gap
 cmp CU+15
 php
 lda CL,x
 plp
 bne mr7
 cmp #0
 beq mr9
 lda #$a0
mr7: cmp #0
 beq mr9
mr8: sta (dp),y
mr9: iny
 inc j
 lda j
 cmp #4
 bne mr1
 rts
"""
src=src.replace('%IRQ%',irq)
for k_ in data: src+=f'{k_}: .data d_{k_}\n'
src+='END:\n'
code,s=assemble(src,0x401,syms)
if __name__=='__main__':
    size={k:len(v) for k,v in data.items()}; print('ends at',hex(s['END']),'free',0x1000-s['END'],'tables',sum(size.values()),size)
    print('sizes: setup',s['main']-0x401,'draw',s['irq']-s['main'],'irq',s['logic']-s['irq'],'logic',s['sine']-s['logic'],'compose',s['S']-s['sine'],'zp',hex(q))
    if s['ra1']>>8!=s['irqe']>>8: print('RACE CROSSES A PAGE')
    open(f'{HERE}/tower4k.prg','wb').write(b'\x01\x04'+code)
    open(f'{HERE}/tower4k.lbl','w').write(''.join(f'al {v:06x} .{k}\n' for k,v in s.items() if isinstance(v,int) and (v>=0x401 or k in zp or k in('MANG','MJ','RS','KL','KH','LIT','SZ','ML','CU','CL'))))
