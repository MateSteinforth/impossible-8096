; ================= start
start: lda #142              ; upper case + graphics, no gaps between the rows
 jsr $ffd2
 sei
 cld
 ldx #$ff
 txs
 lda #$e0                  ; extra memory on; screen and i/o stay visible
 sta $fff0
 ldx #2
 lda #0
gs1: sta 0,x
 inx
 bne gs1
 ldx #0
 lda #32
gs2: sta $8000,x
 sta $8100,x
 sta $8200,x
 sta $8300,x
 sta $8400,x
 sta $8500,x
 sta $8600,x
 sta $8700,x
 inx
 bne gs2
 ldx #13                   ; a window of 48 characters. VICE takes its height from R6, for good
gs3: stx $e880
 lda CRT,x
 sta $e881
 dex
 bpl gs3
 jmp IMAGE                 ; the rest of the start is behind the program. it is gone later
gs: lda #0
 ldx #0
gs4: sta WORK,x               ; the start code and its data were where the variables are
 sta WORK+256,x
 sta WORK+512,x
 sta WORK+768,x
 sta WORK+1024,x
 sta WORK+1280,x
 sta WORK+1536,x
 sta WORK+1792,x
 sta WEND-256,x
 inx
 bne gs4
; ----------------- the gun, as code: 3 pictures, two places, two pages. one lda for each of its four characters
 lda #$e8
 sta bank
 sta $fff0
 lda #<GUNC
 sta p2
 lda #>GUNC
 sta p2+1
 lda #0
 sta t3
gg0: ldx t3
 lda p2
 sta GCL,x
 lda p2+1
 sta GCH,x
 lda #3
 sta t4
gg1: ldx t4
 lda #$a9
 jsr emit
 lda GCHR,x
 sta t5
 jsr emit
 ldx t3
 lda GVPL,x
 sta tp
 lda GVPH,x
 sta tp+1
 lda GVAL,x
 sta q0
 lda GVAH,x
 sta q0+1
 lda #9
 sta t6
gg2: ldy #0
gg3: lda (tp),y
 cmp t5
 bne gg4
 lda #$8d
 jsr emit
 tya
 clc
 adc q0
 php
 jsr emit
 plp
 lda q0+1
 adc #0
 jsr emit
gg4: iny
 cpy #26
 bne gg3
 lda tp
 clc
 adc #26
 sta tp
 bcc gg5
 inc tp+1
gg5: lda q0
 clc
 adc #48
 sta q0
 bcc gg6
 inc q0+1
gg6: dec t6
 bne gg2
 dec t4
 bpl gg1
 lda #$60
 jsr emit
 inc t3
 lda t3
 cmp #12
 bne gg0
; ----------------- clearing the view, as code: one sta for each character
 ldx #0
cg0: lda CGH,x
 beq cg1
 sta p2+1
 lda CGL,x
 sta p2
cg1: lda #$a9
 jsr emit
 lda CGC,x
 jsr emit
 lda CGSL,x
 sta tp
 lda CGSH,x
 sta tp+1
cg2: lda #$8d
 jsr emit
 lda tp
 jsr emit
 lda tp+1
 jsr emit
 inc tp
 bne cg3
 inc tp+1
cg3: lda tp
 cmp CGEL,x
 bne cg2
 lda tp+1
 cmp CGEH,x
 bne cg2
 lda CGR,x
 beq cg4
 jsr emit
cg4: inx
 cpx #5
 bne cg0
; ----------------- low detail, as code: clearing every other column (twice, one for each page), and copying it to the next one
 lda #<IMAGE
 sta p2
 lda #>IMAGE
 sta p2+1
 ldx #3
gh0: stx t3
 txa
 lsr
 php                       ; carry: page 0
 lda #$a2
 jsr emit
 lda #46
 jsr emit
 lda #<P0
 ldy #>P0
 plp
 bcs gh1
 lda #<P1
 ldy #>P1
gh1: sta tp
 sty tp+1
 lda #18
 sta t4
