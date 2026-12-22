; =============================================================================
; Authentic Super Mario Bros. 3 (SMB3) World 2 Desert Land Enemies — Stage 3
; =============================================================================
; Replaces the 5 vanilla enemy map IDs in Stage 3 (bank $23) with unused IDs
; $21-$26 (keeping map $01 moving platforms intact), running decomp-exact SMB3
; physics/state machines ported from captainsouthbird/smb3:
;
;   map $21 (species 0): Goomba                 (ObjNorm_GroundTroop, prg004.asm:4001)
;   map $22 (species 1): Green Paratroopa Hop   (OBJ_PARATROOPAGREENHOP, prg004.asm:4097)
;   map $23 (species 2): Red Paratroopa Fly     (ObjNorm_FlyingRedTroopa, prg004.asm:3939)
;   map $24 (species 3): Red Koopa Troopa       (ObjNorm_RedTroopa, prg004.asm:3788)
;   map $25 (species 4): Boomerang Bro          (ObjNorm_BoomerangBro, prg004.asm:902)
;   map $26 (species 5): Dry Bones              (ObjNorm_DryBones, prg002.asm:4386)
;   proj $4B:            Boomerang              (SObj_Boomerang, prg007.asm:4897)
;
; Bank $44 layout (Vampire Killer damage table stays untouched at $B700-$B7FF):
;   $8000-$85FF  CHR tiles (tools/mario_enemies.py, 62/88 SMB3 + 8 platform tiles)
;   $A600-$B1FF  this AI code (warnpc $B200)
;   $B200-$B6FF  MM4 sprite/offset/anim records (hack/gen/mario_enemies_gfx.asm)
;   $B700-$B7FF  reserved for Vampire Killer damage table (tools/vk_damage_post.py)
;   $B800-$BFFF  MM4 sprite bank pointer tables

incsrc ../hack/gen/mario_enemies_gfx.asm

define ME_TYPE       $4A
define ME_PROJ_TYPE  $4B

; --- Map IDs $21-$26 (bank $38: $817F flags, $820F type, $829F $0408, $832F anim, $83BF HP, $844F var) ---
bank $38
org $817F+$21
  db $90, $90, $90, $90, $90, $90
org $820F+$21
  db {ME_TYPE}, {ME_TYPE}, {ME_TYPE}, {ME_TYPE}, {ME_TYPE}, {ME_TYPE}
org $829F+$21
  db $C1, $CB, $CB, $CB, $CB, $CB
org $832F+$21
  db {ME_A_GOOMBA}, {ME_A_GPARA}, {ME_A_RPARA}, {ME_A_RKOOPA}, {ME_A_BRO}, {ME_A_DRY}
org $83BF+$21
  db 1, 2, 2, 2, 4, 3             ; HP: Goomba 1, Koopas 2, Boomerang Bro 4, Dry Bones 3
org $844F+$21
  db 0, 1, 2, 3, 4, 5             ; species index (0..5)

; --- Runtime object tables (bank $3A) ---
bank $3A
org $85B3+{ME_TYPE}
  db $44
org $8683+{ME_TYPE}
  db MarioEn_Init
org $8753+{ME_TYPE}
  db MarioEn_Init>>8
org $84E3+{ME_TYPE}
  db $00                          ; ordinary explosion + item drop
org $8413+{ME_TYPE}
  db $03                          ; contact damage

org $85B3+{ME_PROJ_TYPE}
  db $44
org $8683+{ME_PROJ_TYPE}
  db MarioProj_Init
org $8753+{ME_PROJ_TYPE}
  db MarioProj_Init>>8
org $84E3+{ME_PROJ_TYPE}
  db $00
org $8413+{ME_PROJ_TYPE}
  db $03                          ; Boomerang contact damage

; --- Sprite bank table (bank $3F: $DFFA + type) ---
bank $3F
org $DFFA+{ME_TYPE}
  db $44
org $DFFA+{ME_PROJ_TYPE}
  db $44

