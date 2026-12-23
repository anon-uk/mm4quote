; Replace the machine, its leg and second form. Keep native $BC -> $C0.
bank $3A
org $866E                       ; AI banks ($BB/$BC, $C0)
  db $4F,$4F
org $8673
  db $4F
org $873E
  db DoctorShot,DoctorStart
org $880E
  db DoctorShot>>8,DoctorStart>>8
org $8743
  db DoctorStart
org $8813
  db DoctorStart>>8
org $84CE                       ; Contact damage
  db 3,3
org $84D3
  db 5
org $85A3                       ; Final form -> fortress clear
  db $29
bank $49
org $9EBB
  db 3,3
org $9EC0
  db 5
bank $3F
org $E0B5                       ; Sprite banks
  db $57,$57
org $E0BA
  db $57

bank $4F
org $AA20
DoctorStart:
  JSR $FD9C
  CMP #9
  BEQ +
  RTS
+
  LDA #$90
  STA $0528,x
  LDA #$8F
  STA $0132
  LDA #0
  STA $BF
  STA $0408,x
  STA $0468,x
  STA $0480,x
  STA $0498,x
  LDA #{QBOSS_MAX}
  STA $0450,x
  STA $0510,x
  LDA #DoctorFill
  STA $0588,x
  LDA #DoctorFill>>8
  STA $05A0,x
  LDA $0300,x
  CMP #$C0
  BEQ .transform
  LDA #176
  STA $0378,x
  LDA #$50
  JMP {Obj_SetAnim}
.transform:
  LDY #22
.clear:
  LDA $0300,y
  CMP #$BB
  BNE +
  LDA #0
  STA $0300,y
+
  DEY
  CPY #7
  BNE .clear
  LDA #$6E
  JMP {Obj_SetAnim}

DoctorFill:
  LDA $0300,x
  CMP #$C0
  BNE .fill
  LDA $BF
  CMP #14
  BNE .fill
  LDA $95
  AND #3
  BNE .done
  JSR DoctorTiles
  LDA #168
  STA $0378,x
  JSR MuscleRest
  LDA #0
  STA $0408,x
  INC $BF
  RTS
.fill:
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
  LDA $0300,x
  CMP #$C0
  LDA #$C1
  BCC +
  LDA #$DB
+
  STA $0408,x
  LDA #DoctorTick
  STA $0588,x
  LDA #DoctorTick>>8
  STA $05A0,x
.done:
  RTS
; $468 state, $480 clock, $498 attack index. Timings rescaled 50 -> 60 Hz.
DoctorTick:
  INC $0480,x
  LDA $0468,x
  CMP #100
  BNE +
  JMP DoctorWarp
+
  LDA $0300,x
  CMP #$C0
  BNE +
  JMP MuscleTick
+
  LDA $0468,x
  CMP #30
  BEQ .burst
  ; Taking several hits shortens the vulnerable wait before casting.
  LDA $0480,x
  CMP #60
  BCS .windup
  LDA $0510,x
  SEC
  SBC $0450,x
  CMP #3
  BCC .wait
  LDA #60
  STA $0480,x
.windup:
  CMP #60
  BNE +
  JSR DoctorFace
  LDA #$53
  JMP {Obj_SetAnim}
+
  CMP #96
  BNE +
  LDA #$54
  JSR {Obj_SetAnim}
  LDA #0
  JSR DoctorWave
  LDA #128
  JSR DoctorWave
  LDA #$24
  JMP Sound_Play
+
  CMP #144
  BNE +
  LDA #$50
  JMP {Obj_SetAnim}
+
  CMP #192
  BCC .wait
  JMP DoctorVanish
.wait:
  RTS
.burst:
  LDA $0480,x
  CMP #60
  BCS .release
  AND #2
  LSR
  CLC
  ADC $04F8,x
  STA $0330,x
  RTS
.release:
  BNE .end
  LDA $04F8,x
  STA $0330,x
  LDA #$56
  JSR {Obj_SetAnim}
  ; One of the sixteen enemy slots belongs to the boss.
  LDA #0
  STA $04B0,x
.loop:
  LDA #$59
  JSR DoctorSpawn
  BCS .sound
  LDA #1
  STA $0468,y
  LDA $04B0,x
  STA $0498,y
  INC $04B0,x
  LDA $04B0,x
  CMP #15
  BCC .loop
