"""python3 tune.py [seconds]: looks for the proportions of the monsters that ROM characters can show best, for every size, and writes them to
TUNED in monsters.py. Needs a C compiler. tune.c draws the same shapes as monsters.py: change both"""
import os,re,subprocess,sys,tempfile
from concurrent.futures import ThreadPoolExecutor
import monsters as m
H=os.path.dirname(os.path.abspath(__file__)); sec=sys.argv[1] if len(sys.argv)>1 else '12'
with tempfile.TemporaryDirectory() as d:
    with open(d+'/tune_g.h','w') as f:
        f.write('static const unsigned char GL[256][8]={'+','.join('{'+','.join(str(sum(v<<7-i for i,v in enumerate(r))) for r in g)+'}' for g in m.glyphs())+'};\n')
        f.write('static const unsigned char OK[256]={'+','.join(str(int(c in m.ALLOW)) for c in range(256))+'};\n')
    subprocess.run(['cc','-O3','-ffast-math','-I',d,'-o',d+'/tune',H+'/tune.c','-lm'],check=True)
    def run(j): r=subprocess.run([d+'/tune',sec,*map(str,j)],capture_output=True,text=True,check=True); print(r.stderr,end=''); return float(re.search(r'-> (\d+)',r.stderr)[1]),r.stdout
    J=[(k,n,s,seed) for k in(0,1) for n in m.SIZE for s in(0,1) if not(s and n==8) for seed in((1,2,3) if n==8 else (1,))]
    with ThreadPoolExecutor(os.cpu_count()) as p: R=list(p.map(run,J))
best={}
for j,r in zip(J,R): best[j[:3]]=min(best.get(j[:3],(1e9,'')),r)
s=open(H+'/monsters.py').read(); i=s.index('\n',s.index('TUNED={'))+1; j=s.index('\n}',i)+1
open(H+'/monsters.py','w').write(s[:i]+''.join(v[1] for v in best.values())+s[j:])
