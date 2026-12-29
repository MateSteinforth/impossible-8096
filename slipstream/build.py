#!/usr/bin/env python3
"""SLIPSTREAM, an anti-gravity racer for the PET 8096 - builds slipstream.prg and slipstream.lbl

Picture: 96 scanlines, each one a complete CRTC frame that shows one of 47 rows of characters (kernel of ../build.py).
Track row k always stands for the same distance, so its width never changes; curves and steering only move its edges.
Hills are done by the scanline table alone: it decides which scanlines show which distance. The bands that rush by are
scanlines shown inverted (CRTC address line 12); the dithered track is its own inverse and stays grey."""
import math,os,re,sys
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,os.path.dirname(HERE))
from asm6502 import assemble,delay
CG=open('/Applications/vice-arm64-gtk3-3.10/VICE.app/Contents/Resources/share/vice/PET/characters-2.901447-10.bin','rb').read()[1024:]
LINES=336; FC=LINES*50; NOVS=NOEND=100; E=96       # 112 lines lead-in, 96 picture, 128 status
PA=1850+13*256-64               # irq A (line 1: crtc registers) -> irq B (picture)
# ---- rows
K=34; R_SK,R_ST,BLK=34,44,47; HUD=2048-160          # 34 track rows, 2 x 5 skyline, 2 stars
def scr(r,c=0): return 0x8000+(HUD if r==BLK else r*40)+c
def ma(off): m=off//2; return 0x10|m>>8,m&255
row0={}
for c in range(1,256):
    v=CG[(c&127)*8]^(255 if c&128 else 0); row0.setdefault(v,c)
row0[0]=0x20; row0[255]=0xa0
def fat(p): return row0[sum((3 if b else 0)<<(6-2*i) for i,b in enumerate(p))]       # 4 double-width dots -> code
GREY=[fat((1,0,1,0)),fat((0,1,0,1))]; BLACK,WHITE=0x20,0xa0
grey=lambda k,i: (i+k+1)&1
# ---- geometry. x is measured in double-width dots, 48 = left edge of the picture, 128 = middle, 208 = right edge
LN=[2]*26+[1]*8; assert len(LN)==K and sum(LN)==60          # scanlines of a row on flat ground, nearest first
YB=[sum(LN[:k]) for k in range(K+1)]                        # lines below the top of row k-1
D=[60-(YB[k]+LN[k]/2)+.5 for k in range(K)]                 # lines below the horizon
W=[max(4,round(84*d/60)) for d in D]; Z=[1.5*60/d for d in D]
W2=[max(8,round(168*d/60)) for d in D]                       # half width in half dots, for the edges
KC=6; SHK=range(1,11); SHC=15                               # first row that bends; rows and first cell of our ship
KB=max(k for k in range(K) if D[k]>12)+1                    # bands only up to here, further away they would flicker
KM=24                                                       # centre marks up to here
cls=lambda k: 0 if k<12 else 1 if k<22 else 2               # thickness of the edges
ZS=[min(250,int(z)) for z in Z]
def clip(v): return max(0,min(255,v))
CELL=[0 if x<48 else 39 if x>=208 else (x-48)>>2 for x in range(256)]
def edgel(k,x,part=0):
    """left edge at x: black | bright | track. part 1 = the cell to the right of it (near rows)"""
    if x>=208: return BLACK
    t=(4,2,1)[cls(k)]; c=CELL[x]+part if x>=48 else part; q=[]
    for i in range(4):
        p=48+c*4+i; q.append(0 if p<x else 1 if p<x+t else grey(k,i))
    return fat(q)
def edger(k,x,part=0):
    if x<48: return BLACK
    t=(4,2,1)[cls(k)]; c=CELL[x]-part if x<208 else 39-part; q=[]
    for i in range(4):
        p=48+c*4+i; q.append(0 if p>x else 1 if p>x-t else grey(k,i))
    return fat(q)
# the same edges half a dot (one pixel of 640) further right, as far as the rom has the patterns: the outline is always exact,
# the border towards the grey track may be a pixel or two off
def near(px,n):
    """rom pattern with the first n pixels right and the others as close as possible"""
    b=sum(v<<(7-i) for i,v in enumerate(px)); m=0xff00>>n&255
    return row0[min((bin(v^b).count('1'),v) for v in row0 if not (v^b)&m)[1]]
def edgelh(k,x):
    if x>=208: return BLACK
    t=(8,4,2)[cls(k)]; o=96+CELL[x]*8; e=2*x+1
    return near([0 if o+i<e else 1 if o+i<e+t else grey(k,i>>1) for i in range(8)],max(0,e-o+1))
def edgerh(k,x):
    if x<47: return BLACK
    t=(8,4,2)[cls(k)]; o=96+CELH[x]*8; e=2*x+2
    px=[0 if o+i>e else 1 if o+i>e-t else grey(k,i>>1) for i in range(8)]; m=sum(1<<(7-i) for i in range(8) if o+i>=e)
    b=sum(v<<(7-i) for i,v in enumerate(px)); return row0[min((bin(v^b).count('1'),v) for v in row0 if not (v^b)&m)[1]]
CELH=[CELL[min(255,x+1)] for x in range(256)]
KH=12                                                       # up to here the camera counts in half dots, too
# ---- the track: one lap = 256 segments. curve and hill, smoothed, then per pair of rows
def profile(parts):
    o=[]
    for n,v in parts: o+=[v]*n
    assert len(o)==256,len(o)
    for _ in range(3): o=[(o[i-2]+o[i-1]+o[i]+o[(i+1)%256]+o[(i+2)%256])/5 for i in range(256)]
    return o
CURVE=profile([(24,0),(22,75),(10,0),(18,-95),(14,60),(16,0),(26,-60),(12,0),(12,100),(12,-100),(18,0),(30,85),(14,0),(20,-80),(8,0)])
HILL=profile([(20,0),(10,16),(16,-14),(14,0),(10,-18),(12,20),(18,0),(14,18),(12,-20),(20,0),(10,20),(14,-18),(18,0),(12,-16),(12,18),(18,-6),(26,0)])
PAD=[0]*256
for at,side in ((14,2),(50,1),(76,3),(104,2),(142,1),(150,3),(188,3),(216,1),(240,2)): PAD[at]=PAD[at+1]=side
PO=[round(.3*w) for w in W]; PW=[max(1,round(.3*w/4)) for w in W]
def view(seg,cam):
    """the same sums as the 6502 does: centre x, hill offset and half dot of every row"""
    x=y=dx=dy=0; X=[];Y=[];H=[]
    for k in range(K):
        if k>=KC:
            if (k-KC)%2==0: dx=(dx+round(CURVE[(seg+ZS[k])&255]))&65535; dy=(dy+round(2*HILL[(seg+ZS[k])&255]))&65535
            x=(x+dx)&65535; y=(y+(dy if (k-KC)%2==0 else 0))&65535
        q=(x+CAM[k*128+cam]*256+(CAMF[k*128+cam] if k<KH else 0))&65535; X.append(q>>8); H.append(q>>7&1); Y.append((y>>8)-256 if y>>15 else y>>8)
    return X,Y,H
