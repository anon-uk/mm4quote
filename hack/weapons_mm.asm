; Mega Man's boss weapons (user, 2026-12-17). MM4 slots: Toad 4 = Misery, Drill 9 =
; Shovel Knight, Pharaoh 11 = Mario, Skull 13 = Doc Robot. AI/fire code in bank $78
; (mapped at $A000 as an object AI bank); damage changes in bank $46 (core.asm entry 0).

; ===========================================================================
; Mario's Fire Flower (slot 11, MM4's Pharaoh Shot): "does the same thing as Quote's
; fireball; the longer Mega Man charges, the stronger the fireballs and the more
; weapon energy used."
; * MM4's Pharaoh Shot firing is kept: a tap fires at once, holding B charges over
;   Mega Man's head (anims $47 tap, $48 half, $49 full), Up/Down aim diagonally.
; * The shot (object type $0C) now bounces like Quote's fireball: gravity, a hop
;   on every floor, it turns round at walls, and lives 2 s.
; * Charge level 1/2/3: damage x1/x2/x3 (x2: Wpn_DamageMod; x3 and piercing: MM4's own
;   rule for anim $49), energy 1/2/3 (MM4 spends 1, or 2 for $49; Fb_Init one more).
; ===========================================================================

define FB_LIFE   120            ; frames
define FB_BOUNCE $03            ; px/frame up after each floor (sub $00)

bank $3A
org $85BF                       ; type $0C: AI bank
  db $78
org $868F                       ; init pointer lo / hi
  db Fb_Init
org $875F
  db Fb_Init>>8

org $85BC                       ; type 9 (Drill Bomb object): dirt clods
  db $78
org $868C
  db Dirt_Init
org $875C
  db Dirt_Init>>8

