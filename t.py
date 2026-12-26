"""test driver: runs doom.prg in VICE under the binary monitor, counts frames, pokes, reads memory, draws screens"""
import os,re,socket,struct,subprocess,time,random
X='/Applications/vice-arm64-gtk3-3.10/bin/xpet'
CG=open('/Applications/vice-arm64-gtk3-3.10/VICE.app/Contents/Resources/share/vice/PET/characters-2.901447-10.bin','rb').read()
GL=[bytes((255 if (b^(255 if c&128 else 0))>>(7-i)&1 else 0) for b in CG[(c&127)*8:(c&127)*8+8] for i in range(8)) for c in range(256)]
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
    def shot(s,fn,addr=0x8000):
        d=s.rd(addr,2000); o=bytearray()
        for r in range(25):
            for y in range(8):
                for c in d[r*80:r*80+80]: o+=GL[c][y*8:y*8+8]
        p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s','640x200','-i','-','-vf','scale=640:400:flags=neighbor',fn],stdin=subprocess.PIPE); p.communicate(bytes(o))
    def close(s):
        try: os.killpg(s.p.pid,9)
        except OSError: pass
