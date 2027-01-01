; ================= sprites
; called before the walls of a sector are drawn: what is visible of its things, with the open part of their columns
snap: ldx sec
 lda SHEAD,x
 bmi sn9
 tay
 lda wx1                   ; the window, moved like scx
 clc
 adc #110
 sta sx1
 lda wx2
 adc #110
 sta sx2
 tya
 ldy ne
 sty grp
sn1: tax
 stx thing
 jsr prep
 ldx thing
 lda TNEXT,x
 bpl sn1
sn9: rts
; one thing: place and size on the screen, sorted into the list of its sector from near to far
prep: ldy #0
 lda txl,x                 ; way from the player, in 1/256 units
 sec
 sbc pxl
 sta dxl
 lda txh,x
 sbc pxh
 bcs pa1
 eor #$ff
 sta dxh
 lda dxl
 eor #$ff
 sta dxl
 lda dxh
 ldy #$80
pa1: sta dxh
 sty sdx
 ldy #0
 lda tyl,x
 sec
 sbc pyl
 sta dyl
 lda tyh,x
 sbc pyh
 bcs pa2
 eor #$ff
 sta dyh
 lda dyl
 eor #$ff
 sta dyl
 lda dyh
 ldy #$80
pa2: sta dyh
 sty sdy
 lda sdx                   ; behind us for sure?
 eor scos
 bpl pa3
 tya
 eor ssin
 bmi sn9
pa3: lda dyh
 ora dxh                   ; both shifted by the same amount to 7 bits
 beq sn9                   ; closer than a unit
 tay
 ldx NSX,y
 lda PJ,x
 sta pj+1
 inx
 stx nn
pj: jmp PV
@pv
pvx: ldx dx8                ; which way is it, and how far? the logarithms of both parts give the angle to the nearer axis
 ldy dy8
 lda LGT,x
 sec
 sbc LGT,y
 bcs pt1
 eor #$ff                  ; further along y
 adc #1
 ldx dy8
 tay
 lda #1
 bit sdy
 bpl pt0
 lda #3
pt0: sta t1
 lda sdx
 eor sdy
 bpl pt3
 bmi pt2
pt1: tay
 lda #0
 bit sdx
 bpl pt1a
 lda #2
pt1a: sta t1
 lda sdx
 eor sdy
 bmi pt3
pt2: lda ATN,y              ; minus the direction of view: 1024 steps in a circle
 clc
 adc anl
 sta t0
 lda t1
 adc anh
 jmp pt4
pt3: lda anl
 sec
 sbc ATN,y
 sta t0
 lda t1
 adc #$ff
 clc
 adc anh
pt4: and #3
 beq pt5
 cmp #3
 bne prx
 lda LM-64,x                ; left. logarithm of 1 / distance
 sec
 sbc SQS,y
 sta tfl
 lda #0
 sec
 sbc t0
 beq prx
 cmp #NANG
 bcs prx
 tay
 lda #134                  ; 24 + 110
 sec
 sbc TANC,y
 jmp pt6
prx: rts
pt5: lda LM-64,x            ; right
 sec
 sbc SQS,y
 sta tfl
 ldy t0
 cpy #NANG
 bcs prx
 lda TANC,y
 clc
 adc #134
pt6: sta scx
 ldx nn                    ; along the direction of view it is not as far
 lda tfl
 clc
 adc LCS,y
 adc EOL,x
 sta tfl
 lda EOH,x
 adc #0
 sta tfh
 beq pt7
 cmp #2
 bcs prx
 ldy tfl
 cpy #233                  ; closer than 1.5 units
 bcs prx
pt7: clc
 adc #>EXPR-EXPU
 sta tfx
 ldx thing
 ldy ttyp,x
 lda THT,y
 sta tht
 lda TWK,y                 ; width
 tay
 lda LHL,y
 clc
 adc tfl
 sta q0
 lda LHUH,y
 adc tfx
 sta q0+1
 ldy #0
 lda (q0),y
 bne dtc
 lda #1
