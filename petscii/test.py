#!/usr/bin/env python3
"""test.py fuzz SEED [MODEL]   random keys, every picture compared with the model in tables.py
test.py rules 0 [MODEL]      a hit costs a life, a jump over a monster scores, game over, high score
test.py climb TOWER [MODEL]  a bot plays from the base to the top with key presses only"""
import os,random,struct,sys,time
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.dirname(HERE)+'/tower']
SMALL=bool(os.environ.get('SMALL'))                      # test ../small (one step every two pictures) instead
if SMALL: sys.path.insert(0,os.path.dirname(HERE)+'/small')
import tables as T, build as B
S=2 if SMALL else 1; PRG=os.environ.get('PRG') or (os.path.dirname(HERE)+'/small/tower8k' if SMALL else HERE+'/petscii')
from t import Pet
mode=sys.argv[1]; arg=int(sys.argv[2]); model=(sys.argv+['3032'])[3]; random.seed(arg); OUT=os.environ.get('SHOTS')
# models of VICE, 2001+32 = with 32K, 8032+16 = an 8016. what the roms of a 4032 set up: 50 Hz, -60 = 60 Hz, -text = rows of 10 lines
CRT={'60':[49,40,41,15,40,5,25,33,0,7],'text':[49,40,41,15,39,0,25,32,0,9],'60text':[49,40,41,15,32,3,25,29,0,9]}
name,_,rom=model.partition('-'); name,_,ram=name.partition('+')
def machine(prg,label):
    p=Pet(prg,'entry',('-model',name,*(('-ramsize',ram) if ram else ()),'+sound','-warp'))
    for r,v in enumerate(CRT.get(rom,[])):
        for a,b in ((0xe880,r),(0xe881,v)): p.req(2,struct.pack('<BHHBH',1,a,a,0,0)+bytes([b]))
    p.req(0x13,struct.pack('<I',p.cp)); p.cp=p.brk(label); p.go(); return p
p=machine(PRG,'shown'); worst=0; shot_=None
REC=os.environ.get('REC')                               # climb: write the pictures and the sound steps to this file
if SMALL or REC: p.brk('pic')
if REC: import json; rec=open(REC,'wb'); snd=[]
t0=time.time()
def shot(fn):
    import subprocess
    w,h,d=p.pic(); subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'{w}x{h}','-i','-','-vf','scale=iw*2:ih*2:flags=neighbor',fn],input=d)
def step(k=0):
    global worst
    global shot_
    p.wr('inj',k); p.go()
    if not SMALL and not REC: return
    shot_=p.pic(); p.go()                               # (it stops twice: after the last picture, and when the new one is drawn)
    if REC:
        w,h,d=shot_; lines=[d[(y+OY)*w+OX:][:320] for y in range(192)]; txt=p.rd(0x8000+24*40,40)         # vice cuts off the last row without a crtc: draw its text
        lines+=[b''.join(bytes(255*(T.G[c][y]>>(7-x)&1) for x in range(8)) for c in txt) for y in range(8)]; rec.write(b''.join(lines)); snd.append(p['sfx'])
    if SMALL and p['er']<3: worst=max(worst,HD+p['er']*FR-256*p['eh'])
Y=lambda: p['yl']+256*p['yh']
OY=36 if name[0] in '48' else 8; OX=192 if name[0]=='8' else 32; g=lambda n:p.rd(p.l[n]+1)[0]; HD=g('hd0')+256*g('hd1') if SMALL else p['hdt']+256*p.rd(p.l['hdt']+1)[0]; FR=g('fr0')+256*g('fr1')+2 if SMALL else 0
def timer(v):
    if SMALL: p.wr(p.l['hd0']+1,v&255); p.wr(p.l['hd1']+1,v>>8)
    else: p.wr('hdt',v&255,v>>8)
def model_():
    return T.picture(T.LEVS[p['tow']],p['a'],Y(),p.rd('MANG',5)),None if p['inv']&4 else B.POSE[p['fr']]
def zone(want):
    """the lines of the hero on the real picture, which is one step old; returns wrong bytes"""
    w,h,d=shot_ or p.pic(); px=T.pixels(*want); y0=(T.FEET-2)*8; bad=0
    for y in range(y0,y0+16):
        l=d[(y+OY)*w+OX:][:320]; bad+=sum(bytes(255*(b>>(7-x)&1) for x in range(8))!=l[c*8:c*8+8] for c,b in enumerate(px[y]))
    return bad
