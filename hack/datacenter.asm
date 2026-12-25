; The data centre's enemies (stage 4; design: docs/DATACENTER_STAGE.md, drawn in tools/datacenter_foes.py, placed in tools/datacenter_art.py).
; Code: bank $82; sprite tables: bank $81, lists bank $80 (tools/datacenter_stage.py). Map IDs and types nothing else creates:
;   $3B/$50 Bug, and the small ones   $3C/$58 Dolly   $3E/$59 Orchestrator, $5E its subagents   $3F/$91 Captcha   $5D/$91 Cursor
;   $32/$43 Twin Orchestrators (mini-boss)   $47/$61 and $4A/$65 cache blocks   $70 what belongs to them ($0510 = kind)
; Type $56 is the agents' (hack/agents.asm), as is bank $25.
; Per object: $0480 state, $0468 frames left; the rest is noted at each enemy.
incsrc ../hack/gen/datacenter_defs.asm
define DC_BANK $25
define FO_BANK $82
define T_CRAWL $56
define T_BUG   $50
define T_DOLLY $58
define T_ORCH  $59
define T_SUB   $5E
define T_AIR   $91              ; Captcha, Cursor
define T_BAL   $43              
define T_CACHE2 $61
define T_CACHE1 $65
define T_SHOT  $70

; ---- Ring Man's own machinery in stage 4: the platforms that come and go (metatiles 9 and $8C), his ring in the boss intro
bank $3E
org $D5A4
  db $FF
bank $3F
org $E0FD
  db $FF
bank $39
org $9030
  db $FF

; ---- the map IDs: flags (bit 3: lives on for 48 pixels past the edge of the screen), type, what it touches | its box, picture, energy
bank $38
org $817F+$3B
  db $98
org $820F+$3B
  db {T_BUG}
org $829F+$3B
  db $C2
org $832F+$3B
  db {DCA_BUG}
org $83BF+$3B
  db 3
org $844F+$3B
  db 0
org $817F+$3C
  db $98
org $820F+$3C
  db {T_DOLLY}
org $829F+$3C
  db $D3
org $832F+$3C
  db {DCA_DOLLY3}
org $83BF+$3C
  db 6
org $844F+$3C
  db 0
org $817F+$3E
  db $98
org $820F+$3E
  db {T_ORCH}
org $829F+$3E
  db $D0
org $832F+$3E
  db {DCA_ORCH}
org $83BF+$3E
  db 6
org $844F+$3E
  db 0
org $817F+$3F
  db $90
org $820F+$3F
  db {T_AIR}
org $829F+$3F
  db $D0
org $832F+$3F
  db {DCA_CAPT0}
org $83BF+$3F
  db 5
org $844F+$3F
  db 0
org $817F+$5D
  db $98
org $820F+$5D
  db {T_AIR}
org $829F+$5D
  db $50
org $832F+$5D
  db {DCA_CURSOR}
org $83BF+$5D
  db 3
org $844F+$5D
  db 0
org $817F+$32
  db $94
org $820F+$32
  db {T_BAL}
org $829F+$32
  db $13
org $832F+$32
  db {DCA_TWIN0}
org $83BF+$32
  db 16
org $844F+$32
  db 0
org $817F+$47
  db $93
org $820F+$47
  db {T_CACHE2}
org $829F+$47
  db $02
org $832F+$47
  db {DCA_CACHE2}
org $83BF+$47
  db 1
org $844F+$47
  db 0
org $817F+$4A
  db $93
org $820F+$4A
  db {T_CACHE1}
org $829F+$4A
  db $00
org $832F+$4A
  db {DCA_CACHE1}
org $83BF+$4A
  db 1
org $844F+$4A
  db 0
; ---- the types: bank and start of the code, what a touch costs, an ordinary explosion, sprite tables
bank $3A
org $85B3+{T_BUG}
  db {FO_BANK}
org $8683+{T_BUG}
  db Bug_Init
org $8753+{T_BUG}
  db Bug_Init>>8
org $8413+{T_BUG}
  db 2
org $84E3+{T_BUG}
  db 0
org $85B3+{T_DOLLY}
  db {FO_BANK}
org $8683+{T_DOLLY}
  db Dolly_Init
org $8753+{T_DOLLY}
  db Dolly_Init>>8
org $8413+{T_DOLLY}
  db 4
org $84E3+{T_DOLLY}
  db 0
org $85B3+{T_ORCH}
  db {FO_BANK}
org $8683+{T_ORCH}
  db Orch_Init
org $8753+{T_ORCH}
  db Orch_Init>>8
org $8413+{T_ORCH}
  db 3
org $84E3+{T_ORCH}
  db 0
org $85B3+{T_SUB}
  db {FO_BANK}
org $8683+{T_SUB}
  db Sub_Init2
org $8753+{T_SUB}
  db Sub_Init2>>8
org $8413+{T_SUB}
  db 2
org $84E3+{T_SUB}
  db 0
org $85B3+{T_AIR}
  db {FO_BANK}
org $8683+{T_AIR}
  db Air_Init
org $8753+{T_AIR}
  db Air_Init>>8
org $8413+{T_AIR}
  db 3
org $84E3+{T_AIR}
  db 0
org $85B3+{T_BAL}
  db {FO_BANK}
org $8683+{T_BAL}
  db Bal_Init
org $8753+{T_BAL}
  db Bal_Init>>8
org $8413+{T_BAL}
  db 4
org $84E3+{T_BAL}
  db 0
org $85B3+{T_CACHE2}
  db {FO_BANK}
org $8683+{T_CACHE2}
  db Cache_Init
org $8753+{T_CACHE2}
  db Cache_Init>>8
org $8413+{T_CACHE2}
  db 0
org $84E3+{T_CACHE2}
  db 0
org $85B3+{T_CACHE1}
  db {FO_BANK}
org $8683+{T_CACHE1}
  db Cache_Init
org $8753+{T_CACHE1}
  db Cache_Init>>8
org $8413+{T_CACHE1}
  db 0
org $84E3+{T_CACHE1}
  db 0
org $85B3+{T_SHOT}
  db {FO_BANK}
org $8683+{T_SHOT}
  db Shot_Init
org $8753+{T_SHOT}
  db Shot_Init>>8
org $8413+{T_SHOT}
  db 3
org $84E3+{T_SHOT}
  db 0
org $85B3+{T_CRAWL}
  db {DC_BANK}
org $8683+{T_CRAWL}
  db Mini_Tick
org $8753+{T_CRAWL}
  db Mini_Tick>>8
org $8413+{T_CRAWL}
  db 3
org $84E3+{T_CRAWL}
  db 0
bank $3F
org $DFFA+{T_BUG}
  db {FO_SPR_BANK}
org $DFFA+{T_DOLLY}
  db {FO_SPR_BANK}
org $DFFA+{T_ORCH}
  db {FO_SPR_BANK}
org $DFFA+{T_SUB}
  db {FO_SPR_BANK}
org $DFFA+{T_AIR}
  db {FO_SPR_BANK}
org $DFFA+{T_BAL}
  db {FO_SPR_BANK}
org $DFFA+{T_CACHE2}
  db {FO_SPR_BANK}
org $DFFA+{T_CACHE1}
  db {FO_SPR_BANK}
org $DFFA+{T_SHOT}
  db {FO_SPR_BANK}
org $DFFA+{T_CRAWL}
  db {DC_SPR_BANK}

bank {FO_BANK}
org $A000
; ---- shared
Fo_State:                       ; A = the new state, Y = its frames
  STA $0480,x
  TYA
  STA $0468,x
Fo_Rts:
  RTS
Fo_Tick:                        ; A, Y = the routine for every frame from now on (low, high)
  STA $0588,x
  TYA
  STA $05A0,x
  RTS
