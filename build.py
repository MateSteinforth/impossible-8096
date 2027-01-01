#!/usr/bin/env python3
"""DOOM for the PET 8096: builds doom.prg from engine.s, columns.py, game.s, things.s and level.py"""
import math,os,re
from asm6502 import assemble
import level,art,columns,hud,words,monsters,pack,gun
OUT=os.environ.get('OUT','doom')
CG=open('/Applications/vice-arm64-gtk3-3.10/VICE.app/Contents/Resources/share/vice/PET/characters-2.901447-10.bin','rb').read()
vs,W=level.build(); S=level.S
# ---- walls: outlines. those that face the sun are solid
LINE=[0x63,0x45,0x44,0x43,0x40,0x46,0x52,0x64]            # thin line at pixel row 0..7
LOW=[0xa0,0xe3,0xf7,0xf8,0x62,0x79,0x6f,0x64]             # filled from pixel row 0..7 down
UPP=[0x20,0x63,0x77,0x78,0xe2,0xf9,0xef,0xe4]             # filled above pixel row 0..7
WALL=[(0x5b,0x20),(0x72,0x20),(0x5d,0x20),(0x43,0x43),(0xa0,0xa0)]       # tiles, bricks, panels, doors, sun: close to the player, farther away
NEAR=float(os.environ.get('NEAR','6')); SUN=eval(os.environ.get('SUN','(1,0)'))
for w in W: w['cl']=4 if w['t']!=level.DOOR and w['nx']*SUN[0]+w['ny']*SUN[1]>.6 else w['t']

# ---- walls. For a flat wall 1/distance is linear across the screen: s(x) = 1536/d * U(x), y = height * s / 128 eighths of a row
clamp=lambda v,a,b: max(a,min(b,v))
UU=43691                                                    # 1.0 as a value of U
LG=40                                                       # logarithms: steps per octave
S0=3.07; YK=S0*18/256/128                                   # LOGT[s]=0 up to s=3.07 ; size in eighths = YK * 2^(sum of logs / LG)
LOGT=[0]+[clamp(round(LG*math.log2(s/S0)),0,255) for s in range(1,256)]
LH=[0]+[round(LG*math.log2(h)) for h in range(1,256)]
NEXP=976
ydist=[YK*2**((t-LG)/LG) for t in range(NEXP)]                 # wall edges: logarithms one octave up, so that no part is negative
def off0(y): return y-1 if y%8==0 else y                    # no edge exactly between two rows
EXPU=[off0(clamp(80-round(v),7,79)) if v<73 else 7 for v in ydist]
EXPD=[max(81,off0(80+round(v))) if v<71.5 else 153 for v in ydist]
EXPR=[min(100,round(v/8)) for v in ydist[LG:]]
sn=lambda a: math.sin(a*math.pi/128); cs=lambda a: math.cos(a*math.pi/128)
U0=[round(UU*(cs(a)+sn(a)*47/48))&65535 for a in range(256)]; ST=[round(-UU*sn(a)/24) for a in range(256)]
SN16=[min(65535,round(65536*sn(q))) for q in range(65)]
# from here on a wall is close, on the scale of LOGT + 40n: 15 units * 2^(8.89 - t / 40) away
NFAR=round(LG*(1+8.89+math.log2(15/NEAR)))
T=dict(SINM=[round(255*abs(math.sin(a*math.pi/128))) for a in range(256)],SINS=[128 if a>128 else 0 for a in range(256)],
 ETB=[LOW[y&7] for y in range(160)],ETD=[LINE[y&7] for y in range(160)],EBB=[UPP[y&7] for y in range(160)])
keys=[(4,1,1),(2,1,2),(3,0,4),(3,1,8),(5,0,16),(5,1,32),(8,2,64),(3,4,128),(0,4,1),(2,7,2),(5,7,4),(3,7,8),(7,4,64),(7,7,2)]
P=dict(
 VXT=[v[0] for v in vs],VYT=[v[1] for v in vs],
 WV0=[w['a'] for w in W],WV1=[w['b'] for w in W],WN=[w['n'] for w in W],WTX=[w['t']<<3 for w in W],
 WNX=[round(255*abs(w['nx'])) for w in W],WNY=[round(255*abs(w['ny'])) for w in W],WNS=[(128 if w['nx']<0 else 0)|(64 if w['ny']<0 else 0)|w['cl'] for w in W],
 WLL=[round(64*math.dist(vs[w['a']],vs[w['b']])+64)&255 for w in W],WLH=[round(64*math.dist(vs[w['a']],vs[w['b']])+64)>>8 for w in W],
 WLN=[min(255,round(math.dist(vs[w['a']],vs[w['b']]))+1) for w in W],WK=[],WX=[],WPH=[],
 SF=[s['f'] for s in S],SC=[s['c'] for s in S],SFC=[s['fc'] for s in S],SW0=[s['w0'] for s in S],SW1=[s['w1'] for s in S],SST=[s['w0'] for s in S],SK=[s['k'] for s in S])
