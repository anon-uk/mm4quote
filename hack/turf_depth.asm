; Preview only. Scoped by stage ID, with no special boss input mode.
; MM4 sees floor-relative Y during terrain checks.
arch nes.cpu
header
banksize $2000

define DEPTH $7FF5             ; signed pixels, positive toward the viewer
define SUBDEPTH $7FF6
define MOVING $7FF7
define LOWER $7FF8
define UPPER $7FF9

bank $3C
org $80E0
  JMP Turf_Player
org $8214
  JMP Turf_WalkPose
org $82A9
  JSR Turf_Fire
org $834B
  JSR Turf_Fire

; The two retired weapon bodies are free after their RTS entry points.
org $8E9E
Turf_Player:
  LDA $22
  BEQ .stage
.native:
  JSR $948C
  JMP $80E3
.stage:
  LDA $30
  CMP #3
  BCC .move
  CMP #6
  BEQ .move
  STX {DEPTH}
  STX {SUBDEPTH}
  JMP Turf_Enter
.move:
  LDA $0378
  SEC
  SBC {DEPTH}
  STA $0378
  LDA $F6
  PHA
  LDA #$20
  STA $F6
  JSR $FF37
  JSR Turf_Step
  PLA
  STA $F6
  JSR $FF37
  LDX #0
  JSR $948C
  JSR $80E3
  LDA $30
  CMP #3
  BEQ .ladder
  CMP #4
  BEQ .ladder
  JMP Turf_Project
.ladder:
  JMP Turf_Climb
Turf_WalkPose:
  LDA $22
  BNE .normal
  LDA $16
  AND #3
  BNE .normal
  LDA {MOVING}
  BEQ .normal
  ; Keep the current walk cycle, including its shooting variant.
  LDA #4
  CLC
  ADC $33
  JMP $829E
.normal:
  LDA $0558
  JMP $8217
  warnpc $8F16

org $8F18
Turf_Project:
  LDA $0378
  CLC
  ADC {DEPTH}
  STA $0378
  RTS

Turf_Fire:
  LDA $22
  BEQ +
  JMP $8CBD
+
  ; Spawn at the visible muzzle. Ladder acquisition immediately after
  ; firing still needs the floor-relative player position.
  LDA $16
  AND #3
  BEQ +
  STA $0420
  JSR $F4F6                    ; face the pressed direction even during wind-up
+
  JSR Turf_Project
  JSR $8CBD
  LDA $0378
  SEC
  SBC {DEPTH}
  STA $0378
  RTS
Turf_Climb:
  JSR Turf_Project
  LDA #0
  STA {DEPTH}
  STA {SUBDEPTH}
  RTS

Turf_Enter:
  JSR $948C
  JSR $80E3
  LDA $30
  BNE .done
  LDA $2B
  AND #15
  BNE .done
  LDA #$E0
  STA {DEPTH}
  JMP Turf_Project
.done:
  RTS
  warnpc $8F97

; Only four of the 32 screen layouts are used in this preview.
bank $20
org $AD00
Turf_Step:
  LDA #0
  STA {MOVING}
  LDA $30
  BNE .done
  LDA $7FC0
  CMP #8                       ; Balloon steering owns both axes
  BEQ .done
  LDA $14
  BMI .done                    ; A and Down+A retain jump and slide
  LDA $16
  AND #$0C
  BEQ .done
  CMP #$0C
  BEQ .done
  ; At the ladder, let the native climb begin on this frame.
  LDA $0330
  AND #$F0
  CMP #$C0
  BNE .walk
  LDA $0348
  CMP #2
  BNE .top
  LDA $16
  AND #8
  BNE .done
.top:
  LDA $0348
  CMP #3
  BNE .walk
  LDA $16
  AND #4
  BNE .done
.walk:
  ; Bias the signed offset by 128 for unsigned clipping.
  LDA #80                      ; street feet Y=144..192
  STA {LOWER}
  LDA #128
  STA {UPPER}
  LDA $2B
  AND #15
  BEQ .advance
  LDA #104                     ; narrow rooftop, feet Y=168..192
  STA {LOWER}
  LDA #128
  STA {UPPER}
.advance:
  ; DDII bank 02 $8240/$9E4B/$9F02. Speed 4 yields $FF/256
  ; cardinally and $B5/256 diagonally. MM4 owns horizontal speed.
  LDY #$FF
  LDA $16
  AND #3
  BEQ +
  LDY #$B5
+
  LDA $16
  AND #8
  BNE .up
  TYA
  CLC
  ADC {SUBDEPTH}
  STA {SUBDEPTH}
  LDA {DEPTH}
  ADC #128
  CMP {UPPER}
  BCC .store
  LDA {UPPER}
  JMP .store
.done:
  RTS
.up:
  STY $00
  LDA {SUBDEPTH}
  SEC
  SBC $00
  STA {SUBDEPTH}
  LDA {DEPTH}
  SBC #128
  CMP {LOWER}
  BCS .store
  LDA {LOWER}
.store:
  EOR #128
  CMP {DEPTH}
  BEQ .done
  STA {DEPTH}
  INC {MOVING}
  RTS
  warnpc $B100
