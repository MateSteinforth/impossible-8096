"""python3 inputs.py: every key and both kinds of joysticks through the keyboard matrix and the user port of the simulator;
then opens the first door with the space bar, with return and with the fire button"""
import os; os.environ['SIM']='1'
import t,level
W=dict(ahead=1,back=2,left=4,right=8,sideleft=16,sideright=32,fire=64,open=128); ok=True
def check(what,is_,want):
    global ok; good=is_==want; ok&=good
    if not good: print('WRONG',what,is_,'instead of',want)
def start(**hold):
    """a new game, started by holding something down on the title picture"""
    p=t.Pet(label='title'); p.brk('main'); p.port(0xff)
    p.m.brk[p.l['ti2']]=1
    while p.at()!=p.l['ti2']: p.go()
    p.go(3); p.m.brk[p.l['ti2']]=0; press(p,**hold)
    while p.at()!=p.l['main']: p.go()
    press(p); p.go(3); return p
def press(p,keys=(),port=0xff): p.keys(*keys); p.port(port)
def act(p,**hold): press(p,**hold); p.go(3); v=p['know']; press(p); p.go(3); check('released',p['know'],0); return v
SPACE=(8,2); RETURN=(3,4)
KEYS={'W':((4,1),'ahead'),'S':((2,1),'back'),'A':((3,0),'left'),'D':((3,1),'right'),'Q':((5,0),'sideleft'),'E':((5,1),'sideright'),'space':(SPACE,'fire'),'return':(RETURN,'open'),
      '8':((0,4),'ahead'),'2':((7,7),'back'),'4':((5,7),'left'),'6':((3,7),'right'),'0':((7,4),'fire')}
p=start(keys=[SPACE])
for n,(k,a) in KEYS.items(): check('key '+n,act(p,keys=[k]),W[a])
low=lambda *b: 0xff&~sum(1<<x for x in b)
# one stick (Space Invaders wiring): left right up down - fire
p=start(port=low(5)); check('wiring',p['joym'],0)
for b,a in((0,'left'),(1,'right'),(2,'ahead'),(3,'back'),(5,'fire')): check('single stick '+a,act(p,port=low(b)),W[a])
check('single stick ahead and right and fire',act(p,port=low(1,2,5)),1|8|64); check('wiring',p['joym'],0)
# two sticks: up down left right, fire = up and down. the one that starts the game walks, the other one sidesteps
for main,name in((0,'left'),(4,'right')):
    p=start(port=low(main,main+1)); check('wiring',p['joym'],1 if main==0 else 2); o=4-main
    for b,a in((0,'ahead'),(1,'back'),(2,'left'),(3,'right')): check(f'{name} stick {a}',act(p,port=low(main+b)),W[a])
    for b,a in((0,'ahead'),(1,'back'),(2,'sideleft'),(3,'sideright')): check(f'other stick {a}',act(p,port=low(o+b)),W[a])
    check('fire',act(p,port=low(main,main+1)),64); check('other fire',act(p,port=low(o,o+1)),64); check('fire and left',act(p,port=low(main,main+1,main+2)),64|4); check('ahead and side',act(p,port=low(main,o+3)),1|32)
# a line that is always low (something else is plugged in) does nothing
p=start(keys=[SPACE]); q=t.Pet(label='title'); q.brk('main'); q.port(0xfe); q.keys(SPACE)
while q.at()!=q.l['main']: q.go()
q.keys(); q.go(5); check('line that hangs',q['know'],0)
# the first door
for how,hold,walk in(('space',dict(keys=[SPACE]),dict(keys=[(4,1)])),('return',dict(keys=[RETURN]),dict(keys=[(4,1)])),('fire button',dict(port=low(5)),dict(port=low(2)))):
    p=start(**(hold if how!='return' else dict(keys=[SPACE]))); p.go(12); a=p['ammo']       # the gun is not ready at once
    press(p,**hold); p.go(3); press(p); p.go(40); d=p.l['SC']+1; check(how+': door stays closed from afar',p.rd(d)[0],level.S[1]['f'])
    shot=a-p['ammo']; check(how+': shots from afar',shot,0 if how=='return' else 1)
    press(p,**walk); p.go(70); press(p); p.go(2); a=p['ammo']
    press(p,**hold); p.go(60); press(p); check(how+': door opens',p.rd(d)[0],level.S[1]['f']+64); check(how+': no shot at the door',a-p['ammo'],0)
    p.go(3); press(p,**hold); p.go(3); press(p); p.go(3); check(how+': shoots through the open door',a-p['ammo'],0 if how=='return' else 1)
print('all inputs right' if ok else 'FAILED'); raise SystemExit(not ok)
