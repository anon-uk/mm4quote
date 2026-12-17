; Doc Robot's stage: Mega Man 3's four Doc Robot stages, complete, as four MM4 stages
; (tools/doc_mm3_stages.py -> hack/gen/docrobot_stages.asm; user, 2026-11-08):
;   stage 0 (Bright's, cut) Doc Needle, 4 (Ring's, cut) Doc Gemini, 5 (Dust's, cut) Doc Spark,
;   7 (Doc Robot's own slot) Doc Shadow, whose arena holds the Doc Robot fight.
; 2026-12-17 (user): Doc Robot's stage is Doc Shadow's alone; Plains_Start no longer redirects
; to stage 0, so the chain hand-off below is unreachable (kept until the stage data is reclaimed).
; Formerly: choosing Doc Robot started stage 0. Entering a chain stage's end
; arena moves on to the next stage through MM4's own stage restart (state $11: the stage
; reloads at checkpoint $1F, no life lost). $60DB (battery RAM, free) = 1 once the chain has
; reached stage 7, so that start is not redirected again; the stage select clears it.
incsrc ../hack/gen/docrobot_stages.asm

bank $50
org $8500
DocChain_Tick:                  ; every frame (Plains_WaterTick); X free
  LDX #2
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

