; Doctor 4 Boss: Ballos, four phases.
; Replaces Wily Capsule ($C4) in Sanctuary (stage 15, page 21).
; Bank $79:$B900-$BFFF and $AD00-$AFFF = Ballos AI code.
; Sprites: tools/ballos_sprites.py (bank $4A, animations $11-$24), tile pages: hack/boss_pages.asm.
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
  db $4A

bank $79
org $B900
; The fight, phase by phase ({BALLOS_PHASE}, doctor_boss.asm). His script runs at 50 Hz (5 of 6 frames), the objects he
; throws at 60. Everything he throws has his object type ($C4) and ends when slot $17 is no longer his.
;   0 the humanoid: stands, then 4 rushes. A rush across that passes Mega Man slides to a stop and goes up or down next;
;     one that ends at a wall, the ceiling or the floor rests and goes across. Every fifth time: lightning instead
;   1 the stone head, eyes shut: jumps at Mega Man 4 times, each landing drops a skull; then 90 ticks with open eyes
;   2 the head rolls round the room; four eyes orbit it (3 buster hits each)
;   3 the wounded head in the middle: eyes shut 60 ticks, open 120 (bat, bolt, bat); spikes on the floor (background)
; His energy: phases 0-2 count from 63 down to 32 (the bar shows energy - 32), so that MM4's own defeat, at 0, only
; comes in phase 3. Damage per weapon: Wpn_Ballos (weapons_mm.asm).
; RAM, slot x: $0468 state, $0480 ticks in it, $0510 the 50 Hz clock,
;   $0498 rushes / jumps so far, $04B0 rounds (0) / x speed (1), $04C8 / $04E0 y speed and its fraction (1),
;   $04C8 / $04F8 which way he slides after a rush: 1, $FF or 0 (0), $04E0 energy when the round began (0),
;   $04F8 the eyes' angle (2), $04E0 ticks until the spikes hurt (3)
define BALLOS_SPIKES $60F9            ; the next of Ballos_SpikeMsgs to send
define B_WAIT $FE                     ; state: phases 2 and 3 begin
define B_BODY $D0                     ; $0408: the humanoid (contact 24 x 24), hurts and can be shot
define B_SHUT $B2                     ;   the head (28 x 28): hurts
define B_OPEN $F2                     ;     and can be shot
define B_SAFE $32                     ;     neither
define B_ROLL $C2                     ;   the head on its way round: 24 x 20, or no jump clears it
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
  STA $0480,x
  STA $0498,x
  STA $04B0,x
  STA $04C8,x
  STA $04E0,x
  STA $04F8,x
  STA $0510,x
  LDA #128
  STA $0330,x
  LDA #140                      ; his feet on the floor, Y = 160
  STA $0378,x
  LDA #$FF                      ; seated
  STA $0468,x
  LDA #{PAGES_BALLOS1}
  JSR $7106                     ; Page_Load
  LDA #63
  STA $0450,x
  LDA #Ballos_Fill
  STA $0588,x
  LDA #Ballos_Fill>>8
  STA $05A0,x
  LDA #$16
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
  LDA {DR_QUAKE}
  BEQ +
  DEC {DR_QUAKE}
  LDA {DR_QUAKE}
  AND #2
  STA $FA
+
  LDA {BALLOS_PHASE}
  CMP #3
  BCS .clock
  LDA $0450,x
  SEC
  SBC #32
  BCS +
  LDA #0
+
  STA $BF
  BEQ Ballos_AdvancePhase
.clock:
  INC $0510,x
  LDA $0510,x
  CMP #6
  BCC +
  LDA #0
  STA $0510,x
  RTS
+
  INC $0480,x
  LDA {BALLOS_PHASE}
  BNE +
  JMP Ballos_P1
+
  CMP #2
  BCS +
  JMP Ballos_P2
+
  BNE +
  JMP Ballos_P3
+
  JMP Ballos_P4

; ============================================================================
Ballos_AdvancePhase:
  LDX #22                       ; what he threw goes; by $DC00: a pointer left in $05A0 would be run by the slot's next object
