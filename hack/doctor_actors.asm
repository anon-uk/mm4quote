; Doctor 2-4. Species tags in the map are local to each stage.
; Use the Grasstown 50 -> 60 Hz conversion and its 8.8 solid probes.
bank $5C
org $B840
Fortress_Init:
  LDA #0
  STA {CS_AW},x
  STA {CS_AN},x
  LDA #Fortress_Tick
  STA $0588,x
  LDA #Fortress_Tick>>8
  STA $05A0,x
  LDA $22
  CMP #14
  BNE +
  CPY #0
  BNE .ravil
  LDA #127            ; MM4 actor HP limit
  STA $0450,x
  LDA #$C1
  STA $0408,x
  LDA #$8E
  JMP $F446
.ravil:
  LDA #40
  STA $0450,x
  LDA #$41
  STA $0408,x
  LDA #$89
  JMP $F446
+
  CMP #15
  BNE .cave
  ; Rear Butes use a forward map trigger but enter at the left edge.
  CPY #6
  BNE +
  LDA {CS_DIR},x
  BEQ +
  DEC $0348,x
+
  LDA Hell_HP,y
  STA $0450,x
  LDA Hell_Flags,y
  STA $0408,x
  LDA Hell_Frame,y
  JMP $F446
.cave:
  CPY #2
  BNE +
  LDA $0330,x
  LSR
  LSR
  LSR
  LSR
  TAY
  LDA $BFE0,y
  STA {CS_C1},x
  LDA $BFF0,y
  STA {CS_C2},x
  LDY #2
+
  LDA Cave_HP,y
  STA $0450,x
  LDA Cave_Flags,y
  STA $0408,x
  LDA Cave_Frame,y
  JMP $F446
Cave_HP:
  db 0,6,1,32,0,0,1
Cave_Frame:
  db 0,$80,0,$83,0,0,$88
Cave_Flags:
  db 0,$C1,0,0,0,0,$C1
Hell_Frame:
  db $98,$91,$9A,$9A,$97,$93,$90
Hell_HP:
  db 64,4,1,1,127,8,4
Hell_Flags:
  db $DB,$C1,0,0,$4B,$C1,$C1

Fortress_Tick:
  LDA $30
  CMP #7
  BCC +
  RTS
+
  LDA $22
  CMP #14
  BNE +
  LDA {CS_SP},x
  BNE .ravil
  JMP Balcony_Igor
.ravil:
  JMP Balcony_Ravil
+
  BCC .cave
  JMP Hell_Tick
.cave:
  LDA {CS_SP},x
  CMP #1
  BNE +
  JMP Cave_Critter
+
  CMP #2
  BNE +
  JMP Cave_Drip
+
  CMP #3
  BNE +
  JMP Cave_Press
+
  ; ActNpc242. Drift horizontally, spring back toward the original Y.
  LDA #107
  LDY #0
  JSR CS_SetX
  LDA {CS_DIR},x
  BNE +
  JSR CS_NegX
+
  JSR CS_DTY
  LDA #6
  JSR CS_TowardY
  LDA #64
  LDY #1
  JSR CS_ClampY
  JMP CS_MoveFree

Fortress_Face:
  JSR CS_FacePlayer
  JSR $F4DC
  JMP $F4F6
Fortress_Stop:
  LDA #0
  TAY
  JMP CS_SetX
Fortress_Run:
  LDY #0
  JSR CS_SetX
  LDA {CS_DIR},x
  BNE +
  JMP CS_NegX
+
  RTS
Fortress_Gravity:
  LDY #0
  JSR CS_AddY
  LDA #128
  LDY #2
  JSR CS_MaxY
  LDY #$0E
  JMP CS_MoveSolid

; ActNpc241. Watch, crouch and commit to a jump even if Mega Man moves.
Cave_Critter:
  LDA {CS_FLG},x
  AND #8
  BEQ .move
  JSR Fortress_Stop
  LDA {CS_C1},x
  CMP #10
  BCS .committed
  JSR Fortress_Face
.committed:
  INC {CS_C1},x
  LDA {CS_C1},x
  CMP #10
  BCC .rest
  CMP #11
  BCS .windup
  LDA #96
  JSR Egg_Near
  BEQ .watch
  JSR CS_DY
  LDA #80
  LDY #96
  JSR CS_Within
  BNE .rest