gh2: lda t3
 cmp #2
 bcs gh3
 lda #$bd
 jsr emad
 inc tp
 lda #$9d
 jsr emad
 dec tp
 jmp gh7
gh3: ldy #32
 lda t4
 cmp #18
 beq gh4
 cmp #8
 bne gh5
 ldy #46
gh4: lda #$a9
 jsr emit
 tya
 jsr emit
 lda t4
gh5: cmp #9
 beq gh7
 cmp #10
 beq gh7
 lda #$9d
 jsr emad
gh7: lda tp
 clc
 adc #48
 sta tp
 bcc gh8
 inc tp+1
gh8: dec t4
 bne gh2
 lda #$ca
 jsr emit
 jsr emit
 lda #$10
 jsr emit
 lda #$c8
 cpx #2
 bcs gh9
 lda #$90
gh9: jsr emit
 lda #$60
 jsr emit
 dex
 bpl gh0
 lda #$ff
 sta cmask
 lda #$e0
 sta bank
 sta $fff0
 jmp pset
emad: jsr emit
 lda tp
 jsr emit
 lda tp+1
emit: sty t0
 ldy #0
 sta (p2),y
 ldy t0
 inc p2
 bne em1
 inc p2+1
em1: rts
pset: lda #>SQ1L
 sta p1+1
 lda #>SQ2L
 sta p2+1
 lda #>SQ1H
 sta p3+1
 lda #>SQ2H
 sta p4+1
; ----------------- every vertex, turned by every angle of a quarter turn
vgen0: lda #0
 sta qa
vgen: ldx qa
 lda VTB,x
 sta bank
 sta $fff0
@vptr a b
 ldy #NV-1
vg1: lda VXT,y
 sta pxh
 lda VYT,y
 sta pyh
 sty vtx
 jsr rotp
 ldy vtx
 lda apl
 sta (ap),y
 lda aph
 sta (ap2),y
 lda afl
 sta (bp),y
 lda afh
 sta (bp2),y
 dey
 bpl vg1
 inc qa
 lda qa
 cmp #64
 bne vgen
 jsr ctlon
 lda #$ff                  ; PC of diagonal walls: always taken for visible at first
 sta PC+4
 lda #1                    ; page 0 is on the screen
 sta page
 lda #0                    ; user port: all lines are inputs
 sta $e843
 sei                       ; the interrupts do their real work from now on, and the title draws the letters
 lda #$20
 sta isnd
 lda #$a5
 sta ir0
 lda #tick
 sta ir0+1
 lda #$4a
 sta ir0+2
 cli
 dec boot
 jsr clear0
; ----------------- title: the arena slowly turning behind the logo
title: lda #0
 sta joym
 jsr newgame
 inc quiet                 ; no labels behind the logo
 ldx #0
 jsr mode
 lda #ARX
 sta pxh
 lda #ARY
 sta pyh
 lda #ARS
 sta psec
 ldx psec
 lda SF,x
 clc
 adc #42
 sta ez
 jsr clrbar
 ldy #TX_HELP1
 jsr say
 ldy #TX_HELP2
 jsr say
 ldy #TX_HELP3
 jsr say
ti2: jsr clock
 inc ang
 jsr render
 lda #CTL+8
 jsr ctlset
 lda dt
 sta ldt
 jsr logo
 ldy page
 jsr letters
 jsr ctlon
 ldy #TX_FOR
 jsr say
 lda tick
 and #32
 beq ti9
 ldy #TX_PRESS
 jsr say
ti9: jsr nofaces
 jsr show
 jsr rand
 lda keys
 and #64
 beq ti2
 jsr newgame
 lda #0
 sta quiet
 jsr bar
 ldy #SFX_DOOR
 jsr sfx
main: jsr clock
 lda dead
 beq ma1
 jsr dying
 jmp ma2
ma1: jsr move
 jsr hazard
 jsr use
ma2: jsr doors
 jsr weapon
 jsr think
 jsr render
 jsr drawgun
 jsr showmsg
 jsr faces