dtc: sta wid
 jsr window
 bcs prx0
 ldx thing                 ; top and bottom
 ldy tsec,x
 lda SF,y
 ldy ttyp,x
 cpy #9
 bcc dta
 lda tz,x
dta: sta tzz
@trow 1
 cmp #129
 bcc prx0
 sta bot
 lda tzz
 clc
 adc tht
 bcc dtb
 lda #255
dtb:
@trow 2
 cmp #146
 bcs prx0
 sta top
 lda bot
 sec
 sbc top
 beq prx0
 bcs pr2
prx0: rts
pr2: sta nrow
 cmp #9                    ; living monsters up to 8 rows have pictures in their true size
 bcs pr4
 ldx thing
 ldy ttyp,x
 cpy #4
 bcs pr4
 ldy tst,x
 cpy #4
 bcs pr4
 tax
 ldy SMW,x
 beq pr4
 sty wid
 cpx #7                    ; but not for 7
 bne pr3
 dec nrow
 inc top
 lda top
 cmp #146
 bcs prx0
pr3: jsr window
 bcs prx0
pr4: ldy ne
 cpy #NENT
 bcs prx0
 lda nrow
 sta ENR,y
 lda top
 sta ETOP,y
 lda bot
 sta EBOT,y
 lda wid
 sta EWID,y
 lda lx
 sta ELX,y
 lda thing
 sta ETH,y
 lda xs
 sec
 sbc #110
 sta EXS,y
 tax
 lda xe
 sec
 sbc #110
 sta EXE,y
 sta xe
 lda tfh
 lsr
 lda tfl
 ror
 sta EKEY,y
 sta t0
 lda #255                  ; 255: all of it is visible. always so in the sector we are in
 sta ECL,y
 lda sec
 cmp psec
 beq pcz
 lda top                   ; first and last row as in tops and bots
 bmi pc1
 lda #128
pc1: asl
 asl
 asl
 adc #8
 sta r0
 lda bot
 cmp #146
 bcc pc2
 lda #146
pc2: asl
 asl
 asl
 clc
 adc #8
 sta r1
pcu: txa
 and cmask
 tax
 lda r0
 cmp tops,x
 bcc pcc
 lda bots,x                ; the edges of all openings on the way are straight lines: if both ends are free, so is the rest
 cmp r1
 bcc pcc
 ldx xe
 dex
 txa
 and cmask
 tax
 lda r0
 cmp tops,x
 bcc pcc
 lda bots,x
 cmp r1
 bcs pcz
pcc: ldx EXS,y              ; something is in front: keep the open part of its columns
 lda ncl                   ; is there room for them?
 sta ECL,y
 clc
 adc #48
 bcs pry
 lda lod
 beq pck
 txa                       ; low detail: the odd columns are like the even ones
 pha
 and #$fe
 tax
pcm: lda tops,x
 sta tops+1,x
 lda bots,x
 sta bots+1,x
 inx
 inx
 cpx xe
 bcc pcm
 pla
 tax
pck: ldy ncl
pcl: lda tops,x
 sta CLT,y
 lda bots,x
 sta CLB,y
 iny
 inx
 cpx xe
 bne pcl
 sty ncl
pcz: ldx ne
in_0: cpx grp
 beq in_2
 ldy ORD-1,x
 lda EKEY,y
 cmp t0
 bcs in_2
 tya
 sta ORD,x
 dex
 jmp in_0
in_2: lda ne
 sta ORD,x
 inc ne
pry: rts
; the columns for the width wid around scx, and the part of them inside the window. carry: none
window: lda wid
 lsr
 sta t0
 lda scx
 sec
 sbc t0
 sta lx
 clc
 adc wid
 sta rx
 cmp sx2
 bcc dtf
 lda sx2
dtf: sta xe
 lda lx
 cmp sx1
 bcs dtg
 lda sx1
dtg: sta xs
 cmp xe
 rts
; after the walls: from the last sector to the first, far to near
sprites: lda #255
 sta tgt
 lda #0
 sta hsel