; --- Weapon damage tables (banks $20-$2D, $B700 + $4A) ---
; Vampire Killer ($44:$B74A) is populated automatically by tools/vk_damage_post.py.
bank $20
org $B700+{ME_TYPE}
  db $01
bank $21
org $B700+{ME_TYPE}
  db $01
bank $22
org $B700+{ME_TYPE}
  db $01
bank $23
org $B700+{ME_TYPE}
  db $01
bank $24
org $B700+{ME_TYPE}
  db $02
bank $25
org $B700+{ME_TYPE}
  db $01
bank $26
org $B700+{ME_TYPE}
  db $01
bank $27
org $B700+{ME_TYPE}
  db $02
bank $28
org $B700+{ME_TYPE}
  db $01
bank $29
org $B700+{ME_TYPE}
  db $02
bank $2A
org $B700+{ME_TYPE}
  db $01
bank $2B
org $B700+{ME_TYPE}
  db $03
bank $2C
org $B700+{ME_TYPE}
  db $01
bank $2D
org $B700+{ME_TYPE}
  db $02

; =============================================================================
; Bank $44 ($A600-$B1FF): Decomp-Exact SMB3 Enemy & Boomerang 6502 AI
; =============================================================================
; Per-object fields (NEVER use $0390 for facing — $0390 is Y screen!):
;   $0528,x bit 6 ($40) = facing right (0 = left, $40 = right)
;   $0420,x = MM4 horizontal move dir for $F3ED (0=stop, 1=right, 2=left)
;   $0450,x = MM4 HP
;   $0480,x = species (0..5) for $4A; X-dir toggle for $4B
;   $0468,x = SMB3 Timer / Timer3 (general countdown)
;   $0498,x = SMB3 Var3/Var4/Var5 (species state / ledge flag / crumble step / Boom Var2)
;   $04B0,x = SMB3 Var4/Timer (rpara accel tick / bro throw anim timer / Boom Var3)
;   $04C8,x = SMB3 Var6 (Boomerang Bro throw counter)
;   $04E0,x = Dry Bones prev_hp / Boom SpecialObj_Data ((thrower << 4) | hold_ticks)
;
; MM4 physics convention (verified against megaman4-disassembly/bank38_3F.asm):
;   $F0F8 (vertical): $03F0,x > 0 = UP, < 0 = DOWN. Subtracts $99 (8.8 gravity).
;                     Returns Carry=1 ONLY on floor hit (and sets $03D8=$00, $03F0=$FF).
;   $F3ED (horiz):    Reads $0420,x (1=right, 2=left). Uses UNSIGNED $03A8/$03C0!
;                     Returns Carry=1 on wall hit. Overwrites $0528,x bit 6!

bank $44
org $A600

MarioEn_Init:
  ; Species 0..5 map directly to consecutive anim IDs $01..$06
  LDA $0558,x
  SEC
  SBC #$01
  CMP #6
  BCC .sp_ok
  LDA #0
.sp_ok:
  STA $0480,x
  LDA #0
  STA $0420,x
  STA $0468,x
  STA $0498,x
  STA $04B0,x
  STA $04C8,x
  STA $04E0,x
  STA $03A8,x
  STA $03C0,x
  STA $03D8,x
  STA $03F0,x
  ; Hitbox: $C1 for small Goomba (species 0), $CB for tall enemies (species 1..5)
  LDA $0480,x
  BEQ .hb_sm
  LDA #$CB
  BNE .hb_st
.hb_sm:
  LDA #$C1
.hb_st:
  STA $0408,x
  ; ObjInit_GroundTroop / ObjInit_TowardsPlayer: face Mega Man on spawn
  JSR ME_FacePlayer
  ; Install tick pointer
  LDA #MarioEn_Tick
  STA $0588,x
  LDA #MarioEn_Tick>>8
  STA $05A0,x
  ; Per-species init
  LDA $0480,x
  CMP #2
  BEQ .init_rpara
  CMP #3
  BEQ .init_rkoopa
  CMP #4
  BEQ .init_bro
  CMP #5
  BEQ .init_dry
  RTS
