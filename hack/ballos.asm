; Doctor 4 Boss: Ballos (All 4 Phases — 1-to-1 CSE2 ActNpc340 + BossBallos.cpp).
; Replaces Wily Capsule ($C4) in Sanctuary (stage 15, page 21).
; Bank $79:$B900-$BFFF = Ballos AI code.
; Bank $4D:$A500/$B800-$BFFF = Ballos sprite metadata & pointer tables.
; Bank $6F:$BB00 = Phase 1 CHR (80 tiles, loaded by overlay $03 + Ballos_LoadP1Tiles).
; Bank $63:$BB00 = Phase 2-4 CHR (80 tiles, swapped on Phase 1 -> Phase 2).
bank $3A
org $8677                       ; $C4 AI bank
  db $79
org $8747                       ; $C4 AI init lo
  db Ballos_Init
org $8817                       ; $C4 AI init hi
  db Ballos_Init>>8
org $84D7                       ; $C4 contact damage
  db 4
bank $49
org $9EC4
  db 4
bank $3F
org $E0BE                       ; $C4 sprite bank
  db $4D

bank $79
org $B900
; RAM:
;   BALLOS_PHASE (doctor_boss.asm) = (0=P1 humanoid, 1=P2 stone, 2=P3 roll+eyes, 3=P4 crimson)
;   DR_QUAKE = shared screen-shake timer (-> $FA)
;   $0468,x = act_no, $0480,x = act_wait, $0498,x = count1, $04B0,x = count2/vx_hi
;   $04C8,x = vy_hi, $04E0,x = prev_hp/vy_lo, $04F8,x = angle/y_sub, $0510,x = 50 Hz clock
Ballos_Init:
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
  STA $FA
  STA {DR_QUAKE}
  STA {BALLOS_PHASE}
  STA $0408,x
  STA $0468,x
  STA $0480,x
  STA $0498,x
  STA $04B0,x
  STA $04C8,x
  STA $04E0,x
  STA $04F8,x
  STA $0510,x
  LDA #128
  STA $0330,x
  LDA #140                      ; feet on Y=160 floor (40px tall -> center Y=140)
  STA $0378,x
  LDA #$FF                      ; CSE2 ActNpc340 case 10/11 intro state
  STA $0468,x
  JSR Ballos_LoadP1Tiles
  LDA #63                       ; +32 HP buffer for Phases 1-3 (display = HP - 32)
  STA $0450,x
  STA $04E0,x
  LDA #Ballos_Fill
  STA $0588,x
  LDA #Ballos_Fill>>8
  STA $05A0,x
  LDA #$06                      ; P1 seated intro pose
  JMP {Obj_SetAnim}

Ballos_Fill:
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
  STA $0480,x
  LDA #Ballos_Tick
  STA $0588,x
  LDA #Ballos_Tick>>8
  STA $05A0,x
.done:
  RTS

Ballos_Tick:
  ; Screen shake ({DR_QUAKE} -> $FA)
  LDA {DR_QUAKE}
  BEQ .noq
  DEC {DR_QUAKE}
  LDA {DR_QUAKE}
  AND #2
  STA $FA
.noq:
  ; Sync displayed HP bar ($BF) in Phases 1-3 (buffered +32)
  LDA {BALLOS_PHASE}
  CMP #3
  BEQ .clock
  LDA $0450,x
  SEC
  SBC #32
  BCS +
  LDA #0
+
  STA $BF
  BEQ .next_phase
.clock:
  ; 50 Hz cadence (5 of 6 NTSC frames)
  INC $0510,x
  LDA $0510,x
  CMP #6
  BCC .dispatch
  LDA #0
  STA $0510,x
  RTS
.next_phase:
  JMP Ballos_AdvancePhase
.dispatch:
  LDA {BALLOS_PHASE}
  BEQ .go_p1
  CMP #1
  BEQ .go_p2
  CMP #2
  BEQ .go_p3
  JMP Ballos_P4
