; Four background patterns, one coherent update through MM4's normal NMI queue.
; $60B0/B1 = waterfall tick/phase; $60B2 = horizontal palette pending.
; All are below protected music RAM at $6100.
bank $50
org $8800
  JMP Plains_WaterTick
Plains_WaterTick:
  LDA $D9                       ; the weapon-get screen: $22 is still the stage's, but its split and waterfalls must rest (they tore the background
  CMP #$14                      ; while Rush came in, 2026-12-26)
  BNE +
  RTS
+
  LDA $22
  CMP #14
  BNE +
  JMP Balcony_Tick
+
  CMP #6                        ; Mad Forest (stage 6): stairs and room transfers
  BNE +
  JMP MF_Tick50
+
  CMP #1                        ; Grasstown (stage 1): rain and water (grasstown_fx.asm)
  BNE +
  JMP Grass_Tick
+
  CMP #4                        ; the data centre (stage 4): lights, cables, fans (datacenter_anim.asm)
  BNE +
  JMP Dc_Bar                    ; the agents' energy, then Dc_Anim (agents.asm)
+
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
  LDA $0130
  BPL .early
  LDA $2B
  AND #15
  CMP #3
  BCC .early
  CMP #5
  BCS .early
  STA $04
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
  STX $18                       ; $FF
  LDA #0
  STA $60B2
.done:
  RTS
Plains_WaterCodeEnd:
  warnpc $8901                  ; grasstown_fx.asm starts at $8900
