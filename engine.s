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
; ================= rotate into the view: r = dy*cos - dx*sin , f = dx*cos + dy*sin
@xform
; ================= wall end into ep,x (x = 0 or 4), y = vertex
getv: lda VS,y
 cmp frame
 beq gv1
 lda frame
 sta VS,y
 sty vtx
 lda #0
 sta oxl
 sta oyl
 lda VXT,y
 sta oxh
 lda VYT,y
 sta oyh
 stx vsv
 jsr delta
 jsr xform
 ldx vsv
 ldy vtx
 lda rl
 sta VRL,y
 sta er,x
 lda rh
 sta VRH,y
 sta er+1,x
 lda fl
 sta VFL,y
 sta er+2,x
 lda fh
 sta VFH,y
 sta er+3,x
 rts
gv1: lda VRL,y
 sta er,x
 lda VRH,y
 sta er+1,x
 lda VFL,y
 sta er+2,x
 lda VFH,y
 sta er+3,x
 rts
; mid point of er+0.. and eq.. -> m
@mids
; ================= clip left end a against the left view edge (r+f = 0)
clipl: ldx #3
cl1: lda er+4,x
 sta eq,x
 dex
 bpl cl1
 lda #13
 sta cnt
cl2: ldx #0
 jsr midq
 lda mrl
 clc
 adc mfl
 lda mrh
 adc mfh
 bmi cl3
 ldx #3
cl4: lda mrl,x
 sta eq,x
 dex
 bpl cl4
 bmi cl5
cl3: ldx #3
cl6: lda mrl,x
 sta er,x
 dex
 bpl cl6
cl5: dec cnt
 bne cl2
 ldx #3
cl7: lda eq,x
 sta er,x
 dex
 bpl cl7
 rts
clipr: ldx #3
cr1: lda er,x
 sta eq,x
 dex
 bpl cr1
 lda #13
 sta cnt
cr2: ldx #4
 jsr midq
 lda mfl
 sec
 sbc mrl
 lda mfh
 sbc mrh
 bmi cr3
 ldx #3
cr4: lda mrl,x
 sta eq,x
 dex
 bpl cr4
 bmi cr5
cr3: ldx #3
cr6: lda mrl,x
 sta er+4,x
 dex
 bpl cr6
cr5: dec cnt
 bne cr2
 ldx #3
cr7: lda eq,x
 sta er+4,x
 dex
 bpl cr7
 rts
; ================= project end x: column in col,x and scale 34048*64/f in scl,x sch,x
proj: ldy #0
 lda er+1,x
 bpl pr1
 iny
 lda #0
 sec
 sbc er,x
 sta rl
 lda #0
 sbc er+1,x
 jmp pr2
pr1: lda er,x
 sta rl
 lda er+1,x
pr2: sta rh
 sty rs
 lda er+2,x
 sta fl
 lda er+3,x
 sta fh
 bmi pr3
 bne pr4
 lda fl
 cmp #64
 bcs pr4
pr3: lda #0
 sta fh
 lda #64
 sta fl
pr4: lda fl                 ; |r| <= f
 cmp rl
 lda fh
 sbc rh
 bcs pr5
 lda fl
 sta rl
 lda fh
 sta rh
pr5: ldy #9
 lda fh
 bmi pr7
pr6: dey
 asl rl
 rol rh
 asl fl
 rol
 bpl pr6
pr7: sty shn
 asl fl
 rol
 sta idx
 lda rl
 asl
 lda rh
 adc #0
 bcc pr8
 lda #255
pr8: ldy idx
 pha
 lda RCR,y
 tay
 pla
 jsr umul
 asl mlo
 rol
 bcc pr9
 lda #255
pr9: tay
 lda COLT,y
 ldy rs
 beq pra
 eor #$ff
 clc
 adc #1
pra: clc
 adc #40
 sta col,x
 ldy idx
 lda MLT,y
 sta scl,x
 lda MHT,y
 ldy shn
 beq prc
