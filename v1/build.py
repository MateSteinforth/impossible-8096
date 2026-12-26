#!/usr/bin/env python3
"""IMPOSSIBLE/8096 - builds impossible.prg"""
import math,os,sys
SLACK=int(os.environ.get('SLACK',0))   # test hook: burn cycles every effect frame
OUT=os.environ.get('OUT','impossible')
from asm6502 import assemble,delay
CG=open('/Applications/vice-arm64-gtk3-3.10/VICE.app/Contents/Resources/share/vice/PET/characters-2.901447-10.bin','rb').read()
E=160            # effect scanlines
NF=50            # checker loop frames
KD=int(sys.argv[1]) if len(sys.argv)>1 else 0   # kernel phase tweak
KS2=int(sys.argv[3]) if len(sys.argv)>3 else 87
ONLY=int(sys.argv[2]) if len(sys.argv)>2 else -1
# ---- what byte does each screen code show in char-row 0 ?
row0={}
for c in range(256):
    v=CG[(c&127)*8]^(255 if c&128 else 0); 
    if c in(0x20,0xa0) or v not in row0: row0[v]=c
row0[0]=0x20; row0[255]=0xa0
def near(b):
    if b in row0: return row0[b]
    def cost(v):
        d=bin(v^b).count('1'); return d*4+abs(bin(v).count('1')-bin(b).count('1'))*3
    return row0[min(row0,key=cost)]
MAP=[near(b) for b in range(256)]
def rowbytes(px): return [MAP[sum(px[i+j]<<(7-j) for j in range(8))] for i in range(0,len(px),8)]
LV=[0x00,0x10,0x22,0xaa,0xdd,0xff]
def shade(l,x): return LV[max(0,min(5,l))]>>(7-x%8)&1
# ---- twister : NP slices of a square bar over 90 degrees, 320 px wide
NP=44; TW=[]
for p in range(NP):
    th=p/NP*math.pi/2; px=[0]*320; R=152
    for j in range(4):
        a0=th+j*math.pi/2; a1=a0+math.pi/2; m=(a0+a1)/2
        if math.sin(m)<=1e-6: continue
        xl,xr=160+R*math.cos(a1),160+R*math.cos(a0)
        if xr-xl<1: continue
        b=max(0,math.cos(m-math.radians(125))); lev=1+round(b*3.4)
        for x in range(320):
            c=x+.5
            if xl<=c<xr:
                u=(c-xl)/(xr-xl); d=min(c-xl,xr-c); v=min(u,1-u)
                if d<1.5: px[x]=1
                elif d<3.5: px[x]=0
                elif v<.13: px[x]=shade(lev+1,x)
                elif v<.16: px[x]=0
                elif .44<u<.56: px[x]=shade(lev+1,x)
                elif .41<u<.59: px[x]=0
                else: px[x]=shade(lev-1,x)
    TW+=rowbytes(px)
def ma(off): m=off//2; return 0x10|m>>8,m&255
ph=[round(i*4*NP/256)%NP for i in range(256)]
twhi=[ma(p*40)[0] for p in ph]; twlo=[ma(p*40)[1] for p in ph]
chkhi=[ma(r*80)[0] for r in range(8)]; chklo=[ma(r*80)[1] for r in range(8)]
sn=[round(63.5+63.5*math.sin(i*2*math.pi/256)) for i in range(512)]
sn2=[round(63.5+63.5*math.sin(i*2*math.pi/256)) for i in range(512)]
snk=[round(70+70*math.sin(i*2*math.pi/256)) for i in range(512)]
snl=[round(57+57*math.sin(i*2*math.pi/256)) for i in range(512)]
# ---- kefrens bar pieces per position
LF=[0x20,0x65,0x74,0x75,0x61,0xe7+0,0,0]
def uni(b):
    for c in [0x20,0xa0]+list(range(256)):
        r=[CG[(c&127)*8+i]^(255 if c&128 else 0) for i in range(8)]
        if set(r)=={b}: return c
    raise Exception(hex(b))
kcol=[];k0=[];k2=[];k4=[]
for v in range(256):
    x=round(v*(640-40)/254) if v<255 else 600
    x=min(x,599); s=x&7; kcol.append(x>>3)
    k0.append(uni(0xff>>s)); k2.append(uni((0xff00>>s)&255)); k4.append(uni(0x80>>s))