def edges(k,x,h):
    a,b=2*x+h-W2[k],2*x+h+W2[k]; return max(0,a>>1),min(255,b>>1),a&1
CAM=[];CAMF=[]
for k in range(K):
    for c in range(128):
        h=round(2*(128-(c-64)/64*.55*W[k])) if k<KH else 2*(128+round(-(c-64)/64*.55*W[k])); CAM.append(h>>1&255); CAMF.append((h&1)<<7)
CAMF=CAMF[:KH*128]
for s_ in range(256):            # nothing may leave its number range
    for cam in (0,64,127):
        X,Y,_=view(s_,cam); assert all(20<x<236 for x in X),(s_,cam,min(X),max(X)); assert all(-24<=y<=28 for y in Y),(s_,min(Y),max(Y))
# ---- ships, seen from behind. u -1..1, v 0 (bottom) .. 1 (top); returns None, 0, 1 or 2 (dark)
def body(u,v,flame):
    m=abs(u)
    for c,rx,ry in ((.50,.155,.21),):                        # two engines
        q=((m-c)/rx)**2+((v-.34)/ry)**2
        if q<1: return 1 if q<(.52 if flame else .22) else 0
    if m<.10 and .60<v<.98-.9*m: return 1                    # fin
    if m<.26 and .50<v<.80-.7*m: return 0 if m<.17 and .58<v<.72 else 1       # canopy
    if m<.80 and .16<v<.62-.20*m: return 0 if .27<v<.33 and m<.30 else 1      # hull
    if .80<=m<1 and .06<v<.84-.35*(1-m): return 1            # winglets
    return None
def ship(u,v,bank=0,flame=0,du=.055,dv=.075):
    a=-bank*.15                                              # steering right drops the right wing
    def at(u,v): x,y=u,(v-.42)*.62; return body(x*math.cos(a)+y*math.sin(a),(-x*math.sin(a)+y*math.cos(a))/.62+.42,flame)
    q=at(u,v)
    if q is None and any(at(u+i*du,v+j*dv) is not None for i,j in ((1,0),(-1,0),(0,1),(0,-1))): return 0
    return q
FRAMES=[]
for fl in (0,1):
    for b in (-2,-1,0,1,2):
        for k in SHK:
            v=(k-SHK[0]+.5)/len(SHK); px=[]
            for i in range(40):
                q=ship((i+.5-20)/20*1.06,v*1.12-.04,b,fl); px.append(q)
            for c in range(10):
                q=px[c*4:c*4+4]; FRAMES.append(0 if q==[None]*4 else fat([grey(k,i) if b is None else b for i,b in enumerate(q)]))
OKF,OKL=4,25; OPW={}; OPN={}; OPA={}; OPD=[]                # rivals: a picture for each row they can stand on
for k in range(OKF,OKL+1):
    wd=max(4.5,15.5*W[k]/W[5]); ht=wd*.98; n=1
    while n<12 and YB[k+n]-YB[k]<ht and k+n<K-1: n+=1
    cw=min(10,math.ceil((wd*2+3)/4)+(1 if (wd*2)%4 else 0)); OPW[k]=cw; OPN[k]=n; OPA[k]=len(OPD)
    for sh in range(4):
        for r in range(n):
            v=(YB[k+r]+LN[k+r]/2-YB[k])/ht; px=[]
            for i in range(cw*4):
                q=ship((i+.5-sh-wd)/wd,v*1.06,0,1,1/wd,.6*2/ht); px.append(q)
            for c in range(cw):
                q=px[c*4:c*4+4]; OPD.append(0 if q==[None]*4 else fat([grey(k+r,i) if b is None else b for i,b in enumerate(q)]))
OHW=[round(max(4.5,15.5*W[k]/W[5])) for k in range(K)]
SHZ=1.7                      # we are this far in front of the camera
KZ=[]                        # distance in quarter segments -> row, 255 = not drawn
for i in range(256):
    z=i/4+SHZ; k=min(range(K),key=lambda k:abs(math.log(Z[k]/z))); KZ.append(255 if z>Z[OKL]*1.05 else max(OKF,k))
# ---- skyline: 512 dots of city, 5 rows of 2 lines, 4 shifts
import random; random.seed(8096)
HT=[0]*256; x=0
while x<250:
    w=random.choice((5,7,8,10,12)); h=random.choice((1,2,3,3,4,4,5,5)); 
    for i in range(x,min(255,x+w)): HT[i]=h if i<x+w-1 else 0
    x+=w+random.choice((0,0,1,3,9))
def sky(r,i):                 # r = 0 lowest row
    i&=255; h=HT[i]
    if r>=h: return 0
    if r==h-1 or HT[i-1]<=r or HT[(i+1)&255]<=r: return 1     # outline
    return (i*7+r*5)%11==0
SKY=[]
for sh in range(4):
    for r in range(5):
        for c in range(104): SKY.append(fat([sky(r,c*4+i+sh) for i in range(4)]))
SX=[9,60,122,171,230, 33,88,150,199,252]
YS=[1,6,10,15,18,23]
# ---- texts
def sc(s): return [ord(c) for c in s]
H1='LAP 1 OF 3   PLACE 4 OF 4   TIME 0.00.0 '; H2='SPEED               SHIELD              '
MSG=[H2,'  SLIPSTREAM  .  PRESS SPACE TO RACE    ','       3    HOLD SPACE FOR THRUST       ','       2    A AND D STEER  S BRAKES     ',
 '       1    HIT THE PADS FOR BOOST      ','   SHIELD GONE . REPAIRING              ','   FINISH! PLACE 1 . SPACE TO GO ON     ']; assert all(len(m)==40 for m in [H1]+MSG),[len(m) for m in MSG]
