"""Tables and picture model of the PETSCII tower: whole characters, and one sprite raced against the beam.
World: 32 lines a floor, platform = first 8 of them. The hero stands still on the screen, the world moves by single pixels."""
import math
ROM='/Applications/vice-arm64-gtk3-3.10/VICE.app/Contents/Resources/share/vice/PET/characters-2.901447-10.bin'
CG=open(ROM,'rb').read()[:1024]                                       # graphics character set
G=[bytes(b^(255 if c&128 else 0) for b in CG[(c&127)*8:(c&127)*8+8]) for c in range(256)]
pop=[bin(i).count('1') for i in range(256)]
def near(pix):
    """the screen code closest to an 8x8 picture. 0 is kept free: transparent"""
    return min((c for c in range(1,256)),key=lambda c:(sum(pop[a^b] for a,b in zip(G[c],pix)),c&127!=0x20,c))
BLOCKS=[0x20,0xa0,0x62,0xe2,0x61,0xe1,0x6c,0x7b,0x7c,0x7e,0xec,0xfb,0xfc,0xfe,0x7f,0xff,0x65,0x74,0x75,0xf6,0xea,0xe7,0x67,0x6a,0x76,0xf5,0xf4,0xe5,
  0x63,0x77,0x78,0xf9,0xef,0xe4,0x64,0x6f,0x79,0xf8,0xf7,0xe3]      # half, quarter and n-pixel blocks
def block(pix): return min(BLOCKS,key=lambda c:(sum(pop[a^b] for a,b in zip(G[c],pix)),c))
lf=lambda k:(0xff00>>k)&255                                           # leftmost k pixels
rf=lambda k:(1<<k)-1
U=256/(2*math.pi); RT,RP=64,88; C0,C1=12,28; X0,X1=9,31; W=X1-X0      # tower cells, all cells that change
OUTC=[9,10,11,28,29,30]; ROWS=23; FEET=13; HX=18                      # hero: cells 18..21, rows FEET-2 and FEET-1
ang=lambda x,r: math.asin(max(-1,min(1,(x-160)/r)))*U
VL=[near(bytes([128>>k]*8)) for k in range(8)]                        # vertical line at pixel k
HL=[near(bytes([255 if i==k else 0 for i in range(8)])) for k in range(8)]
# ---- stones, 16 lines high, outlined: BT[cell][phase], the other course is the same 8 units further
BT=[]
for c in range(C0,C1):
    for p in range(16):
        ks=[k for k in (math.floor(160+RT*math.sin((n*16-p)/U))-c*8 for n in range(-6,7) if abs(n*16-p)<64) if 0<=k<8]
        BT.append(VL[0] if c==C0 else VL[7] if c==C1-1 else VL[ks[0]] if ks else 0x20)
HLT=[HL[4-p] if p<5 else HL[12-p] for p in range(8)]                   # the line between two courses: world lines 4 and 20 of a floor
# ---- platforms: sectors of 16 units. inner cells: at most one sector edge a cell
SA=[];CI=[]
for c in range(C0,C1):
    for p in range(16):
        s=[math.floor((ang(c*8+i+.5,RP)+p)/16) for i in range(8)]; assert s[7]-s[0]<=1
        SA.append(s[0]%16); CI.append((s.index(s[7]) if s[7]!=s[0] else 0)*4)
BLANK,RIGHT,LEFT,FULL=32,32,40,47                                   # classes of the outer cells
OT=[]                                                                  # [cell][phase][5 sector bits]
for c in OUTC:
    sg=1 if c>=C1 else -1; base=2 if sg>0 else -6
    for p in range(16):
        for m in range(32):
            fr=0;bk=0
            for i in range(8):
                x=c*8+i+.5
                if abs(x-160)>RP: continue
                a=ang(x,RP); f=math.floor((a+p)/16)-base; b=math.floor((sg*128-a+p)/16)-base
                assert 0<=f<5 and 0<=b<5
                fr|=(m>>f&1)<<(7-i); bk|=(m>>b&1)<<(7-i)
            fr|=bk                                                     # beside the tower we see near and far platforms alike
            best=min([(pop[fr^lf(k)],LEFT+k-1 if k else BLANK) for k in range(9)]+[(pop[fr^rf(k)],RIGHT+k) for k in range(1,8)])[1]
            OT.append(best)