frame_: jsr show
 jsr status
 lda won
 bne victory
 lda dead
 beq main
 lda gunt
 bne main
 lda keys
 and #64
 beq main
 jmp title
; the picture is ready: the interrupt turns the page. the video chip looks at the address when a picture begins, so between
; the interrupt and that moment it can still be done here
show: lda flip
 bne show
 sei
 lda since
 cmp #2
 bcc sh1
 ldy st                    ; after the sync, up to line 386
 dey
 beq sh3
 dey
 bne sh0
 lda $e845
 cmp #LATEH
 bcc sh0
 bit $e84d                 ; or is the interrupt of line 10 waiting already?
 bvs sh0
sh3: ldx page
 jsr turn
 cli
 rts
sh0: lda latc               ; late, and not for the first time lately: less detail for a while
 beq sh2
 lda #16
 sta lodc
sh2: lda #12
 sta latc
sh1: lda #1
 sta flip
 cli
 rts
; the status bar for the title (X = 0: three lines of text) or the game (1)
mode: stx bmd               ; the interrupts look at it once per video frame
 rts
; show page X, draw on the other one
turn: txa
 eor #1
 sta page
 stx shp
 lda #0
 sta flip
 sta since
 ldy st                    ; before line 318 the interrupt there will do it
 dey
 beq tu9
 lda #12
 sta $e880
 lda PGH,x
 sta $e881
 lda #13
 sta $e880
 lda PGL,x
 sta $e881
 lda hfl,x
 sta $e846
 lda hfh,x
 sta $e847
tu9: rts
; ----------------- level done
victory: jsr nofaces
 sta hdn
 sta hdn+1
 lda #32
 ldx #0
vi0: sta $8000,x
 sta $8100,x
 sta $8200,x
 sta $8300,x
 sta $8400,x
 sta $8500,x
 sta $8600,x
 sta $8700,x
 inx
 bne vi0
 ldy #TX_WON1
 jsr say
 ldy #TX_WON2
 jsr say
 ldy #TX_WON3
 jsr say
 ldy #TX_WON4
 jsr say
 lda kills
 ldy #0
 jsr small
 lda #NMON
 ldy #6
 jsr small
 lda mins
 ldy #96
 jsr small
 lda secs
 ldy #99
 jsr small
vi5: jsr clock
 lda keys
 and #64
 bne vi5
vi6: jsr clock
 lda keys
 and #64
 beq vi6
vi7: jsr clock
 lda keys
 and #64
 bne vi7
 jmp title
small: ldx #48
sl1: cmp #10
 bcc sl2
 sbc #10
 inx
 bne sl1
sl2: ora #48
 sta P0+48*9+25,y
 sta P1+48*9+25,y
 txa
 sta P0+48*9+24,y
 sta P1+48*9+24,y
 rts
clock: sei                    ; every key touched since the last frame counts, however short
 lda klat
 sta keys
 lda know
 sta klat
 cli
 lda tick                ; frames since last time, at most 10
 sec
 sbc ltick
 tax
 clc
 adc ltick
 sta ltick
 cpx #11
 bcc ck1
 ldx #10
ck1: stx dt
 txa
 clc
 adc frac
 sta frac
 sec
 sbc #50                   ; ticks a second, on a 50 Hz machine
 bcc ck2
 sta frac
 inc secs
 lda secs
 cmp #60
 bne ck2
 lda #0
 sta secs
 inc mins
ck2: rts
dying: ldy #MS_DEAD
 jsr message
 ldx psec                ; sink to the floor
 lda SF,x
 clc
 adc #8
 cmp ez
 bcs dy1
 dec ez
 dec ez
 dec ez
dy1: rts
hazard: ldx psec
 lda SK,x
 cmp #3
 bne hz9
 lda SF,x
 clc
 adc #46
 cmp ez
 bcc hz9
 lda nuke
 sec
 sbc dt
 sta nuke
 bcs hz9
 lda #40
 sta nuke
 lda #3
 jsr hurt