.go_p1:
  JMP Ballos_P1
.go_p2:
  JMP Ballos_P2
.go_p3:
  JMP Ballos_P3

; ============================================================================
; Phase Transitions (P1 -> P2 -> P3 -> P4)
; ============================================================================
Ballos_AdvancePhase:
  JSR Ballos_ClearSubs
  LDA #20
  STA {DR_QUAKE}
  LDA #$2B
  JSR Sound_Play
  INC {BALLOS_PHASE}
  LDA #0
  STA $0468,x
  STA $0480,x
  STA $0498,x
  STA $04C8,x
  STA $04F8,x
  LDA {BALLOS_PHASE}
  CMP #1
  BEQ .to_p2
  CMP #2
  BEQ .to_p3
  ; -> Phase 4 (Final Crimson Ballos, direct 31 HP so 0 triggers native $CB ending)
  LDA #31
  STA $0450,x
  STA $BF
  LDA #128
  STA $0330,x
  LDA #96
  STA $0378,x
  LDA #$81
  STA $0408,x
  LDA #$0C
  JSR {Obj_SetAnim}
  JSR Ballos_SpawnP4
  RTS
.to_p2:
  JSR Ballos_LoadP2Tiles
  LDA #$1D
  JSR Sound_Play
  LDA #63
  STA $0450,x
  LDA #31
  STA $BF
  LDA $0330
  STA $0330,x
  LDA #40
  STA $0378,x
  LDA #$81
  STA $0408,x
  LDA #$0A                      ; Giant stone head closed
  JMP {Obj_SetAnim}
.to_p3:
  LDA #63
  STA $0450,x
  LDA #31
  STA $BF
  LDA #128
  STA $0330,x
  LDA #136
  STA $0378,x
  LDA #$C1
  STA $0408,x
  LDA #$0B                      ; Giant stone head open eyes
  JSR {Obj_SetAnim}
  JMP Ballos_SpawnEyes

; ============================================================================
; Phase 1: ActNpc340 Humanoid Ballos (hover, 4-step charge, shockwave/bones, lightning)
; ============================================================================
Ballos_P1:
  LDA $0468,x
  BEQ .hover
  CMP #$FF
  BEQ .intro
  CMP #1
  BNE +
  JMP .prep
+
  CMP #2
  BNE +
  JMP .rush_h
+
  CMP #3
  BNE +
  JMP .rush_up
+
  CMP #4
  BNE +
  JMP .rush_dn
+
  JMP .light
.intro:
  ; CSE2 ActNpc340 case 11 + ActNpc341: seated 50 ticks, eye glow + rumble 50 ticks, rise at 100.
  INC $0480,x
  LDA $0480,x
  CMP #50
  BNE .int_chk
  LDA #30
  STA {DR_QUAKE}
  LDA #$2B
  JSR Sound_Play
  LDA #$01                      ; glowing/awakening pose
  JMP {Obj_SetAnim}
.int_chk:
  CMP #100
  BCC .int_ret
  LDA #0
  STA $0468,x
  STA $0480,x
  LDA #$C1
  STA $0408,x
  LDA #$24
  JSR Sound_Play
  LDA #$14                      ; P1 combat stance on Y=108 floor
  JMP {Obj_SetAnim}
.int_ret:
  RTS
.hover:
  JSR Ballos_Face
  INC $0480,x
  LDA $0480,x
  CMP #150
  BCS .choose
  LDA $04E0,x
  SEC
  SBC $0450,x
  CMP #4
  BCC .p1ret
.choose:
  LDA #0
  STA $0480,x
  STA $0498,x
  INC $04B0,x
  LDA $04B0,x
  CMP #5
  BCC .start_charge
  LDA #0
  STA $04B0,x
  LDA #5                        ; lightning (case 300)
  STA $0468,x
  LDA #$01
  JMP {Obj_SetAnim}
