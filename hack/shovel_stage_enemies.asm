; Shovel stage actors share ordinary enemy types7A/7B and sprite bank5D with
; Grasstown; init dispatch is stage-local. Enemy death/drop paths stay native.
incsrc ../hack/gen/shovel_enemies.asm
incsrc ../hack/gen/shovel_enemies_extra.asm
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
  db 16,2,2                      ; Beeto: 16 = hit sentinel (SK: 1 HP, flips when hit); Blorb/Divedrake 2 (SK)
org $844D
  db 2                          ; Boneclang 2 (SK)
org $84D9
  db 0,0,0
org $84DD
  db 0


; Behaviour follows the Shovel Knight wiki (Treasure Trove entries):
; Beeto walks and wanders off ledges; a hit flips it upside down into the air,
; harmless, and further hits juggle it; it pops when it lands.
; Blorb creeps slowly towards Quote and sometimes hops at him.
; Boneclang approaches, steps back to dodge (also when hit), then swipes.
; Divedrake: most patrol back and forth or up and down; some follow Quote
; and dive at him. Variant = spawn X & 3 (0 across, 1 up/down, 2 follower).
; Per object: $0510 kind (0 Beeto, 1 Blorb, 2 Boneclang, 3+ Divedrake),
; $0480 state, $0468 timer, $04F8/$04E0 floor/wall flags from Plains_Move.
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
  STA $04C8,x
  LDA $0450,x
  STA $0498,x                   ; Boneclang: HP last frame (hit -> step back)
  LDA #$80
  STA $03A8,x
  LDA #$C1
  LDY $0510,x
  CPY #2
  BNE +
  LDA #$CD                      ; Boneclang: tall body box (index $0D)
+
  STA $0408,x
  JSR Plains_Rand
  AND #31
  ADC #40
  STA $0468,x
  JSR $F4DC
  JMP $F4F6
Plains_GroundTick:
  LDA $0510,x
  BEQ Plains_Beeto
  CMP #1
  BEQ Plains_Blorb
  JMP Plains_Bone

; ---- Beeto ----
Plains_Beeto:
  LDA $0450,x
  CMP #16
  BCS .nohit
  LDA #16                       ; any damage: flip (or juggle) instead of dying
  STA $0450,x
  LDA #$41                      ; shootable, no longer hurts Quote
  STA $0408,x
  LDA #4
  STA $03F0,x
  LDA #0
  STA $03D8,x
  LDA $0480,x
  BNE .nohit
  INC $0480,x
  LDA #$27
  JSR $F446
.nohit:
  JSR Plains_Move
  LDA $0480,x
  BEQ .rts
  LDA $04F8,x
  BEQ .rts
  LDA $03F0,x
  BPL .rts
  LDA #0                        ; landed upside down: pop (native death + drop)
  STA $0450,x
  JMP $8382
.rts:
  RTS

; ---- Blorb ----
Plains_Blorb:
  LDA $0480,x
  BNE .air
  JSR $F6E6
  CMP #6
  BCC +
  JSR $F4DC
  JSR $F4F6
+
  LDA #$40                      ; creep 0.25 px/frame
  STA $03A8,x
  JSR Plains_Move
  DEC $0468,x
  BNE .rts
  JSR $F4DC
  JSR $F4F6
  LDA #$80
  STA $03A8,x
  JSR Plains_Rand
  AND #1
  ORA #2
  STA $03F0,x                   ; hop 2 or 3 px/frame up
  LDA #0
  STA $03D8,x
  INC $0480,x
  LDA #$23
  JMP $F446
.air:
  JSR Plains_Move
  LDA $04F8,x
  BEQ .rts
  LDA $03F0,x
  BPL .rts
  LDA #0
  STA $0480,x
  JSR Plains_Rand
  AND #63
  ADC #50
  STA $0468,x
  LDA #$21
  JMP $F446
.rts:
  RTS

; ---- Boneclang ----
Plains_Bone:
  LDA $0450,x
  CMP $0498,x
  STA $0498,x
  BCS +
  LDA $0480,x                   ; hit while walking or stepping: step back
  BEQ .dodge
  CMP #5
  BEQ .dodge
+
  LDA $04C8,x
  BEQ +
  DEC $04C8,x
+
  LDA $0480,x
  BEQ .walk
  CMP #4
  BNE +
  JMP .air
