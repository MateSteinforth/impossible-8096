#!/usr/bin/env python3
"""DOOM for the PET 8096: builds doom.prg from engine.s, game.s and level.py"""
import math,os,re
from asm6502 import assemble
import level,art
OUT=os.environ.get('OUT','doom')
CG=open('/Applications/vice-arm64-gtk3-3.10/VICE.app/Contents/Resources/share/vice/PET/characters-2.901447-10.bin','rb').read()
vs,W=level.build(); S=level.S
# ---- shades: per texture five characters from dark to bright
LINE=[0x63,0x45,0x44,0x43,0x40,0x46,0x52,0x64]            # thin line at pixel row 0..7
LOW=[0xa0,0xe3,0xf7,0xf8,0x62,0x79,0x6f,0x64]             # filled from pixel row 0..7 down
UPP=[0x20,0x63,0x77,0x78,0xe2,0xf9,0xef,0xe4]             # filled above pixel row 0..7
STY=[[0x2e,0x5b,0x66,0xdb,0xa0,0xa0,0xa0,0xa0],[0x2e,0x72,0x66,0xf2,0xa0,0xa0,0xa0,0xa0],
     [0x3a,0x5d,0x66,0xdd,0xa0,0xa0,0xa0,0xa0],[0x2d,0x43,0x66,0xc3,0xc3,0xa0,0xa0,0xa0]]
WCH=[c for t in STY for c in t]
bright=lambda k: k&7>=3
EDT=[(WCH[k] if f==0 else LOW[f] if bright(k) else LINE[f]) for k in range(32) for f in range(8)]
EDB=[(0x2e if f==0 else UPP[f] if bright(k) else LINE[f]) for k in range(32) for f in range(8)]
SEAM=[0xe5 if bright(k) else 0x65 for k in range(32)]
SHD=[]
for base in range(8):
    for h in range(64):
        d=133/max(h,.7); SHD.append(max(1,min(4,round(1.1*base+1.1-1.0*max(0,math.log2(d/7))))))
sq=lambda n:n*n//4
T=dict(SINM=[round(255*abs(math.sin(a*math.pi/128))) for a in range(256)],SINS=[128 if a>128 else 0 for a in range(256)],
 MLT=[0]*256,MHT=[0]*256,RCR=[0]*256,COLT=[round(40*i/255) for i in range(256)],FR=[i>>5 for i in range(256)],EDT=EDT,EDB=EDB,SHD=SHD,
 SQ1L=[sq(i)&255 for i in range(512)],SQ1H=[sq(i)>>8 for i in range(512)],SQ2L=[sq(i-255)&255 for i in range(512)],SQ2H=[sq(i-255)>>8 for i in range(512)])
for i in range(256):
    fn=32768+i*128+64; T['RCR'][i]=min(255,round(255*32768/fn)); m=round(34048*32768/fn); T['MLT'][i]=m&255; T['MHT'][i]=m>>8
RD=[65535]+[min(65535,round(65536/d)) for d in range(1,81)]
keys=[(4,1,1),(2,1,2),(3,0,4),(3,1,8),(5,0,16),(5,1,32),(8,2,64),(3,4,128),(0,4,1),(2,7,2),(5,7,4),(3,7,8),(7,4,64),(7,7,2)]
P=dict(RDL=[v&255 for v in RD],RDH=[v>>8 for v in RD],WCH=WCH,LINE=LINE,SEAM=SEAM,OFF=[3*r for r in range(24)],
 KROW=[k[0] for k in keys],KBIT=[1<<k[1] for k in keys],KACT=[k[2] for k in keys],
 VXT=[v[0] for v in vs],VYT=[v[1] for v in vs],
 WV0=[w['a'] for w in W],WV1=[w['b'] for w in W],WN=[w['n'] for w in W],WTX=[w['t']<<3 for w in W],
 WNX=[round(255*abs(w['nx'])) for w in W],WNY=[round(255*abs(w['ny'])) for w in W],WNS=[(128 if w['nx']<0 else 0)|(64 if w['ny']<0 else 0) for w in W],
 WLL=[round(64*math.dist(vs[w['a']],vs[w['b']])+64)&255 for w in W],WLH=[round(64*math.dist(vs[w['a']],vs[w['b']])+64)>>8 for w in W],
 SF=[s['f'] for s in S],SC=[s['c'] for s in S],SFC=[s['fc'] for s in S],SCC=[s['cc'] for s in S],SW0=[s['w0'] for s in S],SW1=[s['w1'] for s in S],SK=[s['k'] for s in S])
