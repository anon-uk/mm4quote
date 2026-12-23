; Shots leave at the height of Mega Man's arm (user, 2026-12-22: "make sure buster shots are
; leveled with his buster, same for other weapons"). The sheet's arm (tools/megaman_sheet.py) is
; 2 px lower than MM4's on the ground, 1 px lower against the shot in the air and on ladders.
; Weapon_FireBuster added 8 for Rush Marine only when $A0 = 3; now by player state $30.
bank $3C
org $8DA0                       ; was LDA $A0 / CMP #$03 / BNE + / LDA $0378,y / CLC / ADC #$08 / STA $0378,y
  JSR Shot_Level
  JMP $8DAF
warnpc $8DB0
org $8F18                       ; MM4's Dive Missile code, unreachable since hack/balloon.asm
Shot_Level:                     ; Y = the shot's slot; keeps X and Y
  TXA
  PHA
  LDX $30
  CPX #$05
  BCS +
  LDA Shot_LevelY,x
  CLC
  ADC $0378,y
  STA $0378,y
+
  PLA
  TAX
  RTS
Shot_LevelY:
  db 2, 1, 2, 1, 8              ; standing/walking, in the air, sliding, ladder, Rush Marine
warnpc $8F98
