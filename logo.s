; ================= the letters of the title. now and then one word melts away and the next one is behind it
; each letter is there twice, 12 columns of 10 characters, the second time half a character lower. DRIP: how far a column has come down,
; in half characters. below zero it is still waiting
logo: lda melt
 bne lo3
 lda lwt
 sec
 sbc ldt
 sta lwt
 bcs lo9
 inc melt
 ldy lcur
 iny
 cpy #3
 bne lo0
 ldy #0
lo0: sty lnxt
 lda tick
 eor lsd
 and #7
 eor #$ff                  ; the first column waits for 1 to 8 steps, the others about as long as their neighbours
 ldx #47
lo1: sta DRIP,x
 lda lsd
 asl
 bcc lo2
 eor #$1d
lo2: eor #$35
 sta lsd
 and #3
 sec
 sbc #1                    ; -1 0 1 2
 cmp #2
 bne lo2a
 lda #$fe
lo2a: clc
 adc DRIP,x
 bpl lo2b
 cmp #$f4
 bcs lo2c
 lda #$f4
 bne lo2c
lo2b: lda #$ff
lo2c: dex
 bpl lo1
lo9: rts
lo3: ldy #0
 ldx #47
lo4: lda DRIP,x
 bmi lo5
 clc
 adc #2
lo5: clc
 adc #1
 cmp #40
 bcc lo6
 cmp #128
 bcs lo6
 lda #40
 bne lo7
lo6: iny
lo7: sta DRIP,x
 dex
 bpl lo4
 tya
 bne lo9
 sta melt
 lda lnxt
 sta lcur
 lda #120
 sta lwt
 rts
; draws them on page Y. (the pictures have to be in the extra memory)
letters: lda SPCH,y
 sta lr1+2
 sta lr2+2
 sta lr3+2
 ldx #17
le0: txa
 sta vm,x
 dex
 bpl le0
 lda #3
 sta lp
 ldx #47
le1: lda lcur
 asl
 asl
 adc lp
 tay
 lda WORDS,y
 sta lold
 lda lnxt
 asl
 asl
 adc lp
 tay
 lda WORDS,y
 sta lnew
 lda #110
 sta lc
le2: ldy lold
 lda melt
 beq le3
 lda DRIP,x
 bpl le3
 lda #0
le3: lsr
 sta lh
 bcc le4
 iny
le4: cmp #18
 bcs le6
 lda SBL,y                 ; the old one
 clc
 adc lc
 sta tp
 lda SBH,y
 adc #0
 sta tp+1
 lda tp
 sec
 sbc lh
 sta tp
 bcs le5
 dec tp+1
le5: lda lh
 clc
 adc #10
 cmp #18
 bcc le5a
 lda #18
le5a: tay
 lda lh
 jsr lrun
le6: lda lh
 beq le9
 cmp #9
 bcc le7
 lda #9
le7: sta lre
 ldy lnew                  ; the new one above it
 lda SBL,y
 clc
 adc lc
 sta tp
 lda SBH,y
 adc #0
 sta tp+1
 ldy lre
 lda #0
 jsr lrun
 lda boot                  ; no picture behind it that is drawn every time: wipe
 beq le9
 lda lh
 cmp #10
 bcc le9
 cmp #18
 bcc le8
 lda #18
le8: tay
 lda #<$87e0
 sta tp
 lda #>$87e0
 sta tp+1
 tya
 sec
 sbc #3
 cmp #9
 bcs le8a
 lda #9
le8a: jsr lrun
le9: dex
 lda lc
 sec
 sbc #10
 sta lc
 bcs le2
 dec lp
 bmi lea
 jmp le1
lea: rts
; column X, rows A to Y-1 from tp, with the code that draws the columns of the sprites
lrun: sta lr2+1
 asl
 asl
 asl
 adc lr2+1
 sta lr2+1
 sty lre
 tya
 asl
 asl
 asl
 adc lre
 sta lre
 tay
 lda #$60
lr1: sta SPC0,y
lr2: jsr SPC0
 ldy lre
 lda #$a4
lr3: sta SPC0,y
 rts
; while the tables are calculated: part of the interrupt, but it can be interrupted itself
boots: lda bbusy
 bne bo9
 dec bcnt
 bne bo9
 lda #3
 sta bcnt
 sta ldt
 inc bbusy
 cli
 lda melt
 pha
 jsr logo
 pla
 ora melt
 beq bo8
 lda tp
 sta ltp
 lda tp+1
 sta ltp+1
 lda #CTL+8
 sta $fff0
 ldy #0
 jsr letters
 lda bank
 sta $fff0
 lda ltp
 sta tp
 lda ltp+1
 sta tp+1
bo8: sei
 dec bbusy
bo9: jmp ir3
; 0 is to see through the letters. empty characters next to something else stay black, as an edge around it
clear0: lda #CTL+8
 sta $fff0
 lda #<STRIP-10
 sta tp
 lda #>STRIP-10
 sta tp+1
 ldx #960>>8
 lda #960&255
 sta lc
cl0: ldy #10
 lda (tp),y
 cmp #32
 bne cl2
 dey
 lda (tp),y                ; above, below, left, right
 ldy #11
 ora (tp),y
 ldy #0
 ora (tp),y
 ldy #20
 ora (tp),y
 and #$df
 bne cl2
 ldy #10
 sta (tp),y
cl2: inc tp
 bne cl1
 inc tp+1
cl1: dec lc
 bne cl0
 dex
 bpl cl0
 lda #CTL
 sta $fff0
 rts
