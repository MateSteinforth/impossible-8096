#!/usr/bin/env python3
"""test.py fuzz SEED [MODEL]   random keys, every picture compared with the model in tables.py
test.py rules 0 [MODEL]      a hit costs a life, a jump over a monster scores, game over, high score
test.py climb TOWER [MODEL]  a bot plays from the base to the top with key presses only"""
import os,random,struct,sys,time
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.dirname(HERE)+'/tower']
import tables as T, build as B
from t import Pet
mode=sys.argv[1]; arg=int(sys.argv[2]); model=(sys.argv+['3032'])[3]; random.seed(arg); OUT=os.environ.get('SHOTS')
p=Pet(HERE+'/petscii','shown',('-model',model,'+sound','-warp')); t0=time.time()
def shot(fn):
    import subprocess
    w,h,d=p.pic(); subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'{w}x{h}','-i','-','-vf','scale=iw*2:ih*2:flags=neighbor',fn],input=d)
def step(k=0): p.wr('inj',k); p.go()
Y=lambda: p['yl']+256*p['yh']
OY=8 if model=='3032' else 36; HD=B.HD if model=='3032' else B.HDC
def model_():
    return T.picture(T.LEVS[p['tow']],p['a'],Y(),p.rd('MANG',5)),None if p['inv']&4 else B.POSE[p['fr']]
def zone(want):
    """the lines of the hero on the real picture, which is one step old; returns wrong bytes"""
    w,h,d=p.pic(); px=T.pixels(*want); y0=(T.FEET-2)*8; bad=0
    for y in range(y0,y0+16):
        l=d[(y+OY)*w+32:][:320]; bad+=sum(bytes(255*(b>>(7-x)&1) for x in range(8))!=l[c*8:c*8+8] for c,b in enumerate(px[y]))
    return bad
last=None
def check():
    global last
    want=model_(); got=p.rd(0x8000,T.ROWS*40)
    bad=[(r,c,got[r*40+c],want[0][r][c]) for r in range(T.ROWS) for c in range(40) if got[r*40+c]!=want[0][r][c]]
    assert not bad,(p['a'],Y(),p['fr'],list(p.rd('MANG',5)),len(bad),bad[:6])
    if last: z=zone(last); assert not z,('hero lines',z)
    last=want
s8=lambda v:(v+128)%256-128
score=lambda at=B.SCO:int(bytes(p.rd(at,6)).decode())
text=lambda:''.join(chr(c+64 if 0<c<27 else c) for c in p.rd(0x8000+24*40,40))
def floor(f): y=f*32; p.wr('yl',y&255,y>>8); p.wr('gnd',1)
def start():
    step(); assert p['st']==0; step(64); step(0); assert p['st']==1 and p['lives']==3 and score()==0,(p['st'],p['lives'])
    for _ in range(3): step()
