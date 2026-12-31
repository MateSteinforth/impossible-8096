#!/usr/bin/env python3
"""tests of tower4k.prg in VICE, on a 2001 with 4K. every picture is taken from the screen of the emulator
test.py fuzz SEED     random keys, every picture compared with the model in build.py, hero included
test.py timing OFF    the race with the timer set OFF cycles later
test.py tear SEED     the first of the two pictures of a step: is every row drawn before the beam gets there?
test.py rules 0       a hit costs a life, a jump over a monster scores, game over, high score
test.py climb TOWER   a bot plays from the base to the top with key presses only"""
import os,random,struct,sys,time
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.dirname(HERE)+'/tower']
import build as B, tables as T
from t import Pet
mode=sys.argv[1]; arg=int(sys.argv[2]); model=(sys.argv+['2001+4'])[3]; random.seed(arg); OUT=os.environ.get('SHOTS'); REC=os.environ.get('REC')
name,_,ram=model.partition('+'); t0=time.time()
p=Pet(HERE+'/tower4k','entry',('-model',name,'-ramsize',ram or '4','+sound','-warp'))
if mode=='timing': v=B.HD+arg; p.wr(p.l['hd0']+1,v&255); p.wr(p.l['hd1']+1,v>>8)
p.req(0x13,struct.pack('<I',p.cp)); p.brk('done'); p.brk('pic'); worst=slow=0; shown=None; hist=[None]*3; rec=[]; snd=[]
def where():
    d=p.req(0x83,b'\0'); i=2
    for _ in range(d[0]):
        if d[i+4:i+4+d[i+3]]==b'PC': num=d[i+1]
        i+=d[i]+1
    d=p.req(0x31,b'\0'); i=2
    for _ in range(d[0]):
        if d[i+1]==num: return d[i+2]|d[i+3]<<8
        i+=d[i]+1
def used():
    """cycles since the retrace: the timer has run from there"""
    lo,hi=p.rd(0xe844,2); return B.HD+p['raced']*B.FR-lo-256*hi
def step(k=0):
    """keys k for one step. ends when the next picture is composed. shown = the last complete one, made from the state hist[0]"""
    global worst,slow,shown,hist
    p.wr('inj',k); p.go(); shown=p.pic(); slow+=p['raced']!=2; p.go(); worst=max(worst,used())
    if mode in('fuzz','timing'): hist=hist[1:]+[state()]
    if REC: rec.append(shown[2]); snd.append(p['sfx'])
Y=lambda: p['yl']+256*p['yh']
state=lambda:(p['a'],Y(),p['fr'],p['tow'],p['inv'],list(p.rd('MANG',5)))
def model_(s):
    """184 lines of the screen as it has to look, from the state of the game"""
    a,y,fr,tow,inv,mon=s
    o=[[32]*40 for _ in range(23)]
    for r,c in B.STARS: o[r][c]=46
    for i,l in enumerate(B.picture(T.LEVS[tow],a,y,mon)): o[B.TOPR+i][B.X0:B.X0+B.W]=l
    o=[bytearray(T.G[c][y] for c in l) for l in o[:22] for y in range(8)]
    if not inv&4:                                       # (he blinks)
        for y,l in enumerate(T.HERO[B.POSE[fr]]): o[(B.TOPR+B.FEET-2)*8+y][B.HX:B.HX+4]=bytes(T.G[c][y&7] for c in l)
    return o
def wrong(want,pic,lines=range(176)):
    w,h,d=pic; bad=[]
    for y in lines:
        l=d[(y+8)*w+32:][:320]; m=b''.join(bytes(255*(b>>(7-x)&1) for x in range(8)) for b in want[y])
        if l!=m: bad+=[(y,x//8) for x in range(0,320,8) if l[x:x+8]!=m[x:x+8]]
    return bad
def shot(fn):
    import subprocess
    w,h,d=p.pic(); subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'{w}x{h}','-i','-','-vf','scale=iw*2:ih*2:flags=neighbor',fn],input=d)
s8=lambda v:(v+128)%256-128
score=lambda at=B.SCO:int(bytes(p.rd(at,6)).decode())
text=lambda:''.join(chr(c+64 if 0<c<27 else c) for c in p.rd(B.scr(B.MR,0),40))
def floor(f): y=f*32; p.wr('yl',y&255,y>>8); p.wr('gnd',1)
def start():
    step(); assert p['st']==0; step(64); step(0); assert p['st']==1 and p['lives']==3 and score()==0,(p['st'],p['lives'])
    for _ in range(3): step()