-
  LDA $0300,x
  CMP #$C4
  BNE +
  JSR $DC00
+
  DEX
  CPX #7
  BNE -
  LDX #$17
  JSR Ballos_Slam
  INC {BALLOS_PHASE}
  LDA #0
  STA $0498,x
  STA $04B0,x
  STA $04C8,x
  STA $04E0,x
  STA $04F8,x
  LDA #31
  STA $BF
  LDA {BALLOS_PHASE}
  CMP #2
  BEQ .to_p3
  BCS .to_p4
  ; phase 1: the head comes in at the ceiling, over Mega Man
  JSR Ballos_LoadP2Tiles
  LDA #$1D
  JSR Sound_Play
  LDA #40
  STA $0378,x
  LDA $0330
  JSR Ballos_SetX
  LDA #{B_SHUT}
  STA $0408,x
  LDA #63
  STA $0450,x
  LDA #$1A
  LDY #0
  JMP Ballos_State
.to_p3:                         ; from where he stands (his eyes only open on the floor)
  LDA #63
  STA $0450,x
  LDA #{B_ROLL}
  STA $0408,x
  JSR Ballos_SpawnEyes
  LDA #$1B
  LDY #{B_WAIT}
  JMP Ballos_State
.to_p4:
  LDA #31
  STA $0450,x
  LDA #{B_SAFE}                 ; harmless and safe on his way to the middle
  STA $0408,x
  JSR Ballos_P4Palette
  LDA #$1C
  LDY #{B_WAIT}
; A = animation, Y = the next state
Ballos_State:
  PHA
  TYA
  STA $0468,x
  LDA #0
  STA $0480,x
  PLA
  JMP {Obj_SetAnim}

Ballos_Slam:
  LDA #12
  STA {DR_QUAKE}
  LDA #$2B
  JMP Sound_Play

; The middle of the head stays at 40-216: its sides at the walls
Ballos_SetX:
  CMP #40
  BCS +
  LDA #40
+
  CMP #217
  BCC +
  LDA #216
+
  STA $0330,x
  RTS

; ============================================================================
; Phase 0
; ============================================================================
Ballos_P1:
  LDA $0468,x
  BEQ .stand
  CMP #1
  BNE +
  JMP .prep
+
  CMP #2
  BNE +
  JMP .across
+
  CMP #3
  BNE +
  JMP .up
+
  CMP #4
  BNE +
  JMP .down
+
  CMP #5
  BNE +
  JMP .light
+
  CMP #6
  BNE +
  JMP .rest
+
  CMP #7
  BNE +
  JMP .drop
+
  ; seated for 50 ticks, glows and rumbles for 50, gets up
  LDA $0480,x
  CMP #50
  BNE +
  JSR Ballos_Slam
  LDA #30
  STA {DR_QUAKE}
  LDA #$11
  JMP {Obj_SetAnim}
+
  CMP #100
  BCC .rts
  LDA #{B_BODY}
  STA $0408,x
  LDA #$24
  JSR Sound_Play
.to_stand:
  LDA $0450,x
  STA $04E0,x
  LDA #0
  STA $0498,x
  STA $04C8,x
  STA $04F8,x
  TAY
  LDA #$24
  JMP Ballos_State

.stand:
  JSR Ballos_Face
  LDA $0480,x
  CMP #150
  BCS +
  LDA $04E0,x                   ; 8 points (4 buster hits) wake him up earlier
  SEC
  SBC $0450,x
  CMP #8
  BCC .rts
+
  INC $04B0,x
  LDA $04B0,x
  CMP #5
  LDY #1
  BCC +
  LDA #0
  STA $04B0,x
  LDY #5
+
.glow:
  LDA #$11
  JMP Ballos_State
.rts:
  RTS

.prep:                          ; 20 ticks: slides to a stop, then the next rush
  JSR Ballos_Face
  LDY $0480,x
  LDA Ballos_Slide,y
  STA $00
  LDA $04C8,x
  BEQ .slide_y
  BMI +
  LDA $0330,x
  CLC
  ADC $00
  BNE .skip1