L1=0x8000+HUD+80; L2=L1+40
VM=224; OMAX=80               # cells for two rivals together
def s16(v): return round(v)&65535
data=dict(CAM=CAM,CAMF=CAMF,CELL=CELL,CELH=CELH,CVL=[s16(c)&255 for c in CURVE],CVH=[s16(c)>>8 for c in CURVE],HLL=[s16(2*c)&255 for c in HILL],HLH=[s16(2*c)>>8 for c in HILL],
  PADT=PAD,CFG=[round(c*.24)&255 for c in CURVE],INVT=[64 if i<64 else 0 for i in range(256)],
  LATT=[round(64+34*math.sin(i*2*math.pi/256)) for i in range(256)],KZ=KZ,FRAMES=FRAMES,SKY=SKY,OPD=OPD,
  TWH=[ma(scr(r)-0x8000)[0] for r in range(48)]+[0]*16+[ma(scr(r)-0x8000)[0]^(16 if r<K else 0) for r in range(48)]+[0]*16,
  TWL=([ma(scr(r)-0x8000)[1] for r in range(48)]+[0]*16)*2,MSGT=sc(''.join(MSG)),H1=sc(H1),SX=SX,YS=YS,
  ROL=[scr(k)&255 for k in range(K)],ROH=[scr(k)>>8 for k in range(K)],GRY=[GREY[k&1] for k in range(K)],
  OCW=[OPW.get(k,0) for k in range(K)],OCN=[OPN.get(k,0) for k in range(K)],OHWT=OHW,CML=[(k*128)&255 for k in range(K)],CMH=[k*128>>8 for k in range(K)],
  OAL=[OPA.get(k,0)&255 for k in range(K)],OAH=[OPA.get(k,0)>>8 for k in range(K)],OSZ=[OPW.get(k,0)*OPN.get(k,0) for k in range(K)],
  M10=[i*10 for i in range(11)],SCH=[row0[0x80>>i] for i in (0,2,4,6,1,3,5,7)])        # stars: one pixel; whole dots, half dots
for t in ('CVL','CVH','HLL','HLH','PADT'): data[t]=data[t]*2             # twice, so that segment + distance needs no sum
for cl in range(3):
    for d in (0,1):
        k=next(k for k in range(K) if cls(k)==cl and k&1==d)
        data[f'EL{cl}{d}']=[edgel(k,x) for x in range(256)]; data[f'ER{cl}{d}']=[edger(k,x) for x in range(256)]
        data[f'ELH{cl}{d}']=[edgelh(k,x) for x in range(256)]; data[f'ERH{cl}{d}']=[edgerh(k,x) for x in range(256)]
        if cl==0: data[f'FRH{d}']=[edger(k,min(255,x+1),1) for x in range(256)]
        if cl==0: data[f'FL{d}']=[edgel(k,x,1) for x in range(256)]; data[f'FR{d}']=[edger(k,x,1) for x in range(256)]
for d in (0,1): data[f'DC{d}']=[fat([(i==s_ or i==s_+1) or grey(d,i) for i in range(4)]) for s_ in range(4)]
KEYS=[(4,1,1),(2,1,2),(3,0,4),(3,1,8),(8,2,1),(0,4,1),(5,7,4),(3,7,8),(7,7,2),(7,4,1),(8,2,64),(7,4,64)]
data.update(KROW=[k[0] for k in KEYS],KBIT=[1<<k[1] for k in KEYS],KACT=[k[2] for k in KEYS])
PAGED=['CELL','CELH','CVL','HLL','HLH','CFG','PADT','CVH','INVT','LATT','KZ','TWH','TWL']
# ---- big tables live in the extra 64K at $9000.., packed in the file and unpacked once at the start
BANK=['CAM','CAMF']+[k for k in data if k[:2] in('EL','ER','FL','FR') and len(data[k])==256]+['OPD','SKY','FRAMES']; blob=b''; BADR={}
for k in BANK: BADR[k]=0x9000+len(blob); blob+=bytes(data[k])
assert 0x9000+len(blob)<0xe000
def pack(b):
    """0 = end, 1..127 = that many literals, 128+n = copy n+4 bytes from (16 bit distance) back"""
    o=bytearray(); lit=bytearray(); seen={}; i=0
    def flush():
        while lit: n=min(127,len(lit)); o.append(n); o.extend(lit[:n]); del lit[:n]
    while i<len(b):
        best=0
        for j in seen.get(b[i:i+4],[])[-60:]:
            n=0
            while n<131 and i+n<len(b) and b[j+n]==b[i+n]: n+=1
            if n>best: best,at=n,j
        n=best if best>=4 else 1
        if best>=4: flush(); o.append(128+best-4); o.extend((i-at).to_bytes(2,'little'))
        else: lit.append(b[i])
        for q in range(i,i+n): seen.setdefault(b[q:q+4],[]).append(q)
        i+=n
    flush(); o.append(0); return bytes(o)
data['PACKED']=pack(blob)
zp='''frm half sfrm late torn cur vpl vph kn inj knp rem remh t0 t0h dc dch dmx dmxh fre freh fmn fmnh warm stp
posf pos seg lap v boost cam camf cv cvh ph dxl dxh xl xh dyl dyh yl yh t top sku skl skh sks skt skc st tim shld bank bfr sfx inv
tmp tmp2 p1 p1h p2 p2h n i5 cw kk shf tacc p3 p3h mi place oc ocs won dl dh dt hit beep best1 best2 best3 lt1 lt2 lt3 sdirty eng hb skf sktf'''.split()
syms={z:2+i for i,z in enumerate(zp)}; assert 2+len(zp)<0x90 and len(set(zp))==len(zp)
ram=0x7a00
for n_,l_ in [(a,K) for a in 'NL CL NR CRR FLC FRC NC CC NW OLL ORR OC OW XC INV YO'.split()]+[('OP',4),('OS',4),('OG',4),('OV',4),('OZL',4),('OZH',4),('OZT',4),
  ('EK',2),('EX',2),('EN',2),('EW',2),('DK',2),('DX',2),('DN',2),('DW',2),('DAL',2),('DAH',2),('DR',2),('ptop',2),('SCN',10),('SCO',10),('SCC',10)]: syms[n_]=ram; ram+=l_