hz9: rts
newgame: ldx #VARS-1
 lda #0
ng0: sta vars,x
 dex
 cpx #255
 bne ng0
 ldx #NS-1
ng1: lda #255
 sta SHEAD,x
 lda #0
 sta SCNT,x
 lda SC0,x
 sta SC,x
 dex
 bpl ng1
 ldx #NT-1
ng2: lda #0
 sta ttyp,x
 sta tst,x
 sta tvis,x
 sta txl,x
 sta tyl,x
 cpx #NT0
 bcs ng3
 lda T0X,x
 sta txh,x
 lda T0Y,x
 sta tyh,x
 ldy T0S,x
 jsr link
 lda T0T,x
 sta ttyp,x
 tay
 lda THP0,y
 sta thp,x
ng3: dex
 bpl ng2
 ldx #ND-1
 lda #0
ng4: sta dst,x
 dex
 bpl ng4
 sta ang
 sta pxl
 sta pyl
 lda #100
 sta health
 lda #20
 sta ammo
 lda #STX
 sta pxh
 lda #STY
 sta pyh
 lda #STS
 sta psec
 ldx psec
 lda SF,x
 clc
 adc #42
 sta ez
 lda tick
 sta ltick
 lda #20
 sta gunt
 rts
; ================= interrupts
; A video frame is 392 lines. The video chip draws three pictures in it, and R5 leaves four empty lines after each of them:
;   lines   0-147  the view, 18 rows
;   lines 148-307  the status bar: rows of four lines that show the upper half of their characters, and normal ones for the words.
;                  nothing is shown from line 176 on, the vertical sync is on line 288
;   lines 308-391  nothing. (its first row is far above the picture. VICE needs this part: it looks there for the place of the picture)
; The vertical sync interrupts (iv) and starts timer 1, which then runs by itself: each interrupt sets the time from the next one to the
; one after that. st says what has been: 1 the sync, 2 line 318, 3 line 10, 4 all before line 148, 5 line 148, 6 the last one.
; The head of the nearest monster has two characters to a cell. The upper ones are on the screen when the picture begins. Between the
; fourth and the fifth line of each of its rows, from behind the beam to before it comes back, iface writes the lower ones. The sync puts
; the upper ones back if the same picture is shown again.
 .align 256
irqram: pha
irj: jmp iv
i318: txa
 pha
 lda $e844
 lda #4
 sta $e880
 lda #9
 sta $e881
 lda #6
 sta $e880
 lda #34
 sta $e881
 ldx shp
 lda #12
 sta $e880
 lda PGH,x
 sta $e881
 lda #13
 sta $e880
 lda PGL,x
 sta $e881
 lda hfl,x
 sta $e846
 lda hfh,x
 sta $e847
 lda #<i10
 sta irj+1
 inc st
 pla
 tax
 pla
 rti
i10: txa
 pha
 lda $e844
 lda #4
 sta $e880
 lda #17
 sta $e881
 lda #6
 sta $e880
 lda #18
 sta $e881
 lda #12
 sta $e880
 lda #BARH
 sta $e881
 lda #13
 sta $e880
 lda #BARL
 sta $e881
 jmp hfirst
i148: txa                    ; now, in the first of the four lines of its first row: they cannot wait and must not come earlier
 pha
 lda $e844
 ldx bmx
 lda #9
 sta $e880
 lda #3
 sta $e881
 lda #4
 sta $e880
 lda BR4,x
 sta $e881
 lda #6
 sta $e880
 lda BR6,x
 sta $e881
 lda #7
 sta $e880
 lda BR7,x
 sta $e881
 lda #255                  ; nothing more until the sync
 sta $e847
 inc st
 lda #<irow
 sta irj+1
isnd: bit sound               ; (jsr, once the game has started)
 pla
 tax
 pla
 rti
irow: lda $e844
 lda #9
 sta $e880
 lda #7
 sta $e881
 inc st
 lda #<iv
 sta irj+1
 pla
 rti
iface: txa
 pha
 lda #CTL
 sta $fff0