# ---- checker zoomer
D=3; S=132.0; AS=.42
def plane_edges(t,k):   # returns cell geometry
    z=k+1-t; life=(D-1-k)+t   # 0..3
    return S/z,min(1,life/.9)*.5
def lineon(n,c,size,duty,cam):
    out=[]
    for i in range(n):
        w=(i+.5-c)/size/2+cam       # in periods; camera sits mid 'off' cell
        f=(w+duty/2)%1
        out.append(1 if f<duty else 0)
    return out
def rle(l):
    o=[];i=0
    while i<len(l):
        j=i
        while j<len(l) and l[j]==l[i] and j-i<255: j+=1
        o+=[j-i,l[i]]; i=j
    return o
SHL=[0x10,0x22,0xaa,0xaa,0xdd,0xff]
CHK=[]
for f in range(NF):
    t=(f+.5)/NF; st=[0]*E
    for k in range(D):
        size,duty=plane_edges(t,k)
        life=D-1-k+t
        # drift: exactly one half period (one cell) in x and y per loop; crossing in an 'off' cell
        camx=.5+(t-1)*.5+.0; camy=.5+(t-1)*.5
        px=lineon(640,320,size,duty,camx); py=lineon(E,E/2,size*AS,duty,camy)
        by=[sum(px[i+j]<<(7-j) for j in range(8)) for i in range(0,640,8)]
        CHK+=rle(by)
        for y in range(E): st[y]|=py[y]<<k
    lv=lambda life: 0x10 if life<.45 else 0x22 if life<1.05 else 0xaa if life<1.8 else 0xdd if life<2.25 else 0xff
    CHK+=rle(st)+[lv(D-1-k+t) for k in range(D)]
# ---- text
def sc(s):
    o=[]
    for ch in s:
        c=ord(ch); o.append(c-64 if 64<=c<96 else c)
    return o
def typed(items):
    o=[]
    for r,c,s in items:
        a=0x8000+r*80+c; o+=[a&255,a>>8]+sc(s)+[0xff]
    return o+[0,0]
