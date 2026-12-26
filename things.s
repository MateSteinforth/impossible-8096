; ================= sprites
; called when a sector is about to be drawn: remember its window, so that its things can be clipped to it later
snap: ldx sec
 lda SCNT,x
 beq sn9
 ldy nsn
 cpy #NSNAP
 bcs sn9
 txa
 sta SNS,y
 lda wx1
 sta SNA,y
 lda wx2
 sta SNB,y
 lda SNTL,y
 sta sT
 lda SNTH,y
 sta sT+1
 lda SNBL,y
 sta sB
 lda SNBH,y
 sta sB+1
 inc nsn
 ldy wx1
sn1: lda tops,y
 sta (sT),y
 lda bots,y
 sta (sB),y
 iny
 cpy wx2
 bne sn1
sn9: rts
; after the walls: from the last sector drawn to the first, things from far to near
sprites: lda #255
 sta tgt
sp0: ldy nsn
 beq sn9
 dey
 sty nsn
 lda SNS,y
 sta sec
 lda SNA,y
 sta wx1
 lda SNB,y
 sta wx2
 lda SNTL,y
 sta sT
 lda SNTH,y
 sta sT+1
 lda SNBL,y
 sta sB
 lda SNBH,y
 sta sB+1
 lda #0
 sta nlist
 ldx #NT-1
sp1: lda ttyp,x
 beq sp2
 lda tsec,x
 cmp sec
 bne sp2
 lda txh,x                 ; rough distance is enough for the order
 sec
 sbc pxh
 bcs sp3
 eor #$ff
 adc #1
sp3: sta t0
 lda tyh,x
 sec
 sbc pyh
 bcs sp4
 eor #$ff
 adc #1
sp4: lsr
 lsr t0
 clc
 adc t0
 ldy nlist
 cpy #10
 bcs sp2
 adc #1
 sta LKEY,y
 txa
 sta LIDX,y
 inc nlist
sp2: dex
 bpl sp1
sp5: ldy nlist
 beq sp0
 lda #0
 ldx #255
 dey
sp6: cmp LKEY,y
 bcs sp7
 lda LKEY,y
 pha
 tya
 tax
 pla
sp7: dey
 bpl sp6
 cpx #255
 beq sp0
 lda #0
 sta LKEY,x
 lda LIDX,x
 sta thing
 jsr drawthing
 jmp sp5
dt9: rts
drawthing: ldx thing
 jsr todelta
 jsr xform
 lda fh
 bmi dt9
 bne dt1
 lda fl
 cmp #96
 bcc dt9
dt1: ldy #0
 sty dbl
 lda rl
 sta er
 lda rh
 sta er+1
 lda fl
 sta er+2
 lda fh
 sta er+3
 lda rh                    ; |r| > f ? then work with half of it
 bpl dt2
 lda #0
 sec
 sbc rl
 sta rl
 lda #0
 sbc rh
 sta rh
dt2: lda fl
 cmp rl
 lda fh
 sbc rh
 bcs dt3
 lsr rh
 ror rl
 lda fl
 cmp rl
 lda fh
 sbc rh
 bcc dt9
 inc dbl
 lda er+1
 cmp #$80
 ror er+1
 ror er
dt3: ldx #0
 jsr proj
 lda col
 ldy dbl
 beq dt4
 sec
 sbc #40
 asl
 clc
 adc #40
dt4: clc
 adc #110
 sta scx
 lda scl
 sta yl+4
 lda sch
 sta yh+4
 lda #0
 sta dsl
 sta dsh
 sta dsm
 sta ss
; what does it look like now?
 ldx thing
 ldy ttyp,x
 lda TFRM,y
 cpy #4
 bcs dt5
 ldy tst,x
 cpy #2
 bcs dt6
 lda tst,x                 ; standing or walking
 beq dt7
 lda tick
 and #16
 beq dt7
 ldy ttyp,x
 lda TFRM,y
 clc
 adc #1
 bne dt5
dt7: ldy ttyp,x
 lda TFRM,y
 jmp dt5
dt6: lda STFR,y
 cpy #3                    ; the soldier's fourth picture is his muzzle flash
 bne dt6a
 ldy ttyp,x
 cpy #2
 bne dt8
 lda #4
 bne dt8
