"""test driver: runs doom.prg in VICE under the binary monitor, counts frames, pokes, reads memory, draws screens"""
import os,re,socket,struct,subprocess,time,random
X='/Applications/vice-arm64-gtk3-3.10/bin/xpet'
CG=open('/Applications/vice-arm64-gtk3-3.10/VICE.app/Contents/Resources/share/vice/PET/characters-2.901447-10.bin','rb').read()
GL=[bytes((255 if (b^(255 if c&128 else 0))>>(7-i)&1 else 0) for b in CG[(c&127)*8:(c&127)*8+8] for i in range(8)) for c in range(256)]
def pixels(rows,title=False,low={}):
    """24 rows of 48 characters -> 176 lines of 384 pixels: 18 rows of the view, four empty lines, and the status bar. that one has rows of
    four lines, which show the upper half of their characters: five of them and a normal one in the game, one and three normal ones on the title"""
    px=lambda r,h: b''.join(GL[c][y*8:y*8+8] for y in range(h) for c in r)
    def row(i,r):                                          # low: characters whose lower half comes from another one
        q=bytes(low.get((i,c),v) for c,v in enumerate(r)); return b''.join(GL[c][y*8:y*8+8] for y in range(8) for c in (r if y<4 else q))
    return b''.join(row(i,r) for i,r in enumerate(rows[:18]))+bytes(4*384)+b''.join(px(r,4 if i<(1 if title else 5) else 8) for i,r in enumerate(rows[18:22 if title else 24]))
def halves(P,page):
    """the cells with two characters on this page, from the code that changes the head, and from the picture of the gun: {(row, column): (upper, lower)}"""
    H={}
    if 'gvx' in P.l and P.rd('gvx',2)[page]<128:
        import gun
        for r,R in enumerate(gun.pictures()[P.rd('gvx',2)[page]>>1]): H.update({(18-gun.GR+r,24-gun.W//2+c):v for c,v in enumerate(R) if v[0]!=v[1]})
    if 'SWC' in P.l and P.rd('hdn',2)[page]:
        n,e,A,B=P.rd('hdn',2)[page],P.rd('hep',2)[page],P.rd('SWC',198),P.rd('RSC',198)
        H.update({divmod((A[x+6+5*k]<<8)+k+A[x+1]-0x8000-864*page,48):(B[x+3+5*k],A[x+3+5*k]) for x in range(e,e+33*n,33) for k in range(6)})
    return H
def film(P,page,rows):
    """pixels of these rows with the head as the beam shows it, no matter which half is in the screen memory right now"""
    H=halves(P,page); R=[bytearray(r) for r in rows]
    for (r,c),(u,l) in H.items(): R[r][c]=u
    return pixels(R,P['bmd']==0,{k:v[1] for k,v in H.items()})
def picture(px,fn):
    p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s','384x176','-i','-','-vf','scale=768:704:flags=neighbor','-frames:v','1',fn],stdin=subprocess.PIPE); p.communicate(px)
class Pet:
    def __init__(s,prg='doom',label='frame_',args=('+sound','-warp')):
        s.l={x.split('.')[-1]:int(x.split()[1],16) for x in open(prg+'.lbl').read().split('\n') if x}
        port=random.randint(20000,40000)
        s.p=subprocess.Popen([X,'-default','-model','8096',*args,'-minimized','+autostart-delay-random','-binarymonitor','-binarymonitoraddress',f'ip4://127.0.0.1:{port}','-autostartprgmode','1','-autostart',os.path.abspath(prg+'.prg')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        for _ in range(150):
            try: s.s=socket.create_connection(('127.0.0.1',port)); break
            except OSError: time.sleep(.1)
        s.s.settimeout(30); s.f=s.s.makefile('rb'); s.rid=0; s.stopped=False
        s.cp=s.brk(label); s.go()
    def brk(s,label): return struct.unpack('<I',s.req(0x12,struct.pack('<HHBBBB',s.l[label],s.l[label],1,1,4,0))[:4])[0]
    def send(s,c,b=b''): s.rid+=1; s.s.sendall(struct.pack('<BBIIB',2,2,len(b),s.rid,c)+b); return s.rid
    def msg(s): _,_,n,t,e,r=struct.unpack('<BBIBBI',s.f.read(12)); return t,e,r,s.f.read(n)
    def req(s,c,b=b''):
        r=s.send(c,b)
        while 1:
            t,e,q,d=s.msg()
            if q==r: assert e==0,(hex(c),e); return d
    def go(s,n=1):
        for _ in range(n):
            s.send(0xaa)
            while s.msg()[0]!=0x62: pass
    def rd(s,a,n=1):
        a=s.l[a] if isinstance(a,str) else a
        return s.req(1,struct.pack('<BHHBH',0,a,a+n-1,0,0))[2:]
    def wr(s,a,*v):
        a=s.l[a] if isinstance(a,str) else a
        s.req(2,struct.pack('<BHHBH',0,a,a+len(v)-1,0,0)+bytes(v))
    def __getitem__(s,k): return s.rd(k)[0]
    def clock(s):      # frame time by the running tick counter
        return s['tick']
    def newest(s): return s['page']^(s['flip']!=1)
    def view(s):       # the picture finished last: 18 rows of 48 characters and the 6 of the status bar. until it is shown it is on the page being drawn on
        a=0x8000+48*18*s.newest(); d=s.rd(a,48*18)+s.rd(0x8000+48*36,48*6); return [d[i:i+48] for i in range(0,len(d),48)]
    def shot(s,fn):
        picture(film(s,s.newest(),s.view()),fn)
    def close(s):
        try: os.killpg(s.p.pid,9)
        except OSError: pass
if os.environ.get('SIM'): from sim import Sim as Pet
