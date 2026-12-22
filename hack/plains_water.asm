; Four background patterns, one coherent update through MM4's normal NMI queue.
; $60B0/B1 = waterfall tick/phase; $60B2 = horizontal palette pending.
; All are below protected music RAM at $6100.
bank $50
org $8800
  JMP Plains_WaterTick
Plains_WaterTick:
  LDA $22
  CMP #6                        ; Mad Forest (stage 6): stairs and room transfers
  BNE +
  JMP MF_Tick50
+
  LDA $22
  CMP #1                        ; Grasstown (stage 1): rain and water (grasstown_fx.asm)
  BNE +
  JMP Grass_Tick
+
  LDA $22
  CMP #3                        ; Mario's desert (stage 3): SMB3's animated ? blocks and
  BNE +                         ; quicksand (tools/mario_desert_reskin.py, Desert_Anim)
  JMP Desert_Anim
+
  JSR DocChain_Tick             ; Doc Robot's stage chain (hack/docrobot_stages.asm)
  LDA $22
  CMP #2
  BNE .early
  JSR Plains_RestoreHorizontalPalette
  JSR Plains_SplitTick           ; sky/ground pattern split (plains_split.asm)
  JSR Plains_Wind
  JSR Plains_Splash
  LDA $0130
  BPL .early
  LDA $2B
  AND #15
  ASL
  ASL
  STA $04
  TAY
  LDA Plains_WaterIds,y         ; the room's waterfall patterns, 0 = no waterfall
  BEQ .early
  LDA $19                       ; both PPU writers use $0780 (rows and columns)
  ORA $1A
  BNE .early
  INC $60B0
  LDA $60B0
  CMP #5
  BCC .early
  LDA #0
  STA $60B0
  LDA $60B1
  CLC
  ADC #1
  AND #7
  STA $60B1
  PHA
  ASL
  ASL
  ASL
  ASL
  ASL
  ASL
  STA $00
  PLA
  LSR
  LSR
  CLC
  ADC #$90
  STA $01
  LDA #0
  STA $02
  LDX #0
  JMP .tile
.early:
  RTS
.tile:
  LDA $04
  ORA $02
  TAY
  LDA Plains_WaterIds,y
  PHA
  LSR
  LSR
  LSR
  LSR
  STA $0780,x
  PLA
  ASL
  ASL
  ASL
  ASL
  STA $0781,x
  LDA #15
  STA $0782,x
  LDY #0
.copy:
  LDA ($00),y
  STA $0783,x
  INX
  INY
  CPY #16
  BNE .copy
  INX
  INX
  INX
  LDA $00
  CLC
  ADC #16
  STA $00
  BCC +
  INC $01
+
  INC $02
  LDA $02
  CMP #4
  BNE .tile
  LDA #$FF
  STA $0780,x
  STA $19
.done:
  RTS
Plains_WaterEnd:
  warnpc $8C00

Plains_RestoreHorizontalPalette:
  LDA $60B2
  BEQ .done
  LDA $FC
  BNE .done
  LDX #15
-
  LDA $0620,x
  STA $0600,x
  DEX
  BPL -
  LDA $0600
  STA $0610
  LDA #$FF
  STA $18
  LDA #0
  STA $60B2
.done:
  RTS
Plains_WaterCodeEnd:
  warnpc $8901                  ; grasstown_fx.asm starts at $8900

; Wind (our own idea for this stage): on the screens in Plains_WindOf a gust carries Mega Man while he is in the air.
; 256 frames a turn: 0-79 calm, 80-127 leaves drift slowly the way it will blow, 128-255 the gust, leaves fast.
; MM4's own push ($39 direction, $3A/$3B speed; Player_SurfaceEffects) moves him, so walls stop him as usual.
define WIND_T    $6052           ; battery RAM, free since Quote
define WIND_TURN $6053
define WIND_X    $6054
org $8A00
Plains_Wind:
  LDA $0130
  BPL .rts                      ; not in play
  LDY $0348
  CPY #23
  BCS .rts
  LDA Plains_WindOf,y
  BNE .on
  STA {WIND_T}                  ; the first windy screen starts calm
  STA {WIND_TURN}
.rts:
  RTS
.on:
  INC {WIND_T}
  BNE +
  INC {WIND_TURN}
+
  CMP #3
  BNE +
  LDA {WIND_TURN}
  AND #1
  CLC
  ADC #1                        ; right, then left
+
  STA $04
  LDA {WIND_T}
  CMP #80
  BCC .rts
  LDY #1                        ; two slow leaves
  LDX #1
  CMP #128
  BCC .leaves
  LDA $30
  CMP #1                        ; in the air (jumping, falling)
  BNE +
  LDA $04
  STA $39
  LDA #$C0                      ; 0.75 px a frame
  STA $3A
  LDA #0
  STA $3B
+
  LDY #3                        ; four fast ones
  LDX #4
.leaves:
  STX $05
  LDA $04
  LSR                           ; carry: right
  LDA {WIND_X}
  BCS .right
  SBC $05                       ; (carry clear: one more)
  JMP .moved
.right:
  CLC
  ADC $05
.moved:
  STA {WIND_X}
  LDX $97
  BEQ .rts                      ; OAM full
.leaf:
  TYA
  LSR
  ROR
  ROR                           ; leaf * 64 (rows of the screen apart sideways)
  CLC
  ADC {WIND_X}
  STA $0203,x
  LSR
  LSR
  LSR
  AND #15
  CMP #8
  BCC +
  EOR #15                       ; down and up again
+
  ASL
  ADC Plains_LeafY,y
  STA $0200,x
  LDA #{PLAINS_LEAF}
  STA $0201,x
  LDA #3
  STA $0202,x
  INX
  INX
  INX
  INX
  BEQ .full
  DEY
  BPL .leaf
.full:
  STX $97
  RTS
Plains_LeafY:
  db 56, 120, 88, 152
Plains_WindEnd:
  warnpc $8BC1

; Splash. MM4 marks water entry and exit with an object of type $6F in slot 5 ($3F:F14B), but Doc Robot's weapons took over
; type $6F, so every pool in the ROM made one of his shots instead. Type $5B (Drill Man's dirt machine, only on his old map) now
; does the splash everywhere, as in MM4. Stage 2 has its own sprite patterns, so there it hides itself and Plains_Splash draws.
bank $3F
org $F14B
  LDA #$5B
bank $3A
org $860E                       ; $85B3+$5B: AI bank
  db $5C
org $86DE                       ; $8683+$5B: entry
  db Splash_AI
org $87AE
  db Splash_AI>>8
bank $3F
org $E055                       ; $DFFA+$5B: sprite bank, as MM4's $6F
  db $0D
bank $5C
org $BF80
Splash_AI:
  LDA $013E                     ; MM4's own ($3D:AFB0): it stays at the surface
  STA $0378,x
  LDA $22
  CMP #2
  BNE +
  LDA #$04
  STA $0528,x                   ; not drawn, not culled
+
  RTS
  warnpc $C000

bank $50
org $8400
Plains_Splash:                  ; four drops, 20 frames, in Mega Man's colours
  LDA $0305
  CMP #$5B
  BNE .rts
  INC $046D
  LDA $046D
  CMP #20
  BCC +
  LDA #0
  STA $0305
.rts:
  RTS
+
  LSR
  STA $05                       ; how far apart
  LSR
  STA $06                       ; 0-4: how high
  LDA $0335
  SEC
  SBC $FC
  STA $04
  LDA $034D
  SBC $F9
  BNE .rts                      ; off screen
  LDY #3
  LDX $97
  BEQ .rts
.drop:
  STY $07
  LDA $05
  CPY #2
  BCC +
  LSR                           ; the inner pair rises steeply
+
  CLC
  ADC #2
  STA $08
  TYA
  LSR
  LDA $04
  BCS .right
  SBC $08
  JMP +
.right:
  ADC $08
+
  SEC
  SBC #4
  STA $0203,x
  TYA
  LSR
  TAY
  LDA Plains_SplashRow,y
  CLC
  ADC $06
  TAY
  LDA $037D
  SEC
  SBC Plains_SplashUp,y
  STA $0200,x
  LDA #{PLAINS_DROP}
  STA $0201,x
  LDA #0
  STA $0202,x
  LDY $07
  INX
  INX
  INX
  INX
  BEQ .full
  DEY
  BPL .drop
.full:
  STX $97
  RTS
Plains_SplashRow:
  db 0, 5
Plains_SplashUp:
  db 5, 9, 11, 9, 5
  db 8, 15, 19, 17, 11
  warnpc $8501