try:
    p.go(5)
    if mode=='fuzz':
        start(); k=0; seen=set(); vis=0
        for i in range(2500):
            if i%200==0 and i: p.wr('tow',(i//200+arg)%3); p.wr('lvh',(p.l['LV']>>8)+4*p['tow']); floor(random.randint(T.GOAL+1,T.BASE)); p.wr('gnd',0); p.wr('jt',24); step(k); step(k); last=None
            if i%50==0: p.wr('lives',3); p.wr('st',1); p.wr('MANG',*[(p['a']+random.randint(-70,70))&255 for _ in range(5)]); step(k); step(k); last=None
            if random.random()<.08: k=random.choice((0,4,8))|random.choice((0,64))
            step(k); check(); seen.add((p['a']&15,Y()&7)); r0=(Y()-104)>>3; vis+=sum(0<=4*f-1-r0<23 and T.MVIS[(m-p['a'])&255]>0 for f,m in zip(T.MF,p.rd('MANG',5)))
        print('fuzz',arg,'2500 pictures match;',len(seen),'of 128 pixel positions,',round(vis/2500,1),'monsters on average',end='; ')
    elif mode=='timing':
        start(); step(8); good=[]
        for off in range(-40,41,2):
            v=HD+off; p.wr('hdt',v&255,v>>8); n=0
            for i in range(6):
                a=model_(); step(8); n+=zone(a) if i>2 else 0
            good.append((off,n))
        print('timer offset, wrong characters:',good); p.wr('hdt',HD&255,HD>>8); p.go(3); p.wr('late',0)
    elif mode=='rules':
        assert 'PRESS SPACE' in text(); start(); assert 'FLOOR 00' in text(); f=T.MF[2]; L=T.LEVS[0]
        a0=next(a for a in range(256) if all(L[f]>>((a+e)%256//16)&1 for e in range(-6,7)))
        def put(d): p.wr('a',a0); p.wr('inv',0); p.wr('MANG',*[(a0+(d if i==2 else 128))&255 for i in range(5)])
        put(-60); floor(f); p.wr('topf',f); step(); assert p['gnd'] and Y()==f*32; s0=score(); put(-40); n=0
        while (d:=s8(p.rd('MANG',5)[2]-a0))<30: step(64 if d==-14 else 0); n+=1; assert n<400; p['gnd']
        assert p['lives']==3 and score()==s0+50,('jump',p['lives'],score(),s0)
        for want in (2,1,0):
            put(-20); [step() for _ in range(60)]; assert p['lives']==want,(want,p['lives'])
            if want==2: near=p.rd('MANG',5)[2]; p.wr('MANG',0,0,a0); [step() for _ in range(20)]; assert p['lives']==2,'no second hit while he blinks'
        assert p['st']==0 and 'GAME OVER' in text(); hi=score(B.HIS); assert hi==score()>0
        put(0); [step() for _ in range(30)]; assert p['lives']==0 and score()==hi
        start(); assert score(B.HIS)==hi; print('rules ok, high score',hi,end='; ')
    else:
        start()
        for _ in range(arg): p.wr('st',2); p.wr('tim',1); step(); step()
        assert p['tow']==arg and p['st']==1; L=T.LEVS[arg]; lit=lambda f,a: L[f]>>(a%256//16)&1; n=0
        p.wr('lives',3)
        def danger(f,ticks,walk=0,j=0):
            if f not in T.MF: return False
            i=T.MF.index(f); d=s8(p.rd('MANG',5)[i]-p['a']-j); v=T.MSPD[arg][i]/2-walk
            return any(abs(d+v*t)<=11 for t in range(ticks))
        def air(j):
            global n
            dk=8 if j>0 else 4 if j<0 else 0; step(64|dk); n+=1
            for q in range(120):
                step(dk if q<abs(j)-1 else 0); n+=1
                if OUT and q==12 and f==T.MF[2]+1: shot(f'{OUT}/climb{arg}.png')
                if p['gnd']: break
        while p['st']==1 and n<9000:
            f,a=Y()//32,p['a']
            good=[(d,j) for j in (0,-30,30) for d in range(-128,128) if all(lit(f-1,a+d+j+e) for e in (-6,6)) and all(lit(f,a+e-4) or lit(f,a+e+4) for e in range(0,d,1 if d>0 else -1))]
            assert good,('stuck',f,a); d,j=min(good,key=lambda q:abs(q[0])+abs(q[1])/8)
            if d:
                w=1 if d>0 else -1
                if danger(f,14,w):
                    if danger(f,14): air(0)
                    else: step(0); n+=1
                else: step(8 if d>0 else 4); n+=1
            elif danger(f-1,75,0,j) or danger(f,5): (air(0) if danger(f,14) else step(0)); n+=1
            else: air(j)
        assert p['st']==2,(n,Y(),p['lives'],text()); print('climb',arg,'top reached after',round(n/60,1),'s, lives',p['lives'],'score',score(),end='; ')
        assert 'YOU MADE IT' in text() and score()>=2300
        for _ in range(155): step()
        assert p['st']==1 and p['tow']==(arg+1)%3 and f'TOWER {arg+2}' in text()
    p.go(3)
    if OUT: shot(f'{OUT}/{mode}{arg}.png')
    print('late',p['late'],'worst step',p['ush']*256+255,'cycles')
    assert p['late']==0
finally: p.close(); print('%.0f s'%(time.time()-t0))