.watch:
  DEC {CS_C1},x
  LDA #144
  JSR Egg_Near
  BEQ .rest
  JSR CS_DY
  LDA #80
  TAY
  JSR CS_Within
  BEQ .rest
  LDA #$81
  BNE .pose
.windup:
  CMP #21
  BCC .move
  LDA #0
  STA {CS_C1},x
  LDA #213
  JSR Fortress_Run
  LDA #128
  LDY #$FD
  JSR CS_SetY
  LDA #$82
  BNE .pose
.rest:
  LDA #$80
.pose:
  JSR $F446
.move:
  LDA #30
  JMP Fortress_Gravity

; ActNpc245 nozzle cycles between forming and shedding a drop (244).
Cave_Drip:
  LDA {CS_C1},x
  BEQ .form
  DEC {CS_C1},x
  RTS
.form:
  INC {CS_AW},x
  LDA {CS_AW},x
  CMP #13
  BNE +
  LDA #$86
  JMP $F446
+
  CMP #52
  BNE .done
  LDA {CS_C2},x
  STA {CS_C1},x
  LDA #0
  STA {CS_AW},x
  JSR $F446
  LDA #$87
  JSR Fortress_Spawn
.done:
  RTS

; ActNpc246. Trigger only from below. Presses stay where they land.
Cave_Press:
  LDA {CS_C1},x
  CMP #$FF
  BEQ .done
  BNE .fall
  LDA #8
  JSR Egg_Near
  BEQ .done
  LDA $0378
  SEC
  SBC $0378,x
  CMP #9
  BCC .done
  CMP #128
  BCS .done
  LDA #$84
  JSR $F446
.fall:
  INC {CS_C1},x
  LDA {CS_C1},x
  CMP #4
  BNE +
  LDA #$85
  JSR $F446
+
  LDA #0
  LDY $0378,x
  CPY $0378
  BCS +
  LDA #$81
+
  STA $0408,x
  LDA #44
  JSR Fortress_Gravity
  LDA {CS_FLG},x
  AND #8
  BEQ .done
  LDA #$FF
  STA {CS_C1},x
  LDA #0
  STA $0408,x
  LDA #$83
  JMP $F446
.done:
  RTS

; ActNpc115. Ravil crouches before two short hops and a biting leap.
Balcony_Ravil:
  LDA {CS_FLG},x
  AND #8
  BNE +
  JMP .move
+
  JSR Fortress_Stop
  JSR Fortress_Face
  LDA #$41
  STA $0408,x
  LDA {CS_C1},x
  BNE .prepare
  LDA #96
  JSR Egg_Near
  BNE .prepare
  LDA $05B8,x
  BNE .prepare
  LDA #$89
  JSR $F446
  JMP .move
.prepare:
  INC {CS_C1},x
  LDA {CS_C1},x
  CMP #1
  BNE +
  LDA #$8A
  JSR $F446
+
  LDA {CS_C1},x
  CMP #29
  BNE +
  LDA #$8B
  JSR $F446
+
  LDA {CS_C1},x
  CMP #33
  BCC .move
  LDA #144
  JSR Egg_Near
  BNE +
  LDA #0
  STA {CS_C1},x
  STA {CS_C2},x
  BEQ .move
+
  LDA #25
  STA {CS_C1},x
  LDA #$55
  LDY #$FE
  JSR CS_SetY
  LDA #213
  JSR Fortress_Run
  INC {CS_C2},x
  LDA {CS_C2},x
  CMP #3
  BCC .hop
  LDA #0
  STA {CS_C2},x
  LDA #$C1
  STA $0408,x
  ASL {CS_XL},x
  ROL {CS_XH},x
  LDA #$8D
  BNE .pose
.hop:
  LDA #$8C
.pose:
  JSR $F446
.move:
  LDA #22
  JMP Fortress_Gravity

Hell_Tick:
  LDA {CS_SP},x
  CMP #1
  BNE +
  JMP Hell_Sword
+
  LDA {CS_SP},x
  CMP #5
  BNE +
  JMP Hell_Archer
