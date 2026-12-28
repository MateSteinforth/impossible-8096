#!/usr/bin/env python3
"""IMPOSSIBLE/8096 v2 - builds impossible.prg
env (tests only): OUT=name  KD=kernel phase shift  SLACK=burned cycles/frame  ONLY=part number"""
import math,os,re
from asm6502 import assemble,delay
env=lambda k,d: int(os.environ.get(k,d))
KD,SLACK,ONLY=env('KD',0),env('SLACK',0),env('ONLY',-1); OUT=os.environ.get('OUT','impossible')
CG=open('/Applications/vice-arm64-gtk3-3.10/VICE.app/Contents/Resources/share/vice/PET/characters-2.901447-10.bin','rb').read()
E=160
# The video frame is LINES scanlines: 48 lead-in, 160 effect, 128 captions. Rules that keep it alive on real chips:
# - R5 (vertical adjust) stays 0. A UM6845R whose R5 is cleared during the adjust never resets its row counter.
# - R4 and R9 are collapsed on effect line 0, while the row and scanline counters are 0. (A HD6845S starts every
#   caption frame a line later, so there it is the last line of the lead-in, which is what that chip wants.)
# - R7 is out of reach (NOVS) except in the caption frame, or there is a second vsync in the picture.
# - R12/R13 must not change during row 0 of a frame that shows more than that row: a UM6845R reads them again on
#   every scanline of row 0.
# - R9 is never above 7: on the 8296 scanline address line RA4 is a RAM address line.
# VICE sizes its window from R4, R6 and R9 on line 16 of the lead-in; R4=NOEND there makes it leave the size alone.
LINES=336; FC=LINES*50; NOVS=NOEND=100
# ---- which byte does each screen code show in character row 0?
row0={}
for c in range(256):
    v=CG[(c&127)*8]^(255 if c&128 else 0)
    if v not in row0: row0[v]=c
row0[0]=0x20; row0[255]=0xa0
def near(b):
    pc=lambda v: bin(v).count('1')
    return row0[min(row0,key=lambda v: pc(v^b)*4+abs(pc(v)-pc(b))*3)]
MAP=[near(b) for b in range(256)]
def pack(px): return [sum(px[i+j]<<(7-j) for j in range(8)) for i in range(0,len(px),8)]
def rowbytes(px): return [MAP[b] for b in pack(px)]
LV=[0x00,0x10,0x22,0xaa,0xdd,0xff]
def shade(l,x): return LV[max(0,min(5,l))]>>(7-x%8)&1
def ma(off): m=off//2; return 0x10|m>>8,m&255
# ---- slices, 320 px wide: square bar, and three braided tubes
NP=44; TW=[]; HX=[]
for p in range(NP):
    th=p/NP*math.pi/2; px=[0]*320; R=152
    for j in range(4):
        a0=th+j*math.pi/2; a1=a0+math.pi/2; m=(a0+a1)/2
        if math.sin(m)<=1e-6: continue
        xl,xr=160+R*math.cos(a1),160+R*math.cos(a0)
        if xr-xl<1: continue
        lev=1+round(max(0,math.cos(m-math.radians(125)))*3.4)
        for x in range(320):
            c=x+.5
            if xl<=c<xr:
                u=(c-xl)/(xr-xl); d=min(c-xl,xr-c); v=min(u,1-u)
                px[x]=1 if d<1.5 else 0 if d<3.5 else shade(lev+1,x) if v<.13 else 0 if v<.16 else shade(lev+1,x) if .44<u<.56 else 0 if .41<u<.59 else shade(lev-1,x)
    TW+=rowbytes(px)
    px=[0]*320; r=40
    for s,cx in sorted((math.sin(a),160+112*math.cos(a)) for a in (p/NP*2*math.pi/3+j*2*math.pi/3 for j in range(3))):
        rr=r*(1+.14*s)
        for x in range(320):
            u=(x+.5-cx)/rr
            if abs(u)<1+4/rr: px[x]=0
            if abs(u)<1:
                b=max(0,-.55*u+.83*math.sqrt(1-u*u)); l=round(b*4.2+.9)-(s<-.3)
                px[x]=1 if rr*(1-abs(u))<1.5 else shade(max(1,l),x)
    HX+=rowbytes(px)
ph=[round(i*4*NP/256)%NP for i in range(256)]
twhi=[ma(p*40)[0] for p in ph]; twlo=[ma(p*40)[1] for p in ph]
def sine(c,a): return [round(c+a*math.sin(i*math.pi/128)) for i in range(512)]
# ---- kefrens
def uni(b):
    for c in [0x20,0xa0]+list(range(256)):
        if {CG[(c&127)*8+i]^(255 if c&128 else 0) for i in range(8)}=={b}: return c
kcol=[];k0=[];k2=[];k4=[]
for v in range(256):
    x=min(599,round(v*600/254)); s=x&7; kcol.append(x>>3)
    k0.append(uni(0xff>>s)); k2.append(uni((0xff00>>s)&255)); k4.append(uni(0x80>>s))
# ---- edge lists: initial state, deltas (255 = move only), 0
def edges(px):
    o=[255 if px[0] else 0]; last=0
    for i in range(1,len(px)):
        if px[i]!=px[i-1]:
            d=i-last
            while d>254: o.append(255); d-=255
            assert d>0
            o.append(d); last=i
    return o+[0]
# ---- checkerboards: goal drifts GP px per loop, baked; bank copy offset makes up for it
NF=32; W=112; GP=32; D=3; S=132.0; AS=.42; CHK=[]
def lineon(n,c,size,duty,cam): return [1 if ((i+.5-c)/size/2+cam+duty/2)%1<duty else 0 for i in range(n)]
for f in range(NF):
    t=(f+.5)/NF
    for ax in 'xy':
        for k in range(D):
            size=S/(k+1-t); life=D-1-k+t; duty=min(1,life/.9)*.5; cam=.5+(t-1)*.5
            CHK+=edges(lineon(W*8,432+f*GP/NF,size,duty,cam) if ax=='x' else lineon(256,128,size*AS,duty,cam))
    CHK+=[(lambda l:0x10 if l<.45 else 0x22 if l<1.05 else 0xaa if l<1.8 else 0xdd if l<2.25 else 0xff)(D-1-k+t) for k in range(D)]