bank $28                        ; weapon set $34 (slot 4's tile page): bank $79 $8000
org $BBE4
  db $79
org $BBE6
  db $80
bank $3F                        ; sprite bank by type ($3EDFFA + type): $0E bat, $0F shield
org $E008
  db $78, $78

bank $3A
org $85C1                       ; type $0E: Misery's homing bats
  db $78
org $8691
  db MBat_Init
org $8761
  db MBat_Init>>8

bank $3C                        ; Player_FireWeapon by $A0: slots 4 and 9
org $91EF
  db Wpn_FireTramp
org $91FD
  db Wpn_FireTramp>>8
org $91F4
  db Wpn_FireTramp
org $9202
  db Wpn_FireTramp>>8
bank $3F
org $FAC2                       ; Weapon_HitTest: slot 4's in slots 1-3 (shield, bats)
  db $03
org $FAC7                       ; slot 9's in slots 1-3 (dirt)
  db $03
org $FD92                       ; Weapon_SpendAmmo: slot 4 costs 2 a shield
  db $02
org $FD97                       ; Weapon_SpendAmmo: slot 9 costs 2 a pile drive
  db $02

; --- fixed bank $3F, free since Quote ($FFB3-$FFF9) ---
bank $3F
org $FFB3
; Obj_UpdateAll ($3A:8110, was LDA $11 / ORA #$20): A = the damage table's bank. Misery's
; weapon (slot 4) uses the buster's, so everything the buster can hurt it can.
Wpn_DmgBank:
  LDA $11
  CMP #$04
  BNE +
  LDA #$00
+
  ORA #$20
  RTS
; ($3A:817D, was LDA $A0 / CMP #$0D / BEQ): Z set = this weapon is never deflected
Wpn_NoDeflect:
  LDA $A0
  CMP #$0D
  BEQ +
  CMP #$04
+
  RTS
; Enemy_HitByWeapon ($3A:82B9, was LDA $A0 / CMP #$08 / BEQ $82E2): Z set = the shot
; passes through and hurts only when the enemy's 8-frame hit flash ($05B8) is over, as
; Ring Boomerang (8) does: also Misery's shield (slot 4, type $0F). A = $A0 otherwise.
Wpn_Pierce:
  LDA $A0
  CMP #$04
  BNE .ring
  LDA $0300,y
  EOR #$0F                      ; shield: Z set; a bat: A = 1, the normal (deleting) path
  RTS
.ring:
  CMP #$08
  RTS
; ($3A:817A clink, $3A:830C hit; was JSR Obj_DeleteY, Y = the shot): slot 4's shots are
; handled in bank $78 (the shield stays, a bat bursts)
Wpn_ShotHit:
  LDA $A0
  CMP #$04
  BEQ +
  JMP code_3FFCCF
+
  LDA $F6
  PHA
  LDA #$78
  STA $F6
  JSR $FF37
  JSR MBat_Hit
  PLA
  STA $F6
  JMP $FF37
Wpn_FixedEnd:
  warnpc $FFFA

bank $3A
org $80A0                       ; Obj_UpdateAll: was CMP #$04 (Rain Flush's screen-wide rain,
  db $FF                        ; which skips shot collision); slot 4 collides like any shot
org $8110
  JSR Wpn_DmgBank
  NOP
org $817D
  JSR Wpn_NoDeflect
  BEQ $81B2
  NOP
org $817A
  JSR Wpn_ShotHit
org $82B9
  JSR Wpn_Pierce
  NOP
org $830C
  JSR Wpn_ShotHit

bank $78
org $A000
; X = the shot. MM4 has set anim, direction ($0420: 1 right / 2 left, +8 up / +4 down)
; and its own straight-line speeds.
Fb_Init:
  LDA $0558,x
  SEC
  SBC #$46                      ; $47/$48/$49 -> 1/2/3
  BEQ .one
  CMP #$04
  BCC +
.one:
  LDA #$01
+
  CMP #$03
  BNE +
  LDA #$01                      ; full charge: MM4 already triples anim $49's damage
+
  STA $0450,x                   ; damage multiplier (shots never use HP)
  LDA $0558,x
  CMP #$48
  BCC +
  JSR Weapon_SpendAmmo          ; charged: one more unit than MM4 spends
+
  LDA #{FB_LIFE}
  STA $0480,x
  LDA #$AB                      ; 1.67 px/frame, Quote's fireball
  STA $03A8,x
  LDA #$01
  STA $03C0,x
  LDA #$00
  STA $03D8,x
  STA $03F0,x                   ; forward: starts level, then falls
  LDA $0420,x
  AND #$08
  BEQ +
  LDA #$80                      ; Up: thrown up at 2.5 px/frame
  STA $03D8,x
  LDA #$02
  STA $03F0,x
+
  LDA $0420,x
  AND #$04
  BEQ +
  LDA #$00                      ; Down: thrown down at 2 px/frame
  STA $03D8,x
  LDA #$FE
  STA $03F0,x
+
  LDA $0420,x
  AND #$03
  STA $0420,x                   ; vertical motion by speed from now on
  LDA #Fb_AI
  STA $0588,x
  LDA #Fb_AI>>8
  STA $05A0,x
Fb_AI:
  DEC $0480,x
  BNE +
  JMP Obj_Delete
+
  LDY #$2A                      ; Pharaoh Shot's probe sets
  JSR Obj_MoveVertical          ; gravity; C set = landed while falling
  BCC +
  LDA #$00
  STA $03D8,x
  LDA #{FB_BOUNCE}
  STA $03F0,x
+
  LDY #$30
  JSR Obj_MoveHorizontal        ; C set = wall
  BCC +
  LDA $0420,x
  EOR #$03
  STA $0420,x
  LDA $0528,x
  EOR #$40
  STA $0528,x
+
  RTS

; ===========================================================================
; Player_FireWeapon for slots 4, 9, 13 (core.asm Wpn_FireTramp). Called every frame
; while Mega Man stands, walks or is in the air with the weapon equipped.
; ===========================================================================
Wpn_Fire78:
  LDA $A0
  CMP #$09
  BNE +
  JMP PD_Fire
+
  CMP #$04
  BNE +
  JMP MS_Fire
+
  RTS

; ===========================================================================
; Misery's Black Wind (slot 4, MM4's Rain Flush): "the same circle shield but smaller
; that Misery does; it kills small enemies that touch it (as long as they are not
; shielded) and when you fire the shield it fires homing bats that explode on enemy
; contact."
; * B: the shield (MM4's Skull Barrier object, type $0F, anim $50) circles Mega Man.
;   It stays when it hits: enemies the buster can hurt die if they have 6 HP or less;
;   bigger ones and bosses take 1 (their hit flash protects them between hits).
; * B again: the shield becomes three bats (type $0E) that home on the nearest
;   enemy for 2.5 s; each does 3 to big enemies/bosses and kills small ones.
; * Energy: 2 for a shield (the bats are free).
; ===========================================================================
define MS_BATLIFE 150
MS_Fire:
  LDY $A0
  LDA $00B0,y
  AND #$7F
  BEQ .rts
  LDA $14
  AND #$40
  BEQ .rts
  LDA $0301
  CMP #$0F
  BEQ .bats
  ORA $0302
  ORA $0303
  BNE .rts                      ; bats still out
  LDX #$00
  LDY #$01
  LDA #{MS_ANIM_SHIELD}         ; six small rings circling
  JSR code_3FF452
  LDA #$0F
  STA $0301
  LDA #$06
  STA $0409                     ; hit shape: the barrier's
  JSR Weapon_SpendAmmo
  LDA #$19
  JMP Sound_Play
.bats:
  LDY #$01
.bat:
  LDX #$00
  LDA #{MS_ANIM_BAT}
  JSR code_3FF452
  LDA #$0E
  STA $0300,y
  LDA #$00
  STA $05A0,y                   ; -> MBat_Init
  INY
  CPY #$04
  BNE .bat
  LDA #$21
  JMP Sound_Play
.rts:
  RTS

; type $0E: a homing bat. X = slot 1-3. Speeds are signed 8.8: $03A8/$03C0 X,
; $03D8/$03F0 Y (+ = down), applied straight to the position (bats fly through walls).
MBat_Init:
  CPX #$04
  BNE +
  LDA #12                       ; slot 4: a bat's burst (MBat_Hit)
  STA $0480,x
  LDA #MBat_Burst
  STA $0588,x
  LDA #MBat_Burst>>8
  STA $05A0,x
  RTS
+
  LDA MBat_VXL-1,x
  STA $03A8,x
  LDA MBat_VXH-1,x
  STA $03C0,x
  LDA #$00
  STA $03D8,x
  LDA #$FE                      ; up at 2 px/frame
  STA $03F0,x
  LDA #{MS_BATLIFE}
  STA $0480,x
  LDA #$04
  STA $0408,x                   ; hit shape: small
  LDA #MBat_AI
  STA $0588,x
  LDA #MBat_AI>>8
  STA $05A0,x
MBat_AI:
  DEC $0480,x
  BNE +
  JMP Obj_Delete
+
  JSR MBat_Target                ; Y = nearest enemy, or none (C set)
  BCC +
  JMP .move
+
  ; steer: X speed toward the target
  LDA $0330,y
  SEC
  SBC $0330,x
  LDA $0348,y
  SBC $0348,x                   ; sign of target - bat (16-bit)
  BMI .left
  LDA $03A8,x
  CLC
  ADC #$20
  STA $03A8,x
  LDA $03C0,x
  ADC #$00
  STA $03C0,x
  JMP .vy
.left:
  LDA $03A8,x
  SEC
  SBC #$20
  STA $03A8,x
  LDA $03C0,x
  SBC #$00
  STA $03C0,x
.vy:
  LDA $0378,y
  CMP $0378,x
  BCC .up
  LDA $03D8,x
  CLC
  ADC #$20
  STA $03D8,x
  LDA $03F0,x
  ADC #$00
  STA $03F0,x
  JMP .clamp
.up:
  LDA $03D8,x
  SEC
  SBC #$20
  STA $03D8,x
  LDA $03F0,x
  SBC #$00
  STA $03F0,x
.clamp:
  LDA $03C0,x                   ; |speed| < 2.5 px/frame each way
  JSR MBat_Clamp
  STA $03C0,x
  BCC +
  LDA #$80
  STA $03A8,x
+
  LDA $03F0,x
  JSR MBat_Clamp
  STA $03F0,x
  BCC .move
  LDA #$80
  STA $03D8,x
.move:
  LDA $0318,x                   ; X += vx (sub-pixel $0318)
  CLC
  ADC $03A8,x
  STA $0318,x
  LDA $0330,x
  ADC $03C0,x
  STA $0330,x
  LDY #$00
  LDA $03C0,x
  BPL +
  DEY
+
  TYA
  ADC $0348,x
  STA $0348,x
  LDA $0360,x                   ; Y += vy (sub-pixel $0360)
  CLC
  ADC $03D8,x
  STA $0360,x
  LDA $0378,x
  ADC $03F0,x
  STA $0378,x
  CMP #$08                      ; off the top or bottom: gone
  BCC .gone
  CMP #$F0
  BCC +
.gone:
  JMP Obj_Delete
+
  LDA $0528,x                   ; face the way it flies
  AND #$BF
  LDY $03C0,x
  BMI +
  ORA #$40
+
  STA $0528,x
  RTS

; A = speed high byte: C set and A clamped to +2 / -3 (with low $80 = +-2.5) when beyond
MBat_Clamp:
  BMI .neg
  CMP #$02
  BCC .ok
  LDA #$02
  SEC
  RTS
.neg:
  CMP #$FD
  BCS .ok
  LDA #$FD
  SEC
  RTS
.ok:
  CLC
  RTS

; Y = the nearest live, shootable enemy (slots 8-23) by X distance; C set if none
MBat_Target:
  LDA #$FF
  STA $00                       ; best distance
  LDA #$00
  STA $01                       ; best slot
  LDY #$17
.scan:
  LDA $0300,y
  BEQ .next
  LDA $0528,y
  BPL .next                     ; not active/visible
  LDA $0408,y
  AND #$40
  BEQ .next                     ; not shootable
  LDA $0330,y
  SEC
  SBC $0330,x
  STA $02
  LDA $0348,y
  SBC $0348,x
  BEQ .pos
  CMP #$FF
  BNE .next                     ; a screen or more away
  LDA $02
  EOR #$FF                      ; |dx| for a negative difference
  STA $02
.pos:
  LDA $02
  CMP $00
  BCS .next
  STA $00
  STY $01
.next:
  DEY
  CPY #$07
  BNE .scan
  LDY $01
  BEQ .none
  CLC
  RTS
.none:
  SEC
  RTS
MBat_VXL:
  db $00, $00, $00
MBat_VXH:
  db $FE, $00, $02

; Wpn_ShotHit: Y = a slot 4 shot that touched enemy X. The shield stays; a bat is gone,
; with a burst (slot 4, outside the hit-tested slots 1-3) on the enemy.
MBat_Hit:
  LDA $0300,y
  CMP #$0F
  BEQ .rts
  JSR code_3FFCCF
  LDA $0304
  BNE .rts
  LDA $10
  PHA
  LDY #$04
  LDA #{MS_ANIM_BURST}
  JSR code_3FF452
  LDA #$0E
  STA $0304
  LDA #$00
  STA $05A0+4                   ; -> MBat_Init, which makes slot 4 a burst
  PLA
  STA $10
.rts:
  RTS
MBat_Burst:
  DEC $0480,x
  BNE +
  JMP Obj_Delete
+
  RTS

; ===========================================================================
; Shovel Knight's Pile Drive (slot 9, MM4's Drill Bomb): "shoots Mega Man forward in
; the air a bit and once it stops and he lands it shakes the ground and spreads dirt
; which does splash damage."
; * B on the ground (energy 2): a forward hop, 4 px/frame up, pushed 1.5 px/frame
;   forward for 28 frames on top of his own walking (A released doesn't cut it).
; * Landing: the ground shakes 16 frames and three clods of dirt fly out (left, right,
;   and high forward); they hurt with Drill Bomb's damage and vanish on landing.
; ===========================================================================
PD_Fire:
  LDA {PD_STATE}
  BEQ .idle
  LDA $30
  BEQ .land
  LDA {PD_T}
  BEQ .rts
  DEC {PD_T}
  LDA $0420                     ; push forward, with MM4's own wall collision
  PHA
  LDA $03A8
  PHA
  LDA $03C0
  PHA
  LDA #$80
  STA $03A8
  LDA #$01
  STA $03C0
  LDA {PD_DIR}
  STA $0420
  LDX #$00
  LDY #$00
  JSR Obj_MoveHorizontal
  PLA
  STA $03C0
  PLA
  STA $03A8
  PLA
  STA $0420
.rts:
  RTS
.land:
  STA {PD_STATE}                ; (A = 0)
  JMP PD_Impact
.idle:
  LDY $A0
  LDA $00B0,y
  AND #$7F
  BEQ .rts
  LDA $14
  AND #$40
  BEQ .rts                      ; B newly pressed
  LDA $30
  BNE .rts                      ; from the ground only
  LDA $0301                     ; not while dirt is still flying
  ORA $0302
  ORA $0303
  BNE .rts
  JSR Weapon_SpendAmmo
  LDA #$02
  STA {PD_DIR}
  LDA $0528
  AND #$40
  BEQ +
  LDA #$01
  STA {PD_DIR}
+
  LDA #$01
  STA $30                       ; in the air
  STA $0498                     ; A released doesn't cut the hop
  STA {PD_STATE}
  LDA #$00
  STA $03D8
  LDA #$04
  STA $03F0
  LDA #28
  STA {PD_T}
  LDA #$21                      ; MM4's buster sound
  JMP Sound_Play

PD_Impact:
  LDA #16
  STA {SHAKE}
  LDA #$2E                      ; MM4's landing thud
  JSR Sound_Play
  LDY #$01
.slot:
  LDA $0300,y
  BNE .next
  LDA PD_Side-1,y
  STA $10                       ; spawn offset: 0 left, 1 right of Mega Man
  LDA #$46                      ; Drill Bomb's anim (dirt art: weapon page, later)
  LDX #$00
  JSR code_3FF49C               ; at the player, slot Y
  LDA #$09
  STA $0300,y                   ; type 9 -> Dirt_Init
  LDA #$00
  STA $05A0,y                   ; init pointer on its first update
.next:
  INY
  CPY #$04
  BNE .slot
  LDX #$00
  RTS
PD_Side:
  db 0, 1, 1

; type 9 (MM4's Drill Bomb object): a clod of dirt. X = slot 1-3 = which clod.
Dirt_Init:
  LDA Dirt_Dir-1,x
  CPX #$03
  BNE +
  LDA {PD_DIR}                  ; the third flies the way Mega Man faced
+
  STA $0420,x
  LDA Dirt_VXL-1,x
  STA $03A8,x
  LDA Dirt_VXH-1,x
  STA $03C0,x
  LDA Dirt_VYL-1,x
  STA $03D8,x
  LDA Dirt_VYH-1,x
  STA $03F0,x
  LDA #48
  STA $0480,x
  LDA #$04                      ; hit shape: Pharaoh Shot's small one
  STA $0408,x
  LDA #Dirt_AI
  STA $0588,x
  LDA #Dirt_AI>>8
  STA $05A0,x
Dirt_AI:
  DEC $0480,x
  BEQ .del
  LDY #$2A
  JSR Obj_MoveVertical
  BCS .del                      ; landed
  LDY #$30
  JSR Obj_MoveHorizontal
  BCS .del
  RTS
.del:
  JMP Obj_Delete
Dirt_Dir:
  db 2, 1, 1
Dirt_VXL:
  db $80, $80, $00
Dirt_VXH:
  db $01, $01, $01
Dirt_VYL:
  db $80, $80, $00
Dirt_VYH:
  db $02, $02, $04

Wpn78End:
  warnpc $B000                  ; $B000-$BFFF: Misery's weapon sprites

; ===========================================================================
; Damage changes (bank $46, core.asm entry 0). X = enemy, $10 = the shot, $12 = MM4's
; damage (nonzero). Then the bosses' guards.
; ===========================================================================
bank $46
org Core46End
Wpn_DamageMod:
  LDA $A0
  CMP #$04
  BNE .mario
  CPX $0146                     ; Misery's shield / bats: small enemies die
  BEQ .big
  LDA $0450,x
  CMP #$07
  BCS .big
  LDA #{QBOSS_MAX}
  STA $12
  BNE .guard
.big:
  LDY $10
  LDA $0300,y
  LDY #$01                      ; the shield
  CMP #$0E
  BNE +
  LDY #$03                      ; a bat
+
  STY $12
  BNE .guard
.mario:
  CMP #$0B
  BNE .guard
  LDY $10                       ; Mario's fireballs: x charge level
  LDA $0450,y
  CMP #$02
  BCC .guard
  TAY
  LDA $12
  CLC
-
  ADC $12
  DEY
  CPY #$01
  BNE -
  STA $12
.guard:
  JMP Doc_HealGuard
Wpn46End:
