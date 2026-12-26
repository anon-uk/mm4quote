; Three loops that run in every frame of every stage, unrolled: a busy room (64 sprites) gets some 2000 cycles of its 29780 back.
; They run from battery RAM, $6D00-$6FFF, as both PRG banks are taken while they do; RESET copies them there (Shot_Reset, shot_tiles.asm).
; Same results as the loops they stand for: tools/test_draw_fast.py.
define FAST_RAM $6D00           ; (nothing else may use $6D00-$6FFF; the boss theme ends at $6C66)
define FAST_BANK $85
bank {FAST_BANK}
org $A000
Fast_Src:
; ---- $C421: all 64 sprites off before the new ones, 420 cycles instead of 1020. For $97 = 4, its value there.
Clear_Fast:
  LDA #$F8
  LDX #$1C
-
  STA $0200,x
  STA $0220,x
  STA $0240,x
  STA $0260,x
  STA $0280,x
  STA $02A0,x
  STA $02C0,x
  STA $02E0,x
  DEX
  DEX
  DEX
  DEX
  BPL -
  LDX #0
  RTS

; ---- $3E:DDC3: an object's sprites, about 77 cycles each instead of 125. Not for objects with a special case at work, which MM4 asks for at every sprite:
; $00 (type $0B: cut off at a line), $EF (behind the background below a line), type $88. Those go on in MM4's loop.
; A sprite that would come out on the other side of the screen takes no place in OAM.
Draw_Fast:
  LDX $97
  BEQ .rts
  LDA $00
  ORA $EF
  BNE .slow
  LDA $01
  CMP #$88
  BEQ .slow
  LDA $12                       ; signed from here on: V tells what lies outside
  EOR #$80
  STA $00
  LDA $13
  EOR #$80
  STA $01
  JMP {FAST_RAM}+.four-Fast_Src
.slow:
  JMP $DDC3
.sprite:                        ; one at a time
  INY
  LDA ($02),y
  STA $0201,x
  LDA $00
  CLC
  ADC ($05),y
  BVS .off_y
  EOR #$80
  STA $0200,x
  INY
  LDA ($02),y
  EOR $10
  ORA $11
  STA $0202,x
  LDA $01
  CLC
  ADC ($05),y
  BVS .off_x
  EOR #$80
  STA $0203,x
  INX
  INX
  INX
  INX
  BEQ .end
.next:
  DEC $04
  BPL .sprite
.end:
  STX $97
.rts:
  RTS
.off_y:
  INY
.off_x:
  LDA #$F8
  STA $0200,x
  BNE .next
.y0:
  INY
.x0:
  LDA #0
  BEQ .ov
.y1:
  INY
.x1:
  LDA #1
  BNE .ov
.ov:                            ; A = how many of the four are done; the next lies outside, on one at a time
  STA {FAST_RAM}+.done-Fast_Src
  LDA $04
  SEC
  SBC {FAST_RAM}+.done-Fast_Src
  STA $04
  ASL {FAST_RAM}+.done-Fast_Src
  ASL {FAST_RAM}+.done-Fast_Src
  TXA
  CLC
  ADC {FAST_RAM}+.done-Fast_Src
  TAX
  JMP {FAST_RAM}+.off_x-Fast_Src
.done:
  db 0
.few:
  JMP {FAST_RAM}+.sprite-Fast_Src
.four:                          ; four at a time, as long as there are four and room for them
  LDA $04
  CMP #3
  BCC .few
  CPX #$F1
  BCS .few
  INY                           ; 1
  LDA ($02),y
  STA $0201,x
  LDA $00
  CLC
  ADC ($05),y
  BVS .y0
  EOR #$80
  STA $0200,x
  INY
  LDA ($02),y
  EOR $10
  ORA $11
  STA $0202,x
  LDA $01
  CLC
  ADC ($05),y
  BVS .x0
  EOR #$80
  STA $0203,x
  INY                           ; 2
  LDA ($02),y
  STA $0205,x
  LDA $00
  CLC
  ADC ($05),y
  BVS .y1
  EOR #$80
  STA $0204,x
  INY
  LDA ($02),y
  EOR $10
  ORA $11
  STA $0206,x
  LDA $01
  CLC
  ADC ($05),y
  BVS .x1
  EOR #$80
  STA $0207,x
  INY                           ; 3
  LDA ($02),y
  STA $0209,x
  LDA $00
  CLC
  ADC ($05),y
  BVS .y2
  EOR #$80
  STA $0208,x
  INY
  LDA ($02),y
  EOR $10
  ORA $11
  STA $020A,x
  LDA $01
  CLC
  ADC ($05),y
  BVS .x2
  EOR #$80
  STA $020B,x
  INY                           ; 4
  LDA ($02),y
  STA $020D,x
  LDA $00
  CLC
  ADC ($05),y
  BVS .y3
  EOR #$80
  STA $020C,x
  INY
  LDA ($02),y
  EOR $10
  ORA $11
  STA $020E,x
  LDA $01
  CLC
  ADC ($05),y
  BVS .x3
  EOR #$80
  STA $020F,x
  TXA
  CLC
  ADC #16
  TAX
  BEQ .last
  LDA $04
  SEC
  SBC #4
  STA $04
  BCC .last
  JMP {FAST_RAM}+.four-Fast_Src
.last:
  STX $97
  RTS
.y2:
  INY
.x2:
  LDA #2
  BNE .ov2
.y3:
  INY
.x3:
  LDA #3
  BNE .ov2