dt6a:
 cpy #2                    ; muzzle flash of the soldier
 bne dt8
 ldy ttyp,x
 cpy #2
 bne dt8
 ldy ttm,x
 cpy #8
 bcs dt8
 lda #3
dt8: ldy ttyp,x
 clc
 adc TFRM,y
dt5: tay
 lda FRML,y
 sta frb
 lda FRMH,y
 sta frb+1
 ldy ttyp,x
 lda TWK,y
 sta twk
 lda THT,y
 sta tht
 ldy tsec,x
 lda SF,y
 ldy ttyp,x
 cpy #9
 bcc dta
 lda tz,x
dta: sta tzz
 ldx #1
 jsr edge
 lda tzz
 clc
 adc tht
 bcc dtb
 lda #255
dtb: ldx #0
 jsr edge
 lda yl
 asl
 lda yh
 adc #0
 sta top
 lda yl+1
 asl
 lda yh+1
 adc #0
 sta bot
 sec
 sbc top
 beq dtx
 bcc dtx
 sta nrow
 lda twk
 sta hm
 ldy yl+4
 lda yh+4
 jsr hmul
 asl t1
 rol t2
 lda t2
 bne dtc
 lda #1
dtc: cmp #134
 bcc dtd
 lda #133
dtd: sta wid
 lsr
 sta t0
 lda scx
 sec
 sbc t0
 bcc dtx
 cmp #190
 bcs dtx
 sta lx
 clc
 adc wid
 bcc dte
 lda #255
dte: sta rx
 lda wx1
 clc
 adc #110
 cmp lx
 bcs dtf
 lda lx
dtf: sta xs
 lda wx2
 clc
 adc #110
 cmp rx
 bcc dtg
 lda rx
dtg: sta xe
 lda xs
 cmp xe
 bcc dth
dtx: rts
dth: sec                   ; texture column at xs
 sbc lx
 sta t4
 ldx wid
 lda USL,x
 sta usl
 lda USH,x
 sta ush
 ldy usl
 lda t4
 jsr umul
 sta uh
 lda mlo
 sta ul
 ldy ush
 lda t4
 jsr umul
 lda mlo
 clc
 adc uh
 sta uh
 lda ush
 lsr
 sta t5
 lda usl
 ror
 clc
 adc ul
 sta ul
 lda t5
 adc uh
 sta uh
; which texture row belongs to which screen row
 lda top
 cmp #128
 bcs dti
 lda #128
dti: sta r0
 sec
 sbc top
 sta t4
 lda bot
 cmp #150
 bcc dtj
 lda #150
dtj: sta r1
 lda r0
 cmp r1
 bcs dtx
 ldx nrow
 lda VSL,x
 sta vsl
 ldy t4
 jsr umul
 sta t1
 lda mlo
 sta t0
 lda VSH,x
 sta vsh
 ldy t4
 jsr umul
 lda mlo
 clc
 adc t1
 sta t1
 lda vsh
 lsr
 sta t5
 lda vsl
 ror
 clc
 adc t0
 sta t0
 lda t5
 adc t1
 sta t1
 ldx r0
dtk: lda t1
 cmp #14
 bcc dtl
 lda #13
dtl: sta vm-128,x
 lda t0
 clc
 adc vsl
 sta t0
 lda t1
 adc vsh
 sta t1
 inx
 cpx r1
 bne dtk
; columns
 ldy thing
 lda #0
 sta seen
 lda xe
 sec
 sbc #110
 sta xe
 lda xs
 sec
 sbc #110
 tax
dc0: txa
 tay
 lda (sT),y
 cmp r0
 bcs dc1
 lda r0
dc1: sta t0
 lda (sB),y
 cmp r1
 bcc dc2
 lda r1
dc2: sta t1
 lda t0
 cmp t1
 bcs dc8
 ldy uh
 cpy #20
 bcs dc8
 lda M14L,y
 clc
 adc frb
 sta tp
 lda M14H,y
 adc frb+1
 sta tp+1
 cpx #37
 bcc dc3
 cpx #44
 bcs dc3
 inc seen
