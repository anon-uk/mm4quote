; The data centre's enemies: a room's sprite tiles ($1A00-$1FFF) and colours (sprite palettes 2 and 3). Tables: tools/datacenter_stage.py.
; Six pages of 16 tiles; only pages that differ from what is there are sent: 5 tiles a frame while the picture stands still, or at once with the screen off.
; $52/$53 from, $58/$59 to, $55 tiles left, $54 = the room's row of pages, $56 = 0 on the way to another room, else the screen is off, $57 = page
define FO_LOAD_BANK $84
define FO_CHR_BANK $83
define FO_HAS $7E90             ; the set of pages there is ($FF: none)
bank {FO_LOAD_BANK}
org $A000
Foes_Load:                      ; A = 0 to another room, 1 stage start or back from the menu
  STA $56
  CMP #0
  BNE +
  JSR Foes_Hide
+
  LDA $2B
  AND #15
  TAX
  LDA Foes_Set,x
  BPL +
  RTS                           ; the gate and the arena (there $7E90 is the fight's sound data: leave it alone)
+
  STA $54
  LDY $56
  BEQ +
  LDY #$FF
  STY {FO_HAS}
+
  ASL
  ASL
  ASL
  TAY
  LDX #0
-
  LDA Foes_Pal,y
  STA $0618,x
  STA $0638,x
  INY
  INX
  CPX #8
  BNE -
  LDA #$FF
  STA $18
  LDA $54                       ; * 6
  ASL
  ADC $54
  ASL
  STA $54
  LDA $F5
  PHA
  LDA #{FO_CHR_BANK}
  STA $F5
  JSR $FF37
  LDA #0
  STA $57
.page:
  LDA $57
  CLC
  ADC $54
  TAX
  LDA Foes_Page,x
  BMI .next                     ; none of its tiles are needed
  LDY {FO_HAS}
  BMI .send
  PHA
  TYA
  CLC
  ADC $57
  TAY
  PLA
  CMP Foes_Page,y
  BEQ .next
.send:
  CLC
  ADC #$80
  STA $53
  LDA #0
  STA $52
  STA $58
  LDA $57
  CLC
  ADC #$1A
  STA $59
  LDA #16
  STA $55
  LDA $56
  BNE .quit
  JSR Foes_Send
  JMP .next
.quit:
  LDA $2002
  LDA $59
  STA $2006
  LDY #0
  STY $2006
-
  LDA ($52),y
  STA $2007
  INY
  BNE -
  STY $55
.next:
  INC $57
  LDA $57
  CMP #6
  BNE .page
  LDA $54
  STA {FO_HAS}
  PLA
  STA $F5
  JMP $FF37
Foes_Send:                      ; 16 tiles, 5 a frame
.wait:
  LDA $9A                       ; not 0: the interrupt leaves the PPU alone, the frame's work isn't done yet
  PHA
  LDA #0
  STA $9A
  JSR $FF1C
  PLA
  STA $9A
  LDA $19
  ORA $1A
  ORA $18
  BNE .wait
  LDA $55
  BEQ .rts
  LDA $59
  STA $0780
  LDA $58
  STA $0781
  LDY #0
.tile:
  LDX #16
-
  LDA ($52),y
  STA $0783,y
  INY
  DEX
  BNE -
  DEC $55
  BEQ .full
  CPY #$50
  BNE .tile
.full:
  TYA                           ; (a page: no carry)
  CLC
  ADC $52
  STA $52
  STA $58
  LDA #$FF
  STA $0783,y
  DEY
  STY $0782
  STA $19
  JMP .wait
.rts:
  RTS
Foes_Hide:                      ; the old room's enemies go before their tiles do
  LDX #$17
-
  LDA $0300,x
  LDY #Foes_TypesEnd-Foes_Types-1
.type:
  CMP Foes_Types,y
  BEQ .one
  DEY
  BPL .type
  BMI .next
.one:
  JSR $DC00
.next:
  DEX
  CPX #7
  BNE -
  LDY #0
-
  LDA $0201,y
  CMP #$A0
  BCC +
  LDA #$F8
  STA $0200,y
+
  INY
  INY
  INY
  INY
  BNE -
  RTS
Foes_Types:
  db {T_BUG},{T_DOLLY},{T_ORCH},{T_SUB},{T_AIR},{T_BAL},{T_CACHE2},{T_CACHE1},{T_SHOT}
Foes_TypesEnd:
incsrc ../hack/gen/datacenter_foes.asm
  warnpc $BF01
