; ================= multiply: A * Y -> A = hi, mlo = lo (quarter squares)
umul: sta p1
 sta p3
 eor #$ff
 sta p2
 sta p4
 sec
 lda (p1),y
 sbc (p2),y
 sta mlo
 lda (p3),y
 sbc (p4),y
 rts
; 16 bit magnitude dl,dh * A / 256 -> th,tl
mul168: sta mq
 ldy dl
 jsr umul
 sta tl
 lda mq
 ldy dh
 jsr umul
 sta th
 lda mlo
 clc
 adc tl
 sta tl
 bcc mz1
 inc th
mz1: rts
; ================= vector from the player to (oxh:oxl, oyh:oyl): magnitudes in 1/64 unit, signs in bit 7
delta: lda oxl
 sec
 sbc pxl
 sta dxl
 lda oxh
 sbc pxh
 ldy #0
 bcs dl1
 sta dxh
 tya
 sec
 sbc dxl
 sta dxl
 tya
 sbc dxh
 ldy #$80
dl1: sty sdx
 lsr
 ror dxl
 lsr
 ror dxl
 sta dxh
 lda oyl
 sec
 sbc pyl
 sta dyl
 lda oyh
 sbc pyh
 ldy #0
 bcs dl2
 sta dyh
 tya
 sec
 sbc dyl
 sta dyl
 tya
 sbc dyh
 ldy #$80
dl2: sty sdy
 lsr
 ror dyl
 lsr
 ror dyl
 sta dyh
 rts
; ================= the player's position turned into the view, in 1/64 unit: apl,aph (sideways) and afl,afh (ahead)
; the vertices are kept turned the same way, so a vertex minus this is the vertex as seen by the player
rotp: ldx qa                 ; angle within the quarter turn
 lda SN16L,x
 sta m1l
 lda SN16H,x
 sta m1h
 lda #64
 sec
 sbc qa
 tax
 lda SN16L,x
 sta m2l
 lda SN16H,x
 sta m2h
 ldx #0                    ; x * sin , x * cos
 jsr rot2
 lda t3
 sta t5
 lda t4
 sta t6
 lda t1
 sta afl
 lda t2
 sta afh
 ldx #2                    ; y * sin , y * cos
 jsr rot2
 lda t1                    ; sideways = y cos - x sin
 sec
 sbc t5
 sta apl
 lda t2
 sbc t6
 sta aph
 lda afl                   ; ahead = x cos + y sin
 clc
 adc t3
 sta afl
 lda afh
 adc t4
 sta afh
 rts
; coordinate pxl,x * sine -> t4,t3 ; * cosine -> t2,t1 ; both / 4
rot2: lda pxh,x
 sta p1
 sta p3
 eor #$ff
 sta p2
 sta p4
 ldy m1h
 sec
 lda (p1),y
 sbc (p2),y
 sta t3
 lda (p3),y
 sbc (p4),y
 sta t4
 ldy m2h
 sec
 lda (p1),y
 sbc (p2),y
 sta t1
 lda (p3),y
 sbc (p4),y
 sta t2
 ldy m1l
 sec
 lda (p1),y
 sbc (p2),y
 lda (p3),y
 sbc (p4),y
 clc
 adc t3
 sta t3
 bcc ro_1
 inc t4
ro_1:
 ldy m2l
 sec
 lda (p1),y
 sbc (p2),y
 lda (p3),y
 sbc (p4),y
 clc
 adc t1
 sta t1
 bcc ro_2
 inc t2
ro_2:
 lda pxl,x
 beq ro4
 sta p1
 sta p3
 eor #$ff
 sta p2
 sta p4
 ldy m1h
 sec
 lda (p1),y
 sbc (p2),y
 lda (p3),y
 sbc (p4),y
 clc
 adc t3
 sta t3
 bcc ro_3
 inc t4
ro_3:
 ldy m2h
 sec
 lda (p1),y
 sbc (p2),y
 lda (p3),y
 sbc (p4),y
 clc
 adc t1
 sta t1
 bcc ro_4
 inc t2