dc3: ldy t0
 lda SPO-128,y
 sta dcj+1
 ldy t1
 lda SPO-128,y
 tay
 sta dcr+1
 lda #$60
 sta SPC,y
 lda seen
 ora #$80                  ; seen at all
 sta seen
dcj: jsr SPC
 lda #$a4
dcr: sta SPC
dc8: lda ul
 clc
 adc usl
 sta ul
 lda uh
 adc ush
 sta uh
 inx
 cpx xe
 bne dc0
 lda seen
 beq dcz
 ldy thing
 lda frame
 sta tvis,y
 lda seen                  ; and close to the middle?
 and #$7f
 beq dcz
 ldx ttyp,y
 lda SHOT,x
 beq dcz
 lda tst,y
 cmp #4
 bcs dcz
 sty tgt
dcz: rts
todelta: lda txl,x
 sta oxl
 lda txh,x
 sta oxh
 lda tyl,x
 sta oyl
 lda tyh,x
 sta oyh
 jmp delta
; ================= random byte
rand: lda seed
 asl
 bcc rd1
 eor #$1d
rd1: eor tick
 clc
 adc #$35
 sta seed
 rts
; ================= everything that lives
think: lda dt
 clc
 adc pdt
 sta mdt
 lda dt
 sta pdt
 ldx #NT-1
tk0: stx thing
 lda ttyp,x
 beq tk1
 cmp #4
 bcs tk2
 txa                       ; monsters: every other frame
 eor frame
 and #1
 bne tk1
 jsr monster
 jmp tk1
tk2: cmp #8
 bcs tk3
 jsr item
 jmp tk1
tk3: bne tk4
 lda thp,x                 ; barrel
 bne tk1
 jsr explode
 jmp tk1
tk4: cmp #9
 bne tk5
 jsr fireball
 jmp tk1
tk5: lda ttm,x             ; explosion
 sec
 sbc dt
 sta ttm,x
 bcs tk1
 jsr remove
tk1: ldx thing
 dex
 bpl tk0
 lda #0
 sta alert
 rts
remove: lda #0
 sta ttyp,x
 ldy tsec,x
 lda SCNT,y
 sec
 sbc #1
 sta SCNT,y
 rts
near: jsr todelta          ; carry clear if thing x is within A (1/64 units) of the player in x and y
 lda dxh
 ora dyh
 bne nr1
 lda dxl
 cmp crad
 bcs nr1
 lda dyl
 cmp crad
nr1: rts
nr2: sec
 rts
item: lda tsec,x
 cmp psec
 bne it9
 lda #160
 sta crad
 jsr near
 lda dxh
 ora dyh
 bne it9
 lda dxl
 cmp crad
 bcs it9
 lda dyl
 cmp crad
 bcs it9
 ldx thing
 lda ttyp,x
 cmp #4
 bne it1
 lda health
 cmp #100
 bcs it9
 adc #25
 cmp #100
 bcc it0
 lda #100
it0: sta health
 ldy #MS_MED
 bne it8
it1: cmp #5
 bne it2
 lda ammo
 clc
 adc #10
 cmp #99
 bcc it3
 lda #99
it3: sta ammo
 ldy #MS_AMM
 bne it8
it2: cmp #6
 bne it4
 lda #1
 sta key
 ldy #MS_KEY
 bne it8
it4: lda #100
 sta armor
 ldy #MS_ARM
it8: jsr message
 ldx thing
 jsr remove
 ldy #SFX_ITEM
 jsr sfx
 lda #1
 sta hud
it9: rts
; swap the walker p with the player
borrow: ldx #4
bo1: lda pxl,x
 sta psave,x
 dex
 bpl bo1
 ldx thing
 lda txl,x
 sta pxl
 lda txh,x
 sta pxh
 lda tyl,x
 sta pyl
 lda tyh,x
 sta pyh
 lda tsec,x
 sta csec
 sta oldp+4
 lda #0
 sta chit
 ldx #3
bo2: lda pxl,x
 sta oldp,x
 dex
 bpl bo2
 ldx thing
 rts
giveback: ldx thing
 lda pxl
 sta txl,x
 lda pxh
 sta txh,x
 lda pyl
 sta tyl,x
 lda pyh
 sta tyh,x
 ldy tsec,x
 lda SCNT,y
 sec
 sbc #1
 sta SCNT,y
 ldy csec
 tya
 sta tsec,x
 lda SCNT,y
 clc
 adc #1
 sta SCNT,y
 ldx #4
