"""All pictures, made here: figures are built from shaded 3D blobs and rendered to PET characters."""
import math
TW,TH=20,14
RAMP=[(0.0,0x20),(.16,0x3a),(.40,0x66),(.78,0xa0)]
def shade(v): return min(RAMP,key=lambda r:abs(r[0]-v))[1]
def norm(v): l=math.sqrt(sum(a*a for a in v)) or 1; return [a/l for a in v]
LIGHT=norm((-.5,-.7,.75))
def render(blobs,w=TW,h=TH,W=20.,H=33.,ss=4,out=1):
    """blobs: (x0,y0,x1,y1,r0,r1,colour[,z]) capsules in a W x H frame, y down; colour <0 = flat glow"""
    hit=[[None]*(w*ss) for _ in range(h*ss)]
    for j in range(h*ss):
        for i in range(w*ss):
            x,y=(i+.5)/ss*W/w,(j+.5)/ss*H/h; best=None
            for b in blobs:
                x0,y0,x1,y1,r0,r1,c=b[:7]; z=b[7] if len(b)>7 else 0
                dx,dy=x1-x0,y1-y0; L=dx*dx+dy*dy; t=max(0,min(1,((x-x0)*dx+(y-y0)*dy)/L)) if L else 0
                r=r0+(r1-r0)*t; ex,ey=x-x0-dx*t,y-y0-dy*t; d=r*r-ex*ex-ey*ey
                if d<=0: continue
                zz=z+math.sqrt(d)
                if best is None or zz>best[0]:
                    n=(ex/r,ey/r,math.sqrt(d)/r); l=max(0,sum(a*q for a,q in zip(n,LIGHT)))
                    best=(zz,-c if c<0 else c*(.18+.95*l))
            hit[j][i]=best
    cell=[]
    for r in range(h):
        row=[]
        for c in range(w):
            s=[hit[r*ss+a][c*ss+b] for a in range(ss) for b in range(ss)]; on=[q[1] for q in s if q]
            row.append(shade(sum(on)/len(on)) if len(on)*2>=len(s) else 0)
        cell.append(row)
    if out:                                   # dark outline so that figures stand out on bright walls
        o=[r[:] for r in cell]
        for r in range(h):
            for c in range(w):
                if cell[r][c]==0 and any(0<=c+d<w and cell[r][c+d] for d in(-1,1)): o[r][c]=0x20
        cell=o
    return cell
def imp(step=0,arms='down',lean=0,mouth=0):
    s=step*2.2; c=.72; B=[]
    B+=[(8,21,7-s*.5,26+s*.3,2.0,1.6,c),(7-s*.5,26+s*.3,7-s,31,1.6,1.3,c),(12,21,13-s*.5,26-s*.3,2.0,1.6,c),(13-s*.5,26-s*.3,13-s,31,1.6,1.3,c)]
    B+=[(10+lean,12,10,20,4.2,3.0,c),(10+lean,14,10,17,3.2,2.6,c*1.25,1)]
    if arms=='down': B+=[(5.6,11,3,17-s*.5,1.7,1.4,c),(3,17-s*.5,3.6,22-s,1.4,1.2,c,1),(14.4,11,17,17+s*.5,1.7,1.4,c),(17,17+s*.5,16.4,22+s,1.4,1.2,c,1)]
    if arms=='up': B+=[(5.6,11,2.5,8,1.7,1.4,c),(2.5,8,3.5,3,1.4,1.2,c,1),(14.4,11,17,16,1.7,1.4,c),(17,16,16.4,21,1.4,1.2,c,1),(3.5,2.5,3.5,2.5,2.4,2.4,-1.,4)]
    if arms=='out': B+=[(5.6,11,1.5,10,1.7,1.4,c),(1.5,10,1.5,5,1.4,1.2,c,1),(14.4,11,18.5,10,1.7,1.4,c),(18.5,10,18.5,5,1.4,1.2,c,1)]
    B+=[(6,9,4.4,5.5,1.2,.5,1.2),(14,9,15.6,5.5,1.2,.5,1.2)]                 # shoulder spikes
    h=10+lean*1.6
    B+=[(h,5.6,h,6.6,3.0,2.6,c*1.1,3),(h-1.5,5.2,h-1.5,5.2,.95,.95,-1.,6),(h+1.5,5.2,h+1.5,5.2,.95,.95,-1.,6),(h-1.2-mouth*.3,8.1,h+1.2+mouth*.3,8.1,.6+mouth*.5,.6+mouth*.5,-.01,6)]
    return B