ro_4:
ro4: lsr t4
 ror t3
 lsr t4
 ror t3
 lsr t2
 ror t1
 lsr t2
 ror t1
 rts
; ================= vertex Y as seen by the player. A = 0: in view, its column is in VCOL. 1: left of it, 2: right of it, 3: behind
@getv
gvf: jmp gvg                ; (midl changes this for a moment)
gvg: ldx #0
 lda rl
 clc
 adc fl
 lda rh
 adc fh
 bpl gf1
 inx
gf1: lda fl
 cmp rl
 lda fh
 sbc rh
 bpl gf2
 inx
 inx
gf2: txa
 sta VFLG,y
 beq gf3
 rts
gf3: lda rh
 bmi gf4
 jsr qrat
 clc
 adc #24
 and cmask
 ldy vtx
 sta VCOL,y
 lda #0
 rts
gf4: jsr negr
 jsr qrat
 eor #$ff
 sec
 adc #24
 and cmask
 ldy vtx
 sta VCOL,y
 lda #0
 rts
negr: lda #0
 sec
 sbc rl
 sta rl
 lda #0
 sbc rh
 sta rh
 rts
; ================= 24 * r / f for 0 <= r <= f ; leaves the leading 8 bits of f in f8
qrat: ldx fh
 beq qsm
 lda QJ,x
 sta qj+1
qj: jmp QV
qsm: lda fl                 ; closer than 4 units
 bmi qs2
 beq qs3
qs1: asl rl
 asl
 bpl qs1
qs2: sta f8
 lda rl
 jmp qco
qs3: lda #0
 rts
@qv
qco: sta p3
 eor #$ff
 sta p4
 ldx f8
 ldy RC-128,x
 sec
 lda (p3),y
 sbc (p4),y
 tax
 lda COLT,x
 rts
; ================= the view
render: lda #255
 sta fwall
 sta lpl
 inc frame
 bne rnz
 ldx #127                  ; frame numbers start over: forget the cache
 lda #0
rny: sta VS,x
 dex
 bpl rny
 inc frame
rnz: ldy ang
 lda SINS,y
 sta ssin
 tya
 clc
 adc #64
 tay
 lda SINS,y
 sta scos
 lda #0                    ; minus the direction of view, 1024 steps in a circle (things)
 sta anh
 sec
 sbc ang
 asl
 rol anh
 asl
 rol anh
 sta anl
 lda ang
 and #63
 sta qa
 jsr rotp
 ldx qa                    ; vertices turned by this angle
 lda VTB,x
 sta vctl
 lda ang
 asl
 rol
 rol
 and #3
 tay
 lda GVL,y
 sta gva+1
 sta gvb+1
 lda GVH,y
 sta gva+2
 sta gvb+2
 tya
 and #1
 bne rnq
 ldy #0                    ; sideways from the first table, ahead from the second
@vptr a b
 jmp rnr
rnq: ldy apl                ; a quarter turn on it is the other way round
 lda afl
 sta apl
 sty afl
 ldy aph
 lda afh
 sta aph
 sty afh
@vptr b a
rnr: lda pxl                ; distance to axis-parallel walls: position, or its complement for walls facing back
 sta PL
 eor #$ff
 sta PL+1
 lda pxh
 sta PC
 eor #$ff
 sta PC+1
 lda pyl
 sta PL+2
 eor #$ff
 sta PL+3
 lda pyh
 sta PC+2
 eor #$ff
 sta PC+3
@open                       every column is open from row 1 to 18
; low detail: when pictures are late again and again, walls are drawn in every other column for the next 16 pictures. not while
; the player stands still: then there is time to look, and nothing moves that could jerk
 ldx latc
 beq rl9
 dec latc
rl9: ldx lodc
 beq rl1
 dex
 stx lodc
 lda keys
 and #63
 tax
rl1: txa
 beq rl2
 lda #1
rl2: cmp lod
 beq rnp
 sta lod
 eor #$ff                  ; all loops jump back to one byte earlier or later
 sta cmask
 lsr
 lda #1
 bcs rl3
 lda #$ff