try:
    p.go(); 
    while where()!=p.l['done']: p.go()
    step(); step(); slow=0
    if mode=='fuzz':
        start(); k=0; seen=set(); n=0; N=int(os.environ.get('N','1500'))
        for i in range(N):
            if i%150==0 and i: p.wr('tow',(i//150+arg+2)%3); p.wr('st',2); p.wr('tim',1); step(k); assert p['tow']==(i//150+arg)%3; floor(random.randint(T.GOAL+1,T.BASE)); p.wr('gnd',0); p.wr('jt',12)
            if i%50==0: p.wr('lives',3); p.wr('st',1); p.wr('MANG',*[(p['a']+random.randint(-70,70))&255 for _ in range(5)])
            if random.random()<.08: k=random.choice((0,4,8))|random.choice((0,64))
            step(k)
            if hist[0]: bad=wrong(model_(hist[0]),shown); n+=1; assert not bad,(hist[0],len(bad),bad[:8]); seen.add((hist[0][0]&15,hist[0][1]&7))
        print('fuzz',arg,n,'pictures match;',len(seen),'pixel positions',end='; ')
    elif mode=='timing':
        start(); n=0
        step(8); y=(B.TOPR+B.FEET-2)*8
        for i in range(12): step(8); n+=len(wrong(model_(hist[0]),shown,range(y,y+16)))
        print('offset',arg,'wrong characters',n,end='; ')
    elif mode=='tear':
        start(); n=k=0; low=0; cp=p.brk('shown')             # the draw routine is done: how far is the beam? row r of the tower is on line (TOPR+r)*8
        for i in range(300):
            if random.random()<.1: k=random.choice((0,4,8))|random.choice((0,64))
            p.wr('inj',k); p.go(); p.go(); assert where()==p.l['shown']; beam=(used()-3840)/64; low=max(low,beam); p.go(); n+=1
        assert low<(B.TOPR+B.ROWS-1)*8; print(n,'pictures: the last row is written when the beam is in line',round(low),'and needed in line',(B.TOPR+B.ROWS-1)*8,end='; ')
    elif mode=='rules':
        assert 'PRESS SPACE' in text(); start(); assert 'FLOOR 00' in text() and 'TOWER 1' in text(); f=T.MF[2]; L=T.LEVS[0]
        a0=next(a for a in range(0,256,2) if all(L[f]>>((a+e)%256//16)&1 for e in range(-6,7)))
        def put(d): p.wr('a',a0); p.wr('inv',0); p.wr('MANG',*[(a0+(d if i==2 else 128))&255 for i in range(5)])
        put(-60); floor(f); p.wr('topf',f); step(); assert p['gnd'] and Y()==f*32; s0=score(); put(-40); n=0
        while (d:=s8(p.rd('MANG',5)[2]-a0))<30: step(64 if d==-14 else 0); n+=1; assert n<400
        assert p['lives']==3 and score()==s0+50,('jump',p['lives'],score(),s0)
        for want in (2,1,0):
            put(-20); [step() for _ in range(30)]; assert p['lives']==want,(want,p['lives'])
            if want==2: p.wr('MANG',0,0,a0); [step() for _ in range(10)]; assert p['lives']==2,'no second hit while he blinks'
        assert p['st']==0 and 'GAME OVER' in text(); hi=score(B.HIS); assert hi==score()>0
        put(0); [step() for _ in range(30)]; assert p['lives']==0 and score()==hi
        start(); assert score(B.HIS)==hi
        p.wr(B.SCO,48,48,57,57,57,57); p.wr('MANG',*[(p['a']+128)&255]*5); p.wr('topf',20); p.wr('st',2); p.wr('tim',1); step(); step(); print('rules ok, high score',hi,end='; ')
    else:
        if REC: [step() for _ in range(40)]
        start()
        for _ in range(arg): p.wr('st',2); p.wr('tim',1); step(); step()
        assert p['tow']==arg and p['st']==1; p.wr('lives',3)
        def play(arg,most=4500):
            L=T.LEVS[arg]; lit=lambda f,a: L[f]>>(a%256//16)&1; n=0
            def danger(f,ticks,walk=0,j=0):
                if f not in T.MF: return False
                i=T.MF.index(f); d=s8(p.rd('MANG',5)[i]-p['a']-j); v=T.MSPD[arg][i]-walk*2
                return any(abs(d+v*t)<=11 for t in range(ticks//2+1))
            def air(j):
                nonlocal n
                dk=8 if j>0 else 4 if j<0 else 0; step(64|dk); n+=1
                for q in range(60):
                    step(dk if q*2<abs(j)-2 else 0); n+=1
                    if OUT and q==6 and f==T.MF[2]+1: shot(f'{OUT}/climb{arg}.png')
                    if p['gnd']: break
            while p['st']==1 and n<most:
                f,a=Y()//32,p['a']
                good=[(d,j) for j in (0,-30,30) for d in range(-128,128,2) if all(lit(f-1,a+d+j+e) for e in (-6,6)) and all(lit(f,a+e-4) or lit(f,a+e+4) for e in range(0,d,2 if d>0 else -2))]
                assert good,('stuck',f,a); d,j=min(good,key=lambda q:abs(q[0])+abs(q[1])/8)
                if d:
                    w=1 if d>0 else -1
                    if danger(f,14,w):
                        if danger(f,14): air(0)
                        else: step(0); n+=1
                    else: step(8 if d>0 else 4); n+=1
                elif danger(f-1,75,0,j) or danger(f,5): (air(0) if danger(f,14) else step(0)); n+=1
                else: air(j)
            return n
        n=play(arg)
        assert p['st']==2,(n,Y(),p['lives'],text()); print('climb',arg,'top reached after',round(n/30,1),'s, lives',p['lives'],'score',score(),end='; ')
        assert 'YOU MADE IT' in text() and score()>=2300
        for _ in range(77): step()
        assert p['st']==1 and p['tow']==(arg+1)%3 and f'TOWER {arg+2}' in text()
        if REC: import json; play((arg+1)%3,210); open(REC,'wb').write(b''.join(rec)); json.dump(dict(pictures=2,steps=snd,sf=B.SF,size=shown[:2]),open(REC+'.json','w'))
    if OUT: shot(f'{OUT}/{mode}{arg}.png')
    print('steps that took too long',slow,'longest',worst,'of',2*B.FR,'cycles')
finally: p.close(); print('%.0f s'%(time.time()-t0))