last=None
def check():
    global last
    want=model_(); got=p.rd(0x8000,T.ROWS*40)
    hero=lambda r,c:SMALL and r in(T.FEET-2,T.FEET-1) and 0<=c-T.HX<4      # (he may be on the screen already)
    bad=[(r,c,got[r*40+c],want[0][r][c]) for r in range(T.ROWS) for c in range(40) if not hero(r,c) and got[r*40+c]!=want[0][r][c]]
    assert not bad,(p['a'],Y(),p['fr'],list(p.rd('MANG',5)),len(bad),bad[:6])
    if last: z=zone(last); assert not z,('hero lines',z)
    last=want
def sync():
    """on to the stop where the new picture is drawn"""
    pcid=[d for d in [p.req(0x83,b'\0')]][0]; n=int.from_bytes(pcid[:2],'little'); i=2
    for _ in range(n):
        if pcid[i+4:i+4+pcid[i+3]]==b'PC': num=pcid[i+1]
        i+=pcid[i]+1
    while 1:
        d=p.req(0x31,b'\0'); i=2
        for _ in range(int.from_bytes(d[:2],'little')):
            if d[i+1]==num: pc=d[i+2]|d[i+3]<<8
            i+=d[i]+1
        if pc==p.l['shown']: return
        p.go()
s8=lambda v:(v+128)%256-128
score=lambda at=B.SCO:int(bytes(p.rd(at,6)).decode())
text=lambda:''.join(chr(c+64 if 0<c<27 else c) for c in p.rd(0x8000+24*40,40))
def floor(f): y=f*32; p.wr('yl',y&255,y>>8); p.wr('gnd',1)
def start():
    step(); assert p['st']==0; step(64); step(0); assert p['st']==1 and p['lives']==3 and score()==0,(p['st'],p['lives'])
    for _ in range(3): step()