Fo_Face:                        ; towards Mega Man
  JSR $F4DC
  JMP $F4F6
Fo_Speed:                       ; Y = 1/256 pixels a frame, A = whole ones
  STA $03C0,x
  TYA
  STA $03A8,x
  RTS
Fo_Still:                       ; its legs stand still too
  LDA #0
  STA $0540,x
  STA $0570,x
  RTS
Fo_Fall:                        ; one frame of falling, feet 8 below the middle; carry = on the floor
  LDY #$0E
  LDA $99
  PHA
  LDA #$40
  STA $99
  JSR $F0F8
  PLA
  STA $99
  RTS
; walk on; carry = a wall or the end of the floor
Fo_Walk16:                      ; feet 16 below the middle, 32 wide
  LDA $0378,x
  PHA
  CLC
  ADC #8
  STA $0378,x
  LDA #12
  LDY #$24
  JSR Fo_Go
  PLA
  STA $0378,x
  RTS
Fo_Walk:                        ; feet 8 below the middle, 16 wide
  LDA #6
  LDY #$20
Fo_Go:                          ; A = so far ahead + 1 there must be a floor, Y = MM4's points for walls
  STA $0E
  TYA
  PHA
  LDA $0330,x
  PHA
  LDA $0348,x
  PHA
  LDA $0420,x
  LSR
  LDA $0330,x
  BCC .left
  ADC $0E                       ; (carry set)
  STA $0330,x
  BCC .look
  INC $0348,x
  BCS .look
.left:
  SBC $0E                       ; (carry clear)
  STA $0330,x
  BCS .look
  DEC $0348,x
.look:
  LDY #$10
  JSR $D2FC
  PLA
  STA $0348,x
  PLA
  STA $0330,x
  LDA $10
  AND #$10
  BEQ .edge
  PLA
  TAY
  JMP $F3ED
.edge:
  PLA
  SEC
  RTS
Fo_InFront:                     ; carry set = Mega Man is on the side it looks to; A = how far
  JSR $F6E6
  STA $00
  LDA #0
  ROL                           ; 1 = he is to the right
  EOR $0420,x
  LSR
  LDA $00
  BCC .yes                      ; (0420: 1 right, 2 left)
  CLC
  RTS
.yes:
  SEC
  RTS
Fo_Sees:                        ; carry set = in front, nearer than $0E, and no higher or lower than $0F
  JSR Fo_InFront
  BCC .no
  CMP $0E
  BCS .no
  JSR $F6D7
  CMP $0F
  BCS .no
  SEC
  RTS
.no:
  CLC
  RTS
Fo_Boom:                        ; X blows up, as if shot
  LDA #0
  STA $0408,x
  STA $0450,x
  STA $05A0,x
  STA $05B8,x
  LDA $0528,x                   ; nothing to stand on
  AND #$FC
  STA $0528,x
  LDA #$9D
  STA $0300,x
  LDA #$27
  JSR $F6BE
  LDA #$19
  JMP $F446
Fo_BoomY:                       ; the same for Y
  TXA
  PHA
  TYA
  TAX
  JSR Fo_Boom
  TXA
  TAY
  PLA
  TAX
  RTS
Fo_Shot:                        ; A = picture, Y = kind: a new object at X's place, slot Y; carry set = no room
  STA $0F
  STY $0E
  JSR $FB6C
  BCC +
  RTS
+
  LDA $0F
  JSR $F452
  LDA $0E
  STA $0510,y
  LDA #{T_SHOT}
Fo_New:                         ; A = the type of the new object Y
  STA $0300,y
  LDA #0
  STA $05A0,y
  STA $05B8,y
  STA $03A8,y
  STA $03C0,y
  STA $03D8,y
  STA $03F0,y
  STA $0318,y
  STA $0360,y
  STA $0408,y
  LDA #1
  STA $0450,y
  LDA #$FF
  STA $0438,y
  LDA $0528,y                   ; lives on a little past the edge
  ORA #8
  STA $0528,y
  LDA $0420,x
  STA $0420,y
  TXA
  STA $04F8,y                   ; whose it is
  CLC
  RTS
; what belongs to them. Kind ($0510): 0 a crate falls  1 the Captcha's light  2 a bolt  3 the lock on the hatch  4 a note  5 the Cursor's corners
Shot_Init:
  LDY $0510,x
  LDA .lo,y
  STA $0588,x
  LDA .hi,y
  STA $05A0,x
  RTS
.lo:
  db Crate_Tick,Light_Tick,Foe_Bolt_Tick,Hatch_Tick,Note_Tick,Aim_Tick
.hi:
  db Crate_Tick>>8,Light_Tick>>8,Foe_Bolt_Tick>>8,Hatch_Tick>>8,Note_Tick>>8,Aim_Tick>>8
Crate_Tick:                     ; thrown, gone at the floor
  LDA $99
  PHA
  LDA #$30
  STA $99
  JSR $F2A7
  PLA
  STA $99
  JSR $F413
  LDY #$02
  JSR $D2FC
  LDA $10
  AND #$10
  BEQ .rts
  LDA $03F0,x
  BMI .gone
.rts:
  RTS
.gone:
  JMP $DC00
Foe_Bolt_Tick:                      ; straight on, through walls. $0498/$04B0 x speed, $04C8/$04E0 y speed, signed
  LDA $0498,x
  CLC
  ADC $0318,x
  STA $0318,x
  LDY #0
  LDA $04B0,x
  BPL +
  DEY
+
  ADC $0330,x
  STA $0330,x
  TYA
  ADC $0348,x
  STA $0348,x
  LDA $04C8,x
  CLC
  ADC $0360,x
  STA $0360,x
  LDA $04E0,x
  ADC $0378,x
  STA $0378,x
  CMP #236
  BCS .gone
  CMP #6
  BCC .gone
  RTS
.gone:
  JMP $DC00
Fo_Aim:                         ; the bolt Y flies from X's place to where Mega Man is now, 2 pixels a frame along the longer way
  TYA
  PHA
  JSR $F6E6
  STA $02
  LDA #0
  ROL
  STA $04                       ; 1 = right
  JSR $F6D7
  STA $03
  LDA #0
  ROL
  STA $05                       ; 1 = down
  PLA
  TAY
  LDA $02
  CMP $03
  BCS .wide
  STA $06
  LDA $03
  STA $07
  JSR Fo_Ratio
  STA $0498,y
  LDA #0
  ROL
  STA $04B0,y
  LDA #2
  STA $04E0,y
  BNE .signs
.wide:
  STA $07
  LDA $03
  STA $06
  JSR Fo_Ratio
  STA $04C8,y
  LDA #0
  ROL
  STA $04E0,y
  LDA #2
  STA $04B0,y
.signs:
  LDA $04
  BNE +
  SEC
  SBC $0498,y                   ; (A = 0)
  STA $0498,y
  LDA #0
  SBC $04B0,y
  STA $04B0,y
+
  LDA $05
  BNE +
  SEC
  SBC $04C8,y
  STA $04C8,y
  LDA #0
  SBC $04E0,y
  STA $04E0,y
+
  RTS
Fo_Ratio:                       ; $06 / $07, not more than 1: carry and A = twice that in 1/256
  LDA #0
  STA $08
  LDA $07
  BEQ .none
  TXA
  PHA
  LDX #8
  LDA $06
-
  ASL
  BCS .less
  CMP $07
  BCC .no
.less:
  SBC $07
  SEC
.no:
  ROL $08
  DEX
  BNE -
  PLA
  TAX
.none:
  LDA $08
  ASL
  RTS

; ---- Bug: crawls about. Three points of energy, an ordinary shot takes one: then it is two small ones. A charged one ends it
Bug_Init:
  JSR Fo_Face
  LDY #$80
  LDA #0
  JSR Fo_Speed
  LDA #Bug_Tick
  LDY #Bug_Tick>>8
  JMP Fo_Tick