assert ram<=0x7d00; syms.update(VT0=0x7d00,VT1=0x7e00)
syms.update({'d_'+k:v for k,v in data.items()}); syms.update(BADR); syms.update({f'fr_{i}':BADR['FRAMES']+i*100 for i in range(10)}); syms.update(CR=0xe880,CD=0xe881)
def crt(r,v): return f' lda #{r}\n sta CR\n lda #{v}\n sta CD\n'
def ptr(off): h,l=ma(off); return crt(12,h)+crt(13,l)
def latch(v): return f' lda #{v&255}\n sta $e846\n lda #{v>>8}\n sta $e847\n'
# ================= drawing one track row: only the cells between the old and the new edge change
def drawrow(k):
    r=scr(k); g=GREY[k&1]; s=''
    if k<KM: s+=f' ldx OW+{k}\n beq a{k}\n ldy OC+{k}\n lda #{g}\ne{k}: sta {r},y\n iny\n dex\n bne e{k}\na{k}:\n'
    near=cls(k)==0
    # right edge. moving right: grey up to it, moving left: black behind it
    s+=f' ldy ORR+{k}\n cpy NR+{k}\n beq rw{k}\n bcs rl{k}\n'+(' dey\n bpl rq%d\n iny\nrq%d:\n'%(k,k) if near else '')
    s+=f' lda #{g}\nrr{k}: sta {r},y\n iny\n cpy NR+{k}\n bcc rr{k}\n bcs rv{k}\nrl{k}: lda #{BLACK}\nrm{k}: sta {r},y\n dey\n cpy NR+{k}\n bne rm{k}\nrv{k}: sty ORR+{k}\nrw{k}: lda CRR+{k}\n sta {r},y\n'
    if near: s+=f' lda FRC+{k}\n sta {r-1},y\n'            # (the right edge of a near row never reaches cell 0)
    s+=f' ldy OLL+{k}\n cpy NL+{k}\n beq lw{k}\n bcc lr{k}\n'+(' iny\n' if near else f' cpy NR+{k}\n bcc lg_{k}\n ldy NR+{k}\n dey\n bmi lv{k}\n cpy NL+{k}\n beq lv{k}\nlg_{k}:\n')   # (not beyond the new right edge)
   
    s+=f' lda #{g}\nll{k}: sta {r},y\n dey\n cpy NL+{k}\n bne ll{k}\n beq lv{k}\nlr{k}: lda #{BLACK}\nlm{k}: sta {r},y\n iny\n cpy NL+{k}\n bne lm{k}\nlv{k}: ldy NL+{k}\n sty OLL+{k}\nlw{k}: lda CL+{k}\n sta {r},y\n'
    if near: s+=f' lda FLC+{k}\n sta {r+1},y\n'
    if k<KM: s+=f' ldx NW+{k}\n stx OW+{k}\n beq z{k}\n ldy NC+{k}\n sty OC+{k}\n lda CC+{k}\nf{k}: sta {r},y\n iny\n dex\n bne f{k}\nz{k}:\n'
    return s
# ================= working out one track row. x = camera position all the time
def calcrow(k):
    s=''; c,d=cls(k),k&1
    if k>=KC:
        if (k-KC)%2==0:
            s+=' ldy seg\n'
            for t,a in (('CV','dx'),('HL','dy')): s+=f' lda {t}L+{ZS[k]},y\n clc\n adc {a}l\n sta {a}l\n lda {t}H+{ZS[k]},y\n adc {a}h\n sta {a}h\n'
        if (k-KC)%2==0: s+=' lda yl\n clc\n adc dyl\n sta yl\n lda yh\n adc dyh\n sta yh\n'+f' sta YO+{k}\n sta YO+{k+1}\n'
        s+=' lda xl\n clc\n adc dxl\n sta xl\n lda xh\n adc dxh\n sta xh\n'+(f' lda xl\n clc\n adc CAMF+{k*128},x\n sta hb\n lda xh\n' if k<KH else ' clc\n')+f' adc CAM+{k*128},x\n'
    else: s+=f' lda CAM+{k*128},x\n'
    s+=f' sta XC+{k}\n sta t\n'
    # with an odd width both edges are on a half dot when the centre is not, so one branch is enough for the two
    w,o=W2[k]>>1,W2[k]&1
    s+=(f' ldy CAMF+{k*128},x\n' if k<KC else ' bit hb\n' if k<KH else ' bit xl\n')+f' {"bpl" if o else "bmi"} hh_{k}\n'
    for h in (0,1):          # edges on a whole dot, or half a dot further
        H='H' if h else ''
        if h: s+=f' jmp hx_{k}\nhh_{k}:\n'
        s+=f' sec\n sbc #{w+(o and h)}\n bcs *+4\n lda #0\n tay\n'
        s+=f' lda CELL,y\n sta NL+{k}\n lda EL{H}{c}{d},y\n sta CL+{k}\n'+(f' lda FL{d},y\n sta FLC+{k}\n' if c==0 else '')
        s+=f' lda t\n clc\n adc #{w+(o and not h)}\n bcc *+4\n lda #255\n tay\n'
        if k>=14: s+=f' cpy #48\n bcs cb{h}_{k}\n lda #{BLACK}\n sta CL+{k}\ncb{h}_{k}:\n'
        s+=f' lda {"CELH" if h else "CELL"},y\n sta NR+{k}\n lda ER{H}{c}{d},y\n sta CRR+{k}\n'+(f' lda FR{H}{d},y\n sta FRC+{k}\n' if c==0 else '')
    s+=f'hx_{k}:\n'
    if k<KM:
        s+=f' lda ph\n clc\n adc #{round(Z[k]*128)&255}\n tay\n'
        if SHK[-1]<k<KB: s+=f' lda INVT,y\n sta INV+{k}\n'
        s+=f' sty tmp\n ldy seg\n lda PADT+{ZS[k]},y\n beq cd{k}\n cmp #2\n beq cp{k}\n lda t\n bcs cr{k}\n sbc #{PO[k]-1}\n jmp cq{k}\ncp{k}: lda t\n jmp cq{k}\ncr{k}: clc\n adc #{PO[k]}\n'
        s+=f'cq{k}: sec\n sbc #{PW[k]*2}\n cmp #48\n bcc cn{k}\n cmp #{208-PW[k]*4}\n bcs cn{k}\n tay\n lda CELL,y\n sta NC+{k}\n lda #{PW[k]}\n sta NW+{k}\n lda tmp\n and #32\n beq cw_{k}\n lda #{BLACK}\n .byte $2c\ncw_{k}: lda #{WHITE}\n sta CC+{k}\n'+(f' lda #0\n sta INV+{k}\n' if SHK[-1]<k<KB else '')+f' jmp cz{k}\n'
        s+=f'cn{k}: lda #0\n sta NW+{k}\n beq cz{k}\ncd{k}: bit tmp\n bpl cn{k}\n ldy t\n lda CELL,y\n sta NC+{k}\n lda #1\n sta NW+{k}\n tya\n and #3\n tay\n lda DC{d},y\ncy{k}: sta CC+{k}\ncz{k}:\n'
    return s
def linerow(k):
    """scanlines cur-1 .. top of row k show row k (if a nearer hill does not hide it)"""
    top=E-YB[k+1]
    s=f' lda #{top}\n'+(f' sec\n sbc YO+{k}\n' if k>=KC else '')
    s+=f' cmp top\n bcs h{k}\n sta tmp\n ldy top\n lda #{k}\n'+(f' ora INV+{k}\n' if SHK[-1]<k<KB else '')
    return s+f'j{k}: dey\n sta (vpl),y\n cpy tmp\n bne j{k}\n sty top\nh{k}:\n'
def objdraw(i,erase):
    if erase: return f' ldx EN+{i}\n beq oe{i}x\n ldy EK+{i}\n lda EX+{i}\n sta tmp\n lda EW+{i}\n sta cw\n jsr operase\noe{i}x:\n'
    return f' ldx DN+{i}\n stx EN+{i}\n beq od{i}x\n ldy DK+{i}\n sty EK+{i}\n lda DX+{i}\n sta EX+{i}\n sta tmp\n lda DW+{i}\n sta EW+{i}\n sta cw\n lda DAL+{i}\n sta p2\n lda DAH+{i}\n sta p2h\n jsr opdraw\nod{i}x:\n'
