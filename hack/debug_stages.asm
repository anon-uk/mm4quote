; The debug ROM's stage list (user, 2026-12-23: "add a stage selector to the debug rom"). Only in the debug ROMs:
; tools/debug_rom.py assembles this over a copy of build/mm4quote.nes; its text and stage numbers come from there.
;   stage select, Select      -> a list of all 16 stages: Up/Down, A or Start goes there at once, B goes back
;   in a stage, Select + Start -> back to the stage select
; Castle stages ($22 = 8-15) get the progress bits ($AA) of the stages before them, so clearing one leads on to the next.
arch nes.cpu
header
banksize $2000
define Wait_Frame  $FF1C
define Set_Banks   $FF37        ; $F5 -> $8000, $F6 -> $A000
define Screen_Off  $C369
define Screen_On   $C373
define Play_Sound  $F6BE
define LEAVE       $20          ; a player state ($30) the game does not have: "leave the stage"

; ---- bank $39, the stage select
bank $39
org $80B4                       ; after drawing it (JSR $E259)
  JSR Dbg_Hint
org $80BD                       ; its loop (JSR $8237)
  JMP Dbg_Loop
org $80FE                       ; the way to the castle cutscene; the debug ROM's centre portrait goes straight to a stage
Dbg_Loop:
  LDA $14
  AND #$20
  BNE +
  JSR $8237
  JMP $80C0
+
  LDA $F6
  PHA
  LDA #$50
  STA $F6
  JSR {Set_Banks}
  JSR Dbg_List                  ; carry set: a stage was chosen ($22)
  PLA
  STA $F6
  PHP
  JSR {Set_Banks}
  PLP
  BCS +
  JMP $809D                     ; draw the stage select again
+
  LDA $22                       ; the data centre: at its last checkpoint, the room before the agents (user, 2026-12-24)
  CMP #4
  BNE +
  LDA #2
  STA $1F
  LDA $A9                       ; and not yet beaten: otherwise nobody is there
  AND #$EF
  STA $A9
+
  LDA #$02                      ; as $80E9: save the game, then start the stage without the boss's introduction
  JSR $DEF4
  JMP $80F7
Dbg_Hint:
  JSR $E259
  LDA $F6
  PHA
  LDA #$50
  STA $F6
  JSR {Set_Banks}
  JSR Dbg_HintText
  PLA
  STA $F6
  JMP {Set_Banks}
Dbg_Leave:                      ; the end of a stage ($8003)
  LDA $30
  CMP #{LEAVE}
  BEQ +
  CMP #$07
  JMP $8C80
+
  LDA #$08
  STA $30
  LDA #$30
  STA $F6
  JSR {Set_Banks}
  JSR $8EDE                     ; as the game over screen's STAGE SELECT: energy full, no checkpoint
  JMP $809D
Dbg_Pick:                       ; the centre portrait's castle stage from the buttons held with it (A Doctor, B, Select)
  LSR
  LSR
  LSR
  LSR
  AND #$07
  ORA #$08
  RTS
  warnpc $81C1
org $80E1
  LDA $16
  LSR
  JSR Dbg_Pick
org $8C7C                       ; LDA $30 / CMP #$07
  JMP Dbg_Leave
  NOP

; ---- the fixed bank (twice: tools/expand.py), the stage loop's Start button: bank $3C, sound $30, JSR $9600
bank $3E
org $C731
  LDA $F6
  PHA
  LDA #$50
  STA $F6
  JSR {Set_Banks}
  JSR Dbg_Start
  PLA
  NOP
bank $7E
org $C731
  LDA $F6
  PHA
  LDA #$50
  STA $F6
  JSR {Set_Banks}
  JSR Dbg_Start
  PLA
  NOP

; ---- bank $50 (at $A000), free space
bank $50
org $A231
Dbg_Start:
  LDA $16
  AND #$20
  BNE .leave
  LDA #$30
  JSR {Play_Sound}
  LDA #$3C
  STA $F5
  TSX
  LDA $0103,x                   ; the bank the stage had at $A000
  STA $F6
  LDA #$95                      ; Set_Banks returns into the pause menu, $3C:$9600
  PHA
  LDA #$FF
  PHA
  JMP {Set_Banks}
.leave:
  PLA
  PLA
  PLA
  LDA #{LEAVE}
  STA $30
  JMP $C7F6

Dbg_HintText:                   ; through the NMI's queue
  JSR {Wait_Frame}
  LDX #Dbg_HintEnd-Dbg_Hint0-1
-
  LDA Dbg_Hint0,x
  STA $0780,x
  DEX
  BPL -
  STX $19
  JMP {Wait_Frame}

Dbg_List:
  JSR {Screen_Off}
  LDA $2002
  LDA #$20
  STA $2006
  LDA #$00
  STA $2006
  LDA #$10                      ; a plain blue screen, palette 0
  LDX #$04
  LDY #$40                      ; $3C0 tiles
-
  STA $2007
  INY
  BNE -
  DEX
  BNE -
  LDA #$00
  LDX #$40
-
  STA $2007
  DEX
  BNE -
  LDA #$1F                      ; the cursor: sprite tile $FF
  STA $2006
  LDA #$F0
  STA $2006
-
  LDA Dbg_Arrow,x
  STA $2007
  INX
  CPX #$10
  BNE -
  LDA #Dbg_Text
  STA $00
  LDA #Dbg_Text>>8
  STA $01
  LDX #$FF                      ; lines: PPU hi, lo, tiles, $FF; the last hi is $FF
.line:
  JSR .get
  BMI .drawn
  STA $2006
  JSR .get
  STA $2006
-
  JSR .get
  CMP #$FF
  BEQ .line
  STA $2007
  BNE -                         ; (no tile is 0)
.get:
  LDY #$00
  LDA ($00),y
  INC $00
  BNE +
  INC $01
+
  CMP #$00                      ; (N and Z of the byte)
  RTS
.drawn:
  LDA #$F8                      ; no sprites but the cursor
  LDX #$00
-
  STA $0200,x
  INX
  BNE -
  STX $10
  LDA #$FF
  STA $0201
  LDA #$03
  STA $0202
  LDA #$10
  STA $0203
  LDA Dbg_Row
  STA $0200
  JSR {Screen_On}
.loop:
  LDX $10
  LDA Dbg_Row,x
  STA $0200
  JSR {Wait_Frame}
  LDA $14
  AND #$90
  BNE .go
  LDA $14
  AND #$40
  BNE .back
  LDA $14
  AND #$2C                      ; Up 8, Down 4, Select $20
  BEQ .loop
  AND #$08
  BEQ +
  DEC $10
  JMP .moved
+
  INC $10
.moved:
  LDA $10                       ; round at both ends
  BPL +
  LDA #Dbg_Row-Dbg_Stage-1
+
  CMP #Dbg_Row-Dbg_Stage
  BCC +
  LDA #0
+
  STA $10
  LDA #$2E
  JSR {Play_Sound}
  JMP .loop
.back:
  CLC
  RTS
.go:
  LDX $10
  LDA Dbg_Stage,x
  STA $22
  SEC
  SBC #$08
  BCC +
  TAX
  LDA #$00                      ; the castle stages before this one are done
-
  DEX
  BMI .set
  SEC
  ROL
  BNE -
.set:
  STA $AA
+
  SEC
  RTS
incsrc ../build/debug_stages_text.asm
Dbg_End:
  warnpc $A501