OBASE=(10,2)                                                           # first sector of the masks, left and right (mod 16)
# ---- class -> character, for the row with the upper part (last p lines) and the lower part (first 8-p lines)
def shape(cl):
    if cl<32:
        k,l,r=cl>>2,cl&1,cl>>1&1
        return (255 if l else 0) if not k else (lf(k) if l else 0)|(rf(8-k) if r else 0)
    return 0 if cl==BLANK or cl>FULL else 255 if cl==FULL else rf(cl-RIGHT) if cl<LEFT else lf(cl-LEFT+1)
def lines(p,low): return range(0,8-p) if low else range(8-p,8)
TT=[]
for low in (0,1):
    for p in range(8):
        for cl in range(64):
            s=shape(cl); ls=lines(p,low)
            if not s: v=0 if cl<32 else 0x20
            else: v=block(bytes(s if y in ls else 0 for y in range(8)))
            TT.append(v)
# ---- the towers: 4 empty floors of sky, 5 = roof, 6 = goal, 20 = base
SKY=4; ROOF,GOAL,BASE,NF=SKY+1,SKY+2,SKY+16,28; LEVS=[]
for dirs,wide in (([2,2,-3,-2,3,2,2,-3,-3,2,3,-2,-2],1),([3,-2,3,3,-2,-3,-3,2,3,3,-2,3,2],1),([-3,-3,2,-3,3,3,-2,3,3,-2,-3,-3,3],0)):
    L=[0]*NF; L[ROOF]=L[GOAL]=L[BASE]=0xffff; P=0
    for i,f in enumerate(range(BASE-1,GOAL,-1)):
        P=(P+dirs[i])%16
        for q in (P,P+1,P+2 if i%3 and wide else P,P+7+i%4,P+8+i%4 if wide else P): L[f]|=1<<q%16
    LEVS.append(L)
def tabs(L):
    lit=lambda f,q:L[f]>>(q%16)&1
    return [sum(lit(f,q+b)<<b for b in range(5)) for f in range(NF) for q in range(32)]
# ---- which kind of row: stones (4 rows a floor), sky, two rows for each of 3 monsters (all even numbers, * 22),
# or a platform slot (x 44, +22 lower part, +1 = platform)
KS,KM=4*W,5*W
KT=[]                                                                  # [first world row & 3][platforms cross two rows?]
for o in range(4):
    for pc in range(2):
        for r in range(ROWS):
            q=(o+r)%4
            if q==0 or q==3 and pc: s=(o+r+(q==3))//4-(o>0); assert 0<=s<6; KT.append(s*2*W+(W if q==0 else 0)+1)
            else: KT.append(q*W)
# ---- monsters: 24 x 12 pixels, 4 x 2 characters, on these floors. tables [p][x & 7][character], 0 = see-through
MF=[SKY+f for f in (14,12,9,7,4)]; NM=5; RM=76
MSPD=[[1,-1,1,-1,1],[1,-1,2,-1,-2],[2,-1,-2,1,-2]]; MA0=[100,150,60,200,128]
def mcell(low,plat,p,k,i):
    def f(x,l):                                                        # x from the first character, l = line above the platform
        if l>=0: return plat
        return k<=x<k+24 if l>=-8 else (4 if k<4 else 8)<=x<(24 if k<4 else 28) if l>=-12 else 0
    top=(-8 if low else -16)+p
    if not any(f(i*8+x,top+y) for x in range(8) for y in range(8) if top+y<0): return 0
    if i in(1,2) and ((p<4)==bool(low)): return 0xd7
    return block(bytes(sum((f(i*8+x,top+y)>0)<<(7-x) for x in range(8)) for y in range(8)))
MTAB=[mcell(low,pl,p,k,i) for low,pl in ((0,0),(1,0),(1,1)) for p in range(8) for k in range(8) for i in range(4)]
MX=[round(160+RM*math.sin(i/U)-12) for i in range(256)]               # by angle seen from us: left edge
MVIS=[1 if math.cos(i/U)>=0 else 128 if MX[i]<C0*8 or MX[i]+24>C1*8 else 0 for i in range(256)]   # 128 = behind the tower
assert min(MX)>=X0*8 and max(MX)<=X1*8-24
STARS=[(1,4),(2,34),(5,38),(6,1),(8,6),(9,33),(11,36),(13,3),(15,7),(16,38),(18,32),(19,1),(21,5),(21,35)]
# ---- hero: 16 double-width dots x 16 lines, the sprite of ../tower. on each scanline he gets the characters whose pixel row
# comes closest: the rom has 34 to 74 of the 256 possible bytes in a row
ART={'body':"""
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
""",'stand':"""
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
""",'jump':"""
.....######.....
....##...###....
...##......##...
...###.....###..
................
"""}
def nearest(b,r):
    def cost(v):                                                       # wrong pixels inside a shape are worse than at its edge
        e=0
        for i in range(8):
            if (v^b)>>i&1: e+=1 if (b>>i&1)^1 in [b>>j&1 for j in (i-1,i+1) if 0<=j<8] else 2.2
        return e
    return min(range(1,256),key=lambda c:(cost(G[c][r]),c))
