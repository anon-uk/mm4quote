; Doc Shadow. $79:A300 follows the three weapon pages. MM3's four work bytes
; are $0468/$0498/$04B0/$04C8, shape $04F8, main ID $0510, state $0480.
incsrc ../hack/gen/shadow_enemies.asm
Shadow_Anims:
  db $50,$72,$51,$B2,$26,$29,$4C,$BB
Shadow_Init:
  LDY #7
  LDA $0558,x
-
  CMP Shadow_Anims,y
  BEQ .found
  DEY
  BPL -
  JMP $DC00
.found:
  LDA Shadow_Main,y
  STA $0510,x
  LDA Shadow_SpeedLo,y
  STA $03A8,x
  LDA Shadow_SpeedHi,y
  STA $03C0,x
  LDA Shadow_Shape,y
  STA $04F8,x
  LDA #$AB
  STA $03D8,x
  LDA #$FF
  STA $03F0,x
  LDA #Shadow_Tick
  STA $0588,x
  LDA #Shadow_Tick>>8
  STA $05A0,x
  CPY #6
  BNE +
  LDA #0
  STA $0558,x
  STA $0408,x
+
  JMP $F4F6

Shadow_Tick:
  JSR Shadow_Run
  LDA $0300,x
  BEQ .done
  LDA $0510,x
  CMP #$49
  BNE +
  LDA $0558,x
  BEQ .done
  LDA #$C1
  STA $0408,x
  RTS
+
  CMP #6
  BEQ .armor
  CMP #$21
  BNE .done
.armor:
  LDA $04F8,x
  AND #$40
  STA $00
  LDA $0408,x
  AND #$BF
  ORA $00
  STA $0408,x
.done:
  RTS

Shadow_Run:
  LDA $0510,x
  CMP #7
  BNE +
  JMP Shadow_peterchy
+
  CMP #$21
  BNE +
  JMP Shadow_bikky
+
  CMP #6
  BNE +
  JMP Shadow_hammer_joe
+
  CMP #$37
  BNE +
  JMP Shadow_mechakkero
+
  CMP #$49
  BNE +
  JMP Shadow_parasyu
+
  CMP #$73
  BNE +
  JMP Shadow_giant_springer
+
  CMP #$75
  BNE +
  JMP Shadow_chibee
+
  CMP #$4B
  BNE +
  JMP Shadow_hologran
+
  CMP #$2D
  BNE +
  LDA $0420,x
  AND #1
  BEQ .left
  JMP $F22D
.left:
  JMP $F24B
+
  CMP #$34
  BNE Shadow_Blast
  LDA $0450,x
  CMP #$7F
  BNE .detonate
  JMP Shadow_walking_bomb
.detonate:
  LDA #$39
  STA $0510,x
  LDA #0
  STA $0468,x
  STA $05B8,x
  LDA #$80
  STA $0408,x
  LDA #$71
  JMP $F446

; MM3 $1D:A960. Spawn two pieces at each timer tick 2 using the source offsets.
Shadow_Blast:
  LDA $0540,x
  CMP #5
  BCC +
  JMP $DC00
+
  LDA $0510,x
  CMP #$39
  BNE .done
  LDA $0570,x
  CMP #2
  BNE .done
.pair:
  LDA $0468,x
  CMP #8
  BCS .done
  JSR Shadow_Free
  BCS .done
  LDA #$71
  JSR Shadow_Child
  LDA #$55
  STA $0510,y
  LDA #$80
  STA $0408,y
  STY $00
  LDY $0468,x
  LDA Shadow_TA9FA,y
  STA $01
  LDA Shadow_TA9FA+8,y
  CLC
  ADC $0378,x
  LDY $00
  STA $0378,y
  LDA #0
  BIT $01
  BPL +
  LDA #$FF
+
  STA $02
  LDA $0330,x
  CLC
  ADC $01
  STA $0330,y
  LDA $0348,x
  ADC $02
  STA $0348,y
  INC $0468,x
  LDA $0468,x
  AND #1
  BNE .pair
.done:
  RTS

Shadow_Free:
  LDY #22
-
  LDA $0300,y
  BEQ .ok
  DEY
  CPY #8
  BCS -
  SEC
  RTS
.ok:
  CLC
  RTS

; Preserve the coordinates and direction already written by Hammer Joe.
Shadow_Child:
  STA $0558,y
  JSR Shadow_ClearChild
  LDA #$40
  STA $0300,y
  LDA #$FF
  STA $0438,y
  LDA #0
  STA $0390,y
  STA $0318,y
  STA $0360,y
  STA $05B8,y
  LDA #$C1
  STA $0408,y
  LDA #Shadow_Tick
  STA $0588,y
  LDA #Shadow_Tick>>8
  STA $05A0,y
  RTS
Shadow_ClearChild:
  LDA $0528,x
  AND #$40
  ORA #$90
  STA $0528,y
  LDA #0
  STA $0540,y
  STA $0570,y
  STA $0468,y
  STA $0480,y
  STA $0498,y
  STA $04B0,y
  STA $04C8,y
  STA $04E0,y
  STA $04F8,y
  STA $0510,y
  RTS

Shadow_CheckChild:
  LDY #22
-
  LDA $0300,y
  CMP #$40
  BNE +
  LDA $0510,y
  CMP #$75
  BEQ .found
+
  DEY
  CPY #8
  BCS -
  LDA #0
  STA $04B0,x
  RTS
.found:
  LDA #$FF
  STA $04B0,x
  RTS

Shadow_Gravity:
  LDA $99
  PHA
  LDA #$40
  STA $99
  JSR $F0F8
  PLA
  STA $99
  RTS
Shadow_Land:
  LDA #$1E
  JMP $F6BE
Shadow_Darken:
  LDA #1
  STA $04E0,x
  RTS
  warnpc $B800