.start_charge:
  LDA #1
  STA $0468,x
  LDA #$01
  JMP {Obj_SetAnim}
.p1ret:
  RTS

.prep:
  JSR Ballos_Face
  INC $0480,x
  LDA $0480,x
  CMP #20
  BCC .p1ret
  LDA #0
  STA $0480,x
  INC $0498,x
  LDA $0498,x
  CMP #5
  BCC .pick_rush
  LDA #0
  STA $0468,x
  LDA $0450,x
  STA $04E0,x
  LDA #$14
  JMP {Obj_SetAnim}
.pick_rush:
  LDA #$24
  JSR Sound_Play
  LDA $0498,x
  AND #1
  BNE .go_h
  LDA $0378
  CMP $0378,x
  BCC .go_up
  LDA #4                        ; dive down
  STA $0468,x
  LDA #$02
  JMP {Obj_SetAnim}
.go_up:
  LDA #3                        ; rush up
  STA $0468,x
  LDA #$04
  JMP {Obj_SetAnim}
.go_h:
  LDA #2                        ; horizontal rush
  STA $0468,x
  LDA #$03
  JMP {Obj_SetAnim}

.rush_h:
  LDA $0420,x
  CMP #1
  BEQ .rh_r
  LDA $0330,x
  SEC
  SBC #4
  CMP #36
  BCC .rh_wall
  STA $0330,x
  JMP .rh_chk
.rh_r:
  LDA $0330,x
  CLC
  ADC #4
  CMP #220
  BCS .rh_wall
  STA $0330,x
.rh_chk:
  LDA $0498,x
  CMP #4
  BCS .rh_ret
  LDA $0330,x
  SEC
  SBC $0330
  CLC
  ADC #16
  CMP #32
  BCS .rh_ret
  LDA #1
  STA $0468,x
  LDA #0
  STA $0480,x
  LDA #$01
  JMP {Obj_SetAnim}
.rh_ret:
  RTS
.rh_wall:
  LDA #10
  STA {DR_QUAKE}
  LDA #$2B
  JSR Sound_Play
  LDA #1
  STA $0468,x
  LDA #0
  STA $0480,x
  LDA #$01
  JMP {Obj_SetAnim}

.rush_up:
  LDA $0378,x
  SEC
  SBC #4
  CMP #44
  BCC .ru_hit
  STA $0378,x
  RTS
.ru_hit:
  LDA #44
  STA $0378,x
  JMP .v_slam

.rush_dn:
  LDA $0378,x
  CLC
  ADC #4
  CMP #140
  BCS .rd_hit
  STA $0378,x
  RTS
.rd_hit:
  LDA #140
  STA $0378,x
.v_slam:
  LDA #12
  STA {DR_QUAKE}
  LDA #$2B
  JSR Sound_Play
  JSR Ballos_SpawnWaves
  LDA #1
  STA $0468,x
  LDA #0
  STA $0480,x
  LDA #$01
  JMP {Obj_SetAnim}

.light:
  INC $0480,x
  LDA $0480,x
  CMP #25
  BNE +
  LDA #48
  JSR Ballos_SpawnBolt
  LDA #128
  JSR Ballos_SpawnBolt
  LDA #208
  JSR Ballos_SpawnBolt
+
  CMP #50
  BNE +
  LDA #88
  JSR Ballos_SpawnBolt
  LDA #168
  JSR Ballos_SpawnBolt
+
  CMP #75
  BCC .lret
  LDA #0
  STA $0468,x
  STA $0480,x
  LDA $0450,x
  STA $04E0,x
  LDA #$14
  JMP {Obj_SetAnim}
.lret:
  RTS

; ============================================================================
; Phase 2: BossBallos.cpp case 100..204 — Giant Stone Crush-Jumps + Ceiling Skulls
; ============================================================================
Ballos_P2:
  LDA $0468,x
  BEQ .p2_wait
  CMP #1
  BEQ .p2_fall
  CMP #2
  BNE +
  JMP .p2_open
