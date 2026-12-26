"""The level: convex sectors, heights in units (1 unit = 8 height steps). Portals are found from shared edges."""
import math
B=4                       # everything is lifted so that floors stay positive
def rect(x0,y0,x1,y1): return [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]
def octa(x0,y0,x1,y1,c): return [(x0+c,y0),(x1-c,y0),(x1,y0+c),(x1,y1-c),(x1-c,y1),(x0+c,y1),(x0,y1-c),(x0,y0+c)]
# name: polygon (clockwise, y down), floor, ceiling, light 0..3, texture, floor char, ceiling char, kind
TILE,BRICK,PANEL,DOOR=range(4)
PLAIN,DOORK,LOCKED,NUKE,EXIT,SECRET=range(6)
DOT,BLANK,NUK,SKY=0x2e,0x20,0x3a,0x20
S=[]; NAME={}
def sec(n,p,f,c,l=2,t=TILE,fc=DOT,cc=BLANK,k=PLAIN): NAME[n]=len(S); S.append(dict(n=n,p=p,f=round((f+B)*8),c=round((c+B)*8),l=l,t=t,fc=fc,cc=cc,k=k))
sec('start',octa(20,104,56,140,8),0,11,3,PANEL)
sec('d1',rect(56,118,59,126),0,0,3,DOOR,k=DOORK)
sec('hallN',[(59,96),(115,96),(93,116),(81,116)],0,15,2)
sec('hallE',[(115,96),(115,148),(93,128),(93,116)],0,15,2)
sec('hallS',[(115,148),(59,148),(81,128),(93,128)],0,15,2)
sec('hallW',[(59,148),(59,96),(81,116),(81,128)],0,15,2)
for i in range(4): sec(f'st{i}',rect(82,92-4*i,92,96-4*i),1.5*(i+1),15,3,BRICK)
sec('gal',rect(60,56,114,80),7.5,17,2,BRICK)
sec('win1',rect(64,80,76,96),9,14,3,BRICK)
sec('win2',rect(98,80,110,96),9,14,3,BRICK)
sec('court',[(16,50),(52,50),(60,58),(60,78),(52,86),(16,86)],5,25,3,BRICK,cc=SKY)
sec('win3',rect(34,86,42,104),6,10,3,BRICK)
sec('p1',[(114,62),(130,62),(126,72),(114,72)],6,14,1,PANEL)
sec('p2',[(130,62),(150,82),(143,89),(126,72)],4.5,13,1,PANEL)
sec('walk',[(150,82),(190,82),(190,94),(143,94),(143,89)],3,16,2)
sec('pool',rect(143,94,190,120),-1,16,2,fc=NUK,k=NUKE)
sec('ledge',rect(143,120,190,130),0,16,2)
sec('c1',rect(129,122,143,130),2,10,1,PANEL)
sec('c2',rect(115,122,129,130),4,12,1,PANEL)
sec('d3',rect(83,148,91,151),0,0,3,DOOR,k=LOCKED)
sec('ante',rect(79,151,95,165),0,9,1,PANEL)
sec('arena',octa(60,165,114,215,12),-2,20,3,BRICK)
sec('d4',rect(57,186,60,194),-2,-2,3,DOOR,k=DOORK)
sec('exit',rect(40,180,57,200),-2,8,3,PANEL,k=EXIT)
sec('d5',rect(34,140,42,143),0,0,3,PANEL,k=SECRET)
sec('secret',rect(28,143,48,156),0,8,3,BRICK)
# things: type, x, y
IMP,SOL,BOSS,MED,AMM,KEY,ARM,BAR=range(1,9)
THINGS=[(SOL,70,104),(SOL,107,142),(IMP,70,64),(SOL,105,70),(IMP,28,66),(SOL,172,88),(IMP,182,125),(IMP,136,126),(SOL,87,160),
 (BOSS,87,205),(IMP,68,182),(IMP,105,182),(IMP,112,102),
 (BAR,64,143),(BAR,97,132),(BAR,186,85),(BAR,72,205),(BAR,102,205),(BAR,108,60),
 (AMM,50,110),(AMM,110,76),(AMM,150,125),(AMM,66,176),(AMM,32,147),(AMM,44,147),(AMM,83,155),(AMM,20,80),
 (MED,63,100),(MED,64,60),(MED,135,76),(MED,108,204),(MED,38,153),(MED,91,162),(ARM,21,55),(KEY,186,127)]
def cross(a,b,c): return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def build():
    pts={p for s in S for p in s['p']}
    for s in S:                                   # check convexity, split edges at foreign vertices
        P=s['p']; n=len(P)
        for i in range(n): assert cross(P[i],P[(i+1)%n],P[(i+2)%n])>0,(s['n'],P[i])
        q=[]
        for i in range(n):
            a,b=P[i],P[(i+1)%n]
            on=[c for c in pts if c not in(a,b) and cross(a,b,c)==0 and min(a[0],b[0])<=c[0]<=max(a[0],b[0]) and min(a[1],b[1])<=c[1]<=max(a[1],b[1])]
            q+=[a]+sorted(on,key=lambda c:(c[0]-a[0])**2+(c[1]-a[1])**2)
        s['q']=q
    vs=sorted({p for s in S for p in s['q']}); vi={p:i for i,p in enumerate(vs)}
    edge={}
    for i,s in enumerate(S):
        q=s['q']
        for j in range(len(q)):
            k=(q[j],q[(j+1)%len(q)]); assert k not in edge,k; edge[k]=i
    W=[]
    for s in S:
        s['w0']=len(W); q=s['q']
        for j in range(len(q)):
            a,b=q[j],q[(j+1)%len(q)]; nb=edge.get((b,a),255)
            L=math.dist(a,b); nx,ny=-(b[1]-a[1])/L,(b[0]-a[0])/L      # inward normal
            lit=round(1.0*(abs(nx)>.9)+.5*(.1<abs(nx)<=.9))           # walls facing east/west are brighter
            k=S[nb]['k'] if nb<255 else 0
            sw=s['k']==EXIT and nb==255 and a[0]==b[0]==min(p[0] for p in s['p'])
            W.append(dict(a=vi[a],b=vi[b],n=nb,nx=nx,ny=ny,sw=sw,t=DOOR if k in(DOORK,LOCKED) or sw else s['t'],lit=s['l']+lit,s=s['n']))
        s['w1']=len(W)
    assert len(vs)<=128 and len(W)<=255,(len(vs),len(W))
    return vs,W
def where(x,y):
    for i,s in enumerate(S):
        P=s['p']; n=len(P)
        if all(cross(P[j],P[(j+1)%n],(x,y))>0 for j in range(n)): return i
    raise Exception(('nowhere',x,y))
if __name__=='__main__':
    vs,W=build(); print(len(S),'sectors',len(vs),'vertices',len(W),'walls',sum(w['n']<255 for w in W)//2,'portals')
    # overlap check on a half-unit grid
    for x in range(10,200):
        for y in range(40,220):
            c=[s['n'] for s in S if all(cross(s['p'][j],s['p'][(j+1)%len(s['p'])],(x+.37,y+.41))>0 for j in range(len(s['p'])))]
            assert len(c)<2,(x,y,c)
    seen={0}; q=[0]
    while q:
        i=q.pop()
        for w in W[S[i]['w0']:S[i]['w1']]:
            if w['n']<255 and w['n'] not in seen: seen.add(w['n']); q.append(w['n'])
    print('reachable',len(seen))
