; After Dr. Cossack's fight (stage $0B, screen $13), in place of MM4's Dr. Wily walking in ("You betrayed me, Protoman!"): Wily, on his knees in one of
; Misery's bubbles, then the Doctor, who tells them how they were played and dares Mega Man to come (user, 2026-12-26). Kalinka's and Cossack's parts are MM4's.
; Pictures, tiles and text: tools/cossack_scene.py. The scene is object type $A5, which MM4 creates for Wily when Cossack has spoken ($3C:8A24);
; $0510 = 0 the director (unseen), 1 Wily, 2 the bubble, 3 the Doctor. The director: $0480 = step, $0468 = timer, $0498 = page, $04B0 = letter, $04C8 = column,
; $04E0 = where it is in the tiles; the others sit in slots $11-$13. Mega Man waits in state $0D (he stands, $04F8 = 0).
define CS_WILY 17
define CS_BUBBLE 18
define CS_DOC 19
define CS_TYPE $A5
define CS_X $68                 ; the Doctor on the floor, where MM4's Wily stood; Wily's bubble over his head (user, 2026-12-26)
define CS_FLOOR $A0
define CS_HIGH 95
bank $3A
org $85B3+{CS_TYPE}
  db $86
org $8683+{CS_TYPE}
  db Cs_Start
org $8753+{CS_TYPE}
  db Cs_Start>>8
bank $3F
org $DFFA+{CS_TYPE}
  db $87                        ; sprite bank

incsrc ../hack/gen/cossack_scene.asm
bank $86
org $A000
Cs_Start:
  LDA $0510,x
  BNE .rts
  LDA $0480,x
  ASL
  TAY
  LDA .steps,y
  STA $00
  LDA .steps+1,y
  STA $01
  JMP ($0000)
.rts:
  RTS
.steps:
  dw Cs_Init,Cs_Load,Cs_Down,Cs_Talk,Cs_Pause,Cs_Appear,Cs_Talk,Cs_Laugh,Cs_Leave,Cs_End
Cs_Next:                        ; Y = the next step's frames
  INC $0480,x
  TYA
  STA $0468,x
  RTS
Cs_Init:
  LDA #0
  STA $04F8
  STA $0498,x
  STA $04B0,x
  STA $04C8,x
  STA $04E0,x
  STA $04F8,x                   ; tiles: which page of 256 bytes
  STA $03D8,x
  STA $03F0,x
  LDA #$0D
  STA $30
  LDA $0528,x                   ; the director is not to be seen (its tile is not even loaded yet)
  ORA #2
  STA $0528,x
  LDA #{CS_A_NONE}
  JSR $F446
  LDY #50                       ; Cossack's machine is still exploding
  JMP Cs_Next
; the tiles, one a frame: number, 16 bytes; 0 = the end
Cs_Load:
  LDA $0468,x
  BEQ +
  DEC $0468,x
  RTS
+
  LDA $19                       ; the last one has not gone yet
  BNE .rts
  LDA #Cs_Tiles
  CLC
  ADC $04E0,x
  STA $00
  LDA #Cs_Tiles>>8
  ADC $04F8,x
  STA $01
  LDY #0
  LDA ($00),y
  BEQ .done
  STA $02
  LDA #0
  ASL $02                       ; x 16
  ROL
  ASL $02
  ROL
  ASL $02
  ROL
  ASL $02
  ROL
  ORA #$10
  STA $0780
  LDA $02
  STA $0781
  LDA #15
  STA $0782
  LDY #16
-
  LDA ($00),y
  STA $0782,y
  DEY
  BNE -
  LDA #$FF
  STA $0793
  STA $19
  LDA $04E0,x
  CLC
  ADC #17
  STA $04E0,x
  BCC .rts
  INC $04F8,x
.rts:
  RTS
.done:
  LDY #{CS_WILY}
  LDA #1
  JSR Cs_New
  LDY #{CS_BUBBLE}
  LDA #2
  JSR Cs_New
  LDA #{CS_A_WILY}
  LDY #{CS_WILY}
  JSR $F490
  LDA #{CS_A_BUBBLE}
  LDY #{CS_BUBBLE}
  JSR $F490
  LDA #{CS_X}
  STA $0330+{CS_BUBBLE}
  LDA #1
  STA $0378+{CS_BUBBLE}
  LDA #$2D
  JSR $F6BE
  LDY #0
  JMP Cs_Next
Cs_New:                         ; Y = slot, A = kind
  PHA
  JSR $FCCF
  LDA #{CS_A_NONE}
  JSR $F452
  PLA
  STA $0510,y
  LDA #{CS_TYPE}
  STA $0300,y
  LDA #0
  STA $0408,y
  STA $0318,y
  STA $0360,y
  STA $0588,y
  STA $0420,y
  LDA #$90
  STA $0528,y
  RTS