+
  LDA $0330,x
  SEC
  SBC $00
.skip1:
  JSR Ballos_SetX
.slide_y:
  LDA $04F8,x
  BEQ +
  LDA $0378,x                   ; (only ever upwards)
  SEC
  SBC $00
  CMP #44
  BCC +
  STA $0378,x
+
  LDA $0480,x
  CMP #20
  BCC .rts
  INC $0498,x
  LDA #$24
  JSR Sound_Play
  LDA #0
  STA $04F8,x
  LDY $04C8,x
  STA $04C8,x
  TYA
  BNE +
  LDY #2
  LDA #$13
  JMP Ballos_State
+
  LDA $0378,x                   ; Mega Man on the floor and Ballos too: up
  CLC
  ADC #12
  CMP $0378
  BCC +
  LDY #3
  LDA #$14
  JMP Ballos_State
+
  LDY #4
  LDA #$12
  JMP Ballos_State

.across:
  LDA $0420,x
  LSR
  BCC +
  LDY #1
  LDA $0330,x
  ADC #3                        ; (carry set: 4)
  CMP #217
  BCS .wall
  BCC .skip2
+
  LDY #$FF
  LDA $0330,x
  SBC #3                        ; (carry clear: 4)
  CMP #40
  BCC .wall
.skip2:
  STA $0330,x
  LDA $0498,x
  CMP #4
  BCS .stay
  LDA $0330,x                   ; past Mega Man
  SEC
  SBC $0330
  CLC
  ADC #16
  CMP #32
  BCS .stay
  TYA
  STA $04C8,x
  LDY #1
  JMP .glow
.stay:
  RTS
.wall:
  JSR Ballos_SetX
  JSR Ballos_Slam
.to_rest:
  LDY #6
  JMP .glow

.up:
  LDA $0378,x
  SEC
  SBC #4
  STA $0378,x
  CMP #45
  BCC .slam
  LDA $0498,x
  CMP #4
  BCS .stay2
  LDA $0480,x                   ; (from the floor Mega Man is always near at first)
  CMP #8
  BCC .stay2
  LDA $0378,x
  SEC
  SBC $0378
  CLC
  ADC #16
  CMP #32
  BCS .stay2
  LDA #1
  STA $04F8,x
  TAY
  JMP .glow
.stay2:
  RTS
.down:
  LDA $0378,x
  CLC
  ADC #4
  STA $0378,x
  CMP #140
  BCC .rts2
  LDA #140
  STA $0378,x
.slam:
  JSR Ballos_Slam
  JSR Ballos_SpawnWaves
  JMP .to_rest

.rest:
  LDA $0480,x
  CMP #30
  BCC .rts2
  LDY #1
  LDA $0498,x
  CMP #4
  BCC +
  LDY #7                        ; that was the last one: back to the floor
  LDA #$12
  JMP Ballos_State
+
  JMP .glow
.drop:
  LDA $0378,x
  CLC
  ADC #3
  STA $0378,x
  CMP #140
  BCC .rts2
  LDA #140
  STA $0378,x
  JMP .to_stand

.light:                         ; three bolts, then two between them
  LDA $0480,x
  CMP #25
  BNE +
  LDA #48
  JSR Ballos_SpawnBolt
  LDA #128
  JSR Ballos_SpawnBolt
  LDA #208
  JMP Ballos_SpawnBolt
+
  CMP #60
  BNE +
  LDA #88
  JSR Ballos_SpawnBolt
  LDA #168
  JMP Ballos_SpawnBolt
+
  CMP #125
  BCC .rts2
  JMP .to_stand
.rts2:
  RTS
Ballos_Slide:                   ; pixels in each tick of .prep
  db 0,4,3,3,3,2,2,2,2,1,1,1,1,1,1,0,1,0,1,0,0

