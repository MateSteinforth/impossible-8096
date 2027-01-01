"""The game in the simulator of sim.c instead of VICE: same interface as t.Pet, a few hundred times faster, and it knows where the cycles go.
Any script that says `from t import *` uses it when SIM=1 is set."""
import ctypes,os,struct,subprocess,tempfile
HERE=os.path.dirname(os.path.abspath(__file__))
def lib():
    src=os.path.join(HERE,'sim.c'); d=os.path.join(os.environ.get('TMPDIR') or tempfile.gettempdir(),'petsim'); os.makedirs(d,exist_ok=True)
    so=os.path.join(d,'sim-%x.so'%(os.stat(src).st_mtime_ns))
    if not os.path.exists(so): t=so+'.%d'%os.getpid(); subprocess.run(['cc','-O2','-w','-shared','-fPIC','-o',t,src],check=True); os.rename(t,so)
    L=ctypes.CDLL(so); L.run.argtypes=[ctypes.c_void_p,ctypes.c_uint64]; L.setup.argtypes=[ctypes.c_void_p,ctypes.c_int,ctypes.c_uint64]
    L.peek.argtypes=[ctypes.c_void_p,ctypes.c_int]; L.peek.restype=ctypes.c_uint8; L.poke.argtypes=[ctypes.c_void_p]+[ctypes.c_int]*2; L.regs.argtypes=[ctypes.c_void_p]; L.key.argtypes=[ctypes.c_void_p]+[ctypes.c_int]*2; L.port.argtypes=[ctypes.c_void_p,ctypes.c_int]; L.tears.argtypes=[ctypes.c_void_p]+[ctypes.POINTER(ctypes.c_int)]*2; L.tears.restype=ctypes.c_uint64; L.shown.argtypes=[ctypes.c_void_p,ctypes.c_int]; L.framelen.argtypes=[ctypes.c_void_p]; L.caught.argtypes=[ctypes.c_void_p,ctypes.c_int]; L.caught.restype=ctypes.POINTER(ctypes.c_uint8*48); L.span.argtypes=[ctypes.c_void_p]+[ctypes.c_int]*3; L.swaps.argtypes=[ctypes.c_void_p]+[ctypes.c_int]*2; L.swapg.argtypes=[ctypes.c_void_p]+[ctypes.c_int]*2; L.swapped.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_int)]; return L
class Head(ctypes.Structure):
    _fields_=[('ram',ctypes.c_uint8*0x8000),('scr',ctypes.c_uint8*0x800),('ext',ctypes.c_uint8*0x10000),('io',ctypes.c_uint8*0x800),('crtc',ctypes.c_uint8*18),
     *[(k,ctypes.c_uint8) for k in 'ctrl a x y s p irq idx pad'.split()],('pc',ctypes.c_uint16),('pad2',ctypes.c_uint8*2),('cyc',ctypes.c_uint64),('nexti',ctypes.c_uint64),('period',ctypes.c_uint64),
     *[(k,ctypes.c_uint64*0x10000) for k in('acc','hit','inc','calls')],('brk',ctypes.c_uint8*0x10000)]
class Sock:
    def settimeout(s,t): pass