try:
    p.go(5)
    if SMALL: p.wr('late',0)
    if SMALL or REC: sync()
    if mode=='fuzz':
        start(); k=0; seen=set(); vis=0
        for i in range(2500):
            if i%200==0 and i: p.wr('tow',(i//200+arg+2)%3); p.wr('st',2); p.wr('tim',1); step(k); assert p['tow']==(i//200+arg)%3; floor(random.randint(T.GOAL+1,T.BASE)); p.wr('gnd',0); p.wr('jt',24//S); step(k); step(k); last=None
            if i%50==0: p.wr('lives',3); p.wr('st',1); p.wr('MANG',*[(p['a']+random.randint(-70,70))&255 for _ in range(5)]); step(k); step(k); last=None
            if random.random()<.08: k=random.choice((0,4,8))|random.choice((0,64))
            step(k); check(); seen.add((p['a']&15,Y()&7)); r0=(Y()-104)>>3; vis+=sum(0<=4*f-1-r0<23 and T.MVIS[(m-p['a'])&255]>0 for f,m in zip(T.MF,p.rd('MANG',5)))
        print('fuzz',arg,'2500 pictures match;',len(seen),'of 128 pixel positions,',round(vis/2500,1),'monsters on average',end='; ')
    elif mode=='timing':
        start(); step(8); good=[]
        for off in range(*map(int,os.environ.get('SWEEP','-40,41,2').split(','))):
            v=HD+off; timer(v); n=0
            for i in range(6):
                a=model_(); step(8); n+=zone(a) if i>2 else 0
            good.append((off,n))
        print('timer offset, wrong characters:',good); timer(HD); p.go(3); p.wr('late',0)
        if SMALL: sync()
    elif mode=='tear':                                  # small version: is every row drawn before the beam gets there? looks at the first of the two pictures
        start(); cp=p.brk('ma1'); k=0; n=odd=0; done=[]
        for i in range(500):
            if i%60==0: floor(random.randint(T.GOAL+1,T.BASE)); p.wr('lives',3); p.wr('st',1); [(p.go(),p.go(),p.go(),sync()) for _ in (0,1)]
            if random.random()<.1: k=random.choice((0,4,8))|random.choice((0,64))
            want=model_(); done.append(HD+p['raced']*FR-256*p.rd(0xe845)[0]); p.wr('inj',k); p.go(); w,h,d=p.pic(); px=T.pixels(want[0]); 
            bad=[y for y in range(140,184) if b''.join(bytes(255*(b>>(7-x)&1) for x in range(8)) for b in px[y])!=d[(y+OY)*w+OX:][:320]]
            tm=p.rd(0xe844,2); now=HD+p['raced']*FR-tm[0]-256*tm[1]-FR; L,top=(50,5200 if FR==20000 else 3450) if p['crtc'] else (64,3840)
            beam=(now-top)/L; odd+=bool(bad)                 # vice is in the middle of this line
            assert all(abs(y-beam)<1.6 for y in bad),('torn',i,bad,'beam at line',beam); assert max(done)<top+176*L
            n+=1; p.go(2); sync()
        print(n,'pictures without a tear at the bottom, drawn after',max(done),'cycles, the beam is in the last row at',top+176*L,'; stopped inside a line:',odd,end='; ')
    elif mode=='rules':
        assert 'PRESS SPACE' in text(); start(); assert 'FLOOR 00' in text(); f=T.MF[2]; L=T.LEVS[0]
        a0=next(a for a in range(256) if all(L[f]>>((a+e)%256//16)&1 for e in range(-6,7)))
        def put(d): p.wr('a',a0); p.wr('inv',0); p.wr('MANG',*[(a0+(d if i==2 else 128))&255 for i in range(5)])
        put(-60); floor(f); p.wr('topf',f); step(); assert p['gnd'] and Y()==f*32; s0=score(); put(-40); n=0
        while (d:=s8(p.rd('MANG',5)[2]-a0))<30: step(64 if d==-14 else 0); n+=1; assert n<400; p['gnd']
        assert p['lives']==3 and score()==s0+50,('jump',p['lives'],score(),s0)
        for want in (2,1,0):
            put(-20); [step() for _ in range(60//S)]; assert p['lives']==want,(want,p['lives'])
            if want==2: near=p.rd('MANG',5)[2]; p.wr('MANG',0,0,a0); [step() for _ in range(20//S)]; assert p['lives']==2,'no second hit while he blinks'
        assert p['st']==0 and 'GAME OVER' in text(); hi=score(B.HIS); assert hi==score()>0
        put(0); [step() for _ in range(30)]; assert p['lives']==0 and score()==hi
        start(); assert score(B.HIS)==hi; print('rules ok, high score',hi,end='; ')
    else:
        if REC: [step() for _ in range(80//S)]
        start()
        for _ in range(arg): p.wr('st',2); p.wr('tim',1); step(); step()
        assert p['tow']==arg and p['st']==1
        p.wr('lives',3)
        def play(arg,most=9000):
            L=T.LEVS[arg]; lit=lambda f,a: L[f]>>(a%256//16)&1; n=0
            def danger(f,ticks,walk=0,j=0):
                if f not in T.MF: return False
                i=T.MF.index(f); d=s8(p.rd('MANG',5)[i]-p['a']-j); v=T.MSPD[arg][i]/2*S-walk*S
                return any(abs(d+v*t)<=11 for t in range(ticks//S+1))
            def air(j):
                nonlocal n
                dk=8 if j>0 else 4 if j<0 else 0; step(64|dk); n+=1
                for q in range(120):
                    step(dk if q*S<abs(j)-S else 0); n+=1
                    if OUT and q==12//S and f==T.MF[2]+1: shot(f'{OUT}/climb{arg}.png')
                    if p['gnd']: break
            while p['st']==1 and n<most:
                f,a=Y()//32,p['a']
                good=[(d,j) for j in (0,-30,30) for d in range(-128,128,S) if all(lit(f-1,a+d+j+e) for e in (-6,6)) and all(lit(f,a+e-4) or lit(f,a+e+4) for e in range(0,d,S if d>0 else -S))]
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
        assert p['st']==2,(n,Y(),p['lives'],text()); print('climb',arg,'top reached after',round(n*S/60,1),'s, lives',p['lives'],'score',score(),end='; ')
        assert 'YOU MADE IT' in text() and score()>=2300
        for _ in range(155//S): step()
        assert p['st']==1 and p['tow']==(arg+1)%3 and f'TOWER {arg+2}' in text()
        if REC: play((arg+1)%3,420//S); json.dump(dict(pictures=S,steps=snd,sf=B.SF),open(REC+'.json','w'))
    p.go(3)
    if SMALL or REC: sync()
    if OUT: shot(f'{OUT}/{mode}{arg}.png')
    print('late',p['late'],'worst step',worst if SMALL else p['ush']*256+255,'of',2*FR if SMALL else 'about 16640','cycles')
    assert p['late']==0
finally: p.close(); print('%.0f s'%(time.time()-t0))
