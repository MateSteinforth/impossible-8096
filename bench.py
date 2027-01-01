"""[VAR=n] python3 bench.py [-v] [-w]: the bot plays the whole level in the simulator; cycles per phase, and pictures a second. -v: per routine, -w: per label"""
import os,sys; os.environ['SIM']='1'
import t
V='-v' in sys.argv; FLAT='-w' in sys.argv; PH=dict(logic='main',prepare='render',wait='rnp',setup='rnw',walls='rn2w',sprites='sprites',gun='drawgun',status='frame_'); STOP=('title','main','victory'); TURN=('ir1a','turn')     # where the page is turned: in the interrupt, or in show
class B(t.Pet):
    rec=[]; turns=[]; low=[]; ready=False; cur=None
    def brk(s,l):
        a=super().brk(l)
        if l=='main' and not s.ready:
            s.ready=True; s.nm={s.l[v]:k for k,v in PH.items()}; s.stop={s.l[k] for k in STOP}
            for v in [*PH.values(),*TURN]: super().brk(v)
        return a
    def go(s,n=1,**k):
        if not s.ready: return super().go(n,**k)
        for _ in range(n):
            while 1:
                super().go(); a=s.at(); c=s.m.cyc
                if a in [s.l[x] for x in TURN]: k=s['tick']; B.T=getattr(B,'T',k)+((k-getattr(B,'T',k))&255); B.turns.append(B.T); continue       # a new picture goes up
                if a==s.l['rn2w']: B.low.append(s['lod'] if 'lod' in s.l else 0)
                if s.cur is not None: s.cur[s.last]=s.cur.get(s.last,0)+c-s.t
                if a==s.l['main']:
                    if s.cur: B.rec.append(s.cur)
                    else:
                        s.zero()
                        if 'SWC' in s.l: s.swaps(True)
                    s.cur={}
                s.last=s.nm.get(a,'other'); s.t=c
                if a in s.stop: break
t.Pet=B; keep={}
class C(B):
    def close(s): keep['p']=s
t.Pet=C; sys.argv=['bot.py','','god']
v=int(os.environ.get('VAR',0))             # VAR=1, 2...: the bot aims and keeps its distance a little differently, for more than one way through the level
exec(open('bot.py').read().replace('abs(d)>5:',f'abs(d)>{5+v%4}:').replace('[0]<34:',f'[0]<{34-3*v}:').replace("    s=st(); print(f'","    s=st(); 0 and print(f'"))
R=B.rec; q=lambda v,p: sorted(v)[min(len(v)-1,int(len(v)*p))]
print(f'{"":8}   mean  median     90%     max   of {len(R)} pictures')
work=[sum(v for k,v in r.items() if k!='wait') for r in R]
for k in PH: v=[r.get(k,0) for r in R]; print(f'{k:8}{sum(v)/len(v):7.0f}{q(v,.5):8}{q(v,.9):8}{max(v):8}')
print(f'{"work":8}{sum(work)/len(R):7.0f}{q(work,.5):8}{q(work,.9):8}{max(work):8}')
D=[b-a for a,b in zip(B.turns,B.turns[1:])]; n=len(D); print('each picture is shown for',{k:f'{100*D.count(k)/n:.1f}%' for k in sorted(set(D))},'video frames: %.1f pictures a second'%(50*n/sum(D)),'| low detail %.0f%%'%(100*sum(B.low)/len(B.low)))
F=[max(2,round((sum(r.values()))/19992)) for r in R]
print('tears:',keep['p'].tears())
if hasattr(t.Pet,'swaps') and 'SWC' in keep['p'].l: print('heads in halves: %d characters changed, %d at the wrong time or place, %d to %d cycles after the beam (0 to 50)'%keep['p'].swaps()); print('   cycles after the beam:',' '.join(map(str,keep['p'].late)))
if V:
    p=keep['p']; n=len(R); s=p.subs(); print('\nroutine      cycles/picture  calls   each (with everything it calls)')
    for k,(c,m) in sorted(s.items(),key=lambda x:-x[1][0])[:45]: print(f'{k:12}{c/n:12.0f}{m/n:9.1f}{c/m:9.0f}')
if FLAT:
    import re,collections
    p=keep['p']; n=len(R); f=p.flat(); G=collections.Counter()
    for k,c in f.items():
        g=re.sub(r'^(so|sg|vs|sh|fp|p)([01])([a-z0-9]*)$',lambda m: m[1]+(m[3][:2] if m[1]=='p' else '')+'*',k) if re.match(r'^(so|sg|vs|sh|fp|p)[01]',k) else ('chains' if re.match(r'(STB|CHT|CHB|CHG)[01]',k) else k); G[g]+=c
    print('\nflat, cycles/picture:'); print('  '.join(f'{k} {c/n:.0f}' for k,c in G.most_common(70)))
    h=p.m.hit; l=p.l; print('columns: solid %.1f general %.1f portals'%(sum(h[l[f'so{P}']] for P in(0,1))/n,sum(h[l[f'sg{P}']] for P in(0,1))/n),{f'{q//3}{q%3}':round(sum(h[l[f'p{P}{q//3}{q%3}']] for P in(0,1))/n,1) for q in range(1,9)},'walls tested %.1f'%(h[l['wl0']]/n))

print('video chip, line of each write (earliest, latest):',keep['p'].writes())