ifj: jsr SWC
 jmp hnext
iv: txa
 pha
 tya
 pha
 lda $e812
 lda #<T318
 sta $e844
 lda #>T318
 sta $e845
 lda #<T10
 sta $e846
 lda #>T10
 sta $e847
 lda bmd
 sta bmx
 lda #1
 sta st
 lda #<i318
 sta irj+1
 lda #7                    ; no sync but the one in the status bar: the chip counts one row further in the empty lines
 sta $e880
 lda #127
 sta $e881
 lda #6
 sta $e880
 lda #1
 sta $e881
 lda #12
 sta $e880
 lda #NONH
 sta $e881
 lda #13
 sta $e880
 lda #NONL
 sta $e881
 inc tick
 inc since
 lda flip
 beq irk
 lda since                 ; at most 25 pictures a second
 cmp #2
 bcc irk
 ldx page
 lda flip
 lsr
 bne ir1                   ; 2: the main program is already drawing the next one
 txa
 eor #1
 sta page
 bpl ir1a
ir1: txa
 eor #1
 tax
ir1a: stx shp
 lda #0
 sta flip
 sta since
 beq ir0
irk: ldx shp                 ; the same picture again
 lda hdn,x
 beq ir0
 lda #CTL
 sta $fff0
 lda hep,x
 clc
 adc #<RSC
 sta irr+1
irr: jsr RSC
 lda ctl
 sta $fff0
ir0: jmp boots               ; (lda tick, lsr once the game has started)
 bcs ir3
 lda #0                    ; keys: every other time
 sta kt
@keys
 lda $e84f                 ; joysticks at the user port: a line counts once it has been seen high, so nothing else there can hang a key
 tax
 ora joyr
 sta joyr
 txa
 eor #$ff
 and joyr
 beq ir2
 jsr joy
ir2: lda kt
 ora inj
 sta know
 ora klat
 sta klat
ir3: pla
 tay
 pla
 tax
 pla
 rti
; which interrupt comes after this one, and when the one after that
hfirst: ldx shp
 lda hep,x
 sta ifj+1
 lda hdn,x
 sta hcnt
 jmp hn1
hnext: lda ctl
 sta $fff0
 lda $e844
 lda ifj+1
 clc
 adc #33
 sta ifj+1
 dec hcnt
hn1: ldx hcnt
 beq hn3
 dex
 beq hn2
 lda #<406                 ; the next row
 sta $e846
 lda #>406
 bne hn2a
hn2: ldx shp                 ; from the last one to line 148
 lda hll,x
 sta $e846
 lda hlh,x
hn2a: sta $e847
 lda #<iface
 ldx #3
 bne hn4
hn3: ldx bmx
 lda BTL,x
 sta $e846
 lda BTH,x
 sta $e847
 lda #<i148
 ldx #4
hn4: sta irj+1
 stx st
 pla
 tax
 pla
 rti
; joystick lines A are pulled low. there are two common wirings, told apart by what only one of them can do:
; 0: one stick, left right up down - fire ; 1, 2: two sticks, up down left right each, fire = up and down at once.
; of the two sticks the one whose fire button was used first (1 left, 2 right) walks and turns, the other one sidesteps
joy: tax
 lda joym
 bne jy2
 txa
 and #$d0
 beq jy0
 lda #2
 bne jy1
jy0: txa
 and #3
 cmp #3
 bne jy4
 lda #1
jy1: sta joym
jy2: txa
 and #15
 tay
 txa
 lsr
 lsr
 lsr
 lsr
 tax
 lda joym
 lsr
 bcc jy3
 lda JMAIN,y
 ora JSIDE,x
 bcs jy5
jy3: lda JSIDE,y
 ora JMAIN,x
jy5: ora kt
 sta kt
 rts
jy4: txa
 and #15
 tay
 lda JSI,y
 ora kt
 sta kt
 txa
 and #32
 asl
 ora kt
 sta kt
 rts
