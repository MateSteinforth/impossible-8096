#!/usr/bin/env python3
"""TOWER, a game for the PET 8096 - builds tower.prg and tower.lbl

Picture: 160 scanlines, each one a complete CRTC frame that shows one of 47 rows of characters (the twister kernel of
../build.py), in the upper/lower case character set, whose top pixel rows hold every pattern of double-width dots.
Game: one step every two frames. Gap 1 = draw (must end before the beam is back) + logic, gap 2 = rest of the logic."""
import math,os,sys
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(HERE))
from asm6502 import assemble,delay
CG=open('/Applications/vice-arm64-gtk3-3.10/VICE.app/Contents/Resources/share/vice/PET/characters-2.901447-10.bin','rb').read()[1024:]
LINES=336; FC=LINES*50; NOVS=NOEND=100; E=144      # 64 lines lead-in, 144 picture, 128 status
PA=2618                      # irq A (line 1: crtc registers) -> irq B (picture)
# ---- screen ram: 47 rows of 40, then the status frame (blank, blank, text, text)
R_A,R_B,R_T,R_F,R_S,R_H,R_M,R_S2,R_P,R_W,BLK=0,2,4,9,14,16,32,44,45,46,47   # bricks, platforms, stars, hero, 2 monsters, stars, stars only, water
HUD=2048-160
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
U=256/(2*math.pi); RT,RP=64,88; C0,C1=12,28    # tower and platform radius, first and last+1 tower cell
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
    for c in range(C0,C1): BT+=[cell(lambda x:brick(x,p,t>>1,t&1),c) for p in range(16)]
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
OT=[]; OUTC=[9,10,11,28,29,30]
for p in range(16):
    for kind in 'TF':
        for c in OUTC:
            sgn=1 if c>=C1 else -1; base=2 if c>=C1 else -6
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
    segs=[[]]; bnd=[]; secs=[sect(C0*8,p)]
    for c in range(C0,C1):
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
# ---- three towers: floor 1 = roof, 2 = goal, 16 = the base, all three all the way round. bit s = platform in sector s
NF=16; NL=20; LEVS=[]
for dirs,wide in (([2,2,-3,-2,3,2,2,-3,-3,2,3,-2,-2],1),([3,-2,3,3,-2,-3,-3,2,3,3,-2,3,2],1),([-3,-3,2,-3,3,3,-2,3,3,-2,-3,-3,3],0)):
    LEV=[0]*NL; LEV[1]=LEV[2]=LEV[NF]=0xffff; P=0
    for i,f in enumerate(range(NF-1,2,-1)):
        P=(P+dirs[i])%16
        for q in (P,P+1,P+2 if i%3 and wide else P,P+7+i%4,P+8+i%4 if wide else P): LEV[f]|=1<<q%16
    LEVS.append(LEV)
LIT=[m>>(q%16)&1 for m in LEVS[0] for q in range(32)]
# monsters: at most two of these floors are on screen at a time, always neighbours in the list -> row sets 0,1,0,1,0
MF=[14,12,9,7,4]; NM=5; MSPD=[[1,-1,1,-1,1],[1,-1,2,-1,-2],[2,-1,-2,1,-2]]; MA0=[100,150,60,200,128]
HT=NF*32+8; VMAX=HT+40-E; HMIN=39      # water line, lowest camera, head under the roof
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
# monsters: 12 double-width dots x 6 lines, 4 shifts, column by column
MON=["""
..########..
.##..##..##.
############
############
.##.##.##.#.
.#...#...#..
""","""
..########..
.##..##..##.
############
############
.#.##.##.##.
..#...#...#.
"""]
MSPR=[]
for m in MON:
    for sh in range(4):
        pic=['.'*sh+l+'.'*(4-sh) for l in m.split()]
        for c in range(4):
            for l in pic:
                q=l[c*4:c*4+4]; MSPR.append(0 if q=='....' else row0[bits([ch=='#' for ch in q for _ in (0,1)])])
MCEL=[];MSH=[];MVIS=[]            # by angle seen from us: cell, shift*24, 0 hidden 1 in front 2 behind the tower
for i in range(256):
    x=round((160+84*math.sin(i/U)-12)/2); fr=math.cos(i/U)>=0
    MCEL.append(x>>2); MSH.append((x&3)*24); MVIS.append(1 if fr else 2 if 2*x+24>C1*8 or 2*x<C0*8 else 0)
