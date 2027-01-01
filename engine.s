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
gvf: ldx #0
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
 lda $e845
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
 lda lod
 beq rnf
 lda flip
 bne rnf
 txa
 bne rng
 jsr IMAGE                 ; every other column: code made at the start, like the other one
 jmp rnc
rng: jsr IMAGE+59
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
 lda #0
 sta qh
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
 jsr sector
 inc qh
 lda qh
 cmp qt
 bne rn2w
 jsr ctlon
 lda lod
 beq rl6
 lda page                  ; low detail: copy each column to its neighbour
 bne rl5
 jsr IMAGE+118
 jmp rl6
rl5: jsr IMAGE+233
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
; ----------------- one sector seen through columns wx1 .. wx2-1
sector: jsr snap
 lda vctl
 sta ctl
 sta $fff0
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
 sty seam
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
wsg: lda #9
 sta pk
 bne wa7
wa6: lda #0
 sta seam
wa7: lda #CTL                ; screen in
 sta ctl
 sta $fff0
 lda WPL,x                  ; in line with the wall before it?
 beq wpn
 dex
 cpx lpl
 bne wpm
 inx
 stx lpl
 lsr
 bcs wpr
 jsr plw                    ; yes, but it looks different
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
 bcc wa7a
 ldy nsec
 lda SF,y
@hp e4
wa7a: ldx xe
 lda lod
 beq wa7d
 dex
wa7d: stx xl
 lda #0
 sta wch
 sta open
 lda fch_
 cmp #$2e
 beq wa8
 jsr wfl
wa8: lda pk
 ldx page
 beq wa9
 clc
 adc #10
wa9: tax
 lda LPL,x
 sta waj+1
 lda LPH,x
 sta waj+2
 ldx xs
 dex
waj: jmp $ffff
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
 bcs ppz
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
ppn: lda #CTL
 sta ctl
 sta $fff0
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
 ldx wi                     ; characters of this wall from dark to bright
plw: lda WCL,x
 clc
 adc eol
 sta wcp
 lda WCH_,x
 adc eoh
 sta wcp+1
 clc
 rts
@loops
