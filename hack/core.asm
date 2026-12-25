; Shared infrastructure kept when Quote was replaced by stock Mega Man (user, 2026-12-18:
; "Replace MegaMan first"; Cave Story extras removed, stock Rush and Eddie).
; Everything Quote patched and this file does not re-patch is MM4's own code again.
;
; * Quote_FarCall (fixed bank $3E): routine A of Core_FarLo/Hi in bank $27.
; * MM4's HUD bars, moved to bank $27, run the stages' per-frame hooks first
;   (Plains waterfalls/split, Shovel Knight's tile stream) and Grasstown's rain after.
; * RESET: battery RAM on, first-boot clear, Plains split code, boss theme -> $6100.
; * Battery save of MM4's own state at every stage pick; CONTINUE on the title.
; * Damage hook: Doc Robot's armour/E-tank guard and Small Mario (bank $46 entry 0).

define QARG  $05D5
define QFAR  $05D6              ; Quote_FarCall: routine number
define QPTR  $05E0              ; jump pointer ($05E0-$05E1)
define QFR   $05DF              ; frame counter (Grasstown)
define QB46  $05E5              ; Quote_BankY: routine number
define QBANK $05F6              ; Quote_BankY: the bank to call into
define QBOSS_MAX 31             ; user: maximum five-bit boss HP (2026-10-30)

define PD_STATE $6030           ; pile drive: 0 idle, 1 launched (battery RAM, free since Quote)
define PD_T     $6031           ; frames of forward push left
define PD_DIR   $6032           ; 1 right, 2 left
define SHAKE    $6033           ; frames of ground shake left (Core_Hooks)
define DOC_CH   $6034           ; charging weapon (Doc Robot 13, Mario 11): frames B held (0 = not)
define DOC_RNG  $6035           ; Doc Robot's random weapon picker
define WCH_W    $6036           ; the weapon DOC_CH counts for
define WCH_PAL  $6037           ; ($6037-$6039) Mega Man's colours before the charge flash
define PD_LV    $603A           ; pile drive: charge level 0-2 of the current launch
define VK_CRACKS $603C          ; Vampire Killer: cracks since the last whole energy unit

define SAVE_MARK $C5            ; $6000 once initialised ($C4 was Quote's save layout)
define SAVE_OK   $6010          ; bit 0 = a saved game exists, bits 1-2 = saved VK_CRACKS
define SAVE      $6011          ; +0 lives, +1 E-tanks, +2 bosses beaten, +3 fortress,
                                ; +4..+19 weapon energy/ownership $B0-$BF

; ---------------------------------------------------------------------------
; Fixed bank $3E: where MM4's HUD_DrawBars / HUD_DrawBar were ($DEE2-$DF5E)
; ---------------------------------------------------------------------------
bank $3E
org $DEE2                       ; HUD_DrawBars
  LDA #$00                      ; -> Core_HUD
  BEQ Quote_FarCall
org $DEF2                       ; HUD_DrawBarsReverse
  LDA #$01                      ; -> Core_HUDRev
; Call routine A of Core_FarLo/Hi in bank $27, then put the caller's $A000 bank back.
Quote_FarCall:
  STA {QFAR}
  LDA $F6
  PHA
  LDA #$27
  STA $F6
  JSR Bank_Apply
  JSR Core_FarDispatch
  PLA
  STA $F6
  JMP Bank_Apply

; RESET, after MM4's RAM clear and bank setup ($3F:FE7F, MM4's JSR $C421 there: Shot_Reset does that now, as $C421 runs from RAM)
Quote_ResetHook:
Quote_Reset:
  LDA #$06                      ; -> Core_ResetTramp
  JMP Quote_FarCall
; MM4's sound path ($3F:FF60) maps bank $1E at $8000 with $F2 kept current, so an
; interrupt that puts $8000 back from $F2 (plains_split.asm) can't land between the writes
Split_Sound6:
  LDA #$06
  STA $F2
  STA $8000
  LDA #$1E
  STA $8001
  RTS

; Obj_UpdateAll, a shot hit an enemy ($3A:814E; Y = type, X = enemy, table bank at $A000):
; MM4's damage, then the bosses' guards. Z from the damage, as MM4's STA $12.
Core_DamageHook:
  LDA $B700,y
  STA $12                       ; (0 goes on too: Ballos has his own numbers, Wpn_DamageMod)
  LDA #$07                      ; -> Core_Guard
  JSR Quote_FarCall
  LDA $12
  RTS

; Pause menu closing ($3C:97AA, X = the stage's graphics set): MM4 reloads the stage's
; background patterns; Plains (stage 2) keeps per-room sets, so it puts the room back.
Core_MenuClose:
  JSR $DA05                     ; code_3EDA05
  LDA $22
  CMP #$04                      ; the data centre: the room's area (datacenter_anim.asm)
  BEQ .room
  CMP #$02
  BNE +
.room:
  LDA #$04                      ; -> Plains: the complete current room (plains.asm)
  JMP Plains_Far
+
  RTS

; Player_FireWeapon for the new weapons (bank $3C table, weapons_mm.asm): their code is in
; bank $78, mapped at $A000 for the call. X = 0 (player) on return.
Wpn_FireTramp:                  ; Player_FireWeapon (weapons_mm.asm), X = 0 after
  LDA #$00
Wpn_T78:                        ; A -> $0F: Wpn_Dispatch78's routine, bank $78 at $A000
  STA $0F
  LDA $F6
  PHA
  LDA #$78
  STA $F6
  JSR Bank_Apply
  JSR Wpn_Dispatch78
  PLA
  STA $F6
  JMP Bank_Apply
Core_FixedEnd:
  warnpc $DF5F

bank $3C
org $97AA
  JSR Core_MenuClose

bank $3A
org $814E                       ; LDA $B700,y / STA $12
  JSR Core_DamageHook
  NOP
  NOP

bank $3F
org $FE7F
  JSR Quote_ResetHook
org $FF60                       ; sound path: banks $1E/$1F at $8000/$A000, $F2 current
  JSR Split_Sound6
  LDA #$07
  STA $F2
  STA $8000
  LDA #$1F
  STA $8001
  NOP
  NOP
  NOP
  NOP
  NOP
  warnpc $FF75

; ---------------------------------------------------------------------------
; Bank $27 (free in MM4 from $B7C0)
; ---------------------------------------------------------------------------
bank $27
org $B7C0
Core_FarDispatch:
  LDY {QFAR}
  LDA Core_FarLo,y
  STA {QPTR}
  LDA Core_FarHi,y
  STA {QPTR}+1
  JMP ({QPTR})
Core_FarLo:
  db Core_HUD, Core_HUDRev, Core_Save, Core_Title, Shovel_SelectTramp, Quote_BossBegin, Core_ResetTramp, Core_Guard, Core_BossDefeat, Wire_Update, Wire_Tumble, Ending_Doctor
Core_FarHi:
  db Core_HUD>>8, Core_HUDRev>>8, Core_Save>>8, Core_Title>>8, Shovel_SelectTramp>>8, Quote_BossBegin>>8, Core_ResetTramp>>8, Core_Guard>>8, Core_BossDefeat>>8, Wire_Update>>8, Wire_Tumble>>8, Ending_Doctor>>8

; Run routine A of the $8800 JMP table in bank Y (mapped at $8000), the caller's
; $8000 bank back after. X is preserved.
Quote_BankY:
  STY {QBANK}
  STA {QB46}
  ASL
  ADC {QB46}                    ; x3: a JMP each
  STA {QPTR}
  LDA #$88
  STA {QPTR}+1
  LDA $F5
  PHA
  LDA {QBANK}
  STA $F5
  JSR Bank_Apply
  JSR .go
  PLA
  STA $F5
  JMP Bank_Apply
.go:
  JMP ({QPTR})
Quote_Bank49:
  LDY #$49
  JMP Quote_BankY

Core_Hooks:
  LDA {SHAKE}                   ; Shovel Knight's pile drive: the ground shakes (weapons_mm.asm)
  BEQ +
  DEC {SHAKE}
  AND #$02
  STA $FA                       ; MM4's Y scroll, 0 in side-scrolling rooms; 0 again at the end
+
  LDA #0
  LDY #$50
  JSR Quote_BankY               ; Plains waterfalls and split, desert animation, Doc chain
  LDA $22
  CMP #4                        ; the data centre: no Shovel Knight, and no time to spare
  BEQ +
  LDA #0
  LDY #$4E
  JSR Quote_BankY               ; Shovel Knight intro/pose tile stream
+
  INC {QFR}
  RTS

; MM4's sprite build, both orders (X/Y free, OAM index in $97)
Core_HUD:
  JSR Core_Hooks
  LDX #$00
  STX $10
-
  JSR Core_Bar
  INC $10
  LDX $10
  CPX #$03
  BNE -
  JMP Core_Rain
Core_HUDRev:
  JSR Core_Hooks
  LDX #$02
  STX $10
-
  JSR Core_Bar
  DEC $10
  LDX $10
  BPL -                         ; (on to Core_Rain)
Core_Rain:
  LDA $7FC0
  BEQ +
  LDA #2
  LDY #$46
  JSR Quote_BankY
+
  LDA $22
  CMP #6
  BNE +
  LDX $97
  BEQ +                         ; OAM full
  LDA #0
  LDY #$45
  JSR Quote_BankY               ; Mad Forest: CV3's enemies (madforest_cv3.asm CB_Draw)
Core_CBDrawRet:                 ; (tools/profile_madforest.py)
  STX $97
+
  RTS

; MM4's HUD_DrawBar ($3E:DF00): one 7-sprite bar, value from $B0[$0130,x & $7F]
Core_Bar:
  LDA $0130,x
  BPL .rts
  CMP #$8E                      ; the agents draw their own (agents.asm)
  BEQ .rts
  TAY
  LDA $0030,y                   ; ($B0-$BF)
  AND #$7F
  CPX #$02                      ; the boss bar: 31 HP over MM4's 28 units
  BNE +
  AND #$1F
  TAY
  LDA Core_Scale31,y
+
  STA $00
  LDA Core_BarTile,x
  STA $01
  LDA Core_BarX,x
  STA $02
  LDX $97
  BEQ .done
  CPX #$E5                      ; room for all of it?
  BCS +
  JMP $6D00+Bar_Fast-Fast_Src   ; draw_fast.asm
+
  LDA #$48
  STA $03
.spr:
  LDA $01
  STA $0202,x
  LDA $02
  STA $0203,x
  LDA $03
  STA $0200,x
  LDY #$04
  LDA $00
  SEC
  SBC #$04
  BCS +
  LDY $00
  LDA #$00
+
  STA $00
  TYA
  ORA #$80
  STA $0201,x
  INX
  INX
  INX
  INX
  BEQ .done
  LDA $03
  SEC
  SBC #$08
  STA $03
  CMP #$10
  BNE .spr
.done:
  STX $97
.rts:
  RTS
; HP x 28 / 31, at least 1 while alive: full only at 31
Core_Scale31:
  db 0, 1, 1, 2, 3, 4, 5, 6, 7, 8, 9, 9, 10, 11, 12, 13
  db 14, 15, 16, 17, 18, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28
Core_BarTile:
  db $01, $00, $02
Core_BarX:
  db $18, $10, $28

; Common native boss entrance ($3F:FDC5, boss_health.asm), including fortress/refight bosses.
Quote_BossBegin:
  STX $0146
  LDA #{QBOSS_MAX}
  STA $0450,x
  LDA #$09
  STA $30
  RTS

Core_Save:
  LDA #$00                      ; -> Core_Save49
  JMP Quote_Bank49
Core_Title:
  LDA #$01                      ; -> Core_Title49
  JMP Quote_Bank49
Core_Guard:
  ; The Doctor's Red Crystal ($BB, $0468 = 3) hovers in front of him and only shows where he goes:
  ; shots pass it, instead of bouncing off as they do from his bats and waves (same type). On the
  ; stack: Quote_FarCall's return, $F6, Core_DamageHook's, then $3A:$8150; $81B1 there = no hit.
  LDA $0300,x
  CMP #$BB
  BNE +
  LDA $0468,x
  CMP #3
  BNE +
  TXA
  TAY
  TSX
  LDA #$B1
  STA $0106,x
  TYA
  TAX
  RTS
+
  LDA #$00                      ; -> Doc_HealGuard (docrobot.asm) -> Mario_Guard (mario.asm)
  LDY #$46
  JMP Quote_BankY
Core_ResetTramp:                ; RESET -> Quote_Reset49 (plains_split.asm), then the boss theme
  LDA #10
  JSR Quote_Bank49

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
; Enemy_TakeDamage has applied the shot multiplier and checked invulnerability.
; Only the midpoint must keep its object alive through the zero-HP check at $8382.
Core_BossDefeat:
  LDA $22
  CMP #7
  BNE .normal
  LDA $F9
  CMP #15
  BNE .normal
  LDA $0300,x
  CMP #$71
  BNE .normal
  INC $0450,x
  LDA #2
  STA $60DE                    ; Doc_Main enters Mid_Break on the next tick
  RTS
.normal:
  LDA #0
  STA $0540,x
  STA $0570,x
  RTS
incsrc ../hack/wire.asm
Core27End:
  warnpc $C000

; ---------------------------------------------------------------------------
; Bank $46: damage guards (docrobot.asm, mario.asm), entry 0
; ---------------------------------------------------------------------------
bank $46
org $8800
  JMP Wpn_DamageMod             ; weapons_mm.asm, then Doc_HealGuard -> Mario_Guard
  JMP Wire_Tick
  JMP Wire_Draw
  JMP Doc_HealGuard
Core46End:

; ---------------------------------------------------------------------------
; Bank $49: save / title bodies. Entries 9 (Shovel_SelectNames, stage_select.asm) and
; 10 (Quote_Reset49, plains_split.asm) are written by those files.
; ---------------------------------------------------------------------------
bank $49
org $8800
  JMP Core_Save49
  JMP Core_Title49
  JMP Core_Rts49
  JMP Core_Rts49
  JMP Core_Rts49
  JMP Core_Rts49
  JMP Core_Rts49
  JMP Core_Rts49
  JMP Core_Rts49
org $8821
; stage select: a stage was picked (replaces MM4's confirm sound)
Core_Save49:
  TXA
  PHA
  LDA $A1
  STA {SAVE}+0
  LDA $A2
  STA {SAVE}+1
  LDA $A9
  STA {SAVE}+2
  LDA $AA
  STA {SAVE}+3
  LDX #$0F
-
  LDA $B0,x
  STA {SAVE}+4,x
  DEX
  BPL -
  LDA $60E7
  STA $60E8
  LDA {VK_CRACKS}
  ASL
  ORA #$01
  STA {SAVE_OK}
  PLA
  TAX
  LDA #$2A                      ; MM4's confirm sound, as before
  JMP Sound_Play

; title: an option was chosen (replaces MM4's confirm sound). Cursor y:
;   $97 PRESS START  new game
;   $A7 PASS WORD    MM4's password screen
;   $B7 CONTINUE     the saved game (or a new game if there is none)
; MM4's code then goes to stage select for $97 and to the password screen
; otherwise, so CONTINUE moves the cursor back to $97 once it has loaded.
Core_Title49:
  TXA
  PHA
  LDA #$2A
  JSR Sound_Play
  LDA #0
  STA {VK_CRACKS}
  STA $60E7
  STA $7FC0
  LDA $0200
  CMP #$B7
  BNE .done
  LDA #$97                      ; continue -> stage select
  STA $0200
  LDA {SAVE_OK}
  LSR
  BCC .done
  CMP #4
  BCS .done
  STA {VK_CRACKS}
  LDA $60E8
  AND #3
  STA $60E7
  LDA {SAVE}+0
  STA $A1
  LDA {SAVE}+1
  STA $A2
  LDA {SAVE}+2
  STA $A9
  LDA {SAVE}+3
  STA $AA
  LDX #$0F
-
  LDA {SAVE}+4,x
  STA $B0,x
  DEX
  BPL -
.done:
  PLA
  TAX
Core_Rts49:
  RTS
Core49End:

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
  LDA #$03                      ; -> Core_Title
  JSR Quote_FarCall
org $80E9                       ; stage select: stage chosen
  LDA #$02                      ; -> Core_Save
  JSR Quote_FarCall