prb: lsr
 ror scl,x
 dey
 bne prb
prc: sta sch,x
 rts
projc: lda frame
 sta VP,y
 sty vtx
 jsr proj
 ldy vtx
 lda col,x
 sta VCOL,y
 lda scl,x
 sta VSCL,y
 lda sch,x
 sta VSCH,y
 rts
projl: lda VCOL,y
 sta col,x
 lda VSCL,y
 sta scl,x
 lda VSCH,y
 sta sch,x
 rts
; ================= hm * (A:Y) -> t2,t1,t0
hmul: sta t3
 lda hm
 jsr umul
 sta t1
 lda mlo
 sta t0
 ldy t3
 lda hm
 jsr umul
 sta t2
 lda mlo
 clc
 adc t1
 sta t1
 bcc hm1
 inc t2
hm1: rts
; ================= height difference eye - A -> hm, hs
hdiff: sta hm
 lda ez
 sec
 sbc hm
 ldy #0
 bcs hd1
 eor #$ff
 adc #1
 ldy #$80
hd1: sta hm
 sty hs
 rts
; ================= edge x (0..3) at height A: start value and slope for column xs, all from the scale and its slope
edge: stx ei
 jsr hdiff
 ldy yl+4
 lda yh+4
 jsr hmul
 lda t2
 cmp #28
 bcc ed1
 lda #28
 sta t2
 lda #0
 sta t1
 sta t0
ed1: lda t2
 asl t0
 rol t1
 rol
 asl t0
 rol t1
 rol
 sta t2
 ldx ei
 bit hs
 bmi ed2
 clc
 adc #139
 sta yh,x
 lda t1
 sta yl,x
 jmp ed3
ed2: lda #0
 sec
 sbc t1
 sta yl,x
 lda #139
 sbc t2
 sta yh,x
ed3: ldy dsl
 lda dsh
 jsr hmul
 lda t2
 bit dsm
 bmi ed5
 cmp #32                   ; whole numbers
 bcc ed4
 lda #31
ed4: asl t0
 rol t1
 rol
 asl t0
 rol t1
 rol
 sta t2
 jmp ed6
ed5: ldy #0                ; the slope came with 8 more fraction bits
 sty t0
 asl t1
 rol
 rol t0
 asl t1
 rol
 rol t0
 asl t1                    ; round
 adc #0
 sta t1
 lda t0
 adc #0
 sta t2
ed6: ldx ei
 lda hs
 eor ss
 bpl ed6a
 lda t1
 ora t2
 bne ed7
ed6a:
 lda t1
 sta sll,x
 lda t2
 sta slh,x
 ldy #$90                  ; steps that would wrap around stick to the end of the range instead
 lda #255
 bne ed8
ed7: lda #0
 sec
 sbc t1
 sta sll,x
 lda #0
 sbc t2
 sta slh,x
 ldy #$b0
 lda #0
ed8: dex
 bmi ed80
 beq ed81
 dex
 beq ed82
 sty stP3
 sta stP3+3
 rts
ed80: sty stP0
 sta stP0+3
 sty stS0
 sta stS0+3
 rts
ed81: sty stP1
 sta stP1+3
 sty stS1
 sta stS1+3
 rts
ed82: sty stP2
 sta stP2+3
 rts
; ================= scale at column xs -> yh+4,yl+4 ; its slope: dsh,dsl (dsm: with 8 fraction bits), sign ss ; sll+4 = 4 columns
sslope: ldy #0
 lda scl+4
 sec
 sbc scl
 sta dl
 lda sch+4
 sbc sch
 bcs ss1
 lda scl
 sec
 sbc scl+4
 sta dl
 lda sch
 sbc sch+4
 ldy #$80
ss1: sta dh
 sty ss
 ldy xd
 lda RDH,y
 sta rdh_
 lda RDL,y
 sta rdl_
 ldy dl
 jsr umul
 sta t0                    ; weight 2^8
 lda rdl_
 ldy dh
 jsr umul
 sta t1
 lda mlo
 clc
 adc t0
 sta t0
 bcc ss2
 inc t1
