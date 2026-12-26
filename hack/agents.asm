; The three AI agents, the data centre's boss (stage 4). Design: docs/DATACENTER_STAGE.md. Pictures: tools/agents_art.py.
; One agent at a time comes out of the command prompt, hops, makes a small attack, jumps back in, and a command is typed.
; Each agent has its own energy, 31 like the other bosses (user, 2026-12-24), and its own bar. At half of it: fast mode, two or three commands in a row.
; One object, type $8B: 93 HP, 31 for each agent; while a command runs it waits, hidden, in the prompt.
; What it makes: type $9A ($0510 = kind, below); Clawd's subagents are type $56 (the Crawler's) with their own code.
define T_AG $8B
define T_SUB $9A
define AG_ON $7D00              ; $A5 while the fight is on
define AG_ORD $7D01             ; the agents' order (3): 0 Clawd, 1 Codex, 2 the star
define AG_POS $7D04             ; which of them it is now (0-2)
define AG_WHO $7D05
define AG_BASE $7D06            ; its part of the energy ends here: 62, 31, 0
define AG_HOPS $7D07            ; hops left in this round
define AG_AT $7D08              ; the small attack comes when so many are left
define AG_LAST $7D09            ; the last hop's height, and how often in a row
define AG_SAME $7D0A
define AG_ALT $7D0B             ; its command of last time, 0-3 (3)
define AG_CMD $7D0E             ; 0-11: four for each agent
define AG_TXT $7D0F             ; the text on the way: number, place, frames to the next letter
define AG_TPOS $7D10
define AG_TWAIT $7D11
define AG_RND $7D12
define AG_DX $7D13              ; how far to hop, and whether to the left
define AG_DS $7D14
define AG_WAVE $7D15
define AG_N $7D16
define AG_MASK $7D17            ; the burning stretches (bits 1-6); the first lit conduit
define AG_ANG $7D18
define AG_ANGL $7D19
define AG_RAD $7D1A
define AG_RADL $7D1B
define AG_OUT $7D1C             ; its part of the energy is empty: on the way out
define AG_X $7D1D
define AG_FILL $7D1E            ; how far its bar has filled
define AG_FAST $7D1F            ; fast mode: 1 on, 2 and announced
define AG_CHAIN $7D20           ; commands still to come
define AG_SIDE $7D21
incsrc ../hack/gen/agents_sfx_defs.asm
define AG_TINT $7D23            ; the room takes the agent's colours: frames left (Dc_Tint)
define AG_END $7D22             ; the last words: how far
define AG_FLOOR 180             ; feet 12 below
define AG_TOP 36                ; the prompt

; ---- the boss's entrance ($35:A80D): no walk in, no filling bar. The agents do that themselves
bank $35
org $A738
Ag_Enter:
  LDA $22
  CMP #4
  BEQ +
  LDA #0
  STA $0570,x
  RTS
+
  LDA #{T_AG}
  STA $0300,x
  LDA #0
  STA $05A0,x
  STA $0570,x
  PLA
  PLA
  RTS
  warnpc $A760
org $A814
  JSR Ag_Enter
  NOP
  NOP

bank $3A
org $85B3+{T_AG}
  db {DC_BANK}
org $85B3+{T_SUB}
  db {DC_BANK}
org $8683+{T_AG}
  db Ag_Init
org $8753+{T_AG}
  db Ag_Init>>8
org $8683+{T_SUB}
  db Sub_Tick
org $8753+{T_SUB}
  db Sub_Tick>>8
org $8413+{T_AG}
  db 4
org $8413+{T_SUB}
  db 3
org $84E3+{T_AG}
  db $77
org $84E3+{T_SUB}
  db 0
bank $3F
org $DFFA+{T_AG}
  db {DC_SPR_BANK}
org $DFFA+{T_SUB}
  db {DC_SPR_BANK}

; ---- MM4's energy bar for the boss: not for $BE (the agents set $0132 = $8E and draw their own, bank $50)
bank $50
org $9C93
Dc_Bar:
  LDA {AG_ON}
  CMP #$A5
  BNE .out
  LDY {PG_SLOT}
  LDA $0300,y
  CMP #$77                      ; they are beaten: the last words in the window (the explosion takes every object)
  BNE +
  LDA $F6
  PHA
  LDA #{DC_BANK}
  STA $F6
  JSR $FF37
  JSR Ag_Quota
  PLA
  STA $F6
  JSR $FF37
  JMP Dc_Anim
+
  CMP #{T_AG}
  BNE .out
  LDX $97
  BEQ .out
  JMP Dc_BarDraw
.out:
  JMP Twin_Bars
  warnpc $9D01