; ================= walking
move: ldx #4                 ; where we stood
mv0: lda pxl,x
 sta oldp,x
 dex
 bpl mv0
 lda keys
 and #4
 beq mv1
 lda ang
 sec
 sbc dt
 sta ang
mv1: lda keys
 and #8
 beq mv2
 lda ang
 clc
 adc dt
 sta ang
mv2: lda keys
 and #1
 beq mv3
 lda ang
 jsr thrust
mv3: lda keys
 and #2
 beq mv4
 lda ang
 clc
 adc #128
 jsr thrust
mv4: lda keys
 and #16
 beq mv5
 lda ang
 sec
 sbc #64
 jsr thrust
mv5: lda keys
 and #32
 beq mv6
 lda ang
 clc
 adc #64
 jsr thrust
mv6: lda psec
 sta csec
 ldx #3                    ; standing still: nothing to check
mv6a: lda pxl,x
 cmp oldp,x
 bne mv6b
 dex
 bpl mv6a
 bmi mv6c
mv6b: lda #96
 sta crad
 jsr collide
 jsr inside
mv6c:
 lda csec
 sta psec
 tax                       ; eye height follows the floor
 lda SF,x
 clc
 adc #42
 sec
 sbc ez
 beq mv9
 bcs mv7
 eor #$ff
 adc #1
 cmp #9
 bcc mv8a
 lda #9
mv8a: sta t0
 lda ez
 sec
 sbc t0
 sta ez
 rts
mv7: cmp #6
 bcc mv8
 lda #6
mv8: clc
 adc ez
 sta ez
mv9: rts
; move the player along angle A by dt steps
thrust: tay
 lda dt                    ; 25/128 unit a tick
 asl
 adc dt
 asl
 asl
 asl
 adc dt
 sta t3
 sty t4
 lda SINM,y
 ldy t3
 jsr umul
 asl mlo
 rol
 sta t5
 lda #0
 rol
 sta t6
 ldy t4
 lda SINS,y
 bmi th1
 lda pyl
 clc
 adc t5
 sta pyl
 lda pyh
 adc t6
 sta pyh
 jmp th2
th1: lda pyl
 sec
 sbc t5
 sta pyl
 lda pyh
 sbc t6
 sta pyh
th2: lda t4
 clc
 adc #64
 sta t4
 tay
 lda SINM,y
 ldy t3
 jsr umul
 asl mlo
 rol
 sta t5
 lda #0
 rol
 sta t6
 ldy t4
 lda SINS,y
 bmi th3
 lda pxl
 clc
 adc t5
 sta pxl
 lda pxh
 adc t6
 sta pxh
 rts
th3: lda pxl
 sec
 sbc t5
 sta pxl
 lda pxh
 sbc t6
 sta pxh
 rts
; distance of the point p from wall wi, inside is positive: ddl,ddh in 1/64 unit
wdist: ldx wi
 ldy WK,x
 cpy #4
 beq wdg
 lda QL,y                  ; parallel to an axis: one subtraction
 sta ddl
 lda QC,y
 sec
 sbc WX,x
 cmp #$80
 ror
 ror ddl
 cmp #$80
 ror
 ror ddl
 sta ddh
 rts
wdg: ldy WV0,x
 lda #0
 sta oxl
 sta oyl
 lda VXT,y
 sta oxh
 lda VYT,y
 sta oyh
 jsr delta                 ; wall point - p
 ldx wi
 lda dxl
 sta dl
 lda dxh
 sta dh
 lda #0
 sta ddl
 sta ddh
 lda WNX,x
 beq wd1
 jsr mul168
 lda tl
 sta ddl
 lda th
 sta ddh
 ldx wi
 lda WNS,x
 eor sdx
 bmi wd1
 lda #0                    ; same signs: the wall lies along the normal, so p is behind it
 sec
 sbc ddl
 sta ddl
 lda #0
 sbc ddh
 sta ddh