def soldier(step=0,gun=0,lean=0):
    s=step*2.2; c=.95; B=[]
    B+=[(8,20,7.6-s*.5,26,2.1,1.7,c*.6),(7.6-s*.5,26,7.4-s,31,1.7,1.7,c*.4),(12,20,12.4-s*.5,26,2.1,1.7,c*.6),(12.4-s*.5,26,12.6-s,31,1.7,1.7,c*.4)]
    B+=[(10+lean,12,10,18.5,3.9,3.1,c)]
    B+=[(6.2+lean,11,4.6,16,1.6,1.4,c),(13.8+lean,11,15.4,16,1.6,1.4,c)]
    if gun: B+=[(4.6,16,9,15,1.4,1.2,c,3),(15.4,16,11.5,14.5,1.4,1.2,c,3),(10,14.4,10,14.4,1.9,1.9,.12,6),(10,14.4,10,14.4,1.0,1.0,-1. if gun==2 else -.01,8)]
    else: B+=[(4.6,16,9,18,1.4,1.2,c,3),(15.4,16,12,15,1.4,1.2,c,3),(5,19.5,15.5,13.5,1.0,.9,.25,6)]
    h=10+lean*1.6
    B+=[(h,6.4,h,7,2.5,2.3,1.0,3),(h,4.6,h,4.8,3.0,3.0,.55,3.4),(h-1.3,6.8,h+1.3,6.8,.6,.6,-.02,7)]
    return B
def fall(b,k):       # topple a figure: squash towards the floor and spread out
    q=[]
    for z in b:
        x0,y0,x1,y1,r0,r1,c=z[:7]; f=lambda x,y:(10+(x-10)*(1+.35*k)+(y-20)*.18*k,31-(31-y)*(1-.82*k))
        a,d=f(x0,y0),f(x1,y1); q.append((a[0],a[1],d[0],d[1],r0*(1-.25*k),r1*(1-.25*k),c)+tuple(z[7:]))
    return q
def sprites():
    F={}
    for n,m in (('imp',imp),('sol',soldier)):
        F[n]=[render(m(1)),render(m(-1)),render(m(0,arms='up',mouth=1) if n=='imp' else m(0,gun=1)),
              render(m(0,arms='out',lean=1.2,mouth=1) if n=='imp' else m(0,gun=2)),render(fall(m(0,lean=1),.5)),render(fall(m(0,lean=1),1))]
    F['med']=[render([(4,28,16,28,3.6,3.6,1.1),(8,28,12,28,.9,.9,-.01,6),(10,26,10,30,.9,.9,-.01,6)])]
    F['amm']=[render([(x,24,x,31,1.5,1.5,.6 if i%2 else 1.1,i%2) for i,x in enumerate((5,8,11,14))])]
    F['key']=[render([(7,24,7,24,3.4,3.4,-1.),(7,24,7,24,1.5,1.5,-.01,5),(10,24,17,24,.9,.9,-1.),(15,24,15,28,.8,.8,-1.),(17,24,17,27,.8,.8,-1.)])]
    F['arm']=[render([(6,23,8,30,3.2,2.6,.95),(14,23,12,30,3.2,2.6,.95),(10,25,10,30,3,2.6,.75)])]
    F['bar']=[render([(10,14,10,30,6.4,6.4,.62),(4.5,17,15.5,17,.7,.7,-.8,8),(4.5,26,15.5,26,.7,.7,-.8,8),(10,10.5,10,10.5,4.5,3,-.3,7)])]
    F['fir']=[render([(10,16.5,10,16.5,7,7,-.5),(10,16.5,10,16.5,4.2,4.2,-1.,5)],out=0)]
    ex=[(10+7*math.cos(a)*q,16+11*math.sin(a)*q,10+3*math.cos(a),16+5*math.sin(a),2.2,3.2,-(1. if i%2 else .42),i%3) for i,(a,q) in enumerate((k*.785,1 if k%2 else .7) for k in range(8))]
    F['exp']=[render(ex+[(10,16,10,16,4,4,-1.,5)],out=0)]
    return F
def gun():
    """the shotgun as seen by its owner: 26 x 9 cells, three frames: rest, flash, pump"""
    W,H,w,h=26.,21.6,26,9
    def g(k,f):
        B=[]
        if f: B+=[(13,3.2,13,3.2,3.6,3.6,-1.,1)]+[(13,3.5,13+7*math.cos(a),3.5+4.2*math.sin(a),1.6,.4,-1.,0) for a in [q*.7-3.4 for q in range(6)]]
        B+=[(11.6,6+k,10.6,26,1.5,2.2,.9,2),(14.4,6+k,15.4,26,1.5,2.2,.55,2)]
        p=2*k
        B+=[(13,12.5+p,13,16.5+p,3.4,3.8,.42,5),(3,27,8.4,17+p,3.6,2.6,1.0,7),(8.4,17+p,10.4,14.5+p,2.6,1.9,1.2,8),(24,27,18.4,19,3.6,2.6,1.0,7),(18.4,19,16.6,17.5,2.4,1.9,1.2,8)]
        return render(B,w,h,W,H,out=1)
    return [g(0,0),g(0,1),g(2.5,0)]
