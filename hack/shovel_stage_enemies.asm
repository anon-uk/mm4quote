; Shovel stage actors share ordinary enemy types7A/7B and sprite bank5D with
; Grasstown; init dispatch is stage-local. Enemy death/drop paths stay native.
incsrc ../hack/gen/shovel_enemies.asm
bank $38
org $8209
  db $90,$90,$90
org $820D
  db $90
org $8299
  db $7A,$7A,$7B
org $829D
  db $7A
org $8329
  db $C1,$C1,$CB
org $832D
  db $CB
org $83B9
  db $20,$21,$30
org $83BD
  db $22
org $8449
  db 4,3,3
org $844D
  db 8
org $84D9
  db 0,0,0
org $84DD
  db 0

bank $5C
org Weed_CodeEnd
Plains_GroundInit:
  LDA #Plains_GroundTick
  STA $0588,x
  LDA #Plains_GroundTick>>8
  STA $05A0,x
  LDA $0558,x
  SEC
  SBC #$20
  STA $0510,x
  LDA #0
  STA $0480,x
  STA $03D8,x
  STA $03F0,x
  STA $03C0,x
  LDA #$80
  STA $03A8,x
  LDA #$C1
  STA $0408,x
  LDA #48
  STA $0468,x
  JSR $F4DC
  JMP $F4F6
Plains_GroundTick:
  LDA $0510,x
  BEQ .walk
  CMP #1
  BEQ .slime
  JMP Plains_Bone
.walk:
  JMP Plains_Move
.slime:
  LDA $0480,x
  BNE .air
  LDA #0
  STA $03A8,x
  STA $03C0,x
  JSR Plains_Move
  LDA $0468,x
  BEQ .hop
  DEC $0468,x
  RTS
.hop:
  JSR $F4DC
  JSR $F4F6
  LDA #$80
  STA $03A8,x
  LDA #3
  STA $03F0,x
  LDA #0
  STA $03D8,x
  INC $0480,x
  LDA #$23
  JMP $F446
.air:
  JSR Plains_Move
  LDA $04F8,x
  BEQ .done
  LDA $03F0,x
  BPL .done
  LDA #0
  STA $0480,x
  STA $03A8,x
  LDA #48
  STA $0468,x
  LDA #$21
  JMP $F446
.done:
  RTS

Plains_Bone:
  LDA $0480,x
  BEQ .walk
  CMP #4
  BNE +
  JMP .air
+
  LDA #0
  STA $03A8,x
  JSR Plains_Move
  DEC $0468,x
  BEQ +
  RTS
+
  INC $0480,x
  LDA $0480,x
  CMP #2
  BEQ .slash
  CMP #3
  BEQ .recover
  LDA #0
  STA $0480,x
  LDA #$22
  JMP $F446
.slash:
  LDA #12
  STA $0468,x
  LDA #$C2
  STA $0408,x
  LDA #$24
  JMP $F446
.recover:
  LDA #24
  STA $0468,x
  LDA #$C1
  STA $0408,x
  LDA #$22
  JMP $F446
.walk:
  JSR $F4DC
  JSR $F4F6
  LDA #$C0
  STA $03A8,x
  JSR Plains_Move
  LDA $04E0,x
  BEQ .range
  LDA #4
  STA $0480,x
  LDA #3
  STA $03F0,x
  LDA #0
  STA $03D8,x
  LDA #$25
  JMP $F446
.range:
  JSR $F6D7
  CMP #40
  BCS .done
  JSR $F6E6
  CMP #22
  BCS .done
  JSR $F4DC
  JSR $F4F6
  LDA #1
  STA $0480,x
  LDA #16
  STA $0468,x
  LDA #$26                     ; raised-sword tell, then actual swing in state2
  JMP $F446
.done:
  RTS
.air:
  JSR Plains_Move
  LDA $04F8,x
  BEQ .done
  LDA $03F0,x
  BPL .done
  LDA #0
  STA $0480,x
  LDA #$22
  JMP $F446

Plains_Move:
  LDA $99
  PHA
  LDA #$40
  STA $99
  LDY #$0E
  LDA $0510,x
  CMP #2
  BCC +
  LDY #$0A
+
  JSR $F0F8
  LDA #0
  ADC #0
  STA $04F8,x
  LDY #$22
  JSR $F3ED
  LDA #0
  ADC #0
  STA $04E0,x
  BEQ +
  JSR $F6AB
+
  PLA
  STA $99
  RTS

Plains_DiveInit:
  LDA #Plains_DiveTick
  STA $0588,x
  LDA #Plains_DiveTick>>8
  STA $05A0,x
  LDA $0330,x
  STA $0498,x
  LDA $0348,x
  STA $04B0,x
  LDA $0378,x
  STA $04C8,x
  LDA #0
  STA $0480,x
  STA $04E0,x
  STA $03A8,x
  STA $03C0,x
  STA $03D8,x
  STA $03F0,x
  LDA #3
  STA $0510,x
  LDA #60
  STA $0468,x
  RTS
Plains_DiveTick:
  LDA $0480,x
  BEQ .hover
  CMP #1
  BEQ .tell
  CMP #2
  BEQ .dive
  JMP Plains_DiveReturn
.hover:
  INC $04E0,x
  LDA $04E0,x
  LSR
  LSR
  AND #$1F
  TAY
  LDA Weed_BatWave,y
  CMP #$80
  ROR
  CLC
  ADC $04C8,x
  STA $0378,x
  LDA $0468,x
  BEQ .range
  DEC $0468,x
  RTS
.range:
  JSR $F6E6
  CMP #96
  BCS .done
  LDA $0378
  SEC
  SBC $0378,x
  BCC .done
  CMP #120
  BCS .done
  JSR $F4DC
  JSR $F4F6
  INC $0480,x
  LDA #16
  STA $0468,x
.done:
  RTS
.tell:
  DEC $0468,x
  BNE .done
  INC $0480,x
  LDA #$80
  STA $03A8,x
  LDA #1
  STA $03C0,x
  LDA #$FE
  STA $03F0,x
  LDA #0
  STA $03D8,x
  LDA #48
  STA $0468,x
  LDA #$31
  JMP $F446
.dive:
  JSR Plains_Move
  LDA $04F8,x
  BNE .return
  DEC $0468,x
  BNE .done
.return:
  LDA #3
  STA $0480,x
  LDA #$30
  JMP $F446
Plains_DiveReturn:
  LDA $0378,x
  CMP $04C8,x
  BEQ .x
  BCC .down
  DEC $0378,x
  JMP .x
.down:
  INC $0378,x
.x:
  LDA $0330,x
  CMP $0498,x
  LDA $0348,x
  SBC $04B0,x
  BCC .right
  BNE .left
  LDA $0330,x
  CMP $0498,x
  BEQ .home
.left:
  LDA $0330,x
  SEC
  SBC #1
  STA $0330,x
  LDA $0348,x
  SBC #0
  STA $0348,x
  RTS
.right:
  INC $0330,x
  BNE .done
  INC $0348,x
.done:
  RTS
.home:
  LDA $0378,x
  CMP $04C8,x
  BNE .done
  LDA #0
  STA $0480,x
  STA $04E0,x
  LDA #60
  STA $0468,x
  RTS
Plains_EnemyCodeEnd:
  warnpc $A800