def uniq(f):                 # the labels of the generated code get an underscore
    return lambda k: re.sub(r'\b(rw|rl|rq|rr|rv|rm|lw|lr|ll|lv|lm|cb|cd|cp|cr|cq|cn|cy|cz|[aefzhj])(\d+)\b',r'\1_\2',f(k))
drawrow,calcrow,linerow=map(uniq,(drawrow,calcrow,linerow))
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
 lda #$e0                 ; extra memory on, screen and i/o stay visible
 sta $fff0
 lda #<irqram
 sta $fffe
 lda #>irqram
 sta $ffff
 jsr unpack               ; (its source reaches into the work space that is cleared next)
 ldx #0
 txa
cl2: sta $7a00,x
 sta $7b00,x
 sta $7c00,x
 inx
 bne cl2
 lda #{BLK}
cl3: sta VT0,x
 sta VT1,x
 inx
 bne cl3
{crt(0,49)}{crt(1,20)}{crt(2,31)}{crt(3,15)}{crt(4,41)}{crt(5,0)}{crt(9,7)}{crt(6,25)}{crt(7,33)}{ptr(HUD)}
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
 lda frm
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
lo1: jsr remain              ; what is left of this step's two gaps?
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
 sta late
 sta torn
 lda #$7f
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
draw:
{objdraw(0,1)}{objdraw(1,1)}
{''.join(drawrow(k) for k in range(K))}
{''.join(f" lda #{GREY[k&1]}"+chr(10)+''.join(f" sta {scr(k,SHC+c)}"+chr(10) for c in range(10)) for k in SHK)}{objdraw(1,0)}{objdraw(0,0)}
 lda inv                  ; our ship
 and #2
 bne sh9
 ldy bfr
 lda frl,y
 sta p1
 lda frh,y
 sta p1h
 ldy #99
"""
for r in range(9,-1,-1):
    for c in range(9,-1,-1): src+=f' lda (p1),y\n beq *+5\n sta {scr(SHK[r],SHC+c)}\n dey\n'
src+='sh9:\n'
src+=' lda sdirty\n beq sy9\n lda #0\n sta sdirty\n'
for q in range(10): src+=f' ldy SCO+{q}\n lda #32\n sta {scr(R_ST+q//5)},y\n'
for q in range(10): src+=f' ldy SCN+{q}\n sty SCO+{q}\n lda SCC+{q}\n sta {scr(R_ST+q//5)},y\n'
src+='sy9: rts\n'
# skyline: the hidden set of rows gets its new picture in two parts, then the scanline table changes over
for part,rows in enumerate(((0,1,2),(3,4))):
    for set_ in (0,1):
        for sh in range(4):
            n=f'{part}{set_}{sh}'; src+=f'sk{n}: ldy #0\nsl{n}:\n'+''.join(f' lda SKY+{(sh*5+r)*104},x\n sta {scr(R_SK+set_*5+r)},y\n' for r in rows)+f' inx\n iny\n cpy #40\n bne sl{n}\n rts\n'
for t in '<>': src+=f'skt{"lh"[t==">"]}: .byte '+','.join(f'{t}sk{p}{q}{sh}' for p in (0,1) for q in (0,1) for sh in range(4))+'\n'
src+='frl: .byte '+','.join(f'<FRAMES+{i*100&255}' if 0 else f'<fr_{i}' for i in range(10))+'\nfrh: .byte '+','.join(f'>fr_{i}' for i in range(10))+'\n'
src+=f"""; rival: x = rows, y = first row, tmp = cell, cw = cells
operase: stx n
 sty kk
 ldx cw
 lda oet,x
 sta oej+1
 lda oeu,x
 sta oej+2
oe1: ldy kk
 lda ROL,y
 clc
 adc tmp
 sta p1
 lda ROH,y
 adc #0
 sta p1h
 lda GRY,y
 ldy cw
 dey
oej: jmp oe2
oe2:
"""+' sta (p1),y\n dey\n'*10+f"""oe3: ldx kk
 cpx #12                  ; (near rows: rivals are always inside)
 bcc oe8
 lda tmp
 clc
 adc cw
 sec
 sbc #1
 sbc ORR,x
 beq oe5
 bcc oe5
 tax
 ldy cw
 dey
 lda #{BLACK}
oe4: sta (p1),y
 dey
 bmi oe8
 dex
 bne oe4
oe5: ldx kk
 lda OLL,x
 sec
 sbc tmp
 beq oe8
 bcc oe8
 cmp cw
 bcc oe6
 lda cw
oe6: tay
 dey
 lda #{BLACK}
oe7: sta (p1),y
 dey
 bpl oe7
oe8: inc kk
 dec n
 bne oe1
 rts
opdraw: stx n
 sty kk
 ldx cw
 lda oot,x
 sta ooj+1
 lda oou,x
 sta ooj+2
oo1: ldy kk
 lda ROL,y
 clc
 adc tmp
 sta p1
 lda ROH,y
 adc #0
 sta p1h
 ldy cw
 dey
ooj: jmp oo2
oo2:
"""+' lda (p2),y\n beq *+4\n sta (p1),y\n dey\n'*10+f""" lda p2
 clc
 adc cw
 sta p2
 bcc oo4
 inc p2h
oo4: inc kk
 dec n
 bne oo1
 rts
"""
for nm,lab,sz in (('oe','oe2',3),('oo','oo2',7)):
    for t,q in ('t','<'),('u','>'): src+=f'{nm}{t}: .byte '+','.join(f'{q}{lab}+{(10-c)*sz}' for c in range(11))+'\n'
src+=f"""; ================= logic
logic: ldx #{len(KEYS)-1}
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
 jsr game
; the road: centre, edges, marks and hill offset of every row
 lda seg                  ; phase of the bands: two segments
 lsr
 lda pos
 ror
 sta ph
 lda #0
 sta dxl
 sta dxh
 sta xl
 sta xh
 sta dyl
 sta dyh
 sta yl
 sta yh
 ldx cam
{''.join(calcrow(k) for k in range(K))}
 jsr rivals
; skyline and stars turn with the curves
 lda sks
 bne vk5
 lda skl
 and #128
 sta tmp
 lda skh
 cmp sku
 beq vk6
 sta skt
 ldy tmp
 sty sktf
 ldy #0
 jsr skycop
 inc sks
 bne vk9
vk6: lda tmp               ; only half a dot: the stars show it, the skyline does not
 cmp skf
 beq vk9
 sta skf
 jmp vk7
vk5: ldy #8
 jsr skycop
 lda #0
 sta sks
 lda skc                  ; show it from the next table on
 eor #$80
 sta skc
 lda skt
 sta sku
 lda sktf
 sta skf