CHT=[ma(r*80)[0] for r in range(8)]+[0]*120+[ma(r*80)[1] for r in range(8)]
YG=[round(48+42*math.sin(i*2*math.pi/256)) for i in range(256)]
# ---- ball: 24 half-height slices, 8 stored spin phases, 7 latitude bands
NK=24; BR=126; BAL=[]; BDK=[]; kr=[BR*math.sqrt(1-((k+.5)/NK)**2) for k in range(NK)]
for k in range(NK): BDK+=edges([1 if abs(x+.5-128)<kr[k] else 0 for x in range(256)])
for p in range(8):
    for k in range(NK):
        px=[]
        for x in range(256):
            u=(x+.5-128)/kr[k]
            px.append(int(abs(u)<1 and int((math.degrees(math.asin(max(-1,min(1,u))))+360-p*3.75)//30)&1))
        BAL+=edges(px)
BMP=[]; BMH=[]
for h in (53,49,45,40):            # squash levels
    BMH.append(h)
    for i in range(-h,h):
        y=(i+.5)/h; lat=math.degrees(math.asin(y)); band=int((lat+90)*7/180)
        BMP.append(min(NK-1,int(abs(y)*NK))+NK*(band&1))
BLT=[ma(r*32)[0] for r in range(48)]+[ma(0x740)[0]]*80+[ma(r*32)[1] for r in range(48)]+[ma(0x740)[1]]*80
BY=[];BP=[]
for i in range(64):
    u=(i+.5)/56; 
    if i<56: h=4*u*(1-u); l=0 if 4<i<52 else 1
    else: h=0; l=[1,2,3,3,3,2,2,1][i-56]
    cy=158-BMH[l]-h*(158-53-55); BY.append(round(128-cy)); BP.append(l)
# ---- rolling floor / ceiling: 36 checker rows of 48 chars
FW=48; FN=36; fw=[(3.6+(k/(FN-1))*(12.6-3.6))**2 for k in range(FN)]; FLR=[]
for w in fw: FLR+=rowbytes([int(math.floor((x+.5-192)/w+.5+64))&1 for x in range(FW*8)])
FLT=[]
for inv in (0,1):
    for k in range(64):
        FLT.append(ma(k*FW)[0]^(16 if inv else 0) if k<FN else ma(0x6e0)[0])
for inv in (0,1):
    for k in range(64): FLT.append(ma(k*FW)[1] if k<FN else ma(0x6e0)[1])
FZ=[int(64*150/(u+1))&255 for u in range(128)]
FK=[63 if u<8 else min(range(FN),key=lambda k:abs(fw[k]-1.5*(u+1))) for u in range(128)]
FO=[int(1500/(i+9))&255 for i in range(80)]
# ---- music
def N(semi): return max(1,min(254,round(62500/(261.63*2**(semi/12))-2)))
Ch=[[9,12,16],[5,9,12],[0,4,7],[7,11,14]]
mel=("21 . . 19 21 . 24 . 23 . 19 . 16 . . . 17 . . 16 17 . 21 . 19 . 17 . 16 . 12 . "
     "16 . . 14 16 . 19 . 24 . 23 . 19 . . . 19 . . 21 23 . 26 . 28 . 26 . 23 . 19 . ").split()
paged=dict(TWH=twhi,TWL=twlo,CHT=CHT+[0]*120,KCOL=kcol,K0=k0,K2=k2,K4=k4,SN=sine(63.5,63.5),SNK=sine(70,70),SNL=sine(57,57),
  WV0=sine(3,3),WV1=sine(7,7),WV2=sine(12,12),MAPT=MAP,NUH=[ma(0x710)[0]]*256,NUL=[ma(0x710)[1]]*256,BLT=BLT,FLT=FLT,FZK=FZ+FK,YGT=YG)
# order of play
TWI,FLO,HEL,KFR,BAL_,CHA,CHB,CUB=range(8)
SEQ=[TWI,FLO,HEL,BAL_,TWI,CUB,CHA,KFR, FLO,CUB,CHB,HEL,BAL_,CUB,KFR,CHA]
if ONLY>=0: SEQ=[TWI if ONLY else KFR,ONLY]
plain=dict(TWR=TW,HXR=HX,FLR=FLR,CHKD=CHK,BALD=BAL,BDKD=BDK,BMPD=BMP,BMHD=BMH,BYD=BY,BPD=BP,FOD=FO,NOTET=[N(i) for i in range(32)],
  ARPT=[x for c in Ch for x in c+[c[0]+12]],MELT=[255 if m=='.' else int(m) for m in mel],DRT=[1,0,0,0,2,0,0,1,1,0,1,0,2,0,0,2],
  SEQT=SEQ,PGL=list(range(0x90,0xe8))+list(range(0xf0,0x100)))
# ---- cube: everything here is constants of the renderer, no frames
CSH=[0x20,0x21,0x08,0x66,0x88,0xa0]           # shades that work with scanline pairs
CR2=38; CW=24; CBUF=CR2*CW
two=lambda c:[CG[(c&127)*8+i]^(255 if c&128 else 0) for i in (0,1)]
PB=[0]*36; TRT=[]
for a in range(6):
    for b in range(6):
        if a==b: continue
        PB[a*6+b]=len(TRT)
        for x in range(8):
            m=0xff00>>x&255; A,B=two(CSH[a]),two(CSH[b]); want=[A[i]&m|B[i]&~m&255 for i in (0,1)]
            def cost(c):
                t=two(c); return sum(bin(t[i]^want[i]).count('1')*4 for i in (0,1))+3*abs(sum(bin(v).count('1') for v in t)-sum(bin(v).count('1') for v in want))
            TRT.append(min([0x20,0xa0]+list(range(256)),key=cost))
CD_=400
def kz(z): return 98.6*CD_/(CD_+z)
KT=[round(kz(i*2-127)) for i in range(128)]; KY=[round(1.68*kz(i*2-127)) for i in range(128)]
RC=[min(65535,round(262144/d)) if d else 65535 for d in range(160)]
LVL=[min(5,1+int((b*8+14)/27)) for b in range(16)]
# edges with the faces to their left and right when walked from v0 to v1 (y down), faces -A +A -B +B -C +C
def edgetab():
    v=[[((i>>k&1)*2-1) for k in range(3)] for i in range(8)]; out=[]
    import itertools
    ang=(0.5,0.4)
    M=[[1,0,0],[0,1,0],[0,0,1]]
    for ax in range(3):
        for i in range(8):
            j=i|1<<ax
            if i==j: continue
            u,w=[k for k in range(3) if k!=ax]; f=2*u+(i>>u&1); g=2*w+(i>>w&1)
            # face f lies left of the walk i->j iff (outward normal x direction) points away from its centre
            n=[0,0,0]; n[u]=v[i][u]; d=[0,0,0]; d[ax]=1; c=[0,0,0]; c[w]=-v[i][w]    # edge -> face centre inside f
            cr=[d[1]*c[2]-d[2]*c[1],d[2]*c[0]-d[0]*c[2],d[0]*c[1]-d[1]*c[0]]
            side=sum(a*b for a,b in zip(cr,n))      # >0: d x c along outward normal
            # viewer looks along +z, x right, y down: outward normal has z<0; cross z<0 means c is to the ... of d
            out.append((i,j,g and f if side>0 else g,g if side>0 else f) if 0 else (i,j,*( (f,g) if side<0 else (g,f))))
    return out
EDG=edgetab(); assert len(EDG)==12
plain.update(KTT=KT,KYT=KY,RCL=[v&255 for v in RC],RCH=[v>>8 for v in RC],LVT=LVL,PBT=PB,CST=CSH,
  EV0=[e[0] for e in EDG],EV1=[e[1] for e in EDG],EFL=[e[2] for e in EDG],EFR=[e[3] for e in EDG],
  X1L=[(3155+100*i)&255 for i in range(8)],X1H=[(3155+100*i)>>8 for i in range(8)],
  X3L=[((44-2*i)*50-2)&255 for i in range(8)],X3H=[((44-2*i)*50-2)>>8 for i in range(8)])
paged['TRP']=TRT
# ---- captions: rows 2 and 4 of the six rows shown under each effect
CAP={TWI:(40,"SOLID, SHADED, TWISTING","EVERY SCANLINE IS A COMPLETE CRTC FRAME"),
 FLO:(FW,"ROLLING CHESSBOARD WORLD","36 ROWS OF LETTERS, CHOSEN PER SCANLINE"),
 HEL:(40,"THREE BRAIDED TUBES","NO BITMAP. NO CUSTOM FONT. ONLY LETTERS."),
 KFR:(80,"KEFRENS BARS . OUTRUNNING THE ELECTRON BEAM","ONE ROW OF TEXT, REWRITTEN 158 TIMES A FRAME, 50 CYCLES EACH"),
 BAL_:(32,"SPINNING, SQUASHING BALL","PRECALCULATED IN THE EXTRA 64K"),
 CHA:(80,"THREE-LAYER CHECKERBOARD FLIGHT . 640 PIXELS . 60 FPS","STREAMED THROUGH THE 8096 BANK SWITCH"),
 CUB:(24,"REAL SHADED 3D CUBE","EVERY POINT COMPUTED NOW"),
 CHB:(80,"SAME FLIGHT, BACKWARDS","THE GOAL MOVES. THE PRECALCULATED LOOP DOES NOT KNOW.")}
def sc(s): return [ord(c)-64 if 64<=ord(c)<96 else ord(c) for c in s]
for p,(w,a,b) in CAP.items():
    assert max(len(a),len(b))<=w,(a,b); plain[f'CP{p}']=sc(a.center(w))+[32]*w+sc(b.center(w))
syms={'d_'+k:v for k,v in list(paged.items())+list(plain.items())}
zp='''frm busy pend kbank fgb kvec kveh vvec vveh bh bl kidx khp klp ky0 seq due ready
src srh dst dsh d2 d2h cnt cnt2 tmp acc cur nc ppl pph cf lin wlim bit3 s0 s1 s2 a0 a1 b0 b1 c0 c1 m l0 l1 l2
r0 r1 r2 r3 r4 r5 r6 r7 bph bk row rowh
ac1 ac2 sp1 sp2 pg1 pg2 p1 p2 rot k2p k2h pan cdir gy ft ftb bt bsp fcnt
armc armp m8296 need cap caph part cmode cst hov rdy rbuf an1 an2 an3 step tick bar lead lage rnd st mtm'''.split()
syms.update({z:2+i for i,z in enumerate(zp)}); assert 2+len(zp)<0x90,len(zp)
# the cube runs only after the precalculation, so it reuses that code's zero page and its spent input tables
alias=dict(q1='src',q1h='srh',q2='dst',q2h='dsh',m1='tmp',m2='acc',ro='cur',xt='nc',rowx='ppl',cch='pph',pl='cf',ei='lin',sl='wlim',sr='bit3',
 px='s0',nx='s1',tx='s2',y0='a0',y1='a1',xl='b0',xh='b1',dl='c0',dh='c1',sg='m',e4l='l0',e4h='l1',rr='l2',mt='r0',vi='row',vj='rowh',grp='bph',rb='bk',tt='cnt',sg2='bsp',vp='r1',vph='r2',olp='r3',olh='r4',orp='r5',orh='r6')
syms.update({k:syms[v] for k,v in alias.items()}); syms.update(XS=0x7560,TS=0x7660,RS=0x7760,MX=0x7860,MY=0x7863,MZ=0x7866,VX=0x7870,VY=0x7878,SH=0x7880,drawing=0x7888,a3f=0x7889,lastf=0x788a,VC3=0x7890,OL=0x7960,OR=0x7A60,CBUF=CBUF); assert len(set(alias.values()))==len(alias)
VC=0x7500; VT=0x7d00; PL=0x7e00; KEF=VC-159*32-1
syms.update(KEF=KEF,VC=VC,PL0=PL,PL1=PL+112,PL2=PL+256,VT=VT,CR=0xe880,CD=0xe881,CA=0xa0,E=E,NF=NF)
def crt(r,v): return f' lda #{r}\n sta CR\n lda #{v}\n sta CD\n'
def ptr(off): h,l=ma(off); return crt(12,h)+crt(13,l)
def blank(): return ' lda #12\n sta CR\n lda bh\n sta CD\n lda #13\n sta CR\n lda bl\n sta CD\n' # 26
def sync(lab,d): return f""" .align 256
{lab}w: lda $e845
 cmp #$39
 bne {lab}w
 nop
 nop
 nop
 nop
 lda $e844
 and #15
 eor #15
 sta {lab}b+1
{lab}b: bcs *+2
 .byte $c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c5,$ea
{crt(4,5)}{delay(d,lab+'d')}"""
T1A=3555; D0=325+KD
def start(kern,vbl,w,idx=None,hi=None,lo=None,y0=0,bank=0,lolo=0,armed=False):
    """publish a part to the interrupt engine"""
    s=' jsr clear\n sei\n'
    for z,v in (('kvec',f'<{kern}'),('kveh',f'>{kern}'),('vvec',f'<{vbl}'),('vveh',f'>{vbl}'),('kbank',bank)):
        if not(armed and z in('kbank','vvec','vveh')): s+=f' lda #{v}\n sta {z}\n'
    if idx: s+=f' ldx #{idx}\n ldy #{hi}\n lda #{lo}\n jsr setk\n lda #{lolo}\n jsr setlo\n'+('' if armed else f' lda #{y0}\n jsr sety\n')
    return s+' cli\n rts\n'
def copy(name,n):
    return ' ldx #0\n'+f'cp{name}:\n'+''.join(f' lda {name}+{i},x\n sta $8000+{i},x\n' for i in range(0,n-255,256))+f' lda {name}+{n-256},x\n sta $8000+{n-256},x\n inx\n bne cp{name}\n'
def invcopy():
    return ''.join(f' lda FLR+{i},x\n eor #$80\n sta $8800+{i},x\n' for i in [*range(0,FN*FW-255,256),FN*FW-256])
def cube():
    t='\n; ================= the cube: display chain of four crtc frames, no cpu needed in between\n; A lead-in 88+2*hov lines, 8-line rows, from row 3 on 2-line rows | C cube 38 rows x 2 lines | E gap 44-2*hov | D captions\ncubirq: ldx cst\n beq cuA\n dex\n beq cuB\n dex\n bne cud1\n jmp cuC\ncud1: dex\n bne cud2\n jmp cuE\ncud2: jmp cuD\ncuA: inc frm\n{crt(4,NOEND)}{crt(6,2)}{crt(7,NOVS)}\n ldx hov\n lda X1L,x\n ldy X1H,x\n jmp cuX\ncuB:\n{crt(9,1)}\n lda #4\n sta CR\n lda hov\n clc\n adc #34\n sta CD\n lda rdy\n beq cA1\n dec rdy\n lda rbuf\n beq cA0\n{ptr(CBUF)}\n jmp cA2\ncA0:\n{ptr(0)}\n jmp cA2\ncA1: lda rdy              ; nothing new: show the buffer that is not being drawn\n lda rbuf\n beq cA3\n lda drawing\n beq cA4\ncA5:\n{ptr(0)}\n jmp cA2\ncA3: lda drawing\n beq cA5\ncA4:\n{ptr(CBUF)}\ncA2: lda #<3798\n ldy #>3798\n jmp cuX\ncuC:\n{crt(4,37)}{crt(6,38)}{ptr(0x728)}\n ldx hov\n lda X3L,x\n ldy X3H,x\n jmp cuX\ncuE: ldx hov\n lda #4\n sta CR\n txa\n eor #$ff\n clc\n adc #22                  ; 22-hov rows\n sta CD\n{crt(6,1)}\n lda #<6413\n ldy #>6413\ncuX: sta $e846\n sty $e847\n inc cst\n jmp irqx\ncuD:\n{crt(9,7)}{crt(4,15)}{crt(6,6)}{crt(7,13)}\n lda #0\n sta cst\n lda frm\n asl\n tax\n lda SN,x                 ; hover\n lsr\n lsr\n lsr\n lsr\n sta hov\n lda #<1226\n sta $e846\n lda #>1226\n sta $e847\n jsr music\n lda due\n beq cuD9\n ldx seq\n jsr isok\n bcc cuD9\n lda #0\n sta cmode\n lda #<{FC-2}\n sta $e846\n lda #>{FC-2}\n sta $e847\n{blank()}\n jsr null\ncuD9: jmp irqx\ncubein:\n{ptr(0x728)}\n lda #0\n sta cst\n sta hov\n lda #<1226\n sta $e846\n lda #>1226\n sta $e847\n lda #1\n sta cmode\n rts\n; ----------------- init: work tables go where the spent precalc input was\nicu: lda #0\n tax\n sta q1\n sta q2\n sta rdy\n sta drawing\n lda #32\ncu1: sta $8000,x\n sta $8100,x\n sta $8200,x\n sta $8300,x\n sta $8400,x\n sta $8500,x\n sta $8600,x\n inx\n bne cu1\n ldx #$27\ncu2: sta $8700,x\n dex\n bpl cu2\n lda #0                   ; quarter squares f(i)=i*i/4, 9 bit index\n sta SQL\n sta SQH\n sta tt\n sta sg\n sta y0\n sta y1\n lda #>SQL\n sta q1h\n lda #>SQH\n sta q2h\n ldy #0\ncu3: tya                  ; f(i+1)=f(i)+(i+1)/2\n clc\n adc #1\n sta tt\n lda sg\n lsr\n lda tt\n ror\n ldx tt\n bne cu4\n lda sg\n bne cu5\n lda #128\ncu4: clc\n adc y0\n sta y0\n bcc cu6\n inc y1\ncu6: iny\n bne cu7\n inc sg\n inc q1h\n inc q2h\ncu7: lda y0\n sta (q1),y\n lda y1\n sta (q2),y\n jmp cu3\ncu5: ldx #0               ; eight fill chains: sta base+23,x ... sta base+0,x, rts\ncu8: lda chb,x\n sta d2\n lda chh,x\n sta d2h\n txa\n clc\n adc #>VC\n sta q1h\n lda #0\n sta q1\n lda d2\n clc\n adc #23\n sta d2\n bcc cu9\n inc d2h\ncu9: ldy #0\ncua: lda #$9d\n sta (q1),y\n iny\n lda d2\n sta (q1),y\n iny\n lda d2h\n sta (q1),y\n iny\n lda d2\n bne cub\n dec d2h\ncub: dec d2\n cpy #72\n bne cua\n lda #$60\n sta (q1),y\n inx\n cpx #8\n bne cu8\n lda #>SQL\n sta q1h\n lda #>SQH\n sta q2h\n lda #1\n sta rbuf\n ldx #75\ncuo: lda #24\n sta OL,x\n lda #0\n sta OR,x\n dex\n bpl cuo\n lda frm\n sta lastf\n jsr cubegen\n lda #2\n sta armp\n lda #1\n sta armc\n rts\nchb: .byte 0,240,224,208,<CBUF,<CBUF+240,<CBUF+480,<CBUF+720\nchh: .byte $80,$80,$81,$82,>$8000+CBUF,>$8000+CBUF+240,>$8000+CBUF+480,>$8000+CBUF+720\n; ----------------- |m1|*m2 , m1 signed, m2 unsigned -> A = hi, mt = lo\numul: lda m1\n bpl um1\n eor #$ff\n clc\n adc #1\num1: sta q1\n sta q2\n ldy m2\n sec\n sbc m2\n bcs um2\n eor #$ff\n adc #1\num2: tax\n sec\n lda (q1),y\n sbc SQL,x\n sta mt\n lda (q2),y\n sbc SQH,x\n rts\n; signed m1 * signed m2 / 128\nsmul: lda m1\n eor m2\n sta sg2\n lda m2\n bpl sm1\n eor #$ff\n clc\n adc #1\n sta m2\nsm1: jsr umul\n asl mt\n rol\n ldy mt\n cpy #128\n adc #0\n bit sg2\n bpl sm2\n eor #$ff\n clc\n adc #1\nsm2: rts\n; ----------------- one frame, from angles to pixels\ncubefr: lda due\n bne cfr9\n lda rdy\n bne cubefr\n lda frm                  ; turn by the time that really passed\n sec\n sbc lastf\n tax\n clc\n adc lastf\n sta lastf\n cpx #8\n bcc cfa\n ldx #2\ncfa: inc an1\n inc a3f\n lda a3f\n and #3\n beq cfb\n dec an2\n lsr\n bcc cfb\n inc an3\ncfb: dex\n bne cfa\ncubegen: lda rbuf\n eor #1\n sta rbuf\n lda #1\n sta drawing\n jsr xform\n jsr faces\n jsr scan\n jsr paint\n sei\n lda #1\n sta rdy\n lda #0\n sta drawing\n cli\ncfr9: rts\n; rotation matrix: three columns, from sums of sines (no products needed for two axes)\nxform: lda #<VC3\n sta vp\n lda #>VC3\n sta vph\n lda an1\n clc\n adc an2\n tax                      ; a+b\n lda an2\n sec\n sbc an1\n tay                      ; b-a\n lda SN+64,y\n sec\n sbc SN+64,x\n sta MX+1\n lda SN,x\n sec\n sbc SN,y\n sta MZ+1\n lda an1\n sec\n sbc an2\n tay                      ; a-b\n lda SN,x\n sec\n sbc SN,y\n sta MX+2\n lda SN+64,y\n sec\n sbc SN+192,x\n sta MZ+2\n ldx an2\n lda SN+64,x\n sec\n sbc SN+192,x\n sta MX\n lda SN+128,x\n sec\n sbc SN,x\n sta MZ\n ldx an1\n lda SN+64,x\n sec\n sbc SN+192,x\n sta MY+1\n lda SN+128,x\n sec\n sbc SN,x\n sta MY+2\n lda #0\n sta MY\n ldx an3                  ; third axis: spin around the view direction\n lda SN+64,x\n sec\n sbc SN+192,x\n sta tx\n lda SN,x\n sec\n sbc SN+128,x\n sta nx\n ldx #2\nxf1: stx vi\n lda MX,x\n sta px\n lda MY,x\n sta y0\n lda px\n sta m1\n lda tx\n sta m2\n jsr smul\n sta y1\n lda y0\n sta m1\n lda nx\n sta m2\n jsr smul\n sta tt\n lda y1\n sec\n sbc tt\n ldx vi\n sta MX,x\n lda px\n sta m1\n lda nx\n sta m2\n jsr smul\n sta y1\n lda y0\n sta m1\n lda tx\n sta m2\n jsr smul\n clc\n adc y1\n ldx vi\n sta MY,x\n dex\n bpl xf1\n; eight corners = half of +-A +-B +-C, then perspective\n ldx #6\nvm1: lda #3               ; the opposite corner is the negative\n sta vi\nvm2: jsr corner\n ldy vi\n sta (vp),y\n eor #$ff\n clc\n adc #1\n pha\n tya\n eor #7\n tay\n pla\n sta (vp),y\n dec vi\n bpl vm2\n lda vp\n clc\n adc #8\n sta vp\n dex\n dex\n dex\n bpl vm1\n lda #7\n sta vi\nvt1: ldx vi\n lda VC3,x                ; z picks the perspective scale\n clc\n adc #128\n lsr\n tax\n lda KTT,x\n sta px\n lda KYT,x\n sta m2\n ldx vi\n lda VC3+8,x\n sta m1\n jsr umul\n asl mt\n adc #0\n bit m1\n bmi vt2\n clc\n adc #76\n bcc vt3\nvt2: eor #$ff\n sec\n adc #76\nvt3: ldy vi\n sta VY,y\n ldx vi\n lda VC3+16,x\n sta m1\n lda px\n sta m2\n jsr umul\n asl mt\n rol\n asl mt\n adc #0\n bit m1\n bmi vt4\n clc\n adc #96\n bcc vt5\nvt4: eor #$ff\n sec\n adc #96\nvt5: ldy vi\n sta VX,y\n dec vi\n bpl vt1\n rts\ncorner: lda vi            ; x = 0/3/6 for the x/y/z row; excess-128 arithmetic\n lsr\n sta y1\n lda MX,x\n bcs co1\n eor #$ff\n adc #1\nco1: clc\n adc #128\n sta y0\n lsr y1\n lda MX+1,x\n bcs co2\n eor #$ff\n adc #1\nco2: clc\n adc #128\n ldy #0\n clc\n adc y0\n bcc co3\n iny\nco3: sta y0\n lsr y1\n lda MX+2,x\n bcs co4\n eor #$ff\n adc #1\nco4: clc\n adc #128\n clc\n adc y0\n bcc co5\n iny\nco5: sty y1\n lsr y1\n ror\n clc\n adc #64\n rts\n; which faces look at us, and how much light do they get\nfaces: ldx #2\nfa1: txa\n asl\n tay\n lda #0\n sta SH,y\n sta SH+1,y\n lda MZ,x\n bmi fa3\n cmp #21                  ; perspective: must lean towards the eye\n bcc fa9\n jsr light\n jmp fa5\nfa3: cmp #$ec\n bcs fa9\n iny\n jsr light\n eor #$ff\n clc\n adc #1\nfa5: cmp #0\n bpl fa6\n lda #0\nfa6: lsr\n lsr\n lsr\n stx tt\n tax\n lda LVT,x\n ldx tt\n sta SH,y\nfa9: dex\n bpl fa1\n rts\nlight: lda MX,x           ; (x+y)/2 + 5z/8\n cmp #128\n ror\n sta tt\n lda MY,x\n cmp #128\n ror\n clc\n adc tt\n sta tt\n lda MZ,x\n cmp #128\n ror\n pha\n clc\n adc tt\n sta tt\n pla\n cmp #128\n ror\n cmp #128\n ror\n clc\n adc tt\n rts\n; walk all visible edges, note where they cross each row\nscan: lda #$ff\n ldx #37\nsn1: sta XS,x\n sta XS+38,x\n sta XS+76,x\n sta XS+114,x\n dex\n bpl sn1\n lda #11\n sta ei\nsn2: ldx ei\n ldy EFL,x\n lda SH,y\n sta sl\n ldy EFR,x\n lda SH,y\n sta sr\n cmp sl\n bne sn3                  ; hidden, or same shade on both sides\nsn9: dec ei\n bpl sn2\n rts\nsn3: ldy EV0,x\n lda EV1,x\n tax\n lda VY,x\n cmp VY,y\n bcs sn4\n stx tt                   ; always walk downwards\n tya\n tax\n ldy tt\n lda sl\n pha\n lda sr\n sta sl\n pla\n sta sr\nsn4: lda VY,y\n sta y0\n clc\n adc #1\n lsr\n lsr\n sta ro\n lda VY,x\n sec\n sbc y0\n sta y1                   ; dy\n lda VY,x\n clc\n adc #1\n lsr\n lsr\n sta rr\n cmp ro\n beq sn9\n lda VX,y\n sta xh\n lda VX,x\n ldx #0\n sec\n sbc xh\n bcs sn5\n eor #$ff\n adc #1\n dex\nsn5: stx sg\n sta dh                   ; |dx|\n lda ro\n asl\n asl\n adc #2\n sec\n sbc y0\n sta e4l                  ; quarter rows down to the first row centre\n lda dh                   ; slope = dx * 1024/dy , 8.8\n sta q1\n sta q2\n ldx y1\n ldy RCL,x\n sty m2\n lda RCH,x\n pha\n lda dh\n jsr um1\n sta dl\n pla\n sta m2\n lda dh\n jsr um1\n tay\n lda mt\n clc\n adc dl\n sta dl\n bcc sn6\n iny\nsn6: sty dh\n lda #128\n sta xl\n ldx e4l\n beq sn8\n lda dh\n lsr\n sta e4h\n lda dl\n ror\n lsr e4h\n ror\n sta e4l\nsn7: bit sg\n bmi sna\n lda xl\n clc\n adc e4l\n sta xl\n lda xh\n adc e4h\n sta xh\n jmp snb\nsna: lda xl\n sec\n sbc e4l\n sta xl\n lda xh\n sbc e4h\n sta xh\nsnb: dex\n bne sn7\nsn8: bit sg\n bpl snc\n lda #0\n sec\n sbc dl\n sta dl\n lda #0\n sbc dh\n sta dh\nsnc: ldx sr\n lda CST,x\n sta snr+1\n sta sir+1\n lda sl\n asl\n adc sl\n asl\n adc sr\n tax\n lda PBT,x\n sta snt+1\n sta sit+1\n ldx #<XS\n lda sl\n beq snd\n ldx #<XS+114\n lda sr\n bne inner\nsnd: stx snp+1\n stx snq+1\n stx sns+1\n ldy ro\n ldx xh\nsne: txa\nsnp: sta XS,y\nsnt: lda #0\nsnq: sta TS,y\nsnr: lda #0\nsns: sta RS,y\n lda xl\n clc\n adc dl\n sta xl\n txa\n adc dh\n tax\n iny\n cpy rr\n bne sne\n jmp sn9\ninner: ldy ro             ; edges between two lit faces: up to two per row, keep them sorted\nsni: lda XS+38,y\n cmp #$ff\n beq snj\n cmp xh\n bcc snk\n sta XS+76,y\n lda TS+38,y\n sta TS+76,y\n lda RS+38,y\n sta RS+76,y\nsnj: lda xh\n sta XS+38,y\nsit: lda #0\n sta TS+38,y\nsir: lda #0\n sta RS+38,y\n jmp snl\nsnk: lda xh\n sta XS+76,y\n lda sit+1\n sta TS+76,y\n lda sir+1\n sta RS+76,y\nsnl: lda xl\n clc\n adc dl\n sta xl\n lda xh\n adc dh\n sta xh\n iny\n cpy rr\n bne sni\n jmp sn9\n; paint 38 rows of 24 characters\npaint: ldx #0\n lda rbuf\n beq pab\n ldx #38\npab:\n txa\n clc\n adc #<OL\n sta po0+1\n sta po2+1\n sta po4+1\n txa\n clc\n adc #<OR\n sta po1+1\n sta po3+1\n lda po0+1\n sta olp\n lda po1+1\n sta orp\n lda #>OL\n sta olh\n lda #>OR\n sta orh\n lda rbuf\n asl\n asl\n sta grp\n lda #0\n sta ro\npa0: ldx grp              ; next group of ten rows shares one fill chain\n txa\n clc\n adc #>VC\n sta pj0+2\n sta pj1+2\n sta pj2+2\n sta pj3+2\n sta pj4+2\n sta pj5+2\n lda chb,x\n sta ps0+1\n sta ps1+1\n sta ps2+1\n sta ps3+1\n lda chh,x\n sta ps0+2\n sta ps1+2\n sta ps2+2\n sta ps3+2\n lda #0\npa1: sta rowx             ; carry clear here\n ldy ro\n lda XS,y\n cmp #$ff\n bne pz0\npo0: ldx OL,y             ; empty row: wipe what was there, if anything\n cpx #24\n beq pa3\npo1: lda OR,y\n stx sg\n sec\n sbc sg\n pha\n txa\n clc\n adc rowx\n tax\n lda #24\npo4: sta OL,y\n lda #0\n sta (orp),y\n pla\n tay\n lda ENT,y\n sta pj5+1\n lda #$20\npj5: jsr VC\npa3: jmp pa4\npz0: sta tt\n lsr\n lsr\n lsr\n sta sg\n clc\n adc rowx\n sta xt\npo2: ldx OL,y\n lda sg\n sta (olp),y\n stx sg\n sec\n sbc sg                   ; silhouette moved in: wipe only the gap\n beq pf0\n bcc pf0\n pha\n txa\n clc\n adc rowx\n tax\n pla\n tay\n lda ENT,y\n sta pj0+1\n lda #$20\npj0: jsr VC\n ldy ro\npf0: ldx xt\n lda RS+0,y\n sta cch\n lda tt\n and #7\n ora TS+0,y\n tay\n lda TRP,y\nps0: sta $8000,x\n inx\n ldy ro\n lda XS+38,y\n cmp #$ff\n beq pn1\n sta tt\n lsr\n lsr\n lsr\n clc\n adc rowx\n sta xt\n stx sg\n sec\n sbc sg\n beq pf1\n bcc pf1\n tay\n lda ENT,y\n sta pj1+1\n lda cch\npj1: jsr VC\n ldy ro\npf1: ldx xt\n lda RS+38,y\n sta cch\n lda tt\n and #7\n ora TS+38,y\n tay\n lda TRP,y\nps1: sta $8000,x\n inx\npn1:\n ldy ro\n lda XS+76,y\n cmp #$ff\n beq pn2\n sta tt\n lsr\n lsr\n lsr\n clc\n adc rowx\n sta xt\n stx sg\n sec\n sbc sg\n beq pf2\n bcc pf2\n tay\n lda ENT,y\n sta pj2+1\n lda cch\npj2: jsr VC\n ldy ro\npf2: ldx xt\n lda RS+76,y\n sta cch\n lda tt\n and #7\n ora TS+76,y\n tay\n lda TRP,y\nps2: sta $8000,x\n inx\npn2:\n ldy ro\n lda XS+114,y\n cmp #$ff\n beq pn3\n sta tt\n lsr\n lsr\n lsr\n clc\n adc rowx\n sta xt\n stx sg\n sec\n sbc sg\n beq pf3\n bcc pf3\n tay\n lda ENT,y\n sta pj3+1\n lda cch\npj3: jsr VC\n ldy ro\npf3: ldx xt\n lda RS+114,y\n sta cch\n lda tt\n and #7\n ora TS+114,y\n tay\n lda TRP,y\nps3: sta $8000,x\n inx\npn3:\n ldy ro\n txa\n sec\n sbc rowx\n sta sg\npo3: lda OR,y             ; old right end beyond the new one?\n pha\n lda sg\n sta (orp),y\n pla\n sec\n sbc sg\n beq pa4\n bcc pa4\n tay\n lda ENT,y\n sta pj4+1\n lda #$20\npj4: jsr VC\npa4: inc ro\n lda ro\n cmp #38\n beq pa9\n lda rowx\n clc\n adc #24\n cmp #240\n bcs pa5\n jmp pa1\npa5: inc grp\n jmp pa0\npa9: rts\nENT: .byte 72,69,66,63,60,57,54,51,48,45,42,39,36,33,30,27,24,21,18,15,12,9,6,3,0\n'
    return re.sub(r'\{((?:crt|ptr|blank)\([^{}]*\)|FC-2)\}',lambda m:str(eval(m[1])),t)
def capt():
    g=[CAP[p][0] for p in range(8)]; b=lambda n,v: f'{n}: .byte '+','.join(map(str,v))+'\n'
    reg=lambda w: 0x728 if w==24 else 0x800-6*w
    d=[0x8000+reg(w)+2*w for w in g]
    assert all(ma(reg(w))[0]==0x13 for w in g)
    return (b('gbl',[ma(reg(w))[1] for w in g])+b('gr1',[w//2 for w in g])+b('gr2',[41-(80-w)//4 for w in g])
      +b('gdl',[x&255 for x in d])+b('gdh',[x>>8 for x in d])+b('gn',[3*w for w in g])
      +b('capl',[f'<CP{p}' for p in range(8)])+b('capm',[f'>CP{p}' for p in range(8)]))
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
 lda #$ac
 sta rnd
 lda #12
 sta $e84c
 lda #$3c
 sta $e813
 lda #$7f
 sta $e84e
 lda #$50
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
 lda #$a5                ; an 8296 has separate ram at $8800, an 8096 mirrors the screen or has nothing there
 sta $8800
 ldx $8000
 eor $8800
 bne no96
 cpx #32
 bne no96
 inc m8296
 ldx #{FN-1}             ; its inverted chessboard rows are real rows on that page
fl96: lda FLT+64,x
 eor #$14
 sta FLT+64,x
 dex
 bpl fl96
no96: lda #32
 sta $8000
 sta $8800
{crt(0,49)}{crt(3,15)}{crt(4,41)}{crt(5,0)}{crt(9,7)}{crt(6,25)}{crt(7,33)}{ptr(0)}
 lda #<irqrom
 sta $90
 lda #>irqrom
 sta $91
 ldx #$e0
 jsr setvec
 ldx #$ec
 jsr setvec
 lda #0
 sta $fff0
 lda #$13
 sta bh
 lda #$88
 sta bl
 jsr null
 sei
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
edge: lda #<{T1A}
 sta $e844
 lda #>{T1A}
 sta $e845
 lda #<{FC-2}
 sta $e846
 lda #>{FC-2}
 sta $e847
 lda #$c0
 sta $e84e
 lda #1
 sta due
 jsr sched
 jsr precalc             ; runs in whatever time the effects leave over
 jsr genkef
 inc ready
fg: jsr sched
 lda cmode
 beq fg
 jsr cubefr
 jmp fg
setvec: stx $fff0
 lda #<irqram
 sta $fffe
 lda #>irqram
 sta $ffff
 rts
; ================= the engine: one irq per frame, on line 1 of the lead-in frame
irqram: pha
 txa
 pha
 tya
 pha
irqrom: bit $e844
 lda cmode
 beq irqn
 jmp cubirq
irqn:
{crt(4,NOEND)}{crt(6,2)}{crt(7,NOVS)}
 inc frm
 lda busy
 beq irq1
ovr: inc pend
 jmp irqx
irq1: inc busy
go: lda kbank
 sta $fff0
 jsr kgo
{crt(9,7)}{crt(4,15)}{crt(6,6)}{crt(7,13)}
 cli
 jsr vgo
 jsr music
{delay(SLACK,'slk')}
 jsr handoff
 sei
 lda pend
 beq idone
 lda #0
 sta pend
 jmp go
idone: sta busy
 lda fgb
 sta $fff0
irqx: pla
 tay
 pla
 tax
 pla
 rti
; heavy parts leave the foreground no time at all, so the irq itself unhooks and reveals them
handoff: lda armc
 beq ho1
 dec armc
 bne ho1
 lda armp
 beq hob
 lsr
 bcs ho0
 jmp cubein
hob: jmp blstart
ho0: jmp chstart
ho1: lda due
 beq ho2
 ldx seq
 jsr isok
 bcc ho2
 jmp null
ho2: rts
isok: lda SEQT,x           ; carry = data for sequence entry x is there
 tay
 lda needt,y
 sta need
 lda ready
 cmp need
 rts
needt: .byte 0,0,0,2,1,2,2,2
kgo: jmp (kvec)
vgo: jmp (vvec)
setk: cpx #0             ; 0 = leave the index page to the vblank code
 beq stk1
 stx idxp+2
 stx fi1+2
stk1: sty khi+2
 sty fh1+2
 sta klo+2
 sta fl1+2
 rts
setlo: sta klo+1
 sta fl1+1
 rts
sety: sta fy1+1
 sta fy2+1
 clc
 adc #E
 sta kend+1
 rts
; ================= part switching (foreground)
sched: lda due
 bne sc0
 rts
sc0: ldx seq
 jsr isok
 bcs sc9
 rts                 ; bank data not there yet: keep the current effect
sc9: lda cmode             ; the cube's own irq chain has to let go first
 bne sc9
sc1: lda #0
 sta due
 lda SEQT,x
 pha
 inx
 cpx #{len(SEQ)}
 bcc sc2
 ldx #{1 if ONLY>=0 else 0}
sc2: stx seq
 jsr null                 ; black, in the old part's own geometry
 jsr wfrm
 jsr wfrm
 lda #32
 ldx #0
sc3: sta $8000,x             ; (the caption window wraps to here while the width changes)
 sta $8100,x
 sta $8600,x
 sta $8700,x
 inx
 bne sc3
 pla
 sta part
 tax
 ldy #0
 lda gbl,x                ; now the new part's geometry; its row 0 is blank
sc4: sta NUL,y
 iny
 bne sc4
 jsr clear
 sei
 lda gbl,x
 sta bl
 lda #1
 sta CR
 lda gr1,x
 sta CD
 lda #2
 sta CR
 lda gr2,x
 sta CD
 cli
 jsr wfrm                 ; the picture may roll once when the width changes: keep it black
 jsr wfrm
 lda capl,x
 sta cap
 lda capm,x
 sta caph
 lda gdl,x
 sta d2
 lda gdh,x
 sta d2h
 lda gn,x
 sta cnt2
 ldy #0
sc5: lda (cap),y
 sta (d2),y
 iny
 cpy cnt2
 bne sc5
 lda inlo,x
 sta d2
 lda inhi,x
 sta d2h
 jmp (d2)
scx: rts
"""+capt()+f"""inlo: .byte <itw,<ifl,<ihx,<ikf,<ibl,<ica,<icb,<icu
inhi: .byte >itw,>ifl,>ihx,>ikf,>ibl,>ica,>icb,>icu
; never close the irq gate when the frame irq is less than ~700 cycles away:
; mode registers written late would break the crtc frame chain
clear: lda $e845
 cmp #3
 bcc clear
 rts
clear2: pha
 jsr clear
 pla
 rts
wfrm: lda frm
wf1: cmp frm
 beq wf1
 rts
null:
{start('kptr','rtsv',40,'>VT','>NUH','>NUL')}
rtsv: rts
; ================= per-line phase code generator: lda s1+o1,x / adc s2+o2,y / adc rot / sta VT+i
genvc: lda pg1
 sta vctpl+2
 lda pg2
 sta vctpl+5
 lda #0
 sta d2
 sta ac1
 sta ac2
 sta cnt2
 lda #>VC
 sta d2h
gv1: ldy #10
gv2: lda vctpl,y
 sta (d2),y
 dey
 bpl gv2
 ldy #1
 lda ac1
 sta (d2),y
 clc
 adc sp1
 sta ac1
 ldy #4
 lda ac2
 sta (d2),y
 clc
 adc sp2
 sta ac2
 ldy #9
 lda cnt2
 sta (d2),y
 lda #11
 jsr dadv
 inc cnt2
 lda cnt2
 cmp #E
 bne gv1
gvr: ldy #0
 lda #$60
 sta (d2),y
 rts
vctpl: lda SN,x
 adc SN,y
 adc rot
 sta VT
dadv: clc
 adc d2
 sta d2
 bcc dd1
 inc d2h
dd1: rts
; ----------------- twister
itw:
{copy('TWR',NP*40)}
 lda #>SN
 sta pg1
 sta pg2
 lda #1
 sta sp1
 lda #255
 sta sp2
 jsr genvc
 jsr twv
{start('kptr','twv',40,'>VT','>TWH','>TWL')}
twv: inc rot
 inc p1
 lda frm
 lsr
 bcc tv0
 inc p1
tv0: dec p2
 dec p2
 dec p2
vcgo: ldx p1
 ldy p2
 clc
 jmp VC
; ----------------- braid
ihx:
{copy('HXR',NP*40)}
 lda #>SN
 sta pg1
 lda #>SNL
 sta pg2
 lda #1
 sta sp1
 sta sp2
 jsr genvc
 jsr hxv
{start('kptr','hxv',40,'>VT','>TWH','>TWL')}
hxv: inc rot
 inc rot
 inc p1
 lda frm
 and #1
 beq hx1
 dec p2
hx1: jmp vcgo
; ----------------- kefrens
ikf: lda #>SNK
 sta pg1
 lda #>SNL
 sta pg2
 lda #1
 sta sp1
 lda #87
 sta sp2
 lda #0
 sta rot
 jsr genvc
 jsr kfv
{start('kkf','kfv',80)}
genkef: lda #<KEF         ; in the background, over the spent precalc code
 sta dst
 lda #>KEF
 sta dsh
 lda #0
 sta cnt
kg1: jsr sched
 ldy #31
kg2: lda ktpl,y
 sta (dst),y
 dey
 bpl kg2
 ldy #1
 lda cnt
 sta (dst),y
 lda dst
 clc
 adc #32
 sta dst
 bcc kg3
 inc dsh
kg3: inc cnt
 lda cnt
 cmp #E-1
 bne kg1
 ldy #0
 lda #$60
 sta (dst),y
 lda #>K2
 sta k2h
 rts
ktpl: ldy VT              ; exactly 50 cycles = exactly one scanline
 ldx KCOL,y
 lda K4,y
 sta $8000,x
 sta $8004,x
 lda K0,y
 sta $8001,x
 lda #$66
 sta $8002,x
 lda (k2p),y
 sta $8003,x
 nop
kfv: lda #32
 ldx #79
kv1: sta $8000,x
 dex
 bpl kv1
 inc p1
 inc p1
 dec p2
 lda frm
 and #3
 bne kv2
 dec p2
kv2: jmp vcgo
; ----------------- rolling chessboard, floor and ceiling
ifl:
{copy('FLR',FN*FW)}
 lda m8296
 beq if2
 ldx #0
if1:
{invcopy()} inx
 bne if1
if2:
 lda #0
 sta d2
 sta cnt2
 lda #>VC
 sta d2h
gf1: ldy #22
gf2: lda ftpl,y
 sta (d2),y
 dey
 bpl gf2
 ldy #4
 lda cnt2                ; distance from the horizon
 sta (d2),y
 tax
 ldy #1
 lda FOD,x
 sta (d2),y
 iny
 lda #>WV0
 cpx #20
 bcc gf3
 lda #>WV1
 cpx #45
 bcc gf3
 lda #>WV2
gf3: sta (d2),y
 ldy #17
 txa
 clc
 adc #80
 sta (d2),y              ; floor line
 ldy #20
 lda #79
 sec
 sbc cnt2
 sta (d2),y              ; ceiling line
 lda #23
 jsr dadv
 inc cnt2
 lda cnt2
 cmp #80
 bne gf1
 jsr gvr
 jsr flv
{start('kptr','flv',FW,'>VT','>FLT','>FLT',lolo=128)}
ftpl: lda WV0,y           ; 4  terrain wave
 adc #0                   ; 2  + screen distance
 tax                      ; 2
 lda FZK,x                ; 4  depth
 adc ft                   ; 3  + travel
 and #$40                 ; 2  chessboard parity -> inverted scanline
 ora FZK+128,x            ; 4  cell width row
 sta VT                   ; 4
 sta VT                   ; 4
 clc
flv: lda ft
 clc
 adc #5
 sta ft
 inc ftb
 inc ftb
 ldy ftb
 clc
 jmp VC
; ----------------- ball
ibl: lda #48              ; four squash maps, ball centred on line 128 of its page
 ldx #0
ib1: sta VC,x
 sta VC+256,x
 sta VC+512,x
 sta VC+768,x
 inx
 bne ib1
 lda #<BMPD
 sta row
 lda #>BMPD
 sta rowh
 lda #>VC
 sta d2h
 lda #0
 sta d2
 sta cnt2
ib2: ldx cnt2
 lda BMHD,x
 asl
 sta nib+1
 lda #128
 sec
 sbc BMHD,x
 sta d2
 ldy #0
ib3: lda (row),y
 sta (d2),y
 iny
nib: cpy #0
 bne ib3
 tya
 clc
 adc row
 sta row
 bcc ib4
 inc rowh
ib4: inc d2h
 inc cnt2
 lda cnt2
 cmp #4
 bne ib2
 lda #0
 sta bt
 ldx #<blv
 ldy #>blv
 lda #0
 jmp arm
blstart:
{start('kptr','blv',32,'0','>BLT','>BLT',lolo=128,armed=True)}
arm: jsr clear2
 sei                  ; run the new vblank code behind a black screen first
 sta armp
 lda #4
 sta armc
 stx vvec
 sty vveh
 cli
 rts
blv: inc bt
 lda bt
 and #63
 tax
 lda BYD,x
 jsr sety
 lda BPD,x
 clc
 adc #>VC
 sta idxp+2
 sta fi1+2
 lda bt
 lsr
 lsr
 and #15                  ; spin phase 0..15; the upper 8 are the lower 8 with parity swapped
 tay
 lsr
 lsr
 lsr
 sta mtm
 lda bt
 and #1
 tax
 txa
 eor mtm
 tax
 tya
 and #7
 tay
 lda bbank,y
 sta $fff0
 lda bpage,y
 clc
 adc padd,x
 sta bs0+2
 sta bs1+2
 sta bs2+2
 sta bs3+2
 adc #1
 sta bs4+2
 sta bs5+2
 sta bs6+2
 sta bs7+2
 adc #1
 sta bs8+2
 sta bs9+2
 sta bs10+2
 sta bs11+2
 lda bt
 and #1
 tax
 lda dsth,x
 sta bd0+2
 sta bd1+2
 sta bd2+2
 sta bd3+2
 adc #1
 sta bd4+2
 sta bd5+2
 sta bd6+2
 sta bd7+2
 adc #1
 sta bd8+2
 sta bd9+2
 sta bd10+2
 sta bd11+2
 ldx #63
bv2:
"""+''.join(f'bs{i}: lda $9000+{i%4*64},x\nbd{i}: sta $8000+{i%4*64},x\n' for i in range(12))+f"""
 dex
 bpl bv2
 rts
dsth: .byte $80,$83
padd: .byte 0,3
bbank: .byte $e0,$e0,$e0,$e0,$ec,$ec,$ec,$ec
bpage: .byte $90,$96,$9c,$a2,$90,$96,$9c,$a2
; ----------------- chessboard flight. pan = bank copy offset (in 4-char steps)
ica: lda #0
 sta cdir
 sta fcnt
 lda #28
 bne ic1
icb: lda #1
 sta cdir
 lda #NF-1
 sta fcnt
 lda #0
ic1: sta pan
 ldx #<chv
 ldy #>chv
 lda #1
 jmp arm
chstart:
{start('kptr','chv',80,'0','>CHT','>CHT',lolo=128,armed=True)}
chv: ldx fcnt
 lda cbank,x
 sta $fff0
 sta kbank
 lda cpage0,x
 sta idxp+2
 sta fi1+2
"""+''.join(f' lda cpage{r//2+1},x\n sta cc{r}+2\n'+f' sta cc{r+1}+2\n' for r in range(0,8,2))+f"""
 inc gy
 ldy gy
 lda YGT,y
 jsr sety
 lda pan
 clc
 adc #79
 tay
 ldx #79
cc:
"""+''.join(f'cc{r}: lda $9000+{r%2*112},y\n sta $8000+{r*80},x\n' for r in range(8))+f"""
 dey
 dex
 bmi ccx
 jmp cc
ccx: lda cdir
 bne ccb
 inc fcnt
 lda fcnt
 cmp #NF
 bcc ccr
 lda #0
 sta fcnt
 lda pan                  ; goal moved {GP}px inside the loop: slide the window to match
 sec
 sbc #{GP//8}
 bcs ccp
 lda #0
ccp: sta pan
ccr: rts
ccb: dec fcnt
 bpl ccr
 lda #NF-1
 sta fcnt
 lda pan
 clc
 adc #{GP//8}
 cmp #33
 bcc ccp
 lda #32
 bne ccp
"""
L=list(range(0x90,0xe8))+list(range(0xf0,0x100)); L=L[24:]   # ball owns the first 24 pages of each bank
src+=' cbank: .byte '.lstrip()+','.join('$e0' if f<16 else '$ec' for f in range(NF))+'\n'
for q in range(5): src+=f'cpage{q}: .byte '+','.join(str(L[(f%16)*5+q]) for f in range(NF))+'\n'
src+=f"""
"""+cube()+f"""
; ================= music: one square wave pretending to be a band
music: ldx tick
 bne mu1
 lda bar
 asl
 asl
 asl
 asl
 ora step
 tay
 lda MELT,y
 cmp #255
 beq mu1
 sta lead
 lda #0
 sta lage
mu1: inc lage
 ldy step
 lda DRT,y
 beq mutone
 cpx #2
 bcs mutone
 cmp #2
 beq musn
 lda kick,x
 sta $e848
 lda #$0f
 sta $e84a
 jmp muadv
musn: lda rnd
 asl
 bcc mr1
 eor #$1d
mr1: sta rnd
 sta $e84a
 and #31
 sta $e848
 jmp muadv
mutone: txa
 lsr
 bcc muarp
 lda lage
 cmp #40
 bcs muarp
 ldy lead
 lda NOTET,y
 sta $e848
 lda #$0f
 ldy lage
 cpy #12
 bcc ml1
 lda #$07
 cpy #24
 bcc ml1
 lda #$03
ml1: sta $e84a
 jmp muadv
muarp: inc st
 lda bar
 asl
 asl
 sta mtm
 lda st
 and #3
 ora mtm
 tay
 lda ARPT,y
 tay
 lda NOTET,y
 sta $e848
 lda #$0f
 sta $e84a
muadv: inx
 cpx #7
 bcc mu8
 ldx #0
 ldy step
 iny
 cpy #16
 bcc mu7
 ldy bar
 iny
 tya
 and #3
 sta bar
 and #1
 bne mu6
 inc due                  ; every second bar: next effect
mu6: ldy #0
mu7: sty step
mu8: stx tick
 rts
kick: .byte 150,250
; ================= cycle-exact kernels
kptr: jmp k1w
{sync('k1',D0)}
fy1: ldy #0
fi1: ldx VT,y             ; lead-in frame, line -2: address of effect line 0
 lda #12
 sta CR
fh1: lda TWH,x
 sta CD
 lda #13
 sta CR
fl1: lda TWL,x
 sta CD                  ; 34
{delay(56,'kz')}
{crt(9,0)}{crt(4,0)}     ; effect line 0, both counters 0: from now on a crtc frame is ONE scanline
{delay(30,'ky')}
fy2: ldy #0              ; line 1 repeats line 0
 iny
 iny
kl:
idxp: ldx VT,y
 lda #12
 sta CR
khi: lda TWH,x
 sta CD
 lda #13
 sta CR
klo: lda TWL,x
 sta CD
 nop
 nop
 nop
 nop
 bit $00
 iny
kend: cpy #E
 bne kl                  ; = 50
 nop
{delay(8,'kq')}
{blank()}
{delay(18,'kx')}
 rts
kle:
kkf: jmp k2w
{sync('k2',D0+2)}
{ptr(0)}
 lda #>k2r
 pha
 lda #<k2r
 pha
{delay(54,'kw')}
{crt(9,1)}{crt(4,0)}     ; effect line 0: two-line frames so that the 50% dither alternates
{delay(35,'kv')}
 jmp KEF+32              ; 158 lines of 50 cycles, returns to k2r+1
k2r: nop
 nop
{blank()}
{delay(14,'ku')}
 rts
"""
once=f"""
; ================= background: fill the 64k
precalc: lda #<BALD
 sta src
 lda #>BALD
 sta srh
 lda #0
 sta bph
pb1: lda #0
 sta bk
 ldx bph
 lda bbank,x
 sta fgb
 sta $fff0
 lda bpage,x
 sta pba+2
 clc
 adc #3
 sta pbb+2
 lda #0
 sta pba+1
 sta pbb+1
 lda #<BDKD
 sta row
 lda #>BDKD
 sta rowh
pb2: jsr sched
 lda #32
 sta wlim
 lda #<PL0
 jsr dedge
 lda src                 ; silhouette list
 pha
 lda srh
 pha
 lda row
 sta src
 lda rowh
 sta srh
 lda #<PL1
 jsr dedge
 lda src
 sta row
 lda srh
 sta rowh
 pla
 sta srh
 pla
 sta src
 ldx #31
pb3: lda PL0,x
 ora #$aa
 and PL1,x
 tay
 lda MAPT,y
pba: sta $9000,x
 lda PL0,x
 eor #$ff
 ora #$aa
 and PL1,x
 tay
 lda MAPT,y
pbb: sta $9000,x
 dex
 bpl pb3
 lda pba+1
 clc
 adc #32
 sta pba+1
 sta pbb+1
 bcc pb4
 inc pba+2
 inc pbb+2
pb4: inc bk
 lda bk
 cmp #{NK}
 bne pb2
 inc bph
 lda bph
 cmp #8
 beq pc0
 jmp pb1
pc0: inc ready
 lda #<CHKD
 sta src
 lda #>CHKD
 sta srh
 lda #0
 sta cf
pc1: ldx cf
 lda cbank,x
 sta fgb
 sta $fff0
 lda cpage0,x
 sta sth+2
 sta stg+2
 sta sti+2
"""+''.join(f' lda cpage{r//2+1},x\n sta pp{r}+2\n sta pp{r+1}+2\n' for r in range(0,8,2))+f"""
 lda #112
 sta wlim
 lda #<PL0
 jsr dedge
 lda #<PL1
 jsr dedge
 lda #<PL2
 ldy #>PL2
 jsr dedg2
 lda #1
 jsr dline
 lda #2
 jsr dline
 lda #4
 jsr dline
 ldy #2
pc2: lda (src),y
 sta s0,y
 dey
 bpl pc2
 lda #3
 jsr sadv
 ldx #111
 jsr pcalc
pc4: lda PL0,x
 cmp l0
 bne pc5
 lda PL1,x
 cmp l1
 bne pc5
 lda PL2,x
 cmp l2
 beq pc6
pc5: jsr pcalc
pc6:
"""+''.join(f' lda r{r}\npp{r}: sta $9000+{r%2*112},x\n' for r in range(8))+f"""
 dex
 bpl pc4
 inc cf
 lda cf
 cmp #NF
 beq pcx
 jmp pc1
pcx: lda #0
 sta fgb
 sta $fff0
 rts
pcalc: lda due
 beq pk1
 txa
 pha
 jsr sched
 pla
 tax
pk1: lda PL0,x
 sta l0
 sta a0
 eor #$ff
 sta a1
 lda PL1,x
 sta l1
 sta b0
 eor #$ff
 sta b1
 lda PL2,x
 sta l2
 and s2
 sta c0
 lda l2
 eor #$ff
 and s2
 sta c1
"""+''.join(f""" lda c{r>>2}
 eor s1
 and b{r>>1&1}
 eor c{r>>2}
 sta m
 eor s0
 and a{r&1}
 eor m
 tay
 lda MAPT,y
 sta r{r}
""" for r in range(8))+f""" rts
; decode an edge list into a line of wlim bytes
dedge: ldy #>PL0
dedg2: sta deo+1
 sta dex1+1
 sty deo+2
 sty dex1+2
 ldy #0
 sty ppl
 sty pph
 ldx #0
 lda (src),y
 sta acc
 sta cur
de1: iny
 lda (src),y
 beq dee
 pha
 clc
 adc ppl
 sta ppl
 bcc de2
 inc pph
de2: lda pph
 sta nc
 lda ppl
 lsr nc
 ror
 lsr nc
 ror
 lsr nc
 ror
 sta nc
de3: cpx nc
 beq de4
 lda cur
deo: sta PL0,x
 inx
 lda acc
 sta cur
 jmp de3
de4: pla
 cmp #255
 beq de1
 lda ppl
 and #7
 stx tmp
 tax
 lda msk,x
 eor cur
 sta cur
 ldx tmp
 lda acc
 eor #$ff
 sta acc
 jmp de1
dee: lda cur
dex1: sta PL0,x
 inx
 lda acc
 cpx wlim
 bcc dex1
 tya
 sec
 adc src
 sta src
 bcc de9
 inc srh
de9: rts
msk: .byte 255,127,63,31,15,7,3,1
; decode an edge list into bit A of the 256 line states
dline: sta bit3
 ldy #0
 ldx #0
 lda (src),y
 and bit3
 sta acc
 lda #0
 sta ppl
dl1: iny
 lda (src),y
 beq dle
 clc
 adc ppl
 sta ppl
 jsr dfill
 lda (src),y
 cmp #255
 beq dl1
 lda acc
 eor bit3
 sta acc
 jmp dl1
dle: sta ppl
 jsr dfill
 tya
 sec
 adc src
 sta src
 bcc dlx
 inc srh
dlx: rts
dfill: lda bit3
 cmp #1
 bne dfg
dff: lda acc
sth: sta $9000,x
 inx
 cpx ppl
 bne dff
 rts
dfg: lda acc
stg: ora $9000,x
sti: sta $9000,x
 inx
 cpx ppl
 bne dfg
 rts
sadv: clc
 adc src
 sta src
 bcc sa1
 inc srh
sa1: rts
"""
for k in paged: src+=f' .align 256\n{k}: .data d_{k}\n'
for k in plain:
    if k not in('CHKD','BALD','BDKD'): src+=f'{k}: .data d_{k}\n'
# spent after the precalculation, then overwritten by the kefrens speedcode
src+=' .align 256\nSQL: .align 256\nmainend: .align %d\n'%1+f' .org {KEF}\n'+once+''.join(f'{k}: .data d_{k}\n' for k in('CHKD','BALD','BDKD'))
syms['SQH']=0x5000
_,sy=assemble(src,0x401,syms); syms['SQH']=sy['SQL']+512
code,sy=assemble(src,0x401,syms); end=0x401+len(code)
print('main ends %04x + 1K tables, limit %04x; one-time part ends %04x, limit %04x'%(sy['SQL'],KEF,end,VC))
assert sy['SQL']+1024<=KEF and end<=VC and sy['k1w']>>8==sy['kle']>>8
open(OUT+'.prg','wb').write(b'\x01\x04'+code)
open(OUT+'.lbl','w').write(''.join(f'al {v:04x} .{k}\n' for k,v in sy.items() if isinstance(v,int)))
