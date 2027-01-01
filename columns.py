"""Generates the column loops of the wall renderer, one set for each of the two screen pages.

Heights on the screen are bytes in eighths of a row: 8*r+f is pixel line f of row r. Rows 1..18 are the view, row 0 is
above it and row 19 below. The eye level is 80, between rows 9 and 10. All tables avoid f=0.
tops[] and bots[] hold the first open row and the first row below the open part, also times 8.
X is the column. In low detail only even columns are drawn (xl, the end of the loop, is odd then). The table at lu gives the logarithm of the wall's scale there: Y, the index into the tables of the wall
(eu, ed, e3, e4: edges, wcp: characters)."""
PAGE=(0x8000,0x8000+48*18); BAR=0x8000+48*36               # two pages for the view, and the status bar
CRT=[50,24,32,8,47,4,34,46,0,7,0,0,16,0]                    # video chip at the start: 48 characters, lines of 51 cycles, sync 20 lines before the end
def row(P,r): return PAGE[P]+48*(r-1) if r<19 else BAR+48*(r-19)
def head(L,entry=None):   # the address of the wall's logarithms goes straight into the loop
    return f'{entry or L+"i"}: lda lu\n sta {L}+1\n lda lu+1\n sta {L}+2\n inx\n{L}: ldy $ffff,x\n'
LOOPS=[]                                                  # the branches back: in low detail they go to the inx before the loop
def nxt(L,to): LOOPS.append(L); return f' inx\n cpx xl\n{L}r: bne {L}\n'+(f' jmp {to}\n' if to else ' rts\n')
def stubs(P):
    """one page: at 8*r writes an edge into row r and runs on into the wall, away from it towards the eye level.
    another one, STE: only writes the edge"""
    s=f' .align 256\nSTB{P}: .byte 0,0,0,0,0,0,0,0\n'
    for r in range(1,19): s+=f' sta {row(P,r)},x\n lda wch\n jmp '+(f'CHT{P}+{3*r}' if r<10 else f'CHB{P}+{3*(19-r)}')+'\n'
    s+=' .byte 0,0,0,0,0,0,0,0\n'+f'CHT{P}:'+''.join(f' sta {row(P,r)},x\n' for r in range(1,10))+f' jmp so{P}b\n .byte 0,0\n'
    s+=f'CHB{P}:'+''.join(f' sta {row(P,r)},x\n' for r in range(18,9,-1))+f' jmp so{P}n\n'
    s+=f' .align 256\nSTE{P}: .byte 0,0,0,0,0,0,0,0\n'+''.join(f' sta {row(P,r)},x\n rts\n .byte 0,0,0,0\n' for r in range(1,19))
    s+=f'CHG{P}:'+''.join(f' sta {row(P,r)},x\n' for r in range(1,19))+' rts\n'
    return s