.sound:
  LDA #$2B
  JMP Sound_Play
.end:
  CMP #120
  BCS DoctorVanish
  RTS

DoctorFace:
  JSR $F4DC
  JMP $F4F6

DoctorVanish:
  LDA #100
  STA $0468,x
  LDA #0
  STA $0480,x
  STA $0408,x
  LDA #$1D
  JMP Sound_Play

DoctorWarp:
  LDA $0480,x
  CMP #5
  BNE .next
  LDY $0300,x
  CPY #$C0
  LDA #$67
  BCC .pose
  LDA #$69
.pose:
  JMP {Obj_SetAnim}
.next:
  CMP #10
  BNE .hide
  LDA $0300,x
  CMP #$C0
  BNE .blank
  LDA #$6A
  BNE .pose
.hide:
  CMP #17
  BNE .wait
.blank:
  LDA #$6F
  BNE .pose
.wait:
  CMP #58
  BCS .show
  RTS
.show:
  BNE .fall
  LDA #$90
  STA $0528,x
  LDA $0300,x
  CMP #$C0
  BEQ .over
  LDA $95
  EOR $0330
  AND #$7F
  CLC
  ADC #56
  STA $0330,x
  LDA #88
  STA $0378,x
  JSR DoctorFace
  LDA #$52
  JMP {Obj_SetAnim}
.over:
  LDA $0330
  JSR DoctorBound
  LDA $0378
  SEC
  SBC #32
  BCC +
  CMP #64
  BCS .place
+
  LDA #64
.place:
  STA $0378,x
  JSR DoctorFace
  LDA #$5E
  JMP {Obj_SetAnim}
.fall:
  LDA $0300,x
  CMP #$C0
  BNE .normal
  ; Act 103 reappears with a small upward impulse and no lateral drift.
  LDA $0480,x
  CMP #75
  BCC .done
  LDA #$DB
  STA $0408,x
  LDA #16
  STA $0468,x
  LDA #$FF
  STA $04B0,x
  STA $04F8,x
  LDA #43
  STA $04C8,x
  LDA #0
  STA $04E0,x
  RTS
.normal:
  INC $0378,x
  INC $0378,x
  LDA $0378,x
  CMP #176
  BCC .done
  LDA #$C1
  STA $0408,x
  LDA #0
  STA $0480,x
  STA $0468,x
  LDA $0450,x
  STA $0510,x
  INC $0498,x
  LDA $0498,x
  CMP #4
  BCC .idle
  LDA #0
  STA $0498,x
  LDA $0330,x
  STA $04F8,x
  LDA #30
  STA $0468,x
  LDA #$55
  JMP {Obj_SetAnim}
.idle:
  LDA #$50
  JMP {Obj_SetAnim}
.done:
  RTS

; ActNpc267. Alternate regular leaps, high slams, teleports, rushes and bats.
MuscleMoves:
  db 15,40,100,30,15,15,30,100,20,40,15
MuscleTick:
  LDA $0468,x
  BEQ .rest
  CMP #18
  BNE +
  LDA $0480,x
  CMP #13
  BCC .done
  JMP MuscleRest
+
  CMP #20
  BNE +
  JMP MuscleBats
+
  CMP #32
  BNE +
  JMP MuscleDash
+
  CMP #16
  BNE +
  JMP MuscleJump
+
  LDA $0480,x
  CMP #24
  BCC .done
  LDA #0
  STA $0480,x
  LDA $0468,x
  CMP #30
  BNE .leap
  LDA #32
  STA $0468,x
  LDA #$61
  JMP {Obj_SetAnim}
.leap:
  JMP MuscleLaunch
.rest:
  JSR DoctorFace
  LDA $0480,x
  CMP #36
  BCS .choose
  LDA $0510,x
  SEC
  SBC $0450,x
  CMP #3
  BCC .done
.choose:
  INC $0498,x
  LDA $0498,x
  CMP #11
  BCC +
  LDA #0
  STA $0498,x
+
  TAY
  LDA #0
  STA $0480,x
  LDA MuscleMoves,y
  STA $0468,x
  CMP #100
  BNE +
  JMP DoctorVanish
+
  CMP #20
  BNE +
  LDA #$60
  JMP {Obj_SetAnim}
+
  LDA #$5D
  JMP {Obj_SetAnim}
.done:
  RTS