Bug_Tick:
  LDA $0450,x
  CMP #3
  BCC .split
  JSR Fo_Fall
  BCC .rts
  LDA $0468,x                   ; every 96 frames it stops for 24 and thinks
  BNE +
  LDA #120
  STA $0468,x
+
  DEC $0468,x
  LDA $0468,x
  CMP #24
  BCC .stands
  JSR Fo_Walk
  BCC .rts
  JMP $F6AB                     ; turn round
.stands:
  JMP Fo_Still
.rts:
  RTS
.split:
  JSR $FB6C
  BCS +                         ; no room: just one
  LDA #{DCA_LING}
  JSR $F452
  LDA #{T_BUG}
  JSR Fo_New
  LDA #1
  JSR .small
+
  TXA
  TAY
  LDA #{DCA_LING}
  STA $0558,y
  LDA #0
  STA $0540,y
  STA $0570,y
  LDA #2
.small:                         ; object Y runs off to side A
  STA $0420,y
  LSR
  LDA $0528,y
  AND #$BF
  BCC +
  ORA #$40
+
  STA $0528,y
  LDA #1
  STA $0450,y
  STA $03C0,y
  LDA #$60
  STA $03A8,y
  LDA #3
  STA $03F0,y
  LDA #0
  STA $03D8,y
  STA $0480,y
  LDA #16                       ; nothing hurts it so long
  STA $0468,y
  LDA #$8E
  STA $0408,y
  LDA #Ling_Tick
  STA $0588,y
  LDA #Ling_Tick>>8
  STA $05A0,y
  RTS
Ling_Tick:
  LDA $0468,x
  BEQ .on
  DEC $0468,x
  BNE .on
  LDA #$CE
  STA $0408,x
.on:
  LDA $03F0,x
  BMI .falls
  JSR Fo_Fall                   ; on the way up: walls only
  JMP .walls
.falls:
  JSR Fo_Fall
  BCS .floor
.walls:
  LDY #$20
  JSR $F3ED
  BCC .rts
  JMP $F6AB
.floor:
  JSR Fo_Walk
  BCC .rts
  LDA #2                        ; at a wall or an edge: a hop and back
  STA $03F0,x
  JMP $F6AB
.rts:
  RTS

; ---- Dolly: $04F8 = crates left (energy - 3). Fewer crates: faster. None: it lies down and races
Dolly_Init:
  JSR Fo_Face
  LDA #3
  STA $04F8,x
  LDA #Dolly_Tick
  LDY #Dolly_Tick>>8
  JSR Fo_Tick
Dolly_Roll:
  LDA #0
  LDY #60
  JSR Fo_State
  LDY $04F8,x
  LDA Dolly_Speed,y
  TAY
  LDA #0
  JSR Fo_Speed
Dolly_Look:
  LDY $04F8,x
  LDA .anim,y
  JMP $F446
.anim:
  db {DCA_DOLLY_FLAT},{DCA_DOLLY1},{DCA_DOLLY2},{DCA_DOLLY3}
Dolly_Speed:
  db $00,$E0,$A0,$70
Dolly_Tick:
  LDA $0480,x
  CMP #4
  BCC +
  JMP .flat
+
  LDA $0450,x                   ; hit?
  SEC
  SBC #3
  BCC +
  BNE .has
+
  JMP .down
.has:
  CMP $04F8,x
  BEQ .same
  STA $04F8,x
  JSR Dolly_Crate
  JSR Dolly_Look
.same:
  LDA $0468,x
  BEQ +
  DEC $0468,x
+
  LDA $0480,x
  BEQ .rolls
  CMP #2
  BCC .winds
  BEQ .rams
  JSR Fo_Still
  LDA $0468,x                   ; 3: a rest
  BNE .rts
  JSR Fo_Face
  JMP Dolly_Roll
.winds:                         ; stands and looks at him
  JSR Fo_Still
  LDA $0468,x
  BNE .rts
  LDA #2
  LDY #70
  JSR Fo_State
  LDY $04F8,x
  LDA .fast,y
  TAY
  LDA #1
  JMP Fo_Speed
.rams:
  LDA $0468,x
  BEQ .rest
  JSR Fo_Walk16
  BCC .rts
.rest:
  LDA #3
  LDY #36
  JMP Fo_State
.rolls:
  LDA $0468,x
  BNE .on
  LDA #104
  STA $0E
  LDA #40
  STA $0F
  JSR Fo_Sees
  BCC .on
  LDA #1
  LDY #22
  JMP Fo_State
.on:
  JSR Fo_Walk16
  BCC .rts
  JMP $F6AB
.rts:
  RTS
.fast:
  db $00,$C0,$80,$40
.down:                          ; the last crate is gone
  LDA #0
  STA $04F8,x
  JSR Dolly_Crate
  LDA #$CC
  STA $0408,x
  LDA #4
  LDY #26
  JSR Fo_State
  JSR Fo_Face
  JMP Dolly_Look
.flat:
  DEC $0468,x
  CMP #5
  BEQ .races
  JSR Fo_Still
  LDA $0468,x
  BNE .rts
  JSR Fo_Face
  LDA #5
  LDY #0
  JSR Fo_State
  LDA #2
  LDY #$20
  JMP Fo_Speed
.races:
  JSR Fo_Walk16
  BCC .rts
  LDA #4
  LDY #20
  JMP Fo_State
Dolly_Crate:                    ; one flies off behind it
  LDA #{DCA_CRATE}
  LDY #0
  JSR Fo_Shot
  BCS .none
  LDA $0378,x
  SEC
  SBC #20
  STA $0378,y
  LDA $0420,x
  EOR #3
  STA $0420,y
  LDA #1
  STA $03C0,y
  LDA #3
  STA $03F0,y
.none:
  RTS

; ---- Orchestrator: floats about $0498 (page $04F8), $04C8, $04E0 = how far it has come. Its state is the order: 0 charge, 1 into a wall, 2 jump at him
Orch_Init:
  LDA $0378,x
  STA $04C8,x
  LDA $0330,x
  STA $0498,x
  LDA $0348,x
  STA $04F8,x
  LDA #Orch_Tick
  LDY #Orch_Tick>>8
  JSR Fo_Tick
  LDA #1                        ; begins with the wall
  JSR Orch_Order
  LDA #0
  JSR Orch_Call
  LDA #1
Orch_Call:                      ; a subagent; A = 0 the lower one of the wall, 1 the upper one
  PHA
  JSR $FB6C
  BCS .none
  LDA #{DCA_SUB}
  JSR $F452
  LDA #{T_SUB}
  JSR Fo_New
  LDA #$CE
  STA $0408,y
  PLA
  STA $0510,y
  RTS
.none:
  PLA
  RTS
Orch_Order:
  TAY
  LDA .time,y
  STA $0468,x
  TYA
  STA $0480,x
  LDA .look,y
  JMP $F446
.time:
  db 150,110,60
.look:
  db {DCA_ORCH},{DCA_ORCH_UP},{DCA_ORCH_UP}
Orch_Tick:                      ; floats in a wide figure eight: 40 pixels to either side, 10 up and down
  JSR Fo_Face
  INC $04E0,x
  LDA $04E0,x
  TAY
  LDA Orch_Sine,y
  PHA
  CLC
  ADC $0498,x
  STA $0330,x
  PLA
  AND #$80
  BEQ +
  LDA #$FF
+
  ADC $04F8,x
  STA $0348,x
  LDA $04E0,x
  ASL
  TAY
  LDA Orch_Sine,y               ; / 4
  CMP #$80
  ROR
  CMP #$80
  ROR
  CLC
  ADC $04C8,x
  STA $0378,x
  DEC $0468,x
  BNE .rts
  LDY $0480,x
  INY
  CPY #3
  BCC +
  LDY #0
