; Shovel Knight's name in Drill Man's place on the stage select and the boss intro.
; Stage select (bank $30 layout 0): DRILL / MAN share metatiles with the other names and
; the metatile table is full, so the two rows are rewritten through MM4's PPU queue
; ($0780) once the screen is drawn (after code_3982FF, the all-bosses check).
; Letters: A = $80 ... Z = $99, space $9A (MM4's font).

bank $3F
org Plains_FixedEnd             ; 8 bytes left before code_3FE261's RTS
Shovel_SelectStub:
  JSR $82FF                     ; code_3982FF (bank $39 is mapped)
  LDA #$16                      ; -> Shovel_SelectTramp
  JMP Quote_FarCall
  warnpc $E262                  ; (exact fit: ends at $E260)

bank $39
org $80B4                       ; stage select, after drawing: JSR code_3982FF
  JSR Shovel_SelectStub

bank $27
org Reward_BridgesEnd
Shovel_SelectTramp:
  LDA #$09
  JMP Quote_Bank49
  warnpc $C000

bank $49
org $881B                       ; Quote49_Table entry 9
  JMP Shovel_SelectNames
org Reward_CodeEnd
Shovel_SelectNames:
  TXA
  PHA
  LDX #$00
-
  LDA Shovel_NameQueue,x
  STA $0780,x
  INX
  CMP #$FF
  BNE -
  STA $19
  JSR $FF1C                     ; Next_Frame: the NMI writes the queue
  PLA
  TAX
  RTS
Shovel_NameQueue:               ; PPU address, count - 1, tiles
  db $23, $2D, $05, $92, $87, $8E, $95, $84, $8B   ; row 25, cols 13-18: SHOVEL
  db $23, $4D, $05, $8A, $8D, $88, $86, $87, $93   ; row 26, cols 13-18: KNIGHT
  db $FF
  warnpc $9E00

; Ending roll call (bank $1B, Drill Man's record at $8CEF, 40 bytes; lo/hi pointers $8E26/$8E2E):
; number line kept, SHOVEL KNIGHT at MM4's name position, credit YACHT CLUB.
bank $1B
org $8CEF
  db $21, $90, $04, $8D, $8E, $F9, $F1, $F6                 ; (MM4's number line)
  db $21, $D0, $0C, $92, $87, $8E, $95, $84, $8B, $9A, $8A, $8D, $88, $86, $87, $93   ; SHOVEL KNIGHT
  db $22, $10, $09, $98, $80, $82, $87, $93, $9A, $82, $8B, $94, $81   ; YACHT CLUB
  db $FF
  warnpc $8D18

; Boss intro (bank $39 text table, lo $94D9 / hi $94F1, entry 11 + stage): Drill Man's
; name entry 13 -> the old FLASH STOPPER record (entry 1, 16 bytes), unused since Phase 9
; replaced the weapon-get name line (rewards.asm, $398D72). Centred like MM4's names.
bank $39
org $93DF
  db $22, $49, $92, $87, $8E, $95, $84, $8B, $9A, $8A, $8D, $88, $86, $87, $93, $FF   ; SHOVEL KNIGHT
org $94E6                       ; entry 13, lo / hi
  db $DF
org $94FE
  db $93
