; ===================================================================================
; Fire Mario (SMB3) in Pharaoh Man's slot (user, 2026-11-07: "it'll be fireball mario").
; Pharaoh's boss object (type $84) keeps MM4's spawner, HP bar (31), weapon damage, hurt
; immunity, defeat and reward pipeline; its AI, sprite bank and arena sprite set change.
; His fireballs are type $84 objects too (no code tests that type; their own AI pointer is
; set at spawn, so the type's init is skipped; not shootable).
; Art: tools/mario2chr.py (hack/gen/mario_gfx.asm): sprite bank $55, tiles loaded on entering
; the arena (Pharaoh's boss room 9 -> overlay set $2C, record rewritten here).
;
; Physics are SMB3's (PRG008, units of 1/16 px/frame, $0498 = Y velocity, + = down):
;   walk PLAYER_TOPWALKSPEED $18 (1.5 px/f), run PLAYER_TOPRUNSPEED $28 (2.5)
;   jump PLAYER_JUMP -$38 minus Player_SpeedJumpInc[speed>>4] (0/2/4/8)
;   gravity +5 a frame; +1 while rising faster than -$20 with A held (Mario's full jump)
;   fall capped at +$40
; His fireball is SMB3's own (PRG007 Player projectile): 3 px/f across, Y velocity +3 at the
; throw, +1 every 4 frames up to 4, bounces at -3 on the floor (2 px up), pops on a wall;
; at most 2 on screen (SMB3's limit), 3 below half HP.
; Fight (original: SMB3 has no Mario boss; approved 2026-10-30, Fire Mario only 2026-11-07):
;   decide -> run toward Quote (walk speed; run speed below half HP) and jump when close
;   (a stomp), or stand and throw a burst of fireballs (2; 3 below half HP); below half HP
;   he also throws one at the top of each jump.
; Fields: $0480 state, $0468 timer, $0498 Y velocity (1/16, signed), $04B0 full-jump flag,
;   $04C8 fireballs left in the burst, $04E0 on-ground flag, $04F8 intro done.
;   Fireball: $0498 Y velocity (px), $0468 age, $04E0 marker 1.
define MA_HALF     16              ; HP below which the second phase starts (of 31)
; animations (tools/mario2chr.py; never id 0: MM4 neither draws it nor counts down hurt blink)
define MA_STAND    $39
define MA_THROW    $3A
define MA_JUMP     $3B
define MA_FALL     $3C
define MA_WALK     $3D
define MA_RUN      $3E
define MA_SKID     $3F
define MA_FIRE     $40
define MA_SSTAND   $41             ; Small Mario
define MA_SWALK    $42
define MA_SJUMP    $43
define MA_FLICKER  $48             ; big/small flicker (shrinking, growing)
define MA_SMALLTICKS 225           ; Small Mario's time before growing back: 225 x 4 frames (15 s)
incsrc ../hack/gen/mario_gfx.asm
incsrc ../hack/gen/mario_sfx.asm   ; SMB3 sound effects, ids $47-$4B (tools/mario_sfx.py)
  warnpc $A9B0                     ; Wire pulse streams follow in bank $1F

; --- object tables: type $84 -------------------------------------------------------------
bank $3A
org $8637                          ; AI bank $85B3+$84
  db $5B
org $8707                          ; init $8683/$8753+$84
  db Mario_Init
org $87D7
  db Mario_Init>>8
bank $3F
org $E07E                          ; sprite bank $DFFA+$84
  db {MARIO_SPRBANK}

; --- the arena: Pharaoh's boss room (room 9) loads overlay set $2C (bank $29, used by no
; other room): its palettes and boss tiles become Mario's; its two small loads stay
bank $29
org $BBAF                          ; set $2C's record (21 bytes)
  db {MARIO_PAL}, {MARIO_FIREPAL}
  db {MARIO_TILEBANK}, {MARIO_NTILES}, {MARIO_TILESRC}, $1A   ; was Pharaoh's 96 tiles: 00 60 A2 1A
  db $02, $10, $B5, $18, $02, $10, $B6, $15, $FF           ; (vanilla)

; --- stage-select intro: Mario poses (anim $47 of his sprite bank) instead of Pharaoh -----
; (as Misery $DE, Shovel Knight $DF, Doc Robot $DD: intro type $DC, which nothing spawns)
bank $39
org $945A                          ; intro object type for stage 3
  db $DC
org $9636                          ; stage 3's intro sprite palettes 2/3
  db {MARIO_PAL}, {MARIO_FIREPAL}
bank $3F
org $E0D6                          ; sprite bank $DFFA+$DC
  db {MARIO_SPRBANK}
bank $28
org $BB51                          ; intro graphics set $1B: Mario's tiles (3 pages) to sprite $A0+
  db {MARIO_TILEBANK}, $03, {MARIO_TILESRC}, $1A    ; (was Pharaoh's pose: 00 06 A2 1A)

; --- AI ----------------------------------------------------------------------------------
bank $5B
org $A400
Mario_Init:
  LDA #Mario_Tick
  STA $0588,x
  LDA #Mario_Tick>>8
  STA $05A0,x
  LDA #0
  STA $0480,x
  STA $0498,x
  STA $04B0,x
  STA $04C8,x
  STA $04F8,x
  STA $0510,x                      ; Fire Mario, refill unused
  JSR Mario_Face
  LDA #{MA_STAND}
  JMP Mario_Anim

Mario_Tick:
  LDA $04F8,x
  BNE .ready
  LDA $BF                          ; MM4's intro fills the bar first
  AND #$1F
  CMP #{QBOSS_MAX}
  BEQ +
  RTS
+
  INC $04F8,x
  LDA #8
  STA $0468,x
.ready:
  JSR Mario_Form
  JSR Mario_Physics
  LDY $0480,x
  LDA Mario_StateLo,y
  STA $00
  LDA Mario_StateHi,y
  STA $01
  JMP ($0000)

; 0 decide, 1 run, 2 air, 3 throw, 4 land (skid / pause), 5 shrink, 6 refill, 7 grow
Mario_StateLo:
  db Mario_Decide,Mario_Run,Mario_Air,Mario_Throw,Mario_Land,Mario_Shrink,Mario_Refill,Mario_Grow
Mario_StateHi:
  db Mario_Decide>>8,Mario_Run>>8,Mario_Air>>8,Mario_Throw>>8,Mario_Land>>8,Mario_Shrink>>8,Mario_Refill>>8,Mario_Grow>>8

; Small Mario (user, 2026-11-07): the first time the bar empties (Mario_Guard, bank $46,
; leaves 1 HP and sets $0510 = $80) he shrinks as SMB3's power-down (big/small flicker),
; becomes Small Mario (his own palette) and the bar refills once. Small Mario only runs and
; jumps. Not beaten within 15 s (MA_SMALLTICKS), he grows back into Fire Mario with the HP he has;
; any later empty bar is his defeat (MM4's own). $0510: 0 Fire, $80 shrink due, $81 shrinking,
; $82 refilling, $83 growing (immune while $8x), 1 Small, 2 Fire again. $04C8 counts the
; small time in 4-frame units.
Mario_Form:
  LDA $0510,x
  CMP #$80
  BEQ .shrink
  BCC .forms
  SEC                              ; $81-$83: keep the matching state (5-7) whatever else
  SBC #$7C                         ; ($81 - 5) wrote one, so a transformation always completes
  STA $0480,x
  RTS
.forms:
  CMP #1
  BNE .rts
  LDA $92                          ; small: the clock
  AND #3
  BNE .rts
  DEC $04C8,x
  BNE .rts
  LDA #{SFX_MARIO_POWER}           ; time is up: grow back into Fire Mario (SMB3's power-up)
  JSR $F6BE                        ; Sound_Play (keeps X)
  LDA #$83
  STA $0510,x
  LDA #7
  BNE .start
.shrink:
  LDA #{SFX_MARIO_PIPE}            ; SMB3's power-down (pipe / shrink)
  JSR $F6BE
  LDA #$81
  STA $0510,x
  LDA #5
.start:
  STA $0480,x
  LDA #48
  STA $0468,x
  LDA #0
  STA $03A8,x
  STA $03C0,x
  LDA #{MA_FLICKER}
  JMP $F446
.rts:
  RTS

Mario_Shrink:
  DEC $0468,x
  BNE .rts
  LDA #1                           ; small: his palette, then the bar refills
  JSR Mario_SetPal
  LDA #$82
  STA $0510,x
  LDA #6
  STA $0480,x
  LDA #{MA_SSTAND}
  JMP $F446
.rts:
  RTS

Mario_Refill:                      ; one point every 2 frames, as MM4's own refills
  LDA $92
  AND #1
  BNE .rts
  LDA $0450,x
  CMP #31
  BCS .full
  INC $0450,x
  LDA $0450,x
  STA $BF
  RTS
.full:
  LDA #1
  STA $0510,x
  LDA #{MA_SMALLTICKS}
  STA $04C8,x
  LDA #0
  STA $0480,x
  LDA #20
  STA $0468,x
.rts:
  RTS

Mario_Grow:
  DEC $0468,x
  BNE .rts
  LDA #0
  JSR Mario_SetPal
  LDA #2
  STA $0510,x
  LDA #0
  STA $0480,x
  LDA #16
  STA $0468,x
  LDA #{MA_STAND}
  JMP $F446
.rts:
  RTS

; sprite palette 2: A = 0 Fire Mario's, 1 Small Mario's (MM4's palette buffer and its copy)
Mario_SetPal:
  LDY #0
  CMP #0
  BEQ +
  LDY #3
+
  LDA Mario_PalCols,y
  STA $0619
  STA $0639
  LDA Mario_PalCols+1,y
  STA $061A
  STA $063A
  LDA Mario_PalCols+2,y
  STA $061B
  STA $063B
  LDA #$FF
  STA $18
  RTS
Mario_PalCols:
  db {MARIO_PAL_LO}, {MARIO_SMALLPAL_LO}

Mario_Decide:
  DEC $0468,x
  BEQ +
  RTS
+
  JSR Mario_Face
  LDA $0510,x                      ; Small Mario only runs and jumps
  CMP #1
  BEQ .move
  JSR Mario_Random
  AND #3
  BEQ .throw                       ; 1 in 4: a burst of fireballs
.move:
  JSR Mario_DistX
  CMP #56
  BCC .jump                        ; close: jump at him
  JSR Mario_Random
  AND #1
  BEQ .throw2
  LDA #1                           ; run toward Quote for up to 64 frames
  STA $0480,x
  LDA #64
  STA $0468,x
  RTS
.jump:
  JMP Mario_Jump
.throw2:
  LDA $0510,x
  CMP #1
  BEQ .jump                        ; (small: a jump instead)
.throw:
  LDA #2
  LDY $0450,x
  CPY #{MA_HALF}
  BCS +
  LDA #3
+
  STA $04C8,x
  LDA #3
  STA $0480,x
  LDA #1
  STA $0468,x
  LDA #0
  STA $03A8,x
  STA $03C0,x
  RTS

Mario_Run:
  JSR Mario_Speed
  JSR Mario_MoveX                  ; walls and the hump's steps
  BCS .jump                        ; a wall or the hump's step: jump it
  JSR Mario_DistX
  CMP #40
  BCC .jump                        ; close enough: the stomp
  LDA $04E0,x
  BEQ .rts                         ; (ran off the hump: falling)
  DEC $0468,x
  BNE .rts
  LDA #4                           ; out of time: skid to a stop, decide again
  STA $0480,x
  LDA #12
  STA $0468,x
  LDA #{MA_SKID}
  JMP Mario_Anim
.jump:
  JMP Mario_Jump
.rts:
  LDA #{MA_WALK}                    ; walking / running cycle
  LDY $0450,x
  CPY #{MA_HALF}
  BCS +
  LDA #{MA_RUN}
+
  JMP Mario_Anim

Mario_Jump:                        ; SMB3: -$38 minus Player_SpeedJumpInc by speed
  LDA #{SFX_MARIO_JUMP}
  JSR $F6BE
  JSR Mario_Face
  JSR Mario_Speed
  LDA $03C0,x                      ; whole px/f (1 walking, 2 running)
  TAY
  LDA #$100-$38
  SEC
  SBC Mario_SpeedJumpInc,y
  STA $0498,x
  LDA #1
  STA $04B0,x                      ; a full jump (A held)
  LDA #0
  STA $04E0,x
  LDA #2
  STA $0480,x
  LDA #{MA_JUMP}
  JMP Mario_Anim
Mario_SpeedJumpInc:
  db $00,$02,$04,$08

Mario_Air:
  JSR Mario_MoveX
  LDA $04B0,x                      ; below half HP: a fireball at the top of the jump
  BEQ .noapex
  LDA $0498,x
  BMI .noapex
  LDA #0
  STA $04B0,x
  LDA $0450,x
  CMP #{MA_HALF}
  BCS .noapex
  JSR Mario_Fireball
.noapex:
  LDA $04E0,x
  BEQ .anim
  LDA #4                           ; landed: a short pause (the stomp)
  STA $0480,x
  LDA #16
  STA $0468,x
  LDA #0
  STA $03A8,x
  STA $03C0,x
  LDA #{MA_STAND}
  JMP Mario_Anim
.anim:
  LDA #{MA_JUMP}                    ; rising: jump frame; falling: fall frame
  LDY $0498,x
  BMI +
  LDA #{MA_FALL}
+
  JMP Mario_Anim

Mario_Throw:
  DEC $0468,x
  BNE .rts
  LDA $04C8,x
  BEQ .done
  JSR Mario_Face
  JSR Mario_Fireball
  DEC $04C8,x
  LDA #16                          ; a throw every 16 frames
  STA $0468,x
  LDA #{MA_THROW}
  JMP Mario_Anim
.done:
  LDA #0
  STA $0480,x
  LDA #20
  STA $0468,x
  LDA #{MA_STAND}
  JMP Mario_Anim
.rts:
  RTS

Mario_Land:
  DEC $0468,x
  BNE .rts
  LDA #0
  STA $0480,x
  LDA #1
  STA $0468,x
  STA $03C0,x
  LDA #0
  STA $03A8,x
  STA $03C0,x
  LDA #{MA_STAND}
  JMP Mario_Anim
.rts:
  RTS

; SMB3 vertical physics: the MM4 speed ($03F0.$03D8, + = up, 8.8) from the SMB3 velocity,
; moved and collided against the arena's floor table (Mario_ArenaFloor).
Mario_Physics:
  LDA $0498,x
  BPL .grav
  CMP #$100-$20                    ; rising faster than -$20 with A held: +1
  BCS .grav
  LDA $04B0,x
  BEQ .grav
  INC $0498,x
  JMP .speed
.grav:
  LDA $0498,x
  CLC
  ADC #5
  BMI +
  CMP #$40
  BCC +
  LDA #$40
+
  STA $0498,x
.speed:
  LDA $0498,x                      ; MM4 speed = -(v * 16) in 8.8
  STA $00
  LDA #0
  STA $01
  LDA $00
  BPL +
  LDA #$FF
  STA $01
+
  LDY #4
-
  ASL $00
  ROL $01
  DEY
  BNE -
  LDA #0
  SEC
  SBC $00
  STA $03D8,x
  LDA #0
  SBC $01
  STA $03F0,x
  ; (own collision against the arena's floor table: MM4's terrain probes cost ~17% of the
  ; frames in lag here, Mesen)
  LDA $0360,x                      ; MM4 speed is + = up: y -= speed
  SEC
  SBC $03D8,x
  STA $0360,x
  LDA $0378,x
  SBC $03F0,x
  STA $0378,x
  LDA $0498,x
  BMI .up
  JSR Mario_Floor                  ; falling or standing: the floor under his feet
  SEC
  SBC #16                          ; feet 16 px below the object
  CMP $0378,x
  BEQ .land
  BCS .air
.land:
  STA $0378,x
  LDA #0
  STA $0360,x
  STA $0498,x
  LDA #1
  STA $04E0,x
  RTS
.up:
  LDA $0378,x                      ; the ceiling (row 2, y 32): a bonk
  CMP #48
  BCS .air
  LDA #48
  STA $0378,x
  LDA #0
  STA $0498,x
.air:
  LDA #0
  STA $04E0,x
.rts:
  RTS

; the highest floor top under his feet (x-6 .. x+5) -> A
Mario_Floor:
  LDA $0330,x
  SEC
  SBC #6
  JSR Mario_FloorTop
  STA $00
  LDA $0330,x
  CLC
  ADC #5
  JSR Mario_FloorTop
  CMP $00
  BCC +
  LDA $00
+
  RTS
Mario_FloorTop:                    ; as Mario_FloorAt, but a wall column counts as no floor ($FF)
  JSR Mario_FloorAt
  BNE +
  LDA #$FF
+
  RTS
Mario_FloorAt:                     ; A = x -> A = that column's floor top (walls: 0)
  LSR
  LSR
  LSR
  LSR
  TAY
  LDA Mario_ArenaFloor,y
  RTS

; x += speed ($03C0.$03A8) in the facing direction; C = 1 (and no move) when the leading
; edge would enter a wall or a step higher than his feet
Mario_MoveX:
  LDA $0420,x
  LSR
  BCC .left
  LDA $0318,x
  CLC
  ADC $03A8,x
  STA $02
  LDA $0330,x
  ADC $03C0,x
  STA $03
  CLC
  ADC #6
  JMP .check
.left:
  LDA $0318,x
  SEC
  SBC $03A8,x
  STA $02
  LDA $0330,x
  SBC $03C0,x
  STA $03
  SEC
  SBC #6
.check:
  JSR Mario_FloorAt
  BEQ .blocked                     ; a wall column
  SEC
  SBC #16
  CMP $0378,x                      ; floor top - 16 < y: higher than his feet
  BCC .blocked
  LDA $02
  STA $0318,x
  LDA $03
  STA $0330,x
  CLC
  RTS
.blocked:
  SEC
  RTS

Mario_Speed:                       ; walk $18 (1.5 px/f), run $28 (2.5) below half HP
  LDA #$80
  STA $03A8,x
  LDA #1
  LDY $0450,x
  CPY #{MA_HALF}
  BCS +
  LDA #2
+
  STA $03C0,x
  RTS

Mario_Face:
  JSR $F4DC
  JMP $F4F6

Mario_DistX:                       ; -> A = |Quote x - Mario x|
  LDA $0330
  SEC
  SBC $0330,x
  BCS +
  EOR #$FF
  ADC #1
+
  RTS

Mario_Random:                      ; MM4's own random source, as Doc_Random
  LDA $E4
  ADC $E6
  STA $E6
  RTS

Mario_Anim:
  LDY $0510,x                      ; small: the big animation's small counterpart
  CPY #1
  BNE +
  TAY
  LDA Mario_SmallAnim-{MA_STAND},y
+
  CMP $0558,x
  BEQ +
  JMP $F446
+
  RTS

Mario_SmallAnim:                   ; for $39 stand $3A throw $3B jump $3C fall $3D walk $3E run $3F skid
  db {MA_SSTAND},{MA_SSTAND},{MA_SJUMP},{MA_SJUMP},{MA_SWALK},{MA_SWALK},{MA_SSTAND}

; --- fireballs -----------------------------------------------------------------------------
Mario_Fireball:                    ; X = Mario; SMB3's limit: 2 on screen (3 below half HP)
  LDA $0510,x                      ; Small Mario has no fire flower
  CMP #1
  BNE +
  RTS
+
  LDY #22
  LDA #0
  STA $02
-
  LDA $0300,y
  CMP #$84
  BNE +
  LDA $04E0,y
  CMP #$FB                         ; (a fireball's marker)
  BNE +
  INC $02
+
  DEY
  CPY #8
  BCS -
  LDA #2
  LDY $0450,x
  CPY #{MA_HALF}
  BCS +
  LDA #3
+
  CMP $02
  BEQ .rts
  BCC .rts
  JSR $FB6C                        ; free slot -> Y
  BCS .rts
  LDA #{MA_FIRE}
  JSR $F452                        ; at Mario, his facing, the fireball animation
  LDA $0420,x                      ; his direction too ($F452 copies only the drawing flip; the
  STA $0420,y                      ; slot kept its last object's: shots went the wrong way)
  LDA #$84
  STA $0300,y
  LDA #$8F                         ; hurts Quote, not shootable, small hitbox
  STA $0408,y
  LDA #1
  STA $0450,y
  LDA #Fireball_Tick
  STA $0588,y
  LDA #Fireball_Tick>>8
  STA $05A0,y
  LDA #3                           ; SMB3: thrown downward at 3
  STA $0498,y
  LDA #$FB
  STA $04E0,y
  LDA $0378,y                      ; from his hand height
  SEC
  SBC #4
  STA $0378,y
  LDA #{SFX_MARIO_FIRE}
  JMP $F6BE
.rts:
  RTS

Fireball_Tick:
  INC $0468,x
  BEQ .pop                         ; (256 frames)
  LDA $0420,x                      ; 3 px/f across, integer (SMB3)
  LSR
  LDA $0330,x
  BCC .left
  ADC #2                           ; (+1 carry)
  BCS .pop
  BCC .moved
.left:
  SEC
  SBC #3
  BCC .pop
.moved:
  STA $0330,x
  LDA $0498,x                      ; gravity: +1 every 4 frames up to 4
  CMP #4
  BEQ +
  LDA $0468,x
  AND #3
  BNE +
  INC $0498,x
+
  LDA $0378,x
  CLC
  ADC $0498,x
  STA $0378,x
  CMP #$E8
  BCS .pop
  LDA $0330,x                      ; the floor under it (arena table, 16-px columns)
  LSR
  LSR
  LSR
  LSR
  TAY
  LDA Mario_ArenaFloor,y
  BEQ .bump                        ; the arena's side walls
  SEC
  SBC #4                           ; the ball's bottom 4 px below its centre
  CMP $0378,x
  BCS .rts
  STA $00                          ; at or below the floor: into a wall, or bounce
  LDA $0378,x
  SEC
  SBC $00
  CMP #8
  BCS .bump                        ; deeper than a fall step: it hit the side of a step
  LDA $00
  SEC
  SBC #2                           ; SMB3: 2 px up and bounce at -3
  STA $0378,x
  LDA #$FD
  STA $0498,x
.rts:
  RTS
.bump:
  LDA #{SFX_MARIO_BUMP}            ; SMB3: a fireball hitting a wall bumps (PRG007_A637)
  JSR $F6BE
.pop:
  JMP $DC00                        ; Obj_Delete

; Pharaoh's arena (screen 32): floor top per 16-px column (walls: 0)
Mario_ArenaFloor:
  db 0,192,192,192,176,160,160,160,160,160,160,176,192,192,192,0
Mario_CodeEnd:
  warnpc $C000

; --- the first empty bar (bank $46, after Doc_HealGuard; X = the object hit, $12 = damage) ---
bank $46
org Doc_HealGuardEnd
Mario_Guard:
  LDA $22
  CMP #3
  BNE .rts
  CPX #23
  BNE .rts
  LDA $0300,x
  CMP #$84
  BNE .rts
  LDA $0510,x
  BMI .immune                      ; shrinking / refilling / growing
  BNE .rts                         ; small or Fire again: MM4's own damage (and defeat)
  LDA $0450,x
  CMP $12
  BEQ .shrink
  BCS .rts
.shrink:
  LDA #$80                         ; the first lethal hit leaves 1 HP: Small Mario next
  STA $0510,x
  LDA $0450,x
  SEC
  SBC #1
  STA $12
  RTS
.immune:
  LDA #0
  STA $12
.rts:
  RTS
  warnpc $A000