def solid(P):
    """solid wall, ceiling above and floor below the eye: from both edges towards the middle"""
    return head(f'so{P}')+f''' lda (wcp),y
 cmp wch
 bne so{P}s
so{P}a: lda (ed),y
 sta yb
 lda (eu),y
 cmp tops,x
 bcc so{P}c
 tay
 and #$f8
 sta so{P}j+1
so{P}t: lda ETB,y
so{P}j: jmp STB{P}
so{P}s: jsr shd{P}
 jmp so{P}a
so{P}c: lda tops,x                ; the top edge is hidden: start at the first open row
 cmp #81
 bcs so{P}n                ; column already closed
 tay
 lda CTA,y
 sta so{P}d+1
 lda wch
so{P}d: jmp CHT{P}
so{P}e: lda bots,x
 tay
 lda CBA,y
 sta so{P}f+1
 lda wch
so{P}f: jmp CHB{P}
so{P}b: lda yb
 cmp bots,x
 bcs so{P}e
 tay
 and #$f8
 sta so{P}k+1
so{P}u: lda EBB,y
so{P}k: jmp STB{P}
so{P}n:'''+nxt(f'so{P}','wls')
def shade(P):
    """new wall character in A: picks the edge characters that go with it, keeps X and Y"""
    T=[f'so{P}t',f'vs{P}t']; B=[f'so{P}u',f'vs{P}u']
    return f'br{P}: .byte $80\nshd{P}: sta wch\n sty t0\n tay\n and #$80\n cmp br{P}\n beq sh{P}c               ; the edges are right already\n sta br{P}\n tya\n bmi sh{P}b\n lda #>ETD\n'+''.join(f' sta {l}+2\n' for l in T+B)+f' jmp sh{P}c\nsh{P}b: lda #>ETB\n'+''.join(f' sta {l}+2\n' for l in T)+' lda #>EBB\n'+''.join(f' sta {l}+2\n' for l in B)+f'''sh{P}c: lda seam
 beq sh{P}d
 lda #0                    ; first column of a wall: a line along its edge
 sta seam
 tya
 and #$80
 ora #$65
 sta wch
sh{P}d: ldy t0
 rts
'''
def seg(P):
    """a piece of wall in column X from edge ya down to edge yz, clipped; needs ya < bots, yz >= tops"""
    return f'''vs{P}: lda yz
 cmp bots,x
 bcs vs{P}1
 tay
 and #$f8
 sta ve
 sta vs{P}k+1
vs{P}u: lda EBB,y
vs{P}k: jsr STE{P}
 jmp vs{P}2
vs{P}1: lda bots,x
 sta ve
vs{P}2: lda ya
 cmp tops,x
 bcc vs{P}3
 tay
 and #$f8
 cmp ve
 bcs vs{P}9
 sta vs{P}l+1
 adc #8
 sta t0
vs{P}t: lda ETB,y
vs{P}l: jsr STE{P}
 lda t0
 bne vs{P}4
vs{P}3: lda tops,x
vs{P}4: cmp ve
 bcs vs{P}9
 tay
 lda R3,y
 sta vs{P}j+1
 ldy ve
 lda R3,y
 tay
 lda #$60
 sta STE{P},y
 lda wch
vs{P}j: jsr STE{P}
 lda #$9d
 sta STE{P},y
vs{P}9: rts
'''
def solidg(P):
    """solid wall, any case"""
    return head(f'sg{P}')+f''' lda (wcp),y
 cmp wch
 beq sg{P}a
 jsr shd{P}
sg{P}a: lda (eu),y
 sta ya
 lda (ed),y
 sta yz
 lda tops,x
 cmp bots,x
 bcs sg{P}n
 lda yz
 cmp tops,x
 bcc sg{P}n
 lda ya
 cmp bots,x
 bcs sg{P}n
 jsr vs{P}
sg{P}n:'''+nxt(f'sg{P}','wlx')
def portal(P,uf,lf):
    """opening. uf/lf = 0: ceiling/floor goes on at the same height, 1: a piece of wall, 2: the other side is higher/lower"""
    L=f'p{P}{uf}{lf}'; s=head(L)
    if 1 in(uf,lf): s+=f' lda (wcp),y\n cmp wch\n beq {L}a\n jsr shd{P}\n{L}a:\n'
    s+=f' lda tops,x\n cmp bots,x\n bcs {L}n\n'
    if lf: s+=' lda (ed),y\n sta yb\n'
    if lf==1: s+=' lda (e4),y\n sta yl\n'
    if uf==1: s+=' lda (e3),y\n sta yu\n'
    if uf: s+=' lda (eu),y\n'
    if uf==2: s+=f' cmp tops,x\n bcc {L}t\n cmp bots,x\n bcs {L}z\n tay\n and #$f8\n sta {L}k+1\n adc #8\n sta tops,x\n lda ETD,y\n{L}k: jsr STE{P}\n'
    if uf==1: s+=f' cmp bots,x\n bcs {L}z\n sta ya\n lda yu\n cmp tops,x\n bcc {L}t\n sta yz\n jsr vs{P}\n lda yu\n cmp bots,x\n bcs {L}z\n and #$f8\n adc #8\n sta tops,x\n'
    s+=f'{L}t:\n'
    if lf==2: s+=f' lda yb\n cmp bots,x\n bcs {L}b\n cmp tops,x\n bcc {L}z\n tay\n and #$f8\n sta {L}l+1\n sta bots,x\n lda ETD,y\n{L}l: jsr STE{P}\n'
    if lf==1: s+=f' lda yb\n cmp tops,x\n bcc {L}z\n sta yz\n lda yl\n cmp bots,x\n bcs {L}b\n sta ya\n jsr vs{P}\n lda yl\n cmp tops,x\n bcc {L}z\n and #$f8\n sta bots,x\n'
    s+=f'{L}b: lda tops,x\n cmp bots,x\n bcs {L}n\n sta open\n{L}n:'+nxt(L,'ppq')+f'{L}z: lda #255\n sta tops,x\n bne {L}n\n'
    return s
def floor(P):
    """floors that are not dots: filled along the foot of the wall before the wall is drawn"""
    return head(f'fp{P}')+f''' lda (ed),y
 and #$f8
 cmp tops,x
 bcs fp{P}1
 lda tops,x
fp{P}1: cmp bots,x
 bcs fp{P}n
 tay
 lda R3,y
 sta fp{P}j+1
 ldy bots,x
 lda R3,y
 tay
 lda #$60
 sta STE{P},y
 lda fch_
fp{P}j: jsr STE{P}
 lda #$9d
 sta STE{P},y
fp{P}n:'''+nxt(f'fp{P}','')
def loops():
    s=''; LOOPS.clear()
    for P in(0,1):
        s+=stubs(P)+solid(P)+shade(P)+seg(P)+solidg(P)+floor(P)
        for uf in range(3):
            for lf in range(3):
                if uf or lf: s+=portal(P,uf,lf)
    names=[]
    for P in(0,1): names+=[f'so{P}i',*[f'p{P}{q//3}{q%3}i' for q in range(1,9)],f'sg{P}i']
    s+='LBL: .byte '+','.join(f'<{l}r+1' for l in LOOPS)+'\nLBH: .byte '+','.join(f'>{l}r+1' for l in LOOPS)+'\n'
    s+='LPL: .byte '+','.join('<'+n for n in names)+'\nLPH: .byte '+','.join('>'+n for n in names)+'\n'
    return s
