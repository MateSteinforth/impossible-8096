#!/usr/bin/env python3
"""TOWER prototype for the PET 8096 - builds tower.prg and tower.lbl

Picture: 160 scanlines, each one a complete CRTC frame that shows one of 47 rows of characters (the twister kernel of
../build.py), in the upper/lower case character set, whose top pixel rows hold every pattern of double-width dots.
Game: one step every two frames. Gap 1 = draw (must end before the beam is back) + logic, gap 2 = rest of the logic."""
import math,os,sys
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(HERE))
from asm6502 import assemble,delay
CG=open('/Applications/vice-arm64-gtk3-3.10/VICE.app/Contents/Resources/share/vice/PET/characters-2.901447-10.bin','rb').read()[1024:]
LINES=336; FC=LINES*50; NOVS=NOEND=100; E=160
PA=1850                      # irq A (line 1: crtc registers) -> irq B (picture)
# ---- screen ram: 47 rows of 40, then the status frame (blank, blank, text, text)
R_A,R_B,R_T,R_F,R_H,R_W,BLK=0,2,4,10,16,32,47; HUD=2048-160
def scr(r,c=0): return 0x8000+(HUD if r==BLK else r*40)+c
def ma(off): m=off//2; return 0x10|m>>8,m&255
# ---- pixels -> screen codes. code 0 is kept free, it means "transparent" in sprites
row0={}
for c in range(1,256):
    v=CG[(c&127)*8]^(255 if c&128 else 0); row0.setdefault(v,c)
row0[0]=0x20; row0[255]=0xa0
bits=lambda px: sum(bool(p)<<(7-i) for i,p in enumerate(px))
def cell(f,c):
    """f(x) -> pixel, x 0..319. exact in single pixels if the rom can do it, else in double-width dots"""
    b=bits([f(c*8+i) for i in range(8)])
    if b not in row0: b=bits([f(c*8+(i&6)) for i in range(8)])
    return row0[b]
