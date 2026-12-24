; =============================================================================
; PROMPT (slot 8, $B8): the weapon of the three AI agents (stage 4). User, 2026-12-24.
; One command from each agent, by the D-pad when B is let go (hack/prompt_fire.asm):
;   B         spawn   a subagent runs along the floor, climbs steps and one wall, hits what it meets   1 unit
;   Up + B    strike  lightning falls through the whole screen, 48 px ahead                  2
;   Down + B  orbit   three stars circle outward round Mega Man                              2
;   full charge       Fast Mode: all three, faster; strike falls three times, going forward  6
; Objects of type $08 in slots 1-3; the slot is the command (1 spawn, 2 strike, 3 orbit).
; Nothing stops them: an enemy is hit again only when its hit flash is over, as with Ring
; Boomerang, whose slot this is (Wpn_Pierce). Damage: the buster's x2 / x4 / x3 (Wpn_DamageMod).
; Art: tools/weapon_gfx.py. Test: tools/verify_prompt.py.
;   $0480 frames left / age   $0498 state (spawn: 0 runs, 1 climbs, 2 ends; strike: bolts left)
;   $04B0 spawn: the height where it began to climb its wall   $0510 1 = Fast Mode
; =============================================================================
define PR_TYPE $08
define PR_RUN 150               ; frames a subagent runs
define PR_STEP 36               ; what it climbs up to here (two blocks) is a step, not its one wall
define PR_AHEAD 48              ; strike: px ahead of Mega Man
define PR_NEXT 32               ; Fast Mode: each further bolt so much further on
define PR_FALL 16               ; px a frame
define PR_ORBIT 44              ; frames the stars turn; Fast Mode: 72
define PR_ORBIT_F 72

bank $3C                        ; Player_FireWeapon by $A0
org $91EB+8
  db Wpn_FireTramp
org $91F9+8
  db Wpn_FireTramp>>8
bank $3F
org $FABE+8                     ; Weapon_HitTest: slots 1-3
  db $03
org $FD8E+8                     ; Weapon_SpendAmmo: 1 a call
  db $01
org $E002                       ; sprite bank by type ($3EDFFA + 8)
  db $78
bank $3A
org $85B3+{PR_TYPE}
  db $78
org $8683+{PR_TYPE}
  db PR_Init
org $8753+{PR_TYPE}
  db PR_Init>>8

bank $78
org $BFB9                       ; after the menu icon
PR_Cost:
  db 1, 2, 2
PR_AnimOf:
  db {PR_ANIM_RUN}, {PR_ANIM_BOLT}, {PR_ANIM_GROW}
PR_ShapeOf:                     ; hit shapes: +-6, +-22, +-10 px
  db $02, $06, $05
PR_SoundOf:
  db $21, $24, $19

; Y = command (slot), A = 1 in Fast Mode: starts it at Mega Man. X = 0 after
PR_Spawn:
  STA $01
  LDX #$00
  LDA PR_AnimOf-1,y
  JSR code_3FF452
  LDA PR_ShapeOf-1,y
  STA $0408,y
  LDA $01
  STA $0510,y
  TXA
  STA $05A0,y                   ; -> PR_Init
  LDA #{PR_TYPE}
  STA $0300,y
  LDA PR_SoundOf-1,y
  JMP Sound_Play

  warnpc $C001
org $BA80
PR_Init:
  LDA #PR_Tick
  STA $0588,x
  LDA #PR_Tick>>8
  STA $05A0,x
  LDA $0528,x                   ; bit 6: Mega Man faces right
  ASL
  ASL
  LDA #$01
  BCS +
  ASL
+
  STA $0420,x
  CPX #$02
  BCS .notsub
  LDA #{PR_RUN}
  STA $0480,x
  LDA #$00
  STA $03A8,x
  STA $03D8,x
  STA $03F0,x
  LDA $0510,x                   ; 2 px a frame, Fast Mode 3
  CLC
  ADC #$02
  STA $03C0,x
  BNE PR_Tick
