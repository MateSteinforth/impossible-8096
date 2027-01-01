"""The monsters in front of their black edge, drawn for every height from 2 to 8 rows: shapes first, then the ROM characters that come closest.
The head exists twice: with whole characters, and with two per cell, for the one that gets its lower halves from the interrupt."""
import math,functools
CG=None
def glyphs():
    global CG
    if CG is None:
        import t; CG=[[[t.GL[c][y*8+x]//255 for x in range(8)] for y in range(8)] for c in range(256)]
    return CG
SIZE={2:4,3:5,4:6,5:7,6:9,8:11}                          # rows: columns
HEAD={2:.62,3:.56,4:.50,5:.46,6:.43,7:.41,8:.40}          # how much of the height is head
def seg(x,y,x0,y0,x1,y1):
    dx,dy=x1-x0,y1-y0; L=dx*dx+dy*dy; q=max(0,min(1,((x-x0)*dx+(y-y0)*dy)/L)) if L else 0; return math.hypot(x-x0-q*dx,y-y0-q*dy),q
def limb(u,v,p,r,k=1.5):          # a chain of points, width r. v counts k times as much as u (a figure is higher than wide)
    return any(seg(u,v*k,a[0],a[1]*k,b[0],b[1]*k)[0]<r for a,b in zip(p,p[1:]))
# proportions: share of the head, its width, distance, width and height of the eyes, their slant, horns: how far out, how low; shift in cells
BASE=dict(demon=dict(b=None,hw=.50,eg=.235,ew=.14,eh=.11,es=.5,hx=.66,hy=.36,dx=0,dy=0),guard=dict(b=None,hw=.44,eg=.16,ew=.085,eh=.07,es=0,hx=.52,hy=.50,dx=0,dy=0))
def demon(u,v,n,pose,p):
    """u -1..1, v 0..1; 1 bright, .5 grey, 0 black, None: nothing"""
    b=p['b'] or HEAD[n]; w=v/b
    for s in(-1,1):                                         # horns: out, then up
        d,q=seg(u,v*1.5,s*.34,b*.60,s*p['hx'],b*p['hy'])
        if d<.12-.03*q: return 1
        d,q=seg(u,v*1.5,s*p['hx'],b*p['hy'],s*(p['hx']-.06),0)
        if d<.09*(1-q*.85): return 1
    a=p['hw']-.20*max(0,w-.55)/.45 if w<1 else 0
    if b*.20<v<b*1.0 and abs(u)<a*(1 if w>.34 else .80):
        e=abs(u)-p['eg']; y=w-.50                           # eyes: slanted, the inner end lower
        if abs(e)<p['ew'] and abs(y+e*p['es'])<p['eh']: return 0
        if n>4 and abs(u)<.25 and .745<w<.885: return 0
        return 1
    if b*.9<v<b*1.05 and abs(u)<.22: return 1
    A={0:[((.42,b+.06),(.74,b+.17),(.80,b+.36))]*2,1:[((.42,b+.06),(.74,b+.17),(.80,b+.36))]*2,
       2:[((.42,b+.06),(.80,b+.04),(.84,b-.26)),((.42,b+.06),(.74,b+.17),(.80,b+.36))],3:[((.42,b+.06),(.80,b+.04),(.88,b-.16))]*2}[pose]
    for s,l in((-1,A[0]),(1,A[1])):
        q=l[-1]
        if math.hypot(u*s-q[0],(v-q[1])*1.5)<.13: return 1       # claws
        if pose==2 and s<0 and math.hypot(u*s-q[0],(v-q[1]+.05)*1.5)<.20: return 1       # a fireball in the hand
        if limb(u*s,v,l,.10): return .5
    if b<v<.74 and abs(u)<.44-(v-b)*.5: return .5
    f=.10 if pose==0 else -.10 if pose==1 else 0
    for s in(-1,1):
        h=.97-(.07 if s*f>0 else 0)
        if limb(u,v,((s*.18,.70),(s*.30+f*.3,h)),.12): return .5
    return None
def guard(u,v,n,pose,p):
    b=p['b'] or HEAD[n]*.92; w=v/b
    x,y=u/p['hw'],(w-.52)/.52
    if w<p['hy']+.08 and x*x+y*y<1: return 1                # helmet
    if p['hy']<w<p['hy']+.12 and abs(u)<p['hx']: return 1   # its brim
    if p['hy']+.12<=w<.84 and abs(u)<.38: return 1 if abs(abs(u)-p['eg'])<p['ew'] and abs(w-p['hy']-.23)<p['eh'] or abs(u)>.30 else 0      # two eyes in the shade
    if .84<=w<1.02 and abs(u)<.30: return 1
    g=b+.20
    if pose<2:                                              # gun across the chest
        d,q=seg(u,v*1.5,-.80,(g-.13)*1.5,.55,(g+.10)*1.5)
        if d<.075: return 1
        if d<.14: return 0
    else:                                                   # aiming: a black muzzle, or a flash
        r=math.hypot(u,(v-g)*1.5)
        if pose==3:
            a=math.atan2((v-g)*1.5,u)
            if r<.26+.20*(math.cos(a*6)>.2): return 1
        elif r<.10: return 0
        elif r<.21: return 1
        elif r<.28: return 0
    for s in(-1,1):
        l=((.44,b+.08),(.66,b+.22),(.40 if s>0 else .50,b+.30)) if pose<2 else ((.44,b+.08),(.60,b+.22),(.16,g+.02))
        if limb(u*s,v,l,.11): return 1
    if b<v<.72 and abs(u)<.46-(v-b)*.25: return .5
    f=.10 if pose==0 else -.10 if pose==1 else 0
    for s in(-1,1):
        h=.97-(.07 if s*f>0 else 0)
        if limb(u,v,((s*.19,.70),(s*.26+f*.3,h)),.12): return 1 if v>.90 else .5
    return None
TUNED={   # (kind, rows, 0 whole characters or 1 two to a cell): proportions, found by tune.py
 ('demon',2,0):dict(b=0.694,hw=0.514,eg=0.314,ew=0.090,eh=0.168,es=0.506,hx=0.569,hy=0.257,dy=0.243),
 ('demon',2,1):dict(b=0.567,hw=0.530,eg=0.287,ew=0.109,eh=0.115,es=0.640,hx=0.591,hy=0.445,dy=0.127),
 ('demon',3,0):dict(b=0.593,hw=0.492,eg=0.248,ew=0.139,eh=0.090,es=0.976,hx=0.737,hy=0.460,dy=0.250),
 ('demon',3,1):dict(b=0.627,hw=0.600,eg=0.319,ew=0.128,eh=0.100,es=0.967,hx=0.698,hy=0.313,dy=0.250),
 ('demon',4,0):dict(b=0.451,hw=0.576,eg=0.336,ew=0.114,eh=0.111,es=0.000,hx=0.766,hy=0.453,dy=0.250),
 ('demon',4,1):dict(b=0.476,hw=0.548,eg=0.324,ew=0.105,eh=0.123,es=0.941,hx=0.639,hy=0.369,dy=0.233),
 ('demon',5,0):dict(b=0.494,hw=0.565,eg=0.340,ew=0.106,eh=0.119,es=0.237,hx=0.628,hy=0.311,dy=0.152),
 ('demon',5,1):dict(b=0.507,hw=0.590,eg=0.287,ew=0.148,eh=0.090,es=0.042,hx=0.701,hy=0.342,dy=0.124),
 ('demon',6,0):dict(b=0.405,hw=0.506,eg=0.261,ew=0.145,eh=0.137,es=1.000,hx=0.682,hy=0.460,dy=-0.131),
 ('demon',6,1):dict(b=0.462,hw=0.596,eg=0.273,ew=0.165,eh=0.095,es=0.512,hx=0.647,hy=0.460,dy=0.214),
 ('demon',8,0):dict(b=0.430,hw=0.600,eg=0.284,ew=0.190,eh=0.159,es=1.000,hx=0.739,hy=0.293,dy=0.203),
 ('guard',2,0):dict(b=0.647,hw=0.469,eg=0.145,ew=0.066,eh=0.050,hx=0.540,hy=0.559,dy=-0.190),
 ('guard',2,1):dict(b=0.630,hw=0.385,eg=0.165,ew=0.067,eh=0.053,hx=0.482,hy=0.560,dy=0.200),
 ('guard',3,0):dict(b=0.582,hw=0.529,eg=0.182,ew=0.095,eh=0.100,hx=0.608,hy=0.519,dy=0.197),
 ('guard',3,1):dict(b=0.583,hw=0.380,eg=0.211,ew=0.078,eh=0.093,hx=0.490,hy=0.541,dy=0.200),
 ('guard',4,0):dict(b=0.512,hw=0.540,eg=0.177,ew=0.110,eh=0.100,hx=0.648,hy=0.508,dy=-0.125),
 ('guard',4,1):dict(b=0.529,hw=0.508,eg=0.175,ew=0.110,eh=0.100,hx=0.673,hy=0.549,dy=-0.174),
 ('guard',5,0):dict(b=0.474,hw=0.395,eg=0.208,ew=0.075,eh=0.100,hx=0.668,hy=0.558,dy=0.121),
 ('guard',5,1):dict(b=0.463,hw=0.387,eg=0.215,ew=0.071,eh=0.096,hx=0.715,hy=0.539,dy=0.107),
 ('guard',6,0):dict(b=0.455,hw=0.386,eg=0.196,ew=0.082,eh=0.098,hx=0.509,hy=0.533,dy=0.200),
 ('guard',6,1):dict(b=0.455,hw=0.404,eg=0.196,ew=0.086,eh=0.100,hx=0.557,hy=0.534,dy=0.200),
 ('guard',8,0):dict(b=0.401,hw=0.444,eg=0.189,ew=0.098,eh=0.100,hx=0.626,hy=0.560,dy=-0.200),
}
KIND=dict(demon=demon,guard=guard)
def draw(kind,n,pose,p,rows=None,ss=3):
    w=SIZE[n]; o=[]; K=KIND[kind]; dx=p['dx']*2/w; dy=p['dy']/n
    for y in range((rows or n)*8):
        r=[]
        for x in range(w*8):
            a=[K((x+(i+.5)/ss)/(w*8)*2-1-dx,(y+(j+.5)/ss)/(n*8)-dy,n,pose,p) for i in range(ss) for j in range(ss)]; c=sum(q is not None for q in a)
            r.append((sum(q or 0 for q in a)/ss/ss,c*3>=ss*ss))
        o.append(r)
    return o
@functools.lru_cache(None)
def target(kind,n,pose,split=0): return draw(kind,n,pose,{**BASE[kind],**TUNED.get((kind,n,split if n<8 else 0),{})})
BAD=set(range(1,27))|set(range(48,58))|{0,28,30,31,33,34,35,36,37,38,40,41,42,43,44,45,46,47,58,59,60,61,62,63,65,83,88,90,81,87}
ALLOW=[c for c in range(256) if c&127 not in BAD]
def feats(p,h):
    o=[v*(.8 if h==4 else .45) for r in p for v in r]           # stray pixels count more in halves
    for w,g,k in((2,2,1.6),(4,2,1.3),(4,4,1.6),(8,4,1.1)):
        for y in range(0,h-g+1,g):
            for x in range(0,8,w): o.append(sum(p[y+j][x+i] for j in range(g) for i in range(w))/(w*g)*k*(w*g)**.5*.7)
    return o
C={}
def best(T,y,x,a,h):
    G=glyphs()
    if (a,h) not in C: C[a,h]=[(feats([G[c][l] for l in range(a,a+h)],h),c) for c in (ALLOW if h>4 else range(256))]
    q=feats([[T[y+a+j][x+i][0] for i in range(8)] for j in range(h)],h); return min(C[a,h],key=lambda f:sum((m-n)**2 for m,n in zip(q,f[0])))[1]
MI={}
def mirrors(a,h):
    if (a,h) not in MI:
        G=glyphs(); O=MI[a,h]=[]; F={c:f for f,c in C[a,h]}
        for c in F:
            e,d=min((sum(G[c][l][x]!=G[d][l][7-x] for l in range(a,a+h) for x in range(8)),d) for d in F)
            if e<=h//2: O.append((F[c],F[d],c,d))
    return MI[a,h]
def cells(T,r,cols,w,a,h):
    """one row of characters for the columns cols of a figure w wide"""
    y=r*8; W=w*8; o={}
    for c in cols:
        if c in o: continue
        m=w-1-c; o[c]=best(T,y,c*8,a,h)
        if m in cols and m!=c and all(abs(T[y+a+j][c*8+i][0]-T[y+a+j][W-1-c*8-i][0])<.12 for j in range(h) for i in range(8)):
            q,p=[feats([[T[y+a+j][x*8+i][0] for i in range(8)] for j in range(h)],h) for x in(c,m)]
            o[c],o[m]=min(mirrors(a,h),key=lambda f:sum((i-k)**2 for i,k in zip(q,f[0]))+sum((i-k)**2 for i,k in zip(p,f[1])))[2:]
    return [o[c] for c in cols]
@functools.lru_cache(None)
def figure(kind,n,pose):
    """rows of characters, 0 where nothing is"""
    T=target(kind,n,pose); w=SIZE[n]; Z=target(kind,n,0); z=figure(kind,n,0) if pose else None
    same=lambda r,c: z and all(Z[r*8+j][c*8:c*8+8]==T[r*8+j][c*8:c*8+8] for j in range(8))
    return [[z[r][c] if same(r,c) else v if sum(T[r*8+j][c*8+i][1] for i in range(8) for j in range(8))>3 else 0 for c,v in enumerate(cells(T,r,range(w),w,0,8))] for r in range(n)]
@functools.lru_cache(None)
def head(kind,n,pose=0):
    """(first column, [upper halves], [lower halves]) of the rows of the head"""
    T=target(kind,n,pose,1); w=SIZE[n]; R=max(1,min(3,math.ceil(HEAD[n]*(1 if kind=='demon' else .92)*n-.3))); c0={5:1,6:2,8:3}.get(n,0); c1=w-c0
    return c0,[cells(T,r,range(c0,c1),w,0,4) for r in range(R)],[cells(T,r,range(c0,c1),w,4,4) for r in range(R)]
BIG={'demon':dict(b=.46,hx=.62,hy=.30,eh=.12,ew=.13,es=.6),'guard':dict(b=.37,ew=.07,eg=.17,eh=.09,hx=.56)}
RAMP=[(0.0,0x20),(.16,0x3a),(.45,0x66),(.80,0xa0)]
def big(kind,pose,w=20,h=14,fall=0):
    """the picture for everything above 8 rows: four shades, scaled by the game"""
    K=KIND[kind]; p={**BASE[kind],**BIG[kind]}; o=[]
    for r in range(h):
        row=[]
        for c in range(w):
            a=[K(((c+(i+.5)/4)/w*2-1)/(1+.3*fall),1-(1-(r+(j+.5)/4)/h)/(1-.8*fall),8,pose,p) for i in range(4) for j in range(4)]; on=[v for v in a if v is not None]
            row.append(min(RAMP,key=lambda q:abs(q[0]-sum(on)/len(on)))[1] if len(on)>=7 else 0)
        o.append(row)
    return [[0x20 if not v and any(0<=c+d<w and r[c+d] for d in(-1,1)) else v for c,v in enumerate(r)] for r in o]
MERGE=10                                                    # rows that differ in so few pixels are stored once
@functools.lru_cache(None)
def rows(kind,n,merge=MERGE):
    """(different rows, for each pose which row is where)"""
    G=glyphs(); U=[]; I=[]
    far=lambda a,b: 999 if [bool(x) for x in a]!=[bool(x) for x in b] else sum(G[x][j][i]!=G[y][j][i] for x,y in zip(a,b) if x for j in range(8) for i in range(8))
    for p in range(4):
        L=[]
        for r in figure(kind,n,p):
            k=min(range(len(U)),key=lambda k:far(U[k],r),default=None)
            if k is None or far(U[k],r)>merge: U.append(r); k=len(U)-1
            L.append(k)
        I.append(L)
    return (U,I) if (len(U)-1)*SIZE[n]<256 else rows(kind,n,merge+2)
def pixels(kind,n,pose,split):
    G=glyphs(); F=figure(kind,n,pose); P=[[None]*(SIZE[n]*8) for _ in range(n*8)]
    for r in range(n):
        for c in range(SIZE[n]):
            if F[r][c]:
                for j in range(8): P[r*8+j][c*8:c*8+8]=G[F[r][c]][j]
    if split:
        c0,U,L=head(kind,n,pose)
        for r,(a,b) in enumerate(zip(U,L)):
            for i,(x,y) in enumerate(zip(a,b)):
                if F[r][c0+i]:
                    for j in range(8): P[r*8+j][(c0+i)*8:(c0+i)*8+8]=G[x if j<4 else y][j]
    return P
POSE=sum(SIZE)                                              # bytes in the list of one pose
def tables():
    """for the game: rows of each (kind, size), lists of row offsets, and the heads in halves, six columns wide"""
    R={}; L=[]; U=[]; W=[]; HR=[0]*16; HO=[0]*16
    for k,kind in enumerate(KIND):
        for n in SIZE: R[k*8+n-1]=[v for r in rows(kind,n)[0] for v in r]
        for p in range(4):
            for n in SIZE: L+=[i*SIZE[n] for i in rows(kind,n)[1][p]]
        for n in SIZE:
            c0,a,b=head(kind,n); HR[k*8+n-1]=len(a); HO[k*8+n-1]=len(U)
            for x,y in zip(a,b): U+=x+[0]*(6-len(x)); W+=y+[0]*(6-len(y))
    return R,L,U,W,HR,HO
def zoom(fn,sizes=(2,3,4,5,6,8)):
    """a picture of both kinds in all sizes: with whole characters, with two to a cell in the head, and what they are to look like (needs ffmpeg)"""
    import subprocess
    W=(sum(SIZE[n] for n in sizes)+len(sizes)*2)*8; M=[]
    for k in KIND:
        for kind in(0,1,2):
            B=[[0]*W for _ in range(8*8)]; x=8
            for n in sizes:
                P=pixels(k,n,0,kind==1) if kind<2 else [[(1 if v>.75 else (i//2+j//1)%2 if v>.3 else 0) if on else None for i,(v,on) in enumerate(r)] for j,r in enumerate(target(k,n,0))]
                for y,l in enumerate(P[:60]):
                    for i,v in enumerate(l):
                        if v: B[2+y][x+i]=v
                x+=(SIZE[n]+2)*8
            M+=B
    o=b''.join(bytes(255*v for v in r) for r in M); h=len(M)
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'{W}x{h}','-i','-','-vf',f"format=rgb24,lutrgb=r='val*0.40':g='val*0.84':b='val*0.27',scale={W*3}:{h*6}:flags=neighbor",'-frames:v','1',fn],stdin=subprocess.PIPE); p.communicate(o)
if __name__=='__main__':
    import sys; zoom(sys.argv[1])