+
  JMP .p2_jump
.p2_wait:
  INC $0480,x
  LDA $0480,x
  CMP #24
  BCC .p2_wret
  LDA #1
  STA $0468,x
  LDA #0
  STA $0480,x
  STA $04C8,x
  STA $04E0,x
.p2_wret:
  RTS
.p2_fall:
  LDA $04E0,x
  CLC
  ADC #$30
  STA $04E0,x
  BCC +
  INC $04C8,x
+
  LDA $0378,x
  CLC
  ADC $04C8,x
  CMP #136
  BCS .p2_land
  STA $0378,x
  RTS
.p2_land:
  LDA #136
  STA $0378,x
  LDA #14
  STA {DR_QUAKE}
  LDA #$2B
  JSR Sound_Play
  JSR Ballos_SpawnSkull
  INC $0498,x
  LDA $0498,x
  CMP #4
  BCS .p2_vuln
  ; Launch next crush-jump toward Mega Man
  LDA #3
  STA $0468,x
  LDA #$FC                      ; vy = -4 px/tick
  STA $04C8,x
  LDA #0
  STA $04E0,x
  LDA $0330
  CMP $0330,x
  LDA #2
  BCS +
  LDA #$FE
+
  STA $04B0,x
  RTS
.p2_vuln:
  LDA #0
  STA $0498,x
  STA $0480,x
  LDA #2
  STA $0468,x
  LDA #$C1                      ; open eyes = vulnerable!
  STA $0408,x
  LDA #$0B
  JMP {Obj_SetAnim}
.p2_open:
  INC $0480,x
  LDA $0480,x
  CMP #90
  BCC .p2ret
  LDA #0
  STA $0480,x
  LDA #3
  STA $0468,x
  LDA #$81                      ; close eyes during jumps
  STA $0408,x
  LDA #$FC
  STA $04C8,x
  LDA #0
  STA $04E0,x
  LDA $0330
  CMP $0330,x
  LDA #2
  BCS +
  LDA #$FE
+
  STA $04B0,x
  LDA #$0A
  JMP {Obj_SetAnim}
.p2_jump:
  LDA $0330,x
  CLC
  ADC $04B0,x
  CMP #40
  BCC +
  CMP #217
  BCS +
  STA $0330,x
+
  LDA $04E0,x
  CLC
  ADC #$28
  STA $04E0,x
  BCC +
  INC $04C8,x
+
  LDA $0378,x
  CLC
  ADC $04C8,x
  CMP #136
  BCC +
  JMP .p2_land
+
  STA $0378,x
.p2ret:
  RTS

; ============================================================================
; Phase 3: BossBallos.cpp case 300..314 — Perimeter Roll + Orbiting Eyes + Skulls
; ============================================================================
Ballos_P3:
  INC $04F8,x                   ; advance eye orbit angle
  INC $04F8,x
  LDA $0468,x
  BEQ .r_floor
  CMP #1
  BEQ .r_right
  CMP #2
  BEQ .r_ceil
  ; Edge 3: left wall descending
  LDA $0378,x
  CLC
  ADC #2
  CMP #136
  BCC .set_y3
  LDA #136
  STA $0378,x
  LDA #0
  BEQ .corner
.r_floor:
  LDA $0330,x
  CLC
  ADC #2
  CMP #216
  BCC .set_x3
  LDA #216
  STA $0330,x
  LDA #1
  BNE .corner
.r_right:
  LDA $0378,x
  SEC
  SBC #2
  CMP #48
  BCS .set_y3
  LDA #48
  STA $0378,x
  LDA #2
  BNE .corner
.r_ceil:
  INC $0480,x
  LDA $0480,x
  AND #$1F
  BNE +
  JSR Ballos_SpawnSkull