.ov2:
  JMP {FAST_RAM}+.ov-Fast_Src

; ---- $27: an energy bar, seven sprites, 220 cycles instead of 670 (Core_Bar, core.asm, when there is room for all of them).
; $00 = value, 0-28, $01 = palette, $02 = x, X = OAM index
Bar_Fast:
  LDA $01
  STA $0202,x
  STA $0206,x
  STA $020A,x
  STA $020E,x
  STA $0212,x
  STA $0216,x
  STA $021A,x
  LDA $02
  STA $0203,x
  STA $0207,x
  STA $020B,x
  STA $020F,x
  STA $0213,x
  STA $0217,x
  STA $021B,x
  LDA #$48
  STA $0200,x
  LDA #$40
  STA $0204,x
  LDA #$38
  STA $0208,x
  LDA #$30
  STA $020C,x
  LDA #$28
  STA $0210,x
  LDA #$20
  STA $0214,x
  LDA #$18
  STA $0218,x
  LDY $00
  LDA $6D00+Bar_Tiles-Fast_Src+24,y
  STA $0201,x
  LDA $6D00+Bar_Tiles-Fast_Src+20,y
  STA $0205,x
  LDA $6D00+Bar_Tiles-Fast_Src+16,y
  STA $0209,x
  LDA $6D00+Bar_Tiles-Fast_Src+12,y
  STA $020D,x
  LDA $6D00+Bar_Tiles-Fast_Src+8,y
  STA $0211,x
  LDA $6D00+Bar_Tiles-Fast_Src+4,y
  STA $0215,x
  LDA $6D00+Bar_Tiles-Fast_Src+0,y
  STA $0219,x
  TXA
  CLC
  ADC #28
  STA $97
  RTS
Bar_Tiles:                      ; four units a tile
  db $80,$80,$80,$80,$80,$80,$80,$80,$80,$80,$80,$80,$80,$80,$80,$80,$80,$80,$80,$80,$80,$80,$80,$80
  db $80,$81,$82,$83
  db $84,$84,$84,$84,$84,$84,$84,$84,$84,$84,$84,$84,$84,$84,$84,$84,$84,$84,$84,$84,$84,$84,$84,$84,$84
; ---- the twin Orchestrators' bars (Twin_Bars, agents.asm), four sprites each, 16 points: the purple one's below, the orange one's above. Y = its slot, kept
Twin_BarNo:
  RTS
Twin_Bar:
  LDX $97
  BEQ Twin_BarNo
  CPX #$F4                      ; room for four sprites
  BCS Twin_BarNo
  LDA #$50                      ; from below
  STA $02
  LDA #{DCA_TWIN_BAR}           ; tiles of its own
  STA $01
  LDA $0510,y
  BEQ +
  LDA #$2C
  STA $02
  LDA #$80                      ; MM4's
  STA $01
+
  STY $03
  LDA $0450,y
  CMP $04B0,y                   ; (it fills at the start)
  BCC +
  LDA $04B0,y
+
  TAY
  CLC
  LDA $6D00+.t0-Fast_Src,y
  ADC $01
  STA $0201,x
  LDA $6D00+.t1-Fast_Src,y
  ADC $01
  STA $0205,x
  LDA $6D00+.t2-Fast_Src,y
  ADC $01
  STA $0209,x
  LDA $6D00+.t3-Fast_Src,y
  ADC $01
  STA $020D,x
  LDA $02
  STA $0200,x
  SBC #7                        ; (carry clear: 8)
  STA $0204,x
  SBC #8
  STA $0208,x
  SBC #8
  STA $020C,x
  LDA #3
  STA $0202,x
  STA $0206,x
  STA $020A,x
  STA $020E,x
  LDA #$28
  STA $0203,x
  STA $0207,x
  STA $020B,x
  STA $020F,x
  TXA
  CLC
  ADC #16
  STA $97
  LDY $03
  RTS
.t3:                            ; units in each of the four tiles, for 0-16
  db 0,0,0,0
.t2:
  db 0,0,0,0
.t1:
  db 0,0,0,0
.t0:
  db 0,1,2,3,4,4,4,4,4,4,4,4,4,4,4,4,4
; ---- $3E:DCFF: a boss that has been hit, in the frames in which MM4 draws its white star: picture $DF of the boss's own sprite bank, by a table of
; stages ($DD5E; 0 = its colours flash instead). Our own bosses' banks don't have that picture: Doc Robot and Misery turned into garbage, the others
; were gone (user, 2026-12-26). It comes from MM4's bank $0F for all of them now: tools/verify_boss_flash.py.
Boss_Star:
  LDY $22
  LDA $DD5E,y
  BEQ .colours
  CPY #$0E
  BNE +
  LDY $F9
  CPY #$0B
  BEQ .colours
+
  LDA #$0E                      ; (MM4's $8B in stage 15 was a picture of Wily's capsule)
  STA $F5
  LDA #$0F
  STA $F6
  JSR $FF37
  LDA #$DF
  JMP $DD6E
.colours:
  JMP $DD10
Fast_End:
  warnpc $A301

bank $3E
org $DDBF                       ; LDX $97 / BEQ $DE41
  JMP {FAST_RAM}+Draw_Fast-Fast_Src
  NOP
org $C427                       ; LDA #$F8 / STA $0200
  JMP {FAST_RAM}+Clear_Fast-Fast_Src
  NOP
  NOP
org $DCFF                       ; LDY $22 / LDA $DD5E,y
  JMP {FAST_RAM}+Boss_Star-Fast_Src
  NOP
  NOP
