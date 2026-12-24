; The native room length field holds only four bits. Set the actual
; distance to the final page after the checkpoint camera has been loaded.
bank $3E
org $C667
  JSR Egg_Init
; Grasstown's initial priority and all 16 room cutoffs are zero
; (grasstown.asm). Skip the redundant room lookup to free the Doctor 4
; checkpoint records. The stage 3 branch at $C6D8 still lands at $C6EB.
org $C6DA
  JMP $C6F3
Egg_Init:
  LDY $22
  CPY #12
  BNE +
  JMP Egg_Length
+
  JMP Obj_SetAnim
  warnpc $C6EB

; In Doctor stages ($22 >= 12), ignore the bottom 6 pixels (10..15) of spike tiles
; ($30) so sliding under low ceiling spikes is possible without clipping Mega Man's head.
org $D5F2
  CPY #12
  BCC .keep
  CMP #$30
  BNE .keep
  LDA $11
  AND #$0F
  CMP #$0A
  BCS .safe
  LDA #$30
  RTS
.safe:
  LDA #$00
.keep:
  RTS
  warnpc $D60E
bank $2C
org $B330
Egg_Length:
  LDA #18
  SEC
  SBC $F9
  STA $2D
  LDA #$33
  JMP Obj_SetAnim
  warnpc $B340

; CSE2 NpcAct200.cpp. Reuse the Grasstown fixed-point movement and terrain probes.
bank $5C
org Plains_EnemyCodeEnd
Egg_Actor:
  ; Decoding the species can move X up to eight pixels past the scroll edge.
  ; Use the native 48-pixel margin so new arrivals survive their first tick.
  LDA $0528,x
  ORA #8
  STA $0528,x
  LDA $0330,x
  AND #8
  STA {CS_DIR},x
  LDA $0330,x
  AND #7
  STA {CS_SP},x
  TAY
  LDA Egg_Life,y
  STA $0450,x
  LDA Egg_Shape,y
  STA $0408,x
  LDA $0330,x
  AND #$F0
  ORA #8
  STA $0330,x
  STA {CS_TX},x
  LDA $0378,x
  STA {CS_TY},x
  LDA #0
  STA {CS_XL},x
  STA {CS_XH},x
  STA {CS_YL},x
  STA {CS_YH},x
  STA {CS_C1},x
  STA {CS_C2},x
  STA {CS_FLG},x
  LDA $22
  CMP #13
  BCC +
  JMP Fortress_Init
+
  LDA #Egg_Tick
  STA $0588,x
  LDA #Egg_Tick>>8
  STA $05A0,x
  CPY #7
  BNE +
  LDA #$6E
  JMP $F446
+
  CPY #5
  BCC +
  LDA $0528,x
  ORA #4
  STA $0528,x
  LDA #0
  STA $0408,x
+
  TYA
  CLC
  ADC #$60
  JSR $F446
  RTS
Egg_Life:
  db 51,4,4,80,127,15,4,1
Egg_Shape:
  db $DB,$C1,$C1,$CB,$DB,$CB,$C1,0
Egg_Tick:
  LDA $30
  CMP #7
  BCS .wait
  LDY {CS_SP},x
  CPY #7
  BEQ .wait
  CPY #5
  BCC .ground
  LDA {CS_C2},x
  BNE .live
  LDA #16
  JSR Egg_Near
  BEQ .wait
  INC {CS_C2},x
  LDA $0528,x
  AND #$FB
  STA $0528,x
  LDY {CS_SP},x
  LDA Egg_Shape,y
  STA $0408,x
  ; Approach from the indicated side, inside MM4's object culling range.
  LDA $0330
  STA $0330,x
  LDA $0348
  STA $0348,x
  LDA {CS_DIR},x
  BNE .fromLeft
  LDA $0330,x
  CLC
  ADC #112
  STA $0330,x
  BCC .live
  INC $0348,x
  JMP .live
.fromLeft:
  LDA $0330,x
  SEC
  SBC #112
  STA $0330,x
  BCS .live
  DEC $0348,x
  JMP .live
.wait:
  RTS
.ground:
  CPY #4
  BNE +
  JMP Egg_Bomb
+
  CPY #2
  BCC .live
  CPY #4
  BCS .live
  JMP Egg_Spike