+
  LDA $0330,x
  SEC
  SBC #2
  CMP #40
  BCS .set_x3
  LDA #40
  STA $0330,x
  LDA #3
.corner:
  STA $0468,x
  LDA #10
  STA {DR_QUAKE}
  LDA #$2B
  JMP Sound_Play
.set_x3:
  STA $0330,x
  RTS
.set_y3:
  STA $0378,x
  RTS

; ============================================================================
; Phase 4: BossBallos.cpp case 400..421 — Crimson Hover + Platforms + Spikes + Bats/Lightning
; ============================================================================
Ballos_P4:
  INC $04F8,x                   ; advance platform orbit angle
  INC $0480,x
  LDA $0468,x
  BNE .p4_open
  ; Closed crimson eyes (60 ticks), then open
  LDA $0480,x
  CMP #60
  BCC .p4ret
  LDA #1
  STA $0468,x
  LDA #0
  STA $0480,x
  LDA #$C1
  STA $0408,x
  LDA #$0D
  JMP {Obj_SetAnim}
.p4_open:
  LDA $0480,x
  CMP #30
  BEQ .p4_bat
  CMP #60
  BEQ .p4_bolt
  CMP #90
  BEQ .p4_bat
  CMP #120
  BCC .p4ret
  LDA #0
  STA $0468,x
  STA $0480,x
  LDA #$81
  STA $0408,x
  LDA #$0C
  JMP {Obj_SetAnim}
.p4_bat:
  JMP Ballos_SpawnBat
.p4_bolt:
  LDA $0330
  JMP Ballos_SpawnBolt
.p4ret:
  RTS

; ============================================================================
; Helpers & Sub-Objects (Waves, Bones, Bolts, Skulls, Orbiting Eyes, Platforms, Spikes, Bats)
; ============================================================================
Ballos_Face:
  JSR $F4DC
  JMP $F4F6

Ballos_ClearSubs:
  LDY #22
.cl:
  LDA $0300,y
  CMP #$C4
  BNE +
  LDA #0
  STA $0300,y
+
  DEY
  CPY #7
  BNE .cl
  RTS

Ballos_Spawn:
  PHA
  JSR {Obj_Free}
  PLA
  BCS .fail
  JSR {Obj_AtMe}
  LDA #$C4
  STA $0300,y
  LDA #$8F
  STA $0408,y
  LDA #1
  STA $0450,y
  LDA #0
  STA $0480,y
  CLC
.fail:
  RTS

Ballos_SpawnWaves:
  LDA #0
  JSR .one
  LDA #1
.one:
  PHA
  LDA #$08
  JSR Ballos_Spawn
  PLA
  BCS .wret
  STA $0420,y
  LDA #Ballos_WaveTick
  STA $0588,y
  LDA #Ballos_WaveTick>>8
  STA $05A0,y
.wret:
  RTS

Ballos_WaveTick:
  LDA $0317
  CMP #$C4
  BNE .kill
  INC $0480,x
  LDA $0480,x
  AND #7
  CMP #1
  BNE .move
  JSR Ballos_SpawnBone
.move:
  LDA $0420,x
  BNE .wr
  LDA $0330,x
  SEC
  SBC #2
  CMP #24
  BCC .kill
  STA $0330,x
  RTS
.wr:
  LDA $0330,x
  CLC
  ADC #2
  CMP #232
  BCS .kill
  STA $0330,x
  RTS
.kill:
  JMP $DC00
  warnpc $C000

org $AD00
Ballos_SpawnBone:
  LDA #$07
  JSR Ballos_Spawn
  BCS .bret
  LDA #$FD                      ; upward arc -3 px/f
  STA $04C8,y
  LDA #0
  STA $04E0,y
  LDA $0420,x
  BNE +
  LDA #$FF
  BNE .bx
+
  LDA #1
.bx:
  STA $04B0,y
  LDA #Ballos_BoneTick
  STA $0588,y
  LDA #Ballos_BoneTick>>8
  STA $05A0,y