MuscleDash:
  LDA $0480,x
  CMP #37
  BCC .rush
  JMP MuscleRecover
.rush:
  AND #1
  CLC
  ADC #2
  JSR DoctorMove
  LDA $0330,x
  CMP #36
  BEQ .wall
  CMP #220
  BEQ .wall
  RTS
.wall:
  ; A blocked dash goes back through the crouch before jumping.
  LDA #15
  STA $0468,x
  LDA #0
  STA $0480,x
  JSR DoctorFace
  LDA #$5D
  JMP {Obj_SetAnim}

MuscleLaunch:
  ; -$600 and -$800 at 50 Hz become -2.5 and -3.333 px/frame.
  LDA #$FD
  LDY #128
  STA $04B0,x
  LDA $0468,x
  CMP #40
  BNE +
  LDA #$FC
  STA $04B0,x
  LDY #171
+
  TYA
  STA $04C8,x
  LDA #0
  STA $04E0,x
  STA $04F8,x
  STA $0318,x
  LDA #16
  STA $0468,x
  LDA #$5E
  JMP {Obj_SetAnim}

MuscleJump:
  ; High jumps turn into vertical slams only when over the player.
  LDA $04F8,x
  BNE .vertical
  LDA $0498,x
  CMP #1
  BEQ .check
  CMP #9
  BNE .move
.check:
  LDA $0378,x
  CMP $0378
  BCS .move
  LDA $0330,x
  SEC
  SBC $0330
  CLC
  ADC #8
  CMP #16
  BCS .move
  LDA #2
  STA $04B0,x
  STA $04F8,x
  LDA #128
  STA $04C8,x
  BNE .vertical
.move:
  LDA $0318,x
  CLC
  ADC #171
  STA $0318,x
  LDA #1
  ADC #0
  JSR DoctorMove
.vertical:
  LDA $04C8,x
  CLC
  ADC #22
  STA $04C8,x
  BCC +
  INC $04B0,x
+
  LDA $04E0,x
  CLC
  ADC $04C8,x
  STA $04E0,x
  LDA $0378,x
  ADC $04B0,x
  STA $0378,x
  CMP #168
  BCC MuscleReturn
MuscleLand:
  LDA #$2B
  JSR Sound_Play
  LDA #168
  STA $0378,x
MuscleRecover:
  LDA #18
  STA $0468,x
  LDA #0
  STA $0480,x
  LDA #$5D
  JMP {Obj_SetAnim}
MuscleRest:
  LDA $0450,x
  STA $0510,x
  LDA #0
  STA $0468,x
  STA $0480,x
  LDA #$DB
  STA $0408,x
  LDA #$5B
  JMP {Obj_SetAnim}
MuscleReturn:
  RTS

DoctorMove:
  LDY $0420,x
  CPY #1
  BEQ +
  EOR #$FF
  CLC
  ADC #1
+
  CLC
  ADC $0330,x
DoctorBound:
  CMP #36
  BCS +
  LDA #36
+
  CMP #221
  BCC +
  LDA #220
+
  STA $0330,x
  RTS

MuscleBats:
  LDA $0480,x
  CMP #108
  BCS MuscleRest
  CMP #24
  BCC MuscleReturn
  AND #3
  BNE MuscleReturn
  LDA #$63
  JSR DoctorSpawn
  BCS MuscleReturn
  LDA #2
  STA $0468,y
  LDA $0480,x
  LSR
  LSR
  EOR $95
  AND #$0F
  STA $0498,y
  RTS

DoctorWave:
  PHA
  LDA #$58
  JSR DoctorSpawn
  PLA
  BCS .done
  STA $0498,y
  LDA $0420,x
  LSR
  LDA #16
  BCS +
  LDA #$F0
+
  CLC
  ADC $0330,x
  STA $0330,y
.done:
  RTS

DoctorSpawn:
  PHA
  JSR {Obj_Free}
  PLA
  BCS .done
  JSR {Obj_AtMe}
  LDA #$BB
  STA $0300,y
  LDA #$8F
  STA $0408,y
  LDA #1
  STA $0450,y
  LDA $0420,x
  STA $0420,y
  LDA #DoctorShot
  STA $0588,y
  LDA #DoctorShot>>8
  STA $05A0,y
  CLC
.done:
  RTS

DoctorShot:
  ; No lingering bats during the fortress victory or transformation.
  LDY $0146
  LDA $0300,y
  CMP #$BC
  BEQ +
  CMP #$C0
  BNE .delete
