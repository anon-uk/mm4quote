; The data centre's enemies (stage 4; design: docs/DATACENTER_STAGE.md, map and pictures: tools/datacenter_stage.py).
; Bank $25 (Dust Man's cut stage; its weapon table at $B700 stays). Map IDs and types nothing else creates:
;   $3B/$50 Runner  $3C/$56 Crawler  $3E/$58 Scout  $3F/$59 Reviewer  $44/$5E Fork Rack  $47/$61 and $4A/$65 cache blocks
;   $32/$43 Cooler (large)  $5D/$91 Cable (flies)
;   $4D/$70 what they throw: a packet ($0510 = 0), a page (1), a surge along the floor (2)
; Per object: $0480 state, $0468 frames left, $0510 kind or helper; the rest is noted at each enemy.
incsrc ../hack/gen/datacenter_defs.asm
define DC_BANK $25
define T_RUN   $50
define T_CRAWL $56
define T_SCOUT $58
define T_REV   $59
define T_FORK  $5E
define T_CACHE2 $61
define T_CACHE1 $65
define T_SHOT  $70
define T_HEAVY $43
define T_CABLE $91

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

; ---- tables, one line each: map ID 3B 3C 3D(Trevor) 3E 3F, 44, 47, 4A
bank $38
org $817F+$32
  db $98
org $817F+$5D
  db $98
org $817F+$3B                   ; (bit 3: lives on for 48 pixels past the edge of the screen)
  db $98,$90
org $817F+$3E
  db $98,$98
org $817F+$44
  db $98
org $817F+$47
  db $93
org $817F+$4A
  db $93
org $820F+$32
  db {T_HEAVY}
org $820F+$5D
  db {T_CABLE}
org $820F+$3B
  db {T_RUN},{T_CRAWL}
org $820F+$3E
  db {T_SCOUT},{T_REV}
org $820F+$44
  db {T_FORK}
org $820F+$47
  db {T_CACHE2}
org $820F+$4A
  db {T_CACHE1}
org $829F+$32
  db $CD
org $829F+$5D
  db $C2
org $829F+$3B                   ; what it touches, | its box
  db $C0,$C0
org $829F+$3E
  db $C0,$82
org $829F+$44
  db $8D
org $829F+$47
  db $02
org $829F+$4A
  db $00
org $832F+$32
  db {DCA_HEAVY}
org $832F+$5D
  db {DCA_CABLE}
org $832F+$3B                   ; animation
  db {DCA_RUN_WALK},{DCA_CRAWL}
org $832F+$3E
  db {DCA_SCOUT},{DCA_REV}
org $832F+$44
  db {DCA_FORK}
org $832F+$47
  db {DCA_CACHE2}
org $832F+$4A
  db {DCA_CACHE1}
org $83BF+$32
  db 8
org $83BF+$5D
  db 4
org $83BF+$3B                   ; energy
  db 1,1
org $83BF+$3E
  db 2,3
org $83BF+$44
  db 6
org $83BF+$47
  db 1
org $83BF+$4A
  db 1
org $844F+$32
  db 0
org $844F+$5D
  db 0
org $844F+$3B
  db 0,0
org $844F+$3E
  db 0,0
org $844F+$44
  db 0
org $844F+$47
  db 0
org $844F+$4A
  db 0

bank $3A
org $85B3+{T_HEAVY}
  db {DC_BANK}
org $85B3+{T_CABLE}
  db {DC_BANK}
org $85B3+{T_RUN}
  db {DC_BANK}
org $85B3+{T_CRAWL}
  db {DC_BANK}
org $85B3+{T_SCOUT}
  db {DC_BANK},{DC_BANK}
org $85B3+{T_FORK}
  db {DC_BANK}
org $85B3+{T_CACHE2}
  db {DC_BANK}
org $85B3+{T_CACHE1}
  db {DC_BANK}
org $85B3+{T_SHOT}
  db {DC_BANK}
org $8683+{T_HEAVY}
  db Heavy_Init
org $8683+{T_CABLE}
  db Cable_Init
org $8683+{T_RUN}
  db Run_Init
org $8753+{T_HEAVY}
  db Heavy_Init>>8
org $8753+{T_CABLE}
  db Cable_Init>>8
org $8753+{T_RUN}
  db Run_Init>>8
org $8683+{T_CRAWL}
  db Crawl_Init
org $8753+{T_CRAWL}
  db Crawl_Init>>8
org $8683+{T_SCOUT}
  db Scout_Init,Rev_Init
org $8753+{T_SCOUT}
  db Scout_Init>>8,Rev_Init>>8
org $8683+{T_FORK}
  db Fork_Init
org $8753+{T_FORK}
  db Fork_Init>>8
org $8683+{T_CACHE2}
  db Cache_Init
org $8753+{T_CACHE2}
  db Cache_Init>>8
org $8683+{T_CACHE1}
  db Cache_Init
org $8753+{T_CACHE1}
  db Cache_Init>>8
org $8683+{T_SHOT}
  db Packet_Tick
org $8753+{T_SHOT}
  db Packet_Tick>>8
org $8413+{T_HEAVY}
  db 4
org $8413+{T_CABLE}
  db 3
org $8413+{T_RUN}               ; what a touch costs
  db 2
org $8413+{T_CRAWL}
  db 3
org $8413+{T_SCOUT}
  db 2,4
org $8413+{T_FORK}
  db 2
org $8413+{T_CACHE2}
  db 0
org $8413+{T_CACHE1}
  db 0
org $8413+{T_SHOT}
  db 2
org $84E3+{T_HEAVY}
  db 0
org $84E3+{T_CABLE}
  db 0
org $84E3+{T_RUN}               ; an ordinary explosion
  db 0
org $84E3+{T_CRAWL}
  db 0
org $84E3+{T_SCOUT}
  db 0,0
org $84E3+{T_FORK}
  db 0

bank $3F
org $DFFA+{T_HEAVY}
  db {DC_SPR_BANK}
org $DFFA+{T_CABLE}
  db {DC_SPR_BANK}
org $DFFA+{T_RUN}
  db {DC_SPR_BANK}
org $DFFA+{T_CRAWL}
  db {DC_SPR_BANK}
org $DFFA+{T_SCOUT}
  db {DC_SPR_BANK},{DC_SPR_BANK}
org $DFFA+{T_FORK}
  db {DC_SPR_BANK}
org $DFFA+{T_CACHE2}
  db {DC_SPR_BANK}
org $DFFA+{T_CACHE1}
  db {DC_SPR_BANK}
org $DFFA+{T_SHOT}
  db {DC_SPR_BANK}

bank {DC_BANK}
org $A000
; ---- shared
Dc_State:                       ; A = the new state, Y = its frames
  STA $0480,x
  TYA
  STA $0468,x
Dc_Rts:
  RTS
Dc_Face:                        ; towards Mega Man
  JSR $F4DC
  JMP $F4F6
Dc_Speed:                       ; Y = 1/256 pixels a frame, A = whole ones
  STA $03C0,x
  TYA
  STA $03A8,x
  RTS
Dc_Fall:                        ; one frame of falling, feet 8 below the middle; carry = on the floor
  LDY #$0E
Dc_FallY:
  LDA $99
  PHA
  LDA #$40
  STA $99
  JSR $F0F8
  PLA
  STA $99
  RTS
; walk on; carry = a wall or the end of the floor (feet 8 below the middle)
Dc_Walk:
  LDA $0330,x                   ; the floor 7 pixels ahead
  PHA
  LDA $0348,x
  PHA
  LDA $0420,x
  LSR
  LDA $0330,x
  BCC .left
  ADC #6                        ; (carry set)
  STA $0330,x
  BCC .look
  INC $0348,x
  BCS .look
.left:
  SBC #6                        ; (carry clear)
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
  LDY #$20
  JMP $F3ED
.edge:
  SEC
  RTS
Dc_InFront:                     ; carry set = Mega Man is on the side it looks to; A = how far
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

; ---- Runner: patrols; sees Mega Man in front of it, stares, sprints, is out of breath
Run_Init:
  JSR Dc_Face
  LDA #Run_Tick
  STA $0588,x
  LDA #Run_Tick>>8
  STA $05A0,x
Run_Patrol:                     ; around the place where it starts, $0498
  LDA $0330,x
  STA $0498,x
  LDA #0
  TAY
  JSR Dc_State
  LDY #$80
  JSR Dc_Speed
  LDA #{DCA_RUN_WALK}
  JMP Run_Anim
Run_Tick:
  JSR Dc_Fall
  BCS +
  RTS
+
  LDA $0480,x
  BEQ .patrol
  DEC $0468,x
  CMP #2
  BCC .stare
  BEQ .sprint
  LDA $0468,x                   ; 3: out of breath
  BNE .rts
  JMP Run_Patrol
.stare:
  LDA $0468,x
  BNE .rts
  LDA #2
  LDY #64
  JSR Dc_State
  LDA #1
  LDY #$9A
  JSR Dc_Speed
  LDA #{DCA_RUN_DASH}
  JMP Run_Anim
.sprint:
  LDA $0468,x
  BEQ Run_Tired
  JSR Dc_Walk
  BCS Run_Tired
.rts:
  RTS
.patrol:
  JSR Dc_InFront
  BCC .on
  CMP #80
  BCS .on
  JSR $F6D7
  CMP #17
  BCS .on
  LDA #1
  LDY #16
  JSR Dc_State
  LDA #{DCA_RUN_SEES}
  JMP Run_Anim
.on:
  JSR Dc_Walk
  BCS .turn
  JSR Run_Strayed
  BCC .rts
.turn:
  JMP $F6AB                     ; turn round
Run_Tired:
  LDA #40
Run_Rest:                       ; A = for how long
  TAY
  LDA #3
  JSR Dc_State
  LDA #{DCA_RUN_TIRED}
  JMP Run_Anim

Run_Anim:                       ; $0510 = 4: a Crawler that has come down, it has the same pictures of its own
  CLC
  ADC $0510,x
  JMP $F446

; ---- Crawler: hangs, follows Mega Man a little way ($0498/$04B0 = its place), lets go above him, then is a Runner
Crawl_Init:
  LDA #Crawl_Tick
  STA $0588,x
  LDA #Crawl_Tick>>8
  STA $05A0,x
  LDA $0330,x
  STA $0498,x
  LDY #$66
  LDA #0
  JMP Dc_Speed
; carry set = 40 (Dc_Strayed: A) pixels or more from $0498 and going on away from it
Run_Strayed:
  LDA #40
Dc_Strayed:
  STA $0F
  LDA $0330,x
  SEC
  SBC $0498,x
  LDY $0420,x
  DEY
  BEQ Dc_Far
  EOR #$FF
  CLC
  ADC #1
Dc_Far:
  BMI .no                       ; on the way back
  CMP $0F
  RTS
.no:
  CLC
  RTS
Crawl_Tick:
  LDA $0480,x
  BEQ .wait
  CMP #1
  BEQ .legs
  LDA $03F0,x                   ; falls, 4 pixels a frame at most
  BPL +
  CMP #$FC
  BCS +
  LDA #$FC
  STA $03F0,x
  LDA #0
  STA $03D8,x
+
  JSR Dc_Fall
  BCC .rts
  LDA #{T_RUN}
  STA $0300,x
  LDA #4
  STA $0510,x
  LDA #Run_Tick
  STA $0588,x
  LDA #Run_Tick>>8
  STA $05A0,x
  JSR Dc_Face
  LDA #20
  JMP Run_Rest
.legs:
  DEC $0468,x
  BNE .rts
  LDA #2
  STA $0480,x
  JSR $F324
  LDA #{DCA_CRAWL_FALL}
  JMP $F446
.wait:
  LDA $0378
  CMP $0378,x
  BCC .rts                      ; he is above it
  JSR $F6E6
  CMP #12
  BCS .follow
  LDA #1
  LDY #14
  JSR Dc_State
  LDA #{DCA_CRAWL_LEGS}
  JMP $F446
.follow:
  CMP #96
  BCS .rts
  JSR $F4DC
  LDA $0330,x                   ; not further than 24 pixels from its place
  SEC
  SBC $0498,x
  LDY $0420,x
  DEY
  BEQ +
  EOR #$FF
  CLC
  ADC #1
+
  BMI .go                       ; on the way back
  CMP #24
  BCS .rts
.go:
  LDY #$20
  JMP $F3ED
.rts:
  RTS

; ---- Scout: hovers beside and above Mega Man, drops a packet, goes up and away. Speeds $0498/$04B0 (x), $04C8/$04E0 (y)
; signed, 1/256 pixels; $04F8 = energy a frame ago; $0510 = frames near its place
Scout_Init:
  LDA #Scout_Tick
  STA $0588,x
  LDA #Scout_Tick>>8
  STA $05A0,x
  LDA $0450,x
  STA $04F8,x
  RTS
Scout_Tick:
  LDA $0450,x
  CMP $04F8,x
  STA $04F8,x
  BCS .unhurt
  LDY #3                        ; hit: swings back
  TYA
  LDY #40
  JSR Dc_State
  LDA #0
  STA $0510,x
  STA $0498,x
  JSR $F6E6
  LDA #1
  BCC +
  LDA #$FE
+
  STA $04B0,x
  LDA #{DCA_SCOUT}
  JSR $F446
.unhurt:
  LDA $0480,x
  BEQ .hover
  DEC $0468,x
  CMP #2
  BCC .light
  BEQ .leave
  LDA $0468,x                   ; 3: back from a hit
  BNE .move
  STA $0480,x
.move:
  JMP Scout_Move
.leave:
  LDA $0468,x
  BNE +
  STA $0480,x
+
  LDA #24
  STA $01                       ; up, away from him
  JSR Scout_Side
  JMP Scout_Steer
.light:
  LDA $0468,x
  BEQ +
  JMP Scout_Brake
+
  LDA #2
  LDY #60
  JSR Dc_State
  LDA #{DCA_SCOUT}
  JSR $F446
  JMP Scout_Drop
.hover:
  LDA $95                       ; a wave of 6 pixels
  AND #$20
  BEQ +
  LDA #6
+
  STA $01
  LDA $0378
  SEC
  SBC #62
  BCS +
  LDA #24
+
  ADC $01
  STA $01
  JSR Scout_Side
  LDA $0330,x                   ; near its place?
  SEC
  SBC $00
  JSR Dc_Abs
  CMP #14
  BCS .far
  LDA $0378,x
  SEC
  SBC $01
  JSR Dc_Abs
  CMP #14
  BCS .far
  INC $0510,x
  LDA $0510,x
  CMP #20
  BCC Scout_Steer
  LDA #0
  STA $0510,x
  LDA #1
  LDY #18
  JSR Dc_State
  LDA #{DCA_SCOUT_LIT}
  JSR $F446
.far:
Scout_Steer:                    ; to $00, $01
  LDA $0330,x
  CMP $00
  LDY #0
  JSR Scout_Push
  LDA $0378,x
  CMP $01
  LDY #1
  JSR Scout_Push
Scout_Move:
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
  CMP #16
  BCC +
  STA $0378,x
+
  JMP Dc_Face
Scout_Brake:                    ; stands still in the air while the light is on
  LDA #0
  STA $0498,x
  STA $04B0,x
  STA $04C8,x
  STA $04E0,x
  JMP Dc_Face
Scout_Side:                     ; $00 = 24 pixels beside him, on the side it is on
  JSR $F6E6
  LDA #24
  BCC +
  LDA #$E8
+
  CLC
  ADC $0330
  STA $00
  RTS
Dc_Abs:
  BPL +
  EOR #$FF
  CLC
  ADC #1
+
  RTS
; carry set = past the place: speed - 8, else + 8, at most $E6 (0.9) either way. Y = 0 x, 1 y
Scout_Push:
  TXA
  PHA
  PHP
  CPY #0
  BEQ +
  TXA
  CLC
  ADC #$30                      ; the y speeds are $30 further on
  TAX
+
  PLP
  BCS .back
  LDA $0498,x
  ADC #8
  STA $0498,x
  LDA $04B0,x
  ADC #0
  STA $04B0,x
  BMI .done
  BNE .most
  LDA $0498,x
  CMP #$E6
  BCC .done
.most:
  LDA #0
  STA $04B0,x
  LDA #$E6
  STA $0498,x
.done:
  PLA
  TAX
  RTS
.back:
  LDA $0498,x
  SBC #8
  STA $0498,x
  LDA $04B0,x
  SBC #0
  STA $04B0,x
  BPL .done
  CMP #$FF
  BNE .least
  LDA $0498,x
  CMP #$1A
  BCS .done
.least:
  LDA #$FF
  STA $04B0,x
  LDA #$1A
  STA $0498,x
  BNE .done
Scout_Drop:
  LDA #{DCA_PACKET}
  JSR Dc_Shot
  BCS .none
  LDA $0378,x
  CLC
  ADC #10
  STA $0378,y
  LDA #$FF                      ; down 1.0, to him 0.75
  STA $03F0,y
  LDA #$C0
  STA $03A8,y
.none:
  RTS
; a thing thrown: A = its picture; carry set = no room. It flies towards Mega Man; Y = its slot
Dc_Shot:
  STA $0F
  JSR $FB6C
  BCC +
  RTS
+
  LDA $0F
  JSR $F452
  LDA #{T_SHOT}
Dc_New:                         ; A = the type of the new object Y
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
  LDA #1
  STA $0450,y
  LDA #$FF
  STA $0438,y
  LDA #$BA                      ; touches; a small box
  STA $0408,y
  JSR $F6E6
  LDA #1
  BCS +
  LDA #2
+
  STA $0420,y
  CLC
  RTS
Packet_Tick:                    ; and pages: thrown, gravity 0.15 or 0.25, gone at the floor
  LDA $0510,x
  CMP #2
  BNE .thrown
  DEC $0468,x                   ; a surge: runs along the floor to a wall or an edge
  BEQ .gone
  JSR Dc_Walk
  BCC .run
.gone:
  JMP $DC00
.run:
  RTS
.thrown:
  LDA $99
  PHA
  LDA $0510,x
  BNE .page
  LDA #$26
  BNE +
.page:
  LDA #$40
+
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
  BPL .rts                      ; (a page may rise through a ceiling)
  JMP $DC00
.rts:
  RTS

; ---- Reviewer: a page as a shield. $0510 = frames Mega Man has been behind it
Rev_Init:
  JSR Dc_Face
  LDA #Rev_Tick
  STA $0588,x
  LDA #Rev_Tick>>8
  STA $05A0,x
Rev_Guard:
  LDA #0
  LDY #90
  JSR Dc_State
  LDA #0                        ; (Dc_State leaves the time in A)
  LDY #$80
  JSR Dc_Speed
  LDA #{DCA_REV}
  JMP $F446
Rev_Tick:
  LDY #0
  JSR Dc_FallY
  LDA $0480,x
  BEQ .guard
  CMP #2
  BCC .down
  BEQ .open
  DEC $0468,x                   ; 3: pushes a block forward
  BEQ .again
  JSR Rev_Shield
  JSR Dc_Walk12
  BCC .rts
.again:
  JMP Rev_Guard
.open:
  DEC $0468,x
  BEQ .again
  RTS
.down:
  DEC $0468,x
  BNE .rts
  LDA #2
  LDY #30
  JSR Dc_State
  JMP Rev_Throw
.guard:
  JSR Rev_Shield
  JSR Dc_InFront
  BCS .front
  INC $0510,x
  LDA $0510,x
  CMP #24
  BCC .wait
  JSR Dc_Face
.front:
  LDA #0
  STA $0510,x
.wait:
  DEC $0468,x
  BNE .rts
  JSR $F6E6
  CMP #113
  BCS .push
  LDA #1
  LDY #20
  JSR Dc_State
  LDA #$C2                      ; open
  STA $0408,x
  LDA #{DCA_REV_OPEN}
  JMP $F446
.push:
  LDA #3
  LDY #32
  JMP Dc_State
.rts:
  RTS
Rev_Shield:                     ; shots from behind and from above hurt it
  LDY #$C2
  JSR Dc_InFront
  BCC +
  LDA $0378
  CLC
  ADC #32
  CMP $0378,x
  BCC +
  LDY #$82
+
  TYA
  STA $0408,x
  RTS
Dc_Walk12:                      ; Dc_Walk for one whose feet are 12 below its middle
  LDA $0378,x
  PHA
  CLC
  ADC #4
  STA $0378,x
  JSR Dc_Walk
  PLA
  STA $0378,x
  RTS
Rev_Throw:                      ; 48 pixels high, 39 frames, to Mega Man's place now
  LDA #{DCA_PAGE}
  JSR Dc_Shot
  BCS .none
  LDA #1
  STA $0510,y
  LDA #4
  STA $03F0,y
  LDA #$E6
  STA $03D8,y
  JSR $F6E6                     ; speed = distance * 6.5 / 256
  CMP #160
  BCC +
  LDA #160
+
  STA $00
  LDA #0
  STA $01
  LDA $00
  LSR
  STA $02
  ASL $00
  ROL $01                       ; * 2
  LDA $00
  STA $03
  LDA $01
  STA $04
  ASL $00
  ROL $01                       ; * 4
  LDA $00
  CLC
  ADC $03
  STA $00
  LDA $01
  ADC $04
  STA $01                       ; * 6
  LDA $00
  CLC
  ADC $02
  STA $03A8,y
  LDA $01
  ADC #0
  STA $03C0,y
.none:
  RTS

; ---- Fork Rack: its lights run, its door opens (only then it can be hurt), a Runner comes out; one of its own at a time (8 sprites on a line)
Fork_Init:
  LDA #Fork_Tick
  STA $0588,x
  LDA #Fork_Tick>>8
  STA $05A0,x
Fork_Close:
  LDA #0
  LDY #60
  JSR Dc_State
  LDA #$8D
  STA $0408,x
  LDA #{DCA_FORK}
  JMP $F446
Fork_Tick:
  DEC $0468,x
  BNE .rts
  LDA $0480,x
  BEQ .lights
  CMP #1
  BNE Fork_Close
  LDA #2                        ; opens
  LDY #40
  JSR Dc_State
  LDA #$CD
  STA $0408,x
  LDA #{DCA_FORK_OPEN}
  JSR $F446
  JMP Fork_Child
.lights:
  JSR Fork_Count
  LDY #40
  LDA $00
  CMP #1
  BCS .later
  LDA #1
  JSR Dc_State
  LDA #{DCA_FORK_LIT}
  JMP $F446
.later:
  TYA
  STA $0468,x
.rts:
  RTS
Fork_Count:                     ; $00 = its Runners
  LDA #0
  STA $00
  TXA
  ORA #$80
  STA $01
  LDY #$17
-
  LDA $0300,y
  CMP #{T_RUN}
  BNE +
  LDA $04F8,y
  CMP $01
  BNE +
  INC $00
+
  DEY
  CPY #7
  BNE -
  RTS
Fork_Child:
  JSR $FB6C
  BCS .none
  LDA #{DCA_RUN_WALK}
  JSR $F452
  LDA #{T_RUN}
  JSR Dc_New
  LDA #$C0
  STA $0408,y
  LDA $0378,x
  CLC
  ADC #8
  STA $0378,y
  TXA
  ORA #$80
  STA $04F8,y
  LDA $0528,y
  ORA #8
  STA $0528,y
.none:
  RTS

; ---- cache blocks: solid for 94 of 256 frames, the last 20 blinking; the next one comes 30 frames before. $0510 = its turn * 64
Cache_Init:
  LDA #Cache_Tick
  STA $0588,x
  LDA #Cache_Tick>>8
  STA $05A0,x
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
; ---- Cooler: walks slowly around its place $0498, lifts its fists and brings them down: a surge runs out on either side
Heavy_Init:
  LDA #Heavy_Tick
  STA $0588,x
  LDA #Heavy_Tick>>8
  STA $05A0,x
  LDA $0330,x
  STA $0498,x
  JSR Dc_Face
Heavy_Walk:
  LDA #0
  LDY #90
  JSR Dc_State
  LDA #0
  LDY #$50
  JSR Dc_Speed
  LDA #{DCA_HEAVY}
  JMP $F446
Heavy_Tick:
  DEC $0468,x
  LDA $0480,x
  BEQ .walk
  CMP #1
  BEQ .up
  LDA $0468,x                   ; 2: its fists are down
  BEQ Heavy_Walk
  RTS
.up:
  LDA $0468,x
  BNE .rts
  LDA #2
  LDY #36
  JSR Dc_State
  LDA #{DCA_HEAVY_SLAM}
  JSR $F446
  LDA #$2B
  JSR $F6BE
  LDA #0
  JSR Heavy_Surge
  LDA #3
  JMP Heavy_Surge
.walk:
  LDA $0468,x
  BNE .on
  JSR $F6E6
  CMP #112
  LDA #30
  BCS .wait                     ; too far away
  JSR Dc_Face
  LDA #1
  LDY #32
  JSR Dc_State
  LDA #{DCA_HEAVY_UP}
  JMP $F446
.wait:
  STA $0468,x
.on:
  LDA $0378,x                   ; Dc_Walk is for feet 8 below the middle, these are 16
  PHA
  CLC
  ADC #8
  STA $0378,x
  JSR Dc_Walk
  PLA
  STA $0378,x
  BCS .turn
  LDA #24
  JSR Dc_Strayed
  BCC .rts
.turn:
  JMP $F6AB
.rts:
  RTS
Heavy_Surge:                    ; A = 0 towards Mega Man, 3 the other way
  PHA
  LDA #{DCA_SURGE}
  JSR Dc_Shot
  PLA
  BCS .none
  EOR $0420,y
  STA $0420,y
  LDA $0378,x
  CLC
  ADC #8
  STA $0378,y
  LDA #2
  STA $0510,y
  LDA #56
  STA $0468,y
  LDA #1
  STA $03C0,y
  LDA #$80
  STA $03A8,y
.none:
  RTS

; ---- Cable: flies in waves around the height $0498, turns 72 pixels past Mega Man, three times, each time nearer to his height
Cable_Init:
  LDA #Cable_Tick
  STA $0588,x
  LDA #Cable_Tick>>8
  STA $05A0,x
  LDA $0378,x
  STA $0498,x
  STA $04F8,x                   ; the height it is on its way to
  JSR Dc_Face
  LDA #3
  LDY #0
  JSR Dc_State
  LDA #1
  LDY #$20
  JMP Dc_Speed
Cable_Tick:
  INC $0468,x
  LDA $0498,x
  CMP $04F8,x
  BEQ .there
  BCS .higher
  INC $0498,x
  BCC .there
.higher:
  DEC $0498,x
.there:
  LDA $0468,x
  LSR
  LSR
  AND #$1F
  TAY
  LDA Cable_Wave,y
  CLC
  ADC $0498,x
  STA $0378,x
  JSR $F413
  JSR Dc_InFront
  BCS .rts
  CMP #72
  BCC .rts
  LDA $0480,x
  BEQ .rts                      ; flies off
  DEC $0480,x
  LDA $0378                     ; 24 pixels nearer to his height
  CMP $0498,x
  LDA $0498,x
  BCC .up
  ADC #23                       ; (carry set)
  BNE .set
.up:
  SBC #23                       ; (carry clear)
  CMP #40
  BCS .set
  LDA #40
.set:
  STA $04F8,x
  JSR $F6AB
  JMP $F4F6
.rts:
  RTS
Cable_Wave:
  db 0,2,4,6,8,10,11,12,12,12,11,10,8,6,4,2,0,$FE,$FC,$FA,$F8,$F6,$F5,$F4,$F4,$F4,$F5,$F6,$F8,$FA,$FC,$FE
Dc_CodeEnd:
  warnpc $A7B1                  ; hack/agents.asm goes on from here