.bret:
  RTS

Ballos_BoneTick:
  LDA $0317
  CMP #$C4
  BNE .bkill
  LDA $0330,x
  CLC
  ADC $04B0,x
  CMP #20
  BCC .bkill
  CMP #236
  BCS .bkill
  STA $0330,x
  LDA $04E0,x
  CLC
  ADC #$20
  STA $04E0,x
  BCC +
  INC $04C8,x
+
  LDA $0378,x
  CLC
  ADC $04C8,x
  CMP #184
  BCS .bkill
  STA $0378,x
  RTS
.bkill:
  JMP $DC00

Ballos_SpawnBolt:
  STA $0F
  LDA {BALLOS_PHASE}
  CMP #3
  LDA #$09
  BCC +
  LDA #$13
+
  JSR Ballos_Spawn
  BCS .lret
  LDA $0F
  STA $0330,y
  LDA #32
  STA $0378,y
  LDA #Ballos_BoltTick
  STA $0588,y
  LDA #Ballos_BoltTick>>8
  STA $05A0,y
  LDA #$22
  JMP Sound_Play
.lret:
  RTS

Ballos_BoltTick:
  LDA $0317
  CMP #$C4
  BNE .lkill
  LDA $0378,x
  CLC
  ADC #5
  CMP #184
  BCS .lkill
  STA $0378,x
  RTS
.lkill:
  JMP $DC00

Ballos_SpawnSkull:
  LDA #$0F
  JSR Ballos_Spawn
  BCS .sret
  LDA $95
  EOR $0330
  AND #$7F
  CLC
  ADC #48
  STA $0330,y
  LDA #32
  STA $0378,y
  LDA #0
  STA $04C8,y
  STA $04E0,y
  LDA #Ballos_SkullTick
  STA $0588,y
  LDA #Ballos_SkullTick>>8
  STA $05A0,y
.sret:
  RTS

Ballos_SkullTick:
  LDA $0317
  CMP #$C4
  BNE .skill
  LDA $04E0,x
  CLC
  ADC #$18
  STA $04E0,x
  BCC +
  INC $04C8,x
+
  LDA $0378,x
  CLC
  ADC $04C8,x
  CMP #184
  BCS .skill
  STA $0378,x
  RTS
.skill:
  JMP $DC00

Ballos_SpawnEyes:
  LDA #0
  JSR .eye
  LDA #64
  JSR .eye
  LDA #128
  JSR .eye
  LDA #192
.eye:
  PHA
  LDA #$0E
  JSR Ballos_Spawn
  PLA
  BCS .eret
  STA $0498,y                   ; phase offset
  LDA #$C1                      ; shootable orbiting eye
  STA $0408,y
  LDA #6
  STA $0450,y
  LDA #Ballos_EyeTick
  STA $0588,y
  LDA #Ballos_EyeTick>>8
  STA $05A0,y
.eret:
  RTS

Ballos_EyeTick:
  LDA $0317
  CMP #$C4
  BNE .ekill
  LDA {BALLOS_PHASE}
  CMP #2
  BNE .ekill
  LDA $04F8+$17
  CLC
  ADC $0498,x
  LSR
  LSR
  LSR
  AND #$1F
  TAY
  LDA Ballos_Cos,y
  CLC
  ADC $0330+$17
  STA $0330,x
  LDA Ballos_Sin,y
  CLC
  ADC $0378+$17
  STA $0378,x
  RTS
.ekill:
  JMP $DC00

Ballos_SpawnP4:
  ; 2 orbiting platforms ($10) + 4 floor spikes ($11)
  LDA #0
  JSR .plat
  LDA #128
  JSR .plat
  LDA #52
  JSR .spk
  LDA #100
  JSR .spk
  LDA #156
  JSR .spk
  LDA #204
