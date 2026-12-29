"""test driver: runs slipstream.prg in VICE under the binary monitor: step, poke, read memory, grab the real picture"""
import os,re,socket,struct,subprocess,time
X='/Applications/vice-arm64-gtk3-3.10/bin/xpet'
HERE=os.path.dirname(os.path.abspath(__file__))
class Pet:
    def __init__(s,prg=HERE+'/slipstream',label='main2',args=('+sound','-warp')):
        s.l={x.split('.')[-1]:int(x.split()[1],16) for x in open(prg+'.lbl').read().split('\n') if x}
        q=socket.socket(); q.bind(('127.0.0.1',0)); port=q.getsockname()[1]; q.close()      # a free port of our own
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
    def pic(s): d=s.req(0x84,b'\x01\x00'); w,h=struct.unpack('<HH',d[4:8]); return w,h,(d[21:]+bytes(4))[:w*h].translate(bytes([0]+[255]*255))
    def shot(s,fn):
        w,h,d=s.pic(); p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'{w}x{h}','-i','-','-vf',f'scale={w*2}:{h*4}:flags=neighbor',fn],stdin=subprocess.PIPE); p.communicate(d)
    def close(s):
        try: os.killpg(s.p.pid,9)
        except OSError: pass
    def go2(s):
        """run on to the end of the draw routine"""
        cp=s.brk('dr1'); s.go(); s.req(0x13,struct.pack('<I',cp))