rl3: sta t0
 ldx #NLOOP-1
rl4: lda LBL,x
 sta q0
 lda LBH,x
 sta q0+1
 ldy #0
 lda (q0),y
 clc
 adc t0
 sta (q0),y
 dex
 bpl rl4
; which memory is where: ctl first, so that an interrupt in between leaves it right. it has to have the screen in
ctlon: lda #CTL
ctlset: sta ctl
 sta $fff0
 rts
rnp: lda flip               ; is the hidden page still waiting for its turn?
 beq rnw
 lda since                 ; yes. if the next interrupt shows it, the other one is free as soon as the beam is far enough
 beq rnp
 ldy st
 cpy #5
 bcs rnpq
 cpy #4
 bcc rnp
 ldy gcnt                  ; (the rows of the gun come from line 123 on, and then the timer is below FREEG)
 beq rnpo
 lda $e845
 cmp #FREEG
 bcs rnp
 bcc rnpq
rnpo: lda $e845
 cmp #FREEH
 bcs rnp
rnpq: sei
 lda flip
 beq rnp1
 lda page
 eor #1
 sta page
 lda #2
 sta flip
rnp1: cli
rnw: ldx page
 lda SPCH,x
 sta dcs+2
 sta dcj+2
 sta dcr+2
 sta dcq+2
 sta dck+2
 sta dct+2
 sta dcy+2
 lda SPEH,x
 sta ln3+2
 sta ln4+2
 sta ln5+2
 sta rpb+2
 sta rpc+2
 lda SP10,x
 sta ln2+1
 lda SP10+2,x
 sta ln2+2
 lda lod
 beq rnf
 lda flip
 bne rnf
 ldx #46
 lda #0
 sta rlo
 jsr lowcl                 ; every other column: code made at the start, like the other one
 jmp rnc
rnf: lda #CTL+8                ; ceiling and floor: code in the extra memory. rows 9 and 10 always end up behind walls
 jsr ctlset
 txa
 bne rnb
 jsr CLR0
 jmp rnc
rnb: jsr CLR1
 jsr CLR2
rnc: jsr ctlon
 lda #1
 sta QW
 lda #0
 sta nrg
 sta lrl
 sta npr
 sta cvr
 sta solo
 sta qh
 sta nln
 sta wch
 sta ne
 sta ncl
 sta QA
 sta QO
 lda #1
 sta qt
 lda psec
 sta QS
 lda #48
 sta QB
rn2w: ldy qh
 lda QS,y
 sta sec
 lda QA,y
 sta wx1
 lda QB,y
 sta wx2
 lda QO,y
 sta odd
 lda QW,y
 sta virg
 jsr sector
 inc qh
 lda qh
 cmp qt
 bne rn2w
 jsr ctlon
 lda lod
 beq rl6
 lda cvr                   ; low detail: copy each column to its neighbour, but not where the walls are in full detail already
 cmp #48
 beq rl5a
 ldx #46
 lda #0
 jsr lowcp
 jmp rl6a
rl5: dec nrg
 ldy nrg
 ldx RGB,y
 dex
 dex
 lda RGA,y
 jsr lowcp
rl5a: lda nrg
 bne rl5
rl6a: ldy npr                ; steep edges: the odd columns. the ones in front are the last to be written
 beq rl6b
rpa: dey
 ldx RQX,y
 lda RQO,y
 sta rpb+1
 lda RQP,y
rpb: jsr STE0
 lda RQN,y
 sta rpc+1
 lda RQC,y
rpc: jsr STE0
 tya
 bne rpa
rl6b: ldx nln               ; the lines along the ends of walls
 beq rl6
 ldy #0
ln1: sty t3
 ldx LNX,y
 lda LNA,y
 sta ln4+1
 lda LNC,y
 sta t0
 lda LNB,y
 sta ln3+1
 jsr line
 ldy t3
 iny
 cpy nln
 bne ln1
rl6: ldx lbn                ; what is written on walls
 bne rl7
 jmp sprites