.init_rpara:
  ; ObjNorm_FlyingRedTroopa starts at vy=0, Var3=0, Timer=0 (accelerates down first)
  RTS
.init_rkoopa:
  ; Start Var4=1 so spawning slightly above ground lands cleanly before arming ledge turn
  LDA #1
  STA $0498,x
  RTS
.init_bro:
  ; ObjInit_BoomerangBro: Var5 = pseudo-random start state, Timer3 = $10
  LDA $95
  EOR $0330,x
  STA $0498,x
  LDA #$10
  STA $0468,x
  LDA $95
  EOR $0378,x
  STA $04C8,x
  RTS
.init_dry:
  ; Record initial HP so non-lethal hits trigger the SMB3 crumble sequence
  LDA $0450,x
  STA $04E0,x
  RTS

MarioEn_Tick:
  LDA $0480,x
  BNE +
  JMP ME_Goomba
+
  CMP #1
  BNE +
  JMP ME_GreenPara
+
  CMP #2
  BNE +
  JMP ME_RedPara
+
  CMP #3
  BNE +
  JMP ME_RedKoopa
+
  CMP #4
  BNE +
  JMP ME_BoomerangBro
+
  JMP ME_DryBones

; =============================================================================
; Species 0: SMB3 Goomba (ObjNorm_GroundTroop, prg004.asm:4001-4149)
;   XVel = ±$08 (0.5 px/f), gravity = $03 ($30 8.8), max fall = $40 ($0400 8.8)
; =============================================================================
ME_Goomba:
  JSR ME_SetWalkSpeedFromFacing
  LDA #$30                        ; SMB3 OBJECT_FALLRATE = $03
  LDY #$0E                        ; small 16x16 floor probe (+8)
  JSR ME_MoveVert
  LDY #$20                        ; small wall probe (+8/-8, y=-5)
  JSR ME_MoveHoriz
  BCC .ok
  JSR ME_FlipFace
.ok:
  RTS

; =============================================================================
; Species 1: SMB3 Green Paratroopa Hop (OBJ_PARATROOPAGREENHOP, prg004.asm:4097)
;   XVel = ±$08 (0.5 px/f), floatier gravity = $02 ($20 8.8 = FALLRATE - DEC YVel),
;   hops on landing with SMB3 vy = -$30 (MM4 +$0300).
; =============================================================================
ME_GreenPara:
  JSR ME_SetWalkSpeedFromFacing
  LDA #$20                        ; SMB3 float: $03 - $01 = $02
  LDY #$0A                        ; tall floor probe (+16)
  JSR ME_MoveVert
  BCC .air
  ; Hit floor -> SMB3 hop vy = -$30 (MM4 +$0300 upward)
  LDA #$00
  STA $03D8,x
  LDA #$03
  STA $03F0,x
.air:
  LDY #$22                        ; tall wall probe (+8/-8, y=-9/+9)
  JSR ME_MoveHoriz
  BCC .ok
  JSR ME_FlipFace
.ok:
  RTS

; =============================================================================
; Species 2: SMB3 Flying Red Paratroopa (ObjNorm_FlyingRedTroopa, prg004.asm:3939)
;   Uses SMB3 YVel sign in $03D8/$03F0 (+$0010 = down, -$0010 = up).
;   Every 4 ticks accelerates ±$01 (4.4 = ±$0010) to ±$10 (±$0100), Timer=$30 hold.
; =============================================================================
ME_RedPara:
  JSR ME_MoveYRaw
  LDA $0468,x
  BEQ .accel
  DEC $0468,x
  RTS
.accel:
  INC $04B0,x
  LDA $04B0,x
  AND #$03
  BNE .done
  LDA $0498,x
  AND #$01
  BNE .up
  ; Accelerate downward (+$0010) until vy_hi == +1 ($0100)
  LDA $03D8,x
  CLC
  ADC #$10
  STA $03D8,x
  LDA $03F0,x
  ADC #$00
  STA $03F0,x
  CMP #$01
  BNE .done
  JMP .rev