wd1: ldx wi
 lda WNY,x
 beq wd3
 ldy dyl
 sty dl
 ldy dyh
 sty dh
 jsr mul168
 ldx wi
 lda WNS,x
 asl
 eor sdy
 bmi wd2
 lda ddl
 sec
 sbc tl
 sta ddl
 lda ddh
 sbc th
 sta ddh
 rts
wd2: lda ddl
 clc
 adc tl
 sta ddl
 lda ddh
 adc th
 sta ddh
wd3: rts
; can one walk through wall wi? carry set = no
blocked: ldx wi
 ldy WN,x
 cpy #255
 beq bk1
 ldx csec
 lda SF,y
 sec
 sbc SF,x
 bcc bk2
 cmp #21                   ; steps up to 2.5 units
 bcs bk1
bk2: lda SC,y              ; head room, also against the higher floor of the two
 sec
 sbc SF,x
 bcc bk1
 cmp #48
 bcc bk1
 lda SC,y
 sec
 sbc SF,y
 cmp #48
 bcc bk1
 clc
 rts
bk1: sec
 rts
; keep the point p inside csec, radius crad (1/64 unit); follow it through openings
; walls further away than two units are skipped after one comparison
collide: lda #4
 sta cnt
 lda #0
 sta QC+4                  ; diagonal walls always get the long calculation
 sta touch
co0: jsr where
 lda #0
 sta close
 ldy csec
 lda SW1,y
 sta wend
 lda SW0,y
 tax
co1: ldy WK,x
 lda QC,y
 sec
 sbc WX,x
 cmp #2
 bcc co1a
 bpl co2
co1a: cpy #4
 bne co1b
 jsr dnear
 bcs co2
co1b: stx wi
 inc close
 jsr blocked
 bcc co2x
 jsr wdist
 lda ddh
 bmi co3
 bne co2x
 lda ddl
 cmp crad
 bcs co2x
co3: inc touch             ; not where it should be
 jsr within
 bcs co2x
 inc chit
 lda crad               ; push out along the normal
 sec
 sbc ddl
 sta dl
 lda #0
 sbc ddh
 sta dh
 beq co4
 lda #255
 sta dl
co4: jsr push
 jsr where
co2x: ldx wi
co2: inx
 cpx wend
 bne co1
 lda close
 beq co9
 ldy csec
 lda SW0,y
 tax
co5: ldy WK,x
 lda QC,y
 sec
 sbc WX,x
 cpy #4
 beq co5b
 cmp #0
 bpl co6
 bmi co5a
co5b: jsr dnear
 bcs co6
co5a: stx wi
 jsr blocked
 bcs co6x
 jsr wdist
 lda ddh
 bpl co6x
 ldx wi                    ; crossed over into the next sector
 lda WN,x
 sta csec
 dec cnt
 bne co0
 inc touch
 rts
co6x: ldx wi
co6: inx
 cpx wend
 bne co5
co9: rts
; diagonal wall X: carry set if p is more than two units away from the rectangle around it
dnear: ldy WX,x
 lda pxh
 cmp DX0,y
 bcc dn1
 cmp DX1,y
 bcs dn2
 lda pyh
 cmp DY0,y
 bcc dn1
 cmp DY1,y
 rts
dn1: sec
dn2: rts
; the point p for the quick comparison: whole units, and their complement for walls facing back
where: lda pxh
 sta QC
 eor #$ff
 sta QC+1
 lda pyh
 sta QC+2
 eor #$ff
 sta QC+3
 lda pxl
 sta QL
 eor #$ff
 sta QL+1
 lda pyl
 sta QL+2
 eor #$ff
 sta QL+3
 rts
; after wdist: carry set if p is beyond the ends of wall wi
within: ldx wi
 lda WK,x
 cmp #4
 beq wig
 ldy WV0,x                 ; parallel to an axis: whole units are enough, WLN is the length + 1
 lsr
 beq wi1
 bcs wi3
 lda pxl                   ; faces +y
 clc
 adc #128
 lda pxh
 adc #0
 sec
 sbc VXT,y
 cmp WLN,x
 rts