+
  TYA
  JSR Orch_Order
  LDA $0480,x
  CMP #1
  BNE .rts
  LDA #0                        ; those who are missing come back
  JSR Orch_Has
  BCS +
  LDA #0
  JSR Orch_Call
+
  LDA #1
  JSR Orch_Has
  BCS .rts
  LDA #1
  JMP Orch_Call
.rts:
  RTS
Orch_Sine:
  db $00,$01,$02,$03,$04,$05,$06,$07,$08,$09,$0A,$0B,$0C,$0D,$0D,$0E
  db $0F,$10,$11,$12,$13,$14,$15,$15,$16,$17,$18,$19,$19,$1A,$1B,$1C
  db $1C,$1D,$1E,$1E,$1F,$20,$20,$21,$21,$22,$22,$23,$23,$24,$24,$25
  db $25,$25,$26,$26,$26,$27,$27,$27,$27,$27,$28,$28,$28,$28,$28,$28
  db $28,$28,$28,$28,$28,$28,$28,$27,$27,$27,$27,$27,$26,$26,$26,$25
  db $25,$25,$24,$24,$23,$23,$22,$22,$21,$21,$20,$20,$1F,$1E,$1E,$1D
  db $1C,$1C,$1B,$1A,$19,$19,$18,$17,$16,$15,$15,$14,$13,$12,$11,$10
  db $0F,$0E,$0D,$0D,$0C,$0B,$0A,$09,$08,$07,$06,$05,$04,$03,$02,$01
  db $00,$FF,$FE,$FD,$FC,$FB,$FA,$F9,$F8,$F7,$F6,$F5,$F4,$F3,$F3,$F2
  db $F1,$F0,$EF,$EE,$ED,$EC,$EB,$EB,$EA,$E9,$E8,$E7,$E7,$E6,$E5,$E4
  db $E4,$E3,$E2,$E2,$E1,$E0,$E0,$DF,$DF,$DE,$DE,$DD,$DD,$DC,$DC,$DB
  db $DB,$DB,$DA,$DA,$DA,$D9,$D9,$D9,$D9,$D9,$D8,$D8,$D8,$D8,$D8,$D8
  db $D8,$D8,$D8,$D8,$D8,$D8,$D8,$D9,$D9,$D9,$D9,$D9,$DA,$DA,$DA,$DB
  db $DB,$DB,$DC,$DC,$DD,$DD,$DE,$DE,$DF,$DF,$E0,$E0,$E1,$E2,$E2,$E3
  db $E4,$E4,$E5,$E6,$E7,$E7,$E8,$E9,$EA,$EB,$EB,$EC,$ED,$EE,$EF,$F0
  db $F1,$F2,$F3,$F3,$F4,$F5,$F6,$F7,$F8,$F9,$FA,$FB,$FC,$FD,$FE,$FF
Orch_Has:                       ; carry set = its subagent A lives, in slot Y
  STA $00
  STX $01
  LDY #$17
-
  LDA $0300,y
  CMP #{T_SUB}
  BNE .next
  LDA $04F8,y
  CMP $01
  BNE .next
  LDA $0510,y
  CMP $00
  BNE .next
  SEC
  RTS
.next:
  DEY
  CPY #7
  BNE -
  CLC
  RTS

; ---- its subagents: $04F8 = the Orchestrator, $0510 = 0 or 1. State 0 follows orders, 1 in the air, 2 no one left to follow
Sub_Init2:
  LDA #Work_Tick
  LDY #Work_Tick>>8
  JSR Fo_Tick
  JSR Fo_Face
  LDA #1
  LDY #$40
  JMP Fo_Speed
Work_Look:                      ; A = its picture, if it isn't that already
  CMP $0558,x
  BEQ .rts
  JMP $F446
.rts:
  RTS
Work_Tick:
  LDA $0480,x
  CMP #2
  BNE +
  JMP Work_Panic
+
  LDY $04F8,x
  LDA $0300,y
  CMP #{T_ORCH}
  BEQ .leader
  CMP #{T_BAL}
  BEQ .leader
  LDA #$CE
  STA $0408,x
  LDA #2                        ; the Orchestrator is gone
  LDY #130
  JSR Fo_State
  LDA $0510,x                   ; one this way, one that way
  CLC
  ADC #1
  STA $0420,x
  JSR $F4F6
  LDA #{DCA_SUB_X}
  JMP $F446
.leader:
  LDA $0480,x
  BEQ .orders
  LDA $03F0,x                   ; in the air
  BMI .falls
  JSR Work_Fall
  JMP .air
.falls:
  JSR Work_Fall
  BCC .air
  LDA #0
  STA $0480,x
.air:
  JMP Work_Glide
.orders:
  LDA $0480,y
  CMP #1
  BEQ Work_Wall
  PHA
  LDA #$CE
  STA $0408,x
  JSR Work_Fall
  PLA
  BCS +
  RTS
+
  TAY
  BNE .jump
  LDA $95                       ; charge
  AND #31
  BNE +
  JSR Fo_Face
+
  LDA #{DCA_SUB}
  JSR Work_Look
  JSR Work_Walk
  BCC .rts
  JMP $F6AB
.jump:                          ; the lower one at once, the other half a second later
  LDY $04F8,x
  LDA $0468,y
  LDY $0510,x
  CMP .when,y
  BNE .rts
  JSR Fo_Face
  LDA #1
  STA $0480,x
  LDA #5
  STA $03F0,x
  LDA #0
  STA $03D8,x
  LDA #{DCA_SUB_ARMS}
  JMP $F446
.when:
  db 50,24
.rts:
  RTS
Work_Wall:                      ; 26 pixels in front of the Orchestrator, one on top of the other: shots bounce off
  LDA $0330,y
  STA $00
  LDA $0420,y
  LSR
  LDA $00
  BCC .left
  ADC #25
  JMP +
.left:
  SBC #25
+
  STA $00
  SEC
  SBC $0330,x
  BPL +
  EOR #$FF
  CLC
  ADC #1
+
  CMP #12
  BCC .there
  LDA #$CE
  STA $0408,x
  LDA $0330,x                   ; on the way there
  CMP $00
  LDA #1
  BCC +
  LDA #2
+
  STA $0420,x
  JSR $F4F6
  JSR Work_Fall
  LDA #{DCA_SUB}
  JSR Work_Look
  JMP Work_Glide
.there:                         ; from here on they keep step with it, a pixel a frame
  LDA $00
  CMP $0330,x
  BEQ .same
  BCC .back
  INC $0330,x
  BNE .same
.back:
  DEC $0330,x
.same:
  LDA $0420,y
  STA $0420,x
  JSR $F4F6
  LDA #$8E
  STA $0408,x
  LDA #{DCA_SUB_ARMS}
  JSR Work_Look
  LDA $0510,x
  BEQ .lower
  LDA $04F8,x                   ; is there one to stand on?
  TAY
  STX $02
  TAX
  LDA #0
  JSR Orch_Has
  LDX $02
  BCC .lower
  LDA $0378,y
  SEC
  SBC #15
  CMP $0378,x
  BCS .rts                      ; it is up there
  LDA $0378,x
  SBC #1                        ; (carry clear: 2)
  STA $0378,x
  LDA #0
  STA $03F0,x
  STA $03D8,x
.rts:
  RTS
.lower:
  JMP Work_Fall
Work_Panic:                     ; runs to and fro, bumps into things, falls down in the end
  DEC $0468,x
  BNE +
  JMP Fo_Boom
+
  JSR Work_Fall
  BCC .rts
  LDA $95
  AND #31
  CMP $0468,x
  BEQ .turn
  JSR Work_Walk
  BCC .rts
.turn:
  JMP $F6AB
.rts:
  RTS

