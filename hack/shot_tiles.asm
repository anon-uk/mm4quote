; The buster's shots in the new sheet's art (user, 2026-12-22: "change the buster shots and charged shot
; to the new sprites too"; tools/megaman_sheet.py). The full charge alone needs 56 tiles and the player's
; page has none left, so sprite tiles $40-$7F (CHR bank register R3, 1 KB unit 5) have seven copies in
; CHR-RAM units 16-22 (32 KB: tools/expand.py). In each, tiles that cannot be on the screen are replaced:
; the throwing arms (other weapons only) by the half charge, and in units 17-22 the teleport beam by one
; frame of the full charge. The NMI maps the copy the shot in flight needs, else unit 5.
; When somebody beams in or out during a full charge (Rush, Eddie, Mega Man) the beam keeps its tiles:
; the full charge then shows as the half charge: the same step + 64 in the lists of animations $20/$23.
; (Hiding it does not work: MM4 stops the animation of a hidden object, and the shot waits for its steps.)
define SHOT_CUR  $74A0          ; R3's unit now
define SHOT_X    $74A1
define SHOT_T20  $7450          ; the unit for each step of animation $20
define SHOT_T23  $7458          ; and $23
define SHOT_BANKS $FF37         ; Bank_Apply

bank $3A
org $8825                       ; the buster shot's code: LDA $0558,x / CMP #$20
  JSR $7306                     ; Shot_Ai
  NOP
  NOP
org $882C                       ; LDY $0540,x: the step its speed goes by
  JSR $7309                     ; Shot_Step

bank $49
org $9300
; --- copied to $7300; runs from there ---
Shot_Ram:
  JMP $7300+Shot_Nmi-Shot_Ram
  JMP $7300+Shot_Off-Shot_Ram
  JMP $7300+Shot_Ai-Shot_Ram
; Y = the step without the +64
  LDA $0540,x
  AND #$3F
  TAY
  RTS

Shot_Nmi:
  JSR $7F20                     ; Split_Nmi
  LDY #5
  LDA $EA                       ; screen off: patterns are being loaded
  BNE .map
  LDA #2                        ; a task still running: a slow frame, its sprites are not done
  CMP $80
  BEQ .rts
  CMP $84
  BEQ .rts
  CMP $88
  BEQ .rts
  CMP $8C
  BEQ .rts
  JSR $7100                     ; Page_Nmi (boss_pages.asm)
  LDY #5
  LDX #3
.slot:
  LDA $0300,x
  CMP #2
  BEQ .shot
  CMP #3                        ; one that bounced off
  BNE .next
.shot:
  LDA $0558,x
  CMP #$20
  BEQ .start
  CMP #$23
  BEQ .fly
  SEC
  SBC #$21
  CMP #2
  BCS .next
.half:
  LDY #24
.next:
  DEX
  BNE .slot
.map:
  CPY {SHOT_CUR}
  BEQ .rts
  STY {SHOT_CUR}
  LDA #3
  STA $8000
  STY $8001
  LDA $F2
  STA $8000
.rts:
  RTS
.start:
  LDA $0540,x
  CMP #64
  BCS .half
  TAY
  LDA {SHOT_T20},y
  TAY
  BNE .map
.fly:
  LDA $0540,x
  CMP #64
  BCS .half
  TAY
  LDA {SHOT_T23},y
  TAY
  BNE .map

; Screen_Off, after INC $EA (so the NMI leaves R3 alone): the loaders write unit 5
Shot_Off:                       ; (and unit 7 for R5: boss_pages.asm)
  LDA #5                        ; (only A may change)
  STA {SHOT_CUR}
  LDA #7
  STA $72FB                     ; PG_CUR
.again:
  LDA $92
  PHA
  LDA #3
  STA $8000
  LDA #5
  STA $8001
  STA $8000
  LDA #7
  STA $8001
  LDA $F2
  STA $8000
  PLA
  CMP $92                       ; an NMI in between may have put $8000 back: once more
  BEQ .done
  JSR {SHOT_BANKS}
  JMP $7300+.again-Shot_Ram
.done:
  LDA #0
  JMP $C36D                     ; STA $FE / STA $2001 / RTS

; X = the shot; returns LDA $0558,x / CMP #$20
Shot_Ai:
  LDA $0558,x
  CMP #$20
  BEQ .full
  CMP #$23
  BNE .rts
.full:
  STX {SHOT_X}
  LDY #$17
.object:                        ; a teleport beam: animation $13 or $32 of sprite bank $0D, $6D of bank $37
  LDA $0558,y
  CMP #$13
  BEQ .maybe
  CMP #$32
  BEQ .maybe
  CMP #$6D
  BEQ .maybe
.no:
  DEY
  BPL .object
  LDX {SHOT_X}
  LDA $0540,x
  AND #$3F
  STA $0540,x
  JMP $7300+.out-Shot_Ram
.maybe:
  LDX $0300,y
  BEQ .no
  LDA $DFFA,x                   ; sprite bank by type
  LDX $0558,y
  CPX #$6D
  BEQ +
  CMP #$0D
  BNE .no
  BEQ .beam
+
  CMP #$37
  BNE .no
.beam:
  LDX {SHOT_X}
  LDA $0540,x
  ORA #$40
  STA $0540,x
.out:
  LDX {SHOT_X}
  LDA $0558,x
  CMP #$20
.rts:
  RTS
Shot_RamEnd:                    ; (under $7450)
  warnpc $9450

; RESET (Quote_Reset49), screen and NMI off
Shot_Reset:
  LDX #0
-
  LDA Shot_Ram,x
  STA $7300,x
  LDA Shot_Ram+$100,x
  STA $7400,x
  INX
  BNE -
  LDA #5
  STA {SHOT_CUR}
  LDA $F6
  PHA
  LDA #$4B                      ; boss_pages.asm
  STA $F6
  JSR {SHOT_BANKS}
  LDX #0
-
  LDA Page_Ram,x
  STA $7100,x
  LDA Page_Ram+$100,x
  STA $7200,x
  INX
  BNE -
  STX $72F8                     ; PG_SLOT
  LDA #$FF
  STA $72F9                     ; PG_TYPE
  STA $72FA                     ; PG_STAGE
  LDA #7
  STA $72FB                     ; PG_CUR
  LDA #$54
  STA $F6
  JSR {SHOT_BANKS}
  JSR Shot_Load
  LDA #$85                      ; draw_fast.asm
  STA $F6
  JSR {SHOT_BANKS}
  LDX #0
-
  LDA $A000,x
  STA $6D00,x
  LDA $A100,x
  STA $6E00,x
  LDA $A200,x
  STA $6F00,x
  INX
  BNE -
  PLA
  STA $F6
  JSR {SHOT_BANKS}
  JMP $C421                     ; all sprites off (its loop is in the RAM just filled)
  warnpc $9500

incsrc ../hack/gen/megaman_shots.asm ; bank $54 $B600: Shot_Copies and the unit tables
org $BE00
Shot_Load:                      ; tiles $40-$7F of bank $00 into each copy, then what replaces some
  LDX #7
-
  LDA Shot_StartUnits,x
  CLC
  ADC #8                        ; units 24-30 (Balcony sky uses 8-23)
  STA {SHOT_T20},x
  DEX
  BPL -
  LDX #63
-
  LDA Shot_FlyUnits,x
  CLC
  ADC #8
  STA {SHOT_T23},x
  DEX
  BPL -
  LDA $F5
  PHA
  LDA #0
  STA $F5
  JSR {SHOT_BANKS}
  LDA #Shot_Copies
  STA $02
  LDA #Shot_Copies>>8
  STA $03
  LDX #24
.copy:
  LDA #3
  STA $8000
  STX $8001
  LDY #0
  LDA $2002
  LDA #$14
  STA $2006
  STY $2006
  STY $00
  LDA #$84
  STA $01
-
  LDA ($00),y
  STA $2007
  INY
  BNE -
  INC $01
  LDA $01
  CMP #$88
  BNE -
  LDA ($02),y                   ; how many tiles
  STA $04
  JSR .step
.tile:
  LDY #0
  STY $05
  LDA ($02),y                   ; slot from $40: the address is $1400 + 16 times that
  ASL
  ASL
  ASL
  ROL $05
  ASL
  ROL $05
  PHA
  LDA $05
  ORA #$14
  STA $2006
  PLA
  STA $2006
  JSR .step
  LDY #0
-
  LDA ($02),y
  STA $2007
  INY
  CPY #16
  BNE -
  TYA
  JSR .add
  DEC $04
  BNE .tile
  INX
  CPX #31                       ; 24 + tools/megaman_sheet.py COPIES
  BNE .copy
  LDA #3
  STA $8000
  LDA #5
  STA $8001
  LDA $F2
  STA $8000
  LDA #0
  STA $2006
  STA $2006
  PLA
  STA $F5
  JMP {SHOT_BANKS}
.step:
  LDA #1
.add:
  CLC
  ADC $02
  STA $02
  BCC +
  INC $03
+
  RTS
  warnpc $C000
