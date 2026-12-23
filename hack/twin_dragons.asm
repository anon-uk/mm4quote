; Doctor 1. Replace the giant Met's controller, retaining its native
; fortress defeat. The two heads trade the damageable slot at each half turn.
bank $3A
org $8659
  db $56
org $8729
  db Twins_Init
org $87F9
  db Twins_Init>>8
org $84B9
  db 4
bank $49
org $9EA6
  db 4
bank $3F
org $E0A0
  db $5D

bank $56
org $A800
Twins_Init:
  LDA $22
  CMP #13
  BNE +
  JMP RedOgre_Init
+
  LDA #$90
  STA $0528,x
  JSR $FD9C
  CMP #9
  BNE .wait
  LDA #$8F
  STA $0132
  LDA #0
  STA $BF
  STA $0408,x
  STA $0468,x
  STA $0480,x
  LDA #Twins_Fill
  STA $0588,x
  LDA #Twins_Fill>>8
  STA $05A0,x
  LDA #$70
  JSR {Obj_SetAnim}
  LDA #$70
  STA $0C
  LDA #0
  STA $0D
  LDA #$A6
  JSR Misery_New
  BCS .wait
  TYA
  STA $0498,x
  LDA #Twins_Partner
  STA $0588,y
  LDA #Twins_Partner>>8
  STA $05A0,y
  JMP Twins_Place
.wait:
  RTS

Twins_Partner:
  LDA $0317
  CMP #$A6
  BEQ +
  JMP {Obj_Kill}
+
  RTS

Twins_Fill:
  LDA $95
  AND #3
  BNE .done
  LDA #$29
  JSR Sound_Play
  INC $BF
  LDA $BF
  CMP #{QBOSS_MAX}
  BNE .done
  LDA #0
  STA $30
  LDA #Twins_Tick
  STA $0588,x
  LDA #Twins_Tick>>8
  STA $05A0,x
  LDY $0498,x
  LDA #$81
  STA $0408,y
.done:
  RTS

; BossTwinD.cpp: opposite elliptical orbits, mouth telegraph and
; interruptible aimed fire. One half-turn lasts 128 frames.
Twins_Tick:
  INC $0468,x
  LDA $0468,x
  AND #$7F
  STA $0468,x
  JSR Twins_Place
  LDA $0468,x
  BNE .opening
  STA $0480,x
  LDA #$81
  STA $0408,x
  LDA #$70
  JMP {Obj_SetAnim}
.opening:
  CMP #12
  BNE +
  LDA #$73
  JMP {Obj_SetAnim}
+
  CMP #18
  BNE .attack
  LDA #$C1
  STA $0408,x
  LDA #$71
  JMP {Obj_SetAnim}
.attack:
  BCC .done
  LDA $0480,x
  BNE .done
  LDA $05B8,x
  AND #$7F
  BEQ .fire
  INC $0480,x
  LDA #$72
  JMP {Obj_SetAnim}
.fire:
  LDA $0468,x
  CMP #68
  BEQ .shot
  CMP #80
  BEQ .shot
  CMP #92
  BNE .done
.shot:
  LDA #$74
  STA $0C
  LDA #$8F
  STA $0D
  LDA #$A6
  JSR Misery_New
  BCS .done
  LDA #Orb_Tick
  STA $0588,y
  LDA #Orb_Tick>>8
  STA $05A0,y
  LDA $0420,x
  CMP #1
  BEQ +
  LDA $0330,x
  SEC
  SBC #14
  STA $0330,y
  LDA $0348,x
  SBC #0
  JMP .page
+
  LDA $0330,x
  CLC
  ADC #14
  STA $0330,y
  LDA $0348,x
  ADC #0
.page:
  STA $0348,y
  LDA #0
  STA $0D
  LDA #3
  STA $0E
  JMP Misery_Aim
.done:
  RTS

Twins_Place:
  LDY $0468,x
  JSR Twins_Head
  LDY $0498,x
  LDA $0468,x
  ORA #$80
  PHA
  TXA
  PHA
  TYA
  TAX
  PLA
  STA $0E
  PLA
  TAY
  JSR Twins_Head
  LDX $0E
  RTS
  warnpc $A960                  ; RedOgre_Init starts here

; The orbit tables occupy $AC00-$ADFF. Do not fall through into the
; next boss after updating a head. Both calls must return to Twins_Place.
org $AE00
Twins_Head:
  LDA $AC00,y
  STA $0330,x
  LDA $AD00,y
  STA $0378,x
  JSR $F4DC
  JMP $F4F6
  warnpc $B000                  ; Straight Ahead page 0