; Their floor and walls. The twins' room is flat from the lock to the wall: no need to ask for its blocks, 900 cycles less for each of them
define TWIN_ROOM 6
Work_Fall:                      ; as Fo_Fall
  LDA $2B
  CMP #{TWIN_ROOM}
  BEQ +
  JMP Fo_Fall
+
  LDA $03F0,x
  BEQ .rests
  BPL .falls
.rests:
  LDA $0378,x
  CMP #184
  BCS .floor
.falls:
  LDA $99
  PHA
  LDA #$40
  STA $99
  JSR $F2A7
  PLA
  STA $99
  LDA $03F0,x
  BPL .air
  LDA $0378,x
  CMP #184
  BCC .air
.floor:
  LDA #184
  STA $0378,x
  LDA #0
  STA $03D8,x
  STA $03F0,x
  SEC
  RTS
.air:
  CLC
  RTS
Work_Walk:                      ; as Fo_Walk
  LDA $2B
  CMP #{TWIN_ROOM}
  BEQ Work_Flat
  JMP Fo_Walk
Work_Glide:                     ; as $F3ED
  LDA $2B
  CMP #{TWIN_ROOM}
  BEQ Work_Flat
  LDY #$20
  JMP $F3ED
Work_Flat:
  LDA $0420,x
  LSR
  LDA $0330,x
  BCC .left
  CMP #230
  BCS .wall
  BCC .go
.left:
  CMP #74
  BCC .wall
.go:
  JSR $F413
  CLC
  RTS
.wall:
  SEC
  RTS

; ---- the two in the air: which one it is, its picture tells
Air_Init:
  LDA $0558,x
  CMP #{DCA_CAPT0}
  BEQ Capt_Init
  JMP Cur_Init

