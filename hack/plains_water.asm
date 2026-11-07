; Four background patterns, one coherent update through MM4's normal NMI queue.
; $60B0/B1 = waterfall tick/phase; $60B2 = horizontal palette pending (medley: target screen + 1);
; $60D6-$60D9 = the medley's palette cycles parked during a pan.
; All are below protected music RAM at $6100.
bank $50
org $8800
  JMP Plains_WaterTick
Plains_WaterTick:
  LDA $22
  CMP #3                        ; Mario's desert (stage 3): SMB3's animated ? blocks and
  BNE +                         ; quicksand (tools/mario_desert_reskin.py, Desert_Anim)
  JMP Desert_Anim
+
  LDA $22
  CMP #7
  BNE +
  JMP Plains_RestoreHorizontalPalette
+
  LDA $22
  CMP #2
  BNE .early
  JSR Plains_RestoreHorizontalPalette
  LDA $0130
  BPL .early
  LDA $2B
  AND #15
  CMP #3
  BCC .early
  CMP #5
  BCS .early
  STA $04
  LDA $19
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
  LDY $02
  LDA $04
  CMP #3
  BNE .room4
  LDA Plains_WaterTiles3,y
  JMP .dest
.room4:
  LDA Plains_WaterTiles4,y
.dest:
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

; Doc Robot's medley pan: park the room's palette cycles ($06F0-$06F3, bit 7 = running) in
; $60D6-$60D9 so they can't repaint the blacked-out palette while the outgoing excerpt is still
; on screen in the new excerpt's CHR (Mesen: Toad's rain cycle lit it in light blue).
Medley_ParkCycles:
  LDX #3
-
  LDA $06F0,x
  BPL .parked
  STA $60D6,x
  LDA #0
  STA $06F0,x
.parked:
  DEX
  BPL -
  RTS

Plains_RestoreHorizontalPalette:
  LDA $60B2
  BEQ .done
  LDA $FC
  BNE .done
  LDA $22                       ; Doc Robot's medley: $60B2 = target screen + 1
  CMP #7
  BNE +
  LDA $F9
  CLC
  ADC #1
  CMP $60B2
  BCS .medleyArrived
  JSR Medley_ParkCycles         ; still panning: keep the background black
  LDX #15
  LDA #$0F
-
  STA $0600,x
  DEX
  BPL -
  STA $0610
  LDA #$FF
  STA $18
  RTS
.medleyArrived:
  LDX #3                        ; the parked cycles run again
-
  LDA $60D6,x
  BEQ .unparked
  STA $06F0,x
  LDA #0
  STA $60D6,x
.unparked:
  DEX
  BPL -
+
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
  warnpc $8C00
