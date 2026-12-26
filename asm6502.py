"""Tiny two-pass 6502 assembler (just enough for the demo)."""
import re
T="""adc 69 65 75 - 6d 7d 79 61 71 -|and 29 25 35 - 2d 3d 39 21 31 -|asl - 06 16 - 0e 1e - - - 0a|bit - 24 - - 2c - - - - -
cmp c9 c5 d5 - cd dd d9 c1 d1 -|cpx e0 e4 - - ec - - - - -|cpy c0 c4 - - cc - - - - -|dec - c6 d6 - ce de - - - -
eor 49 45 55 - 4d 5d 59 41 51 -|inc - e6 f6 - ee fe - - - -|jmp - - - - 4c - - - - -|jsr - - - - 20 - - - - -
lda a9 a5 b5 - ad bd b9 a1 b1 -|ldx a2 a6 - b6 ae - be - - -|ldy a0 a4 b4 - ac bc - - - -|lsr - 46 56 - 4e 5e - - - 4a
ora 09 05 15 - 0d 1d 19 01 11 -|rol - 26 36 - 2e 3e - - - 2a|ror - 66 76 - 6e 7e - - - 6a|sbc e9 e5 f5 - ed fd f9 e1 f1 -
sta - 85 95 - 8d 9d 99 81 91 -|stx - 86 - 96 8e - - - - -|sty - 84 94 - 8c - - - - -"""
M=['imm','zp','zpx','zpy','abs','absx','absy','indx','indy','acc']
OPS={}
for l in T.replace('\n','|').split('|'):
    f=l.split(); OPS[f[0]]={m:int(h,16) for m,h in zip(M,f[1:]) if h!='-'}
IMP=dict(clc=0x18,cld=0xd8,cli=0x58,clv=0xb8,dex=0xca,dey=0x88,inx=0xe8,iny=0xc8,nop=0xea,pha=0x48,pla=0x68,rti=0x40,
 rts=0x60,sec=0x38,sei=0x78,tax=0xaa,tay=0xa8,tsx=0xba,txa=0x8a,txs=0x9a,tya=0x98,php=0x08,plp=0x28)
BR=dict(bcc=0x90,bcs=0xb0,beq=0xf0,bmi=0x30,bne=0xd0,bpl=0x10,bvc=0x50,bvs=0x70)
def assemble(src,org,syms):
    base=dict(syms); lines=src.split('\n'); far=set()    # far: branches rewritten as inverse branch + jmp
    def pas(final):
        nonlocal syms
        if not final: syms=dict(base)
        grew=False
        pc=org; out=bytearray()
        def ev(e):
            e=re.sub(r'\$([0-9a-fA-F]+)',r'0x\1',e).replace('%','0b') if '%%' not in e else e
            e=re.sub(r'\*(?=[+-]\d)',str(pc),e) if e.startswith('*') else e
            e=e.strip(); f=None
            if e[0] in '<>': f=e[0]; e=e[1:]
            try: v=eval(e,{},syms)
            except NameError:
                if final: raise
                return None if not f else 0
            return v if not f else (v&255 if f=='<' else v>>8&255)
        for n,l in enumerate(lines):
            l=l.split(';')[0].strip()
            m=re.match(r'^(\w+):\s*(.*)$',l)
            if m: 
                if not final and m[1] in syms: raise Exception('dup '+m[1])
                syms[m[1]]=pc; l=m[2]
            if not l: continue
            op,_,a=l.partition(' '); a=a.strip(); b=None
            try:
                if op=='.byte': b=bytes((ev(x) or 0)&255 for x in a.split(','))
                elif op=='.word': b=b''.join((ev(x) or 0).to_bytes(2,'little') for x in a.split(','))
                elif op=='.align': k=ev(a); b=bytes(-pc%k)
                elif op=='.org': b=bytes(max(0,ev(a)-pc))
                elif op=='.data': b=bytes(syms[a])
                elif op in IMP: b=bytes([IMP[op]])
                elif op=='jmp' and a[0]=='(' and a[-1]==')':
                    v=ev(a[1:-1]) or 0; assert v&255!=255,'6502 indirect jump bug'; b=bytes([0x6c,v&255,v>>8])
                elif op in BR:
                    t=ev(a); d=0 if t is None else t-pc-2
                    if n in far: t=t or 0; b=bytes([BR[op]^0x20,3,0x4c,t&255,t>>8])
                    else:
                        if final and not -128<=d<=127: far.add(n); grew=True
                        b=bytes([BR[op],d&255])
                else:
                    o=OPS[op]
                    if a in('','a') and 'acc' in o: b=bytes([o['acc']])
                    elif a[0]=='#': b=bytes([o['imm'],(ev(a[1:]) or 0)&255])
                    else:
                        if a.endswith('),y'): md,e='indy',a[1:-3]
                        elif a.endswith(',x)'): md,e='indx',a[1:-3]
                        elif a.endswith(',x'): md,e='x',a[:-2]
                        elif a.endswith(',y'): md,e='y',a[:-2]
                        else: md,e='',a
                        v=ev(e)
                        if md in('x','y',''):
                            md='zp'+md if v is not None and v<256 and 'zp'+md in o else 'abs'+md
                        v=v or 0
                        b=bytes([o[md],v&255])+(bytes([v>>8]) if md[0]=='a' else b'')
            except Exception as x: raise Exception(f'line {n+1}: {l}: {x!r}')
            out+=b; pc+=len(b)
        return bytes(out),grew
    while 1:
        a,_=pas(False); b,grew=pas(True); assert len(a)==len(b)
        if not grew: break
    return b,syms
def delay(n,lab):
    """exact n-cycle delay, clobbers x,y (code must not straddle a page)"""
    if n<2: assert n==0; return ''
    for a in range(1,256):
        for b in range(1,256):
            r=n-(1+a*(5*b+6))
            if r==0 or 2<=r<=9: 
                s=f' ldx #{a}\n{lab}a: ldy #{b}\n{lab}b: dey\n bne {lab}b\n dex\n bne {lab}a\n'
                if r&1: s+=' bit $00\n'; r-=3
                return s+' nop\n'*(r//2)
    if n&1: return ' bit $00\n'+' nop\n'*((n-3)//2)
    return ' nop\n'*(n//2)