sp0: ldy ne
 beq pry
 dey
 sty ne
 ldx ORD,y
 jsr drawent
 jmp sp0
drawent: ldy ETH,x
 sty thing
 lda ENR,x
 sta nrow
 lda ETOP,x
 sta top
 lda EBOT,x
 sta bot
 lda EWID,x
 sta wid
 lda ELX,x
 sta lx
 lda EXS,x
 sta xs
 lda EXE,x
 sta xe
 lda ECL,x
 sta cp
 lda #0
 sta hs0
 lda #CTL+8
 sta sbk
; what does it look like now?
 ldx thing
 ldy ttyp,x
 lda TFRM,y
 cpy #4
 bcs dt5
 lda T8,y                  ; monsters: by what they are doing
 ora tst,x
 tay
 lda FRT,y
 bpl dt5
 and #$7f
 cpy #18
 beq dt6
 sta t0                    ; walking
 lda tick
 and #16
 cmp #16
 lda t0
 adc #0
 bpl dt5
dt6: ldy ttm,x               ; muzzle flash of the soldier
 cpy #8
 bcs dt5
 adc #1
dt5: tay
 ldx nrow
 cpx #9
 bcs dt7
 cpx #2
 bcc dt7
 lda SMF,y
 cmp #255
 beq dt7
; a monster in its true size: one byte of the picture for each character
 clc
 adc SLO,x
 sta hk                    ; its list of rows
 ldx thing
 ldy ttyp,x
 lda nrow
 cpy #2                    ; (2: a guard. imps and the boss are the same kind)
 bne mq1
 ora #8                    ; (8 rows: 8 and 16)
 cmp nrow
 bne mq1
 lda #16
mq1: tay
 dey
 lda HR,y
 beq mq2
 sty hs0
 inc hs0
mq2: lda #CTL
 sta sbk
 lda xs                    ; the first column that can be seen
 clc
 adc #110
 sec
 sbc lx
 clc
 adc RBL,y
 sta tp
 lda RBH,y
 adc #0
 sta tp+1
 lda #0
 sta usl
 sta ul
 lda #1
 sta stp0
 ldy hk
 lda top
 bmi mq3
 lda #128                  ; the rows above the picture
 sec
 sbc top
 clc
 adc hk
 tay
 lda #128
mq3: sta r0
 tax
 lda bot
 cmp #146
 bcc mq4
 lda #146
mq4: sta r1
mq5: lda SML,y
 sta vm-128,x
 iny
 inx
 cpx r1
 bne mq5
 jmp dtrw
dt7: lda FTOP,y
 sta ftop
 lda FRML,y
 sta frb
 lda FRMH,y
 sta frb+1
; which texture column is first?
 ldx wid
 lda USH,x                 ; start in the middle of the first one
 sta ush
 lsr
 sta uh
 lda USL,x
 sta usl
 ror
 sta ul
 lda xs
 clc
 adc #110
 sec
 sbc lx
 beq dth                   ; plus those that are hidden on the left
 sta p1
 sta p3
 eor #$ff
 sta p2
 sta p4
 ldy usl
 sec
 lda (p1),y
 sbc (p2),y
 tax
 lda (p3),y
 sbc (p4),y
 sta t4
 txa
 clc
 adc ul
 sta ul
 lda t4
 adc uh
 sta uh
 ldy ush
 beq dth
 sec
 lda (p1),y
 sbc (p2),y
 clc
 adc uh
 sta uh
; which texture row belongs to which screen row
dth: ldy uh                 ; its address, and the way to the next one: 14 bytes for each column of the picture
 lda M14L,y
 clc
 adc frb
 sta tp
 lda M14H,y
 adc frb+1
 sta tp+1
 ldy ush
 lda M14L,y
 sta stp0
 clc
 adc #13
 sta stp1
 ldx nrow
 cpx #19
 bcs dtho
 lda top
 bpl dtho
 sta r0                    ; whole and not too big: from a table
 lda bot
 cmp #146
 bcc dtht
 lda #146
