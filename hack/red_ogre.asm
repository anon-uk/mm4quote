; Doctor 2 Boss: Red Demon / Red Ogre (1-to-1 port of CSE2 ActNpc276 & ActNpc277).
; Uses bank $56 free space after Twin Dragons, sharing slot $A6 ($6C) via $22 == 13.
; State RAM per boss slot X:
;   $0468,x = act_no (10, 11, 20, 21, 22)
;   $0480,x = act_wait
;   $0498,x = vy_hi (signed 8.8 px/frame, -3.0 = $FD00, max +3.0 = $0300)
;   $04B0,x = vy_lo (gravity +$10 = 0x20/0x200 = +0.0625 px/f^2)
;   $04C8,x = vx_dir (0, +1, or $FF -> +/-0.5 px/f = 0x100/0x200)
;   $04E0,x = y_sub (fractional Y accumulator)
bank $56
org $A960

RedOgre_Init:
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
  STA $0498,x
  STA $04B0,x
  STA $04C8,x
  STA $04E0,x
  STA $0510,x
  STA $04F8,x
  LDA #192
  STA $0330,x
  LDA #172
  STA $0378,x
  LDA #RedOgre_Fill
  STA $0588,x
  LDA #RedOgre_Fill>>8
  STA $05A0,x
  LDA #{PAGES_OGRE}
  JSR $7106                     ; Page_Load
  LDA #$75
  JMP {Obj_SetAnim}
.wait:
  RTS

RedOgre_Fill:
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
  LDA #10
  STA $0468,x
  LDA #$C1
  STA $0408,x
  LDA #RedOgre_Tick
  STA $0588,x
  LDA #RedOgre_Tick>>8
  STA $05A0,x
.done:
  RTS

; CSE2 NpcAct260.cpp ActNpc276: 3-shot burst -> crouch -> leap + 3-shot mid-air burst -> land.
; Run physics and attack counters together on five of every six NTSC frames.
RedOgre_Tick:
  JSR OgreClock
  BNE +
  RTS
+
  ; Face Mega Man (npc->x < gMC.x -> right (1), else left (0)).
  LDA $0330,x
  CMP $0330
  LDA #0
  BCS +
  LDA #1
+
  STA $0420,x
  JSR $F4F6

  LDA $0468,x
  CMP #10
  BEQ .s10
  CMP #11
  BEQ .s11
  CMP #20
  BNE .chk21
  JMP .s20
.chk21:
  CMP #21
  BNE .go22
  JMP .s21
.go22:
  JMP .s22

.s10:
  LDA #11
  STA $0468,x
  LDA #0
  STA $0480,x
  STA $04C8,x
  LDA #$78
  JSR {Obj_SetAnim}
  JMP .phys

.s11:
  INC $0480,x
  LDA $0480,x
  CMP #30
  BEQ .s11_fire
  CMP #40
  BEQ .s11_fire
  CMP #50
  BEQ .s11_fire
  CMP #34
  BEQ .s11_aim
  CMP #44
  BEQ .s11_aim
  CMP #54
  BEQ .s11_aim
  CMP #61
  BCS .s11_next
  JMP .phys
.s11_next:
  LDA #20
  STA $0468,x
  LDA #0
  STA $0480,x
  LDA #$77
  JSR {Obj_SetAnim}
  JMP .phys
.s11_fire:
  LDA #$79
  JSR {Obj_SetAnim}
  LDA #0
  STA $0F
  JSR RedOgre_Shot
  JMP .phys
.s11_aim:
  LDA #$78
  JSR {Obj_SetAnim}
  JMP .phys

.s20:
  INC $0480,x
  LDA $0480,x
  CMP #21
  BCS .s20_next
  JMP .phys
.s20_next:
  LDA #21
  STA $0468,x
  LDA #0
  STA $0480,x
  STA $04B0,x
  LDA #$FD                     ; -3.0 px/f (-0x5FF / 0x200)
  STA $0498,x
  LDA $0420,x
  BNE .vx_right
  LDA #$FF                     ; -0.5 px/f
  BNE .vx_set
.vx_right:
  LDA #1                       ; +0.5 px/f
