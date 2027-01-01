"""every number in the status bar, every face, with and without the key: what the game draws against hud.py"""
import os; os.environ['SIM']='1'
from sim import *; import hud
s=Sim(label='ti9'); s.brk('main'); s.wr('inj',64); s.unbrk('ti9'); s.go(); s.wr('inj',0); s.go(25); s.unbrk('main'); s.brk('status')
bad=0; n=0
s.go(); ret=s.l['status']
def face():
    d,o,g,h=s['dead'],s['ouch'],s['gunt'],s['health']
    return 5 if d else 7 if o else 6 if g else 4 if h<25 else 3 if h<60 else None
for v in range(0,201):
    a,h,r=v%100,max(1,v),200-v if v<200 else 0
    s.wr('ammo',a); s.wr('health',h); s.wr('armor',r); s.wr('hud',1); s.wr('ouch',0); s.wr('dead',0)
    if v>100: s.wr('key',1)
    s.go(3); R=s.view()[18:]                    # two more pictures: the face is drawn every other time
    A,H,Z=s['ammo'],s['health'],s['armor']; f=face(); k=s['key']
    ok=False
    for q in ([f] if f is not None else [0,1,2]):
        ok|=[bytes(x) for x in hud.bar('%2d'%A,'%3d'%H,'%3d'%Z,q,bool(k))]==R
    n+=1
    if not ok: bad+=1; print('wrong at',v,A,H,Z,f,'face on screen is',[q for q in range(8) if [bytes(x) for x in hud.bar('%2d'%A,'%3d'%H,'%3d'%Z,q,bool(k))]==R],'lfac',s['lfac'],'gunt',s['gunt'],'frame',s['frame']); 
    if bad>3: break
print(n,'states of the status bar,',bad,'wrong')