def mid(r,s): return (r,(80-len(s))//2,s)
T0=typed([(0,0,"*** COMMODORE BASIC 4.0 ***"),(2,0," 31743 BYTES FREE"),(4,0,"READY."),
 (6,0,"THIS IS A COMMODORE PET 8096. IT WAS BUILT FOR ACCOUNTANTS."),
 (8,0,"  BITMAP GRAPHICS ........ NONE"),(9,0,"  PROGRAMMABLE FONT ...... NONE"),
 (10,0,"  SPRITES ................ NONE"),(11,0,"  SCROLL REGISTERS ....... NONE"),
 (12,0,"  GREY LEVELS ............ NONE"),(13,0,"  RASTER INTERRUPT ....... NONE"),
 (14,0,"  VIDEO MEMORY ........... 2000 LETTERS"),
 (16,0,"SO EVERYTHING YOU ARE ABOUT TO SEE IS IMPOSSIBLE."),
 (18,0,"FILLING THE OTHER 64K ...")])
T1=typed([mid(9,"1"),mid(11,"SOLID, SHADED, ROTATING"),mid(13,"A NEW VIDEO ADDRESS ON EVERY SINGLE SCANLINE")])
T2=typed([mid(9,"2"),mid(11,"OUTRUNNING THE ELECTRON BEAM"),mid(13,"ONE LINE OF TEXT. REWRITTEN 159 TIMES PER FRAME. 50 CYCLES EACH.")])
T3=typed([mid(9,"3"),mid(11,"FLY"),mid(13,"THREE OPAQUE LAYERS. 640 PIXELS WIDE. 60 FRAMES PER SECOND.")])
T4=typed([mid(7,"I M P O S S I B L E"),mid(10,"COMMODORE PET 8096 . 1 MHZ 6502 . 6545 CRTC . 2K VIDEO RAM"),
 mid(12,"NO BITMAP. NO FONT. ONLY LETTERS."),mid(15,"CODE, MUSIC AND BAD IDEAS: CLAUDE, 2026"),mid(18,"AGAIN!")])
def cap(w,*l):
    o=[32]*w
    for i in range(3): 
        s=l[i] if i<len(l) else ''; assert len(s)<=w,s
        o+=sc(s.center(w))
    return o[:w*2]+[32]*w+o[w*2:w*3]
C1=cap(40,"EVERY SCANLINE IS A COMPLETE CRTC FRAME","44 SLICES . 160 LINES . 60 FPS")
C2=cap(80,"THERE IS ONLY ONE ROW OF CHARACTERS UP THERE","THE 6502 REWRITES IT WHILE THE BEAM IS DRAWING IT")
C3=cap(80,"THREE-LAYER CHECKERBOARD ZOOMER . 640 PIXELS . 60 FPS","50K STREAMED THROUGH THE 8096 BANK SWITCH")
# ---- music (CB2 shift register, one voice pretending to be four)
def N(semi): return max(1,min(254,round(62500/(261.63*2**(semi/12))-2)))
NOTE=[N(i) for i in range(32)]
Ch=[[9,12,16],[5,9,12],[0,4,7],[7,11,14]]
ARP=[x for c in Ch for x in (c+[c[0]+12])]
mel=("21 . . 19 21 . 24 . 23 . 19 . 16 . . . "
     "17 . . 16 17 . 21 . 19 . 17 . 16 . 12 . "
     "16 . . 14 16 . 19 . 24 . 23 . 19 . . . "
     "19 . . 21 23 . 26 . 28 . 26 . 23 . 19 . ").split()
MEL=[255 if m=='.' else int(m) for m in mel]
DR=[1,0,0,0,2,0,0,1,1,0,1,0,2,0,0,2]
syms=dict(MAPT=MAP,TWR=TW,TWH=twhi,TWL=twlo,CHH=chkhi+[0]*248,CHL=chklo+[0]*248,SN=sn,SN2=sn2,SNK=snk,SNL=snl,KCOL=kcol,K0=k0,K2=k2,K4=k4,
 CHKD=CHK,TX0=T0,TX1=T1,TX2=T2,TX3=T3,TX4=T4,CP1=C1,CP2=C2,CP3=C3,NOTED=NOTE,ARPD=ARP,MELD=MEL,DRD=DR)
syms={'d_'+k:v for k,v in syms.items()}
zp=['mode','frm','frh','tp','tph','td','tdh','ton','step','tick','bar','lead','lage','rnd','src','srh','dst','dsh','a','b','t','m','e0','e1','e2','s0','s1','s2','cf','st',
    'p1','p2','rot','k2p','k2h','tmp','cnt','bank','ovr','sp1','sp2','sp3','partf','partfh','acc1','acc2','page','dir','mtm']
syms.update({z:0x02+i for i,z in enumerate(zp)}); assert 2+len(zp)<0x90
KEF=0x5800;VC=0x6d00;BUF=0x7800;PL=0x7500
syms.update(KEF=KEF,VC=VC,BUF=BUF,PL=PL,VT=0x7400,CR=0xe880,CD=0xe881,CA=uni(255),E=E,NF=NF,KS2=KS2)
def crt(r,v): return f' lda #{r}\n sta CR\n lda #{v}\n sta CD\n'
def ptr(off): h,l=ma(off); return crt(12,h)+crt(13,l)
def stock(): return crt(4,40)+crt(5,5)+crt(9,7)+crt(6,25)+crt(7,33)
def part(n,w,txt,cp,init,vblank,kernel,frames,textoff):
    if ONLY not in(-1,n): return ''
    return f"""
 ldx #<{txt}
 ldy #>{txt}
 jsr showtext
 jsr waittype
 lda #100
 jsr waitf
 jsr cls
 {init}
 ldx #0
cp{n}: lda {cp},x
 sta {0x8000+textoff},x
 {f"lda {cp}+64,x" if w==80 else ""}
 {f"sta {0x8000+textoff+64},x" if w==80 else ""}
 inx
 {"cpx #160" if w==40 else ""}
 bne cp{n}
 lda #45        ; let them see the raw video ram
 jsr waitf
 lda #<{frames}
 sta partf
 lda #>{frames}
 sta partfh
 jsr waitirq1
{crt(1,w//2)}{crt(2,41-(80-w)//4)}
{ptr(textoff)}
 lda #1
 sta mode
 jsr waitirq1
pl{n}: jsr {kernel}
{crt(9,7)}{crt(4,14)}{crt(5,5)}{crt(6,4)}{crt(7,13)}{ptr(textoff)}
 jsr {vblank}
 jsr music
{delay(SLACK,f'sl{n}')}
 lda partf
 bne pd{n}
 dec partfh
pd{n}: dec partf
 lda partfh
 bpl pl{n}
 jsr leave
"""
def sync(d,lab):
    return f""" .align 256
{lab}w: lda $e845
 cmp #$38
 bne {lab}w
 nop
 nop
 nop
 nop
 lda $e844
 and #15
 eor #15
 sta {lab}b+1
{lab}b: bcs *+2
 .byte $c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c9,$c5,$ea
{delay(d,lab+'d')}"""
D0=171+KD    # centred in the measured stable window (-10..+10 cycles)
src=f"""
 .word nxt
 .word 2026
 .byte $9e
 .byte 49,48,51,55,0     ; SYS1037
nxt: .word 0
 jmp start
.align 1
start: sei
 cld
 ldx #$ff
 txs
 lda #0
 ldx #$8d
clz: sta $01,x
 dex
 bne clz
 lda #$ac
 sta rnd
 lda #12
 sta $e84c               ; graphics charset
 lda #$3c
 sta $e813               ; no 60hz irq from the pia
 lda #$7f
 sta $e84e
 lda #$50
 sta $e84b               ; T1 free run, shift register free run under T2
{crt(0,49)}{crt(1,40)}{crt(2,41)}{crt(3,15)}{stock()}{ptr(0)}
 lda #<irqrom
 sta $90
 lda #>irqrom
 sta $91
 ; own irq vectors inside both expansion banks
 ldx #$e0
 jsr setvec
 ldx #$ec
 jsr setvec
 lda #0
 sta $fff0
 jsr cls
 ; let the new frame length settle
 ldx #6
set1: lda $e840
 and #32
 beq set1
set2: lda $e840
 and #32
 bne set2
 dex
 bne set1
 jmp exact
 .align 256
exact: lda $e840         ; walk 1 cycle earlier per frame until just before the edge
 and #32
 bne edge
{delay(16649-4-2-2-3,'ex')}
 jmp exact
edge: lda #<3465
 sta $e844
 lda #>3465
 sta $e845               ; first timeout: line 1 of the next frame
 lda #<16648
 sta $e846
 lda #>16648
 sta $e847               ; from then on exactly one frame, forever in phase
 lda #$c0
 sta $e84e
 cli
 ldx #<TX0
 ldy #>TX0
 jsr showtext
 jsr precalc
 jsr waittype
 lda #120
 jsr waitf
again:
{part(1,40,'TX1','CP1','jsr twinit','twvbl','ktw',1150,NP*40)}
{part(2,80,'TX2','CP2','jsr kfinit','kfvbl','kkf',1150,0x6c0)}
{part(3,80,'TX3','CP3','jsr chinit','chvbl','kch',1300,0x6c0)}
 ldx #<TX4
 ldy #>TX4
 jsr showtext
 jsr waittype
 lda #250
 jsr waitf
 jmp again

setvec: stx $fff0
 lda #<irqram
 sta $fffe
 lda #>irqram
 sta $ffff
 rts
; ---------------- irq: always fires on line 1 after the frame boundary
irqram: pha
 txa
 pha
 tya
 pha
irqrom: bit $e844
 lda mode
 beq irqs
{crt(9,31)}{crt(4,0)}{crt(5,16)}{crt(6,1)}
 inc frm
 jmp irqx
irqs:
{stock()}
 inc frm
 jsr typer
 jsr music
irqx: pla
 tay
 pla
 tax
 pla
 rti
; back to a normal frame, in phase
leave: lda #0
 sta $fff0
 sta mode
{ptr(0)}
 jsr waitirq1
{crt(1,40)}{crt(2,41)}
 rts
waitirq1: lda #1
waitf: sta cnt
wf1: lda frm
wf2: cmp frm
 beq wf2
 dec cnt
 bne wf1
 rts
cls: ldx #0
 lda #32
cl1: sta $8000,x
 sta $8100,x
 sta $8200,x
 sta $8300,x
 sta $8400,x
 sta $8500,x
 sta $8600,x
 sta $8700,x
 inx
 bne cl1
 rts
showtext: txa
 pha
 jsr cls
 pla
 sei
 sta tp
 sty tph
 jsr nextitem
 cli
 rts
waittype: lda ton
 bne waittype
 rts
nextitem: ldy #0
 lda (tp),y
 sta td
 iny
 lda (tp),y
 sta tdh
 sta ton
 lda #2
 jmp tadv
typer: ldx #2
ty1: lda ton
 beq tyx
 ldy #0
 lda (tp),y
 cmp #$ff
 bne ty2
 jsr tone
 jsr nextitem
 jmp tyx
ty2: sta (td),y
 inc td
 bne ty3
 inc tdh
ty3: jsr tone
 dex
 bne ty1
tyx: rts
tone: lda #1
tadv: clc
 adc tp
 sta tp
 bcc ta1
 inc tph
ta1: rts
; ---------------- music
music: ldx tick
 bne mu1
 ldy step                ; new 16th
 lda bar
 asl
 asl
 asl
 asl
 ora step
 tay
 lda MELT,y
 cmp #255
 beq mu1
 sta lead
 lda #0
 sta lage
mu1: inc lage
 ldy step
 lda DRT,y
 beq mutone
 cmp #2
 beq musn
 cpx #2
 bcs mutone
 lda kick,x
 sta $e848
 lda #$0f
 sta $e84a
 jmp muadv
musn: cpx #2
 bcs mutone
 lda rnd
 asl
 bcc mr1
 eor #$1d
mr1: sta rnd
 sta $e84a
 and #31
 sta $e848
 jmp muadv
mutone: txa
 and #1
 beq muarp
 lda lage
 cmp #40
 bcs muarp
 ldy lead
 lda NOTET,y
 sta $e848
 lda #$0f
 ldy lage
 cpy #12
 bcc ml1
 lda #$07
 cpy #24
 bcc ml1
 lda #$03
ml1: sta $e84a
 jmp muadv
muarp: inc st
 lda bar
 asl
 asl
 sta mtm
 lda st
 and #3
 ora mtm
 tay
 lda ARPT,y
 tay
 lda NOTET,y
 sta $e848
 lda #$0f
 sta $e84a
muadv: inx
 cpx #7
 bcc mu8
 ldx #0
 ldy step
 iny
 cpy #16
 bcc mu7
 ldy #0
 inc bar
 lda bar
 and #3
 sta bar
mu7: sty step
mu8: stx tick
 rts
kick: .byte 150,250
; ---------------- generate: per-line phase code  lda SN+o1,x / adc SN2+o2,y / adc rot / sta VT+i
genvc: lda #<VC
 sta dst
 lda #>VC
 sta dsh
 lda #0
 sta acc1
 sta acc2
 sta cnt
gv1: ldy #0
 ldx #0
gv2: lda vctpl,x
 sta (dst),y
 iny
 inx
 cpx #11
 bne gv2
 ldy #1
 lda acc1
 sta (dst),y
 clc
 adc sp1
 sta acc1
 ldy #4
 lda acc2
 sta (dst),y
 clc
 adc sp2
 sta acc2
 ldy #9
 lda cnt
 sta (dst),y
 lda #11
 jsr dadv
 inc cnt
 lda cnt
 cmp #E
 bne gv1
 ldy #0
 lda #$60
 sta (dst),y
 rts
vctpl: lda SN,x
 adc SN2,y
 adc rot
 sta VT
dadv: clc
 adc dst
 sta dst
 bcc dd1
 inc dsh
dd1: rts
; ---------------- part 1: twister
twinit: ldx #0
ti1:
"""+''.join(f' lda TWR+{i*256},x\n sta $8000+{i*256},x\n' for i in range(6))+f"""
 inx
 bne ti1
ti2: lda TWR+1536,x
 sta $8600,x
 inx
 cpx #{NP*40-1536}
 bne ti2
 lda #>SN
 sta vctpl+2
 lda #>SN2
 sta vctpl+5
 lda #1
 sta sp1
 lda #255
 sta sp2
 jmp genvc
twvbl: inc rot
 lda partf
 lsr
 bcc tv0
 inc p1
tv0: inc p1
 dec p2
 dec p2
 dec p2
 ldx p1
 ldy p2
 clc
 jmp VC
; ---------------- part 2: kefrens
kfinit: lda #<KEF
 sta dst
 lda #>KEF
 sta dsh
 lda #0
 sta cnt
 sta rot
kg1: ldy #31
kg2: lda ktpl,y
 sta (dst),y
 dey
 bpl kg2
 ldy #1
 lda cnt
 sta (dst),y
 lda #32
 jsr dadv
 inc cnt
 lda cnt
 cmp #E-1
 bne kg1
 ldy #0
 lda #$60
 sta (dst),y
 lda #<K2
 sta k2p
 lda #>K2
 sta k2h
 lda #>SNK
 sta vctpl+2
 lda #>SNL
 sta vctpl+5
 lda #1
 sta sp1
 lda #KS2
 sta sp2
 jmp genvc
KR=0
ktpl: ldy VT              ; 4   exactly 50 cycles = exactly one scanline
 ldx KCOL,y              ; 4
 lda K4,y                ; 4   thin outline
 sta $8000,x             ; 5
 sta $8004,x             ; 5
 lda K0,y                ; 4   solid body, left edge
 sta $8001,x             ; 5
 lda #$66                ; 2   50% grey core
 sta $8002,x             ; 5
 lda (k2p),y             ; 5   right edge
 sta $8003,x             ; 5
 nop                     ; 2
kfvbl: lda #32
 ldx #79
kv1: sta $8000,x
 dex
 bpl kv1
 inc p1
 inc p1
 dec p2
 lda partf
 and #3
 bne kv2
 dec p2
kv2: ldx p1
 ldy p2
 clc
 jmp VC
; ---------------- part 3: checkerboards
chinit: lda #0
 sta cf
 sta dir
chvbl: ldx cf
 lda fbank,x
 sta $fff0
 lda fpage,x
 sta idxp+2
 sta cr7+2
 clc
 adc #1
 sta cr0+2
 sta cr1+2
 sta cr2+2
 adc #1
 sta cr3+2
 sta cr4+2
 sta cr5+2
 adc #1
 sta cr6+2
 ldx #79
cc1:
"""+''.join(f'cr{r}: lda {[0,80,160,0,80,160,0,160][r]+0x9000},x\n sta $8000+{r*80},x\n' for r in range(8))+f"""
 dex
 bpl cc1
 ldx cf
 inx
 cpx #NF
 bcc cc2
 ldx #0
cc2: stx cf
 rts
fbank: .byte {','.join('$e0' if f<25 else '$ec' for f in range(NF))}
fpage: .byte {','.join(str((list(range(0x90,0xc0,4))+list(range(0xc0,0xe8,4))+list(range(0xf0,0xfc,4)))[f%25]) for f in range(NF))}
; build all {NF} frames in the expansion ram
precalc: lda #<CHKD
 sta src
 lda #>CHKD
 sta srh
 lda #0
 sta cf
pc1:
"""+''.join(f' lda #<PL+{k*80}\n sta dst\n lda #>PL+{k*80}\n sta dsh\n lda #80\n jsr unrle\n' for k in range(3))+f"""
 lda #<BUF
 sta dst
 lda #>BUF
 sta dsh
 lda #E
 jsr unrle
 ldy #2
pc2: lda (src),y
 sta s0,y
 dey
 bpl pc2
 lda #3
 jsr sadv
 ldx #7
pc3: stx cnt
 lda rowlo,x
 sta pcd+1
 lda rowhi,x
 sta pcd+2
 ; plane colour = x-bit xor y-bit; every plane is opaque
 txa
 lsr
 tay
 lda #0
 sbc #0
 eor #$ff
 sta e0
 tya
 lsr
 tay
 lda #0
 sbc #0
 eor #$ff
 sta e1
 tya
 lsr
 lda #0
 sbc #0
 eor #$ff
 sta e2
 ldx #79
pc4: lda PL,x
 eor e0
 sta a
 lda PL+80,x
 eor e1
 sta b
 lda PL+160,x
 eor e2
 and s2
 sta t
 eor s1
 and b
 eor t
 sta m
 eor s0
 and a
 eor m
 tay
 lda MAPT,y
pcd: sta BUF,x
 dex
 bpl pc4
 ldx cnt
 dex
 bpl pc3
 ldx cf
 lda fpage,x
 sta pw0+2
 clc
 adc #1
 sta pw1+2
 adc #1
 sta pw2+2
 adc #1
 sta pw3+2
 sei
 lda fbank,x
 sta $fff0
 ldx #0
pw: lda BUF,x
pw0: sta $9000,x
 lda BUF+256,x
pw1: sta $9100,x
 lda BUF+512,x
pw2: sta $9200,x
 lda BUF+768,x
pw3: sta $9300,x
 inx
 bne pw
 stx $fff0
 cli
 inc cf
 lda cf
 cmp #NF
 beq pcx
 jmp pc1
pcx: rts
rowlo: .byte 0,80,160,0,80,160,0,160
rowhi: .byte {','.join(str((BUF>>8)+i) for i in (1,1,1,2,2,2,3,0))}
unrle: sta tmp           ; (count,value) runs until tmp bytes written
ur1: ldy #0
 lda (src),y
 tax
 iny
 lda (src),y
 ldy #0
ur2: sta (dst),y
 inc dst
 bne ur3
 inc dsh
ur3: dec tmp
 dex
 bne ur2
 lda #2
 jsr sadv
 lda tmp
 bne ur1
 rts
sadv: clc
 adc src
 sta src
 bcc sa1
 inc srh
sa1: rts
; ---------------- cycle-exact display kernels
ktw: lda #$70
 sta kpl+1
 lda #>TWH
 sta khi+2
 lda #>TWL
 sta klo+2
 lda #>VT
 sta idxp+2
 bne kptr
kch: lda #$60
 sta kpl+1
 lda #>CHH
 sta khi+2
 lda #>CHL
 sta klo+2
kptr: lda idxp+2
 sta fi1+2
 lda khi+2
 sta fh1+2
 lda klo+2
 sta fl1+2
 jmp k1w
{sync(D0,'k1')}
fi1: ldx VT               ; line 46: address of effect line 0      4
 lda #12
 sta CR
fh1: lda TWH,x
 sta CD
 lda #13
 sta CR
fl1: lda TWL,x
 sta CD                  ; 32
{delay(50-32,'kz')}
{crt(5,0)}{crt(9,0)}     ; line 47: collapse the crtc frame to ONE scanline  24
{delay(50-26,'ky')}
 ldy #1                  ; 2
kl:
idxp: ldx VT,y           ; 4
 lda #12                 ; 2
 sta CR                  ; 4
khi: lda TWH,x           ; 4
 sta CD                  ; 4
 lda #13                 ; 2
 sta CR                  ; 4
klo: lda TWL,x           ; 4
 sta CD                  ; 4
 nop
 nop
 nop
 nop
 bit $00
 iny
 cpy #E
 bne kl                  ; = 50
 nop                     ; 49+2: one cycle late, harmless
 lda mode
 lda tpma_h
 lda #12
 sta CR
kph: lda #$13
 sta CD
 lda #13
 sta CR
kpl: lda #$60
 sta CD
{delay(20,'kx')}
 rts
tpma_h: .byte 0
kkf: jmp k2w
{sync(D0,'k2')}
{ptr(0)}                 ; 24
{delay(50-24,'kw')}
{crt(5,0)}{crt(9,1)}     ; two-line frames so that the 50% dither alternates
{delay(50-24-6,'kv')}
 jsr KEF                 ; 6  159 lines of 50 cycles
 nop
{ptr(0x6c0)}
{delay(16,'ku')}
 rts
"""
src=src.replace('KR=0\n','').replace('.align 1\n','\n')
al=''
for k in ('TWH','TWL','CHH','CHL','KCOL','K0','K2','K4','SN','SN2','SNK','SNL','MAPT'): al+=f' .align 256\n{k}: .data d_{k}\n'
for k in ('TWR','CHKD','TX0','TX1','TX2','TX3','TX4','CP1','CP2','CP3'): al+=f'{k}: .data d_{k}\n'
al+='NOTET: .data d_NOTED\nARPT: .data d_ARPD\nMELT: .data d_MELD\nDRT: .data d_DRD\n'
code,sy=assemble(src+al,0x401,syms)
assert sy['kl']>>8==sy['kph']>>8==sy['k1w']>>8, 'kernel crosses page'
end=0x401+len(code); print('end %04x'%end,'chk',len(CHK)); assert end<=KEF
open(OUT+'.prg','wb').write(b'\x01\x04'+code)
with open(OUT+'.lbl','w') as f:
    for k,v in sy.items():
        if isinstance(v,int): f.write(f'al {v:04x} .{k}\n')