gb1: lda psave,x
 sta pxl,x
 dex
 bpl gb1
 ldx thing
 rts
monster: lda tst,x
 cmp #5
 beq it9
 tay
 beq mo0
 lda ttm,x                 ; timer
 sec
 sbc mdt
 bcs mot
 lda #0
mot: sta ttm,x
 cpy #1
 beq mo1
 cmp #0
 bne it9
 cpy #2
 beq attack
 cpy #3
 bne mo3
 lda #1                    ; pain is over
 sta tst,x
 jsr rand
 and #31
 sta ttm,x
 rts
mo3: lda #5
 sta tst,x
 rts
mo0: lda dead
 bne mo9
 lda tvis,x                ; asleep until it sees the player or hears a shot nearby
 cmp frame
 beq mo0a
 lda alert
 beq mo9
 jsr todelta
 ldx thing
 lda dxh
 clc
 adc dyh
 cmp #9
 bcs mo9
mo0a: lda #1
 sta tst,x
 jsr rand
 and #31
 clc
 adc #16
 sta ttm,x
 ldy #SFX_GROWL
 jmp sfx
mo9: rts
mo1: lda dead
 bne mo9
 jsr todelta
 ldx thing
 lda dxh
 ora dyh
 bne mo1a
 lda dxl
 cmp #200
 bcs mo1a
 lda dyl
 cmp #200
 bcs mo1a
 lda ttm,x                 ; close enough to bite
 bne mo9
 lda #28
 sta ttm,x
 lda #2
 sta tst,x
 rts
mo1a: lda ttm,x
 bne mo1b
 jsr rand
 sta t0
 and #31
 clc
 adc #24
 sta ttm,x
 lda tvis,x
 cmp frame
 bne mo1b
 lda t0
 cmp #150
 bcs mo1b
 lda #2                    ; take aim
 sta tst,x
 lda #26
 sta ttm,x
 rts
mo1b: lda mdt                ; walk: straight or diagonal, whichever is closer to the direction
 asl
 asl
 asl
 asl
 sta t4
 lda #0
 rol
 sta t5
 lda sdx
 sta t0
 lda sdy
 sta t1
 lda dxh                   ; t2 = |dx| , t3 = |dy| in 1/4 units
 sta t2
 lda dxl
 asl
 rol t2
 asl
 rol t2
 lda dyh
 sta t3
 lda dyl
 asl
 rol t3
 asl
 rol t3
 jsr borrow
 lda t2
 asl
 cmp t3
 bcc mw2
 bit t0
 bmi mw1
 lda pxl
 sec
 sbc t4
 sta pxl
 lda pxh
 sbc t5
 sta pxh
 jmp mw2
mw1: lda pxl
 clc
 adc t4
 sta pxl
 lda pxh
 adc t5
 sta pxh
mw2: lda t3
 asl
 cmp t2
 bcc mw4
 bit t1
 bmi mw3
 lda pyl
 sec
 sbc t4
 sta pyl
 lda pyh
 sbc t5
 sta pyh
 jmp mw4
mw3: lda pyl
 clc
 adc t4
 sta pyl
 lda pyh
 adc t5
 sta pyh
mw4: lda #100
 sta crad
 jsr collide
 jsr inside
 jmp giveback
attack: lda #1
 sta tst,x
 jsr rand
 and #63
 clc
 adc #30
 sta ttm,x
 jsr todelta
 ldx thing
 lda dxh
 ora dyh
 bne at1
 jsr rand                  ; claws and rifle butts
 and #7
 clc
 adc #6
 jmp hurt
at1: lda ttyp,x
 cmp #2
 bne at3
 ldy #SFX_SHOT2
 jsr sfx
 ldx thing
 lda tvis,x
 cmp frame
 bne at2
 jsr rand
 cmp #150
 bcs at2
 and #7
 clc
 adc #3
 jmp hurt
at2: rts
; a ball of fire: direction scaled so that the longer side is 64..127
at3: lda sdx
 sta t0
 lda sdy
 sta t1
