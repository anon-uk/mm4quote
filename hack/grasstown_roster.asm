; Additional CSE2 Grasstown actors. Map IDs share stage2's types but the stage1
; dispatcher selects these routines, preserving Shovel-stage actor behavior.
; 20 Mannan,21 Jelly,22 Kulala,30 hanging bat,32 Mannan projectile (not map-spawned).
bank $5C
; $8800 weather entry aliases physical $A800 when mapped for AI.
; Leave $A800-$A8FF reserved; the roster body begins after that entry.
org $A900
Weed_MannanInit:
  LDA #Weed_MannanTick
  STA $0588,x
  LDA #Weed_MannanTick>>8
  STA $05A0,x
  LDA #12
  STA $0450,x
  STA $0498,x
  LDA #0
  STA $0468,x
  STA $0510,x
  STA $03A8,x
  STA $03C0,x
  STA $03D8,x
  STA $03F0,x
  JSR $F4DC
  JSR $F4F6
  LDA #$DB
  STA $0408,x
  LDA #$15
  JMP $F446
Weed_MannanTick:
  ; Source Mannan retaliates when struck; it does not aim/fire on a timer.
  LDA $0450,x
  CMP $0498,x
  BEQ .timer
  STA $0498,x
  JSR $FB6C
  BCS .tell
  LDA #$7B
  STA $0300,y
  LDA #1
  STA $0450,y
  LDA #$81
  STA $0408,y
  LDA #$90
  STA $0528,y
  LDA #$32
  JSR $F452
  LDA $0420,x
  STA $0420,y
  LDA $0378,y
  CLC
  ADC #8
  STA $0378,y
.tell:
  LDA #24
  STA $0468,x
  LDA #$16
  JMP $F446
.timer:
  LDA $0468,x
  BEQ .done
  DEC $0468,x
  BNE .done
  LDA #$15
  JMP $F446
.done:
  RTS
Weed_MannanShotInit:
  LDA #Weed_MannanShotTick
  STA $0588,x
  LDA #Weed_MannanShotTick>>8
  STA $05A0,x
  LDA #0
  STA $03A8,x
  STA $03C0,x
  LDA #120
  STA $0468,x
  LDA #$18
  JSR $F446
  JMP $F4F6
Weed_MannanShotTick:
  LDA $03C0,x
  CMP #3
  BCS .move
  LDA $03A8,x
  CLC
  ADC #14                     ; CS acceleration $20 at50Hz -> NES 8.8
  STA $03A8,x
  LDA $03C0,x
  ADC #0
  STA $03C0,x
.move:
  JSR $F413
  DEC $0468,x
  BNE .done
  JMP $DC00
.done:
  RTS

Weed_JellyInit:
  LDA #Weed_JellyTick
  STA $0588,x
  LDA #Weed_JellyTick>>8
  STA $05A0,x
  LDA #4
  STA $0450,x
  JSR Weed_FloatInit
  LDA #$12
  JMP $F446
Weed_FloatInit:
  LDA $0330,x
  STA $0498,x
  LDA $0348,x
  STA $04B0,x
  LDA $0378,x
  STA $04C8,x
  LDA #0
  STA $0480,x
  STA $0510,x
  STA $03A8,x
  STA $03C0,x
  STA $03D8,x
  STA $03F0,x
  LDA #12
  STA $0468,x
  JSR $F4DC
  JMP $F4F6
Weed_JellyTick:
  LDA $0480,x
  BNE .pulse
  DEC $0468,x
  BNE .move
  INC $0480,x
  LDA #18
  STA $0468,x
  LDA #$13
  JSR $F446
  JMP .move
.pulse:
  CMP #1
  BNE .drift
  DEC $0468,x
  BNE .move
  INC $0480,x
  LDA #$80
  STA $03D8,x
  LDA #1
  STA $03F0,x
  LDA #$60
  STA $03A8,x
  LDA #$14
  JSR $F446
  JMP .move
.drift:
  LDA $0378,x
  CMP $04C8,x
  BCC .move
  LDA $03F0,x
  BPL .move
  LDA #0
  STA $0480,x
  LDA #12
  STA $0468,x
  ; Drift toward its saved X, not toward Quote (CSE2 ActNpc095).
  LDA $0330,x
  CMP $0498,x
  LDA $0348,x
  SBC $04B0,x
  LDA #1
  BCC +
  LDA #2
+
  STA $0420,x
  JSR $F4F6
  LDA #$12
  JSR $F446
.move:
  LDA #$10
  JMP Weed_FloatMove
