; Phase 5b: Cave Story-style HUD (docs/PHASE5.md)
;
;   y $10  [icon] Lv 2        (MM4's weapons: [icon] energy number)
;   y $18  [=====EXP====]     (MM4's weapons: energy bar in the weapon's colours)
;   y $24  17                 HP number
;   y $2C  [=====HP=====]
;   y $3C, right: boss HP bar while MM4 shows one ($0132)
;
; Every row is at most 3 sprites and the boss bar has a row of its own, so the HUD
; never puts more sprites on a scanline than MM4's 3 vertical bars did.
; Also Cave Story's level-up feedback: "LEVEL UP!" / "LEVEL DOWN" rising from
; Quote's head and blinking, "+N" above him while collecting EXP, and the EXP
; bar flashing.


bank $27
org Quote_Bank27End2

; Called from MM4's sprite build (Quote_HUDTramp), X/Y free, OAM index in $97.
Quote_HUD:
  JSR Quote_SyncWeapon          ; weapon changed in the menu: its own level/EXP
  JSR Quote_TileFrame           ; the weapon's tiles for its level (weapons.asm)
  LDA #$02                      ; -> Quote_WeaponFrame: its colour for the level
  JSR Quote_Bank46
  INC {QFR}
  LDX $97
  BNE +
  RTS                           ; OAM full
+
  LDA $0130                     ; MM4 hides its HP bar in cutscenes: hide the HUD too
  BMI +
  JMP .boss
+

  ; --- row 1: weapon icon + level / energy ---
  LDA #$10
  STA $0C                       ; y
  LDA #$10
  STA $0B                       ; x
  LDA #$01                      ; Polar Star: fixed face palette
  LDY $A0
  BEQ +
  LDA #$00                      ; boss weapon: the weapon's own colours
+
  STA $0A
  LDA #{HUD_ICON}
  JSR Quote_Spr
  LDY $A0
  LDA Quote_CSReady,y           ; Cave Story weapons: level and EXP
  BEQ .energy
  LDA #{HUD_LV}
  JSR Quote_Spr
  LDY {QLV}
  LDA Quote_Digits+1,y
  JSR Quote_Spr
  ; --- row 2: EXP bar (flashes while collecting, like Cave Story) ---
  LDA {QLV}
  ASL
  TAY
  LDA Quote_ExpScale,y
  STA $0E
  LDA Quote_ExpScale+1,y
  STA $0F
  LDY {QEXP}
  LDA ($0E),y
  STA $0D
  LDA #$01
  LDY {QPT}
  BEQ +
  LDA {QFR}
  AND #$04
  LSR
  LSR
  EOR #$01                      ; alternate palettes 1/0
+
  STA $0A
  JMP .row2
.energy:
  LDY $A0
  LDA $00B0,y
  AND #$1F
  PHA
  JSR Quote_Num2
  PLA
  TAY
  LDA Quote_Scale28,y
  STA $0D
.row2:
  LDA #$18
  STA $0C
  LDA #$10
  STA $0B
  JSR Quote_Bar3
  ; --- rows 3/4: HP ---
  LDA #$01
  STA $0A
  LDA #$24
  STA $0C
  LDA #$10
  STA $0B
  LDA $B0
  AND #$1F
  PHA
  JSR Quote_Num2
  PLA
  TAY
  LDA Quote_Scale28,y
  STA $0D
  LDA #$2C
  STA $0C
  LDA #$10
  STA $0B
  JSR Quote_Bar3

.boss:
  LDA $0132                     ; boss HP bar: top right, MM4's boss palette
  BPL .caret
  AND #$7F
  TAY
  LDA $00B0,y
  AND #$1F
  TAY
  LDA Quote_Scale28,y
  STA $0D
  LDA #$02
  STA $0A
  LDA #$3C                      ; own row below the HUD rows (scanline budget)
  STA $0C
  LDA #$D0
  STA $0B
  JSR Quote_Bar3

.caret:
  LDA {QCT}                     ; LEVEL UP! / LEVEL DOWN
  BEQ .plus
  DEC {QCT}
  CMP #$49                      ; rises 1 px/frame for the first 24 frames
  BCC +
  DEC {QCY}
+
  LDA {QFR}                     ; flashes between two palettes
  AND #$02
  LSR
  STA $0A
  LDA {QCY}
  STA $0C
  LDA {QCX}
  STA $0B
  LDY {QCK}
  LDA #$05
  STA $0D
.txt:
  LDA Quote_TxtTiles,y
  STY $0E
  JSR Quote_Spr
  LDY $0E
  INY
  DEC $0D
  BNE .txt

.plus:
  LDA {QPT}                     ; "+N" follows Quote while he collects EXP
  BEQ .out
  DEC {QPT}
  BNE +
  LDA #$00
  STA {QPN}
  BEQ .out
+
  LDA #$01
  STA $0A
  LDA $0378
  SEC
  SBC #$16
  STA $0C
  LDA $0330
  SEC
  SBC $FC
  SEC
  SBC #$0C
  STA $0B
  LDA #{TXT_PLUS}
  JSR Quote_Spr                 ; "+" sits in the left half of its tile
  LDA $0B                       ; so the number starts 4 px after it
  SEC
  SBC #$04
  LDY {QPN}
  CPY #10
  BCS +
  SEC
  SBC #$08                      ; one digit: Num2 skips the tens cell
+
  STA $0B
  LDA {QPN}
  JSR Quote_Num2
.out:
  STX $97
  RTS

; one sprite: A = tile, $0A = attr, $0B = x (advanced by 8), $0C = y; X = OAM index
Quote_Spr:
  CPX #$00
  BEQ .full                     ; OAM wrapped: stop drawing
  STA $0201,x
  LDA $0C
  STA $0200,x
  LDA $0A
  STA $0202,x
  LDA $0B
  STA $0203,x
  CLC
  ADC #$08
  STA $0B
  INX
  INX
  INX
  INX
.full:
  RTS

; A = 0-99, drawn right-aligned in two cells (no leading zero)
Quote_Num2:
  LDY #$00
-
  CMP #10
  BCC +
  SBC #10
  INY
  BNE -
+
  PHA
  TYA
  BEQ .one
  LDA Quote_Digits,y
  JSR Quote_Spr
  JMP .ones
.one:
  LDA $0B
  CLC
  ADC #$08
  STA $0B
.ones:
  PLA
  TAY
  LDA Quote_Digits,y
  JMP Quote_Spr

; 3-tile bar, $0D = filled 2px units (0-12)
Quote_Bar3:
  LDA #$03
  STA $0E
.seg:
  LDA $0D
  CMP #$04
  BCC +
  LDA #$04
+
  TAY
  LDA $0D
  SEC
  SBC #$04
  BCS +
  LDA #$00
+
  STA $0D
  LDA Quote_BarTiles,y
  JSR Quote_Spr
  DEC $0E
  BNE .seg
  RTS

; start the rising text above Quote: A = 0 (LEVEL UP) or 5 (LEVEL DOWN)
Quote_StartCaret:
  STA {QCK}
  LDA #$60                      ; 96 frames (Cave Story: 80 at 50 fps)
  STA {QCT}
  LDA $0378
  SEC
  SBC #$10
  STA {QCY}
  LDA $0330
  SEC
  SBC $FC
  SEC
  SBC #$14                      ; 40 px of text centred on Quote
  BCS +
  LDA #$00
+
  CMP #$D8
  BCC +
  LDA #$D8
+
  STA {QCX}
  RTS

Quote_Digits:
  db {HUD_DIGITS}
Quote_BarTiles:
  db {HUD_BARS}
Quote_TxtTiles:
  db {TXT_UP}
  db {TXT_DOWN}
; value -> filled 2px units of a 12-unit bar
Quote_Scale28:                  ; HP, weapon energy, boss HP (0-28)
  db 0,0,1,1,2,2,3,3,3,4,4,5,5,6,6,6,7,7,8,8,9,9,9,10,10,11,11,12,12,12,12,12
Quote_Scale10:                  ; EXP at Lv1 and Lv3
  db 0,1,2,4,5,6,7,8,10,11,12,12,12,12,12,12,12,12,12,12,12
Quote_Scale20:                  ; EXP at Lv2
  db 0,1,1,2,2,3,4,4,5,5,6,7,7,8,8,9,10,10,11,11,12,12,12
Quote_ExpScale:
  dw Quote_Scale10, Quote_Scale20, Quote_Scale10
Quote_HUDEnd:
  warnpc $C000