ss2: ldx #0
 stx t3
 stx t4
 lda rdh_
 ldy dl
 jsr umul
 tay
 lda mlo
 clc
 adc t0
 sta t0
 tya
 adc t1
 sta t1
 lda #0
 rol
 sta t2
 lda rdh_
 ldy dh
 jsr umul
 tay
 lda mlo
 clc
 adc t1
 sta t1
 tya
 adc t2
 sta t2                    ; t2 t1 . t0
 ldx xk
 beq ss4
 txa                       ; move on to column xs
 ldy t0
 jsr umul
 sta t3
 txa
 ldy t1
 jsr umul
 sta t4
 lda mlo
 clc
 adc t3
 sta t3
 bcc ss3
 inc t4
ss3: txa
 ldy t2
 jsr umul
 lda mlo
 clc
 adc t4
 sta t4
ss4: bit ss
 bmi ss6
 lda scl
 clc
 adc t3
 sta yl+4
 lda sch
 adc t4
 jmp ss7
ss6: lda scl
 sec
 sbc t3
 sta yl+4
 lda sch
 sbc t4
ss7: sta yh+4
 lda t2
 beq ss8
 sta dsh
 lda t1
 sta dsl
 lda #0
 sta dsm
 beq ss9
ss8: lda t1
 sta dsh
 lda t0
 sta dsl
 lda #$80
 sta dsm
ss9: asl t0
 rol t1
 rol t2
 asl t0
 rol t1
 rol t2
 lda t1
 ldy t2
 bit ss
 bpl ssa
 lda #0
 sec
 sbc t1
 tax
 lda #0
 sbc t2
 tay
 txa
ssa: sta sll+4
 sty slh+4
 rts
; ================= fill column x, rows y .. A-1 (rows count from 128) with fch
fill: sta fto
 cpy fto
 bcs fi1
 lda OFF-128,y
 sta fj+1
 ldy fto
 lda OFF-128,y
 tay
 lda #$60
 sta FC,y
 lda fch
fj: jsr FC
 lda #$8d+$10
 sta FC,y
fi1: rts
; put gch at row y, column x
put: lda ROWL-128,y
 sta pw+1
 lda ROWH-128,y
 sta pw+2
 lda gch
pw: sta $ffff,x
 rts
; ================= the view
render: lda #255
 sta fwall
 inc frame
 bne rnz
 ldx #127                  ; frame numbers start over: forget the caches
 lda #0
rny: sta VS,x
 sta VP,x
 dex
 bpl rny
 inc frame
rnz:
 lda ang                   ; multiplication tables for sine and cosine
 tay
 lda SINM,y
 sta s1
 sta s3
 eor #$ff
 sta s2
 sta s4
 lda SINS,y
 sta ssin
 tya
 clc
 adc #64
 tay
 lda SINM,y
 sta c1
 sta c3
 eor #$ff
 sta c2
 sta c4
 lda SINS,y
 sta scos
 ldx #79
rn1: lda #128
 sta tops,x
 lda GUNB,x
 sta bots,x
 dex
 bpl rn1
 ldx #79
 lda #$20
rn3:
@clear 0 11
 dex
 bpl rn3
 ldx #79
 lda #$2e
rn4:
@clear 11 22
 dex
 bpl rn4
 lda #0
 sta qh
 sta nsn
 sta nvis
 lda #1
 sta qt
 lda psec
 sta QS
 lda #0
 sta QA
 lda #80
 sta QB
rn2: ldy qh
 lda QS,y
 sta sec
 lda QA,y
 sta wx1
 lda QB,y
 sta wx2
 jsr sector
 inc qh
 lda qh
 cmp qt
 bne rn2
 jmp sprites
; ----------------- one sector seen through columns wx1 .. wx2-1
sector: ldx sec
 lda SFC,x
 sta fch_
 sec
 sbc #$2e
 sta ffl
 lda SCC,x
 sta cch
 lda SW0,x
 sta wi
 lda SW1,x
 sta wend
 jsr snap