dtht: sta r1
 ldy VMO,x
 ldx r0
 lda ftop                  ; without the empty rows above
 beq dthu
dthv: cmp VMT,y
 beq dthw
 bcc dthw
 iny
 inx
 cpx r1
 bne dthv
dthx: rts
dthw: stx r0
dthu: lda VMT,y
 sta vm-128,x
 iny
 inx
 cpx r1
 bne dthu
 jmp dtrw
dtho:
 lda VSL,x
 sta vsl
 lda VSH,x
 sta vsh
 lsr
 sta t1
 lda vsl
 ror
 sta t0
 lda top
 cmp #128
 bcs dti
 lda #128                  ; the rows above the picture
 sec
 sbc top
 sta p1
 sta p3
 eor #$ff
 sta p2
 sta p4
 ldy vsl
 sec
 lda (p1),y
 sbc (p2),y
 tax
 lda (p3),y
 sbc (p4),y
 sta t4
 txa
 clc
 adc t0
 sta t0
 lda t4
 adc t1
 sta t1
 ldy vsh
 beq dt0
 sec
 lda (p1),y
 sbc (p2),y
 clc
 adc t1
 sta t1
dt0: lda #128
dti: sta r0
 lda bot
 cmp #146
 bcc dtj
 lda #146
dtj: sta r1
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
 ldx r0
 lda ftop
 beq dtrw
dtky: cmp vm-128,x
 beq dtkz
 bcc dtkz
 inx
 cpx r1
 bne dtky
 rts
dtkz: stx r0
dtrw: lda r0                    ; rows times 8 from here on, like tops and bots
 asl
 asl
 asl
 adc #8
 sta r0
 lda r1
 asl
 asl
 asl
 adc #8
 sta r1
; columns
 lda #0
 sta seen
 sta any
 ldy cp
 iny
 beq dcu
 sta lt1
 ldx xs
 lda sbk
 jsr ctlset
dc0: ldy cp
 inc cp
 lda CLT,y
 cmp r0
 bcs dc1
 lda r0
dc1: sta t0
 lda CLB,y
 cmp r1
 bcc dc2
 lda r1
dc2: cmp t0
 bcc dc8
 beq dc8
 cmp lt1                   ; the chain of rows ends below the last one
 beq dc4
 tay
 lda lt1
 sty lt1
 beq dc3
 tay
 lda SPO,y
 tay
 lda #$a4
dcr: sta SPC0,y
dc3: ldy lt1
 lda SPO,y
 tay
 lda #$60
dcs: sta SPC0,y
dc4: ldy t0
 lda SPO,y
 sta dcj+1
 cpx #22
 bcc dc5
 cpx #26
 bcs dc5
 inc seen
dc5: inc any
dcj: jsr SPC0
dc8: inx
 cpx xe
 beq dcaz
 lda ul
 clc
 adc usl
 sta ul
 lda tp
 bcs dcay
 adc stp0
 sta tp
 bcc dc0
 inc tp+1
 bne dc0
dcay: adc stp1
 sta tp
 bcc dc0
 inc tp+1
 bne dc0
dcaz: jsr ctlon
 ldy lt1
 beq dc9
 lda SPO,y
 tay
 lda #$a4
dcq: sta SPC0,y
dc9: lda any
 beq dcz
dcv: lda hs0                 ; the last one is the nearest
 beq dcv1
 sta hsel
 lda top
 sta htop
 lda lx
 sta hlx
 lda hk
 sta hli
dcv1: jsr thlabel
 ldy thing
 lda frame
 sta tvis,y
 lda seen                  ; close to the middle?
 beq dcz
 ldx ttyp,y
 lda SHOT,x
 beq dcz
 lda tst,y
 cmp #4
 bcs dcz
 sty tgt
dcz: rts
; all of it is visible: the same rows in every column
dcu: lda sbk
 jsr ctlset
 ldy r0
 lda SPO,y
 sta dck+1
 ldy r1
 lda SPO,y
 tay
 lda #$60