; ============================================================================
; Phase 1: 0 waits at the ceiling, 1 in the air, 2 on the floor with open eyes
; ============================================================================
Ballos_P2:
  LDA $0468,x
  BEQ .wait
  CMP #2
  BEQ .open
  LDA $0330,x
  CLC
  ADC $04B0,x
  JSR Ballos_SetX
  LDA #$28
  JSR Ballos_Gravity
  CMP #136
  BCC .rts
  LDA #136
  STA $0378,x
  JSR Ballos_Slam
  JSR Ballos_SpawnSkull
  INC $0498,x
  LDA $0498,x
  CMP #4
  BCC .jump
  LDA #0
  STA $0498,x
  LDA #{B_OPEN}
  STA $0408,x
  LDA #$1B
  LDY #2
  JMP Ballos_State
.open:
  LDA $0480,x
  CMP #90
  BCC .rts
  LDA #{B_SHUT}
  STA $0408,x
.jump:
  LDA #$FC
  STA $04C8,x
  LDY #2
  LDA $0330
  CMP $0330,x
  BCS +
  LDY #$FE
+
  TYA
  STA $04B0,x
  LDA #0
  STA $04E0,x
.air:
  LDA #$1A
  LDY #1
  JMP Ballos_State
.wait:
  LDA $0480,x
  CMP #24
  BCS .air
.rts:
  RTS

; The y speed $04C8 / $04E0 grows by A / 256, then moves the object. Out: A = y
Ballos_Gravity:
  CLC
  ADC $04E0,x
  STA $04E0,x
  BCC +
  INC $04C8,x
+
  LDA $0378,x
  CLC
  ADC $04C8,x
  STA $0378,x
  RTS

; ============================================================================
; Phase 2: states 0-3 = floor to the right, right wall up, ceiling to the left, left wall down
; ============================================================================
Ballos_P3:
  INC $04F8,x
  INC $04F8,x
  LDA $0468,x
  BEQ .floor
  CMP #1
  BEQ .right
  CMP #2
  BEQ .ceiling
  CMP #3
  BEQ .left
  LDA $0480,x                   ; the eyes come out: 40 ticks
  CMP #40
  BCC .rts
  LDY #0
  LDA #$1B
  JMP Ballos_State
.floor:
  INC $0330,x
  INC $0330,x
  LDA $0330,x
  CMP #216
  BCS .corner
.rts:
  RTS
.right:
  DEC $0378,x
  DEC $0378,x
  LDA $0378,x
  CMP #50
  BCC .corner
  RTS
.ceiling:
  LDA $0480,x
  AND #$1F
  BNE +
  JSR Ballos_SpawnSkull
+
  DEC $0330,x
  DEC $0330,x
  LDA $0330,x
  CMP #42
  BCC .corner
  RTS
.left:
  INC $0378,x
  INC $0378,x
  LDA $0378,x
  CMP #136
  BCC .rts
.corner:
  JSR Ballos_Slam
  LDA $0468,x
  CLC
  ADC #1
  AND #3
  TAY
  LDA #$1B
  JMP Ballos_State

; ============================================================================
; Phase 3
; ============================================================================
Ballos_P4:
  LDA $0468,x
  CMP #{B_WAIT}
  BNE .fight
  LDA #128                      ; to the middle, 2 pixels a tick
  STA $00
  LDA $0330,x
  JSR .nearer
  STA $0330,x
  LDA #96
  STA $00
  LDA $0378,x
  JSR .nearer
  STA $0378,x
  CMP $00
  BNE .rts
  LDA $0330,x
  CMP #128
  BNE .rts
  LDA #1                        ; there: the spikes come up, and hurt 60 ticks later
  STA {BALLOS_SPIKES}
  LDA #60
  STA $04E0,x
.shut:
  LDA #{B_SHUT}
  STA $0408,x
  LDA #$1C
  LDY #0
  JMP Ballos_State