wl0: ldx wi
 ldy WV0,x
 ldx #0
 jsr getv
 ldx wi
 ldy WV1,x
 ldx #4
 jsr getv
; right end left of the view, or left end right of it: gone
 lda er+4
 clc
 adc er+6
 lda er+5
 adc er+7
 bpl wl0a
 lda er+6                  ; behind us on the right is fine as long as the left end is not outside on the left
 sec
 sbc er+4
 lda er+7
 sbc er+5
 bpl wlx
 lda er
 clc
 adc er+2
 lda er+1
 adc er+3
 bmi wlx
 bpl wl1
wl0a:
 lda er
 clc
 adc er+2
 lda er+1
 adc er+3
 bpl wl1
 jsr clipl
 lda #1
 sta clp
 bne wl2
wl1: lda #0
 sta clp
wl2: lda er+2
 sec
 sbc er
 lda er+3
 sbc er+1
 bmi wlx
 lda er+6
 sec
 sbc er+4
 lda er+7
 sbc er+5
 bpl wl3
 jsr clipr
 lda #1
 sta cbf
 bne wl3x
wl3: lda #0
 sta cbf
wl3x:
 ldx wi
 ldy WV0,x
 ldx #0
 lda clp
 bne wl3a
 lda VP,y
 cmp frame
 beq wl3b
 jsr projc
 jmp wl3c
wl3a: jsr proj
 jmp wl3c
wl3b: jsr projl
wl3c:
 lda col
 cmp wx2
 bcs wlx

 ldx wi
 ldy WV1,x
 ldx #4
 lda cbf
 bne wl3d
 lda VP,y
 cmp frame
 beq wl3e
 jsr projc
 jmp wl3f
wl3d: jsr proj
 jmp wl3f
wl3e: jsr projl
wl3f: lda col+4
 cmp wx1
 beq wlx
 bcc wlx
 sec
 sbc col
 beq wlx
 bcc wlx
 sta xd
 lda col
 cmp wx1
 bcs wl4
 lda #1
 sta clp
 lda wx1
wl4: sta xs
 sec
 sbc col
 sta xk
 lda col+4
 cmp wx2
 bcc wl5
 lda wx2
wl5: sta xe
 jmp wall
wlx: inc wi
 lda wi
 cmp wend
 bne wl0
 rts
; ----------------- a visible piece of wall
wall: lda sec
 cmp psec
 bne wa1
 lda xs
 cmp #41
 bcs wa1
 lda xe
 cmp #41
 bcc wa1
 lda wi
 sta fwall
wa1: ldx wi
 ldy WN,x
 cpy #255
 beq wa2
 ldx sec
 lda SF,y
 cmp SF,x
 bne wa2
 lda SC,y
 cmp SC,x
 bne wa2
 lda ffl
 bne wa2
 sty nsec
 lda #1
 sta open
 jmp ppq
wa2: jsr sslope
 ldx sec
 lda SC,x
 ldx #0
 jsr edge
 ldx sec
 lda SF,x
 ldx #1
 jsr edge
 ldx wi
 lda WSH,x                 ; shade table for this wall
 sta shp
 lda WSHH,x
 sta shp+1
 lda WTX,x
 sta tex
 lda WN,x
 sta nsec
 cmp #255
 bne portal
 ldx xs
 jsr shade
 lda clp
 bne so1
 lda k
 lsr
 lsr
 lsr
 tay
 lda SEAM,y
 sta wch
so1: jmp so2
so0: txa
 and #3
 bne so2
 jsr shadeadd
so2: ldy tops,x
 lda bots,x
 sta bb
 cpy bb
 bcs sonx
 sty tt
 lda yh                    ; ceiling
 cmp tt
 bcc so5
 cmp bb
 bcs socl
 ldy yl
 lda FR,y
 ora k
 tay
 lda EDT,y
 sta gch
 ldy yh
 lda ROWL-128,y
 sta pw1+1
 lda ROWH-128,y
 sta pw1+2
 lda gch
