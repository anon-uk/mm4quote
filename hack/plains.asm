; Plains of Passage: Shovel Knight's first stage as Drill Man's stage (docs/PLAINS_STAGE.md).
; Data: hack/gen/plains_data.asm (tools/drill_reskin.py). The stage has two background tile
; sets, outdoor and cave, each with its own stage-data bank (metatiles, blocks, screens):
; bank $22 for outdoor rooms, {PLAINS_CAVEBANK} for the cave rooms. The shared tables
; (rooms, enemies, palettes, doors) are the same in both (tools/plains_post.py).
; * MM4's bank switch maps bank $22 as stage data; in a cave room it maps the cave bank.
; * A vertical transition between an outdoor and a cave room goes through black: the
;   background palette blacks out, the screen is off for the 4 KB tile upload, the scroll
;   runs with the background dark and the new room's palette comes back at the end.

incsrc ../hack/gen/plains_data.asm

define Bank_Apply  $FF37         ; code_3FFF37: map $F5 at $8000, $F6 at $A000
define Room_Pal    $CEE1         ; code_3ECEE1: a room's palette and transition setup
define Next_Frame  $FF1C         ; code_3FFF1C
define Screen_Off  $C369         ; code_3EC369 (NMI leaves the PPU alone while $EA != 0)
define Screen_On   $C373
define Stage_Init2 $C457         ; code_3EC457

; --- fixed bank $3F: 83 bytes of unreferenced code at $E20E (after code_3FE20C's RTS) ----
bank $3F
org $E20E
; Bank_Apply, instead of LDA $F6 / STA $F4: the $A000 bank, the cave bank for stage 2's cave
; rooms. Out: A = the bank (written to the MMC3 next), $F4 = its shadow.
Plains_DataBank:
  LDA $F6
  CMP #$22
  BNE .set
  LDA $22
  CMP #$02
  BNE .d22
  LDA $2B
  AND #$0F
  SEC
  SBC #{PLAINS_CAVE0}
  CMP #{PLAINS_NCAVE}
  BCS .d22
  LDA #{PLAINS_CAVEBANK}
  BNE .set
.d22:
  LDA #$22
.set:
  STA $F4
  RTS

; call routine A of bank $50 (mapped at $8000), the caller's $8000 bank back after
Plains_Far:
  TAY
  LDA $F5
  PHA
  LDA #$50
  STA $F5
  JSR {Bank_Apply}
  TYA
  JSR $8000
  PLA
  STA $F5
  JMP {Bank_Apply}

Plains_TransStub:               ; vertical transition start (was JSR code_3ECEE1)
  LDA #$00
  JMP Plains_Far
Plains_EndStub:                 ; vertical transition end (was LDA $2B / AND #$20)
  LDA #$01
  JSR Plains_Far
  LDA $2B
  AND #$20
  RTS
Plains_StartStub:               ; stage (re)start: draw from the outdoor bank (checkpoints are
  LDA #$00                      ; outdoors); MM4 sets the room ($2B) after drawing
  STA $2B
  JMP {Stage_Init2}
Plains_FixedEnd:
  warnpc $E262                  ; (code_3FE261's RTS stays)

org $FF4E                       ; Bank_Apply: LDA $F6 / STA $F4
  JSR Plains_DataBank
  NOP
bank $3E
org $CDE3                       ; vertical transition: JSR code_3ECEE1
  JSR Plains_TransStub
org $CE7B                       ; transition done: LDA $2B / AND #$20
  JSR Plains_EndStub
  NOP
org $C541                       ; stage start / restart: JSR code_3EC457
  JSR Plains_StartStub

; --- bank $50: the transitions ----------------------------------------------------------
bank $50
org $8000
  CMP #$00
  BEQ Plains_Trans
  JMP Plains_End

; A vertical transition starts: MM4's room palette, then if the tile set changes (the
; palette's first colour tells them apart: $30 outdoor, $2C cave), black, the new tiles.
Plains_Trans:
  LDA $22
  CMP #$02
  BEQ +
  JMP {Room_Pal}
+
  LDA $0621
  PHA
  JSR {Room_Pal}
  PLA
  CMP $0621
  BEQ .rts
  LDX #$0F                      ; background black ($0620 keeps the new room's palette)
  LDA #$0F
-
  STA $0600,x
  DEX
  BPL -
  STA $0610
  LDA #$FF
  STA $18
  JSR {Next_Frame}
  JSR {Screen_Off}
  LDA $F6
  PHA
  LDA #{PLAINS_CHRBANK}         ; the tile bank at $A000: outdoor tiles $A000, cave $B000
  STA $F6
  JSR {Bank_Apply}
  LDA $2002
  LDA #$00
  STA $2006
  STA $2006
  STA $00
  LDA #$A0                      ; outdoor tiles
  LDY $0621
  CPY #$2C
  BNE +
  LDA #$B0                      ; cave tiles
+
  STA $01
  LDX #$10
  LDY #$00
-
  LDA ($00),y
  STA $2007
  INY
  BNE -
  INC $01
  DEX
  BNE -
  PLA
  STA $F6
  JSR {Bank_Apply}
  JSR {Screen_On}
.rts:
  RTS

; the transition is over: the new room's palette back
Plains_End:
  LDA $22
  CMP #$02
  BNE .rts
  LDA $0601
  CMP #$0F
  BNE .rts
  LDA $0621
  CMP #$0F
  BEQ .rts
  LDX #$0F
-
  LDA $0620,x
  STA $0600,x
  DEX
  BPL -
  LDA $0600
  STA $0610
  LDA #$FF
  STA $18
.rts:
  RTS
  warnpc $9000

; The native menu reloads stage + $20, whose stage-2 descriptor restores outdoor
; patterns. Only the cave needs an extra upload after the menu's borrowed tiles
; have been restored. Rendering is still off; leave all sprite patterns alone.
bank $47
org Quote_MenuCodeEnd
Plains_MenuRestore:
  LDA $22
  CMP #$02
  BNE .rts
  LDA $2B
  AND #$0F
  SEC
  SBC #{PLAINS_CAVE0}
  CMP #{PLAINS_NCAVE}
  BCS .rts
  TXA
  PHA
  LDA $F6
  PHA
  LDA #{PLAINS_CHRBANK}
  STA $F6
  JSR {Bank_Apply}
  LDA $2002
  LDA #$00
  STA $2006
  STA $2006
  STA $00
  LDA #$B0
  STA $01
  LDX #$08
  JSR Menu_Copy
  PLA
  STA $F6
  JSR {Bank_Apply}
  PLA
  TAX
.rts:
  RTS
  warnpc $9000