+
  JSR Fortress_Face
  LDA {CS_SP},x
  CMP #6
  BNE +
  ; ActNpc309. Accelerate along both axes and bounce at walls.
  JSR CS_DX
  LDA #6
  JSR CS_TowardX
  JSR CS_DY
  LDA #6
  JSR CS_TowardY
  LDA #128
  LDY #2
  JSR CS_ClampX
  LDA #128
  LDY #2
  JSR CS_ClampY
  ; CS_MoveSolid zeroes vertical speed on contact. Save the incoming
  ; velocity so flying Butes can reflect off ceilings and floors too.
  LDA {CS_YL},x
  PHA
  LDA {CS_YH},x
  PHA
  LDY #$0E
  JSR CS_MoveSolid
  PLA
  STA $01
  PLA
  STA $00
  LDA {CS_FLG},x
  AND #10
  BEQ .horizontal
  LDA #0
  SEC
  SBC $00
  STA {CS_YL},x
  LDA #0
  SBC $01
  STA {CS_YH},x
.horizontal:
  LDA {CS_FLG},x
  AND #5
  BEQ .done
  JMP CS_NegX
+
  CMP #4
  BNE +
  JMP Hell_Deleet
+
  CMP #0
  BNE +
  JMP Hell_Mesa
+
.block:
  LDA {CS_C1},x
  BNE .drop
  LDA #48
  JSR Egg_Near
  BEQ .done
  INC {CS_C1},x
  LDA #$81
  STA $0408,x
.drop:
  LDA #30
  JSR Fortress_Gravity
  LDA {CS_FLG},x
  AND #8
  BEQ .done
  JMP $DC00
.done:
  RTS

Hell_Deleet:
  LDA {CS_C1},x
  BNE .armed
  LDA $0450,x
  CMP #96
  BCS .done
  LDA #1
  STA {CS_C1},x
  LDA #0
  STA $0408,x
.armed:
  INC {CS_C1},x
  LDA {CS_C1},x
  AND #8
  LSR
  ORA #$90
  STA $0528,x
  LDA {CS_C1},x
  CMP #60
  BCC .done
  LDA #0
  STA {CS_C1},x
  INC {CS_C2},x
  LDA {CS_C2},x
  CMP #5
  BCC .done
  LDA #48
  JSR Egg_Near
  BEQ .clear
  JSR CS_DY
  LDA #48
  LDY #48
  JSR CS_Within
  BEQ .clear
  LDA $3C
  BNE .clear
  LDA $B0
  AND #31
  SEC
  SBC #12
  BEQ .fatal
  BCC .fatal
  ORA #$80
  STA $B0
  LDA #60
  STA $3C
  BNE .clear
.fatal:
  TXA
  PHA
  JSR $823F
  PLA
  TAX
.clear:
  JMP $DC00
.done:
  RTS

Hell_Archer:
  ; ActNpc311. Aim for 11 ticks, lock through draw and release.
  LDA {CS_C1},x
  CMP #13
  BCS .draw
  JSR ArcherAim
  BEQ .done
.draw:
  INC {CS_C1},x
  LDA {CS_C1},x
  CMP #13
  BNE +
  LDA #$94
  JMP $F446
+
  CMP #51
  BNE +
  LDA #$95
  JSR $F446
  LDA #$96
  JMP Fortress_Spawn
+
  CMP #88
  BNE +
  LDA #$93
  JSR $F446
.random:
  JSR CS_Rand
  AND #127
  CMP #121
  BCS .random
  STA {CS_AW},x
  RTS
+
  BCC .done
  INC {CS_AW},x
  LDA {CS_AW},x
  CMP #181
  BCC .done
  LDA #0
  STA {CS_C1},x
.done:
  RTS

Hell_Mesa:
  INC {CS_C1},x
  LDA {CS_C1},x
  CMP #61
  BNE +
  LDA #$99
  JMP $F446
+
  CMP #122
  BNE +
  LDA #$9A
  JMP Fortress_Spawn
+
  CMP #147
  BCC .done
  LDA #0
  STA {CS_C1},x
  LDA #$98
  JMP $F446
.done:
  RTS

Fortress_Spawn:
  PHA
  JSR $FB6C
  BCC +
  PLA
  RTS
+
  PLA
  JSR $F452
  LDA #$7A
  STA $0300,y
  LDA #$8F
  STA $0408,y
  LDA #Fortress_Projectile
  STA $0588,y
  LDA #Fortress_Projectile>>8
  STA $05A0,y
  LDA #0
  STA {CS_XL},y
  STA {CS_XH},y
  STA {CS_YL},y
  STA {CS_YH},y
  LDA $0558,y
  CMP #$87
  BEQ .done
  CMP #$96
  BEQ .arrow
  CMP #$9B
  BNE .stone
  JMP Igor_Fireball
.stone:
  LDA #$FE
  STA {CS_YH},y
  LDA $0378,y
  SEC
  SBC #12
  STA $0378,y
.arrow:
  LDA $0528,x
  AND #$40
  ORA #$90
  STA $0528,y
  LDA {CS_DIR},x
  BEQ +
  LDA #2
  BNE .speed
+
  LDA #$FE
.speed:
  STA {CS_XH},y
  LDA $0558,y
  CMP #$96
  BNE .done
  LDA #0
  STA {CS_AW},y
  STA {CS_AN},y
  STA {CS_FLG},y
  LDA {CS_AN},x
  BEQ +
  LDA #128
  STA {CS_YL},y
  LDA #$FD
  STA {CS_YH},y
+
  LDA {CS_DIR},x
  BEQ +
  LDA #128
  STA {CS_XL},y
  BMI .done
+
  LDA #$FD
  STA {CS_XH},y
  LDA #128
  STA {CS_XL},y
.done:
  RTS

Fortress_Projectile:
  LDA $0558,x
  CMP #$9B
  BNE +
  LDY #$0E
  JSR CS_MoveSolid
  JMP .hit
+
  CMP #$96
  BEQ .arrow
  LDA #22
  LDY $0558,x
  CPY #$9A
  BNE +
  LDA #15
+
  JSR Fortress_Gravity
  JMP .hit
.arrow:
  JMP ArrowTick
.hit:
  LDA {CS_FLG},x
  BNE .kill
  LDA $0378,x
  CMP #232
  BCC .done
.kill:
  JMP $DC00
.done:
  RTS
; Actor origin is 12 pixels below Igor's center. Fire from center + 4.
Igor_Fireball:
  LDA $0378,x
  SEC
  SBC #8
  STA $0378,y
  LDA $0528,x
  AND #$40
  ORA #$98
  STA $0528,y
  STX $0F
  JSR CS_Rand
  ; Uniform modulo 33: discard the last incomplete group of angles.
  CMP #231
  BCS Igor_Fireball
-
  CMP #33
  BCC +
  SBC #33
  JMP -
+
  TAX
  LDA $BF00,x
  STA {CS_XL},y
  LDA $BF21,x
  STA {CS_XH},y
  LDA $BF42,x
  STA {CS_YL},y
  LDA $BF63,x
  STA {CS_YH},y
  LDX $0F
  LDA {CS_DIR},x
  BNE .done
  TYA
  TAX
  JSR CS_NegX
  LDX $0F
.done:
  RTS

; ActNpc268. Lock direction at the start of the volley.

Balcony_Igor:
  LDA {CS_FLG},x
  AND #8
  BEQ .move
  JSR Fortress_Stop
  LDA {CS_C1},x
  CMP #49
  BCS .wind
  JSR Fortress_Face
  LDA {CS_C1},x
  BNE .wind
  LDA #112
  JSR Egg_Near
  BEQ .move
  LDA #64
  JSR Egg_Near
  BNE .wind
  LDA #213
  JSR Fortress_Run
  JMP .move
.wind:
  INC {CS_C1},x
  LDA {CS_C1},x
  CMP #13
  BNE .land
  LDA #213
  JSR Fortress_Run
  LDA #128
  LDY #$FD
  JSR CS_SetY
  JMP .move
.land:
  CMP #49
  BNE +
  LDA #$8F
  JSR $F446
  JMP .move
+
  CMP #149
  BCC .burst
  LDA #0
  STA {CS_C1},x
  LDA #$8E
  JSR $F446
  JMP .move