pw1: sta $ffff,x
 ldy yh
 iny
 sty tt
so5: lda yh+1              ; floor
 cmp bb
 bcs so7
 cmp tt
 bcs so6
 lda ffl
 beq socl
 lda fch_
 sta fch
 ldy tt
 lda bb
 sta fto
 cpy fto
 bcs fx2
 lda OFF-128,y
 sta fj2+1
 ldy fto
 lda OFF-128,y
 tay
 lda #$60
 sta FC,y
 lda fch
fj2: jsr FC
 lda #$9d
 sta FC,y
fx2:
 jmp socl
so6: lda ffl
 beq so6a
 lda fch_
 sta fch
 ldy yh+1
 iny
 lda bb
 sta fto
 cpy fto
 bcs fx3
 lda OFF-128,y
 sta fj3+1
 ldy fto
 lda OFF-128,y
 tay
 lda #$60
 sta FC,y
 lda fch
fj3: jsr FC
 lda #$9d
 sta FC,y
fx3:
so6a: ldy yl+1
 lda FR,y
 ora k
 tay
 lda EDB,y
 sta gch
 ldy yh+1
 sty bb
 lda ROWL-128,y
 sta pw4+1
 lda ROWH-128,y
 sta pw4+2
 lda gch
pw4: sta $ffff,x
so7: lda wch
 sta fch
 ldy tt
 lda bb
 sta fto
 cpy fto
 bcs fx5
 lda OFF-128,y
 sta fj5+1
 ldy fto
 lda OFF-128,y
 tay
 lda #$60
 sta FC,y
 lda fch
fj5: jsr FC
 lda #$9d
 sta FC,y
fx5:
socl: lda #255
 sta tops,x
sonx: lda wchn
 sta wch
@step 0 S
@step 1 S
 inx
 cpx xe
 bne so0
 jmp wlx
shade: lda yh+4            ; k = texture and brightness, * 8
 cmp #64
 bcc sh1
 lda #63
sh1: tay
 lda (shp),y
 ora tex
 tay
 lda WCH,y
 sta wch
 sta wchn
 tya
 asl
 asl
 asl
 sta k
 rts
shadeadd: lda yl+4
 clc
 adc sll+4
 sta yl+4
 lda yh+4
 adc slh+4
 sta yh+4
 jmp shade
; ----------------- a wall with an opening into sector nsec
portal: ldx sec
 ldy nsec
 lda #0
 sta uf
 sta lf
 sta open
 lda SC,y
 cmp SC,x
 beq po2
 bcc po1
 lda #2
 sta uf
 bne po2
po1: inc uf
 ldx #2
 jsr edge
po2: ldx sec
 ldy nsec
 lda SF,y
 cmp SF,x
 beq po4
 bcs po3
 lda #2
 sta lf
 bne po4
po3: inc lf
 ldx #3
 jsr edge
po4: ldx xs
 jsr shade
 jmp pp2
pp0: txa
 and #3
 bne pp2
 jsr shadeadd
pp2: ldy tops,x
 lda bots,x
 sta bb
 cpy bb
 bcs ppnx
 sty tt
 lda yh                    ; ceiling
 cmp tt
 bcc pc9
 cmp bb
 bcc pc1
 lda #255
 sta tops,x
 jmp ppnx
ppfl: sta fch              ; whole rest of the column in one stuff
 ldy tt
 lda bb
 sta fto
 cpy fto
 bcs fx6
 lda OFF-128,y
 sta fj6+1
 ldy fto
 lda OFF-128,y
 tay
 lda #$60
 sta FC,y
 lda fch
fj6: jsr FC
 lda #$9d
 sta FC,y
fx6:
 lda #255
 sta tops,x
 jmp ppnx