class Sim:
    def __init__(s,prg='doom',label='frame_',args=(),period=20032):
        s.l={x.split('.')[-1]:int(x.split()[1],16) for x in open(prg+'.lbl').read().split('\n') if x}; s.prg=prg
        s.L=lib(); s.b=ctypes.create_string_buffer(s.L.msize()); s.p=ctypes.addressof(s.b); s.L.setup(s.p,s.l['start'],period); s.m=Head.from_buffer(s.b); s.s=Sock()
        d=open(prg+'.prg','rb').read(); a=d[0]|d[1]<<8; s.m.ram[a:a+len(d)-2]=list(d[2:]); s.t0=0; s.brk(label)
        if 'SWC' in s.l: s.swaps(True)
        s.go()
    def brk(s,label): a=s.l[label] if isinstance(label,str) else label; s.m.brk[a]=1; return a
    def unbrk(s,label): s.m.brk[s.l[label] if isinstance(label,str) else label]=0
    def go(s,n=1,limit=60_000_000):
        for _ in range(n):
            r=s.L.run(s.p,limit)
            if r==0: raise TimeoutError('no break, pc=%04x %s'%(s.m.pc,s.name(s.m.pc)))
            if r<0: raise RuntimeError('bad opcode at %04x %s'%(s.m.pc,s.name(s.m.pc)))
    def name(s,pc): return max(((v,k) for k,v in s.l.items() if v<=pc and v>=0x400),default=(0,'?'))[1]
    def at(s): return s.m.pc
    def rd(s,a,n=1): a=s.l[a] if isinstance(a,str) else a; return bytes(s.L.peek(s.p,a+i) for i in range(n)) if a+n>0x8000 else bytes(s.m.ram[a:a+n])
    def wr(s,a,*v):
        a=s.l[a] if isinstance(a,str) else a
        for i,x in enumerate(v): s.L.poke(s.p,a+i,x)
    def __getitem__(s,k): return s.rd(k)[0]
    def close(s): pass
    def keys(s,*k):    # hold down these keys of the matrix, (row, bit) each, and no others
        for r in range(16): s.L.key(s.p,r,sum(1<<b for q,b in k if q==r))
    def port(s,v): s.L.port(s.p,v)
    def view(s):
        """the characters on the screen now, row by row, as the video chip shows them"""
        a=864*s['shp']; return [bytes(s.m.scr[x:x+48]) for x in [*range(a,a+864,48),*range(1728,2016,48)]]
    def tears(s):
        """(characters changed on the page being shown before the beam had passed them, by which address last, on which line). counts from the last zero()"""
        a,b=ctypes.c_int(),ctypes.c_int(); n=s.L.tears(s.p,a,b); return n-s.t0,s.name(a.value) if n>s.t0 else '',b.value
    def shot(s,fn):
        from t import picture,film; picture(film(s,s['shp'],s.view()),fn)
    def writes(s):
        """on which lines of the video frame (0: the view begins) the registers of the video chip were written, for every value: earliest and latest"""
        o={}
        for r in(4,5,6,7,9,12,13):
            for v in range(256):
                h=s.L.span(s.p,r,v,1)
                if h: o[f'R{r}={v}']=(round(s.L.span(s.p,r,v,0)/51,1),round(h/51,1))
        return o
    def beam(s):
        """what the last complete video frame showed, character by character as the beam passed: 148 lines of 384 pixels"""
        from t import GL
        o=b''; n=s.L.framelen(s.p); first=next((l for l in range(n) if s.L.shown(s.p,l)>=0 and (s.L.shown(s.p,l)>>5) in(0,432)),None)
        for l in range(first,first+144): v=s.L.shown(s.p,l); c=s.L.caught(s.p,l).contents; o+=b''.join(GL[c[k]][(v&7)*8:(v&7)*8+8] for k in range(48)) if v>=0 else bytes(384)
        return o
    def shotbeam(s,fn,wide=2):
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s','384x144','-i','-','-vf',f"format=rgb24,lutrgb=r='val*0.40':g='val*0.84':b='val*0.27',scale={384*wide}:{288*wide}:flags=neighbor",'-frames:v','1',fn],stdin=subprocess.PIPE); p.communicate(s.beam())
    def swaps(s,start=False):
        """(heads in two halves: characters changed, how many not between the fourth and the fifth line, least and most cycles after the beam: 0 to 50 is right)"""
        if start: 
            s.L.swaps(s.p,s.l['SWC'],s.l['SWC']+198)
            if 'GSL' in s.l:
                s.L.swapg(s.p,s.l['GUNR'],s.l['GUNE'])
            return
        o=(ctypes.c_int*67)(); n=s.L.swapped(s.p,o); s.late=list(o[3:]); return n,o[2],o[0],o[1]
    # ---- profile
    def zero(s):
        s.t0+=s.tears()[0]
        for k in('acc','hit','inc','calls'): ctypes.memset(ctypes.addressof(getattr(s.m,k)),0,8*0x10000)
    def flat(s,labels=None):
        """cycles per label, each address counted for the last of the labels before it"""
        L=sorted((v,k) for k,v in s.l.items() if v>=0x400 and not k.startswith('d_') and (labels is None or k in labels)); o={}; i=-1; acc=s.m.acc
        for pc in range(0x400,0x10000):
            while i+1<len(L) and L[i+1][0]<=pc: i+=1
            if acc[pc]: k=L[i][1] if i>=0 else '?'; o[k]=o.get(k,0)+acc[pc]
        return o
    def subs(s): return {k:(s.m.inc[v],s.m.calls[v]) for k,v in s.l.items() if 0x400<=v<0x10000 and s.m.calls[v]}
