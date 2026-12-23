; Plains sky/ground pattern split (2026-12-17; user: "the clouds do not match").
; Outdoor Plains rooms show the kit's 256-px cloud layer behind 128-px pines: more than the
; 256 background patterns MM4 has. tools/plains_runtime_art.py packs each outdoor room into
; a sky set (metatile rows above Plains_SplitRow; CHR banks $73-$77) and a ground set (rows
; below; banks $6E-$72); the split row's patterns are the same IDs in both.
; CHR-RAM is 32 KB (NES 2.0 header, tools/expand.py): ground in 1 KB banks 0-3 (MM4's own
; R0/R1 = 0/2), sky in banks 8-11. Each frame the NMI maps the sky set; an MMC3 IRQ inside
; the split row maps the ground set. Index 90 of $F0 = "split on" (Split_Nmi).
; MMC3 bank-select writes: the handlers put $8000 back from $F2; Bank_Apply writes $F2 before
; $8000, and the sound path now keeps $F2 current (exp.asm Split_Sound6), so no interrupt
; lands between a select and its data write with $F2 stale.
define SPLIT_CUR  $7FF0         ; R0 bank mapped now ($FF = unknown)
define SPLIT_LIVE $7FF1         ; frames the split stays on without Plains_SplitTick
define SPLIT_LOCK $7FF2         ; nonzero: Plains_LoadRoomCHR owns R0/R1
define RAIN_BANK  $7FF3         ; Grasstown: R0 bank of the current rain step (grasstown_fx.asm)
define RAIN_LIVE  $7FF4         ; Grasstown: NMIs left that map it
define SHOT_NMI   $7300         ; shot_tiles.asm's save RAM code: the NMI's part,
define SHOT_OFF   $7303         ; Screen_Off's
define SPLIT_IDX  90            ; $F0 value meaning "split on"

bank $3E
org $C369                       ; Screen_Off: INC $EA / LDA #0 / STA $FE ... -> Split_ScreenOff
  JMP $7F00+Split_ScreenOff-Split_Irq
org $C0E1                       ; NMI: LDX $5D / LDA $C318,x / STA $9C / LDA $C324,x / STA $9D
  JSR {SHOT_NMI}                ; shot_tiles.asm: first $7F20, Split_Nmi (save RAM copy of the code below)
  JMP $C0ED                     ; (was 9 NOPs; $C0E7-$C0EC: weapons_mm.asm Wpn_MarioTramp)

org $D000                       ; replaces LDA $05 / LSR before the attribute branch
  JSR $7F00+Plains_ColumnPalette-Split_Irq

bank $49
org $881E                       ; Quote49_Table entry 10
  JMP Quote_Reset49
org $9A00
; --- copied to $7F00-$7FBF; runs from there ---
; IRQ (index SPLIT_IDX): inside the split row, the ground set
Split_Irq:                      ; $7F00
  LDA #0
  STA $8000
  STA $8001                     ; R0 = bank 0
  STA {SPLIT_CUR}
  LDA #1
  STA $8000
  LDA #2
  STA $8001                     ; R1 = bank 2
  LDA $F2
  STA $8000
  JMP $C30E                     ; MM4: IRQ off, registers back, RTI
  warnpc $9A20
org $9A20
; NMI, in place of MM4's handler lookup (X, A, Y free): the frame's IRQ handler and the
; patterns its top half uses
Split_Nmi:                      ; $7F20
  LDX $5D
  CPX #{SPLIT_IDX}
  BNE .native
  LDA {SPLIT_LIVE}
  BEQ .lapsed
  DEC {SPLIT_LIVE}
  LDA #$00                      ; Split_Irq = $7F00
  STA $9C
  LDA #$7F
  STA $9D
  LDA #8
  LDX #10
  BNE .map
.lapsed:
  LDX #0                        ; MM4's handler 0: IRQ off
.native:
  LDA $C318,x
  STA $9C
  LDA $C324,x
  STA $9D
  LDX #2
  LDA {RAIN_LIVE}
  BEQ +
  DEC {RAIN_LIVE}
  LDA {RAIN_BANK}               ; Grasstown rain step (grasstown_fx.asm)
  BNE .map
+
  LDA #0
.map:
  LDY {SPLIT_LOCK}
  BNE .rts
  CMP {SPLIT_CUR}
  BEQ .rts
  STA {SPLIT_CUR}
  LDY #0
  STY $8000
  STA $8001
  INY
  STY $8000
  STX $8001
  LDA $F2
  STA $8000
.rts:
  RTS
; Screen_Off ($3E:C369) comes here first: on Grasstown the NMI may have left R0 on a rain
; copy, and with the screen off the NMI no longer maps (MM4 skips PPU work while $EA != 0),
; so a menu or loader writing patterns $00-$7F would write the copy (grasstown_fx.asm)
Split_ScreenOff:                ; $7F00 + (Split_ScreenOff - Split_Irq)
  INC $EA
  LDA {RAIN_LIVE}
  ORA {SPLIT_CUR}
  BEQ +
  LDA {SPLIT_LOCK}
  BNE +
  LDA #0
  STA {RAIN_LIVE}
  STA {SPLIT_CUR}
  STA $8000
  STA $8001                     ; R0 = the stage's own patterns
  LDA $F2
  STA $8000
