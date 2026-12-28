#!/usr/bin/env python3
"""Records impossible.prg to impossible-8096.mp4, frame by frame, straight out of VICE.

One VICE runs in warp and is stopped at every frame interrupt through the binary monitor, which hands
over the picture (so no frame can be dropped); a second one runs in real time and writes the sound.
Needs VICE 3.10 (xpet) and ffmpeg. Takes about a minute and a half."""
import os,re,socket,struct,subprocess,tempfile,time
X=os.environ.get('XPET','/Applications/vice-arm64-gtk3-3.10/bin/xpet'); PRG=os.path.abspath('impossible.prg')
OUT='impossible-8096.mp4'; CYCLES=16800; FRAMES=3600; W,H=704,256; PORT=6555
LBL={x.split('.')[-1]:int(x.split()[1],16) for x in open('impossible.lbl').read().split('\n') if x}
tmp=tempfile.mkdtemp(); T=lambda n: os.path.join(tmp,n)
def vice(*a):
    return subprocess.Popen([X,'-default','-model','8096','-minimized','+autostart-warp','+autostart-delay-random',*a,'-autostartprgmode','1','-autostart',PRG],
        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
def first_irq():
    open(T('m'),'w').write('trace exec %04x\n'%LBL['irqn'])
    vice('+sound','-warp','-moncommands',T('m'),'-monlog','-monlogname',T('log'),'-limitcycles','5000000').wait()
    return next(int(m[1]) for l in open(T('log')) if (m:=re.match(r'\.C:%04x.*\s(\d+)\s*$'%LBL['irqn'],l)))
def video():
    p=vice('+sound','-warp','-binarymonitor','-binarymonitoraddress',f'ip4://127.0.0.1:{PORT}')
    try:
        for _ in range(100):
            try: s=socket.create_connection(('127.0.0.1',PORT)); break
            except OSError: time.sleep(.1)
        s.settimeout(40); f=s.makefile('rb'); rid=0
        def send(cmd,body=b''):
            nonlocal rid; rid+=1; s.sendall(struct.pack('<BBIIB',2,2,len(body),rid,cmd)+body); return rid
        def msg():
            _,_,n,t,err,r=struct.unpack('<BBIBBI',f.read(12)); return t,err,r,f.read(n)
        def req(cmd,body=b''):
            r=send(cmd,body)
            while 1:
                _,err,q,b=msg()
                if q==r: assert err==0,(cmd,err); return b
        for a in ('irqn','cuA'): req(0x12,struct.pack('<HHBBBB',LBL[a],LBL[a],1,1,4,0))   # one hit per frame
        lit=bytes([0]+[255]*255); out=open(T('v'),'wb'); n=0; send(0xaa)
        while n<FRAMES:
            if msg()[0]!=0x62: continue                       # 0x62: stopped at a checkpoint
            d=req(0x84,b'\x01\x00'); assert struct.unpack('<HH',d[4:8])==(W,H)
            out.write((d[21:]+bytes(4))[:W*H].translate(lit)); n+=1; send(0xaa)   # vice sends 4 bytes too few
        out.close()
    finally: os.killpg(p.pid,9)
snd=vice('-sound','-sounddev','wav','-soundarg',T('a.wav'),'-limitcycles',str(4000000+FRAMES*CYCLES+1000000))
try: t0=first_irq()/1e6; video(); snd.wait(120)
finally:
    if snd.poll() is None: os.killpg(snd.pid,9)
open(T('a'),'wb').write(open(T('a.wav'),'rb').read()[44:])
dur=FRAMES*CYCLES/1e6
subprocess.run(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s',f'{W}x{H}','-r',f'1000000/{CYCLES}','-i',T('v'),
  '-ss',str(t0),'-f','s16le','-ar','48000','-ac','1','-i',T('a'),'-filter_complex',
  "[0:v]format=rgb24,lutrgb=r='val*0.40':g='val*0.84':b='val*0.27',scale=1408:1024:flags=neighbor,pad=1920:1080:256:28,"
  "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v];[1:a]highpass=f=20,volume=0.9,afade=t=out:st=%.2f:d=0.6[a]"%(dur-.6),
  '-map','[v]','-map','[a]','-t',str(dur),'-c:v','libx264','-preset','slow','-crf','19','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',
  '-c:a','aac','-b:a','128k','-movflags','+faststart',OUT],check=True)
print(OUT,os.path.getsize(OUT),'bytes, first frame at',t0)
