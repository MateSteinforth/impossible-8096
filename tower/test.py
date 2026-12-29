#!/usr/bin/env python3
"""test.py fuzz SEED: random keys, compares the screen with the model in build.py | test.py climb: a bot climbs to the top"""
import os,random,sys,time
import build as B
from t import Pet
mode=sys.argv[1]; seed=int((sys.argv+['1'])[2]) if mode=='fuzz' else 0; random.seed(seed)
OUT=os.environ.get('SHOTS'); p=Pet(); t0=time.time()
w16=lambda n: int.from_bytes(p.rd(n,2),'little')
ref=[]
def picture():
    """the real picture: right size, and the word FLOOR where it always was"""
    w,h,d=p.pic(); assert h==256,('picture height',h)
    word=b''.join(d[y*w+190:y*w+230] for y in range(208,h)); ref[:]=ref or [word]
    assert any(word) and word==ref[0],'the picture moved'
def check():
    """stopped before a draw: the screen still shows the state of the previous step, so draw first, then look"""
    a,h,c=p['a'],w16('hl'),p['cl']+256*p['chh']
    p.go2(); scr=p.rd(0x8000,1880); ph=a&15; row=lambda r: scr[r*40:r*40+40]; bad=[]
    for t in range(4):
        for i in range(20):
            if row(t)[10+i]!=B.BT[(t*20+i)*16+ph]: bad.append(('brick',t,i))
    for f in range((c+31-6)//32 if c%32>6 else c//32,(c+159)//32+1):
        k=f%6; L=lambda q: B.LEV[f]>>((a//16+q)%16)&1
        for r,kind,j in ((B.R_T+k,'T',0),(B.R_F+k,'F',1)):
            for x in range(10,30):
                if row(r)[x]!=B.slab(x,ph,L,kind): bad.append((kind,f,x))
            for i,x in enumerate(B.OUTC):
                m=sum(L((2 if x>=30 else -6)+b)<<b for b in range(5))
                if row(r)[x]!=B.OT[((ph*2+j)*6+i)*32+m]: bad.append((kind+'out',f,x))
    cross=0
    for i in range(16):                     # hero rows: background beside him
        v=h+i; u,k=v%32,v//32%6; got=row(B.R_H+v%16)
        if u%8==7: continue
        ref=row(B.R_T+k if u<2 else B.R_F+k) if u<7 else row((2 if u//8==2 else 0)+u%2)
        cross+=u<7
        if any(got[x]!=ref[x] for x in [*range(18),*range(22,40)]): bad.append(('hero',v,u))
    return bad,cross,(a,h,c)
def stats(): return dict(draw_max=w16('dmx'),free_min=w16('fmn'),late=p['late'],torn=p['torn'])
try:
    p.go(20)
    if mode=='fuzz':
        n=crossed=0; k=0; N=1500
        for i in range(N):
            if random.random()<.12: k=random.choice((0,4,8,8,4))|random.choice((0,64,64))
            p.wr('inj',k); p.go()
            picture()
            if i%5==0:
                bad,cr,st=check(); n+=1; crossed+=cr>0
                assert not bad,(st,bad[:6])
                if OUT and cr>2 and crossed%40==5: p.shot(f'{OUT}/cross{crossed}.png')
        print(f'fuzz {seed}: {n} pictures match, {crossed} with the hero crossing a platform',stats())
    else:
        lit=lambda f,a: B.LEV[f]>>(a%256//16)&1
        ok=lambda f,a: lit(f,a-4) or lit(f,a+4)
        steps=0; f0=p['frm']
        def go(k): 
            global steps
            p.wr('inj',k); p.go(); steps+=1; picture()
        while steps<3000:
            f=(w16('hl')+16)//32; a=p['a']
            if f==2: break
            # nearest place to jump from: straight up through the floor above, landing in the middle of a platform
            good=[d for d in range(-128,128,2) if all(lit(f-1,a+d+e) for e in (-6,6)) and all(ok(f,a+e) for e in range(0,d,2 if d>0 else -2))]
            far=[(d,j) for j in (-36,36) for d in range(-128,128,2) if all(lit(f-1,a+d+j+e) for e in (-8,8)) and all(ok(f,a+e) for e in range(0,d,2 if d>0 else -2))]
            d,j=min([(d,0) for d in good]+far,key=lambda q:abs(q[0])+abs(q[1])/8)
            for _ in range(abs(d)//2): go(8 if d>0 else 4)
            go(0); go(64|(8 if j>0 else 4 if j<0 else 0)); 
            for q in range(60):
                go((8 if j>0 else 4) if j and q<17 else 0)
                if p['gnd']: break
            if OUT and f in (12,7): p.shot(f'{OUT}/climb{f}.png')
        f=(w16('hl')+16)//32; print('climb: floor',B.NF-f,'of',B.NF-2,'after',steps,'steps =',round(steps*2*B.FC/1e6,1),'s',stats())
        if OUT: go(0); [go(0) for _ in range(20)]; p.shot(f'{OUT}/top.png')
        assert f==2
    s=stats(); assert s['late']==s['torn']==0,s
finally: p.close(); print('%.0f s'%(time.time()-t0))