.live:
  JSR CS_FacePlayer
  LDA $0528,x
  AND #$BF
  LDY {CS_DIR},x
  BEQ +
  ORA #$40
+
  STA $0528,x
  LDY {CS_SP},x
  CPY #0
  BNE +
  JMP Egg_Dragon
+
  CPY #1
  BNE +
  JMP Egg_Critter
+
  ; Beetle and Basu steer horizontally, oscillating around their spawn Y.
  JSR CS_DX
  LDA #6
  JSR CS_TowardX
  LDY #1
  LDA #64
  JSR CS_ClampX
  LDA $0378,x
  CMP #16
  BCS +
  LDA #16
  STA $0378,x
  LDA #$80
  LDY #0
  JSR CS_SetY
+
  JSR CS_DTY
  LDA #3
  JSR CS_TowardY
  LDA #213
  LDY #0
  JSR CS_ClampY
  LDA {CS_YH},x
  ORA {CS_YL},x
  BNE +
  LDA #$40
  LDY #$FF
  JSR CS_SetY
+
  LDA {CS_SP},x
  CMP #5
  BNE +
  INC {CS_C1},x
  LDA {CS_C1},x
  CMP #190
  BEQ .fire
  CMP #200
  BCC +
  LDA #0
  STA {CS_C1},x
.fire:
  JSR Egg_Fire
+
  JMP CS_MoveFree

Egg_Near:
  PHA
  JSR CS_DX
  PLA
  TAY
  JMP CS_Within
Egg_Spike:
  LDA {CS_C1},x
  BNE .shake
  LDA #12
  JSR Egg_Near
  BEQ .done
  LDA $0378
  CMP $0378,x
  BCC .done
.shake:
  LDA {CS_C1},x
  CMP #37
  BCS .fall
  INC {CS_C1},x
  AND #8
  BEQ +
  LDA #1
+
  EOR #$FF
  SEC
  ADC {CS_TX},x
  STA $0330,x
.done:
  RTS
.fall:
  JSR Egg_Gravity
  LDA {CS_FLG},x
  AND #8
  BEQ .done
  JMP $DC00

Egg_Gravity:
  LDA #13
  LDY #0
  JSR CS_AddY
  LDA #0
  LDY #4
  JSR CS_ClampY
  LDY #$0E
  JMP CS_MoveSolid

Egg_Critter:
  LDA {CS_FLG},x
  AND #8
  BEQ .move
  JSR Fortress_Stop
  LDA #$61
  JSR $F446
  LDA {CS_C1},x
  CMP #10
  BNE .count
  LDA $05B8,x
  BNE .count
  LDA #48
  JSR Egg_Near
  BEQ .move
  JSR CS_DY
  LDA #80
  LDY #48
  JSR CS_Within
  BEQ .move
.count:
  INC {CS_C1},x
  LDA {CS_C1},x
  CMP #21
  BCC .move
  LDA #0
  STA {CS_C1},x
  LDA #$80
  LDY #$FD
  JSR CS_SetY
  LDA #107
  LDY #0
  JSR CS_SetX
  LDA {CS_DIR},x
  BNE +
  JSR CS_NegX
+
  LDA #$67
  JSR $F446
.move:
  LDA #22
  JMP Fortress_Gravity

Egg_Bomb:
  LDA {CS_C1},x
  BNE .count
  LDA #80
  JSR Egg_Near
  BEQ .done
  LDA #5
  STA {CS_C1},x
  LDA #$69
  JSR $F446
.count:
  INC {CS_C2},x
  LDA {CS_C2},x
  CMP #60
  BCC .done
  LDA #0
  STA {CS_C2},x
  DEC {CS_C1},x
  BEQ .blast
  LDA #$6E
  SEC
  SBC {CS_C1},x
  JMP $F446
.blast:
  LDA #128
  JSR Egg_Near
  BEQ .clear
  JSR CS_DY
  LDA #100
  LDY #100
  JSR CS_Within
  BEQ .clear
  TXA
  PHA
  JSR $823F                     ; 30 damage exceeds MM4's 28 HP
  PLA
  TAX
.clear:
  JMP $DC00
.done:
  RTS

Egg_Dragon:
  LDA {CS_C2},x
  BEQ .awake
  DEC {CS_C2},x
  RTS