; Wily is where the bubble is; it drifts as Misery's do
Cs_Drift:
  LDA $95
  AND #7
  BNE Cs_Wily
  LDA $95
  AND #$20
  BEQ +
  INC $0378+{CS_BUBBLE}
  BNE Cs_Wily
+
  DEC $0378+{CS_BUBBLE}
Cs_Wily:
  LDA $0330+{CS_BUBBLE}
  SEC
  SBC #1
  STA $0330+{CS_WILY}
  LDA $0348+{CS_BUBBLE}
  STA $0348+{CS_WILY}
  LDA $0378+{CS_BUBBLE}
  SEC
  SBC #5
  BCS +
  LDA #0
+
  STA $0378+{CS_WILY}
  RTS
Cs_Down:
  LDA $0378+{CS_BUBBLE}
  CMP #{CS_HIGH}
  BCS +
  LDA $95                       ; 3 pixels in 4 frames
  AND #3
  BEQ Cs_Wily
  INC $0378+{CS_BUBBLE}
  BNE Cs_Wily
+
  LDA #{CS_A_SPEAK}
  LDY #{CS_WILY}
  JSR $F490
  LDY #0
  JMP Cs_Next
; a page of text: a letter a frame at $2844 and $2884, then the arrow until A or B; MM4's own way ($3C:891A)
Cs_Talk:
  JSR Cs_Drift
  LDA $19
  BNE .rts
  LDY $0498,x
  LDA Cs_PageL,y
  STA $00
  LDA Cs_PageH,y
  STA $01
  LDY $04B0,x
  LDA ($00),y
  CMP #$FD
  BEQ .line
  BCS .wait
  STA $0783
  INC $04B0,x
  LDA $04C8,x
  INC $04C8,x
  CLC
  ADC #$44
.put:                           ; one tile at $2800 + A
  STA $0781
  LDA #$28
  STA $0780
  LDA #0
  STA $0782
  LDA #$FF
  STA $0784
  STA $19
.rts:
  RTS
.line:
  INC $04B0,x
  LDA #$40
  STA $04C8,x
  RTS
.wait:                          ; $FF; $FE = wiped, the next page
  CMP #$FE
  BEQ .rts
  LDA $14
  AND #$C0
  BNE .wipe
  LDA $95
  AND #8
  BEQ +
  LDA #$2F
+
  STA $0783
  LDA #$AF
  BNE .put
.wipe:
  LDY #0                        ; both lines and the arrow
-
  LDA .blank,y
  STA $0780,y
  STA $079B,y
  INY
  CPY #27
  BNE -
  LDA #$84
  STA $079C
  LDY #4
-
  LDA .arrow,y
  STA $07B6,y
  DEY
  BPL -
  STY $19
  LDA #0
  STA $04B0,x
  STA $04C8,x
  INC $0498,x
  LDY $0498,x
  LDA Cs_Pose,y
  BMI .over
  BEQ .rts
  CPY #1                        ; Wily has said his: the Doctor comes
  BEQ .over
  CLC
  ADC #{CS_A_DOC1}-1
  LDY #{CS_DOC}
  CMP $0558,y
  BEQ .rts
  JMP $F490
.over:
  LDY #60
  JMP Cs_Next
.blank:
  db $28,$44,$17,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
.arrow:
  db $28,$AF,$00,$00,$FF
Cs_Pause:                       ; Wily's face goes down again
  JSR Cs_Drift
  DEC $0468,x
  LDA $0468,x
  CMP #40
  BNE +
  LDA #{CS_A_WILY}
  LDY #{CS_WILY}
  JSR $F490
+
  LDA $0468,x
  BNE .rts
  LDY #{CS_DOC}
  LDA #3
  JSR Cs_New
  LDA #{CS_A_DOC1}
  LDY #{CS_DOC}
  JSR $F490
  LDA #{CS_X}
  STA $0330+{CS_DOC}
  LDA #{CS_FLOOR}
  STA $0378+{CS_DOC}
  LDA #$24
  JSR $F6BE
  LDA #$07                      ; "Tyrant" (tools/mmu_menus.py)
  JSR $F6BC
  LDA #0
  STA $04E0,x
  LDY #0                        ; $0468: how many of his 32 lines are there
  JMP Cs_Next
.rts:
  RTS
; He comes as in Cave Story's scenes (ActNpc139, 40-41): from the head down, a line every two of its 50 frames a second, and shakes by a pixel;
; he goes (30-31) the same way back, from the feet up. His standing pose's tiles are written again with as many lines as there are.
Cs_Wipe:                        ; carry = a line more or less is due
  LDA $04E0,x
  CLC
  ADC #107                      ; 256 * 50 / 2 / 60
  STA $04E0,x
  RTS