dct: sta SPC0,y
 ldx xe                    ; close to the middle?
 cpx #23
 bcc dcw
 ldx xs
 cpx #26
 bcs dcw
 inc seen
dcw: ldx xs
dck: jsr SPC0
 inx
 cpx xe
 beq dcbz
 lda ul
 clc
 adc usl
 sta ul
 lda tp
 bcs dcby
 adc stp0
 sta tp
 bcc dck
 inc tp+1
 bne dck
dcby: adc stp1
 sta tp
 bcc dck
 inc tp+1
 bne dck
dcbz: jsr ctlon
 ldy r1
 lda SPO,y
 tay
 lda #$a4
dcy: sta SPC0,y
 jmp dcv
; ----------------- the head of the nearest monster, when everything is drawn: its characters that can be seen get the upper halves instead,
; and the lower ones go into the code of iface
nofaces: lda #0
 sta hsel
 lda #$80
 sta gvn
faces: lda flip                ; this page may still be the one on the screen
 bne faces
 ldx page
 sta hdn,x
 ldy #0
 lda gvn
 sta gvx,x
 bmi fa1
 iny
fa1: sty gon
 lda T0L,y
 sta hfl,x
 lda T0H,y
 sta hfh,x
 ldy hsel
 beq hfa9
 dey
 lda htop                  ; rows 2 to 11: the page being shown is not cleared before the last one is through
 sec
 sbc #130
 bcc hfa9
 cmp #10
 bcs hfa9
 sta t0
 eor #$ff                  ; 10 - t0
 clc
 adc #11
 cmp HR,y
 bcc hfa1
 lda HR,y
hfa1: sta hn
 lda HO,y
 clc
 adc #<HU
 sta hq2
 lda #>HU
 adc #0
 sta hq2+1
 lda HO,y
 clc
 adc #<HW
 sta hq3
 lda #>HW
 adc #0
 sta hq3+1
 tya
 and #7
 tax
 lda HC0,x
 sta t2
 clc
 adc hlx
 sec
 sbc #110
 bcs hfa2
hfa9: lda #0
 rts
hfa2: sta t3                  ; the column
 lda #48                   ; and how many there are up to the right edge
 sec
 sbc t3
 beq hfa9
 bcc hfa9
 sta hlim
 lda t0
 ldx page
 beq hfa3
 clc
 adc #10
hfa3: tax
 lda HAL,x
 clc
 adc t3
 sta hq0
 lda HAH,x
 adc #0
 sta hq0+1
 ldx page                  ; the code: the last hn parts of this page
 lda hn
 cpx #0
 beq hfa4
 clc
 adc #3
hfa4: tax
 lda HEP-1,x
 ldx page
 sta hep,x
 tax
 stx t1
 lda #0
 sta hk                    ; how many
 lda hn
 sta hcx
hfa5: ldy hsel                ; the row as it was drawn
 dey
 ldx hli
 inc hli
 lda SML,x
 clc
 adc t2
 adc RBL,y
 sta hq1
 lda RBH,y
 adc #0
 sta hq1+1
 ldx t1
 lda hq0
 sta SWC+1,x
 sta RSC+1,x
 ldy #0
hfa6: cpy hlim
 bcs hfa7
 lda (hq2),y
 beq hfa7
 sta t4
 lda (hq0),y
 cmp (hq1),y
 bne hfa7a
 inc hk
 lda (hq3),y
 sta SWC+3,x
 lda t4
 sta (hq0),y
 bne hfa7b
hfa7: lda (hq0),y             ; something else is there: it stays
hfa7a: sta SWC+3,x
hfa7b: sta RSC+3,x
 lda hq0+1
 sta SWC+6,x
 sta RSC+6,x
 txa
 clc
 adc #5
 tax
 iny
 cpy #6
 bne hfa6
 inx
 inx
 inx
 stx t1
 lda hq0
 clc
 adc #48
 sta hq0
 bcc hfa8
 inc hq0+1
 clc
hfa8: lda hq2
 adc #6
 sta hq2
 bcc hfa8a
 inc hq2+1
 clc
