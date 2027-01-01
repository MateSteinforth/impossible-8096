"""python3 scene.py out.png: puts the player in front of imp, guard and boss at five distances, in the simulator, and draws what the beam showed"""
import os,sys,math; os.environ['SIM']='1'
from sim import *
import level,subprocess
s=Sim(label='ti9'); s.brk('main'); s.wr('inj',64); s.unbrk('ti9'); s.go(); s.wr('inj',0); s.go(3)
sl=s.l; T=level.THINGS; s.swaps(True); O=[]
def put(x,y,a,sec):
    s.wr('pxh',int(x)); s.wr('pyh',int(y)); s.wr('pxl',0); s.wr('pyl',0); s.wr('ang',a); s.wr('psec',sec)
def sec(x,y):
    try: return level.where(x,y)
    except Exception: return None
def shot(kind,dist,state=1,i=None):
    """monster i of this kind, seen from dist units away, from a place from where it can be seen"""
    for i in ([i] if i is not None else [i for i,t in enumerate(T) if t[0]==kind]):
        tx,ty=T[i][1],T[i][2]
        for a in range(0,64):
            an=a*math.pi/32; x,y=tx-dist*math.cos(an),ty-dist*math.sin(an); se=sec(int(x),int(y))
            if se is None or se!=sec(tx,ty): continue
            for b in(a*4&255,):
                for j in range(len(T)):
                    if T[j][0]<4: s.wr(sl['tst']+j,0)
                s.wr('health',100); s.wr('dead',0)
                put(x,y,b,se); s.go(2); s.wr(sl['tst']+i,state); put(x,y,b,se); s.go(3); put(x,y,b,se); s.go(2)
                if s['hsel'] or dist<12: return s.beam(),(s['hsel'],s['hn'],s['htop']-128,(s['hlx']-110)),i
    return None
if __name__=='__main__':
    for k in(1,2,3):
        for d in(40,28,20,14,9): 
            r=shot(k,d); print(k,d,r and r[1:]); O.append(r[0] if r else bytes(384*144))
    M=b''
    for r in range(0,len(O),5): M+=b''.join(b''.join(O[r+c][y*384:y*384+384]+bytes(16) for c in range(5)) for y in range(144))+bytes(400*5*8)
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'2000x{152*3}','-i','-','-vf',"format=rgb24,lutrgb=r='val*0.40':g='val*0.84':b='val*0.27',scale=2000:912:flags=neighbor",'-frames:v','1',sys.argv[1]],stdin=subprocess.PIPE); p.communicate(M)
    print('swaps',s.swaps())
