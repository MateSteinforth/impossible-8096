#!/usr/bin/env python3
"""Records a playthrough by bot.py: python3 record.py out.mp4 [title frames]

VICE is stopped after every frame the game draws and the text screen is copied out, so the picture is exact. Every
value the game writes to its sound chip is logged as well; a second VICE then plays that log back without a stop
and records it, because stopping VICE would leave gaps in the sound. Needs VICE 3.10 (xpet) and ffmpeg."""
import os,runpy,struct,subprocess,sys,tempfile
import t,columns; from asm6502 import assemble
CRT=columns.CRT[:5]+[8]+columns.CRT[6:]             # as many lines as the three pictures of a video frame of the game
OUT=os.path.abspath(sys.argv[1]); TITLE=int(sys.argv[2]) if len(sys.argv)>2 else 40; CYCLES=19992; END=275
tmp=tempfile.mkdtemp(); T=lambda n: os.path.join(tmp,n); Real=t.Pet
class Rec(Real):
    def __init__(s,**k):
        s.film=None; super().__init__(label='bt7')                     # the letters are there, the interrupts begin
        s.film=[]; s.snd={}; s.now=0; s.last=s['tick']; drop=lambda c: s.req(0x13,struct.pack('<I',c))
        drop(s.cp); s.add(0); a=s.brk('lea'); b=s.brk('title')         # while it calculates: a picture each time the letters have been drawn
        while 1:
            Real.go(s); k=s['tick']; s.now+=(k-s.last)&255; s.last=k
            if s['boot']==0: break
            s.add(0)
        drop(a); c=s.brk('ti9'); s.brk('so_2')
        for _ in range(TITLE): s.go()
        drop(c)
    def add(s,page):
        d=s.rd(columns.PAGE[page],864); s.film.append((s.now,t.pixels([d[i:i+48] for i in range(0,864,48)]+s.view()[18:],s['bmd']==0)))
    def go(s,n=1):
        if s.film is None: return super().go(n)
        for _ in range(n):
            while 1:
                s.send(0xaa)
                while 1:
                    m=s.msg()
                    if m[0]==0x62: break
                k=s['tick']; s.now+=(k-s.last)&255; s.last=k
                if struct.unpack('<H',m[3][:2])[0]!=s.l['so_2']: break
                d=s.req(0x31,b'\0'); s.snd[s.now]=(next(d[i+2] for i in range(2,len(d),4) if d[i+1]==0),s['sfp'])   # register 0 is A
            title=struct.unpack('<H',m[3][:2])[0]==s.l['ti9']                # there the picture is not yet handed over
            if title: s.add(s['page'])
            else: s.film.append((s.now,t.pixels(s.view(),s['bmd']==0)))
    def close(s):
        s.won=s['won']
        if s.won:
            s.wr('inj',0); s.brk('vi5'); s.go(); s.s.settimeout(1.5)
            try: s.go()                    # until the last sound is over
            except TimeoutError: pass
        super().close(); Rec.it=s
def sound(log,n):
    src=''' .org $0401
 .word nx,10
 .byte $9e,49,48,54,48,0
nx: .word 0
 .org 1060
 lda #142                  ; same screen mode as the game
 jsr $ffd2
 sei
 ldx #13                   ; and the same video timing
crt: stx $e880
 lda CRT,x
 sta $e881
 dex
 bpl crt
 lda #<irq
 sta $90
 lda #>irq
 sta $91
 cli
lp: jmp lp
irq: lda $e812
rd: lda DATA
 beq off
 ldx #$10
 stx $e84b
rf: ldx DATA+1
 stx $e848
 sta $e84a
 jmp nxt
off: sta $e84a
 sta $e84b
nxt: lda rd+1
 clc
 adc #2
 sta rd+1
 ora #1
 sta rf+1
 bcc sam
 inc rd+2
 inc rf+2
sam: pla
 tay
 pla
 tax
 pla
 rti
CRT: .byte '''+','.join(map(str,CRT))+'''
 .align 256
DATA:'''
    v=[x for k in range(n) for x in (log[k][::-1] if k in log else (0,0))]+[0]*600
    code,_=assemble(src,0x401,{}); assert 0x401+len(code)+len(v)<0x8000
    open(T('p.prg'),'wb').write(b'\x01\x04'+bytes(code)+bytes(v))
    subprocess.run([t.X,'-default','-model','8096','-minimized','+autostart-warp','+autostart-delay-random','-sound','-sounddev','wav','-soundarg',T('a.wav'),
        '-limitcycles',str(4500000+n*CYCLES),'-autostartprgmode','1','-autostart',T('p.prg')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    a=open(T('a.wav'),'rb').read()[44:]; open(T('a'),'wb').write(a); return a
def onsets(a):
    x=struct.unpack('<%dh'%(len(a)//2),a[:len(a)//2*2]); w=240; p=[max(x[i:i+w])-min(x[i:i+w]) for i in range(0,len(x)-w,w)]
    return [i/200 for i in range(12,len(p)) if p[i]>1200 and max(p[i-12:i])<=1200]
t.Pet=Rec; sys.argv=['bot.py']
try: runpy.run_path('bot.py')
except SystemExit as e: print(e)
r=Rec.it
if not r.won: sys.exit('the bot did not make it, try again')
hz=1e6/CYCLES; film=r.film; start=film[0][0]; end=film[-1][0]+END; dur=(end-start)/hz
film=[(k-start,x) for k,x in film]; end-=start; log={k-start:v for k,v in r.snd.items() if k>=start}
on=[k/hz for k in sorted(log) if not any(k-j in log for j in range(1,5))]
o=[x for x in onsets(sound(log,end)) if x>2.5]; off=o[0]-on[0]          # skips the beep at power-on
print('film %.1fs, sound starts %.3fs into the recording'%(dur,off))
print('sync error of the sounds that start from silence, in ms:',[round(1000*min((x-off-y for x in o),key=abs)) for y in on])
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','gray','-s','384x176','-r',f'1000000/{CYCLES}','-i','-','-ss',str(off),'-f','s16le','-ar','48000','-ac','1','-i',T('a'),
  '-filter_complex',"[0:v]format=rgb24,lutrgb=r='val*0.40':g='val*0.84':b='val*0.27',scale=1536:1408:flags=neighbor,pad=2560:1440:512:16,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v];"
  "[1:a]highpass=f=20,volume=2.2,afade=t=out:st=%.2f:d=0.6[a]"%(dur-.6),'-map','[v]','-map','[a]','-t',str(dur),'-c:v','libx264','-preset','slow','-crf','17','-tune','animation','-colorspace','bt709','-color_primaries','bt709',
  '-color_trc','bt709','-c:a','aac','-b:a','128k','-movflags','+faststart',OUT],stdin=subprocess.PIPE)
for i,(k,pic) in enumerate(film):
    for _ in range((film[i+1][0] if i+1<len(film) else end)-k): p.stdin.write(pic)
p.stdin.close(); p.wait(); print(OUT,os.path.getsize(OUT),'bytes')