QUAD=[0x20,0x7e,0x7c,0xe2,0x7b,0x61,0xff,0xec,0x6c,0x7f,0xe1,0xfb,0x62,0xfc,0xfe,0xa0]   # bits: 1 top left, 2 top right, 4 bottom left, 8 bottom right
def quads(rows):
    h=len(rows)//2*2; w=max(map(len,rows)); w+=w&1; b=[[c not in ' .' for c in r.ljust(w)] for r in rows]
    return [[QUAD[b[y][x]|b[y][x+1]<<1|b[y+1][x]<<2|b[y+1][x+1]<<3] for x in range(0,w,2)] for y in range(0,h,2)]
DIG=["####.|##.##|##.##|##.##|##.##|####.","..##.|.###.|..##.|..##.|..##.|.####","####.|...##|.###.|##...|##...|#####","####.|...##|.###.|...##|...##|####.",
 "##.##|##.##|#####|...##|...##|...##","#####|##...|####.|...##|...##|####.",".###.|##...|####.|##.##|##.##|.###.","#####|...##|..##.|..##.|.##..|.##..",
 ".###.|##.##|.###.|##.##|##.##|.###.",".###.|##.##|.####|...##|...##|.###.",".....|.....|.....|.....|.....|.....","##..#|...#.|..#..|.#...|#..##|....."]
def digits(): return [quads(d.replace('|','.|').split('|')) for d in DIG]
FACE=[   # 16 x 6 dots: healthy, hurt, badly hurt, dead, grin
 "  ############  | ##############| ##  ####  ####| ##############| ####......####|  ############  ",
 "  ############  | ###.##########| ##  ####  ####| #######.######| #####....#####|  ####.#######  ",
 "  ##.###.#####  | #.##.####.####| ##.#.##  ##.##| ####.#..######| #####.###.####|  ###.####.###  ",
 "                |  ############  | ##.#.##.#.####| ###.####.#####| ####......####|  ############  ",
 "  ############  | ##############| ##  ####  ####| ##############| ##..........##|  ####....####  "]
def faces(): return [quads(f.split('|')) for f in FACE]
def logo(W=160,H=22):
    """four slanted block letters, drawn at W x H dots, two by two to a cell"""
    g=[[' ']*W for _ in range(H)]
    def inside(L,x,y):       # one letter, x 0..34, y 0..21
        if L=='D': return 0<=x<33-max(0,(5-y))*1.6-max(0,(y-14))*1.9 and not(9<=x<23 and 5<=y<15) 
        if L=='O': return max(0,5-y)*1.6+max(0,y-14)*1.4<=x<34-max(0,5-y)*1.6-max(0,y-14)*1.4 and not(10<=x<24 and 5<=y<15)
        if L=='M':
            d=abs(x-17); return (d>8.5 or (y<d*1.0*-1+17 and y>8-d*.9) ) and d<=17.5 and not(d>8.5 and y>21-(17.5-d)*1.0 and 0)
    for i,(L,ox) in enumerate((('D',6),('O',43),('O',81),('M',119))):
        for y in range(H):
            for x in range(W):
                u=(x+.5)*160/W-.5-ox; v=(y+.5)*22/H-.5
                if 0<=u<=35 and inside(L,u,v): g[y][x]='#'
    for y in range(H):            # a crack of darkness through the metal
        for x in range(W):
            if y==round((12.5+1.2*math.sin(x*160/W*.35))*H/22-.5): g[y][x]=' '
    return quads([''.join(r) for r in g])
if __name__=='__main__':
    import subprocess,sys
    from t import GL
    F=sprites(); L=[f for v in F.values() for f in v]; cv=[[0x20]*150 for _ in range(16*3+12+12)]
    def put(c,r0,c0):
        for r,row in enumerate(c):
            for x,v in enumerate(row):
                if v: cv[r0+r][c0+x]=v
    for i,f in enumerate(L): put(f,1+16*(i//6),1+22*(i%6))
    for i,f in enumerate(gun()): put(f,49,1+28*i)
    for i,f in enumerate(faces()): put(f,49,86+9*i)
    for i,f in enumerate(digits()): put(f,54,86+4*i-(0 if i<11 else 0))
    put(logo(),60,1)
    o=bytearray()
    for r in cv:
        for y in range(8):
            for c in r: o+=GL[c][y*8:y*8+8]
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'{150*8}x{len(cv)*8}','-i','-','-vf',f'scale=1200:{int(len(cv)*8*2.0)}:flags=neighbor',sys.argv[1]],stdin=subprocess.PIPE); p.communicate(bytes(o))