+
  JMP {SHOT_OFF}                ; shot_tiles.asm, then LDA #0 / JMP $C36D (STA $FE / STA $2001 / RTS)
; Native scrolling uploads attributes with odd tile columns only. In the
; horizontal cave, upload them with the first half of each metatile too so
; the visible right edge does not use a stale quadrant's palette.
Plains_ColumnPalette:
  LDA $05
  LSR
  BCS .done
  LDA $22
  CMP #2
  BNE .native
  LDA $2B
  AND #15
  CMP #4
  BNE .native
  LDA $05
  LSR
  SEC
.done:
  RTS
.native:
  LDA $05
  LSR
  RTS
Split_RamEnd:
  warnpc $9AC0

; RESET (exp.asm Quote_Reset): save RAM on, Quote's save cleared on first boot, split code in
Quote_Reset49:
  LDA #$80
  STA $A001                     ; PRG-RAM enabled, writable
  LDA $6000
  CMP #{SAVE_MARK}               ; first boot (or Quote's old save layout): no saved game
  BEQ .ok
  LDA #$00
  STA {SAVE_OK}
  LDA #{SAVE_MARK}
  STA $6000
.ok:
  LDX #0
-
  LDA Split_Irq,x
  STA $7F00,x
  INX
  CPX #$C0
  BNE -
  LDA #$FF
  STA {SPLIT_CUR}
  STA {W_SLOT}
  LDX #20
-
  LDA Wire_Render,x
  STA $7FDB,x
  DEX
  BPL -
  LDA #0
  STA {W_STATE}
  STA {SPLIT_LIVE}
  STA {SPLIT_LOCK}
  STA {RAIN_LIVE}
  STA {VK_CRACKS}
  JMP Shot_Reset                ; shot_tiles.asm
; Both OAM orders can draw from arbitrary banks. This 21-byte trampoline
; follows the live Wire fields in PRG RAM, ending just before SPLIT_CUR.
Wire_Render:
  CPX {W_SLOT}
  BEQ +
  JMP $DB72
+
  LDY $97
  STY {W_TMP}
  JSR $DB72
  LDA #10
  JMP Quote_FarCall
Quote_Reset49End:
  warnpc $9C00

bank $50
org $9A00
; Plains_WaterTick, stage 2: keep the split on in an outdoor room ($F0 free or ours)
Plains_SplitTick:
  LDA $2B
  AND #15
  TAX
  LDA Plains_SplitRow,x
  BEQ .off
  LDY $F0
  BEQ +
  CPY #{SPLIT_IDX}
  BNE .rts                      ; someone else's IRQ (menus, cutscenes): theirs
+
  ASL
  ASL
  ASL
  ASL
  CLC
  ADC #4                        ; the IRQ a few lines into the split row
  STA $F1
  LDA #{SPLIT_IDX}
  STA $F0
  LDA #3
  STA {SPLIT_LIVE}
  LDA $FC                       ; MM4's NMI scrolls by $69/$6A, not the camera $FC/$FD,
  STA $69                       ; for IRQ handlers 3, 6, 7 and 9 up ($3E:C03C), and
  LDA $FD                       ; SPLIT_IDX is 90: without this the screen never
  STA $6A                       ; scrolled sideways (user, 2026-12-18)
  RTS
.off:
  LDA $F0
  CMP #{SPLIT_IDX}
  BNE .rts
  LDA #0
  STA $F0
  STA {SPLIT_LIVE}
.rts:
  RTS

; Plains_LoadRoomCHR (screen off): the room's sky set into CHR banks 8-11, then R0/R1 back
; to 0/2 for its ground set. SPLIT_LOCK keeps the NMI off R0/R1 until Plains_SplitUnlock.
Plains_SkyLoad:
  TXA
  PHA
  LDA #1
  STA {SPLIT_LOCK}
  LDA $2B
  AND #15
  TAX
  LDA Plains_SplitRow,x
  BEQ .ground
  LDA #8
  LDY #10
  JSR Plains_MapBG
  LDA $F6
  PHA
  TXA
  LSR
  CLC
  ADC #$73
  STA $F6
  JSR {Bank_Apply}
  LDA $2002
  LDA #0
  STA $2006
  STA $2006
  STA $00
  TXA
  AND #1
  ASL
  ASL
  ASL
  ASL
  CLC
  ADC #$A0
  STA $01
  LDX #16
  LDY #0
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
.ground:
  LDA #0
  LDY #2
  JSR Plains_MapBG
  PLA
  TAX
  RTS
Plains_SplitUnlock:
  LDA #0
  STA {SPLIT_LOCK}
  RTS
; R0 = A, R1 = Y
Plains_MapBG:
  STA {SPLIT_CUR}
  PHA
  LDA #0
  STA $8000
  PLA
  STA $8001
  LDA #1
  STA $8000
  STY $8001
  LDA $F2
  STA $8000
  RTS
Plains_SplitEnd:
  warnpc $9C00