HERO={}                                                                # [pose] -> 16 lines of 4 codes
for f in ('','_l'):
    for k in ('stand','w1','w2','jump'):
        a=[l[::-1] if f else l for l in ART['body'].split()+ART[k].split()]; assert len(a)==16
        HERO[k+f]=[[nearest(sum(3<<(6-2*i) for i in range(4) if l[c*4+i]=='#'),y&7) for c in range(4)] for y,l in enumerate(a)]
def picture(L,a,y,mon=()):
    """screen ram without the hero: 23 rows of 40 codes. a = angle under the hero, y = world line of his feet, mon = angles of the monsters"""
    M5=tabs(L); ph,sec=a&15,(a&255)>>4; t=y-FEET*8; R0,p=t>>3,t&7
    fs=(R0+3)>>2; scr=[]
    def brick(R,i):
        q=R&3
        return HLT[p] if (q&1)==(p>4) else BT[i*16+(ph+(8 if q in(2,3) else 0))%16]
    for r in range(ROWS):
        row=[0x20]*40; k=KT[((R0&3)*2+(p>0))*ROWS+r]; R=R0+r; scr.append(row)
        for sr,sc in STARS:
            if sr==r: row[sc]=0x2e
        if R<4*ROOF-(p>0): continue
        for i in range(16): row[C0+i]=brick(R,i)
        if k&1:
            s,low=(k//44),(k%44)//22; f=fs+s; tt=TT[(low*8+p)*64:][:64]
            for i in range(16):
                g=tt[CI[i*16+ph]|M5[f*32+SA[i*16+ph]+sec]&3]; row[C0+i]=g or row[C0+i]
            for j,c in enumerate(OUTC): row[c]=tt[OT[(j*16+ph)*32+M5[f*32+sec+OBASE[j>2]]]]
    for f,m in zip(MF,mon):
        r=4*f-1-R0; q=(m-a)&255; v=MVIS[q]
        if not 0<=r<ROWS or not v: continue
        c,k=MX[q]>>3,MX[q]&7; pl=v==1 and L[f]>>(m>>4)&1
        for low in (0,1):
            if r-1+low<0: continue
            for i in range(4):
                g=MTAB[(low*(1+pl))*256+p*32+k*4+i]
                if g and not (v==128 and C0<=c+i<C1): scr[r-1+low][c+i]=g
    return scr
def pixels(scr,hero=None):
    """184 lines of 40 bytes, with the raced hero"""
    o=[bytearray(G[c][y&7] for c in scr[y>>3]) for y in range(ROWS*8)]
    if hero:
        for y,l in enumerate(HERO[hero]): o[(FEET-2)*8+y][HX:HX+4]=bytes(G[c][y&7] for c in l)
    return o
def png(pics,fn,z=2,cols=2):
    import subprocess
    H=[]
    for i in range(0,len(pics),cols):
        for y in range(ROWS*8): H.append(b''.join(bytes(255*(b>>(7-x)&1) for b in q[y] for x in range(8))+b'\x50'*8 for q in pics[i:i+cols]))
        H.append(b'\x50'*len(H[0]))
    w=len(H[0])
    subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'{w}x{len(H)}','-i','-','-vf',f'scale=iw*{z}:ih*{z}:flags=neighbor',fn],input=b''.join(h.ljust(w,b'\0') for h in H),check=True)
if __name__=='__main__':
    import sys
    L=LEVS[0]; at=lambda f,d,a:[(a+d)&255 if g==f else 200 for g in MF]
    png([pixels(picture(L,a,y,at(f,d,a)),h) for a,y,h,f,d in ((40,14*32,'stand',13,12),(45,16*32,'w1',16,28),(52,14*32-13,'jump',13,20),(100,13*32-34,'jump_l',13,2),(200,20*32,'w2_l',18,140),(130,7*32-30,'jump',8,-9))],sys.argv[1])