hfa8a: lda hq3
 adc #6
 sta hq3
 bcc hfa8b
 inc hq3+1
hfa8b: dec hcx
 bne hfa5
 lda hk
 beq hfa9
; when: half a cycle later for each column
 lda hn
 clc
 adc t0
 tay
 dey                       ; (the last row)
 lsr t3
 ldx page
 lda HTL,y
 clc
 adc t3
 sta t4
 lda HTH,y
 adc #0
 sta t5
 ldy gon
 sec
 lda HKL,y
 sbc t4
 sta hll,x
 lda HKH,y
 sbc t5
 sta hlh,x
 ldy t0
 lda HTL,y
 clc
 adc t3
 sta hfl,x
 lda HTH,y
 adc #0
 sta hfh,x
 lda hn
 sta hdn,x
 rts
; ----------------- the name of a thing above its head
thlabel: ldx thing
 ldy ttyp,x
 lda TLAB,y
 beq lb9
 sta t0
 cpy #4
 bcs lb1
 lda tst,x                 ; not for the dead
 cmp #4
 bcs lb9
 ldy top
 dey
 bmi lb2
 ldy #128
 bne lb2
lb1: lda nrow               ; things to pick up fill the lowest quarter of their picture
 lsr
 lsr
 eor #$ff
 clc
 adc bot
 tay
 dey
lb2: cpy #128
 bcc lb9
 cpy #146
 bcs lb9
 tya
 asl
 asl
 asl
 adc #8                    ; (the carry is clear: rows end at 145)
 sta t4
 ldy t0
; label Y in the middle of columns xs .. xe-1 on row t4 (times 8). cp: 255, or where the clipping of these columns ends
label: lda quiet
 bne lb9
 lda xe
 sec
 sbc xs
 cmp #2
 bcc lb9
 sta t1
 lda LLEN,y
 cmp t1
 bcc lb3
 beq lb3
 lda #1
lb3: sta t2
 lda t1                    ; first column
 sec
 sbc t2
 lsr
 clc
 adc xs
 sta t3
 lda LOFF,y
 sta t5
 ldy t4                    ; the address of the row, from the code that draws it
 ldx SPO,y
 lda page
 bne lb4
 lda SPC0+7,x
 sta q0
 lda SPC0+8,x
 bne lb5
lb4: lda SPC1+7,x
 sta q0
 lda SPC1+8,x
lb5: sta q0+1
 ldy t3
lb6: ldx cp
 inx
 beq lb7
 tya                       ; is this place visible?
 clc
 adc cp
 sec
 sbc xe
 tax
 lda t4
 cmp CLT,x
 bcc lb8
 cmp CLB,x
 bcs lb8
lb7: ldx t5
 lda LTXT,x
 sta (q0),y
lb8: inc t5
 iny
 dec t2
 bne lb6
lb9: rts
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
 ldx #NMONS-1              ; monsters: every other picture
 txa
 eor frame
 and #1
 beq tk0
 dex
tk0: stx thing
 jsr monster
 ldx thing
 dex
 dex
 bpl tk0
 lda boom                  ; a barrel was hit or is burning
 beq tk4
 lda #0
 sta boom
 ldx #NMONS+NBAR-1
tk2: stx thing
 lda ttyp,x
 beq tk3
 inc boom
 cmp #8
 bne tk2a
 lda thp,x
 bne tk2b
 jsr explode
 jmp tk3
tk2a: jsr burn
 jmp tk3
tk2b: dec boom
tk3: ldx thing
 dex
 cpx #NMONS
 bcs tk2
tk4: ldx psec                ; things to pick up: only those in our sector
 lda SHEAD,x
 bmi tk6
tk5: tax
 lda TNEXT,x
 pha
 lda ttyp,x
 cmp #4
 bcc tk5a
 cmp #8
 bcs tk5a
 stx thing
 jsr item
tk5a: pla
 bpl tk5
tk6:
 ldx #NT-1
