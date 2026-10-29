; ===========================================================================
; Bubbler ($A0 = 7), from CSE2 Shoot.cpp ShootBullet_Bubblin1/2 and Bullet.cpp
; ActBullet_Bubblin1-3 / ActBullet_Spine, 50 -> 60 fps (docs/WEAPONS_RESEARCH.md):
; * Ammo 100 (Comu.tsc <AM+0007:0100), refilled at every stage pick, and recharging:
;   Lv1 +1 every 21 Cave Story frames while B isn't pressed, Lv2/3 +1 every 2 while B
;   is released. Empty: a click.
; * Lv1: a B press fires one (at most 4 out). It starts at 2.5 px/f (0x600) and slows
;   0.057 px/f^2 (0x2A) along its way, and goes after 49 frames (41) or on touching any wall.
; * Lv2: B held fires one every 7 Cave Story frames (rensha). 2.5 px/f along, a random
;   +/-0.42 px/f across (+/-0x100), slows 0.022 px/f^2 (0x10), 73 frames (61), gone on a
;   wall ahead.
; * Lv3: same fire; the bubble starts in a random direction (Shoot.cpp's ranges), is
;   pulled 0.043 px/f^2 (0x20) towards Quote on both axes, bounces off walls at 1.67 px/f
;   (0x400), and when B is released or after 121 frames (101) it becomes a spine flying
;   the way Quote aims at 4.17-6.67 px/f (Random(10,16)/2 px), for 38 frames (32), gone on
;   a floor.
; * Damage 1 / 2 / 2, spines 3; one hit each.
; Not copied: Cave Story's 16 bubbles at Lv2/3 (4 shot slots here: no shot, no ammo used
; when they're full), the pop / dissipation carets, the EMPTY! text.
; ===========================================================================
define QBAMMO   $6009           ; Bubbler ammo (battery RAM, refilled at the stage pick)
define BAMMO_MAX 100
define QBWAIT   $6100           ; Shoot.cpp's static 'wait' (recharge), Cave Story frames
define QBREN    $6101           ; gMC.rensha (Lv2/3 auto-fire)
define QBTICK   $6102           ; Cave Story frame clock for the two above
define BB_LV1   $6A             ; anims (quote2chr.py)
define BB_LV2   $6B
define BB_LV3   $6C
define BB_END   $6D
define BB_SPH   $A1             ; spine left/right
define BB_SPV   $A2             ; spine up/down

; --- bank $46 ---------------------------------------------------------------------
bank $46
org Quote_MissileCodeEnd

; X = 0 (player), every frame the Bubbler is equipped (Player_FireWeapon)
Quote_BubFire:
  JSR Quote_SyncWeapon
  LDA {QBTICK}                  ; this frame a Cave Story frame? ($0E bit 7)
  CLC
  ADC #$05
  LDY #$00
  CMP #$06
  BCC +
  SBC #$06
  LDY #$80
+
  STA {QBTICK}
  STY $0E
  ; bubbles out (Cave Story counts all three kinds, not the spines)
  LDA #$00
  STA $00
  LDY #$04
-
  LDA $0300,y
  BEQ +
  LDA $0558,y
  CMP #{BB_LV1}
  BCC +
  CMP #{BB_END}
  BCS +
  INC $00
+
  DEY
  BNE -
  LDA {QLV}
  BNE .lv23
  ; Lv1: nothing at all while 4 are out
  LDA $00
  CMP #$04
  BCS .rts
  JSR Quote_Trigger
  BCS .shoot
  BIT $0E
  BPL .rts
  INC {QBWAIT}                  ; ++wait > 20: +1 ammo
  LDA {QBWAIT}
  CMP #21
  BCC .rts
  BCS .charge
.lv23:
  LDA $16
  AND #$40
  BNE .held
  LDA #$06
  STA {QBREN}
  BIT $0E
  BPL .rts
  INC {QBWAIT}                  ; ++wait > 1: +1 ammo
  LDA {QBWAIT}
  CMP #$02
  BCC .rts
.charge:
  LDA #$00
  STA {QBWAIT}
  LDA {QBAMMO}
  CMP #{BAMMO_MAX}
  BCS .rts
  INC {QBAMMO}
.rts:
  RTS
.held:
  BIT $0E
  BPL .rts
  INC {QBREN}
  LDA {QBREN}
  CMP #$07
  BCC .rts
  LDA #$00
  STA {QBREN}
.shoot:
  LDY #$04                      ; a free shot slot (4 here: Cave Story allows 16)
-
  LDA $0300,y
  BEQ +
  DEY
  BNE -
  RTS
+
  LDA {QBAMMO}
  BNE +
  LDA #$29                      ; empty (Cave Story: sound 37)
  JMP Sound_Play
+
  DEC {QBAMMO}
  STY $07
  JSR Quote_Aim
  JSR Quote_BubSpawn
  LDX #$00
  LDA #$21                      ; (Cave Story: sound 48)
  JMP Sound_Play

; slot $07: a bubble of the current level, aim $02
Quote_BubSpawn:
  LDY $07
  LDX #$00
  LDA #{BB_LV1}
  CLC
  ADC {QLV}
  JSR $F452                     ; at the player
  LDA #$02
  STA $0300,y
  LDA #$00
  STA $05A0,y
  STA $0450,y                   ; one hit
  STA $0468,y                   ; frames alive
  STA $0318,y
  STA $0360,y
  STA $03A8,y
  STA $03C0,y
  STA $03D8,y
  STA $03F0,y
  LDA #$80
  STA $0528,y
  LDA {QLV}
  TAX
  LDA Quote_BubShape,x
  STA $0408,y
  ; direction 0 left, 1 up, 2 right, 3 down
  LDX $02
  LDA Quote_MisAimDir,x
  BPL +
  LDA #$00
  LDX $31
  CPX #$01
  BNE +
  LDA #$02
+
  STA $0510,y
  ; position: Quote's centre (+4 px) + Shoot.cpp's offset (Lv1's or Lv2/3's)
  LDA $02
  LDX {QLV}
  BEQ +
  CLC
  ADC #$03
+
  TAX
  STX $06
  LDA Quote_BubDX,x
  LDX $31
  CPX #$01
  BEQ +
  EOR #$FF
  CLC
  ADC #$01
+
  JSR Quote_AddX
  LDX $06
  LDA Quote_BubDY,x
  CLC
  ADC #$04
  CLC
  ADC $0378,y
  STA $0378,y
  ; speeds
  LDA {QLV}
  CMP #$02
  BEQ .lv3
  LDA #$80                      ; 2.5 px/f along its way
  STA $04
  LDA #$02
  STA $05
  JSR .along
  LDA {QLV}
  BEQ .done
  ; Lv2: Random(-0x100, 0x100) across = -0.42..0.42 px/f
  JSR Quote_Random
  STA $00
  LDA #213
  STA $01
  JSR Quote_Mul8                ; rnd x 213 / 256 ... x 1/2 ... centred:
  LSR                           ; 0..106
  SEC
  SBC #53                       ; -53..53 /128 = +/-0.42 px/f ...
  ASL                           ; ... in 1/256 px
  STA $04
  LDA #$00
  BCC +
  LDA #$FF
+
  STA $05
  JSR .across
.done:
  LDA #{BB_LV1}
  CLC
  ADC {QLV}
  JMP $F490                     ; anim A on slot Y
.lv3:
  ; Lv3 (ActBullet_Bubblin3 act 0): Random(0x200, 0x400) out (down: 0x80-0x100),
  ; Random(-4, 4) / 2 px across, x 5/6
  JSR Quote_Random
  STA $00
  LDA #$D5                      ; 0.83..1.67 px/f: $D5 + rnd x $D5 / 256
  STA $01
  JSR Quote_Mul8
  CLC
  ADC #$D5
  STA $04
  LDA #$00
  ADC #$00
  STA $05
  LDA $0510,y
  CMP #$03
  BNE +
  LDA $04                       ; down: 0.21..0.42 px/f (a quarter)
  LSR $05
  ROR
  LSR $05
  ROR
  STA $04
+
  JSR .along
  JSR Quote_Random              ; -4..4 x 0.42 px/f
  STA $00
  LDA #9
  STA $01
  JSR Quote_Mul8                ; 0..8
  TAX
  LDY $07
  LDA Quote_BubAcross,x
  STA $04
  LDA Quote_BubAcrossHi,x
  STA $05
  JSR .across
  JMP .done
; $04/$05 (positive) along the direction of slot $07
.along:
  LDY $07
  LDA $0510,y
  CMP #$02
  BCS +
  JSR Quote_Neg45               ; left / up
+
  LDA $0510,y
  AND #$01
  BNE +
  LDA $04
  STA $03A8,y
  LDA $05
  STA $03C0,y
  RTS
+
  LDA $04
  STA $03D8,y
  LDA $05
  STA $03F0,y
  RTS
; signed $04/$05 across the direction of slot $07
.across:
  LDY $07
  LDA $0510,y
  AND #$01
  BEQ +
  LDA $04
  STA $03A8,y
  LDA $05
  STA $03C0,y
  RTS
+
  LDA $04
  STA $03D8,y
  LDA $05
  STA $03F0,y
  RTS

Quote_BubShape:
  db $04, $04, $02              ; hit shapes ($3FFACE): 2x2 (gBulTbl 2, 2), 6x6 (4)
; Shoot.cpp offsets facing right (mirrored facing left): Lv1 fwd/up/down, Lv2/3 fwd/up/down
Quote_BubDX:
  db 6, 1, 1,   6, 3, 3
Quote_BubDY:
  db 3, -2, 2,  3, -8, 8
; Lv3 across: Random(-4, 4) x 0x200 / 2 x 5/6 = n x 0.42 px/f, n = -4..4
Quote_BubAcross:
  db $56, $C0, $2B, $95, $00, $6B, $D5, $40, $AA
Quote_BubAcrossHi:
  db $FE, $FE, $FF, $FF, $00, $00, $00, $01, $01

; ---------------------------------------------------------------------------
; Type 2 AI (X = slot), via Quote_ShotAI: bubbles and spines
; ---------------------------------------------------------------------------
Quote_BubAI:
  INC $0468,x
  LDA $0558,x
  CMP #{BB_LV3}
  BNE +
  JMP Quote_Bub3AI
+
  BCC +
  JMP Quote_SpineAI
+
  ; Lv1 / Lv2: slow down along the way, move, then the life and the walls
  LDY #$0F                      ; Lv1: 0x2A x 25/36
  CMP #{BB_LV1}
  BEQ +
  LDY #$06                      ; Lv2: 0x10 x 25/36
+
  STY $00
  LDA #$00
  STA $01
  LDA $0510,x
  CMP #$02
  BCC +                         ; left / up: + (towards 0)
  LDA $00
  EOR #$FF
  CLC
  ADC #$01
  STA $00
  LDA #$FF
  STA $01
+
  LDA $0510,x
  AND #$01
  TAY
  JSR Quote_MisFly.addspeed
  JSR Quote_BubMove
  BCC +
  JMP Obj_Delete                ; off the screen
+
  LDA $0558,x
  LDY #49                       ; Lv1: 41 Cave Story frames
  CMP #{BB_LV1}
  BEQ +
  LDY #73                       ; Lv2: 61
+
  TYA
  CMP $0468,x
  BCS +
  JMP Obj_Delete
+
  LDA $0558,x
  CMP #{BB_LV1}
  BNE .ahead
  ; Lv1: gone on any wall within its 2 px box (Cave Story's flag & 0x2FF)
  LDA #$02
  LDY #$3E
  JSR Quote_BubProbeV
  BNE .gone
  LDA #$02
  LDY #$3F
  JSR Quote_BubProbeV
  BNE .gone
  LDA #$02
  LDY #$1E
  JSR Quote_BubProbeH
  BNE .gone
  LDA #$02
  LDY #$1F
  JSR Quote_BubProbeH
  BNE .gone
  RTS
.ahead:
  ; Lv2: a wall ahead (map box 2 px)
  LDA #$02
  JSR Quote_BubAhead
  BEQ +
.gone:
  JMP Obj_Delete
+
  RTS

; Lv3: until B is released or 121 frames, pulled towards Quote, bouncing off walls
Quote_Bub3AI:
  LDA $16
  AND #$40
  BEQ .spine
  LDA #121
  CMP $0468,x
  BCS .live
.spine:
  ; becomes a spine flying the way Quote aims (up, down, or the way he faces)
  JSR Quote_Aim
  LDY $02
  LDA Quote_MisAimDir,y
  BPL +
  LDA #$00
  LDY $31
  CPY #$01
  BNE +
  LDA #$02
+
  STA $0510,x
  LDA #$00
  STA $0468,x
  STA $03A8,x
  STA $03C0,x
  STA $03D8,x
  STA $03F0,x
  LDA #$04
  STA $0408,x                   ; 2x2 (gBulTbl 2)
  JSR Quote_Random              ; Random(10, 16) / 2 px/f x 5/6
  STA $00
  LDA #7
  STA $01
  JSR Quote_Mul8
  TAY
  LDA Quote_SpineSpeed,y
  STA $04
  LDA Quote_SpineSpeedHi,y
  STA $05
  TXA
  STA $07
  JSR Quote_BubSpawn.along
  LDX $07
  LDA #{BB_SPH}
  LDY $0510,x
  CPY #$01
  BEQ .vspine
  CPY #$03
  BNE .setspine
.vspine:
  LDA #{BB_SPV}
.setspine:
  JSR Obj_SetAnim
  LDA #$21                      ; (Cave Story: sound 100)
  JMP Sound_Play
.live:
  ; pull towards Quote's centre, 0x20 x 25/36 on each axis
  LDY #$00
  LDA $0330,x
  SEC
  SBC $0330
  STA $00
  LDA $0348,x
  SBC $0348
  ORA $00                       ; (Z: level with him; C kept)
  JSR .pull
  LDY #$01
  LDA $0378
  CLC
  ADC #$04
  STA $00
  LDA $0378,x
  CMP $00
  JSR .pull
  JSR Quote_BubMove
  BCC +
  JMP Obj_Delete
+
  ; walls: bounce back at 0x400 (1.67 px/f), the side it is moving to (map box 4 px)
  LDA $03C0,x
  ORA $03A8,x
  BEQ .vert
  LDA $03C0,x
  BMI +
  LDA #$04                      ; right
  LDY #$1E
  JSR Quote_BubProbeH
  BEQ .vert
  LDA #$55
  STA $03A8,x
  LDA #$FE
  STA $03C0,x
  BNE .vert
+
  LDA #$04
  LDY #$1F
  JSR Quote_BubProbeH
  BEQ .vert
  LDA #$AB
  STA $03A8,x
  LDA #$01
  STA $03C0,x
.vert:
  LDA $03F0,x
  ORA $03D8,x
  BEQ .rts
  LDA $03F0,x
  BMI +
  LDA #$04                      ; down
  LDY #$3E
  JSR Quote_BubProbeV
  BEQ .rts
  LDA #$55
  STA $03D8,x
  LDA #$FE
  STA $03F0,x
  RTS
+
  LDA #$04
  LDY #$3F
  JSR Quote_BubProbeV
  BEQ .rts
  LDA #$AB
  STA $03D8,x
  LDA #$01
  STA $03F0,x
.rts:
  RTS
; C clear: before Quote (+ towards him), set: past him (-); axis Y
.pull:
  BCC .plus
  BEQ .same                     ; (Cave Story: level with Quote: no pull)
  LDA #$F5
  STA $00
  LDA #$FF
  STA $01
  JMP Quote_MisFly.addspeed
.plus:
  LDA #$0B
  STA $00
  LDA #$00
  STA $01
  JMP Quote_MisFly.addspeed
.same:
  RTS

; the spine: 38 frames, gone on a floor (map box 2 px)
Quote_SpineAI:
  LDA $0468,x
  CMP #$01
  BEQ .rts                      ; its first frame only sets the speed
  CMP #39
  BCS .gone
  JSR Quote_BubMove
  BCS .gone
  LDA #$02
  LDY #$3E
  JSR Quote_BubProbeV
  BNE .gone
  RTS                           ; (Quote_ShotAI then runs MM4's breakable-block check)
.gone:
  JMP Obj_Delete
.rts:
  RTS
Quote_SpineSpeed:               ; Random(10, 16) / 2 px/f x 5/6, 8.8
  db $2B, $95, $00, $6B, $D5, $40, $AB
Quote_SpineSpeedHi:
  db $04, $04, $05, $05, $05, $06, $06

; Move slot X by its signed speeds. C set if it left the screen.
Quote_BubMove:
  LDA $0318,x
  CLC
  ADC $03A8,x
  STA $0318,x
  LDA $0330,x
  ADC $03C0,x
  STA $0330,x
  LDA $03C0,x
  BMI .xneg
  LDA $0348,x
  ADC #$00
  JMP .xset
.xneg:
  LDA $0348,x
  ADC #$FF
.xset:
  STA $0348,x
  LDA $0360,x
  CLC
  ADC $03D8,x
  STA $0360,x
  LDA $0378,x
  ADC $03F0,x
  STA $0378,x
  LDA $03F0,x
  BMI +
  BCS .off
  BCC .side
+
  BCC .off
.side:
  JMP Quote_OnScreen
.off:
  SEC
  RTS

; A = map box half-size: Z clear if a wall is that far ahead of slot X
Quote_BubAhead:
  PHA
  LDA $0510,x
  AND #$01
  BNE .v
  LDY #$1E
  LDA $0510,x
  BNE +
  INY
+
  PLA
  JMP Quote_BubProbeH
.v:
  LDY #$3E
  LDA $0510,x
  CMP #$03
  BEQ +
  INY
+
  PLA
  JMP Quote_BubProbeV
; Y = $3E (down) / $3F (up), A = distance: Z clear if solid there
Quote_BubProbeV:
  STA {QVSET}+1
  EOR #$FF
  CLC
  ADC #$01
  STA {QVSET}+4
  LDA #$00
  STA {QVSET}
  STA {QVSET}+2
  STA {QVSET}+3
  STA {QVSET}+5
  JSR Terrain_ProbeVertical     ; (keeps X)
  LDA $10
  AND #$10
  RTS
; Y = $1E (right) / $1F (left), A = distance: MM4's +/-4 px probe with slot X moved
; by (distance - 4) for it. Z clear if solid.
Quote_BubProbeH:
  SEC
  SBC #$04
  CPY #$1E
  BEQ +
  EOR #$FF
  CLC
  ADC #$01
+
  STA $0F
  LDA $0330,x
  STA {QYS}
  LDA $0348,x
  STA {QYS}+1
  STY $0E
  TXA
  TAY
  LDA $0F
  JSR Quote_AddX
  LDY $0E
  JSR Terrain_ProbeHorizontal   ; (keeps X)
  LDA {QYS}
  STA $0330,x
  LDA {QYS}+1
  STA $0348,x
  LDA $10
  AND #$10
  RTS

; From the HUD (missile.asm Quote_AmmoHUD): the Bubbler's ammo, 3 digits
Quote_BubAmmoHUD:
  LDA $0B
  CLC
  ADC #$04
  STA $0B
  LDA {QBAMMO}
  LDY #$00
-
  CMP #100
  BCC +
  SBC #100
  INY
  BNE -
+
  PHA
  LDA Quote_Digits,y
  CPY #$00
  BNE +
  LDA $0B                       ; no hundreds digit: a gap
  CLC
  ADC #$08
  STA $0B
  PLA
  JMP Quote_Num2
+
  JSR Quote_Spr
  PLA
  LDY #$00                      ; two digits, leading zero kept
-
  CMP #10
  BCC +
  SBC #10
  INY
  BNE -
+
  PHA
  LDA Quote_Digits,y
  JSR Quote_Spr
  PLA
  TAY
  LDA Quote_Digits,y
  JMP Quote_Spr
Quote_BubblerEnd:
  warnpc $A000
