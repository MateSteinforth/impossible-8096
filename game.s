; ================= start
start: lda #142                ; upper case + graphics, no gaps between the rows
 jsr $ffd2
 sei
 ldx #$ff
 txs
 lda #<irq
 sta $90
 lda #>irq
 sta $91
 ldx #2
 lda #0
gs1: cpx #$90
 beq gs2
 cpx #$91
 beq gs2
 sta 0,x
gs2: inx
 bne gs1
 sta inj
 lda #>SQ1L
 sta p1+1
 sta c1+1
 sta s1+1
 lda #>SQ2L
 sta p2+1
 sta c2+1
 sta s2+1
 lda #>SQ1H
 sta p3+1
 sta c3+1
 sta s3+1
 lda #>SQ2H
 sta p4+1
 sta c4+1
 sta s4+1
 cli
; ----------------- title: the arena slowly turning behind the logo
title: jsr newgame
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
 lda #32
 ldx #0
ti0: sta $8600,x
 sta $8700,x
 inx
 bne ti0
 ldx #TX4-TX3-1
ti1: lda TX3,x
 sta $8000+1840+6,x
 dex
 bpl ti1
 ldx #TX5-TX4-1
ti1b: lda TX4,x
 sta $8000+1920+6,x
 dex
 bpl ti1b
ti2: jsr clock
 inc ang
 jsr render
 lda #<LOGO
 sta tp
 lda #>LOGO
 sta tp+1
 ldx #0
ti3: lda ROWL+1,x
 sta q0
 lda ROWH+1,x
 sta q0+1
 ldy #79
ti4: lda (tp),y
 cmp #32
 beq ti5
 sta (q0),y
ti5: dey
 bpl ti4
 lda tp
 clc
 adc #80
 sta tp
 bcc ti6
 inc tp+1
ti6: inx
 cpx #11
 bne ti3
 ldx #TX2-TX1-1
ti7: lda TX1,x
 sta BUF+80*14+26,x
 dex
 bpl ti7
 lda tick
 and #32
 beq ti9
 ldx #TX3-TX2-1
ti8: lda TX2,x
 sta BUF+80*17+28,x
 dex
 bpl ti8
ti9: jsr blit
 jsr rand
 lda keys
 and #64
 beq ti2
 jsr newgame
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
frame_: jsr blit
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
; ----------------- level done
victory: lda #32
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
 ldx #TX6-TX5-1
vi1: lda TX5,x
 sta $8000+80*6+30,x
 dex
 bpl vi1
 ldx #TX7-TX6-1
vi2: lda TX6,x
 sta $8000+80*10+30,x
 dex
 bpl vi2
 ldx #TX8-TX7-1
vi3: lda TX7,x
 sta $8000+80*12+30,x
 dex
 bpl vi3
 ldx #TX3-TX2-1
vi4: lda TX2,x
 sta $8000+80*18+28,x
 dex
 bpl vi4
 lda kills
 ldy #38
 jsr small
 lda #NMON
 ldy #44
 jsr small
 lda mins
 ldy #38+160
 jsr small
 lda secs
 ldy #41+160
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
 sta $8000+80*10+1,y
 txa
 sta $8000+80*10,y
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
ng1: lda #0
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
 lda T0S,x
 sta tsec,x
 tay
 lda SCNT,y
 clc
 adc #1
 sta SCNT,y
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
blit: ldx #219
bl1:
@blit
 dex
 cpx #255
 bne bl1
 rts
; ================= frame interrupt: clock and keyboard matrix
irq: lda $e812
 cld
 inc tick
 ldx #KN-1
 lda #0
 sta kt
ir1: lda KROW,x
 sta $e810
 lda $e812
 and KBIT,x
 bne ir2
 lda KACT,x
 ora kt
 sta kt
ir2: dex
 bpl ir1
 lda kt
 ora inj
 sta know
 ora klat
 sta klat
 jsr sound
 pla
 tay
 pla
 tax
 pla
 rti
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
 lda #96
 sta crad
 jsr collide
 jsr inside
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
 ldy WV0,x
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
 lda WNX,x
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
wd1: lda dyl
 sta dl
 lda dyh
 sta dh
 lda WNY,x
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
 rts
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
collide: lda #4
 sta cnt
co0: ldx csec
 lda SW0,x
 sta wi
 lda SW1,x
 sta wend
co1: jsr blocked
 bcc co2
 jsr wdist
 lda ddh
 bmi co3
 bne co2
 lda ddl
 cmp crad
 bcs co2
co3: jsr within
 bcs co2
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
co2: inc wi
 lda wi
 cmp wend
 bne co1
 ldx csec
 lda SW0,x
 sta wi
co5: jsr blocked
 bcs co6
 jsr wdist
 lda ddh
 bpl co6
 ldx wi                    ; crossed over into the next sector
 lda WN,x
 sta csec
 dec cnt
 bne co0
 rts
co6: inc wi
 lda wi
 cmp wend
 bne co5
 rts
; after wdist: carry set if p is beyond the ends of wall wi
within: ldx wi
 lda dyl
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
inside: ldx csec
 lda SW0,x
 sta wi
 lda SW1,x
 sta wend
in1: jsr wdist
 lda ddh
 bpl in3
 cmp #$ff
 bne in4
 lda ddl
 cmp #$f2
 bcc in4
in3: inc wi
 lda wi
 cmp wend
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
 lda WNX,x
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
 lda pyl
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