vk7: lda #1
 sta sdirty
 ldx #9
vk1: lda skf
 eor #128
 asl                      ; carry = no half dot
 lda SX,x
 sbc sku
 sta tmp
 lsr
 lsr
 cmp #39
 bcs vk2
 sta SCN,x
 lda tmp
 and #3
 bit skf
 bpl vk4
 ora #4
vk4: tay
 lda SCH,y
 bne vk3
vk2: lda #39
 sta SCN,x
 lda #32
vk3: sta SCC,x
 dex
 bpl vk1
vk9:
; scanline table for the next picture
 lda cur
 eor #1
 sta cur
 clc
 adc #>VT0
 sta vph
 lda #0
 sta vpl
 lda #{E}
 sta top
{''.join(linerow(k) for k in range(K))}
 ldy top                  ; skyline stands on the horizon
 ldx #5
 lda #{R_SK}
 clc
 bit skc
 bpl vs1
 lda #{R_SK+5}
vs1: dey
 sta (vpl),y
 dey
 sta (vpl),y
 adc #1
 dex
 bne vs1
 sty tmp                  ; first line of the skyline
 ldx cur
 lda ptop,x               ; above this line it is still blank from last time
 sta tmp2
 tya
 sta ptop,x
 lda #{BLK}
vs2: cpy tmp2
 beq vs2a
 bcc vs2a
 dey
 sta (vpl),y
 bne vs2
vs2a:
 ldx #{len(YS)-1}
vs3: ldy YS,x
 cpy tmp
 bcs vs4
 txa
 and #1
 ora #{R_ST}
 sta (vpl),y
vs4: dex
 bpl vs3
 jmp status
; copy half of the skyline (y = 0 or 8) into the hidden set
skycop: sty tmp
 lda skc
 bmi sc1
 iny
 iny
 iny
 iny
sc1: lda skt
 and #3
 sta tmp
 tya
 ora tmp
 tay
 lda sktl,y
 sta tmp
 lda skth,y
 sta tmp2
 lda skt
 lsr
 lsr
 tax
 jmp (tmp)
; ================= the race
game: ldx sfx              ; sound: effects first, else the engine
 beq gs2
 lda SFT,x
 beq gs1
 sta $e848
 inc sfx
 lda #$0f
 sta $e84a
 bne gs3
gs1: sta sfx
gs2: lda v
 beq gs4
 lsr
 eor #$ff
 clc
 adc #20
 sta tmp
 lda stp                  ; two notes in turn make it growl
 and #1
 beq gs5
 lda #9
gs5: clc
 adc tmp
 sta $e848
 lda #$55
gs4: sta $e84a
gs3: lda inv
 beq gs6
 dec inv
gs6: lda st
 beq titl
 cmp #1
 bne gm1
 jmp count
gm1: cmp #3
 bne gm2
 jmp fini
gm2: jmp race
titl: lda kn               ; title: the autopilot flies
 and #64
 beq ti1
 lda knp
 bne ti1
 jsr newrace
 lda #1
 sta st
 lda #90
 sta tim
 lda #2
 jsr setmsg
 rts
ti1: lda kn
 and #64
 sta knp
 jsr auto
 jmp race
auto: lda #1
 sta kn
 lda v
 cmp #200
 bcc au1
 dec kn
au1: lda cam
 cmp #56
 bcs au2
 lda kn
 ora #8
 sta kn
 rts
au2: cmp #73
 bcc au3
 lda kn
 ora #4
 sta kn
au3: rts
count: lda #0               ; 3, 2, 1
 sta v
 lda tim
 cmp #90
 beq co2
 cmp #60
 beq co3
 cmp #30
 beq co4
co1: dec tim
 bne co9
 lda #2
 sta st
 lda #{4}
 sta sfx
 lda #0
 jsr setmsg
co9: rts
co2: lda #1
 sta sfx
 bne co1
co3: lda #1
 sta sfx
 lda #3
 jsr setmsg
 jmp co1
co4: lda #1
 sta sfx
 lda #4
 jsr setmsg
 jmp co1
fini: lda kn
 and #64
 beq fi2
 lda tim
 bne fi3
 lda #0
 sta st
 lda #64
 sta knp
 lda #1
 jsr setmsg
 rts
fi2: lda tim
 beq fi4
fi3: dec tim
fi4: jsr auto
 lda v
 cmp #90
 bcc race
 lda kn
 and #$fe
 sta kn
race: lda tim               ; repairing after the shield is gone?
 beq ra1
 lda st
 cmp #2
 bne ra1
 dec tim
 bne ra0
 lda #0
 jsr setmsg
ra0: lda #0
 sta v
 sta kn
ra1: lda boost
 beq rb1
 dec boost
 lda #255
 sta v
 bne rb9
rb1: lda kn
 lsr
 bcc rb3
 lda v                    ; thrust: strong when slow
 cmp #{VM}
 bcs rb2
 eor #$ff
 lsr
 lsr
 lsr
 lsr
 lsr
 clc
 adc v
 sta v
 cmp #{VM}
 bcc rb3
 lda #{VM}
 sta v
 bne rb3
rb2: beq rb3                ; the boost wears off
 dec v
rb3: lda kn
 lsr
 bcs rb4
 lda v
 beq rb4
 dec v
rb4: lda kn
 and #2
 beq rb9
 lda v
 sec
 sbc #5
 bcs rb5
 lda #0
rb5: sta v
rb9:
; forward: 256 = one segment
 lda v
 asl
 asl
 asl
 asl
 asl
 asl
 clc
 adc posf
 sta posf
 lda v
 lsr
 lsr
 adc pos
 sta pos
 bcc rf1
 inc seg
 bne rf1
 jsr lapped
rf1:
; sideways: steering, drift out of the curves, air brakes it
 lda #0
 sta dl
 sta dh
 ldy #0
 lda kn
 and #12
 beq rs3
 cmp #12
 beq rs3
 cmp #4
 beq rs1
 lda #125
 bne rs2
rs1: lda #<{-125&0xffff}
 dec dh
rs2: sta dl
rs3: ldx seg
 lda CFG+2,x
 sta tmp
 lda v
 lsr
 lsr
 lsr
 lsr
 lsr
 lsr
 sta n
 beq rs6
rs4: lda tmp               ; minus curve force * speed
 bpl rs5
 eor #$ff
 sec
 adc dl
 sta dl
 bcc rs55
 inc dh
 jmp rs55
rs5: lda dl
 sec
 sbc tmp
 sta dl
 bcs rs55
 dec dh
rs55: dec n
 bne rs4
rs6: lda cvh                ; cv = cv - cv/8 + force
 sta tmp2
 lda cv
 ldy #3
rs7: cpy #0
 beq rs8
 pha
 lda tmp2
 cmp #128
 ror tmp2
 pla
 ror
 dey
 bpl rs7