.up:
  ; Accelerate upward (-$0010) until vy_hi == -1 ($FF00)
  LDA $03D8,x
  SEC
  SBC #$10
  STA $03D8,x
  LDA $03F0,x
  SBC #$00
  STA $03F0,x
  CMP #$FF
  BNE .done
.rev:
  INC $0498,x
  LDA #$30
  STA $0468,x
.done:
  RTS

; =============================================================================
; Species 3: SMB3 Red Koopa Troopa (ObjNorm_RedTroopa, prg004.asm:3788-3860)
;   XVel = ±$08 (0.5 px/f), turns at walls AND ledges (double undo step).
; =============================================================================
ME_RedKoopa:
  JSR ME_SetWalkSpeedFromFacing
  LDA #$30                        ; SMB3 OBJECT_FALLRATE = $03
  LDY #$0A                        ; tall floor probe (+16)
  JSR ME_MoveVert
  BCC .no_floor
  ; On ground: arm ledge detector (Var4 = 0)
  LDA #0
  STA $0498,x
  JMP .wall
.no_floor:
  ; PRG004_B283: turn around once when stepping off a ledge and undo 2 steps (1 px)
  LDA $0498,x
  BNE .wall
  INC $0498,x
  JSR ME_FlipFace
  LDA #0
  STA $03D8,x
  STA $03F0,x
  JSR ME_SetWalkSpeedFromFacing
  JSR ME_StepBackX
  JSR ME_StepBackX
.wall:
  LDY #$22
  JSR ME_MoveHoriz
  BCC .ok
  JSR ME_FlipFace
.ok:
  RTS

; =============================================================================
; Species 4: SMB3 Boomerang Bro (ObjNorm_BoomerangBro, prg004.asm:902-1008)
;   Faces Mega Man every 16 frames (preserved across $F3ED!).
;   4-state cycle: Stop ($10f) -> Walk Right ($40f) -> Stop ($10f) -> Walk Left ($40f).
;   Throws $4B Boomerang with 15-frame wind-up (ThrowTimer=$0F).
; =============================================================================
ME_BoomerangBro:
  LDA #$30
  LDY #$0A
  JSR ME_MoveVert
  LDA #0
  ADC #0
  STA $01                         ; $01 = 1 if on ground
  ; Face player every 16 frames (Counter_1 & $0F == 0)
  LDA $95
  AND #$0F
  BNE .no_face
  JSR ME_FacePlayer
.no_face:
  LDA $0498,x
  AND #$03
  BEQ .stop
  CMP #2
  BEQ .stop
  ; Walk state (1 = right, 3 = left)
  CMP #1
  BNE .wl
  LDA #1
  STA $0420,x
  JMP .wmove
.wl:
  LDA #2
  STA $0420,x
.wmove:
  LDA #$80                        ; unsigned 0.5 px/f
  STA $03A8,x
  LDA #$00
  STA $03C0,x
  ; Preserve facing toward Mega Man across $F3ED (which overwrites $0528 bit 6)
  LDA $0528,x
  PHA
  LDY #$22
  JSR $F3ED
  PLA
  STA $0528,x
  ; Periodic little hop: 1:256 ticks, 50/50 chance, only on ground
  LDA $01
  BEQ .no_hop
  LDA $95
  BNE .no_hop
  EOR $0330,x
  BPL .no_hop
  LDA #$00
  STA $03D8,x
  LDA #$03                        ; MM4 +$0300 = SMB3 -$30
  STA $03F0,x
.no_hop:
  ; Count down walk timer ($40 ticks -> next state Stop with Timer3=$10)
  LDA $0468,x
  BEQ .end_walk
  DEC $0468,x
  JMP .throw_chk
.end_walk:
  INC $0498,x
  LDA #$10
  STA $0468,x
.throw_chk:
  ; PRG004_A506: Var6++; if (old Var6 & $BF) == $1F -> wind up and throw Boomerang
  LDA $04C8,x
  INC $04C8,x
  AND #$BF
  CMP #$1F
  BNE .sync_anim
  LDA #$0F
  STA $04B0,x                     ; ThrowTimer = $0F
  JSR ME_ThrowBoomerang
  JMP .sync_anim