.fight:
  JSR Ballos_SpikeTick
  LDA $0468,x
  BNE .open
  LDA $0480,x
  CMP #60
  BCC .rts
  LDA #{B_OPEN}
  STA $0408,x
  LDA #$1D
  LDY #1
  JMP Ballos_State
.open:
  LDA $0480,x
  CMP #30
  BEQ .bat
  CMP #60
  BEQ .bolt
  CMP #90
  BEQ .bat
  CMP #120
  BCS .shut
.rts:
  RTS
.nearer:
  AND #$FE
  CMP $00
  BEQ .rts
  BCS +
  ADC #2
  RTS
+
  SBC #2
  RTS
.bat:
  JMP Ballos_SpawnBat
.bolt:
  LDA $0330
  JMP Ballos_SpawnBolt

; ============================================================================
; What he throws
; ============================================================================
Ballos_Face:
  JSR $F4DC
  JMP $F4F6

; A = animation, $0E / $0F = its routine -> Y; carry set: no free slot
Ballos_Spawn:
  PHA
  JSR {Obj_Free}
  PLA
  BCS +
  JSR {Obj_AtMe}                ; (also clears its counters)
  LDA #$C4
  STA $0300,y
  LDA #$8F
  STA $0408,y
  LDA $0E
  STA $0588,y
  LDA $0F
  STA $05A0,y
  LDA #1
  STA $0450,y
  CLC
+
  RTS
; The floor spikes are background tiles: 10 of his 64 sprites are free at most, and what hurts must be seen.
; Their messages go out again and again, slowly once they are up: closing the pause menu reloads the stage's patterns.
Ballos_SpikeTick:
  LDA $04E0,x
  BNE +
  LDA $95
  AND #3
  BNE .sent
+
  LDA $19
  ORA $1A
  BNE .sent                     ; the queue is taken
  STX $00
  LDY {BALLOS_SPIKES}
  LDX Ballos_SpikeMsgs-$01,y
  STX $01
  LDX #0
-
  LDA Ballos_SpikeMsgs,y
  STA $0780,x
  INY
  INX
  CPX $01
  BNE -
  LDA #$FF
  STA $0780,x
  STA $19
  INY
  LDA Ballos_SpikeMsgs-$01,y
  BNE +
  LDY #1
+
  STY {BALLOS_SPIKES}
  LDX $00
.sent:
  LDA $04E0,x
  BEQ +
  DEC $04E0,x
  RTS
+
  LDA $3C
  BNE .rts
  LDA $30
  CMP #6
  BCS .rts
  LDA $0378
  CMP #138
  BCC .rts
  LDY #3
-
  LDA $0330
  SEC
  SBC Ballos_SpikeX,y
  CLC
  ADC #10
  CMP #21
  BCS +
  JMP $DEE6                     ; Mega Man is hit by object X
+
  DEY
  BPL -
.rts:
  RTS
incsrc ../hack/gen/ballos_spikes.asm  ; Ballos_SpikeX, Ballos_SpikeMsgs (tools/ballos_sprites.py)
  warnpc $C000

org $AD00
; Carry clear: slot $17 is still his
Ballos_Alive:
  LDA $0317
  CMP #$C4
  BNE +
  CLC
  RTS
+
  PLA                           ; the object goes with him: not back to its routine
  PLA
Ballos_Gone:
  JMP $DC00

Ballos_SpawnWaves:
  LDA #Ballos_WaveTick
  STA $0E
  LDA #Ballos_WaveTick>>8
  STA $0F
  LDA #$18
  JSR Ballos_Spawn
  BCS +
  LDA #$FE
  STA $04B0,y
  LDA #$18
  JSR Ballos_Spawn
  BCS +
  LDA #2
  STA $04B0,y
+
  RTS

; $04B0 = x speed; past the walls it goes
Ballos_Fly:
  LDA $0330,x
  CLC
  ADC $04B0,x
  STA $0330,x
  CMP #24
  BCC +
  CMP #232
  BCS +
  RTS
+
  PLA
  PLA
  JMP Ballos_Gone