.burst:
  LDY #12
-
  CMP Igor_Times,y
  BEQ .fire
  DEY
  BPL -
  JMP .move
.fire:
  LDA #$9B
  JSR Fortress_Spawn
.move:
  LDA #18
  JMP Fortress_Gravity
Igor_Times:
  ; 49 + round(1.2 * tick), tick = 33,37,...,81.
  db 89,93,98,103,108,113,117,122,127,132,137,141,146
; ActNpc310. Guard, commit to the run, leap, then slash near the apex.
; CS_C1 is the phase timer, CS_C2 distinguishes the airborne attack.
Hell_Sword:
  LDA {CS_C2},x
  BEQ .ground
  LDA {CS_FLG},x
  AND #8
  BEQ .air
  JSR Fortress_Stop
  LDA #0
  STA {CS_C2},x
  STA {CS_C1},x
  LDA #$91
  JSR $F446
  JMP .move
.air:
  LDA {CS_C2},x
  CMP #1
  BNE .follow
  LDA {CS_YH},x
  BPL .slash
  CMP #$FF
  BNE .move
  LDA {CS_YL},x
  CMP #203
  BCC .move
.slash:
  INC {CS_C2},x
  LDA #$92
  JSR $F446
  JMP .move
.follow:
  INC {CS_C2},x
  LDA {CS_C2},x
  CMP #6
  BNE .move
  LDA #$9D
  JSR $F446
.move:
  LDA #11
  JMP Fortress_Gravity
.ground:
  LDA {CS_C1},x
  BNE .active
  JSR Fortress_Face
  LDA #128
  JSR Egg_Near
  BEQ .move
  JSR CS_DY
  LDA #128
  LDY #16
  JSR CS_Within
  BEQ .move
.active:
  INC {CS_C1},x
  LDA {CS_C1},x
  CMP #37
  BCC .move
  BNE .run
  JSR Fortress_Face
  LDA #213
  JSR Fortress_Run
  ASL {CS_XL},x
  ROL {CS_XH},x
.run:
  LDA #40
  JSR Egg_Near
  BEQ .timeout
  LDA #213
  JSR Fortress_Run
  LDA #$C0
  LDY #$FE
  JSR CS_SetY
  INC {CS_C2},x
  LDA #$9C
  JSR $F446
  JMP .move
.timeout:
  LDA {CS_C1},x
  CMP #98
  BCC .move
  JSR Fortress_Stop
  LDA #0
  STA {CS_C1},x
  JMP .move

  warnpc $BF00    ; Igor velocity table, then drip timers at $BFE0

; Unused tail of the Egg Corridor AI, before the weather entry.
org $A790
ArcherAim:
  JSR CS_DY
  LDA #160
  TAY
  JSR CS_Within
  BEQ .return
  JSR Fortress_Face
  LDA #224
  JSR Egg_Near
  BEQ .high
  LDA $0378
  CLC
  ADC #7
  CMP $0378,x
  BCC .high
  LDA #0
  BEQ .set
.high:
  LDA #1
.set:
  STA {CS_AN},x
  LDA #1
.return:
  RTS
  warnpc $A800

org $BF84
ArrowTick:
  ; ActNpc312: fly straight for 11 source ticks, then slow and arc.
  LDA {CS_FLG},x
  BNE .stuck
  INC {CS_AW},x
  LDA {CS_AW},x
  CMP #14
  BCC .straight
  BNE .fall
  LDA {CS_XH},x
  BMI .left
  LDA #224
  LDY #1
  BNE .set
.left:
  LDA #32
  LDY #$FE
.set:
  JSR CS_SetX
  LDA {CS_YH},x
  BEQ .fall
  LDA #32
  LDY #$FE
  JSR CS_SetY
.fall:
  LDA #11
  JMP Fortress_Gravity
.straight:
  CMP #5
  BCS +
  JMP CS_MoveFree
+
  LDY #$0E
  JMP CS_MoveSolid
.stuck:
  LDA #0
  STA $0408,x
  INC {CS_AN},x
  LDA {CS_AN},x
  CMP #73
  BCC .done
  JMP $DC00
.done:
  RTS
  warnpc $BFE0