.stop:
  LDA #0
  STA $0420,x
  STA $03A8,x
  STA $03C0,x
  LDA $0468,x
  BEQ .end_stop
  DEC $0468,x
  JMP .sync_anim
.end_stop:
  INC $0498,x
  LDA #$40
  STA $0468,x
.sync_anim:
  ; EnemyBro_DrawAndHandleBump: throw pose while ThrowTimer > 0, else walk or stop
  LDA $04B0,x
  BEQ .an_nothrow
  DEC $04B0,x
  LDA #{ME_A_BRO_TH}
  JMP ME_SwitchAnim
.an_nothrow:
  LDA $0498,x
  AND #$01
  BEQ .an_stop
  LDA #{ME_A_BRO}
  JMP ME_SwitchAnim
.an_stop:
  LDA #{ME_A_BRO_STOP}
  JMP ME_SwitchAnim

; =============================================================================
; Species 5: SMB3 Dry Bones (ObjNorm_DryBones / ObjHit_DryBones, prg002.asm:4383)
;   Walks ±$08 (0.5 px/f), turns at walls. Any non-lethal hit triggers the full
;   SMB3 crumble -> flat bone pile ($FFf) -> shake -> reassemble sequence.
; =============================================================================
ME_DryBones_Timers:
  db $10, $0A, $06, $06, $06, $06, $FF, $0A
ME_DryBones_Anims:
  db {ME_A_DRY}, {ME_A_DRY_C0}, {ME_A_DRY_C1}, {ME_A_DRY_C1}, {ME_A_DRY_C1}, {ME_A_DRY_C1}, {ME_A_DRY_C1}, {ME_A_DRY_C0}

ME_DryBones:
  ; Detect non-lethal hit (HP dropped below prev_hp while standing)
  LDA $0498,x
  BNE .crumbled
  LDA $0450,x
  CMP $04E0,x
  BCS .walk
  ; Took a hit and survived: enter SMB3 crumble state (Var5 = 9, harmless while crumbled)
  STA $04E0,x
  LDA #9
  STA $0498,x
  LDA #0
  STA $0468,x
  STA $0408,x                     ; unshootable & safe to walk past while crumbled
  STA $0420,x
  STA $03A8,x
  STA $03C0,x
  RTS
.crumbled:
  ; Keep resting on floor with gravity
  LDA #0
  STA $0420,x
  STA $03A8,x
  STA $03C0,x
  LDA #$30
  LDY #$0A
  JSR ME_MoveVert
  LDA $0468,x
  BEQ .next_step
  DEC $0468,x
  ; Subtle 1px shake during Var5 = 3..6 before reassembling
  LDA $0498,x
  CMP #3
  BCC .ret
  CMP #7
  BCS .ret
  LDA $0468,x
  AND #$01
  BNE .ret
  LDA $0468,x
  AND #$02
  BEQ .sh_l
  INC $0330,x
  RTS
.sh_l:
  DEC $0330,x
.ret:
  RTS
.next_step:
  DEC $0498,x
  BNE .reassemble
  ; Fully reassembled: face Mega Man, restore hitbox & walk anim
  JSR ME_FacePlayer
  LDA #$CB
  STA $0408,x
  LDA $0450,x
  STA $04E0,x
  LDA #{ME_A_DRY}
  JMP ME_SwitchAnim
.reassemble:
  LDY $0498,x
  DEY
  LDA ME_DryBones_Timers,y
  STA $0468,x
  LDA ME_DryBones_Anims,y
  JMP ME_SwitchAnim
.walk:
  STA $04E0,x
  JSR ME_SetWalkSpeedFromFacing
  LDA #$30
  LDY #$0A
  JSR ME_MoveVert
  LDY #$22
  JSR ME_MoveHoriz
  BCC .ok
  JSR ME_FlipFace
.ok:
  RTS

; =============================================================================
; Helpers
; =============================================================================
ME_SwitchAnim:
  CMP $0558,x
  BEQ .same
  JMP $F446