org M3_End                      ; (free; $9967 until 2026-12-26: that was the end mark of Doc Robot's last script)
Twin_Bars:                      ; the bars of stage 4's mini-boss (hack/datacenter.asm, type $43)
  LDA $22
  CMP #4
  BNE .out
  LDA $0130                     ; no menu, no loading
  BPL .out
  LDY $72F8                     ; PG_SLOT: one of the two sets it in every frame
  LDA $0300,y
  CMP #$43
  BNE .out
  JSR $6D00+Twin_Bar-Fast_Src   ; draw_fast.asm
  LDA $03F0,y                   ; one sends its notes: the background stands still, the time goes to them
  CMP #2
  PHP
  LDA $04F8,y                   ; the other one
  TAY
  LDA $0300,y
  CMP #$43
  BNE .alone
  JSR $6D00+Twin_Bar-Fast_Src   ; draw_fast.asm
  LDA $03F0,y
  CMP #2
  BNE .alone
  PLP
.still:
  LDA #90                       ; and until the last ones are down
  STA $60B0                     ; (Dc_Anim's wait)
.full:
  RTS
.alone:
  PLP
  BEQ .still
.out:
  JMP Dc_Anim
  warnpc $9A01
org $9F80
Dc_BarDraw:                     ; the energy of the agent on stage, in its colour, beside Mega Man's
  LDA {AG_WHO}
  ASL
  ASL
  ADC {AG_WHO}
  ADC #$A0
  STA $01                       ; its colour's five tiles
  LDA $BF
  SEC
  SBC {AG_BASE}
  BCS +
  LDA #0
+
  CMP {AG_FILL}
  BCC +
  LDA {AG_FILL}
+
  TAY                           ; 31 -> 28 units (as Core_Scale31), four a tile
  CPY #21
  BCC +
  SBC #1
+
  CPY #11
  BCC +
  SBC #1
+
  CPY #2
  BCC +
  SBC #1
+
  STA $00
  LDA #$48
  STA $02
.tile:
  LDY #4
  LDA $00
  SEC
  SBC #4
  BCS +
  LDY $00
  LDA #0
+
  STA $00
  TYA
  CLC
  ADC $01
  STA $0201,x
  LDA $02
  STA $0200,x
  SEC
  SBC #8
  STA $02
  LDA #2
  STA $0202,x
  LDA #$28
  STA $0203,x
  INX
  INX
  INX
  INX
  BEQ .full
  LDA $02
  CMP #$10
  BNE .tile
.full:
  STX $97
  JMP Dc_Anim
  warnpc $A001

bank {DC_BANK}
org $A7B0                       ; (after Dc_CodeEnd, hack/datacenter.asm)
incsrc ../hack/gen/agents_data.asm
  warnpc $AA01
org $AA00
; ---- small things
Ag_To:                          ; A = the new state, Y = its frames
  STA $0480,x
  TYA
  STA $0468,x
  LDA #0
  STA $0510,x
  RTS
Ag_Rnd:
  LDA {AG_RND}
  ASL
  ASL
  SEC
  ADC {AG_RND}
  ADC $95
  STA {AG_RND}
  RTS
Ag_RndN:                        ; 0 to A-1
  PHA
  JSR Ag_Rnd
  TAY
  PLA
Ag_Mul:                         ; A * Y -> $03 (also in A), $02
  STY $04
  STA $02
  LDA #0
  LDY #8
  LSR $02
-
  BCC +
  CLC
  ADC $04
+
  ROR
  ROR $02
  DEY
  BNE -
  STA $03
  RTS
Ag_Pose:                        ; Y = 0 stand, 3 crouch, 6 in the air, 9 angry, 12 acts
  TYA
  CLC
  ADC {AG_WHO}
  TAY
  LDA Ag_Poses,y
  CMP $0558,x
  BEQ +
  JSR $F446
+
  RTS
Ag_Poses:
  db {DCA_CLAWD_STAND},{DCA_CODEX_STAND},{DCA_STAR_SPIN}
  db {DCA_CLAWD_LOW},{DCA_CODEX_LOW},{DCA_STAR_SPIN}
  db {DCA_CLAWD_JUMP},{DCA_CODEX_JUMP},{DCA_STAR_FAST}
  db {DCA_CLAWD_MAD},{DCA_CODEX_MAD},{DCA_STAR_FAST}
  db {DCA_CLAWD_RUN},{DCA_CODEX_THROW},{DCA_STAR_FAST}
Ag_Mood:                        ; the star: A = 2 calm, 3 red, 4 yellow
  LDY {AG_WHO}
  CPY #2
  BNE Ag_Rts
Ag_Colour:                      ; A = whose three colours for sprite palette 3
  STA $00
  ASL
  ADC $00
  TAY
  LDA Ag_Colours,y
  STA $061D
  STA $063D
  LDA Ag_Colours+1,y
  STA $061E
  STA $063E
  LDA Ag_Colours+2,y
  STA $061F
  STA $063F
  LDA #$FF
  STA $18
Ag_Rts:
  RTS
Ag_Face:                        ; to Mega Man
  JSR $F4DC
  JMP $F4F6
Ag_Tired:                       ; carry clear = fast mode, half of its energy or less
  LDA $0450,x
  SEC
  SBC {AG_BASE}
  CMP #16
  RTS
Ag_Hide:
  LDA $0528,x
  ORA #$04
  STA $0528,x
  LDA #0
  STA $0408,x
  RTS
Ag_Move:                        ; its own signed speeds: $04B0/$0498 across, $04F8/$04E0 down, gravity 0.25
  CLC
  LDA $04E0,x
  ADC #$40
  STA $04E0,x
  BCC Ag_Fly
  INC $04F8,x
Ag_Fly:                         ; (without gravity)
  CLC
  LDA $04C8,x
  ADC $0498,x
  STA $04C8,x
  LDA $0330,x
  ADC $04B0,x
  STA $0330,x
  CLC
  LDA $0360,x
  ADC $04E0,x
  STA $0360,x
  LDA $0378,x
  ADC $04F8,x
  STA $0378,x
  RTS
Ag_VxSign:                      ; $03/$02 -> its speed across, to the left if {AG_DS}
  LDA {AG_DS}
  BEQ +
  SEC
  LDA #0
  SBC $02
  STA $02
  LDA #0
  SBC $03
  STA $03
+
  LDA $02
  STA $0498,x
  LDA $03
  STA $04B0,x
  RTS
Ag_Toward:                      ; $00 = where to -> {AG_DX}, {AG_DS}
  LDY #0
  LDA $00
  SEC
  SBC $0330,x
  BCS +
  EOR #$FF
  ADC #1
  INY
+
  STA {AG_DX}
  STY {AG_DS}
  RTS

; ---- the prompt's text: Ag_Say (A = which), then Ag_Type every frame; carry set = all of it is there
Ag_Say:
  STA {AG_TXT}
  LDA #0
  STA {AG_TPOS}
  STA {AG_TWAIT}
  RTS
Ag_Type:
  LDA {AG_TWAIT}
  BEQ +
  DEC {AG_TWAIT}
.wait:
  CLC
  RTS
+
  LDA $19
  ORA $1A
  BNE .wait
  LDY {AG_TXT}
  LDA Ag_TextLo,y
  STA $00
  LDA Ag_TextHi,y
  STA $01
  LDY {AG_TPOS}
  BNE .letter
  LDA ($00),y
  BEQ .begin
  LDY #33                       ; two empty lines
  LDA #0
-
  STA $0780,y
  DEY
  BPL -
  LDA #$20
  STA $0780
  STA $0791
  LDA #$69
  STA $0781
  LDA #$89
  STA $0792
  LDA #13
  STA $0782
  STA $0793
  LDA #$FF
  STA $07A2
  STA $19
.begin:
  LDA #2
  STA {AG_TPOS}
  BNE .next
.letter:
  LDA ($00),y
  CMP #$FF
  BEQ .done
  STA $0783
  STA $02
  TYA
  LDY #1
  CLC                           ; the place of letter 2 is the text's
  ADC ($00),y
  SEC
  SBC #2
  STA $0781
  LDA #$20
  STA $0780
  LDA #0
  STA $0782
  LDA #$FF
  STA $0784
  STA $19
  INC {AG_TPOS}
  LDA $02
  BEQ .wait
  LDA #{SFX_KEY}
  JSR $F6BE
.next:
  LDY #4
  LDA {AG_FAST}
  BEQ +
  LDY #1
+
  STY {AG_TWAIT}
  CLC
  RTS
.done:
  SEC
  RTS

; ---- the fight
Ag_Init:
  LDA #$94
  STA $0528,x
  LDA #$8E                      ; MM4 counts it as a boss bar but draws $BE: not this one (Core_Bar)
  STA $0132
  LDY #$3F
  LDA #0
  STA $0408,x
  STA $0390,x
-
  STA {AG_ON},y
  DEY
  BPL -
  LDA $95
  ADC $0330
  ADC $E4
  STA {AG_RND}
  LDA #6                        ; one of the six orders
  JSR Ag_RndN
  STA $00
  ASL
  ADC $00
  TAY
  LDA .orders,y
  STA {AG_ORD}
  LDA .orders+1,y
  STA {AG_ORD}+1
  LDA .orders+2,y
  STA {AG_ORD}+2
  LDY #2
-
  STY $0F
  JSR Ag_Rnd
  LDY $0F
  AND #3
  STA {AG_ALT},y
  DEY
  BPL -
  LDA #93
  STA $0450,x
  STA $BF
  JSR Ag_LoadSfx
  LDA #{PAGES_AGENTS}
  JSR $7106                     ; Page_Load
  JSR Ag_Next
  LDA #$A5
  STA {AG_ON}
  LDA #Ag_Tick
  STA $0588,x
  LDA #Ag_Tick>>8
  STA $05A0,x
  LDA #0
  LDY #30
  JSR Ag_To
  LDA #0
  JMP Ag_Say
.orders:
  db 0,1,2, 0,2,1, 1,0,2, 1,2,0, 2,0,1, 2,1,0
Ag_Next:                        ; the agent whose turn it is
  LDY {AG_POS}
  LDA .base,y
  STA {AG_BASE}
  LDA {AG_ORD},y
  STA {AG_WHO}
  JSR Ag_Colour
  LDA #0
  STA {AG_OUT}
  STA {AG_FAST}
  STA {AG_FILL}
  LDY #0
  JMP Ag_Pose
.base:
  db 62,31,0

Ag_Tick:
  LDA $0480,x                   ; states 2-8: it can be hit. Not below its own part of the energy
  CMP #2
  BCC .go
  CMP #9
  BCS .go
  LDA {AG_OUT}
  BNE .go
  LDA {AG_FAST}
  BNE .glow
  JSR Ag_Tired
  BCS .live
  INC {AG_FAST}                 ; half of its energy: fast mode, and at once back to the prompt
  LDA #0
  STA {AG_HOPS}
  LDA #{SFX_FAST}
  JSR $F6BE
.glow:
  LDA $95
  AND #7
  BNE .live
  LDY $063F
  LDA $95
  AND #8
  BEQ +
  LDY #$30
+
  STY $061F
  LDA #$FF
  STA $18
.live:
  LDY {AG_POS}
  CPY #2
  BEQ .go
  LDA {AG_BASE}
  CMP $0450,x
  BCC .go
  STA $0450,x
  STA $BF
  LDA #1
  STA {AG_OUT}
  JSR Ag_Clear
  LDA #0
  STA $0408,x
  LDA {AG_WHO}
  CLC
  ADC #{SFX_CLAWD_OUT}
  JSR $F6BE
  LDY #3
  JSR Ag_Pose
  LDA #12
  LDY #40
  JSR Ag_To
.go:
  LDY $0480,x
  LDA .lo,y
  STA $00
  LDA .hi,y
  STA $01
  JMP ($0000)
.lo:
  db Ag_Open,Ag_Name,Ag_Drop,Ag_Rest,Ag_Crouch,Ag_Air,Ag_Small,Ag_In,Ag_Leap,Ag_Cmd,Ag_Attack,Ag_Back,Ag_Fall,Ag_Exit,Ag_Fast
.hi:
  db Ag_Open>>8,Ag_Name>>8,Ag_Drop>>8,Ag_Rest>>8,Ag_Crouch>>8,Ag_Air>>8,Ag_Small>>8,Ag_In>>8,Ag_Leap>>8,Ag_Cmd>>8,Ag_Attack>>8,Ag_Back>>8,Ag_Fall>>8,Ag_Exit>>8,Ag_Fast>>8

Ag_Open:                        ; 0: "wake agents"
  JSR Ag_Type
  BCC .rts
  DEC $0468,x
  BEQ Ag_ToName
.rts:
  RTS
Ag_ToName:
  JSR Ag_Next
  LDA #28
  STA {AG_TINT}
  LDA {AG_WHO}
  CLC
  ADC #1
  JSR Ag_Say
  LDA #1
  LDY #26
  JMP Ag_To
Ag_Name:                        ; 1: its name, then its energy fills
  JSR Ag_Type
  BCC .rts
  LDA {AG_FILL}
  CMP #31
  BEQ .full
  LDA $95
  AND #1
  BNE .rts
  INC {AG_FILL}
  LDA #$29
  JMP $F6BE
.full:
  LDA $30                       ; the first time Mega Man may move now
  CMP #9
  BNE +
  LDA #0
  STA $30
+
  DEC $0468,x
  BEQ Ag_Arrive
.rts:
  RTS

Ag_Arrive:                      ; out of the prompt, to the side Mega Man is not on
  LDA #128
  STA $0330,x
  LDA #{AG_TOP}
  STA $0378,x
  LDA #0
  STA $04C8,x
  STA $04E0,x
  STA $04F8,x
  STA $0360,x
  LDY #0
  LDA $0330
  BPL +                         ; he is on the left: to the right
  INY
+
  STY {AG_DS}
  LDA #$A6
  STA $02
  LDA #1
  STA $03
  JSR Ag_VxSign
  LDA #2
  JSR Ag_RndN
  CLC
  ADC #3
  STA {AG_HOPS}
  LDA #2
  JSR Ag_RndN
  LDY {AG_FAST}
  BEQ +
  DEC {AG_HOPS}                 ; fast mode: a hop less, and never without its small attack
  LDA #0
+
  CLC
  ADC #1
  STA $00
  LDA {AG_HOPS}
  SEC
  SBC $00
  STA {AG_AT}
  LDA $0528,x
  AND #$FB
  STA $0528,x
  JSR Ag_Face
  LDY #6
  JSR Ag_Pose
  LDA #4
  JSR Ag_Mood
  LDA #{SFX_LEAVE}
  JSR $F6BE
  LDA #2
  LDY #0
  JMP Ag_To
Ag_Drop:                        ; 2
  JSR Ag_Move
  LDA $0378,x
  CMP #64                       ; it hurts once it is clear of the window
  BCC +
  LDY #$DB
  JSR Ag_Box
+
  LDA $0378,x
  CMP #{AG_FLOOR}
  BCC Ag_DropRts
  LDA #2
  JSR Ag_Mood
  LDY #30
Ag_Land:                        ; Y = how long it rests now
  LDA #{AG_FLOOR}
  STA $0378,x
  LDA #3
  JSR Ag_To
  LDY #0
  JSR Ag_Pose
  JSR Ag_Face
  LDA #{SFX_LAND}
  JMP $F6BE
Ag_DropRts:
  RTS
Ag_Box:                         ; Y = $0408, unless it is on the way out
  LDA {AG_OUT}
  BNE +
  TYA
  STA $0408,x
+
  RTS

Ag_Rest:                        ; 3
  JSR Ag_Face
  DEC $0468,x
  BEQ +
  RTS
+
  LDA {AG_HOPS}
  BNE +
Ag_ToIn:
  LDY #3
  JSR Ag_Pose
  LDA #7
  LDY #20
  JMP Ag_To
+
  CMP {AG_AT}
  BNE Ag_ToHop
  LDA #$FF
  STA {AG_AT}
  LDA #3
  JSR Ag_Mood
  LDY #9
  JSR Ag_Pose
  LDA #6
  LDY #18
  JMP Ag_To
Ag_ToHop:                       ; how high, and where to
  LDA #3
  JSR Ag_RndN
  CMP {AG_LAST}
  BNE .new
  LDY {AG_SAME}
  BEQ .again                    ; not three times the same
  CLC
  ADC #1
  CMP #3
  BCC .new
  LDA #0
.new:
  STA {AG_LAST}
  LDY #0
  STY {AG_SAME}
  BEQ .where
.again:
  INC {AG_SAME}
.where:
  LDA $0330
  CMP #40
  BCS +
  LDA #40
+
  CMP #216
  BCC +
  LDA #216
+
  STA $00
  JSR Ag_Toward
  LDA {AG_DX}
  CMP #48
  BCS .far
  LDA $0330,x                   ; at a wall with Mega Man close: high over him, to the middle
  CMP #68
  BCS +
  LDY #0
  BEQ .over
+
  CMP #189
  BCC .far
  LDY #1
.over:
  STY {AG_DS}
  LDA #2
  STA {AG_LAST}
  LDA #80
  STA {AG_DX}
.far:
  LDA {AG_DX}
  CMP #80
  BCC +
  LDA #80
  STA {AG_DX}
+
  LDY #3
  JSR Ag_Pose
  LDY {AG_LAST}
  LDA .crouch,y
  TAY
  LDA #4
  JMP Ag_To
.crouch:
  db 8,14,20
Ag_Crouch:                      ; 4
  DEC $0468,x
  BEQ +
  RTS
+
  LDY {AG_LAST}
  LDA .upLo,y
  STA $04E0,x
  LDA .upHi,y
  STA $04F8,x
  LDA .across,y
  LDY {AG_DX}
  JSR Ag_Mul
  JSR Ag_VxSign
  LDY #6
  JSR Ag_Pose
  LDA #5
  LDY #0
  JMP Ag_To
.upLo:                          ; 3.4, 4.9, 6.4 up: 23, 48, 82 pixels
  db $9A,$1A,$9A
.upHi:
  db $FC,$FB,$F9
.across:                        ; 256 / frames in the air
  db 9,6,5
Ag_Air:                         ; 5
  JSR Ag_Move
  LDA $0330,x
  CMP #28
  BCS +
  LDA #28
+
  CMP #229
  BCC +
  LDA #228
+
  STA $0330,x
  LDA $04F8,x
  BMI .rts
  LDA $0378,x
  CMP #{AG_FLOOR}
  BCC .rts
  LDA {AG_HOPS}
  BEQ +
  DEC {AG_HOPS}
+
  JSR Ag_Tired
  LDY #12
  BCS +
  LDY #6
+
  JMP Ag_Land
.rts:
  RTS

; ---- the small attacks (6). $0510 = step
Ag_Small:
  LDA $0510,x
  BEQ .near0
  JMP .act
.near0:
  DEC $0468,x                   ; the warning: an angry face, the star is red
  BEQ .near1
  JMP Ag_SmallRts
.near1:
  INC $0510,x
  JSR $F4DC
  JSR $F4F6
  LDY #12
  JSR Ag_Pose
  LDY {AG_WHO}
  LDA Ag_SmallTime,y
  STA $0468,x
  CPY #1
  BEQ .codex
  BCS .star
  LDY #0                        ; Clawd: the run, 2.6 a frame
  LDA $0420,x
  LSR
  BCS +
  INY
+
  STY {AG_DS}
  LDA #$9A
  STA $02
  LDA #2
  STA $03
  LDA {AG_FAST}
  BEQ +
  LDA #$66                      ; fast mode: 3.4
  STA $02
  INC $03
+
  JSR Ag_VxSign
  LDA #0
  STA $04E0,x
  STA $04F8,x
  LDA {AG_WHO}
  CLC
  ADC #{SFX_CLAWD}
  JMP $F6BE
.codex:                         ; Codex: its cursor
  LDA #1
  JSR Ag_New
  BCC +
  RTS
+
  LDA $0378,x
  SEC
  SBC #12                       ; above the lines its visor fills
  STA $0378,y
  LDA $0420,x
  JSR Ag_SubAim
  LDA #{SFX_GREP}
  JMP $F6BE
.star:
  LDA #5
  STA {AG_N}
-
  LDA #2
  JSR Ag_New
  BCS +
  STX $0E
  LDX {AG_N}
  LDA Ag_ShardXL,x
  STA $0498,y
  LDA Ag_ShardXH,x
  STA $04B0,y
  LDA Ag_ShardYL,x
  STA $04E0,y
  LDA Ag_ShardYH,x
  STA $04F8,y
  LDX $0E
+
  DEC {AG_N}
  BPL -
  LDA #{SFX_TWINKLE}
  JMP $F6BE
.act:
  LDA {AG_WHO}
  BNE +
  JSR Ag_Fly
  LDA $0330,x
  CMP #28
  BCC .wall
  CMP #229
  BCS .wall
+
  DEC $0468,x
  BEQ .over
  LDA $0468,x                   ; fast mode: Codex sends a second cursor
  CMP #12
  BNE Ag_SmallRts
  LDA {AG_FAST}
  BEQ Ag_SmallRts
  LDA {AG_WHO}
  CMP #1
  BNE Ag_SmallRts
  JMP .codex
.over:
  LDA #2
  JSR Ag_Mood
  LDY #16
  JMP Ag_Land
.wall:
  LDY #28
  CMP #128
  BCC +
  LDY #228
+
  TYA
  STA $0330,x
  BNE .over
Ag_SmallRts:
  RTS
Ag_SmallTime:
  db 40,28,24
Ag_ShardXL:                       ; 2.2 at 0, 12 and 31 degrees, both ways
  db $33,$26,$E2,$CD,$DA,$1E
Ag_ShardXH:
  db $02,$02,$01,$FD,$FD,$FE
Ag_ShardYL:
  db $00,$8B,$DF,$00,$8B,$DF
Ag_ShardYH:
  db $00,$FF,$FE,$00,$FF,$FE

; ---- into the prompt
Ag_In:                          ; 7
  DEC $0468,x
  BEQ +
  RTS
+
  LDA #128
  STA $00
  JSR Ag_Toward
  LDA #15
  LDY {AG_DX}
  JSR Ag_Mul
  LSR $03
  ROR $02
  JSR Ag_VxSign
  LDA #$83                      ; 8.5 up: 34 frames, 144 pixels
  STA $04E0,x
  LDA #$F7
  STA $04F8,x
  LDY #6
  JSR Ag_Pose
  LDA {AG_WHO}
  CLC
  ADC #{SFX_CLAWD}
  JSR $F6BE
  LDA #8
  LDY #0
  JMP Ag_To
Ag_Leap:                        ; 8
  JSR Ag_Move
  LDA $0378,x
  CMP #70                       ; at the window: nothing can touch it now
  BCS +
  LDA #0
  STA $0408,x
+
  LDA $04F8,x
  BMI .rts
  JSR Ag_Hide
  LDY #0
  JSR Ag_Pose
  LDA #{SFX_ENTER}
  JSR $F6BE
  LDA {AG_OUT}
  BEQ +
  LDA #11
  JSR Ag_Say
  LDA #13
  LDY #40
  JMP Ag_To
+
  LDA {AG_FAST}
  BEQ .choose
  LDY #1                        ; fast mode: two commands in a row, three when it has 6 left
  LDA $0450,x
  SEC
  SBC {AG_BASE}
  CMP #7
  BCS +
  INY
+
  STY {AG_CHAIN}
  LDA {AG_FAST}
  CMP #2
  BEQ .choose
  INC {AG_FAST}
  LDA #18
  JSR Ag_Say
  LDA #14
  LDY #24
  JMP Ag_To
.choose:
  JMP Ag_Choose
.rts:
  RTS
Ag_Fast:                        ; 14: "fast mode"
  JSR Ag_Type
  BCC .rts
  DEC $0468,x
  BEQ Ag_Choose
.rts:
  RTS
Ag_Choose:                      ; one of its four commands, not that of last time
  LDA #3
  JSR Ag_RndN
  LDY {AG_WHO}
  SEC
  ADC {AG_ALT},y
  AND #3
  STA {AG_ALT},y
  STA $00
  TYA
  ASL
  ASL
  ADC $00
  STA {AG_CMD}
  TAY
  LDA .text,y
  JSR Ag_Say
  LDY #16
  LDA {AG_FAST}
  BEQ +
  LDY #6
+
  LDA #9
  JMP Ag_To
.text:
  db 4,5,12,13, 6,7,14,15, 8,9,16,17
Ag_Cmd:                         ; 9
  JSR Ag_Type
  BCC .rts
  DEC $0468,x
  BNE .rts
  LDA #0
  STA {AG_WAVE}
  LDA #10
  LDY #1
  JMP Ag_To
.rts:
  RTS
Ag_Back:                        ; 11: "done"
  JSR Ag_Type
  BCC .rts
  DEC $0468,x
  BNE .rts
  JMP Ag_Arrive
.rts:
  RTS
Ag_Fall:                        ; 12: its part is empty. Down to the floor, then out
  LDA $0378,x
  CMP #{AG_FLOOR}
  BCS +
  LDA #0
  STA $0498,x
  STA $04B0,x
  JSR Ag_Move
  JMP .blink
+
  LDA #{AG_FLOOR}
  STA $0378,x
  LDA #0
  STA $04E0,x
  STA $04F8,x
.blink:
  LDA $0528,x
  AND #$FB
  STA $0528,x
  LDA $0468,x
  AND #2
  BEQ +
  LDA $0528,x
  ORA #$04
  STA $0528,x
+
  DEC $0468,x
  BNE .rts
  LDA $0528,x
  AND #$FB
  STA $0528,x
  LDA #{AG_FLOOR}
  STA $0378,x
  JMP Ag_ToIn
.rts:
  RTS
Ag_Exit:                        ; 13: "exit 1"
  JSR Ag_Type
  BCC .rts
  DEC $0468,x
  BNE .rts
  INC {AG_POS}
  JMP Ag_ToName
.rts:
  RTS

; ---- the commands (10). $0510 = step, $0468 = frames. They lie in other banks, at $8000 (this one stays at $A000)
Ag_Done:
  LDA #{SFX_DONE}
  JSR $F6BE
  LDA {AG_CHAIN}
  BEQ +
  DEC {AG_CHAIN}
  JMP Ag_Choose
+
  LDA #10
  JSR Ag_Say
  LDA #11
  LDY #26
  JMP Ag_To
Ag_Attack:
  LDA $F5
  PHA
  LDY {AG_CMD}
  LDA .bank,y
  STA $F5
  JSR $FF37
  JSR .far
  PLA
  STA $F5
  JMP $FF37
.far:
  LDY {AG_CMD}
  LDA .lo,y
  STA $00
  LDA .hi,y
  STA $01
  JMP ($0000)
.bank:
  db $10,$62,$10,$5E, $5E,$4C,$4C,$10, $4C,$10,$10,$10
.lo:
  db At_Spawn,At_Burn,At_Drop,At_Compact, At_Strike,At_Push,At_Grep,At_Merge, At_Stars,At_Orbit,At_Ping,At_Sine
.hi:
  db At_Spawn>>8,At_Burn>>8,At_Drop>>8,At_Compact>>8, At_Strike>>8,At_Push>>8,At_Grep>>8,At_Merge>>8, At_Stars>>8,At_Orbit>>8,At_Ping>>8,At_Sine>>8

; ---- the things they make
Ag_New:                         ; A = kind -> object Y at the boss's place; carry set = no room
  STA $0F
  JSR $FB6C
  BCS .rts
  STY $0E
  LDY $0F
  LDA .anim,y
  LDY $0E
  JSR $F452
  LDA #{T_SUB}
  STA $0300,y
  LDA #0
  STA $05A0,y
  STA $05B8,y
  STA $0318,y
  STA $0360,y
  LDA #1
  STA $0450,y
  LDA #$FF
  STA $0438,y
  LDA #$90
  STA $0528,y
  LDA $0F
  STA $0510,y
  STX $0E
  TAX
  LDA .box,x
  STA $0408,y
  LDA .time,x
  STA $0468,y
  LDX $0E
  CLC
.rts:
  RTS
.anim:                          ; mark, cursor, shard, block, falling star, circling star, fire, lightning, (smoke), arrow, straight cursor, star of the snake, wall
  db {DCA_MARK},{DCA_CARET},{DCA_SHARD},{DCA_BLOCK},{DCA_SPARK},{DCA_SPARK},{DCA_POOF},{DCA_POOF},{DCA_POOF},{DCA_MARK},{DCA_CARET},{DCA_SPARK},{DCA_WALL}
.box:
  db $00,$8E,$BA,$80,$8E,$8E,$82,$8E,$00,$00,$8E,$8E,$80
.time:
  db 40,55,0,0,0,0,70,22,14,34,0,0,0
Ag_SubAim:                      ; object Y goes to the side A (1 right, 2 left), at its kind's speed
  STA $0420,y
  STX $0E
  PHA
  LDA $0510,y                   ; cursors 0, 3 block 1
  LDX #0
  CMP #3
  BNE +
  INX
+
  LDA {AG_FAST}
  BEQ .speed
  INX
  INX
.speed:
  LDA .speedL,x
  STA $0498,y
  LDA .speedH,x
  STA $04B0,y
  LDX $0E
  PLA
  LSR
  BCS +
  LDA $0498,y
  EOR #$FF
  ADC #1
  STA $0498,y
  LDA $04B0,y
  EOR #$FF
  ADC #0
  STA $04B0,y
  LDA $0528,y
  AND #$BF
  STA $0528,y
  RTS
+
  LDA $0528,y
  ORA #$40
  STA $0528,y
  RTS
.speedL:                        ; 2.4, 1.6; fast mode 3, 2
  db $66,$9A,$00,$00
.speedH:
  db $02,$01,$03,$02

Ag_Count:                       ; Z = nothing of theirs is left
  LDY #23
-
  LDA $0300,y
  CMP #{T_SUB}
  BEQ .yes
  CMP #{T_CRAWL}
  BEQ .yes
  DEY
  CPY #7
  BNE -
  LDA #0
  RTS
.yes:
  LDA #1
  RTS
Ag_Num:                         ; A = how many are left
  LDY #23
  LDA #0
  STA $01
-
  LDA $0300,y
  CMP #{T_SUB}
  BEQ +
  CMP #{T_CRAWL}
  BNE .no
+
  INC $01
.no:
  DEY
  CPY #7
  BNE -
  LDA $01
  RTS
Ag_Clear:                       ; all of it goes up in smoke
  LDY #23
-
  LDA $0300,y
  CMP #{T_SUB}
  BEQ .yes
  CMP #{T_CRAWL}
  BNE .next
.yes:
  JSR Sub_Poof
.next:
  DEY
  CPY #7
  BNE -
  RTS
Sub_Poof:                       ; object Y -> smoke, 14 frames
  LDA #{T_SUB}
  STA $0300,y
  LDA #0
  STA $05A0,y
  STA $0408,y
  STA $0540,y
  STA $0570,y
  LDA #8
  STA $0510,y
  LDA #14
  STA $0468,y
  LDA #{DCA_POOF}
  STA $0558,y
  RTS

Sub_Tick:
  JSR Sub_Alone
  LDY $0510,x
  LDA .lo,y
  STA $00
  LDA .hi,y
  STA $01
  JMP ($0000)
.lo:
  db Sub_Mark,Sub_Caret,Sub_Fly,Sub_Fly,Sub_Fly,Sub_Orbit,Sub_Fire,Sub_Bolt,Sub_Wait,Sub_Arrow,Sub_Fly,Sub_Snake,Sub_Wall
.hi:
  db Sub_Mark>>8,Sub_Caret>>8,Sub_Fly>>8,Sub_Fly>>8,Sub_Fly>>8,Sub_Orbit>>8,Sub_Fire>>8,Sub_Bolt>>8,Sub_Wait>>8,Sub_Arrow>>8,Sub_Fly>>8,Sub_Snake>>8,Sub_Wall>>8
Ag_Quota:                       ; "Usage Quota Reached.", in red
  LDA {AG_END}
  BEQ .red
  CMP #3
  BEQ .rts
  JSR Ag_Type
  BCC .rts
  INC {AG_END}
  LDA #20
  JMP Ag_Say
.red:
  INC {AG_END}
  LDA #{SFX_QUOTA}
  JSR $F6BE
  LDA #$16
  STA $060E
  STA $062E
  LDA #$FF
  STA $18
  LDA #19
  JMP Ag_Say
.rts:
  RTS
Sub_Alone:                      ; the boss is dead: gone at once
  LDY {PG_SLOT}
  LDA $0300,y
  CMP #{T_AG}
  BEQ +
  PLA
  PLA
  JMP $DC00
+
  RTS
Sub_Mark:                       ; 0: an arrow, then a subagent falls out
  DEC $0468,x
  BNE .rts
  LDA #{T_CRAWL}
  STA $0300,x
  LDA #Mini_Tick
  STA $0588,x
  LDA #Mini_Tick>>8
  STA $05A0,x
  LDA #$CE
  STA $0408,x
  LDA #0
  STA $04E0,x
  STA $04F8,x
  STA $04C8,x
  STA $0480,x
  JSR $F4DC
  LDA #$CD                      ; 0.8 a frame
  LDY #0
  PHA
  LDA $0420,x
  LSR
  PLA
  BCS +
  LDA #$33
  LDY #$FF
+
  STA $0498,x
  TYA
  STA $04B0,x
  LDA #{DCA_MINI}
  JMP $F446
.rts:
  RTS
Sub_Caret:                      ; 1: turns round once
  LDA $0468,x
  BEQ Sub_Fly
  DEC $0468,x
  BNE Sub_Fly
  JSR Mini_Turn
Sub_Fly:                        ; 2-4, 10: straight on, to a wall or the floor
  JSR Ag_Fly
Sub_Edge:
  LDA $0330,x
  CMP #20
  BCC Sub_Gone
  CMP #237
  BCS Sub_Gone
  LDA $0378,x
  CMP #30
  BCC Sub_Gone
  CMP #186
  BCS Sub_Gone
  RTS
Sub_Wall:                       ; 12: At_Compact moves it
  RTS
Sub_Gone:
  JMP $DC00
Sub_Wait:                       ; 8: smoke
  DEC $0468,x
  BEQ Sub_Gone
  RTS
Sub_Bolt:                       ; 7: lightning, the whole height of its conduit
  LDA $0378
  STA $0378,x
Sub_Fire:                       ; 6: not drawn (the background shows it), so it tests for Mega Man itself
  DEC $0468,x
  BEQ Sub_Gone
  LDA $30
  CMP #6
  BCS .rts
  LDA $3C
  BNE .rts
  LDA $0528,x
  PHA
  AND #$FB
  ORA #$80
  STA $0528,x
  JSR $F95D
  PLA
  STA $0528,x
  BCS .rts
  JMP $DEE6                     ; hit
.rts:
  RTS
Sub_Arrow:                      ; 9: lights up, then falls
  LDA $0468,x
  BEQ .fall
  DEC $0468,x
  RTS
.fall:
  LDA #$8E
  STA $0408,x
  JSR Ag_Move
  LDA $0378,x
  CMP #184
  BCC .rts
  TXA
  TAY
  LDA #{SFX_HIT}
  JSR $F6BE
  JMP Sub_Poof
.rts:
  RTS
Sub_Snake:                      ; 11: along the wave
  JSR Ag_Fly
  LDA $0330,x
  ASL
  CLC
  ADC {AG_ANG}
  CLC
  ADC {AG_ANG}
  JSR Sub_Sine
  CLC
  ADC #134
  STA $0378,x
  JMP Sub_Edge
Sub_Orbit:                      ; 5: place $0480 of eight on the circle
  LDA $0480,x
  ASL
  ASL
  ASL
  ASL
  ASL
  CLC
  ADC {AG_ANG}
  PHA
  JSR Sub_Sine
  CLC
  ADC #112
  STA $0378,x
  LDY #$8E
  CMP #187                      ; under the floor
  BCC +
  LDY #0
+
  TYA
  STA $0408,x
  LDA $0528,x
  AND #$FB
  CPY #0
  BNE +
  ORA #$04
+
  STA $0528,x
  PLA
  CLC
  ADC #64
  JSR Sub_Sine
  CLC
  ADC #128
  STA $0330,x
  RTS
Sub_Sine:                        ; sine of A times the radius
  PHA
  AND #$7F
  TAY
  LDA Ag_Sine,y
  LDY {AG_RAD}
  JSR Ag_Mul
  PLA
  BPL +
  LDA $03
  EOR #$FF
  CLC
  ADC #1
  RTS
+
  LDA $03
  RTS

; ---- Clawd's subagent: type $56, so it can be shot
Mini_Tick:
  JSR Sub_Alone
  LDA $0480,x
  BNE .walk
  LDA $04E0,x
  CLC
  ADC #$40
  STA $04E0,x
  BCC +
  INC $04F8,x
+
  CLC
  LDA $0360,x
  ADC $04E0,x
  STA $0360,x
  LDA $0378,x
  ADC $04F8,x
  STA $0378,x
  CMP #184
  BCC .rts
  LDA #184
  STA $0378,x
  LDA #0
  STA $04E0,x
  STA $04F8,x
  INC $0480,x
.walk:
  JSR Ag_Fly
  LDA {AG_FAST}                 ; 1.2 a frame in fast mode
  BEQ +
  LDA $95
  LSR
  BCC +
  JSR Ag_Fly
+
  LDA $0330,x
  CMP #26
  BCC .left
  CMP #231
  BCC .rts
  LDA $04B0,x
  BPL Mini_Turn
.rts:
  RTS
.left:
  LDA $04B0,x
  BPL .rts
Mini_Turn:                      ; the other way
  SEC
  LDA #0
  SBC $0498,x
  STA $0498,x
  LDA #0
  SBC $04B0,x
  STA $04B0,x
  LDA $0528,x
  EOR #$40
  STA $0528,x
  RTS
Ag_Beat:                        ; A = frames to the next one, three eighths less in fast mode
  STA $0468,x
  JSR Ag_Tired
  BCS +
  LDA $0468,x
  LSR
  LSR
  STA $00
  LSR
  ADC $00
  STA $00
  LDA $0468,x
  SEC
  SBC $00
  STA $0468,x
+
  RTS
Ag_More:                        ; A = how many of something -> half as many again in fast mode (Y stays)
  STA $00
  JSR Ag_Tired
  LDA $00
  BCS +
  LSR
  CLC
  ADC $00
+
  RTS
Ag_Walls:                       ; At_Compact's beginning
  INC $0510,x
  LDA #60                       ; first an arrow where the gap will be: in the other half of the room
  JSR Ag_Beat
  LDA #8
  STA {AG_RAD}
  LDA #248
  STA {AG_ANG}
  LDA #40
  JSR Ag_RndN
  LDY $0330
  BMI +
  ADC #76
+
  CLC
  ADC #72
  STA {AG_X}
  JSR Ag_Rnd
  AND #1
  STA {AG_SIDE}
  LDA #8                        ; (smoke's kind: it only waits)
  JSR Ag_New
  BCS +
  LDA #{DCA_MARK}
  STA $0558,y
  LDA {AG_X}
  STA $0330,y
  LDA #150
  STA $0378,y
  LDA #90
  STA $0468,y
+
  LDA #7                        ; two walls of four blocks: nobody jumps over them, and 64 sprites are enough
  STA {AG_N}
-
  LDA #12
  JSR Ag_New
  BCS +
  LDA {AG_N}
  LSR
  PHA
  LDA #0
  ROL
  STA $0480,y                   ; which wall
  PLA
  ASL
  ASL
  ASL
  ASL
  EOR #$FF
  SEC
  ADC #184
  STA $0378,y
+
  DEC {AG_N}
  BPL -
  INC {AG_N}
Ag_Place:                       ; the blocks where their walls are
  LDY #22
-
  LDA $0300,y
  CMP #{T_SUB}
  BNE .next
  LDA $0510,y
  CMP #12
  BNE .next
  LDA $0480,y
  LSR
  LDA {AG_RAD}
  BCC +
  LDA {AG_ANG}
+
  STA $0330,y
.next:
  DEY
  CPY #7
  BNE -
  RTS
Ag_Shift:                       ; the gap moves on; before it turns it stands still for a moment, so that one sees it coming
  LDA {AG_SIDE}
  CMP {AG_MASK}
  BEQ +
  STA {AG_MASK}
  LDA #14
  STA {AG_N}
+
  LDA {AG_N}
  BEQ +
  DEC {AG_N}
  RTS
+
  LDY #1                        ; 1 a frame, fast mode 1.25 (Mega Man walks 1.3)
  LDA $95
  AND #3
  BNE .move
  LDA {AG_FAST}
  BEQ .move
  INY
.move:
  LDA {AG_SIDE}
  BNE .left
  INC {AG_X}
  BNE +
.left:
  DEC {AG_X}
+
  DEY
  BNE .move
  RTS
Ag_Gap:                         ; 40 pixels from its middle to a block's middle, fast mode 37
  LDA #40
  LDY {AG_FAST}
  BEQ +
  LDA #37
+
  STA $00
  CLC
  ADC {AG_X}
  STA $03
  LDA {AG_X}
  SEC
  SBC $00
  STA $02
  RTS
Ag_LoadSfx:                     ; the sounds and their player to RAM (tools/agents_sfx.py)
  LDA $F5
  PHA
  LDY #0
  STY $00
  STY $02
  LDA #4
  STA $04
.page:
  LDY $04
  LDA .bank,y
  STA $F5
  LDA .from,y
  STA $01
  LDA .to,y
  STA $03
  LDA #$C0
  STA $00
  LDA .low,y
  STA $02
  JSR $FF37
  LDY #0
-
  LDA ($00),y
  STA ($02),y
  INY
  BNE -
  DEC $04
  BPL .page
  PLA
  STA $F5
  JMP $FF37
.bank:
  db $6C,$6C,$6B,$6B,$6D
.from:
  db $8E,$8F,$8E,$8F,$8E
.to:
  db $79,$7A,$7B,$7C,$7E        ; not $7Dxx: bank $45 (Mad Forest) clears its $7D6E in every stage
.low:
  db $00,$00,$00,$00,$00
Ag_CodeEnd:
  warnpc $B701

bank $62
org $9590
; ---- rm floor: stretches of the floor glow, then burn
At_Burn:
  LDA $0510,x
  BEQ .choose
  CMP #2
  BNE .near0
  JMP .burn
.near0:
  BCC .warn
  DEC $0468,x                   ; 3: the pause between two fires
  BNE .rts
  INC {AG_WAVE}
  LDA #2
  JSR Ag_More
  CMP {AG_WAVE}
  BEQ +
  LDA #0
  STA $0510,x
.rts:
  RTS
+
  JMP Ag_Done
.choose:
  LDA $0468,x                   ; (the first time: 1)
  LDA #6
  JSR Ag_RndN
  TAY
  LDA .patterns,y
  CMP {AG_MASK}
  BNE +
  EOR #$7E                      ; (the other three)
+
  STA {AG_MASK}
  INC $0510,x
  LDA #63
  JSR Ag_Beat
  LDA #{SFX_WARN}
  JMP $F6BE
.warn:
  LDA $0468,x
  BEQ .light
  DEC $0468,x
  AND #7
  BNE .rts
  LDA $0468,x
  AND #8
  BEQ +
  LDA {AG_MASK}
+
  JMP Ag_FireAttr
.light:                         ; when the queue is free: the flames
  LDA {AG_MASK}
  JSR Ag_FireTiles
  BCS .rts
  INC $0510,x
  LDA #72
  STA $0468,x
  LDA #5
  STA {AG_N}
-
  LDY {AG_N}
  LDA .bits,y
  AND {AG_MASK}
  BEQ +
  LDA #6
  JSR Ag_New
  BCS +
  STX $0E
  LDX {AG_N}
  LDA .middle,x
  LDX $0E
  STA $0330,y
  LDA #180
  STA $0378,y
  LDA $0528,y
  ORA #$04
  STA $0528,y
+
  DEC {AG_N}
  BPL -
  LDA #{SFX_FIRE}
  JMP $F6BE
.burn:
  LDA $0468,x
  BEQ .end
  DEC $0468,x
  CMP #70
  BNE +
  LDA {AG_MASK}                 ; the colour stays now
  JMP Ag_FireAttr
+
  CMP #2
  BNE +
  LDA #0
  JMP Ag_FireAttr
+
  AND #3
  BNE .rts2
  LDA $19                       ; the flames move: two tiles
  ORA $1A
  BNE .rts2
  LDA $0468,x
  AND #4
  ASL
  ASL
  ASL
  TAY
  STX $0E
  LDX #0
-
  LDA Ag_FlameArt,y
  STA $0783,x
  INY
  INX
  CPX #32
  BNE -
  LDX $0E
  LDA #{AG_FLAME_HI}
  STA $0780
  LDA #{AG_FLAME_LO}
  STA $0781
  LDA #31
  STA $0782
  LDA #$FF
  STA $07A3
  STA $19
.rts2:
  RTS
.end:
  LDA #0
  JSR Ag_FireTiles
  BCS .rts2
  INC $0510,x
  LDA #24
  JSR Ag_Beat
  RTS
.patterns:                      ; three of six stretches (bits 1-6); two free ones side by side, 64 pixels
  db %00100110,%01100100,%00110010,%01001100,%01001010,%01010010
.bits:
  db %00000010,%00000100,%00001000,%00010000,%00100000,%01000000
.middle:
  db 40,80,112,144,176,216
Ag_FireAttr:                    ; A = the stretches in the colour of fire: rows 22-23, eight bytes
  STA $00
  LDA $19
  ORA $1A
  BNE .rts
  LDA #$23
  STA $0780
  LDA #$E8
  STA $0781
  LDA #7
  STA $0782
  LDY #7
-
  LDA Ag_FireBits,y
  AND $00
  BEQ .plain
  LDA Ag_FloorAttr,y
  AND Ag_FireKeep,y
  ORA Ag_FireSet,y
  JMP .put
.plain:
  LDA Ag_FloorAttr,y
.put:
  STA $0783,y
  DEY
  BPL -
  STY $078B
  STY $19
.rts:
  RTS
Ag_FireBits:                    ; four columns each -> their stretch
  db %00000010,%00000010,%00000100,%00001000,%00010000,%00100000,%01000000,%01000000
Ag_FireKeep:
  db $3F,$0F,$0F,$0F,$0F,$0F,$0F,$CF
Ag_FireSet:
  db $40,$50,$50,$50,$50,$50,$50,$10
Ag_FireTiles:                   ; A = the stretches that burn; carry set = not now
  STA $00
  LDA $19
  ORA $1A
  BEQ +
  SEC
  RTS
+
  LDA #$22
  STA $0780
  STA $079F
  LDA #$C2
  STA $0781
  LDA #$E2
  STA $07A0
  LDA #27
  STA $0782
  STA $07A1
  STX $0E
  LDX #0
.column:
  TXA                           ; column X + 2, its four: (X + 2) / 4
  CLC
  ADC #2
  LSR
  LSR
  TAY
  LDA Ag_FireBits,y
  AND $00
  BEQ .back
  LDA #{AG_FLAME}
  STA $0783,x
  LDA #{AG_FLAME2}
  BNE .put
.back:
  LDA Ag_FloorBack,x
  STA $0783,x
  LDA Ag_FloorBack+28,x
.put:
  STA $07A2,x
  INX
  CPX #28
  BNE .column
  LDX $0E
  LDA #$FF
  STA $07BE
  STA $19
  CLC
  RTS

incsrc ../hack/gen/agents_burn.asm
  warnpc $9801

bank $5E
org $89B8
; ---- strike --all: every third conduit lights up, then lightning runs through it
At_Strike:
  LDA $0510,x
  BNE .run
  LDA $0330                     ; one of them is always at his place
  SEC
  SBC #20
  LSR
  LSR
  LSR
  LSR
-
  CMP #3
  BCC +
  SBC #3
  BCS -
+
  STA {AG_MASK}
  INC $0510,x
  LDA #50
  JSR Ag_Beat
  LDA #{SFX_CHARGE}
  JMP $F6BE
.run:
  CMP #2
  BEQ .bolt
  BCS .pause
  LDA $0468,x
  BEQ .fire
  DEC $0468,x
  AND #3
  BNE .rts
  LDA $0468,x
  AND #4
  BEQ +
  LDA #16
+
  JMP Ag_Pipes
.fire:
  LDA #32
  JSR Ag_Pipes
  BCS .rts
  INC $0510,x
  LDA #24
  STA $0468,x
  LDA {AG_MASK}
  STA {AG_N}
-
  LDA #7
  JSR Ag_New
  BCS +
  LDA {AG_N}
  ASL
  ASL
  ASL
  ASL
  ADC #28
  STA $0330,y
  LDA $0528,y
  ORA #$04
  STA $0528,y
+
  LDA {AG_N}
  CLC
  ADC #3
  STA {AG_N}
  CMP #14
  BCC -
  LDA #{SFX_THUNDER}
  JMP $F6BE
.bolt:
  LDA $0468,x
  BEQ +
  DEC $0468,x
  RTS
+
  LDA #0
  JSR Ag_Pipes
  BCS .rts
  INC $0510,x
  LDA #14
  STA $0468,x
.rts:
  RTS
.pause:
  DEC $0468,x
  BNE .rts
  INC {AG_WAVE}
  JSR Ag_Tired
  LDA #3
  BCS +
  LDA #4
+
  CMP {AG_WAVE}
  BEQ +
  LDA #0
  STA $0510,x
  RTS
+
  JMP Ag_Done
Ag_Pipes:                       ; A = 0 quiet, 16 warning, 32 lightning, for conduits {AG_MASK}, +3, ...; carry set = not now
  STA $00
  LDA $19
  ORA $1A
  BEQ +
  SEC
  RTS
+
  STX $0E
  LDA {AG_MASK}
  STA $01
  LDX #0
.pipe:
  LDA $01
  CLC
  ADC #{AG_PIPE}
  STA $02
  LSR
  LSR
  LSR
  LSR
  STA $0780,x
  LDA $02
  ASL
  ASL
  ASL
  ASL
  STA $0781,x
  LDA #15
  STA $0782,x
  STA $03
  LDY $00
-
  LDA Ag_PipeArt,y
  STA $0783,x
  INY
  INX
  DEC $03
  BPL -
  INX
  INX
  INX
  LDA $01
  CLC
  ADC #3
  STA $01
  CMP #14
  BCC .pipe
  LDA #$FF
  STA $0780,x
  STA $19
  LDX $0E
  CLC
  RTS

; ---- compact: two walls close in on a gap, then the gap wanders through the room
At_Compact:
  LDA $0510,x
  BNE .run
  JSR Ag_Walls
  LDA #{SFX_WARN}
  JMP $F6BE
.run:
  CMP #2
  BCC .close
  BNE +
  JMP .wander
+
  LDA {AG_RAD}
  SEC
  SBC #4
  CMP #8
  BCS +
  LDA #8
+
  STA {AG_RAD}
  LDA {AG_ANG}
  CLC
  ADC #4
  BCS .out
  CMP #248
  BCC .apart
.out:
  LDA {AG_RAD}
  CMP #9
  BCS .wait
  JSR Ag_Clear
  JMP Ag_Done
.wait:
  LDA #248
.apart:
  STA {AG_ANG}
  JMP Ag_Place
.close:
  LDA $0468,x                   ; the warning
  BEQ .moving
  DEC $0468,x
  BNE .rts
  LDA #{SFX_CLOSE}
  JMP $F6BE
.rts:
  RTS
.moving:
  JSR Ag_Gap                      ; $02 = left wall's place, $03 = right wall's
  LDY #1                        ; 1.5 a frame, fast mode 2
  LDA {AG_FAST}
  BNE +
  LDA $95
  LSR
  BCC .steps
+
  INY
.steps:
  LDA {AG_RAD}
  CMP $02
  BCS +
  INC {AG_RAD}
+
  LDA $03
  CMP {AG_ANG}
  BCS +
  DEC {AG_ANG}
+
  DEY
  BNE .steps
  LDA {AG_RAD}
  CMP $02
  BCC .now
  LDA $03
  CMP {AG_ANG}
  BCC .now
  INC $0510,x
  LDA #240                      ; four seconds inside
  JSR Ag_Beat
  LDA #{SFX_CLOSE}
  JSR $F6BE
  JMP Ag_Place
.wander:
  DEC $0468,x
  BNE +
  INC $0510,x
  LDA #{SFX_CLOSE}
  JMP $F6BE
+
  LDA $0468,x                   ; every half second perhaps the other way
  AND #31
  BNE +
  JSR Ag_Rnd
  AND #$10
  BEQ +
  LDA {AG_SIDE}
  EOR #1
  STA {AG_SIDE}
+
  LDA {AG_X}                    ; and always at the ends of the room
  CMP #66
  BCS +
  LDA #0
  STA {AG_SIDE}
+
  CMP #191
  BCC +
  LDA #1
  STA {AG_SIDE}
+
  JSR Ag_Shift
  JSR Ag_Gap
  LDA $02
  STA {AG_RAD}
  LDA $03
  STA {AG_ANG}
.now:
  JMP Ag_Place

incsrc ../hack/gen/agents_strike.asm
  warnpc $8C01

; ---- the commands in the gaps of the stage's own banks (its sprites: $4C)
bank $10                        ; behind the stage's tiles (tools/datacenter_stage.py POOLS)
org $9280
At_Spawn:                       ; spawn 3 (4): marks, then subagents out of them, never more than two at a time (8 sprites a line)
  LDA #2
  LDY #3
At_Send:
  STA $00
  LDA $0510,x
  BEQ .begin
  CMP #1
  BNE At_Alive
  JSR Ag_Num
  CMP $00
  BCC +
  LDA $95
  LSR
  BCC .leave
  LDA {AG_FAST}
  BEQ .rts
.leave:
  DEC {AG_RAD}                  ; nobody shoots them: they leave (fast mode: in half the time)
  BNE .rts
  JMP Ag_Clear
+
  DEC $0468,x
  BNE .rts
  LDA #200
  STA {AG_RAD}
  LDA #40
  JSR Ag_Beat
  LDA #0
  JSR Ag_New
  BCS .rts
  LDA #84
  STA $0378,y
  STY $0F
  JSR Ag_Rnd
  AND #$1F                      ; on the other side of the room
  LDY $0F
  BIT $0330
  BMI +
  EOR #$FF
+
  STA $0330,y
  LDA $0330,y
  CLC
  ADC #40
  BIT $0330
  BMI +
  SEC
  SBC #80
+
  STA $0330,y
  DEC {AG_N}
  BNE .sound
  INC $0510,x
  LDA #150
  JSR Ag_Beat
.sound:
  LDA #{SFX_MARK}
  JMP $F6BE
.begin:
  TYA
  JSR Ag_More
  STA {AG_N}
  INC $0510,x
  LDA #1
  STA $0468,x
.rts:
  RTS
At_Alive:                       ; until they are gone, or their time is over
  JSR Ag_Count
  BEQ .done
  LDA $95
  LSR
  BCS .rts
  DEC $0468,x
  BNE .rts
  JSR Ag_Clear
.done:
  JMP Ag_Done
.rts:
  RTS
At_Orbit:                       ; orbit 6: six stars of eight places round the middle, wider and wider
  LDA $0510,x
  BNE .run
  INC $0510,x
  LDA #180
  JSR Ag_Beat
  JSR Ag_Rnd
  STA {AG_ANG}
  LDA #16
  STA {AG_RAD}
  LDA #5
  STA {AG_N}
-
  LDA #5
  JSR Ag_New
  BCS +
  LDA {AG_N}
  STA $0480,y
  LDA #128
  STA $0330,y
  LDA #112
  STA $0378,y
+
  DEC {AG_N}
  BPL -
  LDA #{SFX_ORBIT}
  JMP $F6BE
.run:
  JSR Ag_Tired                  ; fast mode: they turn and widen half as fast again
  LDY #$00
  LDA #$7D
  BCS +
  LDY #$80
  LDA #$C8
+
  CLC
  ADC {AG_RADL}
  STA {AG_RADL}
  BCC +
  INC {AG_RAD}
+
  TYA
  CLC
  ADC {AG_ANGL}
  STA {AG_ANGL}
  LDA {AG_ANG}
  ADC #1
  STA {AG_ANG}
  DEC $0468,x
  BNE .rts
  JSR Ag_Clear
  JMP Ag_Done
.rts:
  RTS

At_Drop:                        ; drop --all: arrows light up under the ceiling and fall, every other one on Mega Man
  LDA $0510,x
  BNE .run
  INC $0510,x
  LDA #1
  STA $0468,x
  LDA #8
  JSR Ag_More
  STA {AG_N}
.run:
  LDA {AG_N}
  BNE +
  JSR Ag_Count
  BNE .rts
  JMP Ag_Done
+
  DEC $0468,x
  BNE .rts
  LDA #26
  JSR Ag_Beat
  DEC {AG_N}
  LDA #9
  JSR Ag_New
  BCS .rts
  LDA #78
  STA $0378,y
  LDA $0330
  STA $0330,y
  LDA {AG_N}
  LSR
  BCC +
  STY $0F
  LDA #200
  JSR Ag_RndN
  LDY $0F
  CLC
  ADC #28
  STA $0330,y
+
  LDA #{SFX_DROP}
  JMP $F6BE
.rts:
  RTS
At_Merge:                       ; git merge: two blocks at a time, from both sides
  LDA $0510,x
  BNE .run
  INC $0510,x
  LDA #1
  STA $0468,x
  LDA #2
  JSR Ag_More
  STA {AG_N}
.run:
  LDA {AG_N}
  BNE +
  JSR Ag_Count
  BNE .rts
  JMP Ag_Done
+
  JSR Ag_Count                  ; a pair at a time
  BNE .rts
  DEC $0468,x
  BNE .rts
  LDA #12
  JSR Ag_Beat
  DEC {AG_N}
  LDA #{SFX_MERGE}
  JSR $F6BE
  LDA #1
  LDY #24
  JSR .block
  LDA #2
  LDY #232
.block:
  STA {AG_SIDE}
  STY {AG_X}
  LDA #3
  JSR Ag_New
  BCS .rts
  LDA {AG_X}
  STA $0330,y
  LDA #184
  STA $0378,y
  LDA {AG_SIDE}
  JMP Ag_SubAim
.rts:
  RTS
At_Ping:                        ; ping 6: stars out of the prompt, straight at Mega Man
  LDA $0510,x
  BNE .run
  INC $0510,x
  LDA #1
  STA $0468,x
  LDA #6
  JSR Ag_More
  STA {AG_N}
.run:
  LDA {AG_N}
  BNE +
  JSR Ag_Count
  BNE .rts
  JMP Ag_Done
+
  DEC $0468,x
  BNE .rts
  LDA #34
  JSR Ag_Beat
  DEC {AG_N}
  LDA $0330
  STA $00
  JSR Ag_Toward
  LDA #4                        ; 60 frames to the floor
  LDY {AG_DX}
  JSR Ag_Mul
  JSR Ag_VxSign
  LDA #4
  JSR Ag_New
  BCS .rts
  LDA #60
  STA $0378,y
  LDA $0498,x
  STA $0498,y
  LDA $04B0,x
  STA $04B0,y
  LDA #2
  STA $04F8,y
  LDA #{SFX_PING}
  JMP $F6BE
.rts:
  RTS
At_Sine:                        ; sine: a snake of stars through the room
  LDA $0510,x
  BNE .run
  INC $0510,x
  LDA #1
  STA $0468,x
  LDA #38
  STA {AG_RAD}
  LDA #7
  JSR Ag_More
  STA {AG_N}
  LDA #2
  JSR Ag_RndN
  STA {AG_SIDE}
.run:
  INC {AG_ANG}
  LDA {AG_N}
  BNE +
  JSR Ag_Count
  BNE .rts
  JMP Ag_Done
+
  DEC $0468,x
  BNE .rts
  LDA #20
  JSR Ag_Beat
  DEC {AG_N}
  LDA #11
  JSR Ag_New
  BCS .rts
  LDA #24
  STA $0330,y
  LDA #$66
  STA $0498,y
  LDA #1
  STA $04B0,y
  LDA {AG_SIDE}
  BEQ +
  LDA #232
  STA $0330,y
  LDA #$9A
  STA $0498,y
  LDA #$FE
  STA $04B0,y
+
  LDA #{SFX_SINE}
  JMP $F6BE
.rts:
  RTS
  warnpc $9701
bank $4C
org $8F50
At_Push:                        ; git push -f: blocks along the floor
  LDA $0510,x
  BNE .run
  INC $0510,x
  LDA #1
  STA $0468,x
  LDA #2
  JSR Ag_RndN
  CLC
  ADC #1
  STA $0420,x                   ; which way they go
  LDA #3
  JSR Ag_More
  STA {AG_N}
.run:
  LDA {AG_N}
  BNE +
  JSR Ag_Count
  BNE .rts
  JMP Ag_Done
+
  JSR Ag_Num                    ; two on the floor at most
  CMP #2
  BCS .rts
  DEC $0468,x
  BNE .rts
  LDA #54
  JSR Ag_Beat
  DEC {AG_N}
  LDA #184
  JSR .block
  LDA #2                        ; one or two high
  JSR Ag_RndN
  BEQ +
  LDA #168
  JSR .block
+
  LDA #{SFX_PUSH}
  JMP $F6BE
.block:
  STA {AG_X}
  LDA #3
  JSR Ag_New
  BCS .rts
  LDA {AG_X}
  STA $0378,y
  LDA #24
  STA $0330,y
  LDA $0420,x
  LSR
  BCS +
  LDA #232
  STA $0330,y
+
  LDA $0420,x
  JMP Ag_SubAim
.rts:
  RTS

At_Stars:                       ; starfall: the lights go down, eleven stars fall slanted
  LDA $0510,x
  BNE .run
  INC $0510,x
  LDA #20
  STA $0468,x
  JSR Ag_Tired
  LDA #11
  BCS +
  LDA #14
+
  STA {AG_N}
  JSR Ag_Rnd
  STA {AG_X}
  LDY #15
-
  LDA $0620,y
  SEC
  SBC #$10
  BCS +
  LDA #$0F
+
  STA $0600,y
  DEY
  BPL -
  STY $18
.rts:
  RTS
.run:
  LDA {AG_N}
  BNE +
  JSR Ag_Count
  BNE .rts
  JSR Ag_Light
  JMP Ag_Done
+
  DEC $0468,x
  BNE .rts
  LDA #14
  JSR Ag_Beat
  DEC {AG_N}
  LDA #4
  JSR Ag_New
  BCS .rts
  STY $0F
  LDA {AG_X}                    ; 60 to 123 pixels on from the last one, round the room
  STA $00
  JSR Ag_Rnd
  AND #$3F
  ADC #60
  ADC $00
  STA {AG_X}
  LDY #200
  JSR Ag_Mul                    ; 0-199
  LDY $0F
  STA $0330,y
  LDA #56
  STA $0378,y
  LDA #$B3                      ; 1.7 down
  STA $04E0,y
  LDA #1
  STA $04F8,y
  LDA #$B3                      ; 0.7 to the right; tired: every second one from the other side
  STA $0498,y
  JSR Ag_Tired
  BCS +
  LDA {AG_N}
  LSR
  BCC +
  LDA $0330,y
  EOR #$FF
  STA $0330,y
  LDA #$4D
  STA $0498,y
  LDA #$FF
  STA $04B0,y
+
  LDA $0330,y                   ; (not in the wall)
  CMP #22
  BCS +
  LDA #22
  STA $0330,y
+
  LDA #{SFX_TWINKLE}
  JMP $F6BE
Ag_Light:
  LDY #15
-
  LDA $0620,y
  STA $0600,y
  DEY
  BPL -
  STY $18
  RTS

At_Grep:                        ; grep -r: cursors from both sides, low ones to jump over and high ones to stand under
  LDA $0510,x
  BNE .run
  INC $0510,x
  LDA #1
  STA $0468,x
  LDA #6
  JSR Ag_More
  STA {AG_N}
.run:
  LDA {AG_N}
  BNE +
  JSR Ag_Count
  BNE .rts
  JMP Ag_Done
+
  DEC $0468,x
  BNE .rts
  LDA #46
  JSR Ag_Beat
  DEC {AG_N}
  LDA #10
  JSR Ag_New
  BCS .rts
  STY $0F
  JSR Ag_Rnd
  LDY $0F
  AND #$10
  BEQ +
  LDA #30
+
  EOR #$FF
  SEC
  ADC #176                      ; 176 or 146
  STA $0378,y
  LDA {AG_RND}
  LSR
  LDA #24
  STA $0330,y
  LDA #1
  BCS +
  LDA #232
  STA $0330,y
  LDA #2
+
  JSR Ag_SubAim
  LDA #{SFX_GREP}
  JMP $F6BE
.rts:
  RTS
  warnpc $9101

; ---- sounds: ids $57 and up (hack/wire_sfx.asm passes them on). In RAM while the fight is on; called inside MM4's driver
incsrc ../hack/gen/agents_sfx.asm
bank $6C
org $8EC0
base $7900
Ags_Play:                       ; A = id
  SBC #$56                      ; (carry is clear: - $57)
  TAX
  LDA $7980,x                   ; where it is: low bytes, high bytes
  STA $C1
  LDA $7980+{AGS_COUNT},x
  STA $C2
  LDY #0
  LDA ($C1),y                   ; the driver takes it only if nothing more important plays
  CMP $CE
  BCC .rts
  STA Ags_Hold
  INY
  LDA ($C1),y
  BEQ .rts                      ; no channels: damaged, and the driver would never come back from it
  STA Ags_Hold+4
  LDX #4                        ; pulse 2's registers, or the triangle's and the noise's
  CMP #2
  BEQ +
  LDX #8
+
  STX $60D5
  LDX #$80                      ; one channel or two
  LDY #Ags_Hold+9
  CMP #12
  BNE +
  LDX #5
  LDY #Ags_Hold+13
+
  STX Ags_Hold+9
  STY $60D3
  LDY #2
  LDA ($C1),y
  STA Ags_Hold+3
  LDA $C1
  CLC
  ADC #3
  STA $60D1
  LDA $C2
  ADC #0
  STA $60D2
  LDA #Ags_Hold>>8
  STA $60D4
  LDY #Ags_Hold
  JSR $803A
  JMP $8129
.rts:
  RTS
Ags_Hold:                       ; priority, a rest of so many frames on these channels, end
  db 0,$02,$FF,0,0,$05,0,0,0,$80,0,0,0,$80
Ags_End:
base off
  warnpc $8F41