.awake:
  LDA {CS_C1},x
  BNE .volley
  LDA #112
  JSR Egg_Near
  BEQ .done
.volley:
  INC {CS_C1},x
  LDA {CS_C1},x
  CMP #110
  BCC +
  LDA #0
  STA {CS_C1},x
  LDA #160
  STA {CS_C2},x
  LDA #$60
  JMP $F446
+
  CMP #37
  BNE +
  LDA #$6F
  JSR $F446
  LDA #37
+
  CMP #37
  BCC .done
  CMP #85
  BCS .done
  SEC
  SBC #37
-
  BEQ Egg_Fire
  SEC
  SBC #10
  BCS -
.done:
  RTS
Egg_Fire:
  JSR $FB6C
  BCS .done
  LDA #$68
  JSR $F452
  LDA #$7A
  STA $0300,y
  LDA #$90
  STA $0528,y
  LDA #$81
  STA $0408,y
  LDA #Egg_Shot
  STA $0588,y
  LDA #Egg_Shot>>8
  STA $05A0,y
  LDA #0
  STA {CS_YL},y
  STA {CS_XL},y
  STA {CS_YH},y
  LDA #90
  STA {CS_C1},y
  LDA {CS_DIR},x
  BEQ .fire_l
  LDA #$02
  BNE .fire_x
.fire_l:
  LDA #$FE
.fire_x:
  STA {CS_XH},y
  LDA $0378
  SEC
  SBC $0378,x
  CLC
  ADC #16
  CMP #32
  BCC .done
  LDA $0378
  CMP $0378,x
  LDA #1
  BCS +
  LDA #$FF
+
  STA {CS_YH},y
.done:
  RTS
Egg_Shot:
  DEC {CS_C1},x
  BNE +
  JMP $DC00
+
  JMP CS_MoveFree
  warnpc $A800

; The native block index is one byte. Doctor 1 has a ninth bit in $B400.
; Screen id * 64 is a right shift by two into the next byte. This frees
; space for the two return paths while preserving $00, $20, $21, A and Y.
bank $3E
org $D2B2
  LDA $22
  CMP #12
  BNE Egg_StandardBlock
  BEQ Egg_ExtendedBlock
org $D2D7
  LDA $B500,y
  LSR
  ROR $20
  LSR
  ROR $20
  STA $00
  CLC
  ADC #$A9
  STA $21
  LDA $20
  AND #$C0
  STA $20
  LDA $21
  RTS
Egg_StandardBlock:
  JMP Dc_Block
Egg_ExtendedBlock:
  JMP Egg_Block
  warnpc $D2FD

org $D1CB                       ; MM4: metatiles 9 and $8C of stage 4 are Ring Man's vanishing floors. Nobody's now
  CMP #$FF

; The data centre (stage 4) has two block tables: screens' layouts from $AD00 on (The Core, the gate, the arena)
; number their blocks from $AF00, all others and every other stage from $A500. The code lies in the unplayed bytes
; between two bass samples (gen/dmc_bass.asm: the first ends at $E850, the next begins at $E880).
bank $3F
org $E854
Dc_Block:
  LDA $22
  CMP #4
  BNE .native
  LDA $21
  CMP #$AD
  BCC .native
  LDA #$AF
  BNE +
.native:
  LDA #$A5
+
  CLC
  ADC $01
  STA $01
  RTS
  warnpc $E881

bank $2C
org $B340
Egg_Block:
  TXA
  PHA
  LDA $01
  PHA
  TYA
  AND #7
  TAX
  LDA $21
  SEC
  SBC #$A9
  ASL
  ASL
  ASL
  ASL
  ASL
  STA $01                  ; high block offset restored below
  TYA
  ORA $20
  LSR
  LSR
  LSR
  ORA $01
  TAY
  LDA $B400,y
  AND Egg_Masks,x
  TAY
  PLA
  STA $01
  PLA
  TAX
  TYA
  BEQ .native
  LDY $29
  LDA $00
  CLC
  ADC #$80
  STA $00
  LDA #$AE
  ADC $01
  STA $01
  RTS
.native:
  LDY $29
  JMP Egg_StandardBlock
Egg_Masks:
  db 1,2,4,8,16,32,64,128
  warnpc $B400