.spk:
  PHA
  LDA #$11
  JSR Ballos_Spawn
  PLA
  BCS .p4sret
  STA $0330,y
  LDA #152
  STA $0378,y
  LDA #Ballos_SpikeTick
  STA $0588,y
  LDA #Ballos_SpikeTick>>8
  STA $05A0,y
.p4sret:
  RTS
.plat:
  PHA
  LDA #$10
  JSR Ballos_Spawn
  PLA
  BCS .p4sret
  STA $0498,y
  LDA #0                        ; visual/non-hurting platform marker
  STA $0408,y
  LDA #Ballos_PlatTick
  STA $0588,y
  LDA #Ballos_PlatTick>>8
  STA $05A0,y
  RTS

Ballos_SpikeTick:
  LDA $0317
  CMP #$C4
  BNE +
  RTS
+
  JMP $DC00

Ballos_PlatTick:
  LDA $0317
  CMP #$C4
  BNE .pkill
  LDA $04F8+$17
  CLC
  ADC $0498,x
  LSR
  LSR
  LSR
  AND #$1F
  TAY
  LDA Ballos_Cos,y
  CLC
  ADC $0330+$17
  STA $0330,x
  LDA Ballos_Sin,y
  CLC
  ADC $0378+$17
  STA $0378,x
  RTS
.pkill:
  JMP $DC00

Ballos_SpawnBat:
  LDA #$12
  JSR Ballos_Spawn
  BCS .btret
  LDA $0330
  CMP $0330,x
  LDA #2
  BCS +
  LDA #$FE
+
  STA $04B0,y
  LDA #Ballos_BatTick
  STA $0588,y
  LDA #Ballos_BatTick>>8
  STA $05A0,y
  LDA #$22
  JMP Sound_Play
.btret:
  RTS

Ballos_BatTick:
  LDA $0317
  CMP #$C4
  BNE .btkill
  LDA $0330,x
  CLC
  ADC $04B0,x
  CMP #20
  BCC .btkill
  CMP #236
  BCS .btkill
  STA $0330,x
  INC $0480,x
  LDA $0480,x
  LSR
  LSR
  AND #$1F
  TAY
  LDA Ballos_Sin,y
  CMP #$80
  ROR
  CMP #$80
  ROR
  CLC
  ADC #120
  STA $0378,x
  RTS
.btkill:
  JMP $DC00

; Upload 80 tiles (5 pages) to PPU $1A00-$1EFF from PRG bank A, $8000-window page Y.
Ballos_LoadP1Tiles:
  LDA #$6F
  LDY #$9B
  BNE Ballos_LoadTiles
Ballos_LoadP2Tiles:
  LDY #7
.p2pal:
  LDA Ballos_P2Pal,y
  STA $0618,y
  STA $0638,y
  DEY
  BPL .p2pal
  LDA #$FF
  STA $18
  LDA #$63
  LDY #$9B
Ballos_LoadTiles:
  STA $0F
  STY $0E
  TXA
  PHA
  JSR $C369
  LDA $F5
  PHA
  LDA $0F
  STA $F5
  JSR $FF37
  LDA $2002
  LDA #$1A
  STA $2006
  LDA #0
  STA $2006
  STA $00
  LDA $0E
  STA $01
  LDX #5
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

; 32-step signed orbit table (R = 36 px) for Phase 3 orbiting eyes & Phase 4 platforms.
Ballos_Cos:
  db 36,35,33,30,25,20,14,7,0,249,242,236,231,226,223,221
  db 220,221,223,226,231,236,242,249,0,7,14,20,25,30,33,35
Ballos_Sin:
  db 0,7,14,20,25,30,33,35,36,35,33,30,25,20,14,7
  db 0,249,242,236,231,226,223,221,220,221,223,226,231,236,242,249
Ballos_P2Pal:
  db $0F,$07,$17,$27, $0F,$06,$16,$30          ; tools/source_palette.py BALLOS_P2
  warnpc $B000
