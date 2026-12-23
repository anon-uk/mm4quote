; Last Battle: Ballos's theme (stage 15; user, 2026-12-23). The fight asks for MM4's track $45 as before; Running_Init
; gives it this song's header instead, so it starts, carries through the four phases, stops and restarts as track $45 did.
; The song (tools/last_battle.py) is spread over pieces of several banks. Its addresses run from $C000 in one line; a
; piece differs from them by whole pages: Final_EndLo/Hi (where each piece ends), Final_Bank, Final_Delta (pages).
; Included by hack/gen/last_battle.asm: bank $1F after the header and those tables, in the old data of tracks $08/$09.
; $60B3 = {FINAL_SONG}.

; from Running_Init (X = 0, $22 any stage). Carry set: leave the header as it is now (stage 8 and up)
Final_Pick:
  LDA $22
  CMP #15
  BNE .other
  LDA $C2
  CMP #$D6                      ; track $45's header, $D6A3
  BNE .done
  LDA $C1
  CMP #$A3
  BNE .done
  LDA #Final_Header
  STA $C1
  LDA #Final_Header>>8
  STA $C2
  LDX #{FINAL_SONG}
.done:
  SEC
  RTS
.other:
  CMP #8
  RTS

; from Fortress_Read: the song's address is hi on the stack, lo in $C1. Keeps X
Final_Read:
  TXA
  PHA
  TSX
  LDA $0102,x
  STA $C2
  LDX #$FF
.find:
  INX
  LDA $C1
  CMP Final_EndLo,x
  LDA $C2
  SBC Final_EndHi,x
  BCS .find
  LDA #7
  STA $8000
  LDY Final_Bank,x
  LDA $C2
  CLC
  ADC Final_Delta,x
  STA $C2
  PLA
  TAX
  LDA $C2                       ; the page in the $A000-$BFFF window
  JMP Final_Map
  warnpc $AB91                  ; Hero's End's header (tools/heros_end.py)
