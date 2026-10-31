; Misery (Cave Story) in Toad Man's slot: CSE2 NpcAct240.cpp ActNpc247-252 and ActNpc279,
; adapted to MM4's engine (docs/BOSSES.md). Native MM4 spawner, HP (31), weapon damage,
; hurt immunity, defeat and reward stay as they are (like hack/shovel.asm).
; Code bank $56 ($A000), sprite bank $57 (tools/misery2chr.py), tiles bank $55.
; Object types (the cut bosses' own, free now):
;   $8D Misery (Toad Man's)   $8B orb, $8C sparkle (Bright Man's)
;   $75 bat, $76 lightning ball (Ring Man's)   $7C lightning bolt, $7D falling block (Dive's)
; Per-object fields (MM4's spawn, $F452, clears $0468-$0510):
;   Misery: $0480 state, $0468 timer, $0498 target y, $04B0 cycle, $04C8 HP at hover
;           start, $04E0 teleport spot, $04F8 intro done; $03D8/$03F0 y speed, $0360 y sub.
;   orb, bat in flight: $0498/$04B0 x speed, $04C8/$04E0 y speed (8.8 signed), $0468 age.
;   bat: $0510 mode (0 orbit, 1 flying), $0480 orbit angle.
;   ball: x/y speed as above, $04F8 home y, $0510 mode (0 drift, 1 flash), $0468 age/timer.
;   block: $04C8/$04E0 y speed, $0510 landed, $0468 timer.   sparkle: $0420 direction.
incsrc ../hack/gen/misery_gfx.asm

define Obj_SetAnim $F446
define Obj_Free    $FB6C        ; free slot -> Y, carry set: none
define Obj_AtMe    $F452        ; Y at X's position, anim A
define Obj_Kill    $DC00        ; Obj_Delete
define BOSS        23           ; MM4's boss slot
; MM4 adaptations (user, 2026-10-30: beatable in MM4's engine without being too easy;
; mainly, she must not hover up at the ceiling):
define M_HOVER_Y   136          ; (CS: 64 px under the room top) a full jump (apex y 131) reaches her
define M_FLAGS     $C1          ; $0408: shootable ($40), hurts Quote ($80), hitbox $01 (19x16)
define M_CHARGING  $81          ; not shootable while charging/attacking (as CS)
define M_VANISHED  $01          ; neither while teleported away
define M_NEAR      48           ; never reappear within 48 px of Quote
define M_WARN      16           ; sparkles 16 frames before she reappears (CS 8 at 50 fps)
define M_FAR       112          ; Quote further than this after a teleport: lightning (as CS)
define M_FLOOR     176          ; arena floor (object y of something standing on it)

; --- object tables (bank $3A): AI bank $85B3+t, init $8683/$8753+t, contact $8413+t -------
bank $3A
org $8640                       ; $8D Misery
  db $56
org $8710
  db Misery_Init
org $87E0
  db Misery_Init>>8
org $863E                       ; $8B orb, $8C sparkle
  db $56, $56
org $870E
  db Orb_Init, Spark_Init
org $87DE
  db Orb_Init>>8, Spark_Init>>8
org $8628                       ; $75 bat, $76 lightning ball
  db $56, $56
org $86F8
  db Bat_Init, Ball_Init
org $87C8
  db Bat_Init>>8, Ball_Init>>8
org $862F                       ; $7C bolt, $7D block
  db $56, $56
org $86FF
  db Bolt_Init, Block_Init
org $87CF
  db Bolt_Init>>8, Block_Init>>8
; Reused cut-boss types must not retain their native boss-death object $77.
; Zero selects MM4's ordinary enemy explosion at Enemy_TakeDamage ($3A838A).
; Keep Misery's own $8D -> $77 response unchanged for her real defeat/reward.
org $8558                       ; death response $84E3+$75: bat / lightning ball
  db $00, $00
org $855F                       ; $7C bolt / $7D block
  db $00, $00
org $856E                       ; $8B orb / $8C sparkle
  db $00, $00

; contact damage on this hack's 28-HP scale (Cave Story: orb 6, bat 2, ball 6, bolt 10,
; Misery 1; MM4's bosses' shots are 2-4, their bodies 4-8)
org $8488                       ; $75 bat 2, $76 ball 3
  db $02, $03
org $848F                       ; $7C bolt 4, $7D block 4
  db $04, $04
org $849E                       ; $8B orb 3, $8C sparkle 0, $8D Misery 4
  db $03, $00, $04
bank $49                        ; this hack's own contact table (rewards.asm), kept in step
org $9E75
  db $02, $03
org $9E7C
  db $04, $04
org $9E8B
  db $03, $00, $04

bank $3F                        ; sprite bank by type ($3EDFFA + type)
org $E06F                       ; $75, $76
  db $57, $57
org $E076                       ; $7C, $7D
  db $57, $57
org $E085                       ; $8B, $8C, $8D
  db $57, $57, $57

bank $20                        ; the weapon hit table every weapon uses here ($20:$B700 + type,
                                ; weapons.asm: no weaknesses): only bats can be shot
org $B775
  db $01, $00                   ; $75 bat, $76 ball
org $B77C
  db $00, $00                   ; $7C bolt, $7D block
org $B78B
  db $00, $00                   ; $8B orb, $8C sparkle

bank $29                        ; Toad's arena sprite set $2E: Misery's palettes and tiles
org $BBD5
  db {MISERY_PAL2}, {MISERY_PAL3}
  db $55, {MISERY_TILES}, $80, $1A

bank $56
org $A000
; ======================================================================= Misery ==
Misery_Init:
  JSR Misery_CombatTiles
  LDA #Misery_Tick
  STA $0588,x
  LDA #Misery_Tick>>8
  STA $05A0,x
  LDA #$00
  STA $0480,x
  STA $04B0,x
  STA $04E0,x
  STA $04F8,x
  STA $03D8,x
  STA $03F0,x
  STA $0360,x
  LDA #$01
  JMP {Obj_SetAnim}

Misery_Tick:
  LDA $04F8,x
  BNE .go
  LDA $BF
  AND #$1F
  CMP #{QBOSS_MAX}
  BEQ +
  RTS                           ; the native intro fills the boss bar first
+
  INC $04F8,x
.go:
  LDY $0480,x
  LDA Misery_StateLo,y
  STA $00
  LDA Misery_StateHi,y
  STA $01
  JMP ($0000)
Misery_StateLo:
  db Misery_HoverInit, Misery_Hover, Misery_ChargeInit, Misery_Charge, Misery_Burst
  db Misery_TeleInit, Misery_Tele, Misery_Block, Misery_LightInit, Misery_Light
Misery_StateHi:
  db Misery_HoverInit>>8, Misery_Hover>>8, Misery_ChargeInit>>8, Misery_Charge>>8, Misery_Burst>>8
  db Misery_TeleInit>>8, Misery_Tele>>8, Misery_Block>>8, Misery_LightInit>>8, Misery_Light>>8

Misery_HoverInit:               ; state 0 (CS act 100): 240 frames (CS 200) or 4 HP (CS 80/500)
  LDA $04B0,x
  BNE +                         ; first hover: MM4's boss intro clears what init set
  LDA #{M_HOVER_Y}
  STA $0498,x
+
  LDA #{M_FLAGS}
  STA $0408,x
  LDA #240
  STA $0468,x
  LDA $BF
  AND #$1F
  STA $04C8,x
  LDA #$01
  JSR {Obj_SetAnim}
  INC $0480,x
Misery_Hover:                   ; state 1 (CS 101): face Quote, bob to the target height
  JSR $F4DC
  JSR $F4F6
  JSR Misery_Bob
  LDA $BF
  AND #$1F
  CLC
  ADC #$04
  CMP $04C8,x
  BCC .end
  BEQ .end
  DEC $0468,x
  BNE .rts
.end:
  INC $0480,x
.rts:
  RTS

Misery_ChargeInit:              ; state 2 (CS 110): stop, flash for 36 frames (CS 30)
  LDA #{M_CHARGING}
  STA $0408,x
  LDA #36
  STA $0468,x
  LDA #$00
  STA $03D8,x
  STA $03F0,x
  LDA #$02
  JSR {Obj_SetAnim}
  INC $0480,x
  RTS
Misery_Charge:                  ; state 3 (CS 111): then the burst, every 3rd time the block
  DEC $0468,x
  BNE .rts
  LDA #36
  STA $0468,x
  LDA #$03
  JSR {Obj_SetAnim}
  INC $04B0,x
  LDA $04B0,x
  LDY #3
  JSR Misery_Mod
  BNE +
  LDA #7                        ; CS act 113: the falling block
  STA $0480,x
  RTS
+
  INC $0480,x                   ; CS act 112: the orb burst
.rts:
  RTS

Misery_Burst:                   ; state 4 (CS 112): an aimed orb every 7 frames (CS 6), 36 frames
  LDA $0468,x
  LDY #7
  JSR Misery_Mod
  BNE +
  JSR Misery_Orb
+
  DEC $0468,x
  BNE .rts
  LDA #5
  STA $0480,x
.rts:
  RTS

Misery_Block:                   ; state 7 (CS 113): a block above Quote after 12 frames (CS 10)
  LDA $0468,x
  CMP #24
  BNE +
  JSR Misery_SpawnBlock
+
  DEC $0468,x
  BNE .rts
  LDA #5
  STA $0480,x
.rts:
  RTS

Misery_TeleInit:                ; state 5 (CS 150): vanish, sparkles out of the old spot
  JSR Misery_Sparkles
  LDA #{M_VANISHED}
  STA $0408,x
  LDA #$04
  JSR {Obj_SetAnim}
  LDA #60
  STA $0468,x
.pick:
  INC $04E0,x                   ; next spot of the shuffle, skipping any near Quote
  LDA $04E0,x
  AND #$07
  STA $04E0,x
  TAY
  LDA Misery_TeleX,y
  SEC
  SBC $0330
  BCS +
  EOR #$FF
  ADC #$01
+
  CMP #{M_NEAR}
  BCC .pick
  INC $0480,x
  RTS
Misery_Tele:                    ; state 6 (CS 151): 60 frames (CS 50)
  DEC $0468,x
  LDA $0468,x
  CMP #{M_WARN}
  BNE +
  JSR Misery_ToTarget
  JSR Misery_Sparkles
+
  LDA $0468,x
  BNE .rts
  JSR Misery_ToTarget
  LDA #$00
  STA $03D8,x
  LDA #$FF                      ; CS: ym = -0x200 on reappearing
  STA $03F0,x
  LDA #$00                      ; next: hover, or lightning if Quote is far (CS 160)
  STA $0480,x
  LDA $0330,x
  SEC
  SBC $0330
  BCS +
  EOR #$FF
  ADC #$01
+
  CMP #{M_FAR}
  BCC +
  LDA #8
  STA $0480,x
+
  JSR Misery_SpawnBats          ; (after the state change: bats launch on the next teleport)
.rts:
  RTS
Misery_ToTarget:
  LDY $04E0,x
  LDA Misery_TeleX,y
  STA $0330,x
  LDA Misery_TeleY,y
  STA $0378,x
  STA $0498,x
  RTS
Misery_TeleX:                   ; (CS: random tiles 9-31 of the room) a fixed shuffle
  db 72, 184, 120, 56, 200, 96, 160, 136
Misery_TeleY:                   ; (CS: tiles 5-7) within reach of a full jump
  db 136, 144, 128, 140, 132, 144, 128, 136

Misery_LightInit:               ; state 8 (CS 160): lightning balls for 86 frames (CS 72)
  LDA #{M_FLAGS}
  STA $0408,x
  LDA #86
  STA $0468,x
  LDA #$03
  JSR {Obj_SetAnim}
  JSR $F4DC
  JSR $F4F6
  INC $0480,x
Misery_Light:                   ; state 9 (CS 161): one every 29 frames (CS 24)
  JSR Misery_Bob
  LDA $0468,x
  LDY #29
  JSR Misery_Mod
  BNE +
  JSR Misery_SpawnBall
+
  DEC $0468,x
  BNE .rts
  LDA #$00
  STA $0480,x
.rts:
  RTS

; act 101: accelerate 0x20 toward the target height, at most 1 px/frame
Misery_Bob:
  LDA $0378,x
  CMP $0498,x
  BCS .up
  LDA $03D8,x
  CLC
  ADC #$20
  STA $03D8,x
  LDA $03F0,x
  ADC #$00
  STA $03F0,x
  BMI .move
  CMP #$01
  BCC .move
  LDA #$01
  STA $03F0,x
  LDA #$00
  STA $03D8,x
  BEQ .move
.up:
  LDA $03D8,x
  SEC
  SBC #$20
  STA $03D8,x
  LDA $03F0,x
  SBC #$00
  STA $03F0,x
  BPL .move
  CMP #$FF
  BCS .move
  LDA #$FF
  STA $03F0,x
  LDA #$00
  STA $03D8,x
.move:
  LDA $0360,x
  CLC
  ADC $03D8,x
  STA $0360,x
  LDA $0378,x
  ADC $03F0,x
  STA $0378,x
  RTS

; A mod Y -> A (Z set when 0)
Misery_Mod:
  STY $00
-
  CMP $00
  BCC +
  SBC $00
  JMP -
+
  CMP #$00
  RTS

; new object of type A at Misery (X) with anim $0C, flags $0D -> Y, carry set: no slot
Misery_New:
  STA $09
  JSR {Obj_Free}
  BCS .rts
  LDA $09
  STA $0300,y
  LDA $0D
  STA $0408,y
  LDA #$01
  STA $0450,y
  LDA $0C
  JSR {Obj_AtMe}
  CLC
.rts:
  RTS

Misery_Sparkles:                ; CS 249: two flying apart from her position
  LDA #$00
  JSR Misery_Spark1
  LDA #$01
Misery_Spark1:
  PHA
  LDA #$06
  STA $0C
  LDA #$00
  STA $0D
  LDA #$8C
  JSR Misery_New
  PLA
  BCS +
  STA $0420,y
+
  RTS

Misery_Orb:                     ; CS 248: aimed at Quote, 3 px/frame (CS 4 at 50 fps)
  LDA #$05
  STA $0C
  LDA #$8F                      ; hurts Quote, MM4's small-shot hitbox
  STA $0D
  LDA #$8B
  JSR Misery_New
  BCS .rts
  LDA $0378,y
  CLC
  ADC #$04
  STA $0378,y
  LDA #$00
  STA $0D
  LDA #$03
  STA $0E
  JSR Misery_Aim
.rts:
  RTS

Misery_SpawnBall:               ; CS 250, from 4 px under her
  LDA #$07
  STA $0C
  LDA #$80                      ; hurts Quote, hitbox $00 (20x16)
  STA $0D
  LDA #$76
  JSR Misery_New
  BCS .rts
  LDA $0378,y
  CLC
  ADC #$04
  STA $0378,y
  STA $04F8,y                   ; home height
.rts:
  RTS

Misery_SpawnBlock:              ; CS 279: 64 px above Quote
  LDA #$0A
  STA $0C
  LDA #$90                      ; hurts Quote, hitbox $10 (24x24)
  STA $0D
  LDA #$7D
  JSR Misery_New
  BCS .rts
  LDA $0330
  STA $0330,y
  LDA $0378
  SEC
  SBC #64
  CMP #24
  BCS +
  LDA #24
+
  STA $0378,y
.rts:
  RTS

Misery_SpawnBats:               ; CS 252: two at <= 19 HP (CS 340/500), four at <= 10 (180/500)
  LDY #22                       ; (MM4: at most 4 bats alive at once - sprite budget)
  LDA #$00
  STA $0A
-
  LDA $0300,y
  CMP #$75
  BNE +
  INC $0A
+
  DEY
  BNE -
  LDA $0A
  BEQ +
  RTS                           ; the previous ones are still flying
+
  LDA $BF
  AND #$1F
  CMP #22
  BCC +
  RTS
+
  LDA #$00
  JSR Misery_Bat1
  LDA #$80
  JSR Misery_Bat1
  LDA $BF
  AND #$1F
  CMP #12
  BCC +
  RTS
+
  LDA #$40
  JSR Misery_Bat1
  LDA #$C0
Misery_Bat1:
  PHA
  LDA #$0B
  STA $0C
  LDA #$CF                      ;8px NES bat/ring, shootable/contact box5px half-size
  STA $0D
  LDA #$75
  JSR Misery_New
  PLA
  BCS .rts
  STA $0480,y                   ; orbit angle
.rts:
  RTS

; Y = object: speed $0E.$0D (px.frac) toward Quote -> Y's x speed $0498/$04B0 and
; y speed $04C8/$04E0 (8.8 signed). Major axis = speed, minor = speed * min / max.
; Keeps X.
Misery_Aim:
  STX $0F
  LDA #$00
  STA $02                       ; bit 0: dx < 0, bit 1: dy < 0
  LDA $0330
  SEC
  SBC $0330,y
  BCS +
  EOR #$FF
  ADC #$01
  INC $02
+
  STA $03                       ; |dx|
  LDA $0378
  SEC
  SBC $0378,y
  BCS +
  EOR #$FF
  ADC #$01
  PHA
  LDA $02
  ORA #$02
  STA $02
  PLA
+
  STA $04                       ; |dy|
  CMP $03
  BCS .ymajor
  LDA $04                       ; x major: q = |dy| * 256 / |dx|
  LDX $03
  JSR Misery_Ratio
  JSR Misery_Scale              ; $05/$06 = speed * q / 256
  LDA $05
  STA $04C8,y
  LDA $06
  STA $04E0,y
  LDA $0D
  STA $0498,y
  LDA $0E
  STA $04B0,y
  JMP .signs
.ymajor:
  LDA $03
  LDX $04
  JSR Misery_Ratio
  JSR Misery_Scale
  LDA $05
  STA $0498,y
  LDA $06
  STA $04B0,y
  LDA $0D
  STA $04C8,y
  LDA $0E
  STA $04E0,y
.signs:
  LDA $02
  LSR
  BCC +
  LDA #$00
  SEC
  SBC $0498,y
  STA $0498,y
  LDA #$00
  SBC $04B0,y
  STA $04B0,y
+
  LDA $02
  AND #$02
  BEQ +
  LDA #$00
  SEC
  SBC $04C8,y
  STA $04C8,y
  LDA #$00
  SBC $04E0,y
  STA $04E0,y
+
  LDX $0F
  RTS

; A = small, X = large (small <= large) -> A = small * 256 / large (0 if large = 0)
Misery_Ratio:
  STX $07
  CPX #$00
  BNE +
  LDA #$00
  RTS
+
  STA $08                       ; remainder
  LDA #$00
  STA $09                       ; quotient
  LDX #$08
-
  ASL $09
  ASL $08
  BCS .sub
  LDA $08
  CMP $07
  BCC .next
.sub:
  LDA $08
  SEC
  SBC $07
  STA $08
  INC $09
.next:
  DEX
  BNE -
  LDA $09
  RTS

; A = q -> $05/$06 = ($0E.$0D * q) >> 8 = $0E * q + ($0D * q) >> 8
Misery_Scale:
  STA $0A
  LDA $0E
  JSR Misery_Mul8
  LDA $0B
  STA $05
  LDA $0C
  STA $06
  LDA $0D
  JSR Misery_Mul8
  LDA $05
  CLC
  ADC $0C                       ; + high byte of frac * q
  STA $05
  LDA $06
  ADC #$00
  STA $06
  RTS
; A * $0A -> $0B (lo) / $0C (hi)
Misery_Mul8:
  STA $0B
  LDA #$00
  STA $0C
  LDX #$08
  LSR $0B
-
  BCC +
  CLC
  ADC $0A
+
  ROR
  ROR $0B
  DEX
  BNE -
  STA $0C
  RTS

; x += $0498/$04B0, y += $04C8/$04E0 (8.8 signed) -> carry set when off the screen
Proj_Move:
  LDA $0318,x
  CLC
  ADC $0498,x
  STA $0318,x
  LDA $0330,x
  ADC $04B0,x
  STA $0330,x
  LDA $04B0,x
  BMI +
  BCS .off
  JMP .y
+
  BCC .off
.y:
  LDA $0360,x
  CLC
  ADC $04C8,x
  STA $0360,x
  LDA $0378,x
  ADC $04E0,x
  STA $0378,x
  CMP #$E8
  BCS .off
  CMP #$10
  BCC .off
  CLC
  RTS
.off:
  SEC
  RTS

; ========================================================= orb (type $8B), CS 248 ==
Orb_Init:
  LDA #Orb_Tick
  STA $0588,x
  LDA #Orb_Tick>>8
  STA $05A0,x
  RTS
Orb_Tick:
  INC $0468,x
  LDA $0468,x
  CMP #250                      ; CS: gone after 300 frames
  BCS .kill
  JSR Proj_Move
  BCS .kill
  RTS
.kill:
  JMP {Obj_Kill}

; ============================================= teleport sparkle (type $8C), CS 249 ==
Spark_Init:
  LDA #Spark_Tick
  STA $0588,x
  LDA #Spark_Tick>>8
  STA $05A0,x
  RTS
Spark_Tick:                     ; 2 px/frame sideways for 9 frames
  INC $0468,x
  LDA $0468,x
  CMP #10
  BCS .kill
  LDA $0420,x
  BNE .right
  DEC $0330,x
  DEC $0330,x
  RTS
.right:
  INC $0330,x
  INC $0330,x
  RTS
.kill:
  JMP {Obj_Kill}

; ========================================================= bat (type $75), CS 252 ==
; Orbits Misery 40 px out (CS: up to 48), launches at Quote (1.5 px/frame; CS 1 at 50 fps)
; when she next teleports; shootable (1 HP).
Bat_Init:
  LDA #Bat_Tick
  STA $0588,x
  LDA #Bat_Tick>>8
  STA $05A0,x
  RTS
Bat_Tick:
  LDA $0300+{BOSS}
  CMP #$8D
  BEQ +
  JMP .kill                     ; Misery is gone
+
  LDA $0510,x
  BEQ +
  JMP .fly
+
  LDA $0480+{BOSS}
  CMP #5
  BEQ +
  CMP #6
  BNE .orbit
+
  JMP .launch
.orbit:
  LDA $0480,x                   ; orbit: angle += 2 / frame (CS), table of 64 steps
  CLC
  ADC #$02
  STA $0480,x
  LSR
  LSR
  TAY
  LDA Bat_Cos,y
  JSR .addx
  STA $0330,x
  LDA Bat_Sin,y
  CLC
  BMI .yneg
  ADC $0378+{BOSS}
  BCC .ystore
  LDA #$E0
  BNE .ystore
.yneg:
  ADC $0378+{BOSS}
  BCS .ystore
  LDA #$10
.ystore:
  STA $0378,x
  RTS
.addx:                          ; A = signed offset -> Misery's x + A, clamped to the screen
  CLC
  BMI +
  ADC $0330+{BOSS}
  BCC .ok
  LDA #$F8
  RTS
+
  ADC $0330+{BOSS}
  BCS .ok
  LDA #$08
.ok:
  RTS
.launch:
  INC $0510,x
  TXA
  TAY
  LDA #$80
  STA $0D
  LDA #$01
  STA $0E
  JSR Misery_Aim                ; (Y = X: aims itself)
  LDA #$0C
  JSR {Obj_SetAnim}
.fly:
  INC $0468,x
  LDA $0468,x
  CMP #250
  BCS .kill
  JSR Proj_Move
  BCS .kill
  LDA $0378,x
  CMP #{M_FLOOR}+8              ; CS: dies on hitting a wall or the floor
  BCS .kill
  RTS
.kill:
  JMP {Obj_Kill}
Bat_Cos:
  db $28, $28, $27, $26, $25, $23, $21, $1F, $1C, $19, $16, $13, $0F, $0C, $08, $04
  db $00, $FC, $F8, $F4, $F1, $ED, $EA, $E7, $E4, $E1, $DF, $DD, $DB, $DA, $D9, $D8
  db $D8, $D8, $D9, $DA, $DB, $DD, $DF, $E1, $E4, $E7, $EA, $ED, $F1, $F4, $F8, $FC
  db $00, $04, $08, $0C, $0F, $13, $16, $19, $1C, $1F, $21, $23, $25, $26, $27, $28
Bat_Sin:
  db $00, $04, $08, $0C, $0F, $13, $16, $19, $1C, $1F, $21, $23, $25, $26, $27, $28
  db $28, $28, $27, $26, $25, $23, $21, $1F, $1C, $19, $16, $13, $0F, $0C, $08, $04
  db $00, $FC, $F8, $F4, $F1, $ED, $EA, $E7, $E4, $E1, $DF, $DD, $DB, $DA, $D9, $D8
  db $D8, $D8, $D9, $DA, $DB, $DD, $DF, $E1, $E4, $E7, $EA, $ED, $F1, $F4, $F8, $FC

; ============================================== lightning ball (type $76), CS 250 ==
; Drifts toward Quote's x (accel 1/16, at most 1 px/frame) holding its height; above Quote
; (within 8 px) it flashes 12 frames (CS 10), then drops a bolt.
Ball_Init:
  LDA #Ball_Tick
  STA $0588,x
  LDA #Ball_Tick>>8
  STA $05A0,x
  RTS
Ball_Tick:
  LDA $0510,x
  BEQ +
  JMP .flash
+
  INC $0468,x
  LDA $0468,x
  CMP #240                      ; (not in CS) gives up after 4 seconds
  BCC +
  JMP .kill
+
  LDA $0330,x                   ; x speed toward Quote
  CMP $0330
  BCS .left
  LDA $0498,x
  CLC
  ADC #$10
  STA $0498,x
  LDA $04B0,x
  ADC #$00
  BMI +
  CMP #$01
  BCC +
  LDA #$00
  STA $0498,x
  LDA #$01
+
  STA $04B0,x
  JMP .vy
.left:
  LDA $0498,x
  SEC
  SBC #$10
  STA $0498,x
  LDA $04B0,x
  SBC #$00
  BPL +
  CMP #$FF
  BCS +
  LDA #$00
  STA $0498,x
  LDA #$FF
+
  STA $04B0,x
.vy:
  LDA #$00                      ; (holds its height: CS springs back toward it)
  STA $04C8,x
  STA $04E0,x
  JSR Proj_Move
  BCC +
  JMP .kill
+
  LDA $0330,x                   ; above Quote?
  SEC
  SBC $0330
  BCS +
  EOR #$FF
  ADC #$01
+
  CMP #8
  BCS .rts
  LDA $0378
  CMP $0378,x
  BCC .rts
  INC $0510,x
  LDA #12
  STA $0468,x
  LDA #$08
  JMP {Obj_SetAnim}
.flash:
  DEC $0468,x
  BNE .rts
  LDA #$09                      ; CS 251: the bolt, from here
  STA $0C
  LDA #$8B                      ; hurts Quote, hitbox $0B (18x24)
  STA $0D
  LDA #$7C
  JSR Misery_New
.kill:
  JMP {Obj_Kill}
.rts:
  RTS

; ============================================== lightning bolt (type $7C), CS 251 ==
Bolt_Init:
  LDA #Bolt_Tick
  STA $0588,x
  LDA #Bolt_Tick>>8
  STA $05A0,x
  RTS
Bolt_Tick:                      ; falls 6 px/frame (CS 8 at 50 fps) to the floor
  LDA $0378,x
  CLC
  ADC #$06
  STA $0378,x
  CMP #{M_FLOOR}
  BCS .kill
  RTS
.kill:
  JMP {Obj_Kill}

; ============================================== falling block (type $7D), CS 279 ==
; Gravity 0.1 px/frame^2 (CS 0x40 at 50 fps), at most 3.5 px/frame; lands on the floor with
; a 12-frame screen shake (CS SetQuake 10) and crumbles.
Block_Init:
  LDA #Block_Tick
  STA $0588,x
  LDA #Block_Tick>>8
  STA $05A0,x
  RTS
Block_Tick:
  LDA $0510,x
  BNE .landed
  LDA $04C8,x
  CLC
  ADC #$1A
  STA $04C8,x
  LDA $04E0,x
  ADC #$00
  CMP #$03
  BCC .vok
  LDA $04C8,x
  CMP #$80
  BCC .vmax
  LDA #$80
  STA $04C8,x
.vmax:
  LDA #$03
.vok:
  STA $04E0,x
  LDA $0360,x
  CLC
  ADC $04C8,x
  STA $0360,x
  LDA $0378,x
  ADC $04E0,x
  STA $0378,x
  CMP #{M_FLOOR}-8
  BCC .rts
  LDA #{M_FLOOR}-8
  STA $0378,x
  INC $0510,x
  LDA #20
  STA $0468,x
  RTS
.landed:
  DEC $0468,x
  BEQ .done
  LDA $0468,x
  CMP #8
  BCC +
  AND #$02                      ; shake while the timer is above 8
  STA $FA
  RTS
+
  LDA #$00
  STA $FA
  RTS
.done:
  LDA #$00
  STA $FA
  JMP {Obj_Kill}
.rts:
  RTS
Misery_CodeEnd:
  warnpc $C000

; Native entrance $B8 used the select poses. Restore combat-size source art
; atomically with rendering off, before the first combat frame is displayed.
Misery_CombatTiles:
  TXA
  PHA
  JSR $C369
  LDA $F5
  PHA
  LDA #$55
  STA $F5
  JSR $FF37
  LDA $2002
  LDA #$1A
  STA $2006
  LDA #0
  STA $2006
  STA $00
  LDA #$80
  STA $01
  LDX #{MISERY_PAGES}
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
Misery_CombatTilesEnd:
  warnpc $B800