+
  INC $0480,x
  LDA $0480,x
  CMP #180
  BCS .delete
  LDA $0468,x
  BNE .bounce
  ; ActNpc264, opposite sine phases, growing amplitude, accelerating X.
  LDY $0480,x
  LDA DoctorCurve,y
  LDY $0498,x
  BEQ +
  EOR #$FF
  CLC
  ADC #1
+
  CLC
  ADC #176
  STA $0378,x
  LDA $04B0,x
  CLC
  ADC #7
  STA $04B0,x
  BCC +
  INC $04C8,x
+
  LDA $04E0,x
  CLC
  ADC $04B0,x
  STA $04E0,x
  LDA $04C8,x
  ADC #0
  LDY $0420,x
  CPY #1
  BEQ +
  EOR #$FF
  CLC
  ADC #1
+
  CLC
  ADC $0330,x
  STA $0330,x
  CMP #24
  BCC .delete
  CMP #232
  BCC .done
.delete:
  JMP $DC00
.done:
  RTS
.bounce:
  LDY $0498,x
  LDA $0468,x
  CMP #2
  BEQ .bat
  LDA DoctorDX,y
  CLC
  ADC $04B0,x
  STA $04B0,x
  BCC .vertical
  JMP .orb
.bat:
  LDA #2
  LDY $0420,x
  CPY #1
  BEQ .step
  LDA #$FE
  BNE .step
.orb:
  LDA #1
  CPY #4
  BCC .step
  CPY #12
  BCS .step
  LDA #$FF
.step:
  CLC
  ADC $0330,x
  STA $0330,x
  CMP #25
  BCC .wall
  CMP #231
  BCC .vertical
.wall:
  LDA $0468,x
  CMP #2
  BNE +
  LDA $0420,x
  EOR #3
  STA $0420,x
  JSR $F4F6
  JMP .vertical
+
  LDA $0498,x
  EOR #7
  STA $0498,x
.vertical:
  LDY $0498,x
  LDA DoctorDY,y
  CLC
  ADC $04C8,x
  STA $04C8,x
  BCC .done
  LDA #1
  CPY #8
  BCC +
  LDA #$FF
+
  CLC
  ADC $0378,x
  STA $0378,x
  CMP #16
  BCC .flip
  CMP #184
  BCS .flip
  RTS
.flip:
  LDA $0498,x
  EOR #15
  STA $0498,x
  RTS

DoctorDX:
  db 209,177,118,42,42,118,177,209,209,177,118,42,42,118,177,209
DoctorDY:
  db 42,118,177,209,209,177,118,42,42,118,177,209,209,177,118,42
DoctorCurve:
  db 0,0,0,0,0,1,1,1,1,2,2,2
  db 2,3,3,3,3,3,3,3,3,2,2,2
  db 1,0,0,255,254,254,253,252,251,251,250,249
  db 249,248,248,248,248,248,248,248,249,250,250,251
  db 252,253,254,0,1,2,4,5,6,8,9,10
  db 11,12,13,13,13,13,13,13,12,12,11,10
  db 8,7,5,3,2,0,254,252,250,248,246,244
  db 242,241,240,239,238,238,237,237,238,238,239,240
  db 242,244,246,248,250,252,255,2,4,7,9,12
  db 14,16,18,20,22,23,23,24,24,24,23,22
  db 21,19,17,15,12,9,6,3,0,253,249,246
  db 243,240,237,235,232,231,229,228,227,227,227,227
  db 228,230,232,234,236,239,243,246,250,254,2,5
  db 9,13,16,20,23,25,27,29,31,32,32,32
  db 31,30,29,27,25,22,19,16,12,9,5,1
DoctorTiles:
  TXA
  PHA
  JSR $C369
  LDA $F5
  PHA
  LDA #$48
  STA $F5
  JSR $FF37
  LDA $2002
  LDA #$1A
  STA $2006
  LDA #0
  STA $2006
  STA $00
  LDA #$8A
  STA $01
  LDX #6
  LDY #0
.loop:
  LDA ($00),y
  STA $2007
  INY
  BNE .loop
  INC $01
  DEX
  BNE .loop
  PLA
  STA $F5
  JSR $FF37
  JSR $C373
  PLA
  TAX
  RTS
  warnpc $B600