+
  CMP #5
  BNE +
  JMP .back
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
.dodge:
  LDA #5
  STA $0480,x
  LDA #16
  STA $0468,x
  LDA #90
  STA $04C8,x                   ; dodge cooldown
  LDA #$CD                     ; 28x28 shot box: legs reachable by standing shots
  STA $0408,x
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
  LDA #$CD                     ; 28x28 shot box: legs reachable by standing shots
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
  CMP #20                       ; slash box reaches Quote only within ~20 px
  BCC .tell
  CMP #56
  BCS .done
  LDA $04C8,x                   ; in and out of range: sometimes back off first
  BNE .done
  LDA #60
  STA $04C8,x
  JSR Plains_Rand
  AND #1
  BEQ .done
  JMP .dodge
.done:
  RTS
.tell:
  JSR $F4DC
  JSR $F4F6
  LDA #1
  STA $0480,x
  LDA #16
  STA $0468,x
  LDA #$26                      ; raised-sword tell, then actual swing in state2
  JMP $F446
.back:
  JSR $F4DC                     ; keep facing Quote, walk away from him
  JSR $F4F6
  LDA $0420,x
  EOR #3
  STA $0420,x
  LDA #$80
  STA $03A8,x
  LDA #1
  STA $03C0,x                   ; 1.5 px/frame
  JSR Plains_Move
  LDA #0
  STA $03C0,x
  LDA $04E0,x
  BNE +
  DEC $0468,x
  BNE .done
+
  LDA #0
  STA $0480,x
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

Plains_Rand:
  LDA $95
  ASL
  ADC $95
  EOR $0330,x
  ADC $EB                       ; hash only: $95 is MM4's frame counter
  RTS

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

; ---- Divedrake ----
; $0498/$04B0 home X, $04C8 home Y, $04E0 wave phase, $0510 3+variant
Plains_DiveInit:
  LDA #Plains_DiveTick
  STA $0588,x
  LDA #Plains_DiveTick>>8
  STA $05A0,x
  LDA $0330,x
  AND #3
  CLC
  ADC #3
  STA $0510,x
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
  LDA #53
  STA $0468,x                   ; half a patrol leg each side of home
  LDA #60
  STA $04F8,x                   ; follower: dive cooldown
  JSR $F4DC
  JMP $F4F6
Plains_DiveTick:
  LDA $0510,x
  CMP #4
  BEQ .vert
  BCC +
  JMP Plains_Follow
+
  ; across: 0.75 px/frame for 106 frames each way, gentle bob
  JSR Plains_Bob
  JSR Plains_StepX
  DEC $0468,x
  BNE +
  LDA #106
  STA $0468,x
  JMP $F6AB
+
  RTS
.vert:
  INC $04E0,x                   ; up and down, 24 px each side, 128-frame cycle
  LDA $04E0,x
  LSR
  LSR
  AND #$1F
  TAY
  LDA Weed_BatWave,y
  ASL
  CLC
  ADC $04C8,x
  STA $0378,x
  JSR $F4DC
  JMP $F4F6

Plains_Bob:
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
  RTS

Plains_StepX:                   ; 0.75 px/frame in $0420's direction
  LDA $0420,x
  LSR
  BCC .left
  LDA $0318,x
  ADC #$BF                      ; C=1: +$C0
  STA $0318,x
  LDA $0330,x
  ADC #0
  STA $0330,x
  LDA $0348,x
  ADC #0
  STA $0348,x
  RTS
.left:
  LDA $0318,x
  SEC
  SBC #$C0
  STA $0318,x
  LDA $0330,x
  SBC #0
  STA $0330,x
  LDA $0348,x
  SBC #0
  STA $0348,x
  RTS

; follower: keeps above/near Quote, telegraphs and dives when he is below
Plains_Follow:
  LDA $0480,x
  BEQ .hover
  CMP #1
  BEQ .tell
  CMP #2
  BEQ .dive
  LDA $0378,x                   ; rise back to home height, keep X
  CMP $04C8,x
  BEQ +
  DEC $0378,x
  RTS
+
  LDA #0
  STA $0480,x
  LDA #90
  STA $04F8,x
  RTS
.hover:
  JSR Plains_Bob
  JSR $F4DC
  JSR $F4F6
  JSR $F6E6
  CMP #20
  BCC +
  JSR Plains_StepX
+
  LDA $04F8,x
  BEQ .range
  DEC $04F8,x
  RTS
.range:
  JSR $F6E6
  CMP #48
  BCS .done
  LDA $0378
  SEC
  SBC $0378,x
  BCC .done
  CMP #120
  BCS .done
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
  BNE .up
  DEC $0468,x
  BNE .done
.up:
  LDA #3
  STA $0480,x
  LDA #$30
  JMP $F446
Plains_EnemyCodeEnd:
  warnpc $A800