Ballos_WaveTick:                ; along the floor or the ceiling, a bone every 16 frames
  JSR Ballos_Alive
  JSR Ballos_Fly
  INC $0480,x
  LDA $0480,x
  AND #15
  CMP #8
  BNE +
  LDA #Ballos_FallTick
  STA $0E
  LDA #Ballos_FallTick>>8
  STA $0F
  LDA #$17
  JSR Ballos_Spawn
  BCS +
  LDA #$FD
  STA $04C8,y
  LDA $04B0,x                   ; half the wave's speed: 1 or -1
  ASL
  LDA $04B0,x
  ROR
  STA $04B0,y
+
  RTS

; Bones and skulls: bounce on the floor once
Ballos_FallTick:
  JSR Ballos_Alive
  JSR Ballos_Fly
  LDA #$20
  JSR Ballos_Gravity
  CMP #152
  BCC +
  CMP #240                      ; (above the ceiling)
  BCS +
  LDA $0498,x
  BNE .gone
  INC $0498,x
  LDA #152
  STA $0378,x
  LDA #$FE
  STA $04C8,x
+
  RTS
.gone:
  JMP Ballos_Gone

Ballos_SpawnSkull:
  LDA #Ballos_FallTick
  STA $0E
  LDA #Ballos_FallTick>>8
  STA $0F
  LDA #$1F
  JSR Ballos_Spawn
  BCS +
  LDA $95                       ; 32-222, not where the last one fell
  ADC $0330
  EOR $0330,x
  AND #$7F
  STA $0E
  LSR
  ADC $0E
  ADC #32
  STA $0330,y
  LDA #32
  STA $0378,y
+
  RTS

; A = x. It hangs at the ceiling for 30 frames, then comes down
Ballos_SpawnBolt:
  PHA
  LDA #Ballos_BoltTick
  STA $0E
  LDA #Ballos_BoltTick>>8
  STA $0F
  LDA {BALLOS_PHASE}
  CMP #3
  LDA #$19
  BCC +
  LDA #$23
+
  JSR Ballos_Spawn
  PLA
  BCS +
  STA $0330,y
  LDA #36
  STA $0378,y
  LDA #$0F
  STA $0408,y
  LDA #$22
  JMP Sound_Play
+
  RTS
Ballos_BoltTick:
  JSR Ballos_Alive
  LDA $0480,x
  CMP #30
  BCS +
  INC $0480,x
  RTS
+
  LDA #$8F
  STA $0408,x
  LDA $0378,x
  CLC
  ADC #5
  STA $0378,x
  CMP #148
  BCS +
  RTS
+
  JMP Ballos_Gone

Ballos_SpawnEyes:
  LDA #Ballos_EyeTick
  STA $0E
  LDA #Ballos_EyeTick>>8
  STA $0F
  LDA #0
-
  PHA
  LDA #$1E
  JSR Ballos_Spawn
  PLA
  BCS +
  STA $0498,y                   ; its place on the orbit
  PHA
  LDA #100
  STA $0450,y
  PLA
+
  CLC
  ADC #64
  BNE -
  RTS
Ballos_EyeTick:
  JSR Ballos_Alive
  LDA $0450,x                   ; Never down to 0: MM4 turns a $C4 without energy into the Doctor of the ending
  CMP #95
  BCC .burst
  LDY #$4F                      ; as they come out and on the floor they are close to him and harmless:
  LDA $047F                     ;   no jump clears him and an eye above him
  BEQ +
  CMP #{B_WAIT}
  BEQ +
  LDY #$CF
+
  TYA
  STA $0408,x
  LDA $050F
  CLC
  ADC $0498,x
  LSR
  LSR
  LSR
  TAY
  LDA Ballos_Cos,y
  JSR .near
  CLC
  ADC $0347
  STA $0330,x
  LDA Ballos_Sin,y
  JSR .near
  CLC
  ADC $038F
  STA $0378,x
  RTS
.near:                          ; harmless: half the distance
  STA $0E
  LDA $0408,x
  ASL
  LDA $0E
  BCS +
  CMP #$80
  ROR
