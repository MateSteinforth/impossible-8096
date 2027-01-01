"""All pictures, made here: figures are built from shaded 3D blobs and rendered to PET characters."""
import math,monsters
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
FIRE="""
  ............
 ../########\\..
 .//########\\.
 .//########\\.
 .############.
 .############.
 .############.
 .LL########JJ.
 .LL########JJ.
 ..L########J..
  ............"""
HEAP="""
      ......
    ..%%##%%..
  ..%%%%%%%%%%.."""
def picture(s):
    """drawn by hand, 14 rows from the bottom up or in the middle. # solid, % grey, . black, blank: nothing, / \\ L J corners: cut off at the top left, top right, bottom left, bottom right"""
    L=[r for r in s.split('\n')[1:]]; w=max(len(r.rstrip()) for r in L); m=(TW-w+1)//2; t=TH-len(L) if s is HEAP else (TH-len(L)+1)//2
    o=[[0]*TW for _ in range(TH)]
    for r,row in enumerate(L):
        for c,v in enumerate(row.rstrip()): o[t+r][m+c]={'#':0xa0,'%':0x66,'.':0x20,' ':0,'/':0xe9,'\\':0xdf,'L':0x5f,'J':0x69}[v]
    return o
def sprites():
    F={}
    for n,k in(('imp','demon'),('sol','guard')): F[n]=[monsters.big(k,p) for p in range(4)]+[monsters.big(k,0,fall=f) for f in(.5,1)]
    F['med']=[render([(4,28,16,28,3.6,3.6,1.1),(8,28,12,28,.9,.9,-.01,6),(10,26,10,30,.9,.9,-.01,6)])]
    F['amm']=[render([(x,24,x,31,1.5,1.5,.6 if i%2 else 1.1,i%2) for i,x in enumerate((5,8,11,14))])]
    F['key']=[render([(7,24,7,24,3.4,3.4,-1.),(7,24,7,24,1.5,1.5,-.01,5),(10,24,17,24,.9,.9,-1.),(15,24,15,28,.8,.8,-1.),(17,24,17,27,.8,.8,-1.)])]
    F['arm']=[render([(6,23,8,30,3.2,2.6,.95),(14,23,12,30,3.2,2.6,.95),(10,25,10,30,3,2.6,.75)])]
    F['bar']=[render([(10,14,10,30,6.4,6.4,.62),(4.5,17,15.5,17,.7,.7,-.8,8),(4.5,26,15.5,26,.7,.7,-.8,8),(10,10.5,10,10.5,4.5,3,-.3,7)])]
    F['fir']=[picture(FIRE)]
    for n in('imp','sol'): F[n][5]=picture(HEAP)            # dead: low and dim, so that it is not taken for something that matters
    ex=[(10+7*math.cos(a)*q,16+11*math.sin(a)*q,10+3*math.cos(a),16+5*math.sin(a),2.2,3.2,-(1. if i%2 else .42),i%3) for i,(a,q) in enumerate((k*.785,1 if k%2 else .7) for k in range(8))]
    F['exp']=[render(ex+[(10,16,10,16,4,4,-1.,5)],out=0)]
    return F
QUAD=[0x20,0x7e,0x7c,0xe2,0x7b,0x61,0xff,0xec,0x6c,0x7f,0xe1,0xfb,0x62,0xfc,0xfe,0xa0]   # bits: 1 top left, 2 top right, 4 bottom left, 8 bottom right
if __name__=='__main__':
    import subprocess,sys
    from t import GL
    F=sprites(); L=[f for v in F.values() for f in v]; cv=[[0x20]*150 for _ in range(16*3)]
    def put(c,r0,c0):
        for r,row in enumerate(c):
            for x,v in enumerate(row):
                if v: cv[r0+r][c0+x]=v
    for i,f in enumerate(L): put(f,1+16*(i//6),1+22*(i%6))
    o=bytearray()
    for r in cv:
        for y in range(8):
            for c in r: o+=GL[c][y*8:y*8+8]
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'{150*8}x{len(cv)*8}','-i','-','-vf',f'scale=1200:{int(len(cv)*8*2.0)}:flags=neighbor',sys.argv[1]],stdin=subprocess.PIPE); p.communicate(bytes(o))
