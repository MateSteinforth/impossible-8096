"""where do the cycles go, in VICE? python3 prof.py x y angle: samples the program counter. bench.py is exact, but runs in the simulator"""
import sys,time,socket,re,subprocess,os
from t import Pet
import level
def text(p,cmds):
    pass
P=Pet(label='title'); P.brk('main'); P.wr('inj',64); P.go(); P.wr('inj',0); x,y,a=map(int,sys.argv[1:4]); s=level.where(x,y)
P.wr('pxl',0,x,0,y,s); P.wr('ang',a); P.wr('ez',min(255,level.S[s]['f']+42)); P.go(3)
import collections,struct
# sample by single stepping whole instructions: one frame = ~30000 instructions, so sample the exec trace via 'advance n'
lab=sorted((v,k) for k,v in P.l.items() if 0x400<=v<0x7000 and not k.startswith('d_'))
top='umul mul168 delta rotp rot2 gv0 gvf qrat QV render rnp rnw rnc sector wall ppq plane so0i shd0 vs0 sg0i fp0i p001i so1i shd1 vs1 sg1i fp1i p101i LPL snap prep sprites drawent STB0 STB1 SPC0 PV irq sound move collide inside wdist doors weapon think monster rand drawgun showmsg clock status'.split()
pts=sorted((P.l[k],k) for k in top if k in P.l)
c=collections.Counter(); n=0
t0=P['tick']
def regs():
    d=P.req(0x31,b'\0'); k,=struct.unpack('<H',d[:2]); o=2; r={}
    for _ in range(k): l=d[o]; r[d[o+1]]=int.from_bytes(d[o+2:o+1+l],'little'); o+=l+1
    return r[3]
import random
for i in range(1500):
    P.req(0x71,struct.pack('<BH',0,random.randint(200,500)))
    while P.msg()[0]!=0x62: pass
    pc=regs(); nm='rom'
    for v,k in pts:
        if v<=pc: nm=k
    if pc>=0x8000: nm='rom'
    c[nm]+=1; n+=1
for k,v in c.most_common(24): print(f'{k:8} {100*v/n:5.1f}%')
P.close()