.same:
  RTS

ME_FlipFace:
  LDA $0528,x
  EOR #$40
  STA $0528,x
  RTS

ME_FacePlayer:
  LDA $0348
  CMP $0348,x
  BNE .hi
  LDA $0330
  CMP $0330,x
  BCS .r
.l:
  LDA $0528,x
  AND #$BF
  STA $0528,x
  RTS
.hi:
  BCC .l
.r:
  LDA $0528,x
  ORA #$40
  STA $0528,x
  RTS

ME_SetWalkSpeedFromFacing:
  ; Unsigned 0.5 px/f for MM4 $F3ED (SMB3 GroundTroop_XVel = ±$08)
  LDA #$80
  STA $03A8,x
  LDA #$00
  STA $03C0,x
  LDA $0528,x
  AND #$40
  BNE .right
  LDA #2                          ; left
  STA $0420,x
  RTS
.right:
  LDA #1                          ; right
  STA $0420,x
  RTS

ME_MoveVert:
  ; In: A = gravity byte for $99, Y = vertical probe index
  ; Out: Carry = 1 if floor hit (and $03D8/$03F0 set to $00/$FF)
  STA $00
  LDA $99
  PHA
  LDA $00
  STA $99
  JSR $F0F8
  ; Save Carry (floor hit) in $00 before clamping max fall
  LDA #0
  ADC #0
  STA $00
  ; Clamp downward speed to SMB3 OBJECT_MAXFALL = $40 (MM4 -$0400 -> $FC/$00)
  LDA $03F0,x
  BPL .no_clamp
  CMP #$FC
  BCS .no_clamp
  LDA #$FC
  STA $03F0,x
  LDA #$00
  STA $03D8,x
.no_clamp:
  PLA
  STA $99
  LDA $00
  LSR                             ; Carry = floor hit
  RTS

ME_MoveHoriz:
  ; In: Y = horizontal probe index ($20 small, $22 tall)
  ; Out: Carry = 1 if wall hit
  JMP $F3ED

ME_StepBackX:
  ; Move 0.5 px in current facing direction (undo Red Koopa step off ledge)
  LDA $0420,x
  CMP #1
  BEQ .sb_r
  LDA $0318,x
  SEC
  SBC #$80
  STA $0318,x
  LDA $0330,x
  SBC #$00
  STA $0330,x
  BCS .sb_done
  DEC $0348,x
  RTS
.sb_r:
  LDA $0318,x
  CLC
  ADC #$80
  STA $0318,x
  LDA $0330,x
  ADC #$00
  STA $0330,x
  BCC .sb_done
  INC $0348,x
.sb_done:
  RTS

ME_MoveYRaw:
  ; Signed SMB3 YVel in $03D8/$03F0 (+down, -up)
  LDA $03D8,x
  CLC
  ADC $0360,x
  STA $0360,x
  LDA $03F0,x
  ADC $0378,x
  STA $0378,x
  RTS

ME_MoveXRaw:
  ; Signed SMB3 XVel in $03A8/$03C0 (+right, -left)
  LDA $03A8,x
  CLC
  ADC $0318,x
  STA $0318,x
  LDA $03C0,x
  ADC $0330,x
  STA $0330,x
  LDA $03C0,x
  BMI .neg
  BCC .ok
  INC $0348,x
.ok:
  RTS
.neg:
  BCS .ok
  DEC $0348,x
  RTS

; =============================================================================
; Spawn SMB3 Boomerang ($4B) — prg004.asm BoomerangBro_ThrowBoomerang
; =============================================================================
ME_ThrowBoomerang:
  LDY #$0F
.find_slot:
  LDA $0300,y
  BEQ .got_slot
  DEY
  CPY #$03
  BCS .find_slot
  RTS