rs8: sta tmp
 lda cv
 sec
 sbc tmp
 sta cv
 lda cvh
 sbc tmp2
 sta cvh
 lda cv
 clc
 adc dl
 sta cv
 lda cvh
 adc dh
 sta cvh
 lda camf
 clc
 adc cv
 sta camf
 lda cam
 adc cvh
 sta cam
 cmp #5
 bcc rwl
 cmp #123
 bcc rw9
 cmp #190                  ; walls: scrape, lose speed and shield
 bcs rwl
 lda #122
 ldy #$fe
 bne rw1
rwl: lda #6
 ldy #1
rw1: sta cam
 sty cvh
 lda v
 beq rw9
 lsr
 lsr
 lsr
 sta tmp
 lda v
 sec
 sbc tmp
 sta v
 lda #0
 sta boost
 lda #1
 jsr hurt
rw9:
; which way does she lean
 lda cvh
 clc
 adc #3
 bpl rk1
 lda #0
rk1: cmp #7
 bcc rk2
 lda #6
rk2: tay
 lda bkt,y
 sta tmp
 lda bank
 cmp tmp
 beq rk5
 bcc rk3
 dec bank
 bcs rk5
rk3: inc bank
rk5: lda stp
 and #2
 beq rk6
 lda kn
 lsr
 bcc rk6
 lda bank
 clc
 adc #5
 bne rk7
rk6: lda bank
rk7: sta bfr
; skyline: moves with curve * speed
 lda tmp
 ldx seg
 lda CFG+2,x
 ldy #0
 ora #0
 bpl rt1
 dey
rt1: sty tmp2
 ldy v
 cpy #60
 bcc rt3
 sty tmp
 asl
 rol tmp2
 asl
 rol tmp2
 asl
 rol tmp2
 clc
 adc skl
 sta skl
 lda skh
 adc tmp2
 sta skh
rt3:
; boost pads
 ldx seg
 lda PADT+2,x
 beq rp9
 tay
 lda cam
 sec
 sbc pdt,y
 cmp #40
 bcs rp9
 lda st
 cmp #2
 bne rp9
 lda boost
 bne rp9
 lda #30
 sta boost
 lda #12
 sta sfx
rp9: lda st
 cmp #2
 bne rz9
; clock: 0.336 tenths per step
 lda tacc
 clc
 adc #86
 sta tacc
 bcc rz9
 ldx #3
 inc lt3
rz1: inc {L1+38}
 lda {L1+38}
 cmp #58
 bcc rz9
 lda #48
 sta {L1+38}
 inc {L1+36}
 lda {L1+36}
 cmp #58
 bcc rz9
 lda #48
 sta {L1+36}
 inc {L1+35}
 lda {L1+35}
 cmp #54
 bcc rz9
 lda #48
 sta {L1+35}
 inc {L1+33}
rz9: rts
pdt: .byte 0,9,44,79
bkt: .byte 0,0,1,2,2,3,4
SFT: .byte 0
 .byte 80,80,0
 .byte 40,40,40,40,40,40,40,0
 .byte 120,100,84,70,58,48,40,34,28,0
 .byte 250,140,230,160,250,0
 .byte 200,220,240,250,255,240,255,250,255,0
; lose a points of shield
hurt: sta tmp
 lda st
 cmp #2
 bne hu9
 lda sfx
 bne hu1
 lda #22
 sta sfx
hu1: lda shld
 sec
 sbc tmp
 sta shld
 beq hu2
 bcs hu9
hu2: lda #60                ; wrecked: two seconds
 sta tim
 sta inv
 sta shld
 lda #0
 sta v
 lda #28
 sta sfx
 lda #64
 sta cam
 lda #0
 sta cv
 sta cvh
 lda #5
 jsr setmsg
hu9: rts
lapped: inc lap
 lda st
 cmp #2
 bne la9
 lda lap
 cmp #1                   ; (the grid is just before the line)
 beq la9
 cmp #4
 beq la1
 clc
 adc #48
 sta {L1+4}
 lda #12
 sta sfx
la9: rts
la1: lda #3                 ; finish
 sta st
 lda #60
 sta tim
 lda place
 sta won
 lda #6
 jmp setmsg
newrace: lda #0
 sta posf
 sta pos
 sta lap
 sta v
 sta boost
 sta cv
 sta cvh
 sta camf
 sta tacc
 sta lt3
 sta inv
 lda #250
 sta seg
 lda #100
 sta cam
 lda #60
 sta shld
 ldx #39
nr1: lda H1,x
 sta {L1},x
 dex
 bpl nr1
 ldx #2
nr2: lda gpl,x             ; the grid: they are in front of us
 sta OS,x
 lda #0
 sta OP,x
 sta OG,x
 sta OV,x
 dex
 bpl nr2
 rts
gpl: .byte 252,254,253
; ================= the three rivals
rivals: lda #1
 sta place
 lda #0
 sta DN
 sta DN+1
 sta oc
 ldx #2
rv1: lda st
 cmp #1
 beq rv3
 lda OV,x                 ; they get going, then hold their own speed
 cmp ospd,x
 beq rv2
 bcs rv2x                 ; the push from a bump wears off
 adc #2
 .byte $2c
rv2x: sbc #1
 sta OV,x
rv2: ldy OZT,x             ; a little help for whoever is behind
 beq rv2a
 sec
 sbc #14
 bcs rv2b
 lda #0
 beq rv2b
rv2a: ldy OZH,x
 cpy #24
 bcc rv2b
 sec
 sbc #26
 bcs rv2b
 lda #0
rv2b: cpy #$ff
 bne rv2c
 clc
 adc #22
 bcc rv2c
 lda #255
rv2c: lsr
 lsr
 adc OP,x
 sta OP,x
 bcc rv3
 inc OS,x
 bne rv3
 inc OG,x
rv3: lda OP,x              ; distance to us
 sec
 sbc pos
 sta OZL,x
 lda OS,x
 sbc seg
 sta OZH,x
 lda OG,x
 sbc lap
 sta OZT,x
 bmi rv9                  ; behind
 inc place
 cmp #0
 bne rv9
 lda OZH,x
 cmp #63
 bcs rv9
 lda OZL,x                ; quarter segments -> row
 asl
 sta tmp
 lda OZH,x
 rol
 asl tmp
 rol
 tay
 lda KZ,y
 bmi rv9
 sta kk
 jsr place1
 lda OZH,x                ; bump
 bne rv9
 lda OZL,x
 cmp #150
 bcs rv9
 lda dt
 sec
 sbc cam
 clc
 adc #24
 cmp #49
 bcs rv9
 lda st
 cmp #2
 bne rv9
 lda OV,x
 lsr
 sta tmp
 lsr
 clc
 adc tmp
 cmp v
 bcs rv9
 sta v                    ; we drop back to 3/4 of his speed, he shoots off
 lda #255
 sta OV,x
 lda #0
 sta boost
 lda #6
 stx i5
 jsr hurt
 ldx i5