Weed_FloatMove:
  STA $00
  LDA $99
  PHA
  LDA $00
  STA $99
  LDY #$0E
  LDA $0510,x
  BEQ +
  LDY #$0A
+
  JSR $F0F8
  BCC .wall
  LDA #2
  STA $03F0,x
  LDA #0
  STA $03D8,x
.wall:
  LDY #$22
  JSR $F3ED
  BCC .done
  JSR $F6AB
.done:
  PLA
  STA $99
  RTS

Weed_KulalaInit:
  LDA #Weed_KulalaTick
  STA $0588,x
  LDA #Weed_KulalaTick>>8
  STA $05A0,x
  LDA #31
  STA $0450,x
  STA $04F8,x
  JSR Weed_FloatInit
  LDA #1
  STA $0510,x
  LDA #$E2                    ; native broad box for the48x24 body
  STA $0408,x
  LDA #$19
  JMP $F446
Weed_KulalaTick:
  LDA $0450,x
  CMP $04F8,x
  BEQ .state
  STA $04F8,x
  LDA $0480,x
  BNE .hurt
  LDA #1
  STA $0480,x
  LDA #48                     ; CSE2 wake/contract40 updates ->48 NES updates
  STA $0468,x
  LDA #$1A
  JMP $F446
.hurt:
  LDA #4
  STA $0480,x
  LDA #24
  STA $0468,x
  LDA #$A2                    ; retreat shell, contact stays; not shootable
  STA $0408,x
  LDA #$19
  JSR $F446
.state:
  LDA $0480,x
  BNE +
  RTS
+
  CMP #1
  BEQ .wait
  CMP #2
  BEQ .contract
  CMP #3
  BEQ .rise
  DEC $0468,x
  BNE .move
  LDA #$E2
  STA $0408,x
  JMP .reset
.wait:
  DEC $0468,x
  BNE .move
  LDA #2
  STA $0480,x
  LDA #18
  STA $0468,x
  LDA #$1B
  JSR $F446
  JMP .move
.contract:
  DEC $0468,x
  BNE .move
  LDA #3
  STA $0480,x
  LDA #24
  STA $0468,x
  LDA #$1C
  JSR $F446
.rise:
  LDA #$1C
  STA $03D8,x
  LDA #1
  STA $03F0,x
  DEC $0468,x
  BNE .move
.reset:
  LDA #1
  STA $0480,x
  LDA #48
  STA $0468,x
  LDA #$1A
  JSR $F446
.move:
  INC $04E0,x
  LDA $04E0,x
  AND #$3F
  BNE +
  JSR $F4DC
  JSR $F4F6
+
  LDA #$80
  STA $03A8,x
  LDA $0378,x
  CMP #56
  BCS +
  LDA #56
  STA $0378,x
  LDA #$FE
  STA $03F0,x
+
  LDA #8
  JSR Weed_FloatMove
  ; This source-size miniboss occupies the upper pocket of native room3.
  ; Keep it out of the solid right wall below y96 and inside this screen.
  LDA $0378,x
  CMP #56
  BCS +
  LDA #56
  STA $0378,x
+
  CMP #85
  BCC +
  LDA #84
  STA $0378,x
+
  LDA $0330,x
  CMP #88
  BCS +
  LDA #88
  STA $0330,x
  LDA #1
  STA $0420,x
+
  LDA $0330,x
  CMP #201
  BCC .done
  LDA #200
  STA $0330,x
  LDA #2
  STA $0420,x
.done:
  RTS

Weed_HangInit:
  JSR Weed_FloatInit
  LDA #Weed_HangTick
  STA $0588,x
  LDA #Weed_HangTick>>8
  STA $05A0,x
  LDA #4
  STA $0450,x
  LDA #$C1
  STA $0408,x
  LDA #$10
  JMP $F446
Weed_HangTick:
  LDA $0480,x
  BNE .chase
  JSR $F6E6
  CMP #96
  BCS .done
  LDA $0378
  SEC
  SBC $0378,x
  BCC .done
  CMP #144
  BCS .done
  INC $0480,x
  LDA #$11
  JSR $F446
.chase:
  JSR $F4DC
  JSR $F4F6
  LDA #$80
  STA $03A8,x
  LDA $0378,x
  CMP $0378
  BCS .up
  LDA #$FF
  BNE .vertical
.up:
  LDA #1
.vertical:
  STA $03F0,x
  LDA #0
  STA $03D8,x
  JSR Weed_FloatMove
.done:
  RTS
Weed_RosterEnd:
  warnpc $B800