rl7: dex
 stx lbn
 lda LBS,x
 sta xs
 lda LBE,x
 sta xe
 ldy LBI,x
 lda #72                   ; on row 9, above the gun
 sta t4
 lda #255
 sta cp
 jsr label
 jmp rl6
lowcl: ldy page                ; clear every other column from X down to rlo
 bne lowc1
 jmp IMAGE
lowc1: jmp IMAGE+61
lowcp: sta rlo                 ; copy them, down to A
 ldy page
 bne lowc2
 jmp IMAGE+122
lowc2: jmp IMAGE+239
range: lda xe                  ; columns xs to xe have to be copied
 sec
 sbc xs
 clc
 adc cvr
 sta cvr
 ldy nrg
 cpy #12
 bcs rng9
 lda xs
 sta RGA,y
 lda xe
 sta RGB,y
 inc nrg
 rts
rng9: lda #128                 ; too many: copy all
 sta cvr
 rts
unseen: lda lod                ; columns of an opening that is not worth a look
 beq uns9
 lda virg
 beq uns9
 lda pk
 beq range
uns9: rts
stepby: sta t0                 ; the loop of this solid wall goes on by A columns more or less each time
 lda pk
 beq spb1
 lda #1
spb1: ldx page
 beq spb2
 ora #NLOOP//2
spb2: tax
 lda LBL,x
 sta q0
 lda LBH,x
 sta q0+1
 ldy #0
 lda (q0),y
 clc
 adc t0
 sta (q0),y
 rts
; ----------------- one sector seen through columns wx1 .. wx2-1
sector: jsr snap
 lda vctl
 jsr ctlset
 ldx sec
 lda SC,x
 sta hc
 lda SF,x
 sta hf
 lda SFC,x
 sta fch_
 lda SW1,x
 sta wend
 lda SW0,x
 sta wbeg
 lda wx2                   ; columns without a wall so far. the walls come in order, from the one that was leftmost last time
 sec
 sbc wx1
 sta ncov
 lda SST,x
 sta wst
 tax
wl0: ldy WK,x               ; which way does it face? 4 = diagonal
 lda PC,y
 cmp WX,x
 bcc wly                   ; seen from behind
 sbc WX,x
 sta dh
 lda PL,y
 sta dl
 stx wi
 sty wo
 ldy WV0,x
 lda VS,y
 cmp frame
 bne gva
 lda VFLG,y
 bcs wl0a
gva: jsr gv0
wl0a: asl
 asl
 sta fa
 ldx wi
 ldy WV1,x
 lda VS,y
 cmp frame
 bne gvb
 lda VFLG,y
 bcs wl0b
gvb: jsr gv0
wl0b: ora fa
 tay
 ldx wi
 lda ACT,y
 beq wly
 sta act
 ldy #0                    ; left end
 lsr
 bcs wl1
 ldy WV0,x
 lda VCOL,y
 cmp wx2
 bcs wly
 ldy #1
 cmp wx1
 bcs wl2
 ldy #0
wl1: lda wx1
wl2: sta xs
 sty seam                  ; a line along this edge, if it can be seen
 lda wx2                   ; right end
 lsr act
 lsr act
 bcs wl4
 ldy WV1,x
 lda VCOL,y
 cmp wx2
 bcc wl4
 lda wx2
wl4: sta xe
 cmp xs
 beq wly
 bcs wall
wly: inx
 cpx wend
 bne wly1
 ldx wbeg
wly1: cpx wst
 bne wl0
wlz: rts
wle: lda solo
 beq wle0
 lda #$ff
 jsr stepby
wle0: lda seam               ; a solid wall is done, now the lines along its ends. they are drawn later
 beq wle1
 ldy xs
 ldx xs
 lda #$65
 jsr edge
wle1: ldx wi
 lda WLN,x                 ; a long wall: one in the middle, too
 cmp #MIDL
 bcc wle3
 lda xe
 sbc xs
 cmp #MIDW
 bcc wle3
 jsr midl
wle3: ldx wi                ; on the right only if an opening follows: a wall has its own line there
 lda WNS,x
 and #$20
 beq wle2
 lda xe
 cmp wx2
 beq wle2
 ldy xl
 dey
 tax
 dex
 lda #$67
 jsr edge
wle2: lda pk
 beq wls
 jmp wlx
; the middle of wall X: both ends as seen by the player, added up. that is twice as far away, in the same column
midl: lda vctl
 jsr ctlset
 lda #<mdr
 sta gvf+1
 lda #>mdr
 sta gvf+2
 ldy WV0,x
 jsr mdj
 ldx #3
md1: lda rl,x
 sta t1,x
 dex
 bpl md1
 ldx wi
 ldy WV1,x
 jsr mdj
 lda #<gvg
 sta gvf+1
 lda #>gvg
 sta gvf+2
 clc
 lda rl
 adc t1
 sta rl
 lda rh
 adc t2
 sta rh
 clc
 lda fl
 adc t3
 sta fl
 lda fh
 adc t4
 sta fh
 ldy #127
 sty vtx
 jsr gvg
 tay
 jsr ctlon
 tya
 bne mdr
 lda VCOL+127
 cmp xl
 bcs mdr
 cmp xs
 beq mdr
 bcc mdr
 tax
 tay
 lda #$65
 bne edge
mdr: rts
mdj: jmp (gva+1)
edge: sta t0                ; line A in column X, as high as the wall is in column Y
 stx t1
 tya
 tax
 lda (lu),y
 tay
 lda wch
 and #$80
 ora t0
 sta t0
 lda (ed),y                ; down to the bottom edge, or to what hides it
 cmp bots,x
 bcc ed1
 lda bots,x
ed1: and #$f8
 sta t2
 lda (eu),y
 cmp tops,x
 bcs ed2
 lda tops,x
 bcc ed3
ed2: and #$f8
 adc #7
ed3: cmp t2
 bcs edx
 tay
 lda R3,y
 sta ln4+1
 ldy t2
 lda R3,y
 sta ln3+1
 ldx t1
 ldy lod
 beq line
 ldy solo
 beq edl
 lda t0
 and #2                   ; full detail here: only look at the lines of this picture, next to it may be an old one
 bne edr
 dex
 cpx lrl
 beq edx
 inx
 jmp ln2a
edr: stx lrl
 bne ln2a
edl: ldy nln                   ; low detail: not before the columns have been copied
 cpy #NLN
 bcs edx
 sta LNB,y
 lda ln4+1
 sta LNA,y
 txa
 sta LNX,y
 lda t0
 sta LNC,y
 inc nln
edx: rts
line: lda t0
 and #2
 bne ln2a
ln2: lda $ffff,x             ; right next to the end of another one: no second line
 and #$7f
 cmp #$67
 beq edx
ln2a: ldy ln3+1
 lda #$60
ln3: sta STE0
 lda t0
ln4: jsr STE0
 lda #$9d
ln5: sta STE0,y
 rts
wls: ldx wi                 ; a flat wall across the eye level is done: does it say something?
 lda WLB,x
 beq wlc
 ldx xs                    ; yes. written at the end, if the eye level is not hidden here
 tay
 lda #72
 cmp tops,x
 bcc wlc
 cmp bots,x
 bcs wlc
 tya
 ldy lbn
 cpy #4
 bcs wlc
 sta LBI,y
 txa
 sta LBS,y
 lda xe
 sta LBE,y
 inc lbn
wlc: lda ncov               ; the window is full: done
 clc
 adc xs
 sec
 sbc xe
 sta ncov
 beq wlz
wlx: lda vctl               ; vertices in, they may lie below the screen
 sta ctl
 sta $fff0
 ldx wi
 jmp wly
; ----------------- a visible piece of wall
wall: lda xs
 cmp wx1
 bne wa0
 txa
 ldy sec
 sta SST,y
wa0: lda sec
 cmp psec
 bne wa1
 lda xs
 cmp #25
 bcs wa1
 lda xe
 cmp #25
 bcc wa1
 stx fwall
