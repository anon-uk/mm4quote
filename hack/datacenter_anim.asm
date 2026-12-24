; The data centre's moving background (stage 4): tools/datacenter_art.py draws four pictures of every moving block,
; tools/datacenter_stage.py puts their tiles at the end of the background set. Here up to 8 tiles a frame go to CHR-RAM
; through MM4's own queue; when an area's lists are through, the picture is held for that area's Dc_AnimWait.
; $60B0 = frames left, $60B1 = picture * 16 + place in the list (both the waterfalls' in stage 2).
bank $50
org $8F3F
Dc_Anim:
  LDA $0130                     ; the energy bar is shown: no menu, no loading
  BPL .rts
  LDA $60B0
  BEQ .go
  DEC $60B0
.rts:
  RTS
.go:
  LDA $19                       ; the queue is in use (scrolling, the agents' prompt and lightning): next frame
  ORA $1A
  BNE .rts
  LDY $2B
  CPY #10
  BCS .rts
  LDA $60B1
  AND #15
  CLC
  ADC Dc_AnimRoom,y
  TAX
  LDA Dc_AnimCount,x
  BNE .send
  LDA Dc_AnimWait,y             ; list is through: next picture
  STA $60B0
  LDA $60B1
  AND #$30
  CLC
  ADC #$10
  AND #$30
  STA $60B1
  RTS
.send:
  STA $02                       ; bytes
  LDA $60B1
  LSR
  LSR
  LSR
  LSR
  AND #3
  TAY
  LDA Dc_AnimFromLo,y           ; where: the picture's first tile + the list's
  CLC
  ADC Dc_AnimLo,x
  STA $00
  LDA Dc_AnimFromHi,y
  ADC Dc_AnimHi,x
  STA $01
  LDA Dc_AnimLo,x               ; the first moving tile's place in CHR-RAM (page 0) + the list's
  CLC
  ADC #{DC_MOVE_LO}
  STA $0781
  LDA Dc_AnimHi,x
  ADC #{DC_MOVE_HI}
  STA $0780
  INC $60B1
  LDA $F6
  PHA
  LDA Dc_AnimBank,y
  STA $F6
  JSR $FF37
  LDY #0
.copy:
  LDA ($00),y
  STA $0783,y
  INY
  CPY $02
  BNE .copy
  LDA #$FF
  STA $0783,y
  DEY
  STY $0782
  STA $19
  PLA
  STA $F6
  JMP $FF37
  warnpc $9001
org $9967
incsrc ../hack/gen/datacenter_anim.asm
Dc_AnimEnd:
  warnpc $9A01
