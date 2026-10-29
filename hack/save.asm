; Battery save (docs/SAVE.md)
;
; Battery-backed PRG-RAM at $6000-$7FFF (iNES battery flag set in tools/expand.py,
; enabled by Quote_Reset in exp.asm):
;   $6000       $C4 once initialised
;   $6005/$6006 Quote's level / EXP (live, so they survive stages, deaths and resets)
;   $6010       1 = a saved game exists
;   $6011-$6026 the saved game: lives, E-tanks, bosses beaten, fortress progress,
;               weapons/items/energy ($B0-$BF), level, EXP
;
; * Saved every time a stage is picked on the stage select screen (so after
;   every boss / weapon get).
; * The title also copies Eyes of Flame into $6100+ (boss theme, gen/music.asm).
; * Title: a third line, CONTINUE, loads the saved game. PRESS START is a new
;   game; PASS WORD works as in MM4 (Quote starts at Lv1).

define SAVE_OK  $6010
define SAVE     $6011           ; +0 lives, +1 E-tanks, +2 bosses beaten, +3 fortress,
                                ; +4..+19 $B0-$BF, +20 level, +21 EXP
define SAVE_LV  $6050           ; saved per-weapon levels ($6050-$605F) and EXP ($6060-$606F)
define SAVE_EX  $6060

bank $27
org Quote_HUDEnd

; stage select: a stage was picked (replaces MM4's confirm sound)
Quote_Save:
  TXA
  PHA
  JSR Quote_SyncWeapon          ; equipped weapon's values are now in QLV/QEXP...
  LDY {QCUR}
  LDA {QLV}                     ; ...and filed in the tables
  STA {LVTAB},y
  LDA {QEXP}
  STA {EXTAB},y
  LDA #10                       ; a full Missile Launcher (missile.asm AMMO_MAX)...
  STA $6008
  LDA #100                      ; ...and Bubbler (bubbler.asm BAMMO_MAX)
  STA $6009
  LDX #$0B                      ; Quote has every weapon of the arsenal (Phase 7)...
.own:
  LDA Quote_Arsenal,x
  BMI +                         ; Rush: as MM4
  BEQ .none
  LDA $B0,x
  BMI +
  LDA #$9C                      ; owned, full
  STA $B0,x
  BNE +
.none:
  STA $B0,x                     ; ...and none of the slots left out (even if a boss gives it)
+
  DEX
  BNE .own
  LDX #$0F
.tabs:
  LDA {LVTAB},x
  STA {SAVE_LV},x
  LDA {EXTAB},x
  STA {SAVE_EX},x
  DEX
  BPL .tabs
  LDA $A1
  STA {SAVE}+0
  LDA $A2
  STA {SAVE}+1
  LDA $A9
  STA {SAVE}+2
  LDA $AA
  STA {SAVE}+3
  LDX #$0F
.weapons:
  LDA $B0,x
  STA {SAVE}+4,x
  DEX
  BPL .weapons
  LDA {QLV}
  STA {SAVE}+20
  LDA {QEXP}
  STA {SAVE}+21
  LDA #$01
  STA {SAVE_OK}
  PLA
  TAX
  LDA #$2A                      ; MM4's confirm sound, as before
  JMP Sound_Play

; title: an option was chosen (replaces MM4's confirm sound). Cursor y:
;   $97 PRESS START  new game (Quote at Lv1)
;   $A7 PASS WORD    MM4's password screen (Quote at Lv1)
;   $B7 CONTINUE     the saved game (or a new game if there is none)
; MM4's code then goes to stage select for $97 and to the password screen
; otherwise, so CONTINUE moves the cursor back to $97 once it has loaded.
Quote_Title:
  TXA
  PHA
  LDA #$FF                      ; weapon tile page unknown (weapons.asm)
  STA {QTILES}
  JSR Quote_CopyMusic           ; Eyes of Flame -> battery RAM, where the boss theme reads it
  LDA #$2A
  JSR Sound_Play
  LDA $0200
  CMP #$B7
  BNE .fresh
  LDA #$97                      ; continue -> stage select
  STA $0200
  LDA {SAVE_OK}
  CMP #$01
  BNE .fresh
  LDA {SAVE}+0                  ; load the saved game
  STA $A1
  LDA {SAVE}+1
  STA $A2
  LDA {SAVE}+2
  STA $A9
  LDA {SAVE}+3
  STA $AA
  LDX #$0F
.weapons:
  LDA {SAVE}+4,x
  STA $B0,x
  DEX
  BPL .weapons
  LDX #$0F
.tabs:
  LDA {SAVE_LV},x
  STA {LVTAB},x
  LDA {SAVE_EX},x
  STA {EXTAB},x
  DEX
  BPL .tabs
  LDA {LVTAB}                    ; equipped after loading: the Polar Star (weapon 0)
  STA {QLV}
  LDA {EXTAB}
  STA {QEXP}
  JMP .cur
.fresh:
  LDA #$00
  LDX #$0F
.clear:
  STA {LVTAB},x                 ; every weapon back to Lv1
  STA {EXTAB},x
  DEX
  BPL .clear
  STA {QLV}
  STA {QEXP}
.cur:
  LDA #$00                      ; QLV/QEXP hold weapon 0 (the Polar Star)
  STA {QCUR}
.done:
  PLA
  TAX
  RTS
; Copy Eyes of Flame (bank {MUSIC_BANK}, gen/music.asm) to battery RAM. MM4's sound
; driver reads any address below $C000 directly, so it plays from there unchanged.
Quote_CopyMusic:
  LDA $F5
  PHA
  LDA #{MUSIC_BANK}
  STA $F5
  JSR Bank_Apply
  LDA #$00
  STA $00
  LDA #$80
  STA $01
  LDA #{MUSIC_SRAM_LO}
  STA $02
  LDA #{MUSIC_SRAM_HI}
  STA $03
  LDX #{MUSIC_PAGES}
  LDY #$00
.page:
  LDA ($00),y
  STA ($02),y
  INY
  BNE .page
  INC $01
  INC $03
  DEX
  BNE .page
  PLA
  STA $F5
  JMP Bank_Apply
; $A0 slots in the arsenal (weapons.asm); 8 and 9 left out, $FF = Rush (MM4's)
Quote_Arsenal:
  db 1, $FF, $FF, $FF, 1, 1, 1, 1, 0, 0, 1, 1
Quote_SaveEnd:
  warnpc $C000

; --- title screen: CONTINUE under PASS WORD (title stage $11 = bank $31, screen 2) ---
bank $31
org $A002                       ; metatiles $02-$05 (unused): blank top, two letters below
  db $00, $00, $00, $00
org $A102
  db $00, $00, $00, $00
org $A202
  db $0C, $17, $12, $1E         ; C  N  I  U
org $A302
  db $18, $1D, $17, $0E         ; O  T  N  E
org $A402
  db $01, $01, $01, $01         ; palette of the menu text
org $A677                       ; blocks $5D-$5F (title only, at $A500 + 4*block), bottom row: CO NT IN UE
  db $02
org $A67A
  db $03, $04
org $A67E
  db $05

; --- hooks (bank $39, title / stage select) ---
bank $39
org $8068                       ; title cursor: 3 positions ($97, $A7, $B7)
  db $C7
org $808C                       ; title: option chosen
  LDA #$04                      ; -> Quote_Title
  JSR Quote_FarCall
org $80E9                       ; stage select: stage chosen
  LDA #$03                      ; -> Quote_Save
  JSR Quote_FarCall
