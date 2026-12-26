"""plays the level with nothing but key presses, from start to exit"""
import sys,math,collections
from t import *; import level
SHOTS=sys.argv[1] if len(sys.argv)>1 else None; GOD='god' in sys.argv
vs,W=level.build(); S=level.S; N={s['n']:i for i,s in enumerate(S)}
HZ=1e6/20032      # the 8096 in VICE draws 50 pictures a second
P=Pet(label='title'); P.brk('main'); P.wr('inj',64); P.go(); P.wr('inj',0)
def mid(w): a,b=vs[w['a']],vs[w['b']]; return ((a[0]+b[0])/2,(a[1]+b[1])/2)
def path(a,b,key):
    prev={a:None}; q=collections.deque([a])
    while q:
        i=q.popleft()
        if i==b: break
        for w in W[S[i]['w0']:S[i]['w1']]:
            j=w['n']
            if j==255 or j in prev or S[j]['k']==level.SECRET: continue
            if S[j]['k']==level.LOCKED and not key: continue
            if S[j]['k'] not in(1,2) and S[i]['k'] not in (1,2) and (S[j]['f']-S[i]['f']>20 or S[j]['c']-max(S[i]['f'],S[j]['f'])<48): continue
            prev[j]=(i,w); q.append(j)
    r=[]; i=b
    while prev[i]: r.append((prev[i][1],i)); i=prev[i][0]
    return r[::-1]
frames=0; ticks=0; lt=P['tick']; worst=0; shots=0
def st():
    d=P.rd('pxl',7); return d[1]+d[0]/256,d[3]+d[2]/256,d[4],P['ang']
def step(k):
    global frames,ticks,lt,worst,shots
    P.wr('inj',k); P.go(); frames+=1; t=P['tick']; dt=(t-lt)&255; lt=t; ticks+=dt; worst=max(worst,dt)
    if GOD: P.wr('health',100)
    if P['health']==0: raise SystemExit(f'died after {ticks/HZ:.0f}s in {S[P["psec"]]["n"]}, kills {P["kills"]}')
    if SHOTS and frames%40==0 and shots<16: P.shot(f'{SHOTS}/b{shots}.png'); shots+=1
def seek(tx,ty,near=2.,stop=None,limit=260):
    for _ in range(limit):
        x,y,s,a=st()
        if stop is not None and s==stop: return True
        if math.dist((x,y),(tx,ty))<near: return True
        # a monster in view goes first
        tg=P['tgt']; k=0; vis=[]
        T=P.rd('ttyp',44); Z=P.rd('tst',44); V=P.rd('tvis',44); X=P.rd('txh',44); Y=P.rd('tyh',44); f=P['frame']
        for i in range(44):
            if T[i] in(1,2,3) and 1<=Z[i]<4 and V[i]==f and P['ammo']: vis.append((math.dist((X[i],Y[i]),(x,y)),i))
        if vis and min(vis)[0]<34: i=min(vis)[1]; gx,gy=X[i]+.5,Y[i]+.5; fight=True
        else: gx,gy=tx,ty; fight=False
        want=math.atan2(gy-y,gx-x)*128/math.pi; d=(want-a+128)%256-128
        if abs(d)>5: k|=8 if d>0 else 4
        if fight:
            if tg!=255 and abs(d)<12: k|=64
            k|=32 if frames//8%2 else 16
        elif abs(d)<30: k|=1
        step(k)
    return False
def go(name,x=None,y=None):
    for n in range(40):
        s=st()[2]; r=path(s,N[name],P['key'])
        if not r: break
        w,j=r[0]; m=mid(w); nx,ny=w['nx'],w['ny']
        if S[j]['k'] in(1,2) and P.rd(P.l['SC']+j)[0]<S[j]['f']+48:
            seek(m[0]+nx*4,m[1]+ny*4,1.6); a=math.atan2(-ny,-nx)*128/math.pi
            for _ in range(30):
                d=(a-st()[3]+128)%256-128
                if abs(d)<6: break
                step(8 if d>0 else 4)
            step(128); step(0)
            for _ in range(20):
                if P.rd(P.l['SC']+j)[0]>=S[j]['f']+48: break
                step(0)
            else: print('   door stuck',S[j]['n'])
        else: seek(m[0]-nx*2.2,m[1]-ny*2.2,1.2,stop=j)
    if x: seek(x,y,1.8)
    s=st(); print(f'{ticks/HZ:5.0f}s at {S[s[2]]["n"]:6} ({s[0]:.0f},{s[1]:.0f}) want {name:6} health {P["health"]} armor {P["armor"]} ammo {P["ammo"]} key {P["key"]} kills {P["kills"]}',flush=True)
    return S[s[2]]['n']==name
try:
    go('hallW',63,100); go('hallE',108,125); go('gal',64,62); go('court',21,56); go('gal',109,75); go('p1'); go('p2',134,76); go('walk',160,88); go('ledge',186,126); go('ledge',150,125); go('c2'); go('hallS',87,143); go('ante',84,156)
    go('arena',87,176); go('arena',107,203); go('arena',67,176); go('exit',45,190)
    for _ in range(30):
        d=(128-st()[3]+128)%256-128
        if abs(d)<6: break
        step(8 if d>0 else 4)
    seek(43,190,1.2); P.wr('inj',128); P.cpv=P.brk('victory')
    for _ in range(6):
        P.go()
        if P['won']: print('EXIT REACHED, kills',P['kills'],'of',P.l['NMON'],f'time {P["mins"]}:{P["secs"]:02d}'); break
    P.wr('inj',0)
    print('frames',frames,'average %.1f fps, slowest frame %d ticks'%(frames*HZ/ticks,worst))
finally: P.close()
