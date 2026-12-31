#!/usr/bin/env python3
"""One tower for every PET with 32K: builds tower.prg = machine check + unpacker + the packed games of ../tower and ../petscii"""
import os,sys
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE); sys.path[:0]=[ROOT]
from asm6502 import assemble
TOP=0x8000
def pack(d):
    """bytes: 0 = end, 1..127 = so many literals, 128..255 = copy 3..130 bytes, then the distance (2 bytes). cheapest way through"""
    n=len(d); INF=1<<30; last={}; best=[None]*n
    prev=[-1]*n
    for i in range(n-2):
        k=d[i:i+3]; prev[i]=last.get(k,-1); last[k]=i
    for i in range(n-2):
        j=prev[i]; m=0; o=0; tries=0
        while j>=0 and tries<400:
            if d[j:j+m+1]==d[i:i+m+1]:
                l=m
                while i+l<n and l<130 and d[j+l]==d[i+l]: l+=1
                if l>m: m,o=l,i-j
                if m==130: break
            j=prev[j]; tries+=1
        if m>=3: best[i]=(m,o)
    lit=[INF]*(n+1); cp=[INF]*(n+1); how=[None]*n; cost=[0]*(n+1)
    # cost[i] = bytes for d[i:]. literals: runs up to 127
    for i in range(n-1,-1,-1):
        c=INF
        for l in (*range(1,min(9,n-i)+1),*(x for x in (16,32,64,127) if x<=n-i)):
            q=1+l+cost[i+l]
            if q<c: c,how[i]=q,(0,l)
        if how[i][1]<=9 and i+1<n and how[i+1] and how[i+1][0]==0 and how[i+1][1]<127:         # make the next run longer
            q=cost[i+1]+1
            if q<=c: c,how[i]=q,(0,how[i+1][1]+1)
        if best[i]:
            m,o=best[i]
            for l in range(3,m+1):
                q=3+cost[i+l]
                if q<c: c,how[i]=q,(o,l)
        cost[i]=c
    o=bytearray(); i=0; gap=0
    while i<n:
        off,l=how[i]
        o+=bytes([l])+d[i:i+l] if not off else bytes([125+l,off&255,off>>8]); i+=l
    o.append(0); return bytes(o)
def unpack(z,size,org=0x401):
    """as the 6502 does it, in the same memory: the packed data ends at TOP"""
    mem=bytearray(65536); r=TOP-len(z); mem[r:TOP]=z; w=org; slack=1<<16
    while 1:
        c=mem[r]; r+=1
        if not c: break
        if c<128:
            for _ in range(c): mem[w]=mem[r]; w+=1; r+=1; slack=min(slack,r-w)
        else:
            o=mem[r]|mem[r+1]<<8; r+=2; slack=min(slack,r-w-(c-125))
            for _ in range(c-125): mem[w]=mem[w-o]; w+=1
    assert slack>=0,('the output runs into the packed data',slack); assert w-org==size
    return bytes(mem[org:w]),slack