rv9: dex
 bmi rva
 jmp rv1
rva: rts
ospd: .byte 203,212,220
; put rival x on row kk
place1: stx i5
 lda OS,x                 ; he weaves
 clc
 adc wea,x
 tay
 lda LATT,y
 sta dt
 ldy kk
 lda CML,y
 sta p1
 lda CMH,y
 clc
 adc #>CAM
 sta p1h
 lda #128
 sec
 sbc dt
 tay
 lda (p1),y
 eor #$80                 ; the table has the middle of the screen in it
 ldy kk
 clc
 adc XC,y                 ; centre, then left side
 sec
 sbc OHWT,y
 sec
 sbc #48
 bcc pl9
 sta tmp
 lsr
 lsr
 sta tmp2
 clc
 adc OCW,y
 cmp #41
 bcs pl9
 ldx oc
 cpx #2
 bcs pl9
 cpx #1
 bne pl8
 lda OSZ,y
 clc
 adc ocs
 bcs pl9
 cmp #{OMAX}
 bcs pl9
pl8: lda OSZ,y
 sta ocs
 inc oc
 lda tmp2
 sta DX,x
 lda kk
 sta DK,x
 lda OCW,y
 sta DW,x
 lda OCN,y
 sta DN,x
 lda OAL,y
 clc
 adc #<OPD
 sta DAL,x
 lda OAH,y
 adc #>OPD
 sta DAH,x
 lda tmp
 and #3
 beq pl2
 sta n
pl1: lda DAL,x
 clc
 adc OSZ,y
 sta DAL,x
 bcc pl3
 inc DAH,x
pl3: dec n
 bne pl1
pl2: lda OCN,y             ; no inverted scanlines through him
 sta n
 lda #0
pl4: sta INV,y
 iny
 dec n
 bne pl4
pl9: ldx i5
 rts
wea: .byte 0,90,170
; ================= status lines
setmsg: tay
 lda m40l,y
 sta p3
 lda m40h,y
 sta p3h
 lda #0
 sta mi
 rts
m40l: .byte {','.join(f'<MSGT+{i*40}' for i in range(len(MSG)))}
m40h: .byte {','.join(f'>MSGT+{i*40}' for i in range(len(MSG)))}
status: lda place
 ora #48
 ldx st
 cpx #2
 bne su0
 sta {L1+19}
su0: ldy mi
 cpy #40
 bcs su2
 ldx #8
su1: lda (p3),y
 sta {L2},y
 iny
 dex
 bne su1
 sty mi
 rts
su2: lda st
 cmp #3
 beq su5
 cmp #2
 bne su9
 lda tim
 bne su9
 lda stp
 and #3
 cmp #3
 beq su9
 tay
 lda ba4,y                ; four cells of both bars in turn
 sta tmp2
 tya
 asl
 asl
 tax
 lda stp
 and #4
 bne su3
 lda v
 jmp bar
su3: txa
 clc
 adc #21
 tax
 lda shld
 asl
 asl
 jmp bar
ba4: .byte 20,96,172
su5: lda won
 ora #48
 sta {L2+17}
su9: rts
bar: sta tmp
 ldy #4
ba1: lda tmp
 cmp tmp2
 lda #$a0
 bcs ba2
 lda #46
ba2: sta {L2+6},x
 lda tmp2
 clc
 adc #19
 sta tmp2
 inx
 dey
 bne ba1
 rts
;
unpack: lda #<PACKED
 sta p1
 lda #>PACKED
 sta p1h
 lda #0
 sta p2
 lda #$90
 sta p2h
un1: ldy #0
 lda (p1),y
 beq un9
 bmi un3
 tax                      ; literals
un2: iny
 lda (p1),y
 dey
 sta (p2),y
 iny
 dex
 bne un2
 tya
 pha
 sec
 adc p1
 sta p1
 bcc un5
 inc p1h
un5: pla
un6: clc
 adc p2
 sta p2
 bcc un1
 inc p2h
 bne un1
un3: and #127
 clc
 adc #4
 sta n
 iny
 lda p2
 sec
 sbc (p1),y
 sta tmp
 iny
 lda p2h
 sbc (p1),y
 sta tmp2
 lda p1
 clc
 adc #3
 sta p1
 bcc un4
 inc p1h
un4: ldy #0
un7: lda (tmp),y
 sta (p2),y
 iny
 cpy n
 bne un7
 lda n
 bne un6
un9: rts
init: ldx #39
in1: lda H1,x
 sta {L1},x
 dex
 bpl in1
 ldx #9
in2: lda #39
 sta SCN,x
 sta SCO,x
 lda #32
 sta SCC,x
 dex
 bpl in2
 jsr newrace
 lda #255
 sta sku
 lda #2
 sta bank
 lda #1
 jsr setmsg
 jsr logic
 rts
; ================= interrupts: A on line 1 sets up the lead-in frame, B draws the picture
irqram: pha
 txa
 pha
 tya
 pha
 bit $e844
 lda half
 bne irqb
{crt(4,NOEND)}{crt(6,2)}{crt(7,NOVS)}{latch(FC-PA-2)} inc half
 jmp irqx
irqb:
{crt(4,13)}{latch(PA-2)}      ; R4: the lead-in ends after row 13, has to be there before that row begins
 dec half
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
 cmp #$2c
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
{delay(12+325+64*50-13*256,'k1d')}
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
small=[k for k in data if k not in PAGED+BANK+['PACKED']]
src=src.replace(' .align 256\n','ALIGN',0)+''.join(f'{k}: .data d_{k}\n' for k in small)+' .align 256\n'+''.join(f'{k}: .data d_{k}\n' for k in PAGED)+'END:\nPACKED: .data d_PACKED\nLAST:\n'
code,s=assemble(src,0x401,syms)
assert s['END']<=0x7a00 and s['LAST']<=0x8000,(hex(s['END']),hex(s['LAST'])); assert not s['TWH']&255; assert s['k1w']>>8==(s['kle']-1)>>8; assert s['exact']>>8==s['edge']>>8
for k in PAGED: assert not s[k]&255 or k=='TWL' and s[k]&255==128,k
if __name__=='__main__':
    open(f'{HERE}/slipstream.prg','wb').write(b'\x01\x04'+code)
    open(f'{HERE}/slipstream.lbl','w').write(''.join(f'al {v:06x} .{k}\n' for k,v in s.items() if isinstance(v,int) and v>=0x400 or k in zp))
    print('ok, code and tables to',hex(s['END']),'packed to',hex(s['LAST']),f'({len(blob)} -> {len(data["PACKED"])} bytes)')