; ---- Captcha: state 0 its eye is open and its light looks for Mega Man ($0510 = the light's slot): who moves in it is shot at, who stands still
; ticks off its squares ($04C8 = 0-8, $0498 = frames to the next). State 1: all ticked, the eye is shut, now it can be hurt. State 2: it shoots.
; $04B0 = frames he moved, $04E0, $04F8 = where he was a frame ago
Capt_Init:
  LDA #Capt_Tick
  LDY #Capt_Tick>>8
  JSR Fo_Tick
Capt_Open:
  LDA #0
  STA $04B0,x
  STA $04C8,x
  STA $0498,x
  LDY #0
  JSR Fo_State
  LDA #$90
  STA $0408,x
  JSR Capt_Look
  LDA #{DCA_LIGHT}
  LDY #1
  JSR Fo_Shot
  BCS +
  TYA
  STA $0510,x
+
  RTS
Capt_Look:
  LDA $04C8,x
  CLC
  ADC #{DCA_CAPT0}
  CMP $0558,x
  BEQ .rts
  JMP $F446
.rts:
  RTS
Capt_Tick:
  LDA $0480,x
  BEQ .open
  DEC $0468,x
  CMP #1
  BEQ .shut
  LDA $0468,x                   ; 2: three bolts
  BEQ Capt_Open
  AND #15
  CMP #8
  BNE .rts
  LDA #{DCA_BOLT}
  LDY #2
  JSR Fo_Shot
  BCS .rts
  LDA #$BA
  STA $0408,y
  LDA #$2F
  JSR $F6BE
  JMP Fo_Aim
.shut:
  LDA $0468,x
  BEQ Capt_Open
.rts:
  RTS
.open:
  LDY $0510,x                   ; its light is on him?
  LDA $0300,y
  CMP #{T_SHOT}
  BNE .dark
  LDA $0330,y
  SEC
  SBC $0330
  BPL +
  EOR #$FF
  CLC
  ADC #1
+
  CMP #12
  BCS .dark
  LDA $0330
  CMP $04E0,x
  BNE .moved
  LDA $0378
  CMP $04F8,x
  BNE .moved
  INC $0498,x
  LDA $0498,x
  CMP #9
  BCC .was
  LDA #0
  STA $0498,x
  INC $04C8,x
  LDA #$2E                      ; tick
  JSR $F6BE
  JSR Capt_Look
  LDA $04C8,x
  CMP #8
  BCC .was
  JSR Capt_Dark
  LDA #1
  LDY #170
  JSR Fo_State
  LDA #$D0
  STA $0408,x
  LDA #{DCA_CAPT_SHUT}
  JMP $F446
.moved:
  INC $04B0,x
  LDA $04B0,x
  CMP #10
  BCC .was
  JSR Capt_Dark
  LDA #0
  STA $04C8,x
  JSR Capt_Look
  LDA #2
  LDY #60
  JSR Fo_State
  LDA #$2D
  JMP $F6BE
.dark:
  LDA #0
  STA $04B0,x
.was:
  LDA $0330
  STA $04E0,x
  LDA $0378
  STA $04F8,x
  RTS
Capt_Dark:                      ; the light goes out
  LDY $0510,x
  LDA #1
  STA $0468,y
  RTS
Light_Tick:                     ; $04F8 = its Captcha. Goes to Mega Man, 1 pixel a frame, if he is within 112 pixels of the Captcha, else back
  LDY $04F8,x
  LDA $0468,x
  BNE .quit
  LDA $0300,y
  CMP #{T_AIR}
  BEQ +
.quit:
  JMP $DC00
+
  LDA $0330,y
  STA $00
  LDA $0348,y
  STA $01
  LDA $0330
  SEC
  SBC $00
  STA $02
  LDA $0348
  SBC $01
  BEQ .right
  CMP #$FF
  BNE .home
  LDA $02
  CMP #$90
  BCC .home
  BCS .him
.right:
  LDA $02
  CMP #112
  BCS .home
.him:
  LDA $0330
  STA $00
  LDA $0348
  STA $01
.home:
  LDA $0330,x
  SEC
  SBC $00
  STA $02
  LDA $0348,x
  SBC $01
  BMI .plus
  ORA $02
  BEQ .height
  LDA $0330,x
  BNE +
  DEC $0348,x
+
  DEC $0330,x
  JMP .height
.plus:
  INC $0330,x
  BNE .height
  INC $0348,x
.height:                        ; at his height, slowly
  LDA $0378,x
  CMP $0378
  BEQ .rts
  BCS .up
  INC $0378,x
  INC $0378,x
.up:
  DEC $0378,x
.rts:
  RTS

; ---- Cursor: $0480 = 0 waits, 1 aims: four corners ($04C8 = their slot) go to Mega Man, $0498 = how long they have had him, 2 locked on: it flies to where
; he was, 3 has him by the head: up to $04E0, then along to $04B0, then lets go ($0498 = how often he pressed jump, left or right: ten
; times free him), 4 rests as an hourglass, 5 he wasn't there: it looks around with a question mark.
; Who slides or climbs can't be aimed at. It hurts no one itself
define CUR_OVER 15              ; the hand is so far above his middle
define CUR_LOCK 36
define CUR_FREE 10
Cur_Init:
  LDA #Cur_Tick
  LDY #Cur_Tick>>8
  JSR Fo_Tick
  LDA $0528,x                   ; never mirrored
  AND #$BF
  STA $0528,x
Cur_Wait:
  LDA #0
  STA $0480,x
  LDA #{DCA_CURSOR}
  JMP $F446
Cur_Tick:
  LDA $0480,x
  BEQ .waits
  CMP #2
  BCC .aims
  BEQ .flies
  CMP #3
  BNE +
  JMP Cur_Holds
+
  DEC $0468,x
  BEQ Cur_Wait
.rts:
  RTS
.flies:
  JMP Cur_Flies
.waits:
  LDA $0528,x                   ; on the screen, and he is near?
  BPL .rts
  LDA $95
  AND #7
  BNE +
  LDA $95                       ; up and down
  AND #32
  BEQ .down
  DEC $0378,x
  BNE +
.down:
  INC $0378,x
+
  LDA $30                       ; not while he is beamed in or on a ladder
  CMP #3
  BCS .rts
  JSR $F6E6
  CMP #104
  BCS .rts
  LDA #{DCA_AIM}
  LDY #5
  JSR Fo_Shot
  BCS .rts
  TYA
  STA $04C8,x
  LDA #0
  STA $0498,x
  LDA #1
  LDY #240
  JSR Fo_State
  LDA #$2D
  JMP $F6BE
.aims:
  DEC $0468,x
  BNE +
  JMP Cur_Rest
+
  LDA $0498,x
  CMP #{CUR_LOCK}
  BCC .float
  LDA #2
  LDY #14
  JSR Fo_State
  LDA #$29
  JSR $F6BE
  LDA #{DCA_CURSOR_HAND}
  JMP $F446
.float:                         ; it comes along, a pixel a frame
  LDA $0378
  SEC
  SBC #42
  BCS +
  LDA #0
+
  CMP #24
  BCS +
  LDA #24
+
  CMP $0378,x
  BEQ .side
  BCC .up
  INC $0378,x
  BNE .side
.up:
  DEC $0378,x
.side:
  JSR $F6E6
  BCC .left
  CMP #36
  BCS Cur_Right
  RTS
.left:
  CMP #36
  BCS Cur_Left
  RTS
Cur_Right:
  INC $0330,x
  BNE +
  INC $0348,x
+
  RTS
Cur_Left:
  LDA $0330,x
  BNE +
  DEC $0348,x
+
  DEC $0330,x
  RTS
Aim_Tick:                       ; $04F8 = its cursor
  LDY $04F8,x
  LDA $0300,y
  CMP #{T_AIR}
  BNE .gone
  TXA
  CMP $04C8,y
  BNE .gone
  LDA $0480,y
  CMP #1
  BEQ .follow
  CMP #2
  BNE .gone
  RTS                           ; locked: it stays where it is
.gone:
  JMP $DC00
.follow:
  LDA $0378
  CMP $0378,x
  BEQ .side
  BCC .up
  INC $0378,x
  BNE .side
.up:
  DEC $0378,x
.side:                          ; five pixels in four frames; he runs a little faster
  JSR .step
  LDA $95
  AND #3
  BNE +
  JSR .step
+
  LDY $04F8,x
  JSR $F6E6
  CMP #11
  BCS .lost
  JSR $F6D7
  CMP #14
  BCS .lost
  LDA $30
  CMP #2
  BCS .lost
  LDA $0498,y
  CLC
  ADC #1
  STA $0498,y
  CMP #{CUR_LOCK}
  BEQ .has
  AND #7
  BNE .rts
  LDA #$2E                      ; tick
  JMP $F6BE
.has:
  LDA #{DCA_AIM_LOCKED}
  JMP $F446
.lost:
  LDA $0498,y
  BEQ .rts
  LDA $95
  LSR
  BCC .rts
  LDA $0498,y
  SBC #1
  STA $0498,y
.rts:
  RTS
.step:
  JSR $F6E6
  BCC +
  BEQ .rts
  JMP Cur_Right
+
  JMP Cur_Left
Cur_Flies:                      ; after a moment, to the corners, 5 pixels a frame
  LDA $0468,x
  BEQ +
  DEC $0468,x
  RTS
+
  LDA #5
  STA $02
  LDY $04C8,x
.pixel:
  LDA #0
  STA $03
  LDA $0330,x
  CMP $0330,y
  BNE .across
  LDA $0348,x
  CMP $0348,y
  BEQ .height
.across:
  INC $03
  LDA $0330,x
  CMP $0330,y
  LDA $0348,x
  SBC $0348,y
  BCS +
  JSR Cur_Right
  JMP .height
+
  JSR Cur_Left
.height:
  LDA $0378,y
  SEC
  SBC #{CUR_OVER}
  CMP $0378,x
  BEQ .next
  INC $03
  BCC +
  INC $0378,x
  BNE .next
+
  DEC $0378,x
.next:
  LDA $03
  BEQ .there
  DEC $02
  BNE .pixel
  RTS
.there:
  JSR $F6E6                     ; is he still here?
  CMP #15
  BCS Cur_Lost
  LDA $0378
  SEC
  SBC $0378,y
  CLC
  ADC #18
  CMP #37
  BCS Cur_Lost
  LDA $30
  CMP #2
  BCS Cur_Lost
  LDA $3C
  BEQ Cur_Grab
Cur_Lost:
  LDA #5
  LDY #120
  JSR Fo_State
  LDA #$2E
  JSR $F6BE
  LDA #{DCA_CURSOR_LOST}
  JMP $F446
Cur_Rest:
  LDA #4
  LDY #110
  JSR Fo_State
  LDA #{DCA_CURSOR_BUSY}
  JMP $F446
Cur_Grab:
  LDA $0348                     ; where to? Two places in each room
  LDY #6
-
  CMP .screen,y
  BEQ +
  DEY
  BPL -
  LDY #7
+
  LDA $95
  AND #4
  BEQ +
  TYA
  ORA #8
  TAY
+
  LDA .x,y
  STA $04B0,x
  LDA .y,y
  STA $04E0,x
  LDA #0
  STA $0498,x
  STA $0510,x
  JSR Cur_ToHim
  LDA #3
  LDY #220
  JSR Fo_State
  LDA #$2B
  JSR $F6BE
  LDA #{DCA_CURSOR_GRAB}
  JMP $F446
.screen:
  db 1,3,9,11,12,14,17
.x:                             ; over the contacts, or back where he came from
  db 128,216,216,176, 24,208,104,128
  db  24, 24,152, 24, 56, 88, 24, 24
.y:
  db  72, 72,100,124,100,140, 76, 72
  db 100,140,112,124, 64,180, 76, 72
Cur_ToHim:                      ; the hand to his head; he hangs still
  LDA $0330
  STA $0330,x
  LDA $0348
  STA $0348,x
  LDA $0378
  SEC
  SBC #{CUR_OVER}
  STA $0378,x
  LDA #1
  STA $30
  LDA #0
  STA $03D8
  STA $03F0
.rts:
  RTS
Cur_Holds:
  LDA $30                       ; hurt or worse
  CMP #2
  BCC +
  JMP Cur_Rest
.free:
  JMP .drop
+
  DEC $0468,x
  BEQ .free
  LDA $14                       ; he struggles: jump, left, right
  AND #$83
  BEQ +
  INC $0498,x
  LDA $0498,x
  CMP #{CUR_FREE}
  BCS .free
  LDY #2                        ; it shakes
  LSR
  BCC .shake
  LDY #$FE
.shake:
  TYA
  CLC
  ADC $0330,x
  STA $0330,x
  LDA #$2E
  JSR $F6BE
+
  LDA $0330,x                   ; whatever he did himself: he is at the hand
  STA $0330
  LDA $0348,x
  STA $0348
  LDA $0378,x
  CLC
  ADC #{CUR_OVER}
  STA $0378
  SEC                           ; up, 2 pixels a frame, till it is high enough or something is above him
  SBC #2
  CMP $04E0,x
  BCC .along
  STA $0378
  LDX #0
  LDY #1
  JSR $D2FC
  LDX $EB
  LDA $10
  AND #$10
  BEQ .him
  INC $0378
  INC $0378
  JMP .along
.him:
  JMP Cur_ToHim
.along:                         ; 1.5 pixels a frame, with MM4's own walls for him
  LDA $04B0,x
  SEC
  SBC $0330
  CLC
  ADC #2
  CMP #5
  BCC .drop
  LDY #1
  LDA $0330
  CMP $04B0,x
  BCC +
  INY
+
  TYA
  STA $0420,x
  LDA #1
  LDY #$80
  JSR Fo_Speed
  LDA $0330
  PHA
  JSR $F37C
  PLA
  CMP $0330
  BNE .him
  INC $0510,x                   ; a wall
  LDA $0510,x
  CMP #6
  BCC .him
.drop:
  JSR Cur_ToHim
  LDA #$2D
  JSR $F6BE
  JMP Cur_Rest

; ---- Twin Orchestrators (mini-boss), $0510 = 0 purple, 1 orange. They take turns: one conducts the subagent they share, the other sends six notes out that stop and drop in a random order, or swoops; every
; fifth step they change sides. Each has its own 16 points and its own bar (Twin_Bars). Whoever is left does it all half as fast again, with two subagents.
; $0480 = the order its subagents see (0 charge, 2 jump), $0468 = frames left of the step, $03D8 = step, $03F0 = what it does: 0 comes down, 1 conducts,
; 2 notes, 3 swoops, 4 changes sides; $0498, $04C8 = where it floats, $03A8, $03C0 = where that is going, $04E0 = how far it has come in its figure eight,
; $04B0 = how far its bar has filled, $04F8 = the other one's slot
define TWIN_HP 16
Bal_Init:
  LDA $0510,x
  BNE .both
  LDA #{DCA_TWIN1}              ; the first one brings the other and the lock on the hatch
  JSR .new
  BCS .both
  LDA #{T_BAL}
  JSR Fo_New
  LDA #1
  STA $0510,y
  LDA $0528,y                   ; (not to be seen before it has its place)
  ORA #4
  STA $0528,y
  TYA
  STA $04F8,x
  LDA #{DCA_LOCK}
  LDY #3
  JSR Fo_Shot
  BCS .both
  LDA #56
  STA $0330,y
  LDA #183
  STA $0378,y
  LDA #$93
  STA $0528,y
.both:
  LDA $0528,x
  AND #$FB
  STA $0528,x
  LDA #Twin_Tick
  LDY #Twin_Tick>>8
  JSR Fo_Tick
  LDA #$13                      ; can't be hurt until its bar is full
  STA $0408,x
  LDA #{TWIN_HP}
  STA $0450,x
  LDA #0
  STA $04B0,x
  STA $03F0,x
  STA $0480,x
  STA $0468,x
  STA $03D8,x
  LDY $0510,x
  LDA .phase,y
  STA $04E0,x
  LDA .x,y
  STA $0498,x
  STA $03A8,x
  LDA #24
  STA $04C8,x
  LDA #108
  STA $03C0,x
  JMP Twin_Place
.new:
  PHA
  JSR $FB6C
  PLA
  BCS .rts
  JSR $F452
  CLC
.rts:
  RTS
.phase:
  db 0,128
.x:
  db 76,180,48,208
Twin_Tick:
  LDA $95                       ; Mega Man, the bars and one of the two are always drawn (boss_pages.asm), the rest takes turns
  AND #1
  CMP $0510,x
  BEQ .mine
  JSR Twin_Alone
  BCC +
.mine:
  STX $72F8                     ; PG_SLOT
  LDA #{T_BAL}
  STA $72F9                     ; PG_TYPE
  LDA #$FF
  STA $72FA                     ; PG_STAGE: its tiles are not paged
+
  JSR Twin_Step
  JSR Twin_Alone
  BCC .rts
  LDA $95                       ; alone: every other frame counts twice
  LSR
  BCC .rts
  JMP Twin_Step
.rts:
  RTS
Twin_Alone:                     ; carry set = the other one is gone
  LDY $04F8,x
  LDA $0300,y
  CMP #{T_BAL}
  BNE .yes
  CLC
  RTS
.yes:
  SEC
  RTS
Twin_Step:
  LDA $03F0,x
  CMP #3
  BCS +
  JSR Fo_Face
+
  INC $04E0,x
  JSR Twin_Move
  LDA $03F0,x
  CMP #3                        ; swoops and changes sides at twice the speed
  BCC +
  JSR Twin_Move
+
  JSR Twin_Place
  LDA $03F0,x
  BNE .fights
  INC $0468,x                   ; comes down, the bar fills
  LDA $0468,x
  AND #3
  BNE .rts
  LDA $04B0,x
  CMP #{TWIN_HP}
  BEQ .begin
  INC $04B0,x
  LDA $0510,x
  BNE .rts
  LDA #$29
  JMP $F6BE
.rts:
  RTS
.begin:
  LDA #$D3
  STA $0408,x
  LDA #0
  JMP Twin_Next
.fights:
  CMP #2
  BCC .conducts
  BEQ .notes
  CMP #3
  BNE +
  JMP .swoops
+
  LDA $0468,x                   ; changes sides
  CMP #70
  BEQ .throw
  CMP #40
  BEQ .throw
  JMP .on
.conducts:
  LDA $0468,x
  CMP #120
  BEQ +
  JMP .on
+
  JSR Twin_Alone                ; one subagent on the stage while there are two of them, then two
  BCS +
  JSR Twin_Share
  JMP .on
+
  LDA #0
  JSR Twin_Call
  LDA #1
  JSR Twin_Call
  JMP .on
.notes:
  LDA $0468,x
  CMP #78
  BEQ .halt
  CMP #171                      ; six in a row, 16 frames apart
  BCS .no
  CMP #90
  BCC .no
  AND #15
  CMP #10
  BNE .no
  JSR Twin_Note
  BCS .no
  LDA #170
  SBC $0468,x                   ; (carry clear: 169 - that; / 16 = which one)
  CLC
  ADC #1
  LSR
  LSR
  LSR
  LSR
  STA $0498,y
  LDA $0498,x                   ; to the far side
  ASL
  LDA #1
  BCC +
  LDA #2
+
  STA $0420,y

.no:
  JMP .on
.halt:
  JSR Twin_Halt
  LDA #1
  JSR Twin_Look
  LDA #$2B
  JSR $F6BE
  JMP .on
.throw:                         ; while they change sides: one straight down
  JSR Twin_Note
  BCS .no
  LDA #2
  STA $0480,y
  JMP .on
.swoops:
  LDA $0468,x
  CMP #90
  BNE .back
  LDA $0330                     ; to where he is now
  CMP #48
  BCS +
  LDA #48
+
  CMP #208
  BCC +
  LDA #208
+
  STA $03A8,x
  LDA #158
  STA $03C0,x
  LDA #2
  JSR Twin_Look
  LDA #$2B
  JSR $F6BE
  JMP .on
.back:
  CMP #38
  BNE .on
  LDA #124
  STA $03C0,x
  JSR Twin_Side
  LDA #3
  JSR Twin_Look
.on:
  DEC $0468,x
  BEQ .next
  RTS
.next:
  LDY $03D8,x
  INY
  CPY #10
  BCC +
  LDY #0
+
  TYA
Twin_Next:                      ; A = the step
  STA $03D8,x
  CLC
  LDY $0510,x
  BEQ +
  ADC #10
+
  TAY
  LDA Twin_What,y
  STA $03F0,x
  TAY
  LDA Twin_Order,y
  STA $0480,x
  LDA Twin_High,y
  STA $03C0,x
  CPY #4
  BNE +
  LDA $0510,x                   ; the orange one passes below
  ASL
  ASL
  ASL
  ASL
  ASL
  ADC #96
  STA $03C0,x
+
  LDA Twin_Looks,y
  JSR Twin_Look
  LDY $03D8,x
  LDA Twin_Time,y
  STA $0468,x
  JSR Fo_Face
Twin_Side:                      ; where it belongs: over there in the steps 4-8
  LDA $03D8,x
  SEC
  SBC #4
  CMP #5
  LDA $0510,x
  BCS +
  EOR #1
+
  TAY
  LDA $03F0,x                   ; by the wall while it sends notes
  CMP #2
  BNE +
  INY
  INY
+
  LDA Bal_Init.x,y
  STA $03A8,x
  RTS
Twin_What:
  db 1,3,1,2,4,1,2,1,3,4
  db 2,1,3,1,4,3,1,2,1,4
Twin_Time:                      ; by step, the same for both; longer where one of them sends notes
  db 200,130,130,200,100,130,200,200,130,100
Twin_Order:
  db 0,2,0,0,0
Twin_High:
  db 0,104,128,116,0
Twin_Looks:
  db 0,1,0,3,3
Twin_Look:                      ; A = 0 points, 1 conducts, 2 swoops, 3 points and is angry
  LDY $0510,x
  BEQ +
  CLC
  ADC #4
+
  TAY
  LDA .anim,y
  CMP $0558,x
  BEQ .rts
  JMP $F446
.rts:
  RTS
.anim:
  db {DCA_TWIN0},{DCA_TWIN0_UP},{DCA_TWIN0_DIVE},{DCA_TWIN0_MAD},{DCA_TWIN1},{DCA_TWIN1_UP},{DCA_TWIN1_DIVE},{DCA_TWIN1_MAD}
Twin_Share:                     ; the one there is follows whoever conducts now
  LDY #$17
-
  LDA $0300,y
  CMP #{T_SUB}
  BNE .next
  LDA $0480,y
  CMP #2
  BEQ .next
  TXA
  STA $04F8,y
  RTS
.next:
  DEY
  CPY #7
  BNE -
  LDA #0
  JMP Orch_Call
Twin_Call:                      ; its subagent A, if that is missing
  PHA
  JSR Orch_Has
  PLA
  BCS .rts
  JMP Orch_Call
.rts:
  RTS
Twin_Note:                      ; a new note: slot Y; carry set = no room
  LDA #{DCA_NOTE}
  LDY #4
  JSR Fo_Shot
  BCS .rts
  LDA #$BA
  STA $0408,y
  LDA $0378,x
  STA $04C8,y
  LDA #0
  STA $04E0,y
  STA $04B0,y
  LDA #$2F
  JSR $F6BE
  CLC
.rts:
  RTS
; the agents' "sine", lighter: six notes fly out along a wave. State 0 flies, 1 hangs there, trembles and waits for its turn ($0468), 2 drops.
; $0498 = its number, $04B0 = how fast it drops (1/16 pixels), $04C8 = the middle of its wave, $04E0 = place on it
Note_Tick:
  JSR Note_Step
  LDY $04F8,x                   ; one twin left: half as fast again, like it
  LDA $04F8,y
  TAY
  LDA $0300,y
  CMP #{T_BAL}
  BEQ .rts
  LDA $0300,x
  CMP #{T_SHOT}
  BNE .rts
  LDA $95
  LSR
  BCS Note_Step
.rts:
  RTS
Note_Step:
  LDA $0480,x
  BEQ .flies
  CMP #1
  BNE .drops
  LDA $0468,x
  CMP #14
  BCS +
  LSR                           ; it is next
  LDA #1
  BCC .tremble
  LDA #$FF
.tremble:
  CLC
  ADC $0330,x
  STA $0330,x
+
  DEC $0468,x
  BNE .rts
  INC $0480,x
  LDA #0
  STA $04B0,x
  LDA #$2F
  JMP $F6BE
.rts:
  RTS
.drops:
  LDA $04B0,x
  CMP #72
  BCS +
  ADC #4
  STA $04B0,x
+
  LSR
  LSR
  LSR
  LSR
  CLC
  ADC $0378,x
  STA $0378,x
  CMP #186
  BCC .rts
  JMP $DC00
.flies:                         ; 2 pixels a frame to the far side; the first waits at the wall
  LDA $0420,x
  LSR
  LDA $0330,x
  BCS .right
  CMP #22
  BCC .wave
  SBC #2
  JMP .set
.right:
  CMP #234
  BCS .wave
  ADC #2
.set:
  STA $0330,x
.wave:
  LDA $04C8,x                   ; the wave lies in the middle of the room
  CMP #112
  BEQ .y
  BCC .down
  DEC $04C8,x
  JMP .y
.down:
  INC $04C8,x
.y:
  LDA $04E0,x
  CLC
  ADC #5
  STA $04E0,x
  TAY
  LDA Orch_Sine,y
  CMP #$80
  ROR
  CLC
  ADC $04C8,x
  STA $0378,x
  RTS
Twin_Halt:                      ; all six are out: they stop, each gets its turn
  LDA $04E0,x
  CLC
  ADC $95
  ADC $0330
  AND #7
  STA $00
  ASL
  ADC $00
  ASL
  STA $00                       ; one of eight orders
  STX $01
  LDY #$17
-
  LDA $0300,y
  CMP #{T_SHOT}
  BNE .next
  LDA $0510,y
  CMP #4
  BNE .next
  LDA $04F8,y
  CMP $01
  BNE .next
  LDA $0480,y
  BNE .next
  LDA #1
  STA $0480,y
  LDA $0498,y
  CLC
  ADC $00
  TAX
  LDA .turn,x
  STA $0468,y
.next:
  DEY
  CPY #7
  BNE -
  LDX $01
  RTS
.turn:                          ; frames until each of them drops
  db 60,30,90,45,105,75, 105,45,75,30,60,90, 30,75,60,105,45,90, 90,60,30,75,105,45
  db 45,105,60,90,30,75, 75,90,45,60,105,30, 60,105,30,90,75,45, 90,30,105,45,75,60

Twin_Move:                      ; a pixel nearer to where it is going
  LDA $0498,x
  CMP $03A8,x
  BEQ .y
  BCC +
  DEC $0498,x
  JMP .y
+
  INC $0498,x
.y:
  LDA $04C8,x
  CMP $03C0,x
  BEQ .rts
  BCC +
  DEC $04C8,x
  RTS
+
  INC $04C8,x
.rts:
  RTS
Twin_Place:                     ; a figure eight, 20 pixels to either side, 5 up and down
  LDY $04E0,x
  LDA Orch_Sine,y
  CMP #$80
  ROR
  CLC
  ADC $0498,x
  STA $0330,x
  LDA $04E0,x
  ASL
  TAY
  LDA Orch_Sine,y
  CMP #$80
  ROR
  CMP #$80
  ROR
  CMP #$80
  ROR
  CLC
  ADC $04C8,x
  STA $0378,x
  RTS
Hatch_Tick:                     ; the lock on the way out: gone with the second twin
  LDY #$17
-
  LDA $0300,y
  CMP #{T_BAL}
  BEQ .rts
  DEY
  CPY #7
  BNE -
  JMP Fo_Boom
.rts:
  RTS

; ---- cache blocks: solid for 94 of 256 frames, the last 20 blinking; the next one comes 30 frames before. $0510 = its turn * 64
Cache_Init:
  LDA #Cache_Tick
  LDY #Cache_Tick>>8
  JSR Fo_Tick
  LDA $0558,x
  STA $04F8,x                   ; its picture
  LDA $0330,x
  LDY #0
  CMP #192
  BCS +
  LDY #$C0
  CMP #144
  BCS +
  LDY #$80
  CMP #96
  BCS +
  LDY #$40
+
  TYA
  STA $0510,x
Cache_Tick:
  LDA $95
  SEC
  SBC $0510,x
  CMP #94
  BCS .away
  TAY
  LDA #$93                      ; solid from above and below
  STA $0528,x
  LDA $04F8,x
  CPY #74
  BCC .show
  PHA
  TYA
  AND #4
  BEQ +
  PLA
  LDA #0                        ; (animation 0 draws nothing)
  BEQ .show
+
  PLA
.show:
  STA $0558,x
  RTS
.away:
  LDA #$97                      ; hidden: nothing to stand on
  STA $0528,x
  RTS
Fo_CodeEnd:
  warnpc $BF01

incsrc ../hack/datacenter_foes_load.asm