at4: lda dxh
 ora dyh
 beq at5
 lsr dxh
 ror dxl
 lsr dyh
 ror dyl
 jmp at4
at5: lda dxl
 ora dyl
 bpl at6
 lsr dxl
 lsr dyl
at6: ldy #NT-1             ; free slot
at7: lda ttyp,y
 beq at8
 dey
 bpl at7
 rts
at8: lda txl,x
 sta txl,y
 lda txh,x
 sta txh,y
 lda tyl,x
 sta tyl,y
 lda tyh,x
 sta tyh,y
 lda t0
 eor #$80
 ora dxl
 sta tvx,y
 lda t1
 eor #$80
 ora dyl
 sta tvy,y
 lda #9
 sta ttyp,y
 lda tsec,x
 sta tsec,y
 tax
 inc SCNT,x
 lda SF,x
 clc
 adc #24
 sta tz,y
 ldy #SFX_FIRE
 jmp sfx
fireball: jsr borrow
 lda tvx,x
 pha
 and #$7f
 ldy dt
 jsr umul
 tay
 pla
 bmi fb1
 lda pxl
 clc
 adc mlo
 sta pxl
 tya
 adc pxh
 sta pxh
 jmp fb2
fb1: sty t5
 lda pxl
 sec
 sbc mlo
 sta pxl
 lda pxh
 sbc t5
 sta pxh
fb2: ldx thing
 lda tvy,x
 pha
 and #$7f
 ldy dt
 jsr umul
 tay
 pla
 bmi fb3
 lda pyl
 clc
 adc mlo
 sta pyl
 tya
 adc pyh
 sta pyh
 jmp fb4
fb3: sty t5
 lda pyl
 sec
 sbc mlo
 sta pyl
 lda pyh
 sbc t5
 sta pyh
fb4: lda #0
 sta crad
 jsr collide
 jsr inside
 jsr giveback
 lda chit
 bne fb8
 jsr todelta
 ldx thing
 lda dxh
 ora dyh
 bne fb9
 lda dxl
 cmp #130
 bcs fb9
 lda dyl
 cmp #130
 bcs fb9
 jsr rand
 and #7
 clc
 adc #8
 jsr hurt
fb8: ldx thing
 lda #10
 sta ttyp,x
 lda #10
 sta ttm,x
 ldy #SFX_BOOM
 jmp sfx
fb9: rts
; barrel x blows up
explode: lda #10
 sta ttyp,x
 lda #18
 sta ttm,x
 ldy tsec,x
 lda SF,y
 sta tz,x
 ldy #SFX_BOOM
 jsr sfx
 jsr todelta
 lda dxh
 clc
 adc dyh
 cmp #2
 bcs ex1
 lda #35
 jsr hurt
ex1: ldx thing
 ldy #NT-1
ex2: lda ttyp,y
 tax
 lda SHOT,x
 beq ex5
 ldx thing
 lda txh,x
 sec
 sbc txh,y
 bcs ex3
 eor #$ff
 adc #1
ex3: cmp #10
 bcs ex5
 lda tyh,x
 sec
 sbc tyh,y
 bcs ex4
 eor #$ff
 adc #1
ex4: cmp #10
 bcs ex5
 lda #80
 sty t6
 jsr wound
 ldy t6
ex5: dey
 bpl ex2
 rts
; thing y loses A
wound: sta t0
 lda tst,y
 cmp #4
 bcs wo9
 lda thp,y
 sec
 sbc t0
 bcs wo1
 lda #0
wo1: sta thp,y
 beq wo2
 ldx ttyp,y
 cpx #4
 bcs wo9
 cpx #3                    ; the big one hardly notices
 bne wo3
 jsr rand
 cmp #60
 bcs wo4
wo3: lda #3
 sta tst,y
 lda #14
 sta ttm,y
wo4: ldy #SFX_PAIN
 jmp sfx
wo2: ldx ttyp,y
 cpx #4
 bcs wo9
 lda #4
 sta tst,y
 lda #14
 sta ttm,y
 inc kills
 ldy #SFX_DIE
 jmp sfx
wo9: rts
; the player loses A
hurt: ldx dead
 bne wo9
 sta t0
 lda armor
 beq hu2
 lda t0
 lsr
 sta t0
 lda armor
 sec
 sbc t0
 bcs hu1
 lda #0