wi3: lda #128                ; faces -y  (carry is set)
 sbc pxl
 lda VXT,y
 sbc pxh
 cmp WLN,x
 rts
wi1: bcs wi2
 lda #128                  ; faces +x
 sec
 sbc pyl
 lda VYT,y
 sbc pyh
 cmp WLN,x
 rts
wi2: lda pyl                 ; faces -x
 clc
 adc #128
 lda pyh
 adc #0
 sec
 sbc VYT,y
 cmp WLN,x
 rts
wig: lda dyl
 sta dl
 lda dyh
 sta dh
 lda WNX,x
 jsr mul168
 ldx wi
 lda WNS,x
 eor sdy
 jsr wsgn
 lda tl
 sta t2
 lda th
 sta t3
 ldx wi
 lda dxl
 sta dl
 lda dxh
 sta dh
 lda WNY,x
 jsr mul168
 ldx wi
 lda WNS,x
 asl
 eor sdx
 jsr wsgn
 lda t2
 sec
 sbc tl
 tay
 lda t3
 sbc th
 sta t3
 tya                       ; walls reach half a unit further, or corners leak
 clc
 adc #32
 tay
 lda t3
 adc #0
 bmi wi9
 sta t3
 tya
 cmp WLL,x
 lda t3
 sbc WLH,x
 bcs wi9
 rts
wi9: sec
 rts
wsgn: bpl wi8
 lda #0
 sec
 sbc tl
 sta tl
 lda #0
 sbc th
 sta th
wi8: rts
; last safety net: whatever ended up outside its sector goes back to where it came from
inside: lda touch            ; nothing near: nothing to check
 beq co9
 jsr where
 ldy csec
 lda SW1,y
 sta wend
 lda SW0,y
 tax
in1: ldy WK,x
 lda QC,y
 sec
 sbc WX,x
 cpy #4
 beq in2b
 cmp #0
 bpl in3
 bmi in2
in2b: jsr dnear
 bcs in3
in2: stx wi
 jsr wdist
 ldx wi
 lda ddh
 bpl in3
 cmp #$ff
 bne in4
 lda ddl
 cmp #$f2
 bcc in4
in3: inx
 cpx wend
 bne in1
 rts
in4: ldx #3
in5: lda oldp,x
 sta pxl,x
 dex
 bpl in5
 lda oldp+4
 sta csec
 inc chit
 rts
push: ldx wi
 lda WK,x
 cmp #4
 beq pug
 tay                       ; parallel to an axis
 lda #0
 sta t1
 lda dl
 asl
 rol t1
 asl
 rol t1
 sta t0
 cpy #1
 beq pu5x
 bcc pu4x
 cpy #3
 beq pu7
 bne pu6y
pu4x: lda pxl
 clc
 adc t0
 sta pxl
 lda pxh
 adc t1
 sta pxh
 rts
pu5x: lda pxl
 sec
 sbc t0
 sta pxl
 lda pxh
 sbc t1
 sta pxh
 rts
pug: lda WNX,x
 ldy dl
 jsr umul
 jsr pshift
 ldx wi
 lda WNS,x
 bmi pu5
 lda pxl
 clc
 adc t0
 sta pxl
 lda pxh
 adc t1
 sta pxh
 jmp pu6
pu5: lda pxl
 sec
 sbc t0
 sta pxl
 lda pxh
 sbc t1
 sta pxh
pu6: lda WNY,x
 ldy dl
 jsr umul
 jsr pshift
 ldx wi
 lda WNS,x
 asl
 bmi pu7
pu6y: lda pyl
 clc
 adc t0
 sta pyl
 lda pyh
 adc t1
 sta pyh
 rts
pu7: lda pyl
 sec
 sbc t0
 sta pyl
 lda pyh
 sbc t1
 sta pyh
 rts
pshift: sta t0              ; * 4, plus a hair so that rounding never leaves us inside
 lda #0
 sta t1
 asl mlo
 rol t0
 rol t1
 asl mlo
 rol t0
 rol t1
 rts
