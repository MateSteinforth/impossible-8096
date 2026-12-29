#!/usr/bin/env python3
"""test.py fuzz SEED    random keys on a random tower, every scanline compared with the model below
test.py rules       scripted: a hit costs a life, a jump over a monster scores, game over, high score
test.py climb TOWER a bot plays from the base to the top with key presses only (tower 0..2)"""
import os,random,sys,time
import build as B
from t import Pet
mode=sys.argv[1]; arg=int((sys.argv+['0'])[2]) if len(sys.argv)>2 else 0; random.seed(arg)
OUT=os.environ.get('SHOTS'); p=Pet(); t0=time.time()
w16=lambda n: int.from_bytes(p.rd(n,2),'little')
s8=lambda v: v-256 if v>127 else v
HUD=0x8000+B.HUD; score=lambda at=B.SCO: int(bytes(p.rd(at,6)).decode())
ref=[]
def picture():
    """the real picture: right size, and the word SCORE where it always was"""
    w,h,d=p.pic(); assert h==256,('picture height',h)
    word=b''.join(d[y*w+190:y*w+230] for y in range(214,224))
    ref[:]=ref or [word]; assert any(word) and word==ref[0],'the picture moved'
def model():
    """screen codes of all scanlines, from the game state alone"""
    a,h,c,stp=p['a'],w16('hl'),p['cl']+256*p['chh'],p['stp']; ph=a&15; lev=B.LEVS[p['tow']%3]
    ang=p.rd('MANG',5); spr=p.rd('hs',2); spr=int.from_bytes(spr,'little')-p.l['SPR']; blink=p['inv']&2
    L=lambda f:(lambda q: lev[f]>>((a//16+q)%16)&1)
    cache={}
    def tower(v):
        f,u=v//32,v%32
        if v<32 or u%8==7: return [32]*40
        key=(f,'T' if u<2 else 'F') if u<7 else ((2 if u//8==2 else 0)+u%2,)
        if key not in cache:
            r=[32]*40
            if u<7:
                for x in range(B.C0,B.C1): r[x]=B.slab(x,ph,L(f),key[1])
                for i,x in enumerate(B.OUTC): r[x]=B.OT[((ph*2+(key[1]=='F'))*6+i)*32+sum(L(f)((2 if x>=28 else -6)+b)<<b for b in range(5))]
            else:
                for i in range(16): r[B.C0+i]=B.BT[(key[0]*16+i)*16+ph]
            cache[key]=r
        return list(cache[key])
    rows=[tower(c+y) for y in range(B.E)]; busy=set(range(h-c,h-c+16))
    for i,f in enumerate(B.MF):
        q=(ang[i]-a)&255; vis=B.MVIS[q]
        if not vis: continue
        for l in range(6):
            y=f*32-7+l-c
            if not 0<=y<B.E: continue
            busy.add(y)
            for k in range(4):
                x=B.MCEL[q]+k; v=B.MSPR[(96 if stp&4 else 0)+B.MSH[q]+k*6+l]
                if v and not(vis==2 and B.C0<=x<B.C1): rows[y][x]=v
    if not blink:
        for l in range(16):
            for k in range(4):
                v=B.SPR[spr+l*4+k]
                if v and 0<=h-c+l<B.E: rows[h-c+l][18+k]=v
    off=B.VMAX//4-c//4; nst=0
    for i in range(B.NS-1,-1,-1):
        y=(B.YS[i]+off)%B.E; y+=(y+c)&1; v=y+c; u=v%32
        if y>=B.E or y in busy: continue
        g=3 if v<32 else None if u<8 else 2 if u//8==2 else i&1
        if g is None: continue
        for k in range(4):
            x2=(B.SX[g*4+k]+a)&255; x=x2>>2
            if x<39 and (g==3 or x<B.C0-1 or x>=B.C1): rows[y][x]=B.SCH[k*4+(x2&3)]; nst+=1
    wl=B.HT-c
    if wl<B.E:
        rows[wl]=[B.row0[0x33]]*40; m=wl-1; y=wl+1; rp=stp//2
        while y<B.E-1:
            m-=2; r=B.RIP[rp&255]; rp+=1
            new=[32]*40 if r==128 else rows[wl] if r==129 else rows[m-r]
            rows[y]=rows[y+1]=new; y+=2
        if y<B.E: rows[y]=[32]*40
    return rows,(a,h,c,stp,list(ang)),nst
def check():
    exp,st,n=model(); p.go2(); scr=p.rd(0x8000,2048); vt=p.rd(p['vph']*256,B.E); bad=[]
    for y in range(B.E):
        o=B.scr(vt[y])-0x8000; got=list(scr[o:o+40])
        if got!=exp[y]: bad.append((y,(y+st[2])%32,vt[y],[(x,got[x],exp[y][x]) for x in range(40) if got[x]!=exp[y][x]][:4]))
    return bad,st,n
def stats(): return dict(draw_max=w16('dmx'),free_min=w16('fmn'),late=p['late'],torn=p['torn'])
def step(k=0): p.wr('inj',k); p.go(); picture()
def start(tow=0):
    for _ in range(6): step()
    step(64); step(0); p.wr('tow',tow); p.wr('bi',0)
    for _ in range(40):
        step()
        if p['st']==1: break
    assert p['st']==1; [step() for _ in range(8)]
try:
    p.go(20)
    if mode=='fuzz':
        start(arg%3); n=k=stars=hits=0
        for i in range(1500):
            if i%150==0:                                    # (the camera needs a moment)
                quiet=i+30
                f=random.choice((2,3,5,8,9,12,14,16)); v=f*32-16; p.wr('hl',v&255,v>>8); p.wr('lives',3); p.wr('st',1)
            if random.random()<.12: k=random.choice((0,4,8,8,4))|random.choice((0,64,64))
            if p['st']==0: p.wr('st',1); p.wr('lives',3)
            p.wr('tow',arg%3) if p['st']!=1 else None
            if p['st'] in (2,3): p.wr('st',1); p.wr('topf',2)
            step(k)
            if i%4==0 and i>quiet:
                bad,st,ns=check(); n+=1; stars+=ns
                assert not bad,(st,len(bad),bad[:5])
            if OUT and i%250==120: p.shot(f'{OUT}/f{arg}_{i}.png')
        print(f'fuzz {arg}: {n} pictures match, {stars/n:.0f} stars on average',stats())
    elif mode=='rules':
        start(); near=lambda d: p.wr('MANG',(p['a']+d)&255,150,60,200,128)
        base=lambda f: p.wr('hl',(f*32-16)&255,(f*32-16)>>8)
        base(14); p.wr('a',2*0); 
        # find a place to stand on the monster's floor
        a=next(a for a in range(0,256,2) if all(B.LEVS[0][14]>>((a+e)%256//16)&1 for e in range(-8,9))); p.wr('a',a); near(-60)
        for _ in range(4): step()
        assert p['gnd'] and (w16('hl')+16)//32==14; s0=score(); near(-20)
        q=0
        while (d:=s8((p['MANG']-p['a'])&255))<24:           # jump when it is close
            step(64 if -16<=d<=-14 else 0); q+=1; assert q<99
        assert p['lives']==3 and score()==s0+50,('jump',p['lives'],score(),s0)
        for _ in range(30): step()
        p.wr('a',a); base(14); step(); near(-20)
        for _ in range(40): step()
        assert p['lives']==2,('hit',p['lives']); near(-4); [step() for _ in range(20)]; assert p['lives']==2,'still blinking'
        for want in (1,0):
            near(100); [step() for _ in range(80)]; near(-20); [step() for _ in range(40)]; assert p['lives']==want
        assert p['st']==0; hi=score(B.HIS); assert hi==score()>0
        [step() for _ in range(12)]; assert b'GAME OVER' in p.rd(HUD+120,40); 
        if OUT: p.shot(OUT+'/over.png')
        start(); assert score()==0 and score(B.HIS)==hi and p['lives']==3
        print('rules ok, high score',hi,stats())
    else:
        start(arg); LEV=B.LEVS[arg]; steps=0
        lit=lambda f,a: LEV[f]>>(a%256//16)&1
        ok=lambda f,a: lit(f,a-4) or lit(f,a+4)
        def danger(f,ticks,walk=0):
            """will the monster of floor f be here within this time?"""
            if f not in B.MF: return False
            i=B.MF.index(f); d=s8((p.rd('MANG',5)[i]-p['a'])&255); v=B.MSPD[min(p['tow'],2)][i]-walk
            return any(abs(d+v*t)<=12 for t in range(ticks))
        def air(j,n):
            global steps
            step(64|n and (64|(8 if j>0 else 4 if j<0 else 0))); steps+=1
            for q in range(60):
                step((8 if j>0 else 4) if j and q<17 else 0); steps+=1
                if p['gnd']: break
        while steps<4000 and p['st']==1:
            f=(w16('hl')+16)//32; a=p['a']
            good=[(d,j) for j in (0,-36,36) for d in range(-128,128,2) if all(lit(f-1,a+d+j+e) for e in (-8,8)) and all(ok(f,a+e) for e in range(0,d,2 if d>0 else -2))]
            d,j=min(good,key=lambda q:abs(q[0])+abs(q[1])/8)
            if d:
                w=2 if d>0 else -2
                if danger(f,9,w):
                    if danger(f,9) or abs(d)<24: air(0,1)         # hop over it on the spot
                    else: step(0); steps+=1
                else: step(8 if d>0 else 4); steps+=1
            elif f-1 in B.MF and (lambda i:any(abs(s8((p.rd('MANG',5)[i]-a-j)&255)+B.MSPD[min(p['tow'],2)][i]*t)<=26 for t in range(0,40)))(B.MF.index(f-1)):
                if danger(f,9): air(0,1)
                else: step(0); steps+=1
            else: air(j,1)
            if OUT and f==9 and steps%7==0: p.shot(f'{OUT}/climb{arg}.png')
        res=p['st']; print('climb: tower',arg+1,'state',res,'after',round(steps*2*B.FC/1e6,1),'s, lives',p['lives'],'score',score(),stats())
        if OUT: [step() for _ in range(12)]; p.shot(f'{OUT}/won{arg}.png')
        assert res==2
        for _ in range(140): step()
        assert p['st']==1 and p['tow']==arg+1
    s=stats(); assert s['late']==s['torn']==0,s
finally: p.close(); print('%.0f s'%(time.time()-t0))