hu1: sta armor
hu2: lda #1
 sta hud
 lda #20
 sta ouch
 lda health
 sec
 sbc t0
 sta health
 beq hu3
 bcs hu4
hu3: lda #0
 sta health
 lda #1
 sta dead
 lda #90
 sta gunt
 ldy #SFX_DEAD
 jmp sfx
hu4: ldy #SFX_OUCH
 jmp sfx
; ================= shotgun
weapon: lda gunt
 sec
 sbc dt
 bcs we1
 lda #0
we1: sta gunt
 bne we9
 lda dead
 bne we9
 lda keys
 and #64
 beq we9
 lda ammo
 beq we9
 dec ammo
 lda #1
 sta hud
 sta alert
 lda #42
 sta gunt
 ldy #SFX_SHOT
 jsr sfx
 ldx tgt
 cpx #255
 beq we9
 jsr todelta
 lda dxh
 cmp dyh
 bcs we2
 lda dyh
we2: cmp #16
 bcc we3
 lda #15
we3: tax
 lda DMG,x
 ldy tgt
 jmp wound
we9: rts
drawgun: lda dead
 bne we9
 lda #0
 ldx gunt
 beq dg1
 cpx #34
 lda #1
 bcs dg1
 cpx #24
 lda #0
 bcs dg1
 cpx #10
 bcc dg1
 lda #2
dg1: tax
 lda GUNL,x
 sta tp
 lda GUNH,x
 sta tp+1
 lda #0                    ; sway while walking
 sta t0
 lda keys
 and #51
 beq dg2
 lda tick
 and #16
 beq dg2
 lda #1
 sta t0
dg2: ldx #0
dg3: lda GROWL,x
 clc
 adc t0
 sta q0
 lda GROWH,x
 adc #0
 sta q0+1
 ldy #25
dg4: lda (tp),y
 beq dg5
 sta (q0),y
dg5: dey
 bpl dg4
 lda tp
 clc
 adc #26
 sta tp
 bcc dg6
 inc tp+1
dg6: inx
 cpx #9
 bne dg3
 rts
; ================= doors
use: lda keys
 and #128
 beq us0
 lda usek
 bne us9
 lda #1
 sta usek
 lda fwall
 cmp #255
 beq us9
 sta wi
 cmp #SWITCH
 bne us1
 jsr wdist
 lda ddh
 cmp #2
 bcs us9
 lda #1
 sta won
 ldy #SFX_ITEM
 jmp sfx
us0: sta usek
us9: rts
us1: tax
 ldy WN,x
 cpy #255
 beq us9
 lda SK,y
 cmp #1
 beq us2
 cmp #2
 beq us2
 cmp #5
 bne us9
us2: sty t6
 jsr wdist
 lda ddh
 cmp #2
 bcs us9
 ldy t6
 lda SK,y
 cmp #2
 bne us3
 lda key
 bne us3
 ldy #MS_LOCK
 jsr message
 ldy #SFX_NO
 jmp sfx
us3: ldx #ND-1
us4: lda DSEC,x
 cmp t6
 beq us5
 dex
 bpl us4
 rts
us5: lda #1
 sta dst,x
 ldy #SFX_DOOR
 jmp sfx
doors: ldx #ND-1
do0: lda dst,x
 beq do9
 ldy DSEC,x
 cmp #2
 beq do2
 bcs do3
 lda dt                    ; opening
 asl
 adc SC,y
 cmp DTOP,x
 bcc do1
 lda #150
 sta dtm,x
 inc dst,x
 lda DTOP,x
do1: sta SC,y
 jmp do9
do2: lda dtm,x
 sec
 sbc dt
 sta dtm,x
 bcs do9
 lda #1
 sta dtm,x
 cpy psec                  ; not on somebody's head
 beq do9
 lda SCNT,y
 bne do9
 inc dst,x
 stx t0
 ldy #SFX_DOOR
 jsr sfx
 ldx t0
 jmp do9
do3: cpy psec
 beq do4
 lda SCNT,y
 bne do4
 lda SC,y
 sec
 sbc dt
 sbc dt
 bcc do5
 cmp SF,y
 bcs do1
