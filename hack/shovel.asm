; Shovel Knight AI prototype: native Drill slot, HP, damage and defeat pipeline.
; Native graphics/contact box remain temporary until the approved art is packed.
; Local state lives in this boss object's unused fields, never song battery RAM.
; $0480 state, $0468 timer, $0498 locked X, $04B0 arena ground Y,
; $04C8 remaining bounce, $04F8 intro-ready. Flat, unchanged Drill boss arena.
bank $3A
org $8631                       ; object $7E AI bank
  db $4D
org $8701                       ; initial pointer low/high tables
  db Shovel_Init
org $87D1
  db Shovel_Init>>8

bank $4D
org $A000
Shovel_Init:
  LDA #$B8                      ; native Drill room graphics request
  STA $EF
  LDA #Shovel_Tick
  STA $0588,x
  LDA #Shovel_Tick>>8
  STA $05A0,x
  LDA $0378,x
  STA $04B0,x
  LDA #$00
  STA $0480,x
  STA $04C8,x
  STA $04F8,x
  STA $0318,x
  STA $0360,x
  LDA #60
  STA $0468,x
  JSR Shovel_Face
  LDA #$2A
  JMP Obj_SetAnim

Shovel_Tick:
  LDA $04F8,x
  BNE .ready
  LDA $BF
  AND #$1F
  CMP #28
  BEQ .arm
  RTS
.arm:
  INC $04F8,x                   ; only the intro waits; damage never freezes AI
.ready:
  LDA $0480,x
  CMP #$05
  BEQ .air
  CMP #$00
  BEQ .walk
  CMP #$08
  BEQ .dash
  JMP .timer
.air:
  JMP Shovel_Air
.walk:
  LDA #$00
  STA $03A8,x
  LDA #$01
  STA $03C0,x
  JSR Shovel_MoveX
  JMP .timer
.dash:
  LDA #$80
  STA $03A8,x
  LDA #$02
  STA $03C0,x
  JSR Shovel_MoveX
.timer:
  DEC $0468,x
  BEQ .next
  RTS
.next:
  LDY $0480,x
  LDA Shovel_NextLo,y
  STA $00
  LDA Shovel_NextHi,y
  STA $01
  JMP ($0000)

; 0 walk -> 1 swing tell -> 2 swing -> 3 recover -> 4 drop tell -> 5 air
; -> 6 landing recovery -> 7 dash tell -> 8 dash -> 9 recover -> walk.
; 10 is the second-bounce tell; state 5 lands explicitly, never via this table.
Shovel_NextLo:
  db Shovel_SwingTell,Shovel_Swing,Shovel_SwingRecover,Shovel_DropTell,Shovel_Launch,Shovel_Land,Shovel_DashTell,Shovel_Dash,Shovel_DashRecover,Shovel_Walk,Shovel_Launch
Shovel_NextHi:
  db Shovel_SwingTell>>8,Shovel_Swing>>8,Shovel_SwingRecover>>8,Shovel_DropTell>>8,Shovel_Launch>>8,Shovel_Land>>8,Shovel_DashTell>>8,Shovel_Dash>>8,Shovel_DashRecover>>8,Shovel_Walk>>8,Shovel_Launch>>8
Shovel_SwingTell:
  LDA #1
  LDY #24
  JMP Shovel_State
Shovel_Swing:
  LDA #$30                      ; temporary native Drill animation
  JSR Shovel_Anim
  LDA #2
  LDY #12
  JMP Shovel_State
Shovel_SwingRecover:
  LDA #$2A
  JSR Shovel_Anim
  LDA #3
  LDY #30
  JMP Shovel_State
Shovel_DropTell:
  LDA #0
  STA $04C8,x
  LDA $0450,x
  CMP #14
  BCS .one
  INC $04C8,x
.one:
  JSR Shovel_Face
  LDA #4
  LDY #24
  JMP Shovel_State
Shovel_Launch:
  JSR Shovel_Face
  LDA $0330                     ; target is locked at takeoff, no descent homing
  CMP #32
  BCS .right
  LDA #32
.right:
  CMP #224
  BCC .target
  LDA #224
.target:
  STA $0498,x
  LDA #$C0                      ; 3.75 px/f upward, gravity .125 px/f^2
  STA $03D8,x
  LDA #3
  STA $03F0,x
  LDA #0
  STA $0360,x
  LDA #$40
  STA $03A8,x
  LDA #1
  STA $03C0,x
  LDA #$2C
  JSR Shovel_Anim
  LDA #5
  STA $0480,x
  RTS
Shovel_Air:
  ; Stop horizontal travel on reaching the locked target; keep facing fixed.
  LDA $0420,x
  AND #1
  BEQ .left
  LDA $0330,x
  CMP $0498,x
  BCS .vertical
  JSR Shovel_MoveX
  JMP .vertical
.left:
  LDA $0330,x
  CMP $0498,x
  BCC .vertical
  BEQ .vertical
  JSR Shovel_MoveX
.vertical:
  LDA $03F0,x
  BPL .move
  LDA #$80                      ; readable fixed-speed downward shovel drop
  STA $03D8,x
  LDA #$FD
  STA $03F0,x
  LDA #$2D
  JSR Shovel_Anim
.move:
  LDA $0360,x
  SEC
  SBC $03D8,x
  STA $0360,x
  LDA $0378,x
  SBC $03F0,x
  STA $0378,x
  LDA $03D8,x
  SEC
  SBC #$20
  STA $03D8,x
  LDA $03F0,x
  SBC #0
  STA $03F0,x
  BPL .rts
  LDA $0378,x
  CMP $04B0,x
  BCS Shovel_Land
.rts:
  RTS
Shovel_Land:
  LDA $04B0,x
  STA $0378,x
  LDA #0
  STA $03D8,x
  STA $03F0,x
  STA $0360,x
  LDA #$2A
  JSR Shovel_Anim
  LDA $04C8,x
  BEQ .recover
  DEC $04C8,x
  LDA #10
  LDY #12
  JMP Shovel_State
.recover:
  LDA #6
  LDY #36
  JMP Shovel_State
Shovel_DashTell:
  JSR Shovel_Face
  LDA #7
  LDY #24
  JMP Shovel_State
Shovel_Dash:
  LDA #8
  LDY #52
  JMP Shovel_State
Shovel_DashRecover:
  LDA #9
  LDY #36
  JMP Shovel_State
Shovel_Walk:
  JSR Shovel_Face
  LDA #0
  LDY #60
Shovel_State:
  STA $0480,x
  TYA
  STA $0468,x
  RTS
Shovel_Face:
  JSR $F4DC
  JMP $F4F6
Shovel_Anim:
  CMP $0558,x
  BEQ .same
  JMP Obj_SetAnim
.same:
  RTS
Shovel_MoveX:
  LDA $0420,x
  AND #1
  BEQ .left
  LDA $0318,x
  CLC
  ADC $03A8,x
  STA $0318,x
  LDA $0330,x
  ADC $03C0,x
  BCS .rightwall
  CMP #232
  BCC .store
.rightwall:
  LDA #232
  BNE .store
.left:
  LDA $0318,x
  SEC
  SBC $03A8,x
  STA $0318,x
  LDA $0330,x
  SBC $03C0,x
  BCC .leftwall
  CMP #24
  BCS .store
.leftwall:
  LDA #24
.store:
  STA $0330,x
  RTS
Shovel_CodeEnd:
  warnpc $B800
