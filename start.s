; runs once, before gs. it is where the variables are later (see build.py)
; ----------------- the gun, as code: 5 pictures for two pages. each has three parts: the characters that stay (t4 = 0), the upper halves
; of the others (1), and for each of the lower 3 rows the lower halves (2), which igun writes behind the beam
 lda #$e8
 sta bank
 sta $fff0
 lda #0
 ldx #<GUNC
 ldy #>GUNC
 bne ggs
gg: lda #2                   ; the second time
 ldx #<GUNR
 ldy #>GUNR
ggs: sta t4
 stx p2
 stx mq
 sty p2+1
 lda #<GUND
 sta tp
 lda #>GUND
 sta tp+1
 ldx #0
gg0: stx t3
gg1: lda t3
 lsr
 lda #<GX
 ldx #>GX
 bcc gg2
 lda #<GX1
 ldx #>GX1
gg2: sta q0
 stx q0+1
 ldy #0
 sty t5
gg3: ldx #GW
gg4: lda (tp),y
 beq gg7
 sta t1
 sty t6
 tya
 clc
 adc #GN
 tay
 lda (tp),y
 ldy t4
 bne gg5
 cmp #1                    ; the same character for both halves?
 bcs gg6a
 bcc gg6
gg5: cmp #0
 beq gg6a
 dey
 beq gg6
 sta t1
gg6: lda t1
 cmp t5
 beq gg6b
 sta t5
 lda #$a9
 jsr emit
 lda t5
 jsr emit
gg6b: lda #$8d
 jsr emit
 lda q0
 jsr emit
 lda q0+1
 jsr emit
gg6a: ldy t6
gg7: inc q0
 bne gg8
 inc q0+1
gg8: iny
 dex
 bne gg4
 lda q0
 clc
 adc #48-GW
 sta q0
 bcc gg9
 inc q0+1
gg9: lda t4
 cmp #2
 bne gga
 cpy #GF                   ; rows without halves
 bcc gga
 ldx #0                    ; what comes after it
 cpy #GN-GW
 bcc ggx
 beq ggy
 inx
ggy: inx
ggx: lda #$a9                   ; the end of a row: its length
 jsr emit
 lda p2
 clc
 adc #4
 sec
 sbc mq
 jsr emit
 lda #$4c
 jsr emit
 lda GENDL,x
 jsr emit
 lda GENDH,x
 jsr emit
 lda p2
 sta mq
 lda #0
 sta t5
gga: cpy #GN
 bne gg3
 lda t4
 beq ggc
 lsr
 bne gge
 lda #$60
 jsr emit
 lda #255
ggc: clc                     ; 0, 1, 0, 1... or only 2
 adc #1
 sta t4
 bne gg1
gge: ldx t3
 inx
 txa
 lsr
 bcs ggd
 lda tp
 adc #GN+GN
 sta tp
 bcc ggd
 inc tp+1
ggd: cpx #10
 bne gg0
 lda t4
 beq gg
; ----------------- clearing the view, as code: one sta for each character
cg: ldx #0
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
; ----------------- low detail, as code: clearing every other column (twice, one for each page), and copying it to the next one. from X down to rlo
 lda #<IMAGE
 sta p2
 lda #>IMAGE
 sta p2+1
 ldx #3
gh0: stx t3
 txa
 lsr
 php                       ; carry: page 0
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
 ldy #0
gh8a: lda GHE,y
 jsr emit
 iny
 cpy #7
 bne gh8a
 lda #$c4
 cpx #2
 bcs gh9
 lda #$8c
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
 jmp gs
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
GHE: .byte $e4,rlo,$f0,4,$ca,$ca,$b0
GENDL: .byte <gnext,<gpen,<glast
GENDH: .byte >gnext,>gpen,>glast