MOUT=[8,9,10,11,28,29,30,31,32]
# stars: 4 rows with 4 stars each, spread over one turn = 512 pixels, and the scanlines they may appear on
SX=[5,78,133,214, 22,97,160,240, 40,108,171,229, 12,66,140,190]; SROW=[R_S,R_S+1,R_S2,R_P]
SCH=[row0[(0x80 if i%3 else 0xc0)>>2*k] for i in range(4) for k in range(4)]
YS=[3,14,22,37,45,56,68,77,85,99,107,117,126,136,141]; NS=len(YS)
# ---- scanline tables
TM=[]
for j in range(160+E+8):
    k,u=j//32%5,j%32
    TM.append(BLK if u%8==7 else R_T+k if u<2 else R_F+k if u<7 else (R_B if u//8==2 else R_A)+u%2)
TWH=[ma(scr(r)-0x8000)[0] for r in range(48)]; TWL=[ma(scr(r)-0x8000)[1] for r in range(48)]
RIP=[]                       # reflection: how many lines to look further up; 128 = dark, 129 = glint
for i in range(256):
    RIP.append(128 if i%4==3 else 129 if i%32==10 else round(2.5+2.4*math.sin(i*2*math.pi/16)))
JV=[6,5,5,5,4,4,3,3,2,2,1,1]; FV=[0,1,1,2,2,3,3,4,4,5,5,6]
keys=[(3,0,4),(3,1,8),(8,2,64),(5,7,4),(3,7,8),(7,4,64)]   # A D space, 4 6 0 on the number pad
def sc(s): return [ord(c) for c in s]
H1='SCORE 000000    HIGH 000000    LIVES 3  '
MSG=['      PRESS SPACE TO CLIMB THE TOWER    ','FLOOR 00 OF 14  TOWER 1  A,D AND SPACE  ','   YOU MADE IT! 1000 POINTS. NEXT TOWER ',
  '           BUILDING THE TOWER...        ','   GAME OVER.  PRESS SPACE TO TRY AGAIN ']; assert all(len(m)==40 for m in [H1]+MSG)
SCO=0x8000+HUD+80+6; HIS=SCO+15; LIV=SCO+31; ML=0x8000+HUD+120
SF=[0, 150,130,112,98,86,76,0, 90,60,90,60,45,0, 200,250,180,250,220,250,240,250,0, 119,94,79,59,79,59,47,59,47,39,39,39,0]   # jump, points, hit, top
SJ,SPT,SHIT,STOP=1,8,14,23
data=dict(BT=BT,OT=OT,LIT=LIT,SPR=SPR,TM=TM,TWH=TWH+[0]*(128-48),TWL=TWL+[0]*(128-48),RIP=RIP,JV=JV,FV=FV,H1=sc(H1),MSGT=sc(''.join(MSG)),MSPR=MSPR+[0]*64,MCEL=MCEL,MSH=MSH,MVIS=MVIS,SX=SX,SCH=SCH,YS=YS,SF=SF,
  F5=[f%5 for f in range(NL+5)],M40=[k*40 for k in range(5)],M32=[k*32 for k in range(5)],
  MFL=[(f*32-7)&255 for f in MF],MFH=[(f*32-7)>>8 for f in MF],MSD=[v&255 for l in MSPD for v in l],MA0=MA0,
  MAPL=[m&255 for l in LEVS for m in l],MAPH=[m>>8 for l in LEVS for m in l],
  KROW=[k[0] for k in keys],KBIT=[1<<k[1] for k in keys],KACT=[k[2] for k in keys],
  )
zp='''frm half sfrm late torn cur vpl vph a hl hh cl chh cf fi fk kn inj knl gnd jt fr an lt rem remh t0 t0h t1 t1h dc dch
dmx dmxh fre freh fmn fmnh tz tmp tmp2 sp sph hs hsh ly n wl wd rip hud stp vv vvh nf slo shi ks fl warm rl rm
st tim bi tow lives inv msn mi sfx topf xd fs hv hd hcel sv,2 sc,2 so,2 sd,2 sb mv i5 dl dhh yy knp blk'''.replace(',2','_ ?').split()
for i,z in enumerate(zp):          # name_ ? = two bytes
    if z=='?': zp[i]=zp[i-1]+'2'
syms={z:2+i for i,z in enumerate(zp)}; assert 2+len(zp)<0x90 and len(set(zp))==len(zp)
syms.update({'d_'+k:v for k,v in data.items()}); syms.update(CR=0xe880,CD=0xe881,LA=0x7f00,VT0=0x7d00,VT1=0x7e00,MANG=0x7f50,MJ=0x7f58,HSPR=0x7f60,SCN=0x7f80,SCO_=0x7f90,SCC=0x7fa0,**{'SCO':SCO,'HIS':HIS})
def crt(r,v): return f' lda #{r}\n sta CR\n lda #{v}\n sta CD\n'
def ptr(off): h,l=ma(off); return crt(12,h)+crt(13,l)
def latch(v): return f' lda #{v&255}\n sta $e846\n lda #{v>>8}\n sta $e847\n'
def bricks():
    """all rows that show plain bricks, one column at a time. x = phase"""
    s=''
    dst=[[R_A,R_S,R_S+1],[R_A+1],[R_B,R_S2],[R_B+1]]
    for k in range(8,15): dst[k%2].append(R_H+k)       # hero row k always lies over world lines = k mod 16: its brick type never changes
    for m in range(12): dst[(25+m%6)%2].append(R_M+m)  # monsters fill lines 25..30 of a floor
    for i,c in enumerate(range(C0,C1)):
        for t in range(4): s+=f' lda BT+{(t*16+i)*16},x\n'+''.join(f' sta {scr(r,c)}\n' for r in dst[t])
    return s
def upper():
    """hero rows 0-6 as plain bricks"""
    return ''.join(f' lda {scr(R_B+t,c)}\n'+''.join(f' sta {scr(R_H+k,c)}\n' for k in range(t,7,2)) for c in range(C0,C1) for t in (0,1))
def chain(name,order,slab):
    """hero rows one after the other, as platform (x = slot*40) or as bricks; enter anywhere"""
    s=''
    for k in order:
        s+=f'{name}{k}:\n'
        if slab: s+=''.join(f' lda {scr(R_T if k<2 else R_F,c)},x\n sta {scr(R_H+k,c)}\n' for c in range(9,31))
        else: s+=' lda #32\n'+''.join(f' sta {scr(R_H+k,c)}\n' for c in OUTC)+''.join(f' lda {scr(R_B+k%2,c)}\n sta {scr(R_H+k,c)}\n' for c in range(C0,C1))
    return s+f'{name}x: rts\n'
def monblit(t,rows,src):
    """x = cell, y = sprite offset, mv = 2: only beside the tower"""
    s=f'mb{t}: lda #4\n sta blk\nmb{t}a: lda mv\n cmp #2\n bne mb{t}b\n cpx #{C0}\n bcc mb{t}b\n cpx #{C1}\n bcs mb{t}b\n tya\n clc\n adc #6\n tay\n bne mb{t}c\nmb{t}b:\n'
    s+=''.join(f' lda {src},y\n beq *+5\n sta {scr(r)},x\n iny\n' for r in rows)
    return s+f'mb{t}c: inx\n dec blk\n bne mb{t}a\n rts\n'
def monclear(rows): return ' lda #32\n'+''.join(f' sta {scr(r,c)}\n' for r in rows for c in MOUT)
def vbuild(n): return f'vb{n}: ldy #{E//8-1}\nvb{n}l:\n'+''.join(f' lda TM+{i},x\n sta VT{n}+{i},y\n' for i in range(0,E,E//8))+f' dex\n dey\n bpl vb{n}l\n rts\n'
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
 lda #$50                ; timer 1 free running, shift register = sound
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
 lda fs
 sta fi
 lda #5
 sta n
df0: ldy fi
 ldx F5,y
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
; hero rows 0-6: bricks, or a copy of the platform he is passing
 lda hl
 and #31
 cmp #7
 bcc dh1
 cmp #17
 bcc dh0
 sbc #17                  ; his feet are in the next platform: rows 0..n are platform
 cmp #6
 bcc dh2
 lda #6
dh2: sta slo
 ldy fl
 iny
 jsr slotx
 ldy slo
 lda cdl,y
 sta tmp
 lda cdh,y
 sta tmp+1
 jsr jtmp
 ldy slo
 lda bul,y
 sta tmp
 lda buh,y
 jmp dh3
dh1: sta slo              ; his head is: rows n..6 are platform
 ldy fl
 jsr slotx
 ldy slo
 lda cul,y
 sta tmp
 lda cuh,y
 sta tmp+1
 jsr jtmp
 ldy slo
 lda bdl,y
 sta tmp
 lda bdh,y
dh3: sta tmp+1
 jsr jtmp
 lda #1
 sta xd
 jmp dh9
jtmp: jmp (tmp)
slotx: ldx F5,y
 lda M40,x
 tax
 rts
dh0: lda xd
 beq dh8
 lda #0
 sta xd
 lda #32
{"".join(f" sta {scr(R_H+k,c)}{chr(10)}" for k in range(7) for c in OUTC)}dh8:
{upper()}
dh9: lda #32
{"".join(f" sta {scr(R_H+k,c)}{chr(10)}" for k in (7,15) for c in range(18,22))}
; monsters: wipe beside the tower if something was there, then draw
 lda sd_
 beq dm1
 lda #0
 sta sd_
{monclear(range(R_M,R_M+6))}
dm1: lda sd_2
 beq dm2
 lda #0
 sta sd_2
{monclear(range(R_M+6,R_M+12))}
dm2: lda hd
 beq dm3
 lda #0
 sta hd
{monclear(range(R_H+9,R_H+15))}
dm3: lda sv_
 beq dm4
 sta mv
 ldx sc_
 cpx #{C0}
 bcc dq0
 cpx #{C1-3}
 bcc dr0_
dq0: stx sd_
dr0_:
 ldy so_
 jsr mb0
dm4: lda sv_2
 beq dm5
 sta mv
 ldx sc_2
 cpx #{C0}
 bcc dq1
 cpx #{C1-3}
 bcc dr1_
dq1: stx sd_2
dr1_:
 ldy so_2
 jsr mb1
dm5: lda hv
 beq dm6
 sta mv
 ldx sb
 cpx #{C0}
 bcc dq2
 cpx #{C1-3}
 bcc dr2_
dq2: stx hd
dr2_:
 ldy #0
 jsr mb2
dm6:
"""
for q in range(12): src+=f' ldy SCO_+{q}\n lda #32\n sta {scr(SROW[q//4])},y\n'        # stars: old ones out, new ones in
for q in range(12): src+=f' ldy SCN+{q}\n sty SCO_+{q}\n lda SCC+{q}\n sta {scr(SROW[q//4])},y\n'
src+=f' lda cf\n bne dp1\n'
for q in range(12,16): src+=f' ldy SCO_+{q}\n lda #32\n sta {scr(SROW[q//4])},y\n'
for q in range(12,16): src+=f' ldy SCN+{q}\n sty SCO_+{q}\n lda SCC+{q}\n sta {scr(SROW[q//4])},y\n'
src+="""dp1: lda inv                 ; hero, blinking after a hit
 and #2
 beq dp2
 rts
dp2: lda #0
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
up,dn=range(7),range(6,-1,-1)
src+=chain('cu',up,1)+chain('cd',dn,1)+chain('bu',up,0)+chain('bd',dn,0)
# after rows 0..n of platform come bricks n+1..6 (bu), after rows n..6 bricks n-1..0 (bd)
tab=lambda nm,ls: f'{nm}l: .byte '+','.join('<'+l for l in ls)+f'\n{nm}h: .byte '+','.join('>'+l for l in ls)+'\n'
src+=tab('cu',[f'cu{k}' for k in up])+tab('cd',[f'cd{k}' for k in up])+tab('bu',[f'bu{k+1}' if k<6 else 'bux' for k in up])+tab('bd',[f'bd{k-1}' if k else 'bdx' for k in up])
src+=monblit(0,range(R_M,R_M+6),'MSPR')+monblit(1,range(R_M+6,R_M+12),'MSPR')+monblit(2,range(R_H+9,R_H+15),'HSPR')
src+='sll: .byte '+','.join(f'<sl{k}' for k in range(16))+'\nslh: .byte '+','.join(f'>sl{k}' for k in range(16))+'\n'
src+=''.join(slabcode(p) for p in range(16))
ORDER=('BT','OT','SPR','RIP','MSPR','MCEL','MSH','MVIS','TWH','TWL','LIT')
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
 lda kn                   ; new presses only count for the menu
 tax
 eor knp
 and kn
 and #64
 stx knp
 sta tmp
 ldx sfx                  ; sound, one value per step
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
 beq ls3
 dec inv
ls3: lda st
 cmp #1
 beq play
 ldx #0                   ; no control over the hero
 stx kn
 cmp #2
 beq st2
 cmp #3
 beq st3
 lda tmp                  ; waiting for space
 beq play
 ldx #5
 lda #48
sn1: sta SCO,x
 dex
 bpl sn1
 lda #51
 sta {LIV}
 lda #3
 sta lives
 lda #0
 sta tow
newtow: lda #0
 sta bi
 sta inv
 lda #3
 sta st
 jsr setmsg
 jsr hreset
 jmp play
st2: dec tim
 bne play
 inc tow
 jmp newtow
st3: jsr bfloor            ; build the new tower, one floor per step
 inc bi
 lda bi
 cmp #{NL}
 bne play
 lda #1
 sta st
 jsr setmsg
 lda #{NF}
 sta topf
 jsr mreset
play:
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
 lda #{SJ}
 sta sfx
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
; ================= monsters: move, hit, points
 ldx #{NM-1}
mo1: ldy tow
 cpy #3
 bcc mo2
 ldy #2
mo2: txa
 clc
 adc m5,y
 tay
 lda st                   ; they rest while a tower is built
 cmp #3
 beq mo3
 lda MANG,x
 clc
 adc MSD,y
 sta MANG,x
mo3: lda MFL,x             ; dl = lines from his head down to the monster
 sec
 sbc hl
 sta dl
 lda MFH,x
 sbc hh
 bne mo8
 lda MANG,x
 sec
 sbc a
 clc
 adc #7
 cmp #15
 bcs mo8                  ; not close
 lda st
 cmp #1
 bne mo9
 lda dl
 cmp #15
 bcs mo5
mo4: lda inv
 bne mo9
 lda #75                  ; hit
 sta inv
 lda #{SHIT}
 sta sfx
 dec lives
 dec {LIV}
 lda lives
 bne mo9
 sta st                   ; game over
 lda #4
 jsr setmsg
 jmp mo9
mo5: lda gnd
 bne mo9
 lda dl
 cmp #38
 bcs mo9
 lda MJ,x                 ; he is in the air above it: points, once per pass
 bne mo9
 lda #1
 sta MJ,x
 lda #{SPT}
 sta sfx
 stx i5
 ldx #4
 lda #5
 jsr points
 ldx i5
 jmp mo9
mo8: cmp #$ff             ; monster slightly above his head?
 bne mo8a
 lda dl
 cmp #$fc
 bcc mo8a
 lda MANG,x
 sec
 sbc a
 clc
 adc #7
 cmp #15
 bcs mo8a
 lda st
 cmp #1
 beq mo4
mo8a: lda MANG,x           ; far enough away: may score again
 sec
 sbc a
 clc
 adc #24
 cmp #49
 bcc mo9
 lda #0
 sta MJ,x
mo9: dex
 bmi mo10
 jmp mo1
; progress
mo10: lda st
 cmp #1
 bne mo12
 lda gnd
 beq mo12
 ldx fl
 inx
 cpx topf
 bcs mo12
 stx topf
 cpx #2
 beq mo11
 ldx #3                   ; a new floor: 100
 lda #1
 jsr points
 jmp mo12
mo11: lda #2                ; the top: 1000
 sta st
 lda #90
 sta tim
 lda #2
 jsr setmsg
 lda #{STOP}
 sta sfx
 ldx #2
 lda #1
 jsr points
mo12:
; camera: hero at line 68, a quarter of the way per step
 lda hl
 sec
 sbc #68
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
; sector flags of the five platforms in view, in tower slot order
 tax
 lda cl
 and #31
 cmp #7
 bcc lt0
 inx
lt0: stx fs
 stx fi
 lda #5
 sta nf
lt1: ldy fi
 ldx F5,y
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
 ldx F5,y
 lda cl
 and #31
 clc
 adc M32,x
 adc #{E//8-1}
 tax
 lda cur
 bne lv1
 jsr vb0
 jmp lv2
lv1: jsr vb1
lv2:
; monsters into the scanline table
 lda #0
 sta sv_
 sta sv_2
 sta hv
 ldx #{NM-1}
ml1: lda MFL,x             ; first scanline = yy, -5..{E-1}
 sec
 sbc cl
 sta yy
 lda MFH,x
 sbc chh
 beq ml2
 cmp #$ff
 bne ml8
 lda yy
 cmp #$fb
 bcs ml3
ml8: dex
 bpl ml1
 jmp ml9
ml2: lda yy
 cmp #{E}
 bcs ml8
ml3: lda MANG,x
 sec
 sbc a
 tay
 lda MVIS,y
 beq ml8
 sta mv
 lda MCEL,y
 sta tz
 txa
 and #1
 tay
 lda mrow,y
 sta tmp
 stx i5
 ldx #6
 ldy yy
ml4: cpy #{E}
 bcs ml5
 lda tmp
 sta (vpl),y
ml5: iny
 inc tmp
 dex
 bne ml4
 ldx i5
 lda MANG,x
 sec
 sbc a
 tay
 lda stp                  ; legs
 and #4
 beq ml6
 lda #96
ml6: clc
 adc MSH,y
 sta tmp2
 lda MFL,x                ; does he share scanlines with it?
 sec
 sbc hl
 sta dl
 lda MFH,x
 sbc hh
 beq ml7
 cmp #$ff
 bne mla
 lda dl
 cmp #$fb
 bcs mlb
 bcc mla
ml7: lda dl
 cmp #16
 bcs mla
mlb: lda mv
 sta hv
 lda tz
 sta hcel
 txa
 pha
 ldx tmp2                 ; copy the sprite, leave out lines he does not cover
 ldy #0
mlc: lda dl
 sta tmp
 lda #6
 sta n
mld: lda tmp
 cmp #16
 lda #0
 bcs mle
 lda MSPR,x
mle: sta HSPR,y
 inx
 iny
 inc tmp
 dec n
 bne mld
 cpy #24
 bne mlc
 pla
 tax
 lda dl
 cmp #11                  ; completely inside his rows: no need to draw it twice
 bcc mlf
mla: txa
 and #1
 tay
 lda mv
 sta sv_,y
 lda tz
 sta sc_,y
 lda tmp2
 sta so_,y
mlf: jmp ml8
ml9: lda hcel
 sta sb
 lda hl               ; hero
 sec
 sbc cl
 tay
 lda hh
 sbc chh
 bne lv7
 cpy #{E-15}
 bcs lv7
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
lv7: lda cf                   ; sky above the roof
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
lv6:
; stars: x moves with the angle, the scanline with a quarter of the climb
 lda a
 lsr
 bcs sr9                  ; (the angle is always even)
 ldx #11
 lda cf
 bne sr1
 ldx #15
sr1: lda SX,x
 clc
 adc a
 tay
 and #3
 sta tmp
 tya
 lsr
 lsr
 cpx #12
 bcs sr2                  ; the sky row has no tower
 cmp #{C0-1}
 bcc sr3
 cmp #{C1}
 bcc sr4
sr2: cmp #39
 bcs sr4
sr3: sta SCN,x
 txa
 and #3
 asl
 asl
 ora tmp
 tay
 lda SCH,y
 bne sr5
sr4: lda #{C0-1}
 cpx #12
 bcc sr6
 lda #39
sr6: sta SCN,x
 lda #32
sr5: sta SCC,x
 dex
 bpl sr1
sr9: lda chh
 lsr
 lda cl
 ror
 lsr
 sta tmp
 lda #{VMAX//4}
 sec
 sbc tmp
 sta tmp
 ldx #{NS-1}
ss1: lda YS,x
 clc
 adc tmp
 bcs ss0
 cmp #{E}
 bcc ss2
ss0: sbc #{E}
ss2: tay
 eor cl
 lsr
 bcc ss3
 iny                      ; only even world lines have a row with stars
ss3: cpy #{E}
 bcs ss8
 lda (vpl),y
 beq ss4
 cmp #{R_B}
 beq ss5
 cmp #{BLK}
 bne ss8
 lda cf                   ; blank: sky or a joint?
 bne ss8
 tya
 clc
 adc cl
 cmp #32
 bcs ss8
 lda #{R_P}
 bne ss7
ss4: txa
 and #1
 ora #{R_S}
 bne ss7
ss5: lda #{R_S2}
ss7: sta (vpl),y
ss8: dex
 bpl ss1
 lda #<{HT}           ; water line on screen?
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
; message line, 8 letters per step; then the floor number
 ldy mi
 cpy #40
 bcs hm2
 ldx msn
 lda #8
 sta n
hm1: lda MSGT,x
 sta {ML},y
 inx
 iny
 dec n
 bne hm1
 stx msn
 sty mi
 rts
hm2: lda st
 cmp #1
 bne hm9
 lda tow
 clc
 adc #49
 cmp #58
 bcc hm3
 lda #57
hm3: sta {ML+22}
 lda gnd
 beq hm9
 lda #{NF-1}
 sec
 sbc fl
 ldx #48
 cmp #10
 bcc hm4
 sbc #10
 inx
hm4: ora #48
 sta {ML+7}
 stx {ML+6}
hm9: rts
; message a
setmsg: tay
 lda m40,y
 sta msn
 lda #0
 sta mi
 rts
m40: .byte 0,40,80,120,160
m5: .byte 0,{NM},{2*NM}
mrow: .byte {R_M},{R_M+6}
; add a to digit x, keep the high score up to date
points: sta n
 stx tmp
po1: ldx tmp
po2: inc SCO,x
 lda SCO,x
 cmp #58
 bcc po3
 lda #48
 sta SCO,x
 dex
 bpl po2
po3: dec n
 bne po1
 ldx #0
po4: lda SCO,x
 cmp HIS,x
 bcc po9
 bne po5
 inx
 cpx #6
 bne po4
po9: rts
po5: ldx #5
po6: lda SCO,x
 sta HIS,x
 dex
 bpl po6
 rts
hreset: lda #<{NF*32-16}
 sta hl
 lda #>{NF*32-16}
 sta hh
 lda #1
 sta gnd
 lda #0
 sta a
 rts
mreset: ldx #{NM-1}
mr1: lda MA0,x
 sta MANG,x
 lda #0
 sta MJ,x
 dex
 bpl mr1
 rts
; platforms of floor bi of tower tow
bfloor: lda tow
bf0: cmp #3
 bcc bf1
 sbc #3
 bcs bf0
bf1: tax
 lda m20,x
 clc
 adc bi
 tax
 lda MAPL,x
 sta tmp
 lda MAPH,x
 sta tmp2
 lda bi
 lsr
 lsr
 lsr
 clc
 adc #>LIT
 sta sph
 lda bi
 asl
 asl
 asl
 asl
 asl
 sta sp
 ldy #0
bf2: lsr tmp2
 ror tmp
 lda #0
 rol
 sta (sp),y
 pha
 tya
 ora #16
 tay
 pla
 sta (sp),y
 tya
 and #15
 tay
 iny
 cpy #16
 bne bf2
 rts
m20: .byte 0,{NL},{2*NL}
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
init: ldx #39
in1: lda H1,x
 sta {0x8000+HUD+80},x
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
 lda #0
 sta tow
 jsr mreset
 ldx #15
 lda #11
in2: sta SCN,x
 sta SCO_,x
 dex
 bpl in2
 lda #32
 ldx #15
in3: sta SCC,x
 dex
 bpl in3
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
 cmp #$36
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
{crt(4,7)}{delay(325+800-768,'k1d')}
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
for k in ORDER: src+=f'{k}: .data d_{k}\n'
for k in data:
    if k not in ORDER: src+=f'{k}: .data d_{k}\n'
src+='END:\n'
code,s=assemble(src,0x401,syms)
assert s['END']<=0x7d00,hex(s['END']); assert s['k1w']>>8==(s['kle']-1)>>8; assert s['exact']>>8==s['edge']>>8
assert not s['BT']&255 and not s['OT']&255 and not s['SPR']&255 and not s['LIT']&255 and s['TWL']>>8==(s['TWL']+127)>>8
if __name__=='__main__':
    open(f'{HERE}/tower.prg','wb').write(b'\x01\x04'+code)
    open(f'{HERE}/tower.lbl','w').write(''.join(f'al {v:06x} .{k}\n' for k,v in s.items() if isinstance(v,int) and v>=0x400 or k in zp))
    print('ok, ends at',hex(s['END']),'rows used 47 of 47')