.vx_set:
  STA $04C8,x
  LDA #$7A
  JSR {Obj_SetAnim}
  JMP .phys

.s21:
  INC $0480,x
  LDA $0480,x
  CMP #30
  BEQ .s21_fire
  CMP #40
  BEQ .s21_fire
  CMP #50
  BEQ .s21_fire
  CMP #34
  BEQ .s21_jump
  CMP #44
  BEQ .s21_jump
  CMP #54
  BEQ .s21_fall
  JMP .phys
.s21_fall:
  LDA #$7C                     ; falling pose (act_wait > 53)
  JSR {Obj_SetAnim}
  JMP .phys
.s21_fire:
  LDA #$7B
  JSR {Obj_SetAnim}
  LDA #$F6                     ; y - 10 px (10 * 0x200)
  STA $0F
  JSR RedOgre_Shot
  JMP .phys
.s21_jump:
  LDA #$7A
  JSR {Obj_SetAnim}
  JMP .phys

.s22:
  LDA #0
  STA $04C8,x
  INC $0480,x
  LDA $0480,x
  CMP #23
  BCC .phys
  LDA #10
  STA $0468,x
  LDA #0
  STA $0480,x

.phys:
  ; Horizontal movement: +/-0.5 px/f (step 1 px on even simulation ticks), clamped to arena [28, 228].
  LDA $04C8,x
  BEQ .gravity
  INC $04F8,x
  LDA $04F8,x
  AND #1
  BNE .gravity
  LDA $0330,x
  CLC
  ADC $04C8,x
  CMP #28
  BCC .gravity
  CMP #229
  BCS .gravity
  STA $0330,x

.gravity:
  ; Gravity: vy += $0010 (0x20 / 0x200), clamp <= $0300.
  LDA $04B0,x
  CLC
  ADC #$10
  STA $04B0,x
  LDA $0498,x
  ADC #0
  BMI .vok
  CMP #3
  BCC .vok
  LDA #3
  STA $0498,x
  LDA #0
  STA $04B0,x
  BEQ .move_y
.vok:
  STA $0498,x

.move_y:
  LDA $04E0,x
  CLC
  ADC $04B0,x
  STA $04E0,x
  LDA $0378,x
  ADC $0498,x
  CMP #172
  BCC .set_y
  ; Landed on arena floor (row 12 = 192, center = 172).
  LDA #172
  STA $0378,x
  LDA #0
  STA $0498,x
  STA $04B0,x
  STA $04E0,x
  LDA $0468,x
  CMP #21
  BNE .done
  LDA #22
  STA $0468,x
  LDA #0
  STA $0480,x
  STA $04C8,x
  LDA #$77
  JSR {Obj_SetAnim}
  LDA #$2B                     ; landing thud SFX
  JMP Sound_Play
.set_y:
  STA $0378,x
.done:
  RTS

; Spawn ActNpc277 aimed at Mega Man at 2.0 px/f (GetSin/Cos * 4 / 0x200).
RedOgre_Shot:
  LDA #$7E
  STA $0C
  LDA #$8F
  STA $0D
  LDA #$A6
  JSR Misery_New
  BCS .sret
  LDA #0
  STA $0510,y
  LDA #OgreBlade
  STA $0588,y
  LDA #OgreBlade>>8
  STA $05A0,y
  LDA $0330,x
  STA $0330,y
  LDA $0378,x
  CLC
  ADC $0F
  STA $0378,y
  LDA #0
  STA $0D
  LDA #2
  STA $0E
  JSR Misery_Aim
  LDA #$24
  JMP Sound_Play
.sret:
  RTS
OgreClock:
  INC $0510,x
  LDA $0510,x
  CMP #6
  BCC +
  LDA #0
  STA $0510,x
+
  RTS

; ActNpc277 vanishes on impact with the arena, including the floor.
OgreBlade:
  JSR OgreClock
  BEQ .done
  JSR Proj_Move
  BCS .hit
  LDA $0330,x
  CMP #20
  BCC .hit
  CMP #236
  BCS .hit
  LDA $0378,x
  CMP #188
  BCC .done
.hit:
  JMP {Obj_Kill}
.done:
  RTS
  warnpc $AC00