pc1: ldy yh
 lda uf
 beq pc3
 cmp #2
 beq pc2
 ldy yl
 lda FR,y
 ora k
 tay
 lda EDT,y
 bne pc4
pc2: ldy yl
 lda FR,y
 tay
 lda LINE,y
pc4: sta gch
 ldy yh
 lda ROWL-128,y
 sta pw7+1
 lda ROWH-128,y
 sta pw7+2
 lda gch
pw7: sta $ffff,x
 ldy yh
 iny
pc3: sty tt
pc9: lda yh+1              ; floor
 cmp bb
 bcs pf9
 cmp tt
 bcs pf1
 lda fch_
 jmp ppfl
pf1: lda ffl
 beq pf5a
 lda fch_
 sta fch
 ldy yh+1
 lda lf
 beq pf2
 iny
pf2: lda bb
 sta fto
 cpy fto
 bcs fx8
 lda OFF-128,y
 sta fj8+1
 ldy fto
 lda OFF-128,y
 tay
 lda #$60
 sta FC,y
 lda fch
fj8: jsr FC
 lda #$9d
 sta FC,y
fx8:
pf5a: lda lf
 beq pf5
 cmp #2
 beq pf3
 ldy yl+1
 lda FR,y
 ora k
 tay
 lda EDB,y
 bne pf4
pf3: ldy yl+1
 lda FR,y
 tay
 lda LINE,y
pf4: sta gch
 ldy yh+1
 lda ROWL-128,y
 sta pw9+1
 lda ROWH-128,y
 sta pw9+2
 lda gch
pw9: sta $ffff,x
pf5: lda yh+1
 sta bb
pf9: lda wch
 sta fch
 lda uf                    ; upper wall
 cmp #1
 bne pu9
 lda yh+2
 cmp tt
 bcc pu9
 cmp bb
 bcc pu1
 lda wch
 jmp ppfl
pu1: ldy tt
 sta fto
 cpy fto
 bcs fx10
 lda OFF-128,y
 sta fj10+1
 ldy fto
 lda OFF-128,y
 tay
 lda #$60
 sta FC,y
 lda fch
fj10: jsr FC
 lda #$9d
 sta FC,y
fx10:
 ldy yl+2
 lda FR,y
 ora k
 tay
 lda EDB,y
 sta gch
 ldy yh+2
 lda ROWL-128,y
 sta pw11+1
 lda ROWH-128,y
 sta pw11+2
 lda gch
pw11: sta $ffff,x
 ldy yh+2
 iny
 sty tt
pu9: lda lf                ; lower wall
 cmp #1
 bne pl9
 lda yh+3
 cmp bb
 bcs pl9
 cmp tt
 bcs pl1
 lda wch
 jmp ppfl
pl1: tay
 iny
 lda bb
 sta fto
 cpy fto
 bcs fx12
 lda OFF-128,y
 sta fj12+1
 ldy fto
 lda OFF-128,y
 tay
 lda #$60
 sta FC,y
 lda fch
fj12: jsr FC
 lda #$9d
 sta FC,y
fx12:
 ldy yl+3
 lda FR,y
 ora k
 tay
 lda EDT,y
 sta gch
 ldy yh+3
 sty bb
 lda ROWL-128,y
 sta pw13+1
 lda ROWH-128,y
 sta pw13+2
 lda gch
pw13: sta $ffff,x
pl9: lda tt
 sta tops,x
 lda bb
 sta bots,x
 cmp tt
 beq ppnx
 bcc ppnx
 inc open
ppnx:
@step 0 P
@step 1 P
 lda uf
 cmp #1
 bne pps
@step 2 P
pps: lda lf
 cmp #1
 bne ppt
@step 3 P
ppt:
 inx
 cpx xe
 bne pp0
 lda open                  ; look through it later
 beq ppz
ppq:
 ldy qt
 cpy #40
 bcs ppz
 lda nsec
 sta QS,y
 lda xs
 sta QA,y
 lda xe
 sta QB,y
 inc qt
ppz: jmp wlx