.notsub:
  BNE PR_Tick                   ; orbit: its age is 0 already
  LDA $0510,x
  ASL
  ADC #$01
  STA $0498,x                   ; strike: 1 bolt, Fast Mode 3
  LDA #{PR_AHEAD}
  JSR PR_Ahead
PR_Tick:
  CPX #$02
  BEQ PR_Strike
  BCC PR_Sub
  JMP PR_Orbit

; ---- strike
PR_Strike:
  LDA $0378,x
  CLC
  ADC #{PR_FALL}
  STA $0378,x
  CMP #$E8
  BCC PR_Rts
  DEC $0498,x
  BEQ PR_Delete
  LDA #$24
  JSR Sound_Play
  LDA #{PR_NEXT}
PR_Ahead:                       ; A px on, at the top of the screen
  STA $00
  LDA #$10
  STA $0378,x
  LDA $0420,x
  LSR
  BCC PR_AheadLeft
  LDA $0330,x
  CLC
  ADC $00
  STA $0330,x
  BCC PR_Rts
  INC $0348,x
PR_Rts:
  RTS
PR_AheadLeft:
  LDA $0330,x
  SEC
  SBC $00
  STA $0330,x
  BCS PR_Rts
  DEC $0348,x
  RTS
PR_Delete:
  JMP Obj_Delete

; ---- spawn
PR_Sub:
  DEC $0480,x
  BEQ .over
  LDA $0498,x
  BEQ .run
  CMP #$02
  BEQ PR_Rts
  LDA $0378,x                   ; climbing
  CMP #$18
  BCC .poof
  LDA $0420,x
  ORA #$08
  STA $0420,x
  LDA $03C0,x
  STA $03F0,x
  LDY #$2A
  JSR $F400                     ; up, C = ceiling
  LDA #$00
  STA $03F0,x
  LDA $0420,x
  AND #$03
  STA $0420,x
  BCS .poof
  LDY #$30
  JSR Obj_MoveHorizontal
  BCS .rts                      ; still wall
  LDA $04B0,x                   ; over the top
  SEC
  SBC $0378,x
  CMP #{PR_STEP}
  LDA #$00
  STA $0498,x
  BCS +
  STA $04B0,x                   ; a step: does not count as the wall
+
  LDA #{PR_ANIM_RUN}
  JMP $F446                     ; set anim
.run:
  LDY #$2A
  JSR Obj_MoveVertical
  BCC +
  LDA #$00
  STA $03D8,x
  STA $03F0,x
+
  LDY #$30
  JSR Obj_MoveHorizontal
  BCC .rts
  LDA $04B0,x
  BNE .poof                     ; the second wall
  LDA $0378,x
  STA $04B0,x
  INC $0498,x
  LDA #{PR_ANIM_CLIMB}
  JMP $F446
.over:
  LDA $0498,x
  CMP #$02
  BEQ PR_Delete2
.poof:
  LDA #$02
  STA $0498,x
  LDA #$08
  STA $0480,x
  LDA #$00
  STA $0408,x
  LDA #{PR_ANIM_POOF}
  JMP $F446
.rts:
  RTS

; ---- orbit
PR_Orbit:
  INC $0480,x
  LDA $0330                     ; round Mega Man, wherever he goes
  STA $0330,x
  LDA $0348
  STA $0348,x
  LDA $0378
  STA $0378,x
  LDA $0510,x
  BEQ .age
  LDY #$02                      ; Fast Mode: strike after 8 frames, spawn after 16
  LDA $0480,x
  CMP #8
  BEQ .also
  DEY
  CMP #16
  BNE .age
.also:
  LDA #$01
  JSR PR_Spawn
  LDX #$03
.age:
  LDA $0480,x
  CMP #12                       ; out: now they turn, and reach further
  BNE +
  LDA #$06
  STA $0408,x
  LDA #{PR_ANIM_SPIN}
  JMP $F446
+
  LDY $0510,x
  CMP PR_OrbitLife,y
  BCS PR_Delete2
  RTS
PR_Delete2:
  JMP Obj_Delete
PR_OrbitLife:
  db {PR_ORBIT}, {PR_ORBIT_F}
PR_CodeEnd:
  warnpc $BC00