plane=lambda w: (round(w['nx'],6),round(w['ny'],6),round(w['nx']*vs[w['a']][0]+w['ny']*vs[w['a']][1],6))
P['NARROW']=[1,2]
WPL=[int(i>0 and W[i-1]['s']==w['s'] and plane(W[i-1])==plane(w)) for i,w in enumerate(W)]       # goes on from the wall before it
nxw=lambda i: i+1 if i+1<len(W) and W[i+1]['s']==W[i]['s'] else next(k for k,w in enumerate(W) if w['s']==W[i]['s'])
P['WNS']=[v|p<<3|(32 if W[nxw(i)]['n']<255 else 0) for i,(v,p) in enumerate(zip(P['WNS'],WPL))]       # 32: the next wall is an opening
DIAG=[]
for w in W:                                                 # 0: faces +x, 1: -x, 2: +y, 3: -y, 4: anything else
    k=next((k for k,n in enumerate(((1,0),(-1,0),(0,1),(0,-1))) if abs(w['nx']-n[0])+abs(w['ny']-n[1])<1e-6),4); c=vs[w['a']][k//2] if k<4 else len(DIAG)
    if k==4: DIAG.append([vs[w[e]] for e in 'ab'])
    P['WK'].append(k); P['WX'].append((256-c)&255 if k in(1,3) else c); P['WPH'].append(round(128-math.atan2(w['ny'],w['nx'])*128/math.pi)&255)
LUT=lambda a: 0x9000+48*(min(max(a if a<128 else a-256,-95),95)+95)     # by angle between wall and view, -95..95, and column
P.update({f'D{c}{e}':[max(0,min(p[i] for p in d)-2) if e==0 else min(255,max(p[i] for p in d)+3) for d in DIAG] for i,c in enumerate('XY') for e in(0,1)})
norm=lambda n: 7-n.bit_length()+1 if n else 0
cyc=lambda a,b: round((b-a)*51)-2                          # timer 1 from line a to line b (it takes two cycles more)
T2N=[cyc(148,x) for x in(153,169)]                   # from the status bar to its rows of 8 lines, for the title and the game
P.update(SN16L=[v&255 for v in SN16],SN16H=[v>>8 for v in SN16],
 RC=[min(255,int(127*256/(f+.5))) for f in range(128,256)],COLT=[round(24*q/126.5) for q in range(128)],
 LD=[LG+round(LG*math.log2(128/(t+.5))) for t in range(128,256)],LUL=[LUT(a)&255 for a in range(256)],LUH=[LUT(a)>>8 for a in range(256)],EOL=[LG*min(n,9)&255 for n in range(16)],EOH=[LG*min(n,9)>>8 for n in range(16)],
 M40=[40*i for i in range(7)],NEED=[1]+[(1 if q>2 else 0)|(2 if q//3 in(1,3) else 0)|(4 if q%3==1 else 0) for q in range(1,12)]+[1],ACT=[4,0,6,6,5,0,7,0,0,0,0,0,5,0,0,0],R3=[v for r in range(20) for v in(152+3*max(0,r-1),160+max(0,3*(r-1)),192+3*(19-max(10,r)),0,0,0,0,0)][:155],      # by rows: where the chains CHG, CHT and CHB begin

 CRT=columns.CRT,PGH=[16,16|432>>8],PGL=[0,432&255],BR4=[19,21],BR6=[4,6],BR7=[18,20],BTL=[v&255 for v in T2N],BTH=[v>>8 for v in T2N])
# ---- things
F=art.sprites(); FR_=[f for v in F.values() for f in v]; first={}; n=0
for k,v in F.items(): first[k]=n; n+=len(v)
colmajor=lambda f:[f[r][c] for c in range(20) for r in range(14)]
SPR=[v for f in FR_ for v in colmajor(f)]
tt=[('imp',0,0,0),('imp',5,7.5,60),('sol',4.6,7,30),('imp',6.6,11,255),('med',4,5,0),('amm',4,5,0),('key',4,5,0),('arm',4,5,0),('bar',4.5,6,10),('fir',3.5,4,0),('exp',6.6,8,0)]
P.update(TFRM=[first[t[0]] for t in tt],TWK=[min(255,round(t[1]*16)) for t in tt],THT=[round(t[2]*8) for t in tt],THP0=[t[3] for t in tt],
 FTOP=[min(r for r in range(14) if any(f[r])) for f in FR_],SHOT=[1 if i in(1,2,3,8) else 0 for i in range(11)],DMG=[75,70,60,50,40,32,26,22,18,15,12,10,9,8,7,6],
 USL=[0]+[(20*256//w)&255 for w in range(1,101)],USH=[0]+[20*256//w>>8 for w in range(1,101)],
 VSL=[0]+[(14*256//w)&255 for w in range(1,255)],VSH=[0]+[14*256//w>>8 for w in range(1,255)],
 M14L=[14*i&255 for i in range(21)],M14H=[14*i>>8 for i in range(21)],SPO=[9*max(0,(y>>3)-1) for y in range(153)],
 T0X=[t[1] for t in level.THINGS],T0Y=[t[2] for t in level.THINGS],T0S=[level.where(t[1],t[2]) for t in level.THINGS],T0T=[t[0] for t in level.THINGS],
 SC0=[s['c'] for s in S])
doors=[i for i,s in enumerate(S) if s['k'] in(level.DOORK,level.LOCKED,level.SECRET)]
P.update(DSEC=doors,DTOP=[S[i]['f']+64 for i in doors])
SND=dict(ITEM=(120,-6,0x0f,0,10),GROWL=(190,3,0x33,31,18),SHOT=(20,9,0x35,127,22),SHOT2=(40,12,0x35,63,12),FIRE=(60,8,0x0f,31,16),BOOM=(60,6,0x5d,127,28),
 PAIN=(150,-4,0x0f,15,10),DIE=(90,6,0x0f,31,24),DEAD=(80,4,0x0f,15,40),OUCH=(180,4,0x33,31,8),NO=(230,0,0x0f,0,8),DOOR=(240,-3,0x0f,7,26))
for i,k in enumerate(('SFF','SFD','SFP','SFN','SFT')): P[k]=[v[i]&255 for v in SND.values()]
sc=lambda t:[ord(c)-64 if 'A'<=c<='Z' else ord(c) for c in t]
MSG=dict(MED='YOU FEEL BETTER.',AMM='TEN MORE SHELLS.',KEY='YOU GOT THE KEY!',ARM='ARMOR!',LOCK='THIS DOOR NEEDS A KEY.',DEAD='YOU ARE DEAD. PRESS SPACE.')
TX=dict(WAIT=(21,8,'PRECALCULATING, WAIT 8 SECONDS'),FOR=(11,14,' FOR THE CBM 8096 '),PRESS=(13,13,' PRESS SPACE TO PLAY '),HELP1=(20,1,'W/S WALK  A/D TURN  Q/E SIDESTEP  SPACE FIRE'),HELP2=(21,1,'SPACE OPENS DOORS, TOO.   JOYSTICKS WELCOME.'),
 HELP3=(22,1,'FIND THE KEY. FIND THE EXIT.'),WON1=(6,17,'E1M1 IS CLEAR.'),WON2=(10,16,'KILLS      OF'),WON3=(12,16,'TIME      :'),WON4=(15,14,'PRESS SPACE TO PLAY'))
P.update(TXPL=[columns.row(0,r)+c&255 for r,c,_ in TX.values()],TXPH=[columns.row(0,r)+c>>8 for r,c,_ in TX.values()],KEYT=hud.KEY,LOOK=[0,0,0,0,1,1,0,0,0,0,0,2,2,0,0,0],STILL=[v for r in hud.still() for v in r],
 DIGS=[v for d in hud.digits() for v in d],FACES=[v for f in hud.faces() for v in f],FACO=[30*i for i in range(8)])
# labels: a word above a thing or on a door, or its first letter if there is no room
LAB=['GUARD','IMP','BOSS','MED','SHELL','KEY','ARMOR','DOOR','KEY DOOR','EXIT']; lab=lambda n: LAB.index(n)+1
P.update(LLEN=[0]+[len(l) for l in LAB],LOFF=[0]+[sum(len(x) for x in LAB[:i]) for i in range(len(LAB))],LTXT=[c for l in LAB for c in sc(l)],
 TLAB=[0]+[lab(n) for n in('IMP','GUARD','BOSS','MED','SHELL','KEY','ARMOR')]+[0,0,0],
 WLB=[lab('EXIT') if w['sw'] else 0 if w['n']==255 else {level.DOORK:lab('DOOR'),level.LOCKED:lab('KEY DOOR')}.get(S[w['n']]['k'],0) for w in W])
# joysticks: what the four directions mean (1 ahead, 2 back, 4 and 8 turn, 16 and 32 sidestep, 64 fire)
fire=lambda n,a: 64|a&~3 if n&3==3 else a                    # two-stick wiring: fire pulls up and down at once
P.update(JMAIN=[fire(n,n) for n in range(16)],JSIDE=[fire(n,n&3|(n&12)<<2) for n in range(16)],JSI=[(n&3)<<2|n>>2 for n in range(16)])
ART=dict(SPRD=SPR,GUND=gun.data())
# ---- memory
zp='''p1,2 p2,2 p3,2 p4,2 mlo mq dl dh tl th oxl oxh oyl oyh dxl dxh dyl dyh sdx sdy ssin scos
rl rh fl fh f8 rs vtx cnt t0 t1 t2 t3 t4 t5 t6 hm m1l m1h m2l m2h apl aph afl afh ap,2 ap2,2 bp,2 bp2,2 qa lu,2 uul uuh eol eoh
wch vctl yb yu yl ya yz ve eu,2 ed,2 e3,2 e4,2 seam nln pk hc hf wo fa act odd fch_
sec wi wend wbeg wst ncov lpl lod lodc latc quiet cmask xl lbn wx1 wx2 xs xe nsec open qh qt ne ncl grp frame ang page flip since
pxl pxh pyl pyh psec ez keys kt tick ltick dt csec crad ddl ddh frb,2 tp,2 q0,2 nn dx8 dy8 lt1 cp ul uh usl ush r0 r1 thing tfl tfh tfx anl anh stp0 stp1 ftop sx1 sx2 vm,18 msg,2 klat know st shp bmd bmx bank boot bcnt bbusy ltp,2 lsd lwt ldt lcur lnxt melt lp lc lh lold lnew lre
ctl sbk hs0 hsel htop hlx hli hlim hn hk hcx hcnt hdn,2 hfl,2 hfh,2 hll,2 hlh,2 hep,2 gvx,2 gvn gon gcnt wan nst solo virg nrg rlo cvr npr lrl hq0,2 hq1,2 hq2,2 hq3,2'''
GD=int(os.environ.get('GD','10')); FREEL=92                                                   # the page being shown may be cleared from this line on
syms=dict(CTL=0xe4,T318=cyc(288,318)-41,T10=cyc(318,392+10),T148=cyc(10,148)-5,LATEH=-(-(10+392-387)*51//256),FREEH=int((148-FREEL)*51/256),NONH=16|1008>>8,NONL=1008&255,DRIP=0x300,BAR=columns.BAR,BARH=16|864>>8,BARL=864&255,CAMMO=hud.AMMO,CHEALTH=hud.HEALTH,CARMOR=hud.ARMOR,CFACE=hud.FACE,CKEY=hud.KEYX); a=2
for z in zp.split():
    n,_,l=z.partition(','); l=int(l or 1)
    assert n not in syms,n
    syms[n]=a; a+=l
assert a<=256,hex(a); print('zero page up to %02x'%a)
for i,n in enumerate(('SQ1L','SQ1H','SQ2L','SQ2H')): syms[n]=0x7800+512*i        # quarter squares
a=WORK=0x6e00
NENT=14; NT0=len(level.THINGS); NT=NT0+8
VARL=[(k,1) for k in 'vars sdur sfr sfd sfp sfn dbl scx twk tht tzz top bot nrow wid lx rx vsl vsh seen nlist tgt mdt pdt alert health ammo armor key dead won hud ouch kills gunt usek ukey fwall chit msgt nuke frac secs mins any boom lamm lhea larm lfac vend'.split()]
for n,l in (('tops',48),('bots',48),('VS',128),('VFLG',128),('VCOL',128),('PC',5),('PL',5),('QC',5),('QL',4),('close',1),('touch',1),('QS',40),('QA',40),('QB',40),('QO',40),*[(k,NENT) for k in 'ENR ETOP EBOT EWID ELX ETH ECL EXS EXE EKEY ORD'.split()],('LBI',4),('LBS',4),('LBE',4),('STL',4),('STH',4),('QW',40),('RGA',12),('RGB',12),('CLT',256),('CLB',256),('SHEAD',len(S)),('TNEXT',NT),('inj',1),('joyr',1),('joym',1),('seed',1),('psave',5),('oldp',5),*VARL,*[(k,NT) for k in 'txl txh tyl tyh tsec ttyp tst ttm thp tvis tvx tvy tz'.split()],('SCNT',len(S)),('dst',8),('dtm',8)): syms[n]=a; a+=l
WEND=syms['WEND']=a; print('work ram up to %04x'%a); assert a<=0x7800,hex(a)
sx,sy=38,122; syms.update(NFAR=NFAR,WORK=WORK,NLOOP=28,STX=sx,STY=sy,STS=level.where(sx,sy),KN=len(keys),NT=NT,NT0=NT0,NENT=NENT,NMONS=sum(t[0]<4 for t in level.THINGS),NBAR=sum(t[0]==8 for t in level.THINGS),NS=len(S),ND=len(doors),NV=len(vs),P0=columns.PAGE[0],P1=columns.PAGE[1],**{'TX_'+k:i for i,k in enumerate(TX)},NMON=sum(t[0]<4 for t in level.THINGS),SWITCH=[i for i,w in enumerate(W) if w['sw']][0],
 ARX=74,ARY=184,ARS=level.where(74,184),VARS=syms['vend']-syms['vars'],**{'SFX_'+k:i for i,k in enumerate(SND)},**{'MS_'+k:i for i,k in enumerate(MSG)})
assert syms['VARS']<256
assert [t[0]<4 for t in level.THINGS]==sorted([t[0]<4 for t in level.THINGS],reverse=True) and [t[0]!=8 for t in level.THINGS if t[0]>3]==sorted(t[0]!=8 for t in level.THINGS if t[0]>3)   # monsters, barrels, the rest
P.update(VMT=[min(13,(14*256//n*i+(14*256//n)//2)>>8) for n in range(1,19) for i in range(n)],VMO=[0]+[n*(n-1)//2 for n in range(1,19)])
P.update(NSX=[8-n.bit_length() for n in range(256)],PJ=[0]*8)
# things: direction and distance by logarithms. an angle is 1/1024 of a circle, LGT has 32 steps to an octave
NANG=182; rad=lambda a: a*math.pi/512; syms['NANG']=NANG
P.update(LGT=[0]+[min(255,round(32*(math.log2(v+.5)+1))) for v in range(1,128)],ATN=[round(math.atan(2**(-q/32))*512/math.pi) for q in range(256)],
 SQS=[round(LG*math.log2(math.hypot(1,2**(-q/32)))) for q in range(256)],LM=[round(LG*(math.log2(12/YK)-2-math.log2(m+.5))) for m in range(64,128)],
 TANC=[round(24*math.tan(rad(a))) for a in range(NANG)],LCS=[round(-LG*math.log2(math.cos(rad(a)))) for a in range(NANG)])
assert max(P['LM'])+max(P['LCS'])<256
STF={1:[0,0,2,3,4,5],2:[0,0,2,4,4,5],3:[0,0,2,3,4,5]}            # pictures of monsters; $80: changes
P.update(T8=[0,8,16,24],FRT=[0]*8+[P['TFRM'][k]+(STF[k][s] if s<6 else 0)+(128 if s==1 or (k,s)==(2,2) else 0) for k in(1,2,3) for s in range(8)])
# ---- the extra 64K. $c000-$ffff always shows its third block; $8000-$bfff one of the first two, with the screen in front
EXT={}; IMG=[]; ex=0xc000
def ext(n,l,data=None):
    global ex
    if ex<0xe800<ex+l: ex=0xf000
    EXT[n]=syms[n]=ex; ex=ex+l
    if data: IMG.append((n,data))
for n in range(1,8): ext(f'SL{n}',256)
for n in range(1,8): ext(f'SR{n}',256)
page=lambda n,d: (globals().__setitem__('ex',ex+255&~255),ext(n,len(d),d))
UA=[a&255 for a in range(-95,96)]; TMP=dict(U0L=[U0[a]&255 for a in UA],U0H=[U0[a]>>8 for a in UA],STL=[ST[a]&255 for a in UA],STH=[ST[a]>>8&255 for a in UA],LOGT=LOGT)      # only for the start
page('LHL',[v&255 for v in LH]); XU=ex+512
page('LHUH',[0]*256); page('LHDH',[0]*256); page('EXPU',EXPU); page('EXPD',EXPD); page('EXPR',EXPR)
D=dict(IMG); D['LHUH'][:]=[(EXT['EXPU']+v)>>8 for v in LH]; D['LHDH'][:]=[(EXT['EXPD']+v)>>8 for v in LH]
VT=[]; nv=4*len(vs)                                         # vertex tables: the first block, also behind the screen, then
for a,c,n in((0x8000,0xc0,40),(0x8000,0xc4,10),(0x9000+48*191,0xc4,7)): VT+=[(a+nv*i,c) for i in range(n)]; assert a+nv*n<=(0x9000 if (a,c)==(0x8000,0xc4) else 0xc000)
while len(VT)<64: ext(f'VT{len(VT)}',nv); VT.append((ex-nv,0xc0))         # around the logarithms (9000 in the second); the rest here
print('extra memory: third block up to %04x'%ex); assert ex<=0xfff0
P.update(VTL=[v[0]&255 for v in VT],VTH=[v[0]>>8 for v in VT],VTB=[v[1] for v in VT],QJ=[25*max(0,n.bit_length()-1) for n in range(128)])
# lines along steep edges: characters that join up, from corner to corner or flat on the bottom of the row. how steep an edge is follows from the
# logarithms of its height, its distance and the angle of the wall. NSL: eighths of a row per column
NTM=int(os.environ.get('NTM','4')); NSL=eval(os.environ.get('NSL','[3,4,5,7]')); THR=float(os.environ.get('THR','2.6'))
LSC=YK*UU/24/256/S0                                         # eighths of a row per column = LSC * |sin| * 2^((logarithms - LG) / LG)
CTR=round(LG+LG*math.log2(THR/LSC)+LG*math.log2(255)); CT=CTR+2*EXT['EXPU']&65535; assert EXT['EXPD']-EXT['EXPU']==1024 and EXT['EXPU']&255==0
SI=[columns.sites(*divmod(q,3)) for q in range(12)]+[columns.sites(-1,0)]
P.update(STPO=[0,0,2,0,0,2,1,1,3,0,0,2,0],PBIT=[1,2,0,0]); syms.update(MIDL=24,MIDW=14,SQMIN=48,NPR=25,**{k:0x100+25*i for i,k in enumerate(['RQX','RQO','RQP','RQN','RQC'])}); P.update(SND=[sum((v!=0)<<i for i,v in enumerate(t)) for t in SI],SCT=[round(LG*math.log2((a+b)/2/THR)) for a,b in zip(NSL,NSL[1:])],TSN=NSL)
syms.update(CT=CT,NSL=len(NSL),NTS=2*len(NSL),SMIN=12,EOMIN=max(0,CTR-LH[255]-LH[max(abs(s[k]-v['f']-42) for s in S for v in S for k in 'fc')])); SITES=[v for t in SI for v in t]; TSA=[]
P['WNEAR'],P['WFAR']=[list(v) for v in zip(*WALL)]
del P['WTX']
# pictures: the fourth block, loaded as two characters to a byte
# the monsters in their true size, 2 to 8 rows: a row is stored once. they go wherever there is room: behind the tables in the extra memory,
# behind the variables and behind the program
MR,ML,MU,MW,HR,HO=monsters.tables(); SMALL={'X':(max(ex,0xf000),0xfff0),'W':(WEND,0x7800),'Z':(None,WORK)}; PUT={'X':[],'W':ML+MU,'Z':MW[:]}; RB={}
syms.update(SML=WEND,HU=WEND+len(ML),SWC=0x200,RSC=0x338,NLN=28,LNX=0x2c6,LNC=0x2c6+28,LNA=0x2c6+56,LNB=0x2c6+84)      # between the two: up to 28 lines along the ends of walls
for k,v in sorted(MR.items(),key=lambda x:-len(x[1])):
    z=next(z for z,(a,b) in SMALL.items() if z=='Z' or len(PUT[z])+len(v)<=b-a); RB[k]=(z,len(PUT[z])); PUT[z]+=v
syms['HW']=syms['ZS']=ZS=WORK-len(PUT['Z']); SMALL['Z']=(ZS,WORK); RBA=[SMALL[RB[k][0]][0]+RB[k][1] if k in RB else 0 for k in range(16)]
assert all(SMALL[z][0]+len(v)<=SMALL[z][1] for z,v in PUT.items()); print('monsters:',{z:'%04x-%04x'%(SMALL[z][0],SMALL[z][0]+len(v)) for z,v in PUT.items()})
at=lambda r:(8*r+3)*51-30-10*51-2                            # from line 10 to the moment when the lower halves of row r must come
P.update(RBL=[v&255 for v in RBA],RBH=[v>>8 for v in RBA],HR=HR,HO=HO,HC0=[0,0,0,0,1,2,0,3],SLO=[0]+[sum(n for n in monsters.SIZE if n<m) if m in monsters.SIZE else 0 for m in range(1,9)],
 SMF=[(i%6+i//6*4)*monsters.POSE if i<12 and i%6<4 else 255 for i in range(len(FR_))],SMW=[0,0]+[monsters.SIZE[n if n!=7 else 6] for n in range(2,9)],
 HTL=[at(r)&255 for r in range(2,12)],HTH=[at(r)>>8 for r in range(2,12)],HAL=[columns.row(p,r+1)&255 for p in(0,1) for r in range(2,12)],HAH=[columns.row(p,r+1)>>8 for p in(0,1) for r in range(2,12)],
 HEP=[99*p+33*(3-n) for p in(0,1) for n in(1,2,3)])
HK=cyc(10,148)-5-2                                         # both ways together
GW,GR,GF=gun.W,gun.GR,gun.GR-gun.SW; GL1=8*(18-gun.SW)+3    # the gun: GR rows at the bottom of the view, GF of them without halves; the first line with a change
TG=(GL1-10)*51-21+GD; syms.update(GLAST=HK-TG-(gun.SW-1)*408,BTG=T2N[1],FREEG=round((GL1-FREEL)*51/256))      # from line 10 to the first row of the gun in halves. without a gun, with it:
for k,v in(('T0',(syms['T148'],TG)),('HK',(HK,TG-2))): P[k+'L']=[x&255 for x in v]; P[k+'H']=[x>>8 for x in v]
# pictures: the fourth block
ex=0xc000
ext('STRIP',960); nib=words.nibbles(); P.update(WORDS=[2*v for v in words.WORDS],SBL=[EXT['STRIP']+120*i&255 for i in range(8)],SBH=[EXT['STRIP']+120*i>>8 for i in range(8)],QUADT=art.QUAD)
for k,v in ART.items():
    if k=='GUND': EXT[k]=syms[k]=0xf200                     # only until the gun is code
    else: ext(k,len(v))
    syms['d_'+k]=pack.pack(v)
GX=columns.PAGE[0]+48*(18-GR)+24-GW//2; syms.update(GX=GX,GX1=GX+864,GW=GW,GN=GW*GR,GF=GW*GF+1)
def guncode(v,p):
    """what the start makes of picture v for page p: the code that draws it, where its second part begins (the upper halves that have to be put back), and
    the code for the lower halves, row by row: each ends with its length"""
    n=GW*GR; U,L=(gun.data()[v*2*n+k*n:][:n] for k in(0,1))
    def put(V):
        last=0; b=[]
        for i,c in V: q=GX+864*p+i//GW*48+i%GW; b+=([0xa9,c] if c!=last else [])+[0x8d,q&255,q>>8]; last=c
        return b
    a=put([(i,U[i]) for i in range(n) if U[i] and not L[i]]); o=a+put([(i,U[i]) for i in range(n) if L[i]])+[0x60]; R=[]
    for r in range(GF,GR): b=put([(i,L[i]) for i in range(r*GW,r*GW+GW) if L[i]]); R+=b+[0xa9,len(b)+5,0x4c,{GR-2:'gpen',GR-1:'glast'}.get(r,'gnext'),0]
    return o,len(a),R
GUNR=ex+sum(len(guncode(v>>1,v&1)[0]) for v in range(10)); need=rows=0
for v in range(10):                                         # picture * 2 + page
    o,x,R=guncode(v>>1,v&1)
    for k,q in(('GC',ex+need),('GR',ex+need+x),('GS',GUNR+rows)): P.setdefault(k+'L',[]).append(q&255); P.setdefault(k+'H',[]).append(q>>8)
    need+=len(o); rows+=len(R)
syms.update(GUNR=GUNR,GUNE=GUNR+rows)
print('gun: drawing %04x-%04x, changing %04x-%04x'%(ex,ex+need,GUNR,GUNR+rows)); ext('GUNC',need+rows); r=columns.row; n1=(0xfff0-0xf000-2309-2-1152-2-1)//3; syms.update(CLR0=0xf000,CLR1=0xf000+2309); ext('CLR2',3*(384-n1)+3); assert ex<=0xe800
CG=[(0xf000,32,r(0,1),384,0),(0,46,r(0,11),384,0x60),(0,32,r(1,1),384,0),(0,46,r(1,11),n1,0x60),(syms['CLR2'],46,r(1,11)+n1,384-n1,0x60)]
P.update(CGL=[c[0]&255 for c in CG],CGH=[c[0]>>8 for c in CG],CGC=[c[1] for c in CG],CGSL=[c[2]&255 for c in CG],CGSH=[c[2]>>8 for c in CG],CGEL=[c[2]+c[3]&255 for c in CG],CGEH=[c[2]+c[3]>>8 for c in CG],CGR=[c[4] for c in CG])
print('pictures and gun up to %04x'%ex)
P.update(TSL=[0]*len(NSL)*2,TSH=[0]*len(NSL)*2,SITL=[0]*52,SITH=[0]*52)
for k,v in {**T,**P}.items(): syms['d_'+k]=v
# ---- macros
def m_getv():
    o=''
    for k,(sa,sb) in enumerate(((1,1),(0,1),(0,0),(1,0))):
        o+=f'gv{k}: lda frame\n sta VS,y\n sty vtx\n'
        for s,p,v,r in ((sa,'ap','ap','r'),(sb,'bp','af','f')):
            for h,q in(('l',p),('h',p+'2')): o+=(f' lda ({q}),y\n' if s else f' lda {v}{h}\n')+(' sec\n' if h=='l' else '')+(f' sbc {v}{h}\n' if s else f' sbc ({q}),y\n')+f' sta {r}{h}\n'
        o+=' jmp gvf\n'
    return o+'GVL: .byte <gv0,<gv1,<gv2,<gv3\nGVH: .byte >gv0,>gv1,>gv2,>gv3\n'
def m_vptr(a,b):
    o=''
    for p,k in((a,0),(b,2)):
        for i,q in enumerate((p+'p',p+'p2')): o+=f' lda VTL,x\n clc\n adc #{(k+i)*len(vs)&255}\n sta {q}\n lda VTH,x\n adc #{(k+i)*len(vs)>>8}\n sta {q}+1\n'
    return o
def m_qv():        # r and f shifted left until the top bit of f is set, by the number of the leading bit of its high byte
    return ' .align 256\nQV:'+''.join(f' ldx fh\n lda SL{n},x\n ldx fl\n ora SR{n},x\n sta f8\n ldx rh\n lda SL{n},x\n ldx rl\n ora SR{n},x\n jmp qco\n' for n in range(7,0,-1))
def m_pv():        # dx and dy shifted by the same amount, so that the larger one has 7 bits
    o=[' lda dxh\n lsr\n sta dx8\n lda dyh\n lsr\n sta dy8\n jmp pvx\n',' lda dxh\n sta dx8\n lda dyh\n sta dy8\n jmp pvx\n']
    o+=[''.join(f' ldy d{a}h\n lda SL{n},y\n ldy d{a}l\n ora SR{n},y\n sta d{a}8\n' for a in 'xy')+' jmp pvx\n' for n in range(1,7)]
    at=[0,13,24]+[24+27*i for i in range(1,6)]; P['PJ'][:]=at; return ' .align 256\nPV:'+''.join(o)
def m_keys():      # one row of the keyboard matrix at a time
    o=''
    for i,r in enumerate(sorted({k[0] for k in keys})):
        o+=f' lda #{r}\n sta $e810\n lda $e812\n eor #$ff\n beq ky{i}\n tay\n'
        for j,k in enumerate([k for k in keys if k[0]==r]): o+=f' tya\n and #{1<<k[1]}\n beq ky{i}{j}\n lda kt\n ora #{k[2]}\n sta kt\nky{i}{j}:\n'
        o+=f'ky{i}:\n'
    return o
def m_hp(p):       # A = height -> pointer into the table of screen positions
    return f' sta hm\n lda ez\n sec\n sbc hm\n bcs h{p}d\n eor #$ff\n adc #1\n tay\n lda LHL,y\n clc\n adc eol\n sta {p}\n lda LHUH,y\n adc eoh\n sta {p}+1\n jmp h{p}x\nh{p}d: tay\n lda LHL,y\n clc\n adc eol\n sta {p}\n lda LHDH,y\n adc eoh\n sta {p}+1\nh{p}x:'
TRW=''' lda LHL,y
 clc
 adc tfl
 sta q0
 lda LHUH,y
 adc tfx
 sta q0+1
 ldy #0
 lda (q0),y
'''
def m_trow(n): # screen row (128 = first, 137 = eye level) of height A for the thing with size tfh,tfl
    return f' sta hm\n lda ez\n sec\n sbc hm\n bcs tr{n}\n eor #$ff\n adc #1\n tay\n'+TRW+f' eor #$ff\n sec\n adc #137\n jmp tz{n}\ntr{n}: tay\n'+TRW+f' clc\n adc #137\ntz{n}:'
def m_pics(): return ' lda #CTL+8                ; pictures in\n jsr ctlset\n'
def m_open(*a): return ' lda #8\n'+''.join(f' sta tops+{i}\n' for i in range(48))+' lda #152\n'+''.join(f' sta bots+{i}\n' for i in range(48))
def m_loops(): return columns.loops()
LUGEN=''' lda #CTL                  ; logarithm of cos a + x sin a for 191 angles and 48 columns
 sta bank
 sta $fff0
 lda #0
 sta p2
 lda #$90
 sta p2+1
 ldx #0
lg1: lda I_U0L,x
 sta uul
 lda I_U0H,x
 sta uuh
 stx t6
 ldy #0
lg2: lda uul
 sta t0
 ldx #0
 lda uuh
 cmp #$f6                  ; a hair below zero
 bcs lg5
 ora t0
 beq lg5
 lda uuh
 bmi lg4
lg3: inx
 cpx #7
 beq lg5
 asl t0
 rol
 bpl lg3
lg4: sty t1
 tay
 lda I_LOGT,y
 ldy t1
 sec
 sbc M40,x
 bcs lg6
lg5: lda #0
lg6: sta (p2),y
 ldx t6
 clc
 lda uul
 adc I_STL,x
 sta uul
 lda uuh
 adc I_STH,x
 sta uuh
 iny
 cpy #48
 bne lg2
 lda p2
 clc
 adc #48
 sta p2
 bcc lg7
 inc p2+1
lg7: inx
 cpx #191
 bne lg1
'''
def m_boot():
    """letters first, then the interrupts: the title is alive while the tables are calculated"""
    o=''.join(f' lda #{b}\n sta $fff0\n lda #<irqram\n sta $fffe\n lda #>irqram\n sta $ffff\n' for b in(0xe0,0xe8))
    return o+f""" lda #$e8
 sta $fff0
 lda #<I_NIB
 sta p1
 lda #>I_NIB
 sta p1+1
 lda #<STRIP
 sta p2
 lda #>STRIP
 sta p2+1
 lda #0
 sta t3                    ; which half of the byte
 lda #48
 sta t2
bt1: ldy #0
 sty t0                    ; the two dots above
bt2: lda #0
 cpy #9
 beq bt4
 jsr nib
bt4: sta t1
 tax
 lda QUADT,x
 sta (p2),y
 txa
 asl
 asl
 and #12
 ora t0
 tax
 lda QUADT,x
 pha
 lda t1
 lsr
 lsr
 sta t0
 tya
 clc
 adc #120
 tay
 pla
 sta (p2),y
 tya
 sec
 sbc #120
 tay
 iny
 cpy #10
 bne bt2
 lda #10
 dec t2
 beq bt6
 ldx t2
 cpx #36
 beq bt5
 cpx #24
 beq bt5
 cpx #12
 bne bt5a
bt5: lda #130
bt5a: clc
 adc p2
 sta p2
 bcc bt1
 inc p2+1
 bne bt1
bt6: lda #1
 sta boot
 sta bcnt
 lda #60
 sta lwt
 ldy #0
 jsr letters
 lda #$e0
 sta bank
 sta $fff0
 ldy #TX_WAIT
 jsr say
 ldx #0                    ; the code that changes heads in the middle of their rows: one part for the lower halves, one to go back
bh1: ldy #0
bh2: lda HTPL,y
 sta SWC,x
 sta RSC,x
 inx
 iny
 cpy #33
 bne bh2
 lda #$ea                  ; (going back does all rows in one go)
 sta RSC-1,x
 cpx #198
 bne bh1
 lda #$60
 sta RSC+98
 sta RSC+197
 lda #<T148
 sta hfl
 sta hfl+1
 lda #$80                  ; no gun
 sta gvx
 sta gvx+1
 lda #>T148
 sta hfh
 sta hfh+1
 lda #$40
 sta $e84b
 lda #$7f
 sta $e84e
 lda #$c0
 sta $e84e
 lda $e812
 cli
bt7: lda tick
 beq bt7
 ldx #0
 jsr mode
"""
def m_init():
    """fills the tables that are computed here or kept in the extra memory"""
    o=' lda #<irqram\n sta $fffe\n lda #>irqram\n sta $ffff\n'
    for n,d in [*IMG,('MX',0)]: o+=copy(f'I_{n}',SMALL['X'][0] if n=='MX' else EXT[n])
    o+=' lda #$e8\n sta bank\n sta $fff0\n lda #<irqram\n sta $fffe\n lda #>irqram\n sta $ffff\n'
    for n in ART: o+=copy(f'I_{n}',EXT[n])
    o+=' lda #$e0\n sta bank\n sta $fff0\n'
    o+=' ldx #0\niq1: txa\n asl\n sta SL1,x\n'+''.join(f' asl\n sta SL{n},x\n' for n in range(2,8))+' txa\n lsr\n sta SR7,x\n'+''.join(f' lsr\n sta SR{n},x\n' for n in range(6,0,-1))+' inx\n bne iq1\n'
    return o+LUGEN
RELOC=f""" lda #0                    ; the loops for the second page: those of the first one with other addresses
 sta p1
 sta p2
 lda #>SET0
 sta p1+1
 lda #>SET1
 sta p2+1
rk0: ldy #0
 lda (p1),y
 sta (p2),y
 tax
 and #$0f                  ; how long is this instruction?
 cmp #$0c
 bcs rk3
 cmp #8
 beq rk1
 cmp #$0a
 beq rk1
 cpx #$20
 beq rk3
 txa
 and #$1f
 cmp #$19
 beq rk3
 txa
 beq rk1
 cmp #$40
 beq rk1
 cmp #$60
 beq rk1
 iny
 lda (p1),y
 sta (p2),y
rk1: tya
 sec
 adc p1
 sta p1
 sta p2
 bcc rk2
 inc p1+1
 inc p2+1
rk2: lda p1
 cmp #<SET0E
 lda p1+1
 sbc #>SET0E
 bcc rk0
 bcs rk9
rk3: iny
 lda (p1),y
 sta t0
 iny
 lda (p1),y
 tax
 and #$fc
 cmp #$80
 bne rk4
 lda t0                    ; the screen
 adc #<{48*18-1}
 sta t0
 txa
 adc #>{48*18-1}
 bne rk5
rk4: txa
 cmp #>SET0
 bcc rk5
 cmp #>SET0E+256
 bcs rk5
 adc #>SET1-SET0
rk5: sta (p2),y
 dey
 lda t0
 sta (p2),y
 iny
 bne rk1
rk9:
"""
SLOPES=''' ldx #NTS-1                ; the tables for steep edges
ts0: lda TSL,x
 sta p1
 lda TSH,x
 sta p1+1
 txa
 lsr
 tay
 lda TSN,y
 sta t0
 lda #$4d
 adc #0
 sta t1
 ldy #159
ts1: tya
 and #7
 cmp t0
 lda t1
 bcc ts2
 lda #$64
ts2: sta (p1),y
 dey
 cpy #255
 bne ts1
 dex
 bpl ts0
'''
SQUARES=""" lda #0                    ; quarter squares: SQ1[n] = n*n/4 , SQ2[n] = SQ1[n-255]
 sta SQ1L
 sta SQ1H
 sta t0
 sta t1
 ldx #1
iq2: txa                    ; n*n/4 grows by n/2
 lsr
 clc
 adc t0
 sta t0
 sta SQ1L,x
 lda t1
 adc #0
 sta t1
 sta SQ1H,x
 inx
 bne iq2
iq3: txa
 lsr
 ora #$80
 clc
 adc t0
 sta t0
 sta SQ1L+256,x
 lda t1
 adc #0
 sta t1
 sta SQ1H+256,x
 inx
 bne iq3
 ldy #255
iq4: lda SQ1L,x
 sta SQ2L,y
 lda SQ1H,x
 sta SQ2H,y
 lda SQ1L+1,x
 sta SQ2L+256,x
 lda SQ1H+1,x
 sta SQ2H+256,x
 inx
 dey
 cpy #255
 bne iq4
"""
def copy(a,b): return f' lda #<{a}\n sta p1\n lda #>{a}\n sta p1+1\n lda #{b&255}\n sta p2\n lda #{b>>8}\n sta p2+1\n jsr unlz\n'
def fill(b,n,v): return f' lda #{b&255}\n sta p2\n lda #{b>>8}\n sta p2+1\n lda #{n&255}\n sta t0\n lda #{n>>8}\n sta t1\n lda #{v}\n jsr ifill\n'
src=open('game.s').read()+open('engine.s').read()+open('things.s').read()+open('logo.s').read()
src=re.sub(r'^@(\w+)(.*)$',lambda m:globals()['m_'+m[1]](*m[2].split()),src,flags=re.M)
src=" .word nxt,10\n .byte $9e\n .byte 49,48,54,48,0\nnxt: .word 0\n .org 1060\n"+src
for k in T: src+=f' .align 256\n{k}: .data d_{k}\n'
src+=' .align 256\n'
for p in(0,1): src+=f' .align 256\nSPC{p}:'+''.join(f' .byte $a4,vm+{r},$b1,tp,$f0,3,$9d,<{columns.row(p,r+1)},>{columns.row(p,r+1)}\n' for r in range(18))+' .byte $60\n'
src+='SPCH: .byte >SPC0,>SPC1\n'+f'SPEH: .byte >STE0,>STE1\nSP10: .byte {columns.row(0,10)-1&255},{columns.row(1,10)-1&255},{columns.row(0,10)-1>>8},{columns.row(1,10)-1>>8}\n'
src+=''.join(f'M_{k}: .byte '+','.join(map(str,sc(v)))+',0\n' for k,v in MSG.items())
for k in P: syms['d_'+k]=P[k]
tab=lambda n,l:n+'L: .byte '+','.join('<'+x for x in l)+'\n'+n+'H: .byte '+','.join('>'+x for x in l)+'\n'
src+='TABLES:\n'
src+=''.join(f'X_{k}: .byte '+','.join(map(str,sc(v[2])))+',0\n' for k,v in TX.items())+tab('TXT',['X_'+k for k in TX])+tab('MSG',['M_'+k for k in MSG])+tab('FRM',[f'SPRD+{280*i}' for i in range(len(FR_))])+''
syms['d_NIB']=[x|y<<4 for x,y in zip(nib[::2],nib[1::2])]
EXTI=['NIB']+[n for n,_ in IMG]+list(TMP)
for n,d in TMP.items(): syms['d_'+n]=d
HELP="""; the next half byte
nib: ldx #0
 lda (p1,x)
 ldx t3
 beq ni1
 dec t3
 lsr
 lsr
 lsr
 lsr
 inc p1
 bne ni2
 inc p1+1
ni2: rts
ni1: inc t3
 and #15
 rts
; unpack from p1 to p2, see pack.py
unlz: ldy #0
 lda #$80
 sta t2
uz1: jsr uznum                 ; characters as they are
 sta t0
uz2: lda (p1),y
 jsr uzput
 inc p1
 bne uz3
 inc p1+1
uz3: dec t0
 bne uz2
 jsr uzbit
 bcc uz6                   ; again from the same distance
 bcs uz5
uz4: jsr uzbit
 bcc uz1
uz5: jsr uznum
 cmp #64
 beq uz9
 sbc #0
 sta t4
 lda (p1),y
 sta t3
 inc p1
 bne uz6
 inc p1+1
uz6: jsr uznum
 sta t0
 sec
 lda p2
 sbc t3
 sta t5
 lda p2+1
 sbc t4
 sta t6
uz7: lda (t5),y
 jsr uzput
 inc t5
 bne uz8
 inc t6
uz8: dec t0
 bne uz7
 beq uz4
uzput: sta (p2),y
 inc p2
 bne uz9
 inc p2+1
uz9: rts
uzbit: asl t2
 bne uz9
 lda (p1),y
 inc p1
 bne uzb
 inc p1+1
uzb: rol
 sta t2
 rts
uznum: lda #1
 sta t1
uzn: jsr uzbit
 bcc uzm
 jsr uzbit
 rol t1
 bne uzn
uzm: lda t1
 rts
ifill: ldy #0
 tax
if1: txa
 sta (p2),y
 iny
 bne if2
 inc p2+1
if2: lda t0
 bne if3
 dec t1
if3: dec t0
 lda t0
 ora t1
 bne if1
 rts
"""
for z,v in PUT.items(): syms['d_M'+z]=pack.pack(v)
for n,d in IMG: syms['d_'+n]=pack.pack(d)
EXTI.append('MX'); I=lambda L: ''.join(f'I_{n}: .data d_{n}\n' for n in L)
# what comes last goes where the start code and its data have been, so this part is in between
src+='IMAGE:\n'+m_boot()+m_init()+' jmp final\nHPAD:\nHTPL: .byte $a2,0'+''.join(f',$a9,0,$9d,{k},0' for k in range(6))+',$60\nHELP:\n'+HELP+'final:\n'+copy('I_MW',SMALL['W'][0])+copy('I_MZ',SMALL['Z'][0])+RELOC+SLOPES+SQUARES+open('start.s').read()+I(['MW','MZ'])+'HEND:\nPACKED:\n'
def place(fill,rest):      # tables go into the gaps before code and tables that must begin with a page, the others to the mark TABLES
    i=iter(range(99)); tab=lambda L: ''.join(f'{k}: .data d_{k}\n' for k in L)
    def gap(m): n=next(i); return f'AG{n}:\n'+tab(fill.get(n,[]))+m[0]
    return re.sub(r'^ \.align 256\n',gap,src,flags=re.M).replace('TABLES:\n','TABLES:\n'+tab(rest))
TSA=[ZS-160*(i+1) for i in range(NTM)]+[0xfff0-160*(i+1) for i in range(2*len(NSL)-NTM)]      # the tables for steep edges: some below the program's data, some in the extra memory
SET1=syms['SET1']=SMALL['X'][0]+len(PUT['X'])+255&~255                      # the loops for the second page
syms['d_TSL'],syms['d_TSH']=[[v>>k&255 for v in TSA] for k in(0,8)]
def assemble2(s):
    for k in columns.SECOND: syms[k]=SET1
    for _ in range(2):                                      # twice: the first time shows where they are
        code,sy=assemble(s,0x401,dict(syms))
        for k,v in columns.SECOND.items(): syms[k]=sy[v]-sy['SET0']+SET1
        for n,k in(('L',0),('H',8)): syms['d_SIT'+n]=[sy[v]>>k&255 if v else 0 for v in SITES]
    return code,{**sy,**{k:syms[k] for k in columns.SECOND}}
def packed(s,room):                                        # the packed data: first into the room before the unpacking code, the rest to the end
    L=sorted([*ART,*EXTI],key=lambda n:-len(syms['d_'+n])); A=[]
    for n in L:
        if len(syms['d_'+n])<=room: A.append(n); room-=len(syms['d_'+n])
    return s.replace('HPAD:\n','HPAD:\n'+I(A)).replace('PACKED:\n',I([n for n in L if n not in A])) 
code,sy=assemble2(packed(place({},list(P)),0)); left=sorted(P,key=lambda k:-len(P[k])); fill={}
for n in range(99):
    if f'AG{n}' not in sy: break
    room=-sy[f'AG{n}']&255
    for k in left[:]:
        if len(P[k])<=room: fill.setdefault(n,[]).append(k); left.remove(k); room-=len(P[k])
full=place(fill,left); code,sy=assemble2(packed(full,0)); full=packed(full,WORK-sy['HELP']-40); code,sy=assemble2(full); n=WORK-sy['HELP']                       # the unpacking code has to be in the work ram already
if n>0: full=full.replace('HPAD:\n','HPAD:'+''.join(' .byte '+','.join(['0']*min(99,n-i))+'\n' for i in range(0,n,99)))
code,sy=assemble2(full); end=0x401+len(code)
assert sy['start']==1060,sy['start']; assert len({sy[k]>>8 for k in('iv','i318','i10','i148','irow','iface','igun')})==1; print('program up to %04x of %04x, second loops %04x-%04x of %04x, load image up to %04x'%(sy['IMAGE'],ZS-160*NTM-356,SET1,SET1+sy['SET0E']-sy['SET0'],min(TSA[NTM:]+[0xfff0]),end)); assert sy['IMAGE']+356<=ZS-160*NTM and sy['HELP']>=WORK and sy['HEND']<=WEND and len(columns.LOOPS)==sy['NLOOP'] and all(code[sy[l+'r']+1-0x401]>128 for l in columns.LOOPS if l not in columns.SECOND and l not in columns.FAR) and all(sy[l]&255 for l in columns.FAR) and sy['SET0']&255==0 and SET1+sy['SET0E']-sy['SET0']<=min(TSA[NTM:]+[0xfff0]) and end<=0x8000,(hex(sy['IMAGE']),hex(end))
open(OUT+'.prg','wb').write(b'\x01\x04'+code)
open(OUT+'.lbl','w').write(''.join(f'al {v:06x} .{k}\n' for k,v in sorted(sy.items()) if isinstance(v,int)))
