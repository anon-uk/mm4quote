; The way to the Doctor's island, once all four Cossack stages are done, in place of MM4's Dr. Wily in his saucer (user, 2026-12-26: "replace the wily ufo map
; transition"): the same stars and scrolling ($39:$90C7), but the Doctor rises through them, the red crystal beside him and Wily in the bubble over his head; he
; laughs, goes line by line as in the scene before (hack/cossack_scene.asm), and the bubble goes off to the island. Pictures: tools/cossack_scene.py.
; Slots as there: $11 Wily, $12 the bubble, $13 the Doctor, $14 the crystal; slot $10 (never drawn) has the numbers: $0498 how far they still have to rise,
; $04C8 frames, $04E0 the wipe, $0468 a count, $0480 = the bubble is on its own.
define DF 16
define DF_CRY 20
define DF_X 128
bank $39
org $90E2                       ; the stars' patterns are in, the screen is off: ours too
  JSR Df_Load39
org $910C
  LDA #3
  JSR Df_Far
  JMP $9127                     ; MM4: the loose stars, the picture comes up
org $914E
  LDA #6
  JSR Df_Far
  LDA #0
  STA $9A
  JMP $83E8                     ; the island
Df_Load39:
  LDA #0
  JSR Df_Far
  JMP $C373
Df_Far:                         ; bank $86 at $A000; A = 0 tiles, 3 start, 6 the scene
  STA $00
  LDA $F6
  PHA
  LDA #$86
  STA $F6
  JSR $FF37
  JSR Df_Go
  PLA
  STA $F6
  JMP $FF37
Df_End39:
  warnpc $9255                  ; $9254: MM4's loose stars move, used here
org $9660                       ; the loose stars' colours: palette 2
  db 2
org $9664
  db 2
org $9668
  db 2
org $966C
  db 2
org $9670
  db 2

bank $86
org Cs_CodeEnd
Df_Go:
  LDA $00
  BEQ Df_Load
  CMP #3
  BEQ Df_Start
  JMP Df_Scene
Df_Load:
  LDA $2002                     ; the star of the background ($1E, one dot): the island's art (tools/doctor_map.py) has all of MM4's page
  LDA #$01
  STA $2006
  LDA #$E0
  STA $2006
  LDY #0
-
  LDA Df_Star,y
  STA $2007
  INY
  CPY #16
  BNE -
  LDA #Cs_Tiles
  LDX #Cs_Tiles>>8
  JSR .list
  LDA #Cs_DocTiles              ; the Doctor whole
  LDX #Cs_DocTiles>>8
  JSR .list
  LDA #Ds_Tiles
  LDX #Ds_Tiles>>8
.list:                          ; number, 16 bytes; 0 = the end
  STA $00
  STX $01
.tile:
  LDY #0
  LDA ($00),y
  BEQ .rts
  PHA
  LDA $2002
  PLA
  PHA
  LSR
  LSR
  LSR
  LSR
  ORA #$10
  STA $2006
  PLA
  ASL
  ASL
  ASL
  ASL
  STA $2006
-
  INY
  LDA ($00),y
  STA $2007
  CPY #16
  BNE -
  LDA $00
  CLC
  ADC #17
  STA $00
  BCC .tile
  INC $01
  BNE .tile
.rts:
  RTS
Df_Star:
  db 0,0,0,0,0,0,0,0,0,0,0,0,0,$10,0,0
Df_Start:
  LDY #15
-
  LDA Ds_Pals,y
  STA $0630,y
  DEY
  BPL -
  LDX #{DF}
  LDA #0
  STA $0300
  STA $0300,x
  STA $0480,x
  STA $04C8,x
  STA $04E0,x
  LDA #176
  STA $0498,x
  LDY #{DF_CRY}
-
  TYA
  SEC
  SBC #16
  JSR Cs_New
  LDA Df_Anims-17,y
  JSR $F490
  LDA #{DF_X}
  STA $0330,y
  LDA #0
  STA $0348,y
  STA $0390,y
  LDA #$80                      ; at home on the screen, not in the stars that scroll
  STA $0528,y
  DEY
  CPY #{DF}
  BNE -
  LDA #{DF_X}+22
  STA $0330+{DF_CRY}
  JMP Df_Place
Df_Anims:
  db {CS_A_WILY},{CS_A_BUBBLE},{CS_A_DOC1},{CS_A_CRYSTAL}
; where they are: heights from $0498, and all but the Doctor drift
Df_Place:
  LDX #{DF}
  LDY #3
.one:
  STY $02
  LDA $04C8,x                   ; each a little later than the one before; Wily with his bubble
  LSR
  LSR
  LSR
  CLC
  ADC Df_Phase,y
  AND #15
  TAY
  LDA Df_Drift,y
  LDY $02
  CPY #2
  BNE +
  LDA #3
+
  CLC
  ADC Df_Y,y
  CLC
  ADC $0498,x
  BCC +                         ; still below the screen: MM4 deletes what is a screen further down
  LDA #255
+
  STA $0378+17,y
  DEY
  BPL .one
  RTS
Df_Y:                           ; less 3, the middle of the drift
  db 72,77,141,125
Df_Phase:
  db 0,0,0,6
Df_Drift:
  db 3,4,5,6,6,6,5,4,3,2,1,0,0,0,1,2
Df_Frame:
  LDX #{DF}
  INC $04C8,x
  LDA $0480,x
  BNE +
  JSR Df_Place
+
  LDA #$14                      ; behind the five loose stars in the sprite table
  STA $97
  JSR $FCE7
  LDX #{DF}
  RTS
Df_Scene:
  LDA #$07                      ; "Tyrant"
  JSR $F6BC
.rise:                          ; three pixels in four frames
  JSR Df_Frame
  LDA $04C8,x
  AND #3
  BEQ .rise
  DEC $0498,x
  BNE .rise
; the stars go by: MM4's own speeds, a little shorter
  LDA #176
  STA $45
.faster:
  LDA $48
  CMP #4
  BEQ +
  INC $46
  LDA $47
  CLC
  ADC $46
  STA $47
  LDA $48
  ADC #0
  STA $48
+
  JSR .stars
  DEC $45
  BNE .faster
.slower:
  LDA $47
  SEC
  SBC $46
  STA $47
  LDA $48
  SBC #0
  STA $48
  BCC .laugh
  DEC $46
  JSR .stars
  JMP .slower
.stars:
  LDA $49
  CLC
  ADC $47
  STA $49
  LDA $FC
  ADC $48
  STA $FC
  JSR $9254
  JMP Df_Frame
.laugh:
  LDX #{DF}
  LDA #{CS_A_LAUGH}
  LDY #{CS_DOC}
  JSR $F490
  LDA #{CS_A_SPEAK}
  LDY #{CS_WILY}
  JSR $F490
  LDA #112
  STA $0468,x
-
  LDA $0468,x
  AND #15
  BNE +
  LDA #$2E
  JSR $F6BE
+
  JSR Df_Frame
  DEC $0468,x
  BNE -
  LDA #{CS_A_WILY}
  LDY #{CS_WILY}
  JSR $F490
  LDA #{CS_A_DOC2}              ; his hand out: go
  LDY #{CS_DOC}
  JSR $F490
  LDA #40
  JSR .wait
  LDA #{CS_A_DOC1}
  LDY #{CS_DOC}
  JSR $F490
  LDA #$24
  JSR $F6BE
  LDX #{DF}
  LDA #32
  STA $0468,x
.wipe:
  JSR Df_Frame
  JSR Cs_Wipe
  BCC .wipe
  DEC $0468,x
  LDA $0468,x
  AND #7
  TAY
  LDA $0468,x
  JSR Cs_Lines
  LDA $0468,x
  CMP #16                       ; the crystal goes with him
  BNE +
  LDA #0
  STA $0300+{DF_CRY}
+
  LDA $0468,x
  BNE .wipe
  JSR Df_Frame                  ; (the last line goes out)
  LDA #0
  STA $0300+{CS_DOC}
  LDA #24
  JSR .wait
; the bubble, smaller and smaller, up to the right
  LDA #$2D
  JSR $F6BE
  LDX #{DF}
  LDA #0
  STA $0300+{CS_WILY}
  STA $0468,x
  INC $0480,x
.away:
  LDX #{DF}
  LDA $0468,x
  AND #15
  BNE +
  LDA $0468,x
  LSR
  LSR
  LSR
  LSR
  CLC
  ADC #{CS_A_FAR1}
  LDY #{CS_BUBBLE}
  JSR $F490
+
  INC $0330+{CS_BUBBLE}
  LDA $0468,x
  LSR
  BCC +
  DEC $0378+{CS_BUBBLE}
+
  JSR Df_Frame
  INC $0468,x
  LDA $0468,x
  CMP #64
  BNE .away
  LDA #0
  STA $0300+{CS_BUBBLE}
  LDA #50
  JSR .wait
  LDA #$F0
  JMP $F6BC
.wait:
  LDX #{DF}
  STA $0468,x
-
  JSR Df_Frame
  DEC $0468,x
  BNE -
  RTS
Df_End:
  warnpc $A801
