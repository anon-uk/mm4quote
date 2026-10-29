; ===========================================================================
; Phase 10: Booster 2.0 (user: from the start, in place of Rush Coil / Rush Jet), from
; CSE2 MyChar.cpp ActMyChar_Normal, 50 -> 60 fps (speeds x 5/6, accelerations x 25/36):
; * In the air, A newly pressed with fuel left: boost up (Up or no direction), left,
;   right (the d-pad) or down, at 2.5 px/f (0x5FF). Up: no gravity, +0.043 px/f^2 (0x20)
;   upwards, at most 2.5. Sideways: the vertical speed set to 0 and no gravity (a level
;   flight), +0.043 px/f^2 the way Quote faces, at most 2.5; into a wall it rises at
;   0.42 px/f (0x100). Down: 2.5 px/f down, no gravity.
; * Fuel: 50 Cave Story frames (60 here), used while boosting, refilled on the ground.
; * A released or out of fuel: sideways / up boosts halve that speed; gravity again.
; * Dr. Cossack stage 2's Rush Jet section: Quote rides Balrog there (MM4's Rush Jet).
; Not copied: the exhaust carets; Cave Story's water speed limit; the boost sound is
; MM4's (BOOST_SND), every 3 Cave Story frames as Cave Story's 113.
; ===========================================================================
define QBSW   $610C             ; gMC.boost_sw: 0 off, 1 sideways, 2 up, 3 down
define QBCNT  $610D             ; gMC.boost_cnt (frames of fuel)
define QBLF   $610E             ; QFR when last on the ground (the jump's frame: no boost)
define BOOST_FUEL 60            ; 50 Cave Story frames
define MAXLO  $80               ; 0x5FF: 2.5 px/f ($0280; -: $FD80)
define MAXHI  $02
define NMAXLO $80
define NMAXHI $FD
define BOOST_ACC  $0B           ; 0x20 a frame: 0.043 px/f^2
define WALLLO $6B               ; 0x100: 0.42 px/f
define BOOST_SND  $2A

; --- bank $3C: Quote_Fall (movement.asm) calls Quote_Booster first every air frame,
; and its gravity comes from Quote_GravY ---
bank $3C
org Quote_Bank3CEnd
Quote_GravY:                    ; A = gravity for Obj_MoveVertical: none while boosting
  LDA Quote_Grav,y
  LDX {QBSW}
  BEQ +
  LDA #$00
+
  LDX #$00
  STA $99
  RTS
Quote_Bank3CEnd2:
  warnpc $8DD4

; --- bank $47 (Quote47_Table #3, from far call 14 Quote_BoostTramp), after the menu data ---
bank $47
org Menu_DataEnd
Quote_Booster46:
  LDA $30                       ; on the ground (MM4's ground state runs this too)
  BNE +
  LDA #{BOOST_FUEL}             ; refuel, no boost
  STA {QBCNT}
  LDA #$00
  STA {QBSW}
  LDA {QFR}
  STA {QBLF}
  RTS
+
  LDA {QFR}                     ; the jump's own frame (the ground state ran first)
  CMP {QBLF}
  BNE +
  RTS
+
  LDA $14                       ; start: A newly pressed, fuel left
  AND #$80
  BEQ .held
  LDA {QBCNT}
  BEQ .held
  LDA $16
  AND #$08
  BNE .up
  LDA $16
  AND #$03
  BNE .side
  LDA $16
  AND #$04
  BNE .down
.up:
  LDA #$02
  STA {QBSW}
  JSR .stopx
  LDA #{MAXLO}
  STA $03D8
  LDA #{MAXHI}
  STA $03F0
  JMP .held
.down:
  LDA #$03
  STA {QBSW}
  JSR .stopx
  LDA #{NMAXLO}
  STA $03D8
  LDA #{NMAXHI}
  STA $03F0
  JMP .held
.side:
  TAY                           ; 1 right, 2 left (3 = both: left, Cave Story's order)
  LDA #$01
  STA {QBSW}
  LDA #$00
  STA $03D8
  STA $03F0
  CPY #$01
  BNE +
  LDA #{MAXLO}
  STA {QX_LO}
  LDA #{MAXHI}
  STA {QX_HI}
  JMP .held
+
  LDA #{NMAXLO}
  STA {QX_LO}
  LDA #{NMAXHI}
  STA {QX_HI}
  JMP .held
.held:
  LDA {QBSW}
  BNE +
  RTS
+
  LDA $16                       ; A let go, or no fuel: stop (Booster 2.0 slows down)
  AND #$80
  BEQ +
  LDA {QBCNT}
  BNE .go
+
  JMP .stop
.go:
  DEC {QBCNT}
  LDA {QBSW}
  CMP #$02
  BEQ +
  BCS .every3                   ; down: no force
  JSR Quote_BoostSide
  JMP .every3
+
  JSR Quote_BoostRise
.every3:
  LDA $14                       ; (and on starting)
  AND #$80
  BNE .sound
  LDA {QBCNT}                   ; the sound every 3 Cave Story frames (about every 4)
  AND #$03
  CMP #$01
  BNE .rts
.sound:
  LDA #{BOOST_SND}
  JMP Sound_Play
.rts:
  RTS
.stop:
  LDA {QBSW}
  CMP #$02
  BEQ .halfy
  BCS .off
  LDA {QX_HI}                   ; sideways: x speed / 2
  CMP #$80
  ROR {QX_HI}
  ROR {QX_LO}
  JMP .off
.halfy:
  LDA $03F0                     ; up: y speed / 2
  CMP #$80
  ROR $03F0
  ROR $03D8
.off:
  LDA #$00
  STA {QBSW}
  RTS
.stopx:
  LDA #$00
  STA {QX_LO}
  STA {QX_HI}
  RTS

; sideways boost: into a wall it climbs; + acc the way Quote faces, at most the top speed
Quote_BoostSide:
  LDA {QX_LO}                   ; sideways: into a wall it climbs
  ORA {QX_HI}
  BNE +
  LDA #{WALLLO}
  STA $03D8
  LDA #$00
  STA $03F0
+
  LDA $31
  CMP #$02
  BEQ .l
  LDA {QX_LO}                   ; + acc to the right, at most the top speed
  CLC
  ADC #{BOOST_ACC}
  STA {QX_LO}
  LDA {QX_HI}
  ADC #$00
  STA {QX_HI}
  BMI .rts
  LDA {QX_LO}
  CMP #{MAXLO}
  LDA {QX_HI}
  SBC #{MAXHI}
  BCC .rts
  LDA #{MAXLO}
  STA {QX_LO}
  LDA #{MAXHI}
  STA {QX_HI}
  BNE .rts
.l:
  LDA {QX_LO}
  SEC
  SBC #{BOOST_ACC}
  STA {QX_LO}
  LDA {QX_HI}
  SBC #$00
  STA {QX_HI}
  BPL .rts
  LDA {QX_LO}                   ; at most the top speed: -max - speed <= 0
  CMP #{NMAXLO}
  LDA {QX_HI}
  SBC #{NMAXHI}
  BCS .rts
  LDA #{NMAXLO}
  STA {QX_LO}
  LDA #{NMAXHI}
  STA {QX_HI}
  BNE .rts
.rts:
  RTS
; up boost: + acc upwards, at most the top speed
Quote_BoostRise:
  LDA $03D8                     ; up: + acc, at most the top speed
  CLC
  ADC #{BOOST_ACC}
  STA $03D8
  LDA $03F0
  ADC #$00
  STA $03F0
  BMI .rts
  LDA $03D8
  CMP #{MAXLO}
  LDA $03F0
  SBC #{MAXHI}
  BCC .rts
  LDA #{MAXLO}
  STA $03D8
  LDA #{MAXHI}
  STA $03F0
.rts:
  RTS
Quote_BoosterEnd:
  warnpc $A000