GUNB=[150]*80
P['GUNB']=GUNB
# ---- things
F=art.sprites(); FR_=[f for v in F.values() for f in v]; first={}; n=0
for k,v in F.items(): first[k]=n; n+=len(v)
colmajor=lambda f:[f[r][c] for c in range(20) for r in range(14)]
SPR=[v for f in FR_ for v in colmajor(f)]
tt=[('imp',0,0,0),('imp',5,7.5,60),('sol',4.6,7,30),('imp',6.6,11,255),('med',4,5,0),('amm',4,5,0),('key',4,5,0),('arm',4,5,0),('bar',4.5,6,10),('fir',3.5,4,0),('exp',6.6,8,0)]
P.update(TFRM=[first[t[0]] for t in tt],TWK=[min(255,round(t[1]*8*4.812)) for t in tt],THT=[round(t[2]*8) for t in tt],THP0=[t[3] for t in tt],
 SHOT=[1 if i in(1,2,3,8) else 0 for i in range(11)],STFR=[0,0,2,3,4,5],DMG=[75,70,60,50,40,32,26,22,18,15,12,10,9,8,7,6],
 USL=[0]+[(20*256//w)&255 for w in range(1,134)],USH=[0]+[20*256//w>>8 for w in range(1,134)],
 VSL=[0]+[(14*256//w)&255 for w in range(1,255)],VSH=[0]+[14*256//w>>8 for w in range(1,255)],
 M14L=[14*i&255 for i in range(20)],M14H=[14*i>>8 for i in range(20)],SPO=[9*i for i in range(23)],
 T0X=[t[1] for t in level.THINGS],T0Y=[t[2] for t in level.THINGS],T0S=[level.where(t[1],t[2]) for t in level.THINGS],T0T=[t[0] for t in level.THINGS],
 SC0=[s['c'] for s in S])
doors=[i for i,s in enumerate(S) if s['k'] in(level.DOORK,level.LOCKED,level.SECRET)]
P.update(DSEC=doors,DTOP=[S[i]['f']+64 for i in doors])
SND=dict(ITEM=(120,-6,0x0f,0,10),GROWL=(190,3,0x33,31,18),SHOT=(20,9,0x35,127,22),SHOT2=(40,12,0x35,63,12),FIRE=(60,8,0x0f,31,16),BOOM=(60,6,0x5d,127,28),
 PAIN=(150,-4,0x0f,15,10),DIE=(90,6,0x0f,31,24),DEAD=(80,4,0x0f,15,40),OUCH=(180,4,0x33,31,8),NO=(230,0,0x0f,0,8),DOOR=(240,-3,0x0f,7,26))
for i,k in enumerate(('SFF','SFD','SFP','SFN','SFT')): P[k]=[v[i]&255 for v in SND.values()]
sc=lambda t:[ord(c)-64 if 'A'<=c<='Z' else ord(c) for c in t]
MSG=dict(MED='YOU FEEL BETTER.',AMM='TEN MORE SHELLS.',KEY='YOU GOT THE KEY!',ARM='ARMOR!',LOCK='THIS DOOR NEEDS A KEY.',DEAD='YOU ARE DEAD. PRESS SPACE.')
TX=['     FOR THE CBM 8096       ','PRESS SPACE TO PLAY',"W/S WALK    A/D TURN    Q/E SIDESTEP    SPACE FIRE    RETURN OPEN",
 'FIND THE KEY. FIND THE EXIT. OR USE THE NUMBER PAD.','E1M1 IS CLEAR.','KILLS      OF','TIME      :']
for i,t in enumerate(TX): P['TX%d'%(i+1)]=sc(t)
P['TX8']=[0]
P.update(BAR1=sc('AMMO '),BAR2=sc('HEALTH'),BAR3=sc('ARMOR'),KEYT=[0xda,32]+[c|128 for c in sc('KEY')],
 DIGS=[v for d in art.digits()+[[[32]*3]*3] for r in d for v in r],FACES=[v for f in art.faces() for r in f for v in r],FACO=[24*i for i in range(5)])
P['LOGO']=[v for r in art.logo() for v in r]; P['SPRD']=SPR; P['GUND']=[v for g in art.gun() for r in g for v in r]
# ---- memory
zp='''p1,2 p2,2 p3,2 p4,2 c1,2 c2,2 c3,2 c4,2 s1,2 s2,2 s3,2 s4,2 shp,2 mlo mq dl dh tl th oxl oxh oyl oyh dxl dxh dyl dyh sdx sdy ssin scos
rl rh fl fh er,8 eq,4 mrl mrh mfl mfh vsv vtx cnt rs idx shn col,5 scl sch x0,3 scl4 sch4 t0 t1 t2 t3 t4 t5 t6 hm hs ylo xd xk ei ss rdh_ rdl_ dsl dsh dsm ffl
yl,5 yh,5 sll,5 slh,5 fto fch gch fch_ cch sec wi wend wx1 wx2 xs xe clp nsec uf lf open tt bb k tex wch wchn qh qt nsn nvis frame ang
pxl pxh pyl pyh psec ez keys kt tick ltick dt csec crad ddl ddh sT,2 sB,2 frb,2 tp,2 q0,2 ul uh usl ush r0 r1 thing vm,22 msg,2 cbf ca know klat'''
syms={}; a=2
for z in zp.split():
    n,_,l=z.partition(','); l=int(l or 1)
    if a<=0x90<a+l or a==0x91: a=0x92
    syms[n]=a; a+=l
assert a<=256,hex(a); print('zero page up to %02x'%a)
syms['scl']=syms['col']+5; syms['sch']=syms['scl']+1      # col+4, scl+4, sch+4 are the right end
a=WORK=0x6b00
NSNAP=6; NT0=len(level.THINGS); NT=NT0+8
VARL=[(k,1) for k in 'vars sdur sfr sfd sfp sfn dbl scx twk tht tzz top bot nrow wid lx rx vsl vsh seen nlist tgt mdt pdt alert health ammo armor key dead won hud ouch kills gunt usek fwall chit msgt nuke frac secs mins vend'.split()]
for n,l in (('BUF',1760),('tops',80),('bots',80),('VS',128),('VRL',128),('VRH',128),('VFL',128),('VFH',128),('QS',40),('QA',40),('QB',40),('VP',128),('VCOL',128),('VSCL',128),('VSCH',128),('SNS',8),('SNA',8),('SNB',8),('LKEY',12),('LIDX',12),('SNAPB',160*NSNAP),('inj',1),('seed',1),('psave',5),('oldp',5),*VARL,*[(k,NT) for k in 'txl txh tyl tyh tsec ttyp tst ttm thp tvis tvx tvy tz'.split()],('SCNT',len(S)),('dst',8),('dtm',8)): syms[n]=a; a+=l
print('work ram up to %04x'%a); assert a<0x8000,hex(a)
sx,sy=38,122; syms.update(STX=sx,STY=sy,STS=level.where(sx,sy),KN=len(keys),NT=NT,NT0=NT0,NSNAP=NSNAP,NS=len(S),ND=len(doors),NMON=sum(t[0]<4 for t in level.THINGS),SWITCH=[i for i,w in enumerate(W) if w['sw']][0],
 ARX=74,ARY=184,ARS=level.where(74,184),VARS=syms['vend']-syms['vars'],**{'SFX_'+k:i for i,k in enumerate(SND)},**{'MS_'+k:i for i,k in enumerate(MSG)})
assert syms['VARS']<256
P['ROWL']=[(syms['BUF']+80*r)&255 for r in range(23)]; P['ROWH']=[(syms['BUF']+80*r)>>8 for r in range(23)]
P['GROWL']=[(syms['BUF']+80*(13+r)+30)&255 for r in range(9)]; P['GROWH']=[(syms['BUF']+80*(13+r)+30)>>8 for r in range(9)]
for i in range(NSNAP):
    for n,o in (('SNT',0),('SNB',80)):
        v=syms['SNAPB']+160*i+o; P.setdefault(n+'L',[]).append(v&255); P.setdefault(n+'H',[]).append(v>>8)
for k,v in {**T,**P}.items(): syms['d_'+k]=v
base=syms['SHDBASE']=0
# ---- macros
def term(p,sx_,neg,acc):
    """acc += d*p (d = magnitude at sx_+l/h) with sign sgn(d)^sgn(p)^neg"""
    d,sg=('dx','sdx') if sx_=='x' else ('dy','sdy'); s='scos' if p=='c' else 'ssin'; L=f'{p}{sx_}'
    return f""" ldy {d}l
 lda ({p}1),y
 cmp ({p}2),y
 lda ({p}3),y
 sbc ({p}4),y
 sta tl
 ldy {d}h
 sec
 lda ({p}1),y
 sbc ({p}2),y
 tax
 lda ({p}3),y
 sbc ({p}4),y
 sta th
 txa
 clc
 adc tl
 sta tl
 bcc x{L}1
 inc th
x{L}1: lda {sg}
 eor {s}
 {'bpl' if neg else 'bmi'} x{L}2
 lda {acc}l
 clc
 adc tl
 sta {acc}l
 lda {acc}h
 adc th
 sta {acc}h
 {'bcc' if 0 else 'jmp'} x{L}3
x{L}2: lda {acc}l
 sec
 sbc tl
 sta {acc}l
 lda {acc}h
 sbc th
 sta {acc}h
x{L}3:
"""
def m_xform(): return "xform: lda #0\n sta rl\n sta rh\n sta fl\n sta fh\n"+term('c','y',0,'r')+term('s','x',1,'r')+term('c','x',0,'f')+term('s','y',0,'f')+" rts\n"
def m_mids():
    o='midq:'
    for i,(q,m) in enumerate((('0','r'),('2','f'))):
        o+=f""" lda er+{q},x
 clc
 adc eq+{q}
 sta m{m}l
 lda er+{int(q)+1},x
 adc eq+{int(q)+1}
 bvs md{i}
 cmp #$80
 bcc md{i}b
 bcs md{i}b
md{i}: eor #$80
 cmp #$80
 eor #$80
md{i}b: ror
 ror m{m}l
 sta m{m}h
"""
    return o+' rts\n'
def m_step(i,w): return f' lda yl+{i}\n clc\n adc sll+{i}\n sta yl+{i}\n lda yh+{i}\n adc slh+{i}\nst{w}{i}: .byte $90,2\n lda #255\n sta yh+{i}\n'
def m_clear(a,z): return ''.join(f' sta BUF+{80*r},x\n' for r in range(int(a),int(z)))
def m_blit(): return ''.join(f' lda BUF+{220*i},x\n sta $8000+{220*i},x\n' for i in range(8))
src=open('game.s').read()+open('engine.s').read()+open('things.s').read()
src=re.sub(r'^@(\w+)(.*)$',lambda m:globals()['m_'+m[1]](*m[2].split()),src,flags=re.M)
src=" .word nxt,10\n .byte $9e\n .byte 49,48,54,48,0\nnxt: .word 0\n .org 1060\n"+src
for k in T: src+=f' .align 256\n{k}: .data d_{k}\n'
src+=' .align 256\nFC:'+''.join(f' .byte $9d,<BUF+{80*r},>BUF+{80*r}\n' for r in range(23))+' .byte $60\n'
src+=' .align 256\nSPC:'+''.join(f' .byte $a4,vm+{r},$b1,tp,$f0,3,$9d,<BUF+{80*r},>BUF+{80*r}\n' for r in range(22))+' .byte $60\n'
src+=''.join(f'M_{k}: .byte '+','.join(map(str,sc(v)))+',0\n' for k,v in MSG.items())
for k in P: syms['d_'+k]=P[k]; src+=f'{k}: .data d_{k}\n'
tab=lambda n,l:n+'L: .byte '+','.join('<'+x for x in l)+'\n'+n+'H: .byte '+','.join('>'+x for x in l)+'\n'
src+=tab('MSG',['M_'+k for k in MSG])+tab('FRM',[f'SPRD+{280*i}' for i in range(len(FR_))])+tab('GUN',[f'GUND+{234*i}' for i in range(3)])
for hi in (0,1): src+=('WSH:' if not hi else 'WSHH:')+' .data d_WS%d\n'%hi
syms['d_WS0']=syms['d_WS1']=bytes(len(W))
_,sy=assemble(src,0x401,syms)
sh=[sy['SHD']+64*min(7,w['lit']) for w in W]; syms['d_WS0']=[v&255 for v in sh]; syms['d_WS1']=[v>>8 for v in sh]
code,sy=assemble(src,0x401,syms); end=0x401+len(code)
assert sy['start']==1060,sy['start']; print('program ends at %04x'%end); assert end<=WORK,hex(end)
open(OUT+'.prg','wb').write(b'\x01\x04'+code)
open(OUT+'.lbl','w').write(''.join(f'al {v:06x} .{k}\n' for k,v in sorted(sy.items()) if isinstance(v,int)))