wa1: ldy WN,x
 cpy #255
 beq wso
 lda SF,y                  ; a closed door is a wall
 cmp SC,y
 bcs wso
 sty nsec
 lda #0                    ; upper part 3, higher ceiling 6 ; lower part 1, lower floor 2
 sta pk
 lda SC,y
 cmp hc
 beq wa3
 lda #6
 bcs wa2
 lda #3
wa2: sta pk
wa3: lda SF,y
 cmp hf
 beq wa5
 bcs wa4
 inc pk
wa4: inc pk
wa5: lda pk
 bne wa6
 inc open                  ; nothing to draw
 jmp ppq
wso: lda #0                 ; solid: the quick way needs the floor below and the ceiling above the eye
 sta pk
 sta nsec
 lda odd
 bne wsg
 lda ez
 cmp hf
 bcc wsg
 cmp hc
 bcc wa7
wsg: lda #12
 sta pk
 bne wa7
wa6: lda #0
 sta seam
wa7: lda #CTL                ; screen in
 sta ctl
 sta $fff0
 lda WNS,x
 and #8                     ; in line with the wall before it?
 beq wpn
 dex
 cpx lpl
 bne wpm
 inx
 stx lpl
wpr: ldy pk
 lda NEED,y
 sta act
 bpl wpe
wpm: inx
wpn: stx lpl
 jsr plane
 bcs wlx
 ldy pk                     ; one table pointer per edge: from height and distance to the place on the screen
 lda NEED,y
 sta act
 lda hf
@hp ed
wpe: lsr act
 bcc wa7b
 lda hc
@hp eu
wa7b: lsr act
 bcc wa7c
 ldy nsec
 lda SC,y
@hp e3
wa7c: lsr act
 bcc wa7i
 ldy nsec
 lda SF,y
@hp e4
wa7i:
 lda lod                   ; low detail? walls that are seen directly are drawn in full detail all the same: that takes no longer
 beq wa7a
 lda #0
 sta solo
 lda virg
 beq wa7a
 lda pk
 beq wa7e
 cmp #12
 bne wa7f
wa7e: ldx wi
 lda WNS,x               ; (not sunny ones, which take long)
 and #4
 bne wa7f
 lda fch_
 cmp #$2e
 bne wa7f
 ldy wan                   ; nor those we face: their edges are as good as level
 lda SINM,y
 cmp #SQMIN
 bcc wa7f
 inc solo
 lda xe
 sec
 sbc xs
 clc
 adc cvr
 sta cvr
 ldx xe
 dex
 ldy xs
 iny
 sty rlo
 jsr lowcl
 lda #1
 jsr stepby
 jmp wa7a
wa7f: jsr range
wa7a: ldx xe
 lda lod
 beq wa7d
 lda solo
 bne wa7d
 dex
wa7d: stx xl
 lda nst                   ; the edges of the last wall were steep: back to the normal table
 beq uns2
uns1: dec nst
 ldx nst
 lda STL,x
 sta q0
 lda STH,x
 sta q0+1
 ldy #1
 lda #<ETD
 sta (q0),y
 iny
 lda #>ETD
 sta (q0),y
 txa
 bne uns1
uns2:
 ldx wi                     ; the character of this wall: another one if all of it is close
 lda WNS,x
 and #7
 tax
 cmp #3
 bcs wch1
 lda eol
 sbc #<NFAR-1
 sta t0
 lda eoh
 sbc #>NFAR
 bpl wch2
 cmp #$ff
 bne wch1
 ldy xs
 lda (lu),y
 adc t0
 bcc wch1
 ldy xl
 dey
 clc
 lda (lu),y
 adc t0
 bcc wch1
wch2: lda WNEAR,x
 bne wch3
wch1: lda WFAR,x
wch3: cmp wch
 beq wch5
 ldy page
 bne wch4
 jsr shd0
 jmp wch5
wch4: jsr shd1
wch5: lda #0
 sta open
 lda fch_
 cmp #$2e
 beq wa8
 jsr wfl