# ---- the tower. angles: 256 units a turn, 0 = towards us. 16 bricks and 16 platform sectors a turn
U=256/(2*math.pi); RT,RP=80,104
ang=lambda x,r: math.asin((x+.5-160)/r)*U
lam=lambda a: max(0,math.cos((a/U)+math.radians(38)))
BAY=[[0,2,1,3],[2,0,3,1]]
dith=lambda l,x,y: l*4>BAY[y][x//2%4]+.5
def brick(x,p,course,y):
    a=ang(x,RT); 
    if (a+p+8*course)%16<1.05: return 0
    return dith(.14+.42*lam(a),x,y)
def face(x,back=0): return dith((.3 if back else .42+.62*lam(ang(x,RP))),x,0)
BT=[]                        # [type][cell][phase]
for t in range(4):
    for c in range(10,30): BT+=[cell(lambda x:brick(x,p,t>>1,t&1),c) for p in range(16)]
sect=lambda x,p: math.floor((ang(x,RP)+p)/16)
def slab(c,p,L,kind):
    """inner cell of a platform; L(sector) = is it there"""
    def f(x):
        s=sect(x,p)
        if L(s): return 1 if kind=='T' else face(x)
        for d in (-3,-2,-1,1,2,3):          # thin shadow beside the end of a platform
            if c*8<=x+d<c*8+8 and L(sect(x+d,p)): return 0
        return dith(.3,x,0)                 # gap: a dark band, so that platforms stand out
    return cell(f,c)
OT=[]; OUTC=[7,8,9,30,31,32]
for p in range(16):
    for kind in 'TF':
        for c in OUTC:
            sgn=1 if c>=30 else -1; base=2 if c>=30 else -6
            for m in range(32):
                def f(x):
                    if abs(x+.5-160)>RP: return 0
                    a=ang(x,RP); fr=math.floor((a+p)/16)-base; bk=math.floor((sgn*128-a+p)/16)-base
                    assert 0<=fr<5 and 0<=bk<5
                    if m>>fr&1: return 1 if kind=='T' else face(x)
                    return bool(m>>bk&1) and (dith(.5,x,0) if kind=='T' else face(x,1))
                OT.append(cell(f,c))
def slabcode(p):
    """draw one platform row pair for phase p: x = slot*16 (sector flags LA), y = slot*40"""
    segs=[[]]; bnd=[]; secs=[sect(80,p)]
    for c in range(10,30):
        a,b=sect(c*8,p),sect(c*8+7,p); assert b-a<=1
        if a!=secs[-1]: bnd.append(None); segs.append([]); secs.append(a)
        if a!=b: bnd.append(c); segs.append([]); secs.append(b)
        else: segs[-1].append(c)
    put=lambda c,L: (lambda t,f: f' lda #{t}\n sta {scr(R_T,c)},y\n'+(f' lda #{f}\n' if f!=t else '')+f' sta {scr(R_F,c)},y\n')(slab(c,p,L,'T'),slab(c,p,L,'F'))
    s=f'sl{p}: lda LA+{secs[0]+6},x\n bne sL{p}_0\n'
    for v,o in ('U','L'),('L','U'):
        for j,cs in enumerate(segs):
            s+=f's{v}{p}_{j}:\n'+''.join(put(c,lambda q:v=='L') for c in cs)
            if j==len(segs)-1: continue
            n=secs[j+1]; b=bnd[j]
            mk=lambda nv: '' if b is None else put(b,lambda q:(nv if q>=n else v)=='L')
            s+=f" lda LA+{n+6},x\n {'beq' if v=='U' else 'bne'} s{v}{p}_{j}c\n{mk(o)} jmp s{o}{p}_{j+1}\ns{v}{p}_{j}c:\n{mk(v)}"
        if v=='U': s+=f' jmp so{p}\n'
    s+=f'so{p}: lda LA+14,x\n sta tz\n lda LA+13,x\n tax\n'
    for i,c in enumerate(OUTC):
        if i==3: s+=' ldx tz\n'
        for k,r in enumerate((R_T,R_F)): s+=f' lda OT+{((p*2+k)*6+i)*32},x\n sta {scr(r,c)},y\n'
    return s+' rts\n'
# ---- level: floor 1 = roof, floor 16 = the base, both all the way round. bit s = platform in sector s
NF=16; LEV=[0]*(NF+7); LEV[1]=LEV[NF]=0xffff; LEV[2]=0xffff
P=0; dirs=[2,2,-3,-2,3,2,2,-3,-3,2,3,-2,-2]
for i,f in enumerate(range(NF-1,2,-1)):
    P=(P+dirs[i])%16
    for s in (P,P+1,P+2 if i%3 else P,P+7+i%4,P+8+i%4): LEV[f]|=1<<s%16
LIT=[m>>(s%16)&1 for m in LEV for s in range(32)]
HT=NF*32+8; VMAX=HT+56-160; HMIN=39      # water line, lowest camera, head under the roof
# ---- hero: 16 double-width dots x 16 lines, a black rim comes from the cells he only fills partly
HERO={'body':"""
.....#####......
...#########....
..###########...
..####..#..##...
..####..#..##...
..###########...
...#########....
.....#####......
...########.....
..##.####.##....
..##.####.##....
""",'s':"""
.....####.......
....##..##......
....##..##......
....##..##......
....###.###.....
""",'w1':"""
.....#####......
....##..###.....
...##.....##....
..##......###...
..###...........
""",'w2':"""
.....####.......
.....####.......
......###.......
......##........
......####......
""",'j':"""
.....######.....
....##...###....
...##......##...
...###.....###..
................
"""}
g=lambda k: HERO[k].split()
SPR=[]
for flip in (0,1):
    for k in ('s','w1','w2','j'):
        pic=g('body')+g(k); assert len(pic)==16 and all(len(r)==16 for r in pic),k
        if flip: pic=[r[::-1] for r in pic]
        o=[]
        for r in pic:
            for c in range(4):
                q=r[c*4:c*4+4]; o.append(0 if q=='....' else row0[bits([ch=='#' for ch in q for _ in (0,1)])])
        SPR+=o*2
# ---- scanline tables
TM=[]
for j in range(352):
    k,u=j//32%6,j%32
    TM.append(BLK if u%8==7 else R_T+k if u<2 else R_F+k if u<7 else (R_B if u//8==2 else R_A)+u%2)
TWH=[ma(scr(r)-0x8000)[0] for r in range(48)]; TWL=[ma(scr(r)-0x8000)[1] for r in range(48)]
RIP=[]                       # reflection: how many lines to look further up; 128 = dark, 129 = glint
for i in range(256):
    RIP.append(128 if i%4==3 else 129 if i%32==10 else round(2.5+2.4*math.sin(i*2*math.pi/16)))
JV=[6,5,5,5,4,4,3,3,2,2,1,1]; FV=[0,1,1,2,2,3,3,4,4,5,5,6]
keys=[(3,0,4),(3,1,8),(8,2,64),(5,7,4),(3,7,8),(7,4,64)]   # A D space, 4 6 0 on the number pad
def sc(s): return [ord(c) for c in s]
H1='FLOOR 00   A,D OR 4,6 WALK  SPACE JUMP  '; H2='DRAW 0000 MAX 0000   FREE 0000 MIN 0000 '; assert len(H1)==len(H2)==40
data=dict(BT=BT,OT=OT,LIT=LIT,SPR=SPR,TM=TM,TWH=TWH+[0]*(128-48),TWL=TWL+[0]*(128-48),RIP=RIP,JV=JV,FV=FV,H1=sc(H1),H2=sc(H2),
  F6=[f%6 for f in range(NF+7)],M40=[k*40 for k in range(6)],M32=[k*32 for k in range(6)],
  KROW=[k[0] for k in keys],KBIT=[1<<k[1] for k in keys],KACT=[k[2] for k in keys],
  P10L=[v&255 for v in(1000,100,10,1)],P10H=[v>>8 for v in(1000,100,10,1)])
zp='''frm half sfrm late torn cur vpl vph a hl hh cl chh cf fi fk kn inj knl gnd jt fr an lt rem remh t0 t0h t1 t1h dc dch
dmx dmxh fre freh fmn fmnh tz tmp tmp2 sp sph hs hsh ly n wl wd rip hud stp vv vvh nf slo shi ks fl warm rl rm'''.split()
syms={z:2+i for i,z in enumerate(zp)}; assert 2+len(zp)<0x90
syms.update({'d_'+k:v for k,v in data.items()}); syms.update(CR=0xe880,CD=0xe881,LA=0x7f00,VT0=0x7d00,VT1=0x7e00)
def crt(r,v): return f' lda #{r}\n sta CR\n lda #{v}\n sta CD\n'
def ptr(off): h,l=ma(off); return crt(12,h)+crt(13,l)
def latch(v): return f' lda #{v&255}\n sta $e846\n lda #{v>>8}\n sta $e847\n'
def bricks():
    s=''
    for i,c in enumerate(range(10,30)):
        for t in range(4):
            s+=f' lda BT+{(t*20+i)*16},x\n sta {scr(t,c)}\n'
            for k in range(16):          # hero row k always lies over world lines = k mod 16, so its brick type never changes
                if k%8!=7 and (2 if k<8 else 0)+k%2==t: s+=f' sta {scr(R_H+k,c)}\n'
    s+=' lda #32\n'+''.join(f' sta {scr(R_H+k,c)}\n' for k in (7,15) for c in range(18,22))
    return s+''.join(f' sta {scr(R_H+k,c)}\n' for k in range(7) for c in OUTC)
def vbuild(n): return f'vb{n}: ldy #19\nvb{n}l:\n'+''.join(f' lda TM+{i},x\n sta VT{n}+{i},y\n' for i in range(0,160,20))+f' dex\n dey\n bpl vb{n}l\n rts\n'
def show(off,v): return f' lda {v}\n sta vv\n lda {v}h\n sta vvh\n ldx #{off}\n jsr dec4\n'
src=f"""
 .word nxt
 .word 2026
 .byte $9e,49,48,51,55,0
nxt: .word 0
 sei
 cld
 ldx #$ff
 txs
 lda #0
 ldx #$8d
clz: sta $01,x
 dex
 bne clz
 lda #14                 ; upper/lower case character set
 sta $e84c
 lda #$3c
 sta $e813
 lda #$7f
 sta $e84e
 lda #$40                ; timer 1 free running, no shift register
 sta $e84b
 ldx #0
 lda #32
cl1: sta $8000,x
 sta $8100,x
 sta $8200,x
 sta $8300,x
 sta $8400,x
 sta $8500,x
 sta $8600,x
 sta $8700,x
 inx
 bne cl1
 lda #0
cl2: sta LA,x
 inx
 bne cl2
 lda #{BLK}
cl3: sta VT0,x
 sta VT1,x
 inx
 bne cl3
{crt(0,49)}{crt(1,20)}{crt(2,31)}{crt(3,15)}{crt(4,41)}{crt(5,0)}{crt(9,7)}{crt(6,25)}{crt(7,33)}{ptr(HUD)}
 lda #<irq
 sta $90
 lda #>irq
 sta $91
 jsr init
 ldx #3
set1: lda $e840
 and #32
 beq set1
set2: lda $e840
 and #32
 bne set2
 dex
 bne set1
 jmp exact
 .align 256
exact: lda $e840         ; walk one cycle earlier per frame until just before the vsync edge
 and #32
 bne edge
{delay(FC-1-11,'ex')}
 jmp exact
edge: lda #<3555
 sta $e844
 lda #>3555
 sta $e845
{latch(PA-2)} lda #$c0
 sta $e84e
 cli
 lda frm
 sta sfrm
; ================= game loop: one step every two frames, started right after the picture
main: lda frm
 sec
 sbc sfrm
 cmp #2
 bcc main1
 inc late                ; the last step took too long
main0: lda frm
main0a: cmp frm
 beq main0a
 jmp main2
main1: lda frm
 sec
 sbc sfrm
 cmp #2
 bcc main1
main2: lda frm
 sta sfrm
 lda vph                 ; show the scanline table built last time
 sta idxp+2
 sta fi1+2
 jsr remain
 lda rem
 sta t0
 lda remh
 sta t0h
dr0: jsr draw
dr1: jsr remain
 lda frm
 cmp sfrm
 beq ma3
 inc torn
ma3: lda t0
 sec
 sbc rem
 sta dc
 lda t0h
 sbc remh
 sta dch
 jsr logic
 jsr remain              ; what is left of this step's two gaps?
 lda rem
 sta fre
 lda remh
 sta freh
 lda frm
 cmp sfrm
 bne ma4
 lda fre
 clc
 adc t0
 sta fre
 lda freh
 adc t0h
 sta freh
ma4: lda warm
 cmp #16
 bcs ma5
 inc warm
 lda #0
 sta dmx
 sta dmxh
 lda #$27
 sta fmnh
 jmp main
ma5: lda dmx
 cmp dc
 lda dmxh
 sbc dch
 bcs ma6
 lda dc
 sta dmx
 lda dch
 sta dmxh
ma6: lda fre
 cmp fmn
 lda freh
 sbc fmnh
 bcs ma7
 lda fre
 sta fmn
 lda freh
 sta fmnh
ma7: jmp main
; cycles until the next picture irq. reading $e844 also clears the timer's irq flag: next to the underflow that would
; swallow an irq and break the crtc frame chain for good, so the last 256 cycles are only estimated
remain: ldx half
 lda $e845
 bmi remain
 sta remh
 beq re0
 lda $e844
 .byte $2c               ; skip the next instruction
re0: lda #128
 sta rem
 lda $e845
 cmp remh
 bne remain
 cpx half
 bne remain
 cpx #0
 bne re1
 lda rem
 clc
 adc #<{PA}
 sta rem
 lda remh
 adc #>{PA}
 sta remh
re1: rts
; ================= draw: everything that touches the screen
draw: lda a
 and #15
 sta tz
 tax
 lda sll,x
 sta sjs+1
 lda slh,x
 sta sjs+2
{bricks()}
 lda cf
 sta fi
 lda #5
 sta n
 lda cl
 and #31
 beq df0                  ; the sixth platform is on screen only when the first is partly gone
 cmp #7
 bcs df1
 inc n
 bne df0
df1: inc fi
df0: ldy fi
 ldx F6,y
 lda M40,x
 tay
 txa
 asl
 asl
 asl
 asl
 tax
sjs: jsr sl0
 inc fi
 dec n
 bne df0
; hero rows that cross a platform get a copy of it
 lda hl
 and #31
 cmp #7
 bcc dh1
 cmp #17
 bcc dh9
 sbc #17                  ; window ends in the next platform
 cmp #6
 bcc dh2
 lda #6
dh2: sta shi
 lda #0
 sta slo
 lda #1
 bne dh3
dh1: sta slo
 lda #6
 sta shi
 lda #0
dh3: clc
 adc fl
 tay
 ldx F6,y
 lda M40,x
 sta tz
dh4: ldy slo
 lda csl,y
 sta csj+1
 lda csh,y
 sta csj+2
 ldx tz
csj: jsr cs0
 inc slo
 lda shi
 cmp slo
 bcs dh4
dh9: lda #0                ; hero
 sec
 sbc hl
 and #15
 asl
 asl
 tay
"""
for k in range(16):
    for c in range(4): src+=f' lda (hs),y\n beq *+5\n sta {scr(R_H+k,18+c)}\n iny\n'
src+=' rts\n'
for k in range(7): src+=f'cs{k}:\n'+''.join(f' lda {scr(R_T if k<2 else R_F,c)},x\n sta {scr(R_H+k,c)}\n' for c in range(7,33))+' rts\n'
src+='csl: .byte '+','.join(f'<cs{k}' for k in range(7))+'\ncsh: .byte '+','.join(f'>cs{k}' for k in range(7))+'\n'
src+='sll: .byte '+','.join(f'<sl{k}' for k in range(16))+'\nslh: .byte '+','.join(f'>sl{k}' for k in range(16))+'\n'
src+=''.join(slabcode(p) for p in range(16))
src+=f"""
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
 inc stp
 ldx #0                   ; animation frame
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
 dec a
 jmp lw2
lw1: lda #0
 sta lt
 inc a
 inc a
lw2: inc an
 lda an
 lsr
 lsr
 and #3
 tax
 lda wfr,x
 tax
lw3: stx fr
 lda gnd
 beq lair
 jsr under
 bne lg1
 lda #0                   ; walked off the edge
 sta gnd
 lda #{len(JV)}
 sta jt
 bne lair
lg1: lda kn
 and #64
 beq lhero
 lda #0
 sta gnd
 sta jt
lair: ldx jt
 cpx #{len(JV)}
 bcs lfall
 inc jt
 lda hl
 sec
 sbc JV,x
 sta hl
 bcs la1
 dec hh
la1: lda hh
 bne lj9
 lda hl
 cmp #{HMIN}
 bcs lj9
 lda #{HMIN}              ; the roof is solid
 sta hl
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
lf2: lda hl
 and #31
 cmp #16
 bne lf3
 jsr under
 beq lf3
 lda #1
 sta gnd
 bne lhero
lf3: inc hl
 bne lf4
 inc hh
lf4: dec n
 bne lf2
lj9: lda #3
 sta fr
lhero: lda fr
 ora lt
 lsr
 sta hsh
 lda #0
 ror
 sta hs
 lda hsh
 clc
 adc #>SPR
 sta hsh
 lda hh                   ; floor his head is in
 sta tmp
 lda hl
 lsr tmp
 ror
 lsr
 lsr
 lsr
 lsr
 sta fl
; camera: hero at line 72, a quarter of the way per step
 lda hl
 sec
 sbc #72
 sta tmp
 lda hh
 sbc #0
 sta tmp2
 bpl cm1
 lda #0
 sta tmp
 sta tmp2
cm1: lda tmp
 cmp #<{VMAX}
 lda tmp2
 sbc #>{VMAX}
 bcc cm2
 lda #<{VMAX}
 sta tmp
 lda #>{VMAX}
 sta tmp2
cm2: lda tmp
 sec
 sbc cl
 sta tmp
 lda tmp2
 sbc chh
 sta tmp2
 bmi cm3
 lda tmp                  ; down: round up, so that we arrive
 clc
 adc #3
 sta tmp
 bcc cm3
 inc tmp2
cm3: lda tmp2
 cmp #128
 ror tmp2
 ror tmp
 lda tmp2
 cmp #128
 ror tmp2
 ror tmp
 lda tmp
 clc
 adc cl
 sta cl
 lda tmp2
 adc chh
 sta chh
 sta tmp
 lda cl
 lsr tmp
 ror
 lsr
 lsr
 lsr
 lsr
 sta cf
; sector flags of the six floors in view, in tower slot order
 sta fi
 lda #6
 sta nf
lt1: ldy fi
 ldx F6,y
 txa
 asl
 asl
 asl
 asl
 tax
 lda fi                   ; sp = LIT + floor*32 + first sector
 sta sph
 lda #0
 lsr sph
 ror
 lsr sph
 ror
 lsr sph
 ror
 sta tmp
 lda a
 lsr
 lsr
 lsr
 lsr
 sec
 sbc #6
 and #15
 clc
 adc tmp
 adc #<LIT
 sta sp
 lda sph
 adc #>LIT
 sta sph
 ldy #0
"""+''.join(f' lda (sp),y\n sta LA+{i},x\n'+(' iny\n' if i<12 else '') for i in range(13))
# masks for the cells beside the tower: right = sectors 2..6, left = sectors -6..-2
for idx,base in ((13,-6),(14,2)):
    src+=f' lda LA+{base+4+6},x\n'+''.join(f' asl\n ora LA+{base+b+6},x\n' for b in (3,2,1,0))+f' sta LA+{idx},x\n'
src+=f""" inc fi
 dec nf
 beq lt2
 jmp lt1
; scanline table for the next picture
lt2: lda cur
 eor #1
 sta cur
 clc
 adc #>VT0
 sta vph
 lda #0
 sta vpl
 ldy cf
 ldx F6,y
 lda cl
 and #31
 clc
 adc M32,x
 adc #19
 tax
 lda cur
 bne lv1
 jsr vb0
 jmp lv2
lv1: jsr vb1
lv2: lda hl               ; hero
 sec
 sbc cl
 tay
 sty ly
 lda hl
 and #15
 tax
 lda #16
 sta n
lv3: txa
 ora #{R_H}
 sta (vpl),y
 iny
 inx
 cpx #16
 bne lv4
 ldx #0
lv4: dec n
 bne lv3
 lda cf                   ; sky above the roof
 bne lv6
 lda #32
 sec
 sbc cl
 tay
 dey
 lda #{BLK}
lv5: sta (vpl),y
 dey
 bpl lv5
lv6: lda #<{HT}           ; water line on screen?
 sec
 sbc cl
 sta wl
 lda #>{HT}
 sbc chh
 bne lv9
 lda wl
 cmp #{E}
 bcs lv9
 jsr water
lv9:
; status lines, a part per step
 lda stp
 and #3
 beq hu0
 cmp #1
 beq hu1
 cmp #2
 beq hu2
{show(35,'fmn')} rts
hu0:
{show(5,'dc')} rts
hu1:
{show(14,'dmx')} lda gnd
 beq hu9
 lda #{NF-1}
 sec
 sbc fl
 ldx #48
hu3: cmp #10
 bcc hu4
 sbc #10
 inx
 bne hu3
hu4: ora #48
 sta {0x8000+HUD+80+7}
 stx {0x8000+HUD+80+6}
hu9: rts
hu2:
{show(26,'fre')} rts
wfr: .byte 1,0,2,0
; is there a platform under his feet? z = no. his feet are 8 units apart
under: lda hl
 clc
 adc #16
 sta tmp
 lda hh                   ; table offset floor*32 = the line itself without its low 5 bits
 adc #>LIT
 sta sph
 lda tmp
 and #$e0
 sta tmp
 lda #<LIT
 sta sp
 lda a
 sec
 sbc #4
 lsr
 lsr
 lsr
 lsr
 ora tmp
 tay
 lda (sp),y
 bne un1
 lda a
 clc
 adc #4
 lsr
 lsr
 lsr
 lsr
 ora tmp
 tay
 lda (sp),y
un1: rts
; the water shows the lines above it, last one first, bent by a ripple
water: lda wl
 sta wd
 tay
 dey
 sty tmp                  ; mirror line
 lda stp
 lsr
 sta rip
 ldy wl
 lda #{R_W}
 sta (vpl),y
 iny
wa1: cpy #{E-1}
 bcs wa9                  ; two scanlines at a time
 ldx rip
 inc rip
 dec tmp
 dec tmp
 lda RIP,x
 bmi wa3
 eor #$ff
 sec
 adc tmp
 sty wd
 tay
 lda (vpl),y
 ldy wd
wa2: sta (vpl),y
 iny
 sta (vpl),y
 iny
 bne wa1
wa3: lsr
 lda #{BLK}
 bcc wa2
 lda #{R_W}
 bne wa2
wa9: bne wa8                ; an odd line left at the bottom
 lda #{BLK}
 sta (vpl),y
wa8: rts
{vbuild(0)}{vbuild(1)}
dec4: ldy #0
de1: lda #48
 sta tmp
de2: lda vv
 cmp P10L,y
 lda vvh
 sbc P10H,y
 bcc de3
 sta vvh
 lda vv
 sec
 sbc P10L,y
 sta vv
 inc tmp
 bne de2
de3: lda tmp
 sta {0x8000+HUD+120},x
 inx
 iny
 cpy #4
 bne de1
 rts
init: ldx #39
in1: lda H1,x
 sta {0x8000+HUD+80},x
 lda H2,x
 sta {0x8000+HUD+120},x
 lda #{row0[0x33]}
 sta {scr(R_W)},x
 dex
 bpl in1
 lda #<{NF*32-16}
 sta hl
 lda #>{NF*32-16}
 sta hh
 lda #<{VMAX}
 sta cl
 lda #>{VMAX}
 sta chh
 lda #{(NF-1)}
 sta fl
 lda #1
 sta gnd
 jsr logic
 rts
; ================= interrupts: A on line 1 sets up the lead-in frame, B draws the picture
irq: bit $e844
 lda half
 bne irqb
{crt(4,NOEND)}{crt(6,2)}{crt(7,NOVS)}{latch(FC-PA-2)} inc half
 jmp irqx
irqb:
{latch(PA-2)} dec half
 jsr k1w
{crt(9,7)}{crt(4,15)}{crt(6,4)}{crt(7,13)} inc frm
irqx: pla
 tay
 pla
 tax
 pla
 rti
; ================= the picture: cycle-exact, 50 cycles per scanline
 .align 256
k1w: lda $e845
 cmp #$39
 bne k1w
 nop
 nop
 nop
 nop
 lda $e844
 and #15
 eor #15
 sta k1b+1
k1b: bcs *+2
 .byte $c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c5,$ea
{crt(4,5)}{delay(325,'k1d')}
 ldy #0
fi1: ldx VT0,y             ; lead-in frame, line -2: address of picture line 0
 lda #12
 sta CR
 lda TWH,x
 sta CD
 lda #13
 sta CR
 lda TWL,x
 sta CD
{delay(56,'kz')}
{crt(9,0)}{crt(4,0)}     ; picture line 0, both counters 0: from now on a crtc frame is ONE scanline
{delay(30,'ky')}
 ldy #0
 iny
 iny
kl:
idxp: ldx VT0,y
 lda #12
 sta CR
 lda TWH,x
 sta CD
 lda #13
 sta CR
 lda TWL,x
 sta CD
 nop
 nop
 nop
 nop
 bit $00
 iny
 cpy #{E}
 bne kl                  ; = 50
 nop
{delay(8,'kq')}
{ptr(HUD)} nop
{delay(16,'kx')}
 rts
kle:
; ================= data
 .align 256
"""
for k in ('BT','OT','SPR','RIP','TWH','TWL','LIT'): src+=f'{k}: .data d_{k}\n'
for k in data:
    if k not in ('BT','OT','SPR','RIP','TWH','TWL','LIT'): src+=f'{k}: .data d_{k}\n'
src+='END:\n'
code,s=assemble(src,0x401,syms)
assert s['END']<=0x7d00,hex(s['END']); assert s['k1w']>>8==(s['kle']-1)>>8; assert s['exact']>>8==s['edge']>>8
assert not s['BT']&255 and not s['OT']&255 and not s['SPR']&255 and not s['LIT']&255 and s['TWL']>>8==(s['TWL']+127)>>8
if __name__=='__main__':
    open(f'{HERE}/tower.prg','wb').write(b'\x01\x04'+code)
    open(f'{HERE}/tower.lbl','w').write(''.join(f'al {v:06x} .{k}\n' for k,v in s.items() if isinstance(v,int) and v>=0x400 or k in zp))
    print('ok, ends at',hex(s['END']),'rows used 33 of 47')
