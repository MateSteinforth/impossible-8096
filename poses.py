"""python3 poses.py record|run [-h] [-r rooms] [-w [-l]]: fixed moments of a game (from the bot), drawn again by the present version: comparable cycles.
-h: only the most expensive third of the last full run, -w: by function, -l: by label"""
import os,sys,json,re,collections; os.environ['SIM']='1'
import t
KEYS='pxl pxh pyl pyh psec ez ang'.split(); ARR='txl txh tyl tyh tsec ttyp tst ttm tz'.split(); F=os.environ.get('POSES') or os.path.join(os.environ.get('TMPDIR','/tmp'),'poses.json')
import level
NT=len(level.THINGS)+8; NS=len(level.S)
if sys.argv[1]=='record':
    rec=[]
    class B(t.Pet):
        n=0
        def go(s,n=1,**k):
            super().go(n,**k)
            if s.at()==s.l['main']:
                B.n+=1
                if B.n%7==0 and len(rec)<300: rec.append(dict({k:s[k] for k in KEYS},**{a:list(s.rd(a,NT)) for a in ARR},SC=list(s.rd('SC',NS)),SHEAD=list(s.rd('SHEAD',NS)),TNEXT=list(s.rd('TNEXT',NT)),SCNT=list(s.rd('SCNT',NS))))
    t.Pet=B; sys.argv=['bot.py','','god']; exec(open('bot.py').read().replace("    s=st(); print(f'","    s=st(); 0 and print(f'")); json.dump(rec,open(F,'w')); print(len(rec),'poses'); sys.exit()
R=json.load(open(F)); HV=os.path.join(os.environ.get('TMPDIR','/tmp'),'heavy.json')
if '-h' in sys.argv: R=[R[i] for i in json.load(open(HV))]                # only the most expensive third of the last full run
if '-r' in sys.argv: q=sys.argv[sys.argv.index('-r')+1].split(','); R=[r for r in R if level.S[r['psec']]['n'] in q]      # only these rooms
TOT=[]; p=t.Pet(label='title'); p.brk('main'); p.m.ram[p.l['inj']]=64
while p.at()!=p.l['main']: p.go()
p.m.ram[p.l['inj']]=0
for i in range(3): p.go()
p.brk('render'); p.brk('rnp'); p.brk('rnw'); p.brk('rn2w'); p.brk('sprites'); p.brk('drawgun'); T=collections.Counter(); W=[]
f0=None; import hashlib; H=hashlib.md5()
for r in R:
    while p.at()!=p.l['render']: p.go()
    for k in KEYS: p.m.ram[p.l[k]]=r[k]
    for a in ARR+['SC','SHEAD','TNEXT','SCNT']:
        for i,v in enumerate(r[a]): p.m.ram[p.l[a]+i]=v
    if f0 is None: f0=p.flat()
    c={}; prev=None
    while p.at()!=p.l['drawgun']:
        a=p.at()
        if prev and not (prev=='walls' and a==p.l['rn2w']): c[prev]=c.get(prev,0)+p.m.cyc-t0; prev=None
        if prev is None: prev={p.l['render']:'setup',p.l['rnp']:'wait',p.l['rnw']:'setup',p.l['rn2w']:'walls',p.l['sprites']:'sprites'}[a]; t0=p.m.cyc
        p.go()
    c[prev]=c.get(prev,0)+p.m.cyc-t0
    for k,v in c.items(): T[k]+=v
    TOT.append(sum(v for k,v in c.items() if k!='wait'))
    W.append(c['walls']); H.update(bytes(p.m.ram[p.l['tops']:p.l['tops']+48])); 
n=len(R)
if '-h' not in sys.argv and '-r' not in sys.argv: json.dump(sorted(range(n),key=lambda i:-TOT[i])[:n//3],open(HV,'w'))
W.sort(); print('  '.join(f'{k} {T[k]/n:.0f}' for k in('setup','walls','sprites')),'| walls median %d 90%% %d max %d'%(W[n//2],W[n*9//10],W[-1]),'| total %.0f'%(sum(T[k] for k in('setup','walls','sprites'))/n))
if '-w' in sys.argv:                                         # by function: every label belongs to the last of these before it
    MAIN='umul mul168 delta rotp rot2 gv0 gvf negr qrat QV qco render rnp rnw rnc sector wall ppq plane so0i shd0 vs0 sg0i fp0i p001i so1i shd1 vs1 sg1i fp1i p101i LPL snap prep PV pvx sprites drawent thlabel todelta drawgun irqram joy sound STB0 STB1 SPC0 main move collide doors weapon think monster GUNC title'.split()
    L=[(0,'other')]+sorted((p.l[k],k) for k in MAIN if k in p.l); G=collections.Counter(); inv={}
    for k,c in p.flat().items():
        a=p.l[k]; g=[n for v,n in L if v<=a][-1]; g={'STB0':'chains','STB1':'chains'}.get(g,re.sub(r'^(so|sg|vs|shd|fp|p)[01](.*)$',r'\1*',g)); G[g]+=c-f0.get(k,0)
    for k,c in p.flat().items():
        if '-l' in sys.argv: inv[k]=c-f0.get(k,0)
    print('  '.join(f'{k} {c/n:.0f}' for k,c in G.most_common(40)))
    if '-l' in sys.argv: print('  '.join(f'{k} {c/n:.0f}' for k,c in sorted(inv.items(),key=lambda x:-x[1])[:80]))