Cs_Lines:                       ; A = line 0-31, its row is written with Y lines
  STY $04
  LSR
  LSR
  LSR
  STA $05
  ASL
  ADC $05
  STA $05                       ; three tiles a row
  LDA #3
  STA $06
  LDY #0                        ; place in the buffer
.tile:
  STY $07
  LDY $05
  LDA Cs_DocRows,y
  CMP #$FF
  BEQ .none
  CLC
  ADC #Cs_DocTiles
  STA $00
  LDA #0
  ADC #Cs_DocTiles>>8
  STA $01
  LDY #0
  LDA ($00),y
  PHA
  LSR
  LSR
  LSR
  LSR
  ORA #$10
  LDY $07
  STA $0780,y
  PLA
  ASL
  ASL
  ASL
  ASL
  STA $0781,y
  LDA #15
  STA $0782,y
  INC $00                       ; (behind the tile's number)
  BNE +
  INC $01
+
  LDA #0
  STA $02                       ; line in the tile
.byte:
  LDY $02
  CPY $04
  LDA #0
  BCS +
  LDA ($00),y
+
  LDY $07
  STA $0783,y
  LDA $02
  CMP $04
  LDA #0
  BCS +
  LDA $02
  ADC #8
  TAY
  LDA ($00),y
  LDY $07
+
  STA $078B,y
  INC $07
  INC $02
  LDA $02
  CMP #8
  BNE .byte
  LDA $07
  CLC
  ADC #11
  TAY
  STY $07
.none:
  LDY $07
  INC $05
  DEC $06
  BNE .tile
  LDA #$FF
  STA $0780,y
  STA $19
  LDA $0330+{CS_DOC}            ; the shake
  EOR #1
  STA $0330+{CS_DOC}
  RTS
Cs_Appear:
  JSR Cs_Drift
  JSR Cs_Wipe
  BCC .rts
  LDA $0468,x
  AND #7
  TAY
  INY
  LDA $0468,x
  JSR Cs_Lines
  INC $0468,x
  LDA $0468,x
  CMP #32
  BNE .rts
  LDA #{CS_X}
  STA $0330+{CS_DOC}
  LDY #0
  JMP Cs_Next
.rts:
  RTS
Cs_Laugh:
  JSR Cs_Drift
  LDY #{CS_DOC}
  LDA $0468,x
  CMP #59
  BNE +
  LDA #{CS_A_LAUGH}
  JSR $F490
+
  LDA $0468,x
  AND #15
  BNE +
  LDA #$2E
  JSR $F6BE
+
  DEC $0468,x
  BNE .rts
  LDA #{CS_A_DOC1}
  LDY #{CS_DOC}
  JSR $F490
  LDA #$24
  JSR $F6BE
  LDA #0
  STA $04C8,x                   ; frames since then, for the bubble
  LDY #32
  JMP Cs_Next
.rts:
  RTS
Cs_Leave:                       ; the bubble goes up and to the left, faster and faster (ActNpc066)
  JSR .up
  JSR Cs_Wipe
  BCC .rts
  LDA $0468,x
  BEQ .rts
  DEC $0468,x
  LDA $0468,x
  AND #7
  TAY
  LDA $0468,x
  JSR Cs_Lines
.rts:
  LDA $0468,x
  BNE +
  LDA $0378+{CS_BUBBLE}
  CMP #6
  BCS +
  LDA #0
  STA $0300+{CS_BUBBLE}
  STA $0300+{CS_WILY}
  STA $0300+{CS_DOC}
  LDY #50
  JMP Cs_Next
+
  RTS
.up:                            ; a pixel at first, then two, then three
  LDA $04C8,x
  CMP #60
  BCS +
  INC $04C8,x
+
  LSR
  LSR
  LSR
  LSR
  STA $00
  LDA $0378+{CS_BUBBLE}
  SEC
  SBC $00
  BCS +
  LDA #0
+
  STA $0378+{CS_BUBBLE}
  LDA $0330+{CS_BUBBLE}
  SEC
  SBC $00
  BCS +
  LDA #0
+
  STA $0330+{CS_BUBBLE}
  JMP Cs_Wily
Cs_End:                         ; as MM4 ends it ($3C:8A5B)
  DEC $0468,x
  BNE .rts
  LDA #$F0                      ; the music ends
  JSR $F6BC
  LDA #8
  STA $30
  LDA #1
  STA $0133
  LDA #0
  STA $0134
  STA $0300,x
.rts:
  RTS
Cs_CodeEnd:
  warnpc $A801