tk7: lda ttyp,x
 beq tk8
 stx thing
 cmp #9
 beq tk9
 jsr burn
 jmp tk10
tk9: jsr fireball
tk10: ldx thing
tk8: dex
 cpx #NT0
 bcs tk7
 lda #0
 sta alert
 rts
burn: lda ttm,x             ; explosion
 sec
 sbc dt
 sta ttm,x
 bcs near9
 jmp remove
near9: rts
remove: lda #0
 sta ttyp,x
 ldy tsec,x
 lda #255
 sta tsec,x
; take thing x out of the list of sector y
unlink: lda SCNT,y
 sec
 sbc #1
 sta SCNT,y
 txa
 cmp SHEAD,y
 bne un1
 lda TNEXT,x
 sta SHEAD,y
 rts
un1: sta t4
 lda SHEAD,y
un2: tay
 lda TNEXT,y
 cmp t4
 bne un2
 lda TNEXT,x
 sta TNEXT,y
 rts
; put it in
link: tya
 sta tsec,x
 lda SCNT,y
 clc
 adc #1
 sta SCNT,y
 lda SHEAD,y
 sta TNEXT,x
 txa
 sta SHEAD,y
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
 cpy csec
 beq gb0
 jsr unlink
 ldx thing
 ldy csec
 jsr link
gb0: ldx #4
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
 cpy #NT0
 bcs at7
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
 sty t4
 ldx t4
 tay
 lda SF,y
 clc
 adc #24
 sta tz,x
 jsr link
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
 bcs wo8
 lda #4
 sta tst,y
 lda #14
 sta ttm,y
 inc kills
 ldy #SFX_DIE
 jmp sfx
wo8: lda #1                 ; barrel
 sta boom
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
weapon: lda usek             ; the space bar is opening a door
 cmp #2
 beq we9
 lda gunt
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
drawgun: ldx #$80
 lda dead
 bne dg3
 ldx gunt
 lda #4                    ; the shot
 cpx #34
 bcs dg1
 lda #3                    ; the kick
 cpx #24
 bcs dg1
 lda #1                    ; and back in an arc
 cpx #12
 bcs dg1
 lda #0
 lda keys                  ; sway while walking
 and #51
 beq dg1
 lda tick
 lsr
 lsr
 lsr
 lsr
 and #3
 tax
 lda SWAY,x
dg1: asl
 ora page
 tax
@pics
 lda GCL,x
 sta dgj+1
 lda GCH,x
 sta dgj+2
dgj: jsr $ffff
 jsr ctlon
dg3: stx gvn
 rts
SWAY: .byte 0,1,0,2
; ================= doors
; return opens doors, and so does the space bar if there is nothing to shoot at and the door is closed
use: lda keys
 and #192
 beq us0
 ldy usek                  ; once for each press
 bne us9
 sta ukey
 asl
 bcs use1
 ldx tgt
 inx
 bne us9
use1: lda fwall
 cmp #255
 beq us9
 sta wi
 pha
 jsr where
 pla
 cmp #SWITCH
 bne us1
 jsr reach
 bcs us9
 lda #1
 sta won
 ldy #SFX_ITEM
 jmp sfx
us0: sta usek
us9: rts
; carry clear if wall wi is close enough. then the key has done its work until it is pressed again
reach: jsr wdist
 lda ddh
 cmp #2
 bcs us9
 lda #1
 bit ukey
 bmi re1
 lda #2
re1: sta usek
 clc
 rts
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
 bit ukey
 bmi us2a
 lda SF,y
 cmp SC,y
 bcc us9
us2a: jsr reach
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
 lda page
 bne sm3
sm2: lda (msg),y
 beq sm9
 sta P0+1,y
 iny
 bne sm2
sm3: lda (msg),y
 beq sm9
 sta P1+1,y
 iny
 bne sm3
sm9: rts
; number A at column x: three big digits, or two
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
 lda #10
nu3: jsr digit
 jmp nu3a
num2: stx t4
 sta t5
 lda #0
 sta t6
nu3a: ldy #0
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
 lda #10