wa8: lda wch
 bmi wax
 ldy pk                    ; an empty piece above the eye level is only two lines
 cpy #3
 bcc slq0
 cpy #6
 bcs slq0
 cmp #$20
 bne wax
 lda e3+1
 cmp #>EXPD
 bcs wax
 tya
 adc #6
 sta pk
 tay
slq0: lda eoh                 ; lines: which of them are steep? none if the wall is far away or narrow
 bne slq6
 lda eol
 cmp #EOMIN
 bcc wax
slq6: lda xe
 sbc xs
 cmp #3
 bcc wax
 cmp #6                    ; coarse: only if it is worth the repair
 bcs slq8
 lda lod
 beq slq8
 lda solo
 beq wax
slq8:
 sty t4                    ; from here on they are:
 ldy wan
 ldx SINM,y
 cpx #SMIN
 bcc wax
 sec
 lda #<CT
 sbc LHL,x
 sta t1
 lda #>CT
 sbc LHUH,x
 sta t2
 clc
 adc #>EXPD-EXPU
 sta t3
 ldy t4
 bne slq7
 lda eu                    ; (most walls: two edges, both flat)
 cmp t1
 lda eu+1
 sbc t2
 bcs slq7
 lda ed
 cmp t1
 lda ed+1
 sbc t3
 bcc wax
slq7: lda SND,y
 sta act
 lsr act
 bcc slq1
 lda eu
 cmp t1
 lda eu+1
 sbc t2
 bcc slq1
 ldx #0
 jsr steep
slq1: lsr act
 bcc slq2
 lda ed
 cmp t1
 lda ed+1
 sbc t3
 bcc slq2
 ldx #2
 jsr steep
slq2: lsr act
 bcc slq3
 lda e3
 cmp t1
 lda e3+1
 sbc t2
 bcc slq3
 ldx #4
 jsr steep
slq3: lsr act
 bcc wax
 lda e4
 cmp t1
 lda e4+1
 sbc t3
 bcc wax
 ldx #6
 jsr steep
wax: lda pk
 ldx page
 beq wa9
 clc
 adc #13
wa9: tax
 lda LPL,x
 sta waj+1
 lda LPH,x
 sta waj+2
 ldx xs
 dex
waj: jmp $ffff
steep: lda eu+1,x              ; edge X/2 of eu, ed, e3, e4 is steep: another table for its line
 cmp #>EXPD
 ldy t2
 bcc stq1
 ldy t3
stq1: ror t5                    ; below the eye level?
 sty t6
 sec
 lda eu,x
 sbc t1
 sta t0
 lda eu+1,x
 sbc t6
 bcc stq9
 tay
 bne stq3
 lda t0
stq2: cmp SCT,y
 bcc stq4
 iny
 cpy #NSL-1
 bne stq2
 beq stq4
stq3: ldy #NSL-1
stq4: tya
 asl
 sta t0
 ldy wan                   ; does it rise or fall?
 lda SINS,y
 eor t5
 asl
 lda t0
 adc #0
 sta t0
 txa
 lsr
 sta t6
 lda pk
 asl
 asl
 adc t6
 tay
 lda SITL,y
 sta q0
 lda SITH,y
 ldy page
 beq stq5
 clc
 adc #>SET1-SET0
stq5: sta q0+1
 ldx nst
 sta STH,x
 lda q0
 sta STL,x
 inc nst
 ldx t0
 ldy #1
 lda TSL,x
 sta (q0),y
 iny
 lda TSH,x
 sta (q0),y
 lda lod
 beq stq9
 lda solo
 bne stq9
; low detail: only the even columns are drawn, and then copied. along a steep edge the odd ones get their own place, in a list for later
 lda TSL,x
 sta pq4+1
 lda TSH,x
 sta pq4+2
 ldy t6
 ldx #$20                  ; what is beyond the edge: ceiling
 tya
 lsr
 bcc pq5
 ldx fch_                  ; or floor
pq5: stx t5
 ldx pk                    ; and what is on this side: the wall, or the same if it is only a step
 lda STPO,x
 and PBIT,y
 beq pq6
 lda t5
 bne pq7
