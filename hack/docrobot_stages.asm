; Doc Robot's stage: Mega Man 3's four Doc Robot stages, complete, as four MM4 stages
; (tools/doc_mm3_stages.py -> hack/gen/docrobot_stages.asm; user, 2026-11-08):
;   stage 0 (Bright's, cut) Doc Needle, 4 (Ring's, cut) Doc Gemini, 5 (Dust's, cut) Doc Spark,
;   7 (Doc Robot's own slot) Doc Shadow, whose arena holds the Doc Robot fight.
; 2026-12-17 (user): Doc Robot's stage is Doc Shadow's alone; Plains_Start no longer redirects
; to stage 0 (and Doc Gemini and Doc Spark are gone since 2026-12-24: stage 4 is the data centre), so the chain hand-off below is unreachable (kept until the stage data is reclaimed).
; Formerly: choosing Doc Robot started stage 0. Entering a chain stage's end
; arena moves on to the next stage through MM4's own stage restart (state $11: the stage
; reloads at checkpoint $1F, no life lost). $60DB (battery RAM, free) = 1 once the chain has
; reached stage 7, so that start is not redirected again; the stage select clears it.
incsrc ../hack/gen/docrobot_stages.asm

bank $50
org $8500
DocChain_Tick:                  ; every frame (Plains_WaterTick); X free
  LDA $22
  CMP #7
  BNE +
  JMP Shadow_StageTick
+
  LDX #0
-
  LDA DocChain_Stage,x
  CMP $22
  BEQ .found
  DEX
  BPL -
  RTS
.found:
  LDA $2B
  AND #15
  CMP DocChain_Arena,x
  BNE .rts
  LDA $FC                       ; the door's pan has finished
  BNE .rts
  LDA $30                       ; standing or in the air
  CMP #2
  BCS .rts
  LDA DocChain_Stage+1,x
  STA $22
  CMP #7
  BNE +
  LDA #1
  STA $60DB
+
  LDA #0
  STA $1F
  STA $0134
  LDA #1
  STA $0133
  LDA #$11
  STA $30
.rts:
  RTS
DocChain_Stage:
  db {DOC_CHAIN_STAGES}
DocChain_Arena:
  db {DOC_CHAIN_ARENAS}
  warnpc $8800

; The original shutters span one metatile in each room. Use the camera's
; nametable parity, not Skull's hard-coded $B570 addresses.
Shadow_Open:
  LDA $22
  CMP #7
  BNE .done
  ; Open room boundaries swap sprite sets without a shutter (18->19, 22->23).
  LDA $F9
  CMP #18
  BEQ .done
  CMP #22
  BEQ .done
  LDA #1
  STA $60DD
  LDA #$2C
  JSR $F6BE
  LDA #$DE
  STA $60E4
  LDX #$33
  JMP Shadow_Shutter
.done:
  RTS

Shadow_Shutter:
  LDA $F9
  AND #1
  ASL
  ASL
  ORA #$22
  STA $60E5
  LDA #4
  STA $60E6
.row:
  LDA $19
  ORA $1A
  BEQ .write
  JSR Shadow_Frame
  JMP .row
.write:
  LDA $60E5
  STA $0780
  STA $0785
  LDA $60E4
  STA $0781
  ORA #$20
  STA $0786
  LDA #1
  STA $0782
  STA $0787
  LDA $A000,x
  STA $0783
  LDA $A100,x
  STA $0784
  LDA $A200,x
  STA $0788
  LDA $A300,x
  STA $0789
  LDA #$FF
  STA $078A
  STA $19
  JSR Shadow_Frame
  JSR Shadow_Frame
  JSR Shadow_Frame
  LDA $60E4
  CLC
  ADC #$40
  CPX #$FF
  BEQ +
  SEC
  LDA $60E4
  SBC #$40
+
  STA $60E4
  DEC $60E6
  BNE .row
  RTS
Shadow_Frame:
  TXA
  PHA
  LDA #0
  STA $9A
  JSR $FF1C
  INC $9A
  PLA
  TAX
  RTS

Shadow_StageTick:
  LDA $60DD
  BEQ .gate
  LDA $FC
  BNE .gate
  LDA #0
  STA $60DD
  STA $60E4
  LDX #$FF
  JSR Shadow_Shutter
.gate:
  LDA $F9
  CMP #15
  BNE .lava
  LDA $60DE
  CMP #4
  BEQ .lava
  LDA $0330
  CMP #222
  BCC .lava
  LDA #221
  STA $0330
.lava:
  LDA $0130
  BMI +
  RTS
+
  LDA $2B
  AND #15
  CMP #5
  BNE .light
  LDX #23
.scan:
  LDA $0300,x
  CMP #$49
  BNE +
  LDA $0510,x
  CMP #$4B
  BNE +
  LDA $04E0,x
  BNE .dark
+
  DEX
  CPX #8
  BCS .scan
.light:
  LDA $60E3
  BEQ .animate
  DEC $60E3
  JMP .fade
.dark:
  LDA $60E3
  CMP #16
  BCS .done
  INC $60E3
.fade:
  LDA $60E3
  AND #3
  BNE .done
  LDA $60E3
  ASL
  ASL
  STA $00
  LDX #15
-
  LDA $0620,x
  SEC
  SBC $00
  BCS +
  LDA #$0F
+
  STA $0600,x
  DEX
  BPL -
  STX $18
  RTS
.animate:
  INC $60E1
  LDA $60E1
  CMP Shadow_Lava+9
  BCC .done
  LDA #0
  STA $60E1
  LDA $60E2
  CLC
  ADC #3
  CMP #9
  BCC +
  LDA #0
+
  STA $60E2
  TAX
  LDY #5
-
  LDA Shadow_Lava,x
  STA $0600,y
  STA $0620,y
  INX
  INY
  CPY #8
  BNE -
  LDA #$FF
  STA $18
.done:
  RTS
  warnpc $87E0
