; The stage select: Shovel Knight (Drill's slot), Misery (Toad's), Mario (Pharaoh's), Doc Robot
; (Skull's), Trevor Belmont (Dive's), the AI agents (Ring's: tools/agents_select.py). Bright and
; Dust Man are cut: they count as beaten ($A9 bits $21, set before the stage select draws), so MM4
; blanks their portraits, drops their overlay sprites and opens the fortress after the other six;
; their grid slots are not selectable.
; Portraits, names, overlays, palettes, intro names, credits: tools/stage_select.py ->
; hack/gen/stage_select.asm. The stage select's metatiles are shared and full, so the
; portraits and names are written straight to the PPU (screen off) once MM4 has drawn the
; screen (after code_3982FF, the all-bosses check). Shovel Knight's intro pose:
; tools/shovel_intro.py. Letters: A = $80 ... Z = $99, space $9A (MM4's font).
define CUT_BOSSES $21           ; Bright 0, Dust 5

bank $3F
org Plains_FixedEnd             ; 8 bytes left before code_3FE261's RTS
Shovel_SelectStub:
  JSR $82FF                     ; code_3982FF (bank $39 is mapped)
  LDA #$04                      ; -> Shovel_SelectTramp (core.asm)
  JMP Quote_FarCall
  warnpc $E262                  ; (exact fit: ends at $E260)

bank $39
org $80A5                       ; stage select: JSR code_398495 (draw)
  JSR Shovel_SelectPre
org $80B4                       ; stage select, after drawing: JSR code_3982FF
  JSR Shovel_SelectStub
org $8870                       ; grid slot -> stage: the agents, Trevor
  db $04, $06
org $8875
  db $80
org $8878
  db $80
; free: MM4's weapon-name records 2-8 ($93EF-$9456), unused since Phase 9's reward text:
; $93EF Shovel Knight's overlay, $9400 code below, $9418 Doc Robot's overlay (gen)
org $9400
Shovel_SelectPre:
  LDA #0                        ; Doc Robot's stage chain starts over (hack/docrobot_stages.asm)
  STA $60DB
  LDA $A9
  ORA #{CUT_BOSSES}
  STA $A9
  JMP Sel_ClearCut              ; -> code_398495
; boss intro: the boss object (slot 0, MM4 type $81) is type $DF for stage 2, drawn from
; sprite bank $53 with Shovel Knight's pose (tools/shovel_intro.py)
Shovel_IntroType:
  LDY $22
  LDA Guest_IntroTypes,y
  STA $0300
  RTS
  warnpc $9418                  ; preserve Doc Robot portrait overlay
org $9457                       ; unused weapon-name bytes, before Misery's name
Guest_IntroTypes:
  db $81,$DE,$DF,$81,$81,$81,$81,$81
; the cut bosses' weapons (Dust $0A, Bright $0C) are never owned; stage 6's Vampire
; Killer (slot 7, $B7) and stage 4's PROMPT (slot 8, $B8: hack/prompt.asm) are live.
; A game saved (or a password) from before stage 4 had its boss says it is beaten, but there is no PROMPT:
; the agents are waiting, unless that game is in the fortress already ($AA).
Sel_ClearCut:
  LDA $B8
  ORA $AA
  BNE +
  LDA $A9
  AND #$EF
  STA $A9
+
  LDA #0
  STA $BA
  STA $BC
  JMP $8495                     ; code_398495
  warnpc $947D
org $9009                       ; intro: LDA #$81 / STA $0300
  JSR Shovel_IntroType
  NOP
  NOP
incsrc ../hack/gen/shovel_intro.asm
incsrc ../hack/gen/misery_intro.asm

bank $27
org Core27End
Shovel_SelectTramp:
  LDA #$09
  JMP Quote_Bank49
Core27End2:
  warnpc $C000

bank $49
org $881B                       ; Quote49_Table entry 9
  JMP Shovel_SelectNames
org Core49End
; Write Select_Writes (gen), then the agents' two lists, with the screen off: groups of [PPU hi, lo,
; count-1, bytes] chunks, each group skipped when its $A9 mask says that boss is beaten.
Shovel_SelectNames:
  TXA
  PHA
  JSR $C369                     ; screen off (the NMI leaves the PPU alone)
  LDA $2002
  LDA #Select_Writes
  STA $00
  LDA #Select_Writes>>8
  STA $01
Sel_Group:
  JSR Sel_Get
  CMP #$FF
  BEQ .done
  AND $A9
  STA $02                       ; nonzero: beaten, skip the group
.chunk:
  LDY #$00
  LDA ($00),y
  CMP #$FE
  BNE +
  JSR Sel_Get
  JMP Sel_Group
+
  JSR Sel_Get
  LDX $02
  BNE +
  STA $2006
+
  JSR Sel_Get
  LDX $02
  BNE +
  STA $2006
+
  JSR Sel_Get
  STA $03
-
  JSR Sel_Get
  LDX $02
  BNE +
  STA $2007
+
  DEC $03
  LDA $03
  CMP #$FF
  BNE -
  JMP .chunk
.done:
  JMP Sel_NextList              ; the agents' lists, then Trevor's tiles
Sel_Rest:
  ; Name "TREVOR" at $212D
  LDA #$21
  STA $2006
  LDA #$2D
  STA $2006
  LDY #$00
-
  LDA Trevor_SelName,y
  STA $2007
  INY
  CPY #6
  BNE -
  ; Portrait at top-middle (row 4, col 14 -> $208E, $20AE, $20CE, $20EE) if not beaten ($A9 & $40)
  LDA $A9
  AND #$40
  BNE .tr_done
  LDY #$00
  LDA #$8E
  STA $03
  LDX #$50
.tr_row:
  LDA #$20
  STA $2006
  LDA $03
  STA $2006
  STX $2007
  INX
  STX $2007
  INX
  STX $2007
  INX
  STX $2007
  INX
  LDA $03
  CLC
  ADC #$20
  STA $03
  INY
  CPY #4
  BNE .tr_row
  ; Attribute bytes for top-middle portrait (BG pal 1 = $0F,$37,$16,$30)
  LDA #$23
  STA $2006
  LDA #$CB
  STA $2006
  LDA #$44
  STA $2007
  LDA #$11
  STA $2007
.tr_done:
  JSR $C373                     ; screen on
  PLA
  TAX
  RTS
Sel_Get:                           ; A = next byte
  LDY #$00
  LDA ($00),y
  INC $00
  BNE +
  INC $01
+
  RTS
Trevor_SelName:
  db $93,$91,$84,$95,$8E,$91    ; TREVOR
incsrc ../hack/gen/stage_select.asm   ; (bank $49 up to the bass samples at $8FF6, tools/straight_ahead.py; then banks $39 / $1B)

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

incsrc ../hack/gen/agents_select.asm  ; after everything it changes: the agents' portrait, name, introduction

bank $49
org $9280
; The list at $00/$01 has ended: go on with the next one ($04 is not safe from the NMI here, so by its page).
Sel_NextList:
  LDY #Select_Agents1>>8
  LDX #Select_Agents1
  LDA $01
  CMP #Select_Agents0>>8
  BEQ +
  CMP #Select_Agents1>>8
  BEQ .trevor
  LDY #Select_Agents0>>8
  LDX #Select_Agents0
+
  STY $01
  STX $00
  JMP Sel_Group
.trevor:                        ; Trevor Belmont's 4x4 portrait tiles ($50-$5F -> PPU $0500)
  LDA #$05
  STA $2006
  LDA #$00
  STA $2006
  TAY
-
  LDA Trevor_PortraitCHR,y
  STA $2007
  INY
  BNE -
  JMP Sel_Rest
  warnpc $9301