pq6: lda wch
pq7: ldx t5
 cpy #1
 beq pq8
 cpy #2
 bne pqs
pq8: sta pqd+1
 stx pqu+1
 bcs pqt
pqs: sta pqu+1
 stx pqd+1
pqt: tya
 asl
 tax
 lda eu,x
 sta pq1+1
 sta pq2+1
 lda eu+1,x
 sta pq1+2
 sta pq2+2
 ldx xs
pq0: txa
 tay
 lda (lu),y
 sta t0
 iny
 lda (lu),y
 tay
pq1: lda $ffff,y             ; the edge in the odd column
 sta t5
 ldy t0
pq2: lda $ffff,y             ; and in the even one
 cmp tops,x
 bcc pq9
 cmp bots,x
 bcs pq9
 ldy npr
 cpy #NPR
 bcs stq9
 and #$f8
 sta RQO,y
 sta RQN,y
 cmp t5
pqd: lda #0
 bcc pq3
pqu: lda #0
pq3: sta RQP,y
 sta RQC,y
 inc npr
 lda t5
 cmp tops,x
 bcc pqn                   ; out of sight there
 cmp bots,x
 bcs pqn
 and #$f8
 sta RQN,y
 stx t0
 ldx t5
pq4: lda $ffff,x
 sta RQC,y
 ldx t0
pqn: inx
 txa
 sta RQX,y
 bne pqa
pq9: inx
pqa: inx
 cpx xe
 bcc pq0
stq9: rts
wfl: ldx xs                 ; floor first
 dex
 lda page
 bne wf1
 jmp fp0i
wf1: jmp fp1i
; ----------------- after an opening: look through it later
ppq: lda open
 beq ppz
 ldx xs                    ; very narrow: not worth a look, just cover rows 9 and 10
 ldy lod
 txa
 clc
 adc NARROW,y
 cmp xe
 bcs ppn
 ldy qt
 cpy #40
 bcs ppu
 lda pk
 bne ppv
 lda virg
 bne ppw
ppv: lda #0
ppw: sta QW,y
 ldx nsec
 stx t0
 lda odd                   ; unusual if its floor is above the eye or its ceiling below
 sta QO,y
 lda ez
 cmp SF,x
 bcc pp1
 cmp SC,x
 bcc pp2
pp1: lda #1
 sta QO,y
pp2: txa
 sta QS,y
 lda xs
 sta QA,y
 lda xe
 sta QB,y
 inc qt
ppz: jmp wlc
ppu: jsr unseen
 jmp wlc
ppn: jsr unseen
 jsr ctlon
 lda #32
 ldy page
 bne ppo
ppm: sta P0+384,x
 sta P0+432,x
 inx
 cpx xe
 bne ppm
 jmp wlc
ppo: sta P1+384,x
 sta P1+432,x
 inx
 cpx xe
 bne ppo
 jmp wlc
; ================= the plane of wall wi, dl,dh away. its scale is const / distance * (cos + sin * x):
; the logarithm of the second part comes from a table (lu: by angle, then by column), that of the first is eoh,eol
plane: ldy wo
 cpy #4
 bne pl0
 jsr wdist                 ; diagonal
 lda ddh
 bpl pln
 sec                       ; seen from behind
 rts
pln: sta dh
 lda ddl
 asl
 rol dh
 asl
 rol dh
 sta dl
 ldx wi
pl0: lda ang
 clc
 adc WPH,x
 tay
 sty wan
 lda LUL,y
 sta lu
 lda LUH,y
 sta lu+1
 ldx #0                    ; normalize the distance
 lda dh
 beq pl7
 bmi pl6
pl5: inx
 asl dl
 rol
 bpl pl5
pl6: tay
 jmp pl9
pl7: ldx #8                 ; less than a unit
 lda dl
 ora #1
 bmi pl6
pl8: inx
 asl
 bpl pl8
 tay
pl9: lda LD-128,y
 clc
 adc EOL,x
 sta eol
 lda EOH,x
 adc #0
 sta eoh
 clc
 rts
@loops
