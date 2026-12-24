; PROMPT's trigger (hack/prompt.asm): Player_FireWeapon for slot 8, bank $78, X = 0.
; B is read when it is let go, as with the other charging weapons.
define PR_FAST_COST 6
PR_Fire:
  LDY $A0
  LDA $00B0,y
  AND #$7F
  BEQ .end
  LDA $16
  AND #$40
  BEQ .let
  JMP Wpn_ChargeFx
.end:
  JMP Wpn_ChargeEnd
.let:
  LDA {DOC_CH}
  BEQ .rts
  PHA
  JSR Wpn_ChargeEnd
  PLA
  CMP #{DOC_FULL}
  BCS .fast
  LDY #$01                      ; spawn; Up: strike; Down: orbit
  LDA $16
  AND #$0C
  BEQ +
  INY
  AND #$08
  BNE +
  INY
+
  LDA $0300,y                   ; each command once at a time
  BNE .rts
  LDA PR_Cost-1,y
  LDX #$00
.go:
  STA $00
-
  JSR Weapon_SpendAmmo          ; 1 a call; keeps Y
  DEC $00
  BNE -
  TXA
  JSR PR_Spawn
  LDA #$10                      ; arm out
  STA $32
  LDA $33
  BNE .rts
  INC $33
  INC $0558
.rts:
  RTS
.fast:                          ; Fast Mode: orbit now; it starts the other two (PR_Orbit)
  LDY #$03
  LDX #$01
  LDA #{PR_FAST_COST}
  BNE .go
