; Phase 11: the Cave Story weapon menu (docs/PHASE11.md)
;
; MM4's pause menu keeps its logic (Start/A selects, the E-tank, Rush, exit), but its
; screen is replaced: our own background tiles, nametable and palette (tools/menu2chr.py,
; hack/gen/menu_gfx.asm, bank $47), an ARMS row and an ITEM row with Cave Story's
; blinking cursor, and the selected weapon's name, Lv, EXP and ammo. Moving the cursor
; keeps MM4's cursor slot $0138 on the matching entry, so MM4's own selection code
; equips it, uses the E-tank or calls Rush.

define QMSEL $05F2              ; cursor: n = ARMS entry n (Menu_ArmsWeapon), $10+n = ITEM n
define QMARM $05F3              ; the ARMS entry shown (last one on the ARMS row)
define QMCNT $05F4              ; E-tanks and lives last drawn (redraw when they change)
define QMLIV $05F5
define QMFR  $05F7              ; frames (cursor blink)
define MQ    $0F                ; queue position while building it
define NT1   $2800              ; the menu's nametable, as addresses are written here: Menu_Open finds
                                ; the real one (QMNT), the one the stage isn't on that MM4's pause shows
define QMNT  $609F              ; its high byte: $28 (horizontal mirroring) or $24 (vertical: Dr. Cossack 2,
                                ; Dr. Wily 1, climbing parts)
define QMPART $6094             ; Menu_Draw: bit 0 = the top half (name, Lv, EXP, ammo), bit 1 = the rest
define QMSAVE $7600             ; the stage's tiles the menu borrows, kept here meanwhile ($7600-$78CF;
                                ; $6100-$7522 is the boss theme's copy, tools/eyes_of_flame.py)

; --- bank $3C: MM4's menu calls us -----------------------------------------
bank $3C
org $9665                       ; Pause_Menu: instead of drawing MM4's menu screen
  LDA #$09                      ; -> Quote_MenuOpen
  JSR Quote_FarCall
  JMP $96B6                     ; rendering back on, as MM4