do5: lda #0
 sta dst,x
 lda SF,y
 bne do1
do4: lda #1
 sta dst,x
do9: dex
 bpl do0
 rts
; ================= status bar
message: lda MSGL,y
 sta msg
 lda MSGH,y
 sta msg+1
 lda #90
 sta msgt
 rts
showmsg: lda msgt
 beq sm9
 sec
 sbc dt
 bcs sm1
 lda #0
sm1: sta msgt
 ldy #0
sm2: lda (msg),y
 beq sm9
 sta BUF+2,y
 iny
 bne sm2
sm9: rts
; number A at column x: three big digits
number: stx t4
 ldy #0
nu1: cmp #100
 bcc nu2
 sbc #100
 iny
 bne nu1
nu2: sta t5
 sty t6
 tya
 bne nu3
 lda #12
nu3: jsr digit
 ldy #0
 lda t5
nu4: cmp #10
 bcc nu5
 sbc #10
 iny
 bne nu4
nu5: sta t5
 tya
 bne nu6
 ldx t6
 bne nu6
 lda #12
nu6: jsr digit
 lda t5
digit: sta t3
 asl
 asl
 asl
 clc
 adc t3
 tax
 ldy t4
 lda DIGS,x
 sta $8000+1760,y
 lda DIGS+1,x
 sta $8000+1761,y
 lda DIGS+2,x
 sta $8000+1762,y
 lda DIGS+3,x
 sta $8000+1840,y
 lda DIGS+4,x
 sta $8000+1841,y
 lda DIGS+5,x
 sta $8000+1842,y
 lda DIGS+6,x
 sta $8000+1920,y
 lda DIGS+7,x
 sta $8000+1921,y
 lda DIGS+8,x
 sta $8000+1922,y
 iny
 iny
 iny
 sty t4
 rts
status: lda ouch
 beq st1
 sec
 sbc dt
 bcs st0
 lda #0
st0: sta ouch
 bne st1
 lda #1
 sta hud
st1: lda hud
 beq st9
 lda #0
 sta hud
 lda ammo
 ldx #6
 jsr number
 lda health
 ldx #25
 jsr number
 lda #10
 jsr digit
 lda armor
 ldx #56
 jsr number
 lda #10
 jsr digit
 ldx #0                    ; face
 lda health
 cmp #60
 bcs st2
 inx
 cmp #25
 bcs st2
 inx
st2: ldy dead
 beq st3
 ldx #3
 bne st4
st3: ldy ouch
 bne st4
 ldy gunt
 beq st4
 ldx #4
st4: lda FACO,x
 tax
 ldy #0
st5: lda FACES,x
 sta $8000+1760+41,y
 lda FACES+8,x
 sta $8000+1840+41,y
 lda FACES+16,x
 sta $8000+1920+41,y
 inx
 iny
 cpy #8
 bne st5
 lda key
 beq st9
 ldx #4
st6: lda KEYT,x
 sta $8000+1840+73,x
 dex
 bpl st6
st9: rts
bar: ldx #239
ba1: lda #32
 sta $8000+1760,x
 dex
 cpx #255
 bne ba1
 ldx #4
ba2: lda BAR1,x
 sta $8000+1841,x
 dex
 bpl ba2
 ldx #5
ba3: lda BAR2,x
 sta $8000+1840+18,x
 dex
 bpl ba3
 ldx #4
ba4: lda BAR3,x
 sta $8000+1840+51,x
 dex
 bpl ba4
 lda #1
 sta hud
 rts
; ================= sound: one voice, the shift register of the VIA
sfx: lda #0
 sta sdur
 lda SFF,y
 sta sfr
 lda SFD,y
 sta sfd
 lda SFP,y
 sta sfp
 lda SFN,y
 sta sfn
 lda SFT,y
 sta sdur
 rts
sound: lda sdur
 beq so_9
 dec sdur
 bne so_1
 lda #0
 sta $e84a
 sta $e84b
 rts
so_1: lda #$10
 sta $e84b
 lda sfr
 clc
 adc sfd
 sta sfr
 ldx sfn
 beq so_2
 jsr rand
 and sfn
 clc
 adc sfr
so_2: sta $e848
 lda sfp
 sta $e84a
so_9: rts