def text(s): return [ord(c)&63 for c in s]
if __name__=='__main__':
    games={}
    for k,f in (('crtc','tower/tower'),('petscii','petscii/petscii')):
        d=open(f'{ROOT}/{f}.prg','rb').read(); assert d[:2]==b'\x01\x04'; d=d[2:]
        z=pack(d); u,slack=unpack(z,len(d)); assert u==d; games[k]=z; print(k,len(d),'->',len(z),'bytes, slack',slack)
    syms={'d_LOW':b''}
    # the unpacker runs in the cassette buffers
    low=f"""
low: ldy #0                ; move the packed game to the top of memory, last byte first
mv1: lda src+1
 cmp #0
lo1: dec src+1
 dec dst+1
mv2: dey
 lda (src),y
 sta (dst),y
 tya
 bne mv2
 dex
 bne lo1
up0: jsr get
 tax
 beq go
 bmi copy
up1: jsr get
 jsr put
 dex
 bne up1
 beq up0
copy: jsr get
 sta off
 jsr get
 sta off+1
 lda dst
 sec
 sbc off
 sta from
 lda dst+1
 sbc off+1
 sta from+1
 txa
 sec
 sbc #125
 tax
 ldy #0
cp1: lda (from),y
 inc from
 bne cp2
 inc from+1
cp2: jsr put
 dex
 bne cp1
 beq up0
get: ldy #0
 lda (src),y
 inc src
 bne ge1
 inc src+1
ge1: rts
put: ldy #0
 sta (dst),y
 inc dst
 bne pu1
 inc dst+1
pu1: rts
go: jmp $040d
lowend:
"""
    # simpler and shorter move: whole pages, see 'move' below
    low=low.replace(low[low.index('low:'):low.index('up0:')],"""low: ldy #0                ; move the packed game to the top of memory, last page first
mv2: dey
 lda (src),y
 sta (dst),y
 tya
 bne mv2
 dec src+1
 dec dst+1
 dex
 bne mv2
 lda stream
 sta src
 lda stream+1
 sta src+1
 lda #$01
 sta dst
 lda #$04
 sta dst+1
""")
    Z=dict(src=0x10,dst=0x12,off=0x14,off1=0x15,stream=0x18); Z['from_']=0x16
    low=low.replace('from','from_')
    lowcode,ls=assemble(low,0x27a,Z); assert ls['lowend']<=0x3ff
    msg=text('ONE MOMENT, BUILDING THE TOWER...'); bad=text('THIS NEEDS A PET WITH 32K')
    pages=lambda z:(len(z)+255)//256
    def pick(k): 
        z=games[k]; n=pages(z)*256
        # copy n bytes that end with the packed data; the first may be from before it, which does no harm
        return f""" lda #<({k}_end-256)
 sta src
 lda #>({k}_end-256)
 sta src+1
 lda #<{TOP-256}
 sta dst
 lda #>{TOP-256}
 sta dst+1
 ldx #{pages(z)}
 lda #<{TOP-len(z)}
 sta stream
 lda #>{TOP-len(z)}
 sta stream+1
"""
    src=f"""
 .word nxt
 .word 2026
 .byte $9e,49,48,51,55,0
nxt: .word 0
 sei
 cld
 ldx #$ff
 txs
 lda #$55                ; 32K?
 sta $7fff
 cmp $7fff
 bne small
 lsr
 sta $7fff
 cmp $7fff
 bne small
 ldy #0                  ; clear the screen
 lda #32
cl1: sta $8000,y
 sta $8100,y
 sta $8200,y
 sta $8300,y
 sta $8400,y
 sta $8500,y
 sta $8600,y
 sta $8700,y
 iny
 bne cl1
 ldx #{len(msg)-1}
ms1: lda msg,x
 sta $8000,x
 dex
 bpl ms1
 ldx #0
lw1: lda lowc,x
 sta $027a,x
 inx
 cpx #{len(lowcode)}
 bne lw1
; a crtc: its cursor registers can be read back
 ldx #14
 stx $e880
 lda #$2a
 sta $e881
 ldy $e881
 cpy #$2a
 bne pet
 lda #$15
 sta $e881
 ldy $e881
 cpy #$15
 bne pet
; 2K of screen memory (80 columns)? with 1K it shows up twice
 lda #$55
 sta $83ff
 lda #$2a
 sta $87ff
 cmp $87ff
 bne pet
 lda $83ff
 cmp #$55
 bne pet
 lda #32
 sta $83ff
 sta $87ff
{pick('crtc')} jmp $027a
pet: lda #32
 sta $83ff
{pick('petscii')} jmp $027a
small: ldx #{len(bad)-1}
sm1: lda bad,x
 sta $8000,x
 dex
 bpl sm1
 cli
 rts
msg: .data d_msg
bad: .data d_bad
lowc: .data d_low
"""
    s=dict(Z,d_msg=msg,d_bad=bad,d_low=lowcode)
    for k,z in games.items(): s['d_'+k]=z; src+=f'{k}: .data d_{k}\n{k}_end:\n'
    src+='END:\n'
    code,sy=assemble(src,0x401,s)
    for k,z in games.items(): assert sy[k+'_end']<=TOP and sy[k+'_end']-pages(z)*256>=0x401
    assert sy['END']<=0x7c00
    open(HERE+'/tower.prg','wb').write(b'\x01\x04'+code); print('tower.prg',len(code)+2,'bytes, ends at',hex(sy['END']))
