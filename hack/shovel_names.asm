; Shovel Knight's name in Drill Man's place on the stage select and the boss intro.
; Stage select (bank $30 layout 0): DRILL / MAN share metatiles with the other names and
; the metatile table is full, so the two rows are rewritten through MM4's PPU queue
; ($0780) once the screen is drawn (after code_3982FF, the all-bosses check).
; Letters: A = $80 ... Z = $99, space $9A (MM4's font).
; Four bosses (user, 2026-10-30): Bright, Ring, Dust and Dive Man are cut. They count as
; beaten ($A9 bits $71, set before the stage select draws), so MM4 blanks their portraits,
; drops their overlay sprites and opens the fortress after the other four; their grid
; slots are not selectable. The portrait: tools/shovel_select.py, hack/gen/shovel_select.asm.
define CUT_BOSSES $71           ; Bright 0, Ring 4, Dust 5, Dive 6

bank $3F
org Plains_FixedEnd             ; 8 bytes left before code_3FE261's RTS
Shovel_SelectStub:
  JSR $82FF                     ; code_3982FF (bank $39 is mapped)
  LDA #$16                      ; -> Shovel_SelectTramp
  JMP Quote_FarCall
  warnpc $E262                  ; (exact fit: ends at $E260)

bank $39
org $80A5                       ; stage select: JSR code_398495 (draw)
  JSR Shovel_SelectPre
org $80B4                       ; stage select, after drawing: JSR code_3982FF
  JSR Shovel_SelectStub
org $8870                       ; grid slot -> stage: the cut bosses' slots do nothing ($80)
  db $80, $80
org $8875
  db $80
org $8878
  db $80
org $8C41                       ; Drill Man's overlay list (lo / hi) -> Shovel Knight's horns
  db Shovel_Overlay
org $8C49
  db Shovel_Overlay>>8
; free: MM4's weapon-name records 2-8 ($93EF-$9456), unused since Phase 9's reward text
; $93EF: Shovel_Overlay (hack/gen/shovel_select.asm)
org $9400
Shovel_SelectPre:
  LDA $A9
  ORA #{CUT_BOSSES}
  STA $A9
  JMP $8495                     ; code_398495
; boss intro: the boss object (slot 0, MM4 type $81) is type $DF for stage 2, drawn from
; sprite bank $53 with Shovel Knight's pose (tools/shovel_intro.py)
Shovel_IntroType:
  LDA #$81
  LDY $22
  CPY #$02
  BNE +
  LDA #$DF
+
  STA $0300
  RTS
  warnpc $9457
org $9009                       ; intro: LDA #$81 / STA $0300
  JSR Shovel_IntroType
  NOP
  NOP
incsrc ../hack/gen/shovel_intro.asm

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
  LDA $A9
  AND #$04
  BEQ +
  JMP .names                    ; Shovel Knight beaten: MM4 has blanked the frame
+
  JSR $C369                     ; screen off (the NMI leaves the PPU alone)
  LDA $2002
  LDX #$00                      ; 16 portrait tiles -> background pattern table
.bg:
  LDA Shovel_PortraitIds,x
  JSR Shovel_TileAddr
  TXA
  PHA
  ASL
  ASL
  ASL
  ASL
  TAY
  LDX #$10
-
  LDA Shovel_PortraitBG,y
  STA $2007
  INY
  DEX
  BNE -
  PLA
  TAX
  INX
  CPX #$10
  BNE .bg
  LDY #$00                      ; overlay tiles -> sprite pattern table $1000, ids $22+
  LDX #$22
.spr:
  TXA                           ; $1000 + id * 16

  LSR
  LSR
  LSR
  LSR
  ORA #$10
  STA $2006
  TXA
  ASL
  ASL
  ASL
  ASL
  STA $2006
  LDA #$10
  STA $00
-
  LDA Shovel_PortraitSpr,y
  STA $2007
  INY
  DEC $00
  BNE -
  INX
  CPY #{SHOVEL_SPRBYTES}
  BNE .spr
  LDY #$00                      ; nametable: rows 20-23, columns 14-17
.row:
  LDA Shovel_RowHi,y
  STA $2006
  LDA Shovel_RowLo,y
  STA $2006
  TYA
  ASL
  ASL
  TAX
  LDA Shovel_PortraitIds,x
  STA $2007
  LDA Shovel_PortraitIds+1,x
  STA $2007
  LDA Shovel_PortraitIds+2,x
  STA $2007
  LDA Shovel_PortraitIds+3,x
  STA $2007
  INY
  CPY #$04
  BNE .row
  LDA #$23                      ; centre logo's attribute quadrants: palette 3 -> 1
  STA $2006
  LDA #$DB
  STA $2006
  LDA #$44
  STA $2007
  LDA #$11
  STA $2007
  JSR $C373                     ; screen on
.names:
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
; A = background tile id -> PPU address id * 16 ($0000 table)
Shovel_TileAddr:
  PHA
  LSR
  LSR
  LSR
  LSR
  STA $2006
  PLA
  ASL
  ASL
  ASL
  ASL
  STA $2006
  RTS
Shovel_RowHi:
  db $22, $22, $22, $22
Shovel_RowLo:
  db $8E, $AE, $CE, $EE
Shovel_NameQueue:               ; PPU address, count - 1, tiles
  db $23, $2D, $05, $92, $87, $8E, $95, $84, $8B   ; row 25, cols 13-18: SHOVEL
  db $23, $4D, $05, $8A, $8D, $88, $86, $87, $93   ; row 26, cols 13-18: KNIGHT
; the cut bosses' names (blank tile $10, cols as MM4's name cells)
  db $21, $23, $05, $10, $10, $10, $10, $10, $10   ; Ring (rows 9-10, cols 3-8)
  db $21, $43, $05, $10, $10, $10, $10, $10, $10
  db $21, $2D, $05, $10, $10, $10, $10, $10, $10   ; Dive (cols 13-18)
  db $21, $4D, $05, $10, $10, $10, $10, $10, $10
  db $22, $37, $05, $10, $10, $10, $10, $10, $10   ; Bright (rows 17-18, cols 23-28)
  db $22, $57, $05, $10, $10, $10, $10, $10, $10
  db $23, $37, $05, $10, $10, $10, $10, $10, $10   ; Dust (rows 25-26, cols 23-28)
  db $23, $57, $05, $10, $10, $10, $10, $10, $10
  db $FF
incsrc ../hack/gen/shovel_select.asm   ; (last in bank $49: it switches to bank $39)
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