org $9922                       ; every frame the menu is shown (was MM4's cursor)
  LDA #$0A                      ; -> Quote_MenuFrame
  JMP Quote_FarCall
org $9885                       ; MM4's slot drawing (the E-tank refill calls it)
  RTS
org $98D0                       ; MM4's E-tank / lives numbers
  RTS
org $9992                       ; MM4's cursor highlight
  RTS

; --- bank $27: far-call entries ------------------------------------------------
bank $27
org Quote_Weapons2End
Quote_MenuOpen:
  LDA #$00                      ; -> Menu_Open
  JMP Quote_Bank47
Quote_MenuFrame:
  LDA #$01                      ; -> Menu_Frame
  JMP Quote_Bank47
Quote_MenuClose:
  LDA #$02                      ; -> Menu_Close
  JMP Quote_Bank47
Quote_MenuEnd:
  warnpc $C000

; --- bank $47: the menu (data from $8000 / $9000, gen/menu_gfx.asm) ------------
bank $47
org $8800
Quote47_Table:                  ; entries must stay at $8800 + 3n
  JMP Menu_Open                 ; 0
  JMP Menu_Frame                ; 1
  JMP Menu_Close                ; 2
  JMP Quote_Booster46           ; 3 (booster.asm)

; Rendering is off (MM4's Pause_Menu, after graphics set $14): load the screen.
Menu_Open:
  ; which nametable is the stage's other one? (rendering is off) Vertical mirroring makes
  ; $2800 the same as $2000: then it's $2400
  LDA #$24
  STA {QMNT}
  LDA #$28
  JSR Menu_PeekAt
  STA $02                       ; $2800's byte
  LDA #$20
  JSR Menu_PeekAt
  STA $03                       ; $2000's
  EOR #$FF
  LDX #$28
  JSR Menu_PokeAt               ; $2800 := not $2000's
  LDA #$20
  JSR Menu_PeekAt
  CMP $03
  BNE +                         ; $2000 changed with it: vertical
  LDA #$28
  STA {QMNT}
+
  LDA $02
  LDX #$28
  JSR Menu_PokeAt               ; ($2800 as it was)
  ; keep the stage's tiles the menu borrows (MM4 reloads only $00-$7F of the background
  ; and nothing of the sprites): background $80-$9F, sprite tiles $F0-$F2
  LDA $2002
  LDA #$08
  STA $2006
  LDA #$00
  STA $2006
  LDA $2007                     ; (the first read is stale)
  LDY #$00
-
  LDA $2007
  STA {QMSAVE},y
  INY
  BNE -
-
  LDA $2007
  STA {QMSAVE}+$100,y
  INY
  BNE -
  LDA #$1F
  STA $2006
  LDA #$00
  STA $2006
  LDA $2007
  LDY #$00
-
  LDA $2007
  STA {QMSAVE}+$200,y
  INY
  CPY #208                      ; $F0-$FC: the cursor and the count's digits
  BNE -
  LDA $2002
  LDA #$00                      ; background tiles from $0000
  STA $2006
  STA $2006
  LDA #Menu_Tiles
  STA $00
  LDA #Menu_Tiles>>8
  STA $01
  LDX #$0A                      ; 10 pages = 160 tiles
  JSR Menu_Copy
  LDA {QMNT}                    ; nametable + attributes
  STA $2006
  LDA #$00
  STA $2006
  LDA #Menu_Screen
  STA $00
  LDA #Menu_Screen>>8
  STA $01
  LDX #$04
  JSR Menu_Copy
  LDA #$1F                      ; cursor: sprite tiles $F0-$F2 (the stage's, put back by Menu_Close)
  STA $2006
  LDA #$00
  STA $2006
  LDY #$00
-
  LDA Menu_CursorTiles,y
  STA $2007
  INY
  CPY #48
  BNE -
  ; the E-tank count's digits, sprite tiles $F3-$FC: the menu font's (background tiles
  ; just loaded), its white body (high plane) as colour 1, black on the terminal's screen
  LDX #$00
.dig:
  LDA Menu_Digits,x
  STA $00
  LDA #$00
  ASL $00                       ; tile x 16 + 8: its high plane
  ROL
  ASL $00
  ROL
  ASL $00
  ROL
  ASL $00
  ROL
  BIT $2002
  STA $2006
  LDA $00
  ORA #$08
  STA $2006
  LDA $2007                     ; (the read buffer)
  LDY #$00
-
  LDA $2007
  STA $0008,y                   ; ($08-$0F)
  INY
  CPY #$08
  BNE -
  TXA                           ; -> $1F30 + 16x
  ASL
  ASL
  ASL
  ASL
  CLC
  ADC #$30
  BIT $2002
  LDY #$1F
  STY $2006
  STA $2006
  LDY #$00
-
  LDA $0008,y
  STA $2007
  INY
  CPY #$08
  BNE -
  LDA #$00
-
  STA $2007
  DEY
  BNE -
  INX
  CPX #10
  BNE .dig
  ; items Quote doesn't have: blank
  LDX #{MENU_ITEMS}-1
.items:
  JSR Menu_ItemOwned
  BCS .have
  LDA Menu_ItemRow,x            ; address = NT1 + row x 32 + col
  STA $00
  LDA #$00
  STA $01
  LDY #$05
-
  ASL $00
  ROL $01
  DEY
  BNE -
  LDA $00
  CLC
  ADC Menu_ItemCol,x
  STA $00
  LDA $01
  ADC {QMNT}
  STA $01
  JSR .blank2
  LDA $00
  CLC
  ADC #$20
  STA $00
  LDA $01
  ADC #$00
  STA $01
  JSR .blank2
.have:
  DEX
  BPL .items
  ; palette (MM4 fades in towards $0620)
  LDY #$1F
-
  LDA Menu_Palette,y
  STA $0600,y
  STA $0620,y
  DEY
  BPL -
  LDA #$FF
  STA $18
  ; sprites off
  LDA #$F8
  LDX #$00
-
  STA $0200,x
  INX
  INX
  INX
  INX
  BNE -
  ; the cursor starts on the equipped weapon (the Polar Star for Rush etc.)
  LDX #{MENU_ARMS}-1
-
  LDA Menu_ArmsWeapon,x
  CMP $A0
  BEQ +
  DEX
  BNE -
+
  TXA
  STA {QMSEL}
  STA {QMARM}
  LDA #$01                      ; both halves, each through MM4's PPU-queue writer now
  STA {QMPART}                  ; (rendering is off)
  JSR Menu_Draw
  JSR $C330
  LDA #$02
  STA {QMPART}
  JSR Menu_Draw
  JSR $C330
  JMP Menu_Cursor


.blank2:
  LDA $2002
  LDA $01
  STA $2006
  LDA $00
  STA $2006
  LDA Menu_Blank
  STA $2007
  STA $2007
  RTS

; From Quote_EquipGfx as the menu closes (rendering off, the stage's graphics loaded):
; the stage's tiles the menu borrowed go back
Menu_Close:
  LDA $FE                       ; MM4's left-column clipping back
  AND #$F9
  STA $FE
  LDA $2002
  LDA #$08
  STA $2006
  LDA #$00
  STA $2006
  LDY #$00
-
  LDA {QMSAVE},y
  STA $2007
  INY
  BNE -
-
  LDA {QMSAVE}+$100,y
  STA $2007
  INY
  BNE -
  LDA #$1F
  STA $2006
  LDA #$00
  STA $2006
-
  LDA {QMSAVE}+$200,y
  STA $2007
  INY
  CPY #208
  BNE -
  JMP Plains_MenuRestore         ; stage 2 cave uses its current background set

; $00/$01 = source, X pages -> $2007
Menu_Copy:
  LDY #$00
-
  LDA ($00),y
  STA $2007
  INY
  BNE -
  INC $01
  DEX
  BNE -
  RTS

; Every frame while the menu shows (rendering on)
Menu_Frame:
  LDA $A2                       ; E-tanks on the terminal's screen: OAM sprite 12, digit
  CMP #10                       ; tile $F3 + n, palette 4 (its colour 1: black)
  BCC +
  LDA #9
+
  CLC
  ADC #$F3
  STA $0231
  LDA #{MENU_ETANK_Y}
  STA $0230
  LDA #$00
  STA $0232
  LDA #{MENU_ETANK_X}
  STA $0233
  LDA $FE                       ; show the leftmost 8 px too (MM4 clips them to hide the
  ORA #$06                      ; scroll seam, which left a backdrop-coloured bar beside
  STA $FE                       ; the frame); Menu_Close clips again
  INC {QMFR}
  JSR Menu_Slot                 ; MM4's code moved its cursor (the E-tank puts it on 0)?
  CMP $0138
  BEQ .input
  LDA #$00
  STA {QMSEL}
  STA {QMARM}
  BNE .k1
  JMP .changed
.k1:
.input:
  LDA $14
  AND #$0F
  BNE .k2
  JMP .same
.k2:
  LDY {QMSEL}
  CPY #$10
  BCS .item
  ; ARMS row
  LSR
  BCS .aright
  LSR
  BCS .aleft
  LSR
  BCS .k3
  JMP .same
.k3:
  LDX #$FF                      ; down: the first item Quote has
  JSR Menu_NextItem
  BCS .k4
  JMP .same
.k4:
  TXA
  ORA #$10
  STA {QMSEL}
  BEQ .k5
  JMP .moved
.k5:
.aright:
  LDX {QMSEL}
-
  INX
  CPX #{MENU_ARMS}
  BCC +
  LDX #$00
+
  JSR Menu_ArmOwned
  BCC -
  BCS .arm
.aleft:
  LDX {QMSEL}
-
  DEX
  BPL +
  LDX #{MENU_ARMS}-1
+
  JSR Menu_ArmOwned
  BCC -
.arm:
  STX {QMSEL}
  STX {QMARM}
  JMP .moved
.item:
  ; ITEM row
  LSR
  BCS .iright
  LSR
  BCS .ileft
  LSR
  BCS .idown
  LSR
  BCS .k6
  JMP .same
.k6:
  LDA {QMSEL}
  AND #$0F
  CMP #$06
  BCC .toarms
  SEC
  SBC #$06
  TAX
  JSR Menu_ItemOwned
  BCS .itemmove
.toarms:
  LDA {QMARM}                   ; up: back to the ARMS row
  STA {QMSEL}
  JMP .moved
.idown:
  LDA {QMSEL}
  AND #$0F
  CLC
  ADC #$06
  CMP #{MENU_ITEMS}
  BCC +
  JMP .same
+
  TAX
  JSR Menu_ItemOwned
  BCS .itemmove
  JMP .same
.itemmove:
  TXA
  ORA #$10
  STA {QMSEL}
  JMP .moved
.iright:
  LDA {QMSEL}
  AND #$0F
  TAX
  JSR Menu_NextItem
  BCS .k7
  JMP .same
.k7:
  TXA
  ORA #$10
  STA {QMSEL}
  JMP .moved
.ileft:
  LDA {QMSEL}
  AND #$0F
  TAX
-
  DEX
  BPL +
  LDX #{MENU_ITEMS}-1
+
  JSR Menu_ItemOwned
  BCC -
  TXA
  ORA #$10
  STA {QMSEL}
.moved:
  LDA #$29                      ; MM4's tick (Cave Story: a cursor click)
  JSR Sound_Play
.changed:
.same:
  ; one half a frame, in turn: the whole text overruns MM4's queue at $0780 into the
  ; palette it keeps at $07B0 for the menu's exit
  LDA {QMFR}
  AND #$01
  CLC
  ADC #$01
  STA {QMPART}
  JSR Menu_Draw
  LDA #$01
  STA $19
  JMP Menu_Cursor

; C set if Quote has ARMS entry X
Menu_ArmOwned:
  LDY Menu_ArmsWeapon,x
  BEQ .yes                      ; the Polar Star
  LDA $00B0,y
  BMI .yes
  CLC
  RTS
.yes:
  SEC
  RTS

; C set if Quote has item X
Menu_ItemOwned:
  LDY Menu_ItemWeapon,x
  CPY #$FF
  BEQ .yes                      ; E-tank
  CPY #$80
  BCC .active
  CPY #$82
  BCS .yes                      ; Booster 2.0, Air Tank: always Quote's (passive)
  LDA {RFLAGS}
  CPY #$80
  BNE .star
  AND #$01
  BNE .yes
  BEQ .no
.star:
  AND #$02
  BNE .yes
  BEQ .no
.active:
  CPY #$02
  BNE .own
  LDA $B2                       ; Balrog (Rush Jet's slot): always there (user, 2026-10-29)
  ORA #$80                      ; he's there for Quote
  STA $B2
  AND #$1F
  BNE .own
  LDA #$9C                      ; (full, if never filled)
  STA $B2
.own:
  LDA $00B0,y
  BMI .yes
.no:
  CLC
  RTS
.yes:
  SEC
  RTS

; X = an item (or $FF): the next one Quote has, wrapping. C clear if none.
Menu_NextItem:
  LDA #{MENU_ITEMS}
  STA $02
-
  INX
  CPX #{MENU_ITEMS}
  BCC +
  LDX #$00
+
  JSR Menu_ItemOwned
  BCS .rts
  DEC $02
  BNE -
  CLC
.rts:
  RTS

; A = MM4's cursor slot for the selection
Menu_Slot:
  LDA {QMSEL}
  CMP #$10
  BCS +
  TAX
  LDA Menu_ArmsSlot,x
  RTS
+
  AND #$0F
  TAX
  LDA Menu_ItemWeapon,x
  CMP #$FF
  BEQ .normal
  CMP #$80
  BCC .normal
  LDX #$00                      ; passive item: close with current weapon unchanged
.find:
  LDA Menu_ArmsWeapon,x
  CMP $A0
  BEQ .arm
  INX
  CPX #{MENU_ARMS}
  BCC .find
  LDA $0138                     ; Rush/item equipped: keep its MM4 cursor slot
  RTS
.arm:
  LDA Menu_ArmsSlot,x
  RTS
.normal:
  LDA Menu_ItemSlot,x
  RTS

; --- PPU queue ($0780: hi, lo, count-1, bytes...; $FF ends it) ---
; A = hi, X = lo, Y = byte count: start an entry
; A = PPU page ($xx00): its first byte -> A
Menu_PeekAt:
  BIT $2002
  STA $2006
  LDA #$00
  STA $2006
  LDA $2007                     ; (the read buffer)
  LDA $2007
  RTS
; X = PPU page: its first byte := A
Menu_PokeAt:
  BIT $2002
  STX $2006
  LDX #$00
  STX $2006
  STA $2007
  RTS
Menu_QHead:
  EOR #{NT1}>>8                 ; (the nametable Menu_Open found)
  ORA {QMNT}
  STY $03
  LDY {MQ}
  STA $0780,y
  TXA
  STA $0781,y
  LDX $03
  DEX
  TXA
  STA $0782,y
  INY
  INY
  INY
  STY {MQ}
  RTS
; A -> the entry
Menu_QByte:
  LDY {MQ}
  STA $0780,y
  INC {MQ}
  RTS
; A = 0-199 -> three digits (blank hundreds, then as Menu_QNum2 but tens kept when 100+)
Menu_QNum3:
  CMP #100
  BCC +
  SBC #100
  PHA
  LDA Menu_Digits+1
  JSR Menu_QByte
  PLA
  LDX #$00
-
  CMP #10
  BCC .tens
  SBC #10
  INX
  BNE -
.tens:
  PHA
  LDA Menu_Digits,x
  JSR Menu_QByte
  PLA
  TAX
  LDA Menu_Digits,x
  JMP Menu_QByte
+
  PHA
  LDA Menu_Blank
  JSR Menu_QByte
  PLA
  JMP Menu_QNum2
; A = 0-99 -> two digits (blank tens)
Menu_QNum2:
  LDX #$00
-
  CMP #10
  BCC +
  SBC #10
  INX
  BNE -
+
  PHA
  LDA Menu_Blank
  CPX #$00
  BEQ +
  LDA Menu_Digits,x
+
  JSR Menu_QByte
  PLA
  TAX
  LDA Menu_Digits,x
  JMP Menu_QByte

; Queue the name, Lv, EXP, ammo, description and counts; MM4's cursor slot to match.
Menu_Draw:
  JSR Menu_Slot
  STA $0138
  LDA #$00
  STA {MQ}
  ; the ARMS entry's level ($04) and EXP ($05): live ones if it's the equipped weapon
  LDY {QMARM}
  LDX Menu_ArmsWeapon,y
  LDA {LVTAB},x
  STA $04
  LDA {EXTAB},x
  STA $05
  CPX {QCUR}
  BNE +
  LDA {QLV}
  STA $04
  LDA {QEXP}
  STA $05
+
  TXA                           ; $0E = weapon x 3 + level (Menu_ExpNeed)
  ASL
  STA $0E
  TXA
  CLC
  ADC $0E
  ADC $04
  STA $0E
  LDA {QMPART}
  AND #$01
  BNE +
  JMP .rest
+
  ; name
  LDA #({NT1}+{MENU_NAME_ROW}*32+2)>>8
  LDX #({NT1}+{MENU_NAME_ROW}*32+2)&$FF
  LDY #{MENU_NAME_LEN}
  JSR Menu_QHead
  LDA {QMARM}                   ; x18
  ASL
  STA $06
  ASL
  ASL
  ASL
  CLC
  ADC $06
  TAX
  LDA #{MENU_NAME_LEN}
  STA $06
-
  LDA Menu_Names,x
  JSR Menu_QByte
  INX
  DEC $06
  BNE -
  ; Lv digit
  LDA #({NT1}+{MENU_LV_ROW}*32+{MENU_LV_COL})>>8
  LDX #({NT1}+{MENU_LV_ROW}*32+{MENU_LV_COL})&$FF
  LDY #$01
  JSR Menu_QHead
  LDX $04
  LDA Menu_Digits+1,x
  JSR Menu_QByte
  ; EXP box: 40 px for the level's EXP (the weapon's own, Menu_ExpNeed)
  LDA #({NT1}+{MENU_LV_ROW}*32+{MENU_EXP_COL})>>8
  LDX #({NT1}+{MENU_LV_ROW}*32+{MENU_EXP_COL})&$FF
  LDY #$05
  JSR Menu_QHead
  JSR Menu_ExpPx
  CMP #41
  BCC +
  LDA #40
+
  STA $07                       ; px filled
  LDX #$00
-
  LDA $07
  SEC
  SBC Menu_Px8,x
  BCS +
  LDA #$00
+
  CMP #$09
  BCC +
  LDA #$08
+
  CLC
  ADC Menu_Box9,x
  TAY
  LDA Menu_ExpTiles,y
  STX $06
  JSR Menu_QByte
  LDX $06
  INX
  CPX #$05
  BNE -
  ; ammo, 7 cells: Bubbler "nnn/100", Missile Launcher " nn/10 ", else unlimited "--/--  "
  LDA #({NT1}+{MENU_LV_ROW}*32+{MENU_AMMO_COL})>>8
  LDX #({NT1}+{MENU_LV_ROW}*32+{MENU_AMMO_COL})&$FF
  LDY #$07
  JSR Menu_QHead
  LDY {QMARM}
  LDA Menu_ArmsWeapon,y
  CMP #$07
  BNE +
  LDA $6009                     ; Bubbler (bubbler.asm)
  JSR Menu_QNum3
  LDA Menu_Slash
  JSR Menu_QByte
  LDA #100
  JSR Menu_QNum3
  JMP .desc
+
  CMP #$06
  BNE .nolimit
  LDA Menu_Blank
  JSR Menu_QByte
  LDA $6008
  JSR Menu_QNum2
  LDA Menu_Slash
  JSR Menu_QByte
  LDA {RMAX}
  JSR Menu_QNum2
  LDA Menu_Blank
  JSR Menu_QByte
  JMP .desc
.nolimit:
  LDA Menu_Dash
  JSR Menu_QByte
  JSR Menu_QByte
  LDA Menu_Slash
  JSR Menu_QByte
  LDA Menu_Dash
  JSR Menu_QByte
  JSR Menu_QByte
  LDA Menu_Blank
  JSR Menu_QByte
  JSR Menu_QByte
.desc:
  LDA {QMPART}
  AND #$02
  BNE .rest
  LDA #$FF                      ; (the top half only)
  JMP Menu_QByte
.rest:
  ; description: the item's name, or "LVn EXP e/n" for a weapon
  LDA #({NT1}+{MENU_DESC_ROW}*32+2)>>8
  LDX #({NT1}+{MENU_DESC_ROW}*32+2)&$FF
  LDY #{MENU_DESC_LEN}
  JSR Menu_QHead
  LDA {MQ}
  CLC
  ADC #{MENU_DESC_LEN}
  STA $06                       ; where the entry ends
  LDA {QMSEL}
  CMP #$10
  BCC .armdesc
  AND #$0F
  TAX
  LDA Menu_ItemNameLen,x
  STA $07
  TXA                           ; x18
  ASL
  STA $08
  ASL
  ASL
  ASL
  CLC
  ADC $08
  TAX
-
  LDA Menu_ItemNames,x
  JSR Menu_QByte
  INX
  DEC $07
  BNE -
  JMP .pad
.armdesc:                       ; (the name is just above)
  LDA $06
  PHA
  LDX #$00
-
  LDA Menu_LvText,x
  JSR Menu_QByte
  INX
  CPX #$03
  BNE -
  LDX $04
  LDA Menu_Digits+1,x
  JSR Menu_QByte
  LDX #$00
-
  LDA Menu_ExpText,x
  JSR Menu_QByte
  INX
  CPX #$05
  BNE -
  LDA $05
  JSR Menu_QNum2
  LDA Menu_Slash
  JSR Menu_QByte
  LDX $0E
  LDA Menu_ExpNeed,x
  JSR Menu_QNum2
  PLA
  STA $06
.pad:
  LDA Menu_Blank
  LDY {MQ}
  CPY $06
  BCS +
  JSR Menu_QByte
  JMP .pad
+
  ; lives (REST); the E-tank count is a sprite on the terminal (Menu_Frame)
  LDA $A2
  STA {QMCNT}
  LDA #({NT1}+{MENU_REST_ROW}*32+10)>>8
  LDX #({NT1}+{MENU_REST_ROW}*32+10)&$FF
  LDY #$02
  JSR Menu_QHead
  LDA $A1
  STA {QMLIV}
  JSR Menu_QNum2
  LDA #$FF
  JMP Menu_QByte

Menu_Px8:
  db 0, 8, 16, 24, 32
Menu_Box9:
  db 0, 9, 18, 27, 36
; A = EXP $05 x 40 / the level's EXP, rounded (0 needed: full)
Menu_ExpPx:
  LDX $0E
  LDA Menu_ExpK40Hi,x
  STA $09
  LDA Menu_ExpK40Lo,x
  STA $01
  ORA $09
  BNE +
  LDA #40
  RTS
+
  LDA $05
  STA $00
  JSR Menu_Mul8
  STA $03
  LDA $02
  CLC
  ADC #$80
  LDA $03
  ADC #$00
  STA $03
  LDA $05
  STA $00
  LDA $09
  STA $01
  JSR Menu_Mul8
  LDA $02
  CLC
  ADC $03
  RTS
; $00 x $01 -> A (high), $02 (low)
Menu_Mul8:
  LDA #$00
  LDY #$08
-
  LSR $00
  BCC +
  CLC
  ADC $01
+
  ROR
  ROR $02
  DEY
  BNE -
  RTS
; by weapon x 3 + level: EXP to the next level / the Lv3 bar (exp.asm Quote_ExpNeed)
Menu_ExpNeed:
  db 10, 20, 10, 10, 20, 10, 10, 20, 10, 10, 20, 10, 30, 40, 16, 10, 20, 20, 10, 20, 10, 10, 20, 5, 10, 20, 10, 10, 20, 10, 30, 60, 0, 40, 60, 200
Menu_ExpK40Lo:                  ; 40 x 256 / it
  db $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $55, $00, $80, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $00, $55, $AB, $00, $00, $AB, $33
Menu_ExpK40Hi:
  db $04, $02, $04, $04, $02, $04, $04, $02, $04, $04, $02, $04, $01, $01, $02, $04, $02, $02, $04, $02, $04, $04, $02, $08, $04, $02, $04, $04, $02, $04, $01, $00, $00, $01, $00, $00

; Cave Story's cursor box (sprites 0-7) around the selection, blinking
Menu_Cursor:
  LDA {QMSEL}
  CMP #$10
  BCS +
  TAX
  LDA Menu_ArmsCol,x
  LDY #{MENU_ARMS_ROW}
  BNE .pos
+
  AND #$0F
  TAX
  LDY Menu_ItemRow,x
  LDA Menu_ItemCol,x
.pos:
  ASL
  ASL
  ASL
  SEC
  SBC #$04
  STA $00                       ; box x
  TYA
  ASL
  ASL
  ASL
  SEC
  SBC #$05                      ; box y (OAM y is one line above)
  STA $01
  LDA {QMFR}
  LSR
  AND #$01
  STA $02                       ; palette 0 / 1: light blue / white
  LDX #$00
  LDY #$00
-
  LDA $01
  CLC
  ADC Menu_CurDY,y
  STA $0200,x
  LDA Menu_CurTile,y
  STA $0201,x
  LDA Menu_CurFlip,y
  ORA $02
  STA $0202,x
  LDA $00
  CLC
  ADC Menu_CurDX,y
  STA $0203,x
  INX
  INX
  INX
  INX
  INY
  CPY #$08
  BNE -
  RTS
Menu_CurDX:
  db 0, 8, 16, 0, 16, 0, 8, 16
Menu_CurDY:
  db 0, 0, 0, 8, 8, 16, 16, 16
Menu_CurTile:
  db $F0, $F1, $F0, $F2, $F2, $F0, $F1, $F0
Menu_CurFlip:
  db $00, $00, $40, $00, $40, $80, $80, $C0
Quote_MenuCodeEnd:
  warnpc $9000