+
  RTS
.burst:                         ; as MM4 does with an enemy ($3A:A3BE): explosion, sometimes an item
  JSR $DC00
  LDA #0
  STA $05B8,x
  LDA $0528,x
  AND #$FD
  STA $0528,x
  LDA #$19
  JSR {Obj_SetAnim}
  STA $0408,x
  LDA #$9D
  STA $0300,x
  LDA #$27
  JMP Sound_Play

Ballos_SpawnBat:
  LDA #Ballos_BatTick
  STA $0E
  LDA #Ballos_BatTick>>8
  STA $0F
  LDA #$22
  JSR Ballos_Spawn
  BCS .skip3
  LDA $0330
  CMP $0330,x
  LDA #2
  BCS +
  LDA #$FE
+
  STA $04B0,y
  LDA #$22
  JMP Sound_Play
.skip3:
  RTS
Ballos_BatTick:
  JSR Ballos_Alive
  JSR Ballos_Fly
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
  ADC #130
  STA $0378,x
  RTS

; Phases 1-3: the head's tiles and palettes
Ballos_LoadP2Tiles:
  LDY #7
  JSR .palette
  LDA #{PAGES_BALLOS2}
  JMP $7106                     ; Page_Load
.palette:
  LDA Ballos_P2Pal,y
  STA $0618,y
  STA $0638,y
  DEY
  BPL .palette
  STY $18
  RTS
; Phase 3: the wounds' reds take the place of the teeth's blue
Ballos_P4Palette:
  LDY #3
-
  LDA Ballos_P4Pal,y
  STA $0618,y
  STA $0638,y
  DEY
  BPL -
  STY $18
  RTS

; the eyes' orbit: 32 steps, 36 pixels
Ballos_Cos:
  db 36,35,33,30,25,20,14,7,0,249,242,236,231,226,223,221
  db 220,221,223,226,231,236,242,249,0,7,14,20,25,30,33,35
Ballos_Sin:
  db 0,7,14,20,25,30,33,35,36,35,33,30,25,20,14,7
  db 0,249,242,236,231,226,223,221,220,221,223,226,231,236,242,249
Ballos_P2Pal:
  db $0F,$16,$22,$00, $0F,$2D,$17,$27          ; tools/source_palette.py BALLOS_P2
Ballos_P4Pal:
  db $0F,$16,$06,$00                          ; BALLOS_P4 (the other palette stays)
  warnpc $B000

; After his last hit MM4's own ending scene runs (object $CB, bank $35): the Doctor falls into the room, bows, and the
; castle goes up. MM4 has his tiles loaded in the boss room; here they come in while the screen is black.
bank $35
org $B69F                       ; LDA #$19 / JSR Obj_SetAnim: thrown out of the capsule; no tiles for it yet, and no capsule
  LDA #$00
org $B756                       ; LDA #$AF / STA $0588,x (the next step), the room is dark
  LDA #$0B                      ; -> Ending_Doctor (core.asm)
  JSR Quote_FarCall
org $B779                       ; LDA #$AD / STA $06F0: MM4's palette animation for its lab walls
  LDA #$00                      ; none
org $B924                       ; the background's colours in that scene: the ones of this stage
  db $0F,$07,$17,$27,$0F,$07,$00,$37,$0F,$06,$16,$37,$0F,$00,$10,$30
bank $27
org Core27End2
Ending_Doctor:
  LDA #$AF
  STA $0588,x
  LDA #$19                      ; falling
  JSR {Obj_SetAnim}
  LDY #7
-
  LDA .palettes,y
  STA $0618,y
  STA $0638,y
  DEY
  BPL -
  STY $18
  LDA #{PAGES_ENDING}
  JMP $7106                     ; Page_Load
.palettes:                      ; sprite palettes 2 and 3 of MM4's set 3
  db $0F,$0F,$30,$2C,$0F,$16,$30,$25
  warnpc $BAE1                  ; FREE in tools/boss_pages.py starts at $BAE0