nu6: jsr digit
 lda t5
digit: asl
 asl
 sta t3
 asl
 clc
 adc t3
 tax
 ldy t4
 lda DIGS+0,x
 sta BAR+0,y
 lda DIGS+1,x
 sta BAR+1,y
 lda DIGS+2,x
 sta BAR+2,y
 lda DIGS+3,x
 sta BAR+48,y
 lda DIGS+4,x
 sta BAR+49,y
 lda DIGS+5,x
 sta BAR+50,y
 lda DIGS+6,x
 sta BAR+96,y
 lda DIGS+7,x
 sta BAR+97,y
 lda DIGS+8,x
 sta BAR+98,y
 lda DIGS+9,x
 sta BAR+144,y
 lda DIGS+10,x
 sta BAR+145,y
 lda DIGS+11,x
 sta BAR+146,y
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
st1: lda hud
 beq st5
 lda #0
 sta hud
 lda ammo                  ; only what has changed
 cmp lamm
 beq st2
 sta lamm
 ldx #CAMMO
 jsr num2
st2: lda health
 cmp lhea
 beq st3
 sta lhea
 ldx #CHEALTH
 jsr number
st3: lda armor
 cmp larm
 beq st4
 sta larm
 ldx #CARMOR
 jsr number
st4: lda key
 beq st5
 ldx #4
stk: lda KEYT+0,x
 sta BAR+0+CKEY,x
 lda KEYT+5,x
 sta BAR+48+CKEY,x
 lda KEYT+10,x
 sta BAR+96+CKEY,x
 dex
 bpl stk
st5: lda frame               ; every other picture the face: dead, in pain, firing, badly hurt, hurt
 lsr
 bcs st9
 ldx #5
 lda dead
 bne st7
 ldx #7
 lda ouch
 bne st7
 dex
 lda gunt
 bne st7
 ldx #4
 lda health
 cmp #25
 bcc st7
 dex
 cmp #60
 bcc st7
 lda tick                  ; or well, and now and then it looks around
 lsr
 lsr
 lsr
 lsr
 tax
 lda LOOK,x
 tax
st7: cpx lfac
 beq st9
 stx lfac
 lda FACO,x
 tax
 ldy #0
st8: lda FACES+0,x
 sta BAR+0+CFACE,y
 lda FACES+5,x
 sta BAR+48+CFACE,y
 lda FACES+10,x
 sta BAR+96+CFACE,y
 lda FACES+15,x
 sta BAR+144+CFACE,y
 lda FACES+20,x
 sta BAR+192+CFACE,y
 lda FACES+25,x
 sta BAR+240+CFACE,y
 inx
 iny
 cpy #5
 bne st8
st9: rts
bar: ldx #143
ba0: lda STILL,x
 sta BAR,x
 lda STILL+144,x
 sta BAR+144,x
 dex
 cpx #255
 bne ba0
 stx lamm                  ; draw all of it
 stx lhea
 stx larm
 stx lfac
 stx hud
 ldx #1
 jmp mode
clrbar: ldx #143
 lda #32
ba1: sta BAR,x
 sta BAR+144,x
 dex
 cpx #255
 bne ba1
 rts
; text Y at its place, on both pages
say: lda TXTL,y
 sta tp
 lda TXTH,y
 sta tp+1
 lda TXPL,y
 sta q0
 lda TXPH,y
 sta q0+1
 ldy #0
sa1: lda (tp),y
 beq sa2
 sta (q0),y
 iny
 bne sa1
sa2: lda q0+1              ; the status bar is there only once
 cmp #>BAR
 bcs sa4
 lda q0
 clc
 adc #<P1-P0
 sta q0
 lda q0+1
 adc #>P1-P0
 sta q0+1
 ldy #0
sa3: lda (tp),y
 beq sa4
 sta (q0),y
 iny
 bne sa3
sa4: rts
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
 lda #$40                  ; (bit 6: timer 1 runs by itself)
 sta $e84b
 rts
so_1: lda #$50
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
