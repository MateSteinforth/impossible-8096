"""random keys from many places; the player, monsters and counters must stay consistent"""
import sys,random; from t import *; import level
seed=int(sys.argv[1]); R=random.Random(seed); vs,W=level.build(); S=level.S; NT=len(level.THINGS)+8
P=Pet(label='title'); P.s.settimeout(6); P.brk('main'); P.wr('inj',64); P.go(); P.wr('inj',0)
if hasattr(P,'zero'): P.zero()          # simulator: count torn pictures from here on, the title writes its texts to both pages
P.wr('key',1); n=0; worst=0; seen=set(); last=None; lt=P['tick']; bad=0; sp0=None; end=time.time()+float(os.environ.get("SECS",48))
def dist(i,x,y):
    p=S[i]['p']; m=9
    for a,b in zip(p,p[1:]+p[:1]):
        L=math.dist(a,b); m=min(m,((b[0]-a[0])*(y-a[1])-(b[1]-a[1])*(x-a[0]))/L)
    return m
import math
try:
    while time.time()<end:
        if n%150==0:
            while 1:
                i=R.randrange(len(S)); p=S[i]['p']; x=int(sum(q[0] for q in p)/len(p)); y=int(sum(q[1] for q in p)/len(p))
                if S[i]['k'] not in(1,2,5): break
            P.wr('pxl',0,x,0,y,i); P.wr('ez',min(255,S[i]['f']+42)); P.wr('ammo',90)
        if n%6==0: k=R.choice([1,1,1,9,5,17,33,65,2,8,4,129,73])
        if P['fwall']==P.l['SWITCH']: k&=127; P.wr('klat',0)
        P.wr('inj',k); P.wr('health',100)
        try: P.go()
        except TimeoutError:
            P.f=P.s.makefile("rb")
            if P["won"]: print('level finished by the random keys'); break
            P.s.settimeout(5) if hasattr(P,'s') else None
            print('NO ANSWER at frame',n,'last keys',k,'state',last); 
            try:
                P.f=P.s.makefile('rwb') if hasattr(P,'s') else P.f
                r=P.req(0x31,b'\0'); print('registers',r); print('won',P['won'],'dead',P['dead'],'sector',P['psec'],'fwall',P['fwall'],'switch',P.l['SWITCH'])
            except Exception as e: print('no monitor',repr(e))
            bad+=1; break
        n+=1
        t=P['tick']; d=(t-lt)&255; lt=t; worst=max(worst,d)
        if P['won']: P.wr('won',0)
        q=P.rd('pxl',5); x,y,s=q[1]+q[0]/256,q[3]+q[2]/256,q[4]; seen.add(s); last=(x,y,s,P['ang'],P['won'],P['fwall'],P['keys'])
        if s>=len(S) or dist(s,x,y)<-.15: bad+=1; print(n,k,P['ang'],'player outside',S[s]['n'] if s<len(S) else s,x,y,dist(s,x,y) if s<len(S) else ''); 
        if n%10==0:
            T=P.rd('ttyp',NT); C=P.rd('tsec',NT); X=P.rd('txh',NT); Y=P.rd('tyh',NT); XL=P.rd('txl',NT); YL=P.rd('tyl',NT); cn=[0]*len(S)
            for i in range(NT):
                if T[i]:
                    cn[C[i]]+=1; e=dist(C[i],X[i]+XL[i]/256,Y[i]+YL[i]/256)
                    if e<-.2: bad+=1; print('thing',i,T[i],'outside',S[C[i]]['n'],e)
            if list(P.rd('SCNT',len(S)))!=cn: bad+=1; print('counter mismatch')
        if bad>8: break
finally: P.close()
print('tears',P.tears()) if hasattr(P,'tears') else None; print('seed',seed,'frames',n,'sectors visited',len(seen),'bad',bad,'slowest frame',worst,'ticks')