.got_slot:
  LDA #{ME_PROJ_TYPE}
  STA $0300,y
  LDA $0330,x
  STA $0330,y
  LDA $0348,x
  STA $0348,y
  LDA $0378,x
  SEC
  SBC #5
  STA $0378,y
  LDA $0390,x
  STA $0390,y
  LDA #0
  STA $0318,y
  STA $0360,y
  STA $04B0,y                     ; SpecialObj_Var3 = 0
  STA $0408,y                     ; harmless during 15-frame wind-up!
  LDA #$40                        ; SpecialObj_Timer = $40
  STA $0468,y
  ; MM4 enemy slots run up to 23 ($17), so store full thrower slot in $04C8,y
  ; and wind-up countdown ($0F..0) in $04E0,y (do NOT nibble-pack!).
  TXA
  STA $04C8,y
  LDA #$0F
  STA $04E0,y
  ; Initial velocity toward player: vx = ±$20 (±$0200), Var2 = 0 (left) / 1 (right)
  LDA $0528,x
  AND #$40
  BNE .br_r
  LDA #$00
  STA $03A8,y
  LDA #$FE                        ; -$0200 (left)
  STA $03C0,y
  LDA #0                          ; Var2 = 0 (accel +$0010 right)
  STA $0498,y
  JMP .br_vy
.br_r:
  LDA #$00
  STA $03A8,y
  LDA #$02                        ; +$0200 (right)
  STA $03C0,y
  LDA #1                          ; Var2 = 1 (accel -$0010 left)
  STA $0498,y
.br_vy:
  LDA #$A0
  STA $03D8,y
  LDA #$FE                        ; -$0160 (upward arc, SMB3 -$16)
  STA $03F0,y
  LDA #MarioProj_Init
  STA $0588,y
  LDA #MarioProj_Init>>8
  STA $05A0,y
  ; Set spinning Boomerang animation
  STY $00
  TXA
  PHA
  LDX $00
  LDA #{ME_A_BOOM}
  JSR $F446
  PLA
  TAX
  RTS

; =============================================================================
; SMB3 Boomerang Projectile ($4B) — prg007.asm:4564-4656, 4886-5032
; =============================================================================
MarioProj_Init:
  LDA #MarioProj_Tick
  STA $0588,x
  LDA #MarioProj_Tick>>8
  STA $05A0,x
  RTS

MarioProj_Tick:
  ; --- Wind-up phase ($04E0,x != 0) ---
  LDA $04E0,x
  BNE .windup
  JMP .flight
.windup:
  DEC $04E0,x
  LDY $04C8,x                     ; Y = full thrower object slot (0..23)
  LDA $0300,y
  CMP #{ME_TYPE}
  BNE .kill_j
  LDA $0480,y
  CMP #4
  BNE .kill_j
  ; Position in Boomerang Bro's raised hand (Hammer_XOff: +8 left, -8 right; Y - 5)
  LDA $0528,y
  AND #$40
  BEQ .wu_l
  LDA $0330,y
  SEC
  SBC #8
  STA $0330,x
  LDA $0348,y
  SBC #0
  STA $0348,x
  ; Sync facing & throw velocity if Bro flipped during wind-up (prg007.asm:4644)
  LDA $0528,x
  ORA #$40
  STA $0528,x
  LDA #$02
  STA $03C0,x
  LDA #1
  STA $0498,x
  JMP .wu_y
.kill_j:
  JMP .bm_kill
.wu_l:
  LDA $0330,y
  CLC
  ADC #8
  STA $0330,x
  LDA $0348,y
  ADC #0
  STA $0348,x
  LDA $0528,x
  AND #$BF
  STA $0528,x
  LDA #$FE
  STA $03C0,x
  LDA #0
  STA $0498,x
.wu_y:
  LDA $0378,y
  SEC
  SBC #5
  STA $0378,x
  LDA $0390,y
  STA $0390,x
  ; Activate collision when wind-up completes
  LDA $04E0,x
  BNE .wu_ret
  LDA {W_STATE}
  CMP #3
  BNE +
  CPX {W_CHILD}
  BEQ .wu_ret
+
  LDA #$8F                        ; unshootable, hurts Mega Man
  STA $0408,x
.wu_ret:
  RTS

  ; --- Flight phase (SObj_Boomerang, prg007.asm:4927-5030) ---
