#!/usr/bin/env python3
"""test.py fuzz SEED   random driving, every scanline of the track compared with the model below
test.py rules        a wreck, the clock, boost pads, rivals ahead and behind
test.py race SKILL   a bot drives three laps with key presses only (0 = middle of the track, 1 = aims for the pads)"""
import os,random,sys,time
import build as B
from t import Pet
mode=sys.argv[1]; arg=int((sys.argv+['0'])[2]) if len(sys.argv)>2 else 0; random.seed(arg)
OUT=os.environ.get('SHOTS'); p=Pet(); t0=time.time(); ref=[]
w16=lambda n: int.from_bytes(p.rd(n,2),'little')
s8=lambda v: v-256 if v>127 else v
L1=0x8000+B.HUD+80
def picture():
    w,h,d=p.pic(); assert h==256,('picture height',h)
    word=b''.join(d[y*w+190:y*w+216] for y in range(214,224)); ref[:]=ref or [word]
    assert any(word) and word==ref[0],'the picture moved'
def model():
    seg,pos,cam,blink=p['seg'],p['pos'],p['cam'],p['inv']&2; X,Y,H=B.view(seg,cam); skf=p['skf']>>7; ph=(seg<<7&255)|pos>>1
    rows=[]; inv=[0]*B.K
    for k in range(B.K):
        g=B.GREY[k&1]; l,r,H[k]=B.edges(k,X[k],H[k]); cl,cr=B.CELL[l],(B.CELH if H[k] else B.CELL)[r]; near=B.cls(k)==0
        row=[B.BLACK if c<cl or c>cr else g for c in range(40)]; row[cr]=(B.edgerh if H[k] else B.edger)(k,r)
        if near: row[cr-1]=B.edger(k,min(255,r+H[k]),1)
        row[cl]=B.BLACK if k>=14 and r<48 else (B.edgelh if H[k] else B.edgel)(k,l)
        if near: row[cl+1]=B.edgel(k,l,1)
        if k<B.KM:
            z=(ph+round(B.Z[k]*128))&255; pad=B.PAD[(seg+B.ZS[k])&255]
            if 10<k<B.KB and z<64: inv[k]=64
            if pad:
                x=X[k]+(-B.PO[k],0,B.PO[k])[pad-1]-2*B.PW[k]
                if 48<=x<208-4*B.PW[k]:
                    inv[k]=0
                    for c in range(B.PW[k]): row[B.CELL[x]+c]=B.BLACK if z&32 else B.WHITE
            elif z>127: row[B.CELL[X[k]]]=B.data[f'DC{k&1}'][X[k]&3]
        rows.append(row)
    for k in B.SHK: rows[k][15:25]=[B.GREY[k&1]]*10
    seen=[]
    for i in (1,0):                                         # rivals: where the game says, but the picture has to be right
        n,k,x,w=(p.rd(q,2)[i] for q in ('DN','DK','DX','DW'))
        if not n: continue
        assert (n,w)==(B.OPN[k],B.OPW[k]) and 0<=x<=40-w; a=int.from_bytes(bytes((p.rd('DAL',2)[i],p.rd('DAH',2)[i])),'little')-p.l['OPD']
        assert (a-B.OPA[k])%(n*w)==0 and 0<=(a-B.OPA[k])//(n*w)<4; seen.append(k)
        for q in range(n):
            inv[k+q]=0
            for c in range(w): rows[k+q][x+c]=B.OPD[a+q*w+c] or rows[k+q][x+c]
    if not blink:
        f=p['bfr']
        for q,k in enumerate(B.SHK):
            for c in range(10): rows[k][15+c]=B.FRAMES[f*100+q*10+c] or rows[k][15+c]
    lines=[None]*B.E; top=B.E
    for k in range(B.K):
        t=B.E-B.YB[k+1]-Y[k]
        for y in range(t,top): lines[y]=(k,inv[k])
        top=min(top,t)
    sk=p['sku']; sr=[[B.SKY[((sk&3)*5+r)*104+(sk>>2)+c] for c in range(40)] for r in range(5)]; st=[[32]*40,[32]*40]
    for i,x in enumerate(B.SX):
        x=(x-sk-skf)&255
        if x>>2<39: st[i//5][x>>2]=B.data['SCH'][(x&3)+4*skf]
    pic=[]
    for y in range(B.E):
        if lines[y]: k,v=lines[y]; pic.append((rows[k],v))
        elif y>=top-10: pic.append((sr[(top-1-y)//2],0))
        else: pic.append((st[B.YS.index(y)&1] if y in B.YS and y<top-10 else [32]*40,0))
    return pic,(seg,pos,cam,sk),seen
def check():
    exp,st,seen=model(); p.go2(); scr=p.rd(0x8000,2048); vt=p.rd(p['vph']*256,B.E); bad=[]
    for y in range(B.E):
        o=B.scr(vt[y]&63)-0x8000; got=list(scr[o:o+40])
        if got!=exp[y][0] or vt[y]&64!=exp[y][1]: bad.append((y,vt[y],exp[y][1],[(x,got[x],exp[y][0][x]) for x in range(40) if got[x]!=exp[y][0][x]][:4]))
    return bad,st,seen
def stats(): return dict(draw_max=w16('dmx'),free_min=w16('fmn'),late=p['late'],torn=p['torn'])
def step(k=0): p.wr('inj',k); p.go(); picture()
def start():
    for _ in range(8): step()
    step(64); step(0); assert p['st']==1
    for _ in range(95): step()
    assert p['st']==2
def hud(a,n): return bytes(p.rd(L1+a,n)).decode()
try:
    p.go(20)
    if mode=='fuzz':
        start(); n=riv=0; k=1
        for i in range(650):
            if i%130==3: p.wr('late',0); p.wr('torn',0); p.wr('dmx',0,0)      # (a jump along the track redraws everything, that does not count)
            if i%130==0:
                assert p['late']==p['torn']==0,(i,stats())
                g=random.randrange(256); p.wr('seg',g); p.wr('OS',(g+3)&255,(g+1)&255,(g+9)&255); p.wr('OG',*[p['lap']+((g+q)>>8) for q in (3,1,9)]); p.wr('shld',60)
            if p['st']!=2: p.wr('st',2); p.wr('lap',1)
            if p['lap']>1: p.wr('lap',1)
            if random.random()<.08: k=random.choice((1,1,1,1,0,3))|random.choice((0,0,4,8))
            step(k)
            if i%4==0:
                bad,st,seen=check(); n+=1; riv+=len(seen); assert not bad,(st,seen,len(bad),bad[:5])
            if OUT and i%200==110: p.shot(f'{OUT}/s{arg}_{i}.png')
        print(f'fuzz {arg}: {n} pictures match, rivals drawn {riv} times',stats())
    elif mode=='rules':
        start(); sec=lambda: float(hud(35,4)); c0=sec(); [step(1) for _ in range(60)]; assert 1.9<=sec()-c0<=2.1,(c0,sec())       # 60 steps = 2.016 s
        v=p['v']; assert 100<v<=B.VM; seg=12; p.wr('seg',seg); p.wr('cam',64); p.wr('v',150); q=0
        while not p['boost']: step(1); q+=1; assert q<40,'no boost'
        step(1); assert p['v']==255
        sg=p['seg']; p.wr('lap',1); p.wr('OG',0,1,1); p.wr('OS',sg,(sg-3)&255,(sg+5)&255) if sg>3 else 0; step(1); step(1); assert p['place']==2 and hud(19,1)=='2',(p['place'],hud(9,12))
        sh=p['shld']; q=0
        while p['shld']==60: step(1|8); q+=1; assert q<200,'the wall does not hurt'
        while not p['tim']: step(1|8); q+=1; assert q<2000,'never wrecked'
        assert p['v']==0; [step(1) for _ in range(8)]; assert 'REPAIRING' in hud(40,40); [step(1) for _ in range(70)]
        assert p['v']>20 and p['shld']==60 and hud(40,5)=='SPEED',hud(40,40)
        if OUT: p.shot(OUT+'/rules.png')
        print('rules ok',stats())
    else:
        start(); n=0; pl=[]; wrecks=0
        while p['st']==2:
            cam,cv,seg=p['cam'],s8(p['cvh'])+p['cv']/256,p['seg']; goal=64
            if arg:
                for a in range(3,22):
                    pad=B.PAD[(seg+a)&255]
                    if pad: goal=(29,64,99)[pad-1]; break
                for o in range(3):                          # go round the rivals
                    dz=((p['OG']+0 if o==0 else p.rd('OG',3)[o])-p['lap'])*256+p.rd('OS',3)[o]-seg
                    lat=B.data['LATT'][(p.rd('OS',3)[o]+(0,90,170)[o])&255]
                    if 0<=dz<5 and abs(lat-goal)<30: goal=lat+34 if lat<64 else lat-34
            x=cam+cv*7; p1=p['tim']; step(1|(8 if x<goal-4 else 4 if x>goal+4 else 0)); n+=1; wrecks+=p['tim']>p1 and p['st']==2
            if n%100==0: pl.append(p['place'])
            assert n<6000
            if OUT and n in (200,500,800,1400): p.shot(f'{OUT}/race{arg}_{n}.png')
        time_=hud(33,6); [step() for _ in range(12)]; msg=hud(40,40); assert 'FINISH' in msg
        if OUT: p.shot(f'{OUT}/finish{arg}.png')
        print(f'race: skill {arg}, time {time_}, places {pl}, finished as {p["won"]}, wrecks {wrecks}, shield {p["shld"]}',stats()); print(msg)
        [step() for _ in range(60)]; step(64); step(0); [step() for _ in range(8)]; assert p['st']==0 and 'PRESS SPACE' in hud(40,40)
    s=stats(); assert s['late']==s['torn']==0,s
finally: p.close(); print('%.0f s'%(time.time()-t0))