.flight:
  ; X acceleration curve: when Timer==0 and Var2 >= 0, accel ±$0010 to ±$0200
  LDA $0498,x
  BMI .bm_y
  LDA $0468,x
  BEQ .bm_xacc
  DEC $0468,x
  JMP .bm_y
.bm_xacc:
  LDA $0498,x
  AND #$01
  BNE .bm_xdec
  ; Var2 bit 0 == 0: accel right (+$0010) until vx_hi == +$02
  LDA $03A8,x
  CLC
  ADC #$10
  STA $03A8,x
  LDA $03C0,x
  ADC #$00
  STA $03C0,x
  CMP #$02
  BNE .bm_y
  JMP .bm_xturn
.bm_xdec:
  ; Var2 bit 0 == 1: accel left (-$0010) until vx_hi == -$02 ($FE)
  LDA $03A8,x
  SEC
  SBC #$10
  STA $03A8,x
  LDA $03C0,x
  SBC #$00
  STA $03C0,x
  CMP #$FE
  BNE .bm_y
.bm_xturn:
  LDA #$30
  STA $0468,x
  INC $0498,x
  LDA $04B0,x
  BEQ .bm_y
  ; Var3 != 0: now returning (Var2 = $FF, catchable by thrower)
  LDA #$FF
  STA $0498,x
.bm_y:
  ; Y acceleration every other tick (Counter_1 & 1 == 0)
  LDA $95
  LSR
  BCS .bm_move
  LDA $04B0,x
  BEQ .bm_ya
  ; Var3 >= 1: hold level once YVel == 0
  LDA $03F0,x
  ORA $03D8,x
  BEQ .bm_move
.bm_ya:
  LDA $04B0,x
  AND #$01
  BNE .bm_ydown_neg
  ; Phase 0: YVel += +$0010 until +$0120
  LDA $03D8,x
  CLC
  ADC #$10
  STA $03D8,x
  LDA $03F0,x
  ADC #$00
  STA $03F0,x
  CMP #$01
  BNE .bm_move
  LDA $03D8,x
  CMP #$20
  BNE .bm_move
  INC $04B0,x
  JMP .bm_move
.bm_ydown_neg:
  ; Phase 1: YVel += -$0010 until -$0120 ($FEE0)
  LDA $03D8,x
  SEC
  SBC #$10
  STA $03D8,x
  LDA $03F0,x
  SBC #$00
  STA $03F0,x
  CMP #$FE
  BNE .bm_move
  LDA $03D8,x
  CMP #$E0
  BNE .bm_move
  INC $04B0,x
.bm_move:
  ; Sync horizontal flip with X velocity (prg007.asm:4678)
  LDA $03C0,x
  BMI .fl_l
  LDA $0528,x
  ORA #$40
  STA $0528,x
  JMP .fl_go
.fl_l:
  LDA $0528,x
  AND #$BF
  STA $0528,x
.fl_go:
  JSR ME_MoveXRaw
  JSR ME_MoveYRaw
  ; Offscreen horizontal kill (more than 1 screen away from camera/player)
  LDA $0348,x
  SEC
  SBC $0348
  CMP #$02
  BCC .chk_catch
  CMP #$FF
  BCS .chk_catch
  JMP .bm_kill
.chk_catch:
  ; Catch check when returning (Var2 == $FF), every other frame
  LDA $0498,x
  BPL .ret
  TXA
  ADC $95
  LSR
  BCS .ret
  LDY $04C8,x
  LDA $0300,y
  CMP #{ME_TYPE}
  BNE .ret
  LDA $0480,y
  CMP #4
  BNE .ret
  LDA $0378,x
  CLC
  ADC #8
  SEC
  SBC $0378,y
  CMP #16
  BCS .ret
  LDA $0330,x
  CLC
  ADC #8
  SEC
  SBC $0330,y
  CMP #16
  BCS .ret
.bm_kill:
  JMP $DC00                      ; clear AI pointer too before MM4 reuses this slot
.ret:
  RTS

MarioEn_CodeEnd:
  warnpc $B200
