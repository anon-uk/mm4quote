; Phase 5a: EXP crystals and Polar Star levels (docs/PHASE5.md)
;
; * Every enemy that explodes (not bosses) is worth EXP = its contact damage / 2,
;   at least 1. When it drops no item, the explosion becomes an EXP crystal
;   (type-2 object, Cave Story's spinning crystal) that pops up, bounces twice,
;   blinks and vanishes after ~8 s. Touch it to collect.
; * Polar Star levels as in Cave Story: 10 EXP to Lv2, 20 to Lv3, Lv3 bar holds 10.
;   Levelling up resets EXP to 0.
; * Getting hurt with the Polar Star equipped loses EXP equal to the damage and
;   can drop a level.

define QEXP  $6006              ; EXP within the current level (battery save RAM, save.asm)
; Phase 9 live reward state (outside the music/menu scratch area).
define RVER   $6070
define RMASK  $6071
define RCAP   $6072
define RHP    $6073
define RFLAGS $6074             ; bit 0 Arms Barrier, bit 1 Whimsical Star
define RMAX   $6075             ; Missile Launcher capacity, 10/15/20
define RSTAR  $6076
define RSTATE $6077             ; pending respawn after a death (not ordinary teleports)
define RSAVE  $6080             ; version, current reserve, current stars
define QCUR  $6007              ; weapon whose level/EXP are in QLV/QEXP (Quote_SyncWeapon)
define LVTAB $6030              ; level of every weapon, indexed by $A0 ($6030-$603F)
define EXTAB $6040              ; EXP of every weapon ($6040-$604F)
define QARG  $05D5              ; argument for far calls into bank $27
define QBOSS_MAX 31             ; user: maximum five-bit boss HP (2026-10-30)
define QFAR  $05D6              ; Quote_FarCall: routine number
define QPTR  $05E0              ; Quote_FarDispatch: jump pointer ($05E0-$05E1)
; HUD / level-up feedback state (hud.asm)
define QCT  $05D9               ; LEVEL UP/DOWN text timer (0 = none)
define QCK  $05DA               ; 0 = LEVEL UP, 5 = LEVEL DOWN (offset into Quote_TxtTiles)
define QCX  $05DB               ; text screen position
define QCY  $05DC
define QPT  $05DD               ; "+N" timer
define QPN  $05DE               ; N
define QFR  $05DF               ; frame counter (blinking)
; Phase 8 weapons (weapons.asm)
define QTILES $05E2             ; weapon tile page in PPU $1900 (index into Quote_PageBank/Src), $FF = unknown
define QTWANT $05E3             ; page being streamed in
define QTPOS  $05E4             ; bytes of it sent so far
define QB46   $05E5             ; Quote_Bank46: routine number
define QVSET  $05E6             ; RAM terrain probe sets $3E (down, $05E6-8) and $3F (up, $05E9-B)
define QYS    $05EC             ; Fireball: Y speed before the vertical move ($05EC-D)
define QBON   $05EE             ; boss bar: 1 once shown this fight
define QBR    $05EF             ; boss bar: damage trail, in bar units
define QBC    $05F0             ; boss bar: frames since the boss was last hit
define QBANK  $05F6             ; Quote_BankY: the bank to call into
define QGATE  $6093             ; blade.asm: a hit zeroed only because it wasn't a Cave Story frame
define QREN   $05FD             ; fire cooldown frames (weapons.asm Quote_Trigger)
define QEXPU  $05FC             ; HUD EXP bar fill this frame, 0-12 (weapons.asm Quote_ExpUnits)

; ---------------------------------------------------------------------------
; Fixed bank: MM4's HUD code moves to bank $27; its 125 bytes hold the stubs
; ---------------------------------------------------------------------------
bank $3E
org $DEE2                       ; HUD_DrawBars (sprite build)
  LDA #$00                      ; -> Quote_HUD
  BEQ Quote_FarCall
org $DEF2                       ; HUD_DrawBarsReverse (sprite build, other order)
  LDA #$00
; Call routine A of Quote_FarTable in bank $27, then put the caller's bank back.
; X is preserved (Y is not).
Quote_FarCall:
  STA {QFAR}
  LDA $F6
  PHA
  LDA #$27
  STA $F6
  JSR Bank_Apply
  JSR Quote_FarDispatch
  PLA
  STA $F6
  JMP Bank_Apply

; Enemy_TakeDamage, enemy just died (Y unused, X = slot): remember its EXP
Quote_DeathStub:
  LDY $0300,x
  LDA $8413,y                   ; contact damage (bank $3A is mapped here)
  LSR
  BNE +
  LDA #$01
+
  STA $04F8,x
  JMP Obj_Delete

; Explosion_DropRoll found no item: become an EXP crystal
Quote_ToCrystal:
  LDA $04F8,x
  BEQ .del
  LDA #$01                      ; -> Quote_CrystalInit
  JMP Quote_FarCall
.del:
  JMP Obj_Delete

; Player_TouchEnemy, Quote survived the hit (Y = enemy type)
Quote_HurtStub:
  LDA $8413,y
  STA {QARG}
  LDA #$02                      ; -> Quote_LoseExp
  JSR Quote_FarCall
  LDA #$24                      ; MM4's hurt sound, as before
  JMP Sound_Play

; RESET, after MM4's RAM clear and bank setup ($3F:FE7F, MM4's JSR $C421 there):
; Quote_Reset49 (bank $49, plains_split.asm) turns on MMC3 save RAM, clears Quote's
; save on first boot and installs the Plains sky/ground split code at $7F00.
Quote_ResetHook:
  JSR $C421
Quote_Reset:
  LDA #24                       ; -> Quote_ResetTramp -> Quote_Reset49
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
Quote_HUDFixedEnd:
  warnpc $DF5F

bank $3F
org $FE02                       ; RESET: MM4's own LDA #$08 / STA $2000 again
  LDA #$08
  STA $2000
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
  warnpc $FF75                  ; (exact fit: ends at $FF73)

; --- hooks ---
bank $3A
org $838A                       ; Enemy_TakeDamage: HP reached 0
  JSR Quote_DeathStub
  NOP
  NOP
  NOP
org $81EF                       ; Player_TouchEnemy: hurt sound
  JSR Quote_HurtStub
  NOP
  NOP
bank $3B
org $BB9B                       ; Explosion_DropRoll: no item
  JMP Quote_ToCrystal

; ---------------------------------------------------------------------------
; Bank $27
; ---------------------------------------------------------------------------
bank $27
org Quote_Bank27End

Quote_FarDispatch:
  LDY {QFAR}
  LDA Quote_FarLo,y
  STA {QPTR}
  LDA Quote_FarHi,y
  STA {QPTR}+1
  JMP ({QPTR})
Quote_FarLo:
  db Quote_HUD, Quote_CrystalInit, Quote_LoseExp, Quote_Save, Quote_Title, Quote_Damage, Quote_ShotHit, Quote_CSFire, Quote_QuickSwitch, Quote_MenuOpen, Quote_MenuFrame, Quote_MissileDeflect, Quote_AmmoPickup, Quote_MenuClose, Quote_BoostTramp, Reward_ContactTramp, Reward_AwardTramp, Reward_HealthTramp, Reward_FrameTramp, Reward_ExpTramp, Reward_TankTramp, Reward_TextTramp, Shovel_SelectTramp, Quote_BossBegin, Quote_ResetTramp
Quote_FarHi:
  db Quote_HUD>>8, Quote_CrystalInit>>8, Quote_LoseExp>>8, Quote_Save>>8, Quote_Title>>8, Quote_Damage>>8, Quote_ShotHit>>8, Quote_CSFire>>8, Quote_QuickSwitch>>8, Quote_MenuOpen>>8, Quote_MenuFrame>>8, Quote_MissileDeflect>>8, Quote_AmmoPickup>>8, Quote_MenuClose>>8, Quote_BoostTramp>>8, Reward_ContactTramp>>8, Reward_AwardTramp>>8, Reward_HealthTramp>>8, Reward_FrameTramp>>8, Reward_ExpTramp>>8, Reward_TankTramp>>8, Reward_TextTramp>>8, Shovel_SelectTramp>>8, Quote_BossBegin>>8, Quote_ResetTramp>>8

 ; Common native boss entrance ($3F:FDC5), including fortress/refight bosses.
Quote_BossBegin:
  STX $0146
  LDA #{QBOSS_MAX}
  STA $0450,x
  LDA #$09
  STA $30
  RTS

; The explosion in slot X turns into a crystal ($04F8,x = its EXP).
Quote_CrystalInit:
  LDA #$02
  STA $0300,x                   ; type 2: runs Quote_ShotAI -> Quote_CrystalAI
  LDA #$00
  STA $05A0,x                   ; reload the AI pointer from the type table
  STA $0408,x
  STA $0468,x                   ; bounces so far
  STA $0498,x                   ; frame counter
  STA $03A8,x
  STA $03C0,x
  LDA #$FF
  STA $0480,x                   ; life, counted down every 2nd frame
  LDA #$80
  STA $03D8,x                   ; pop up at 1.5 px/f
  LDA #$01
  STA $03F0,x
  LDA $0528,x
  ORA #$80
  STA $0528,x
  LDA #$4A                      ; spinning crystal
  JMP Obj_SetAnim

Quote_CrystalAI:
  INC $0498,x
  LDA $0498,x
  AND #$01
  BNE .alive
  DEC $0480,x
  BNE .alive
  JMP Obj_Delete
.alive:
  LDA $0480,x                   ; blink during the last ~1.5 s
  CMP #$30
  BCS .vis
  LDA $0498,x
  AND #$02
  BEQ .hide
.vis:
  LDA $0528,x
  ORA #$80
  BNE .show
.hide:
  LDA $0528,x
  AND #$7F
.show:
  STA $0528,x

  LDA $99                       ; lighter gravity, like Cave Story's crystals
  PHA
  LDA #$10
  STA $99
  LDY #$14                      ; small-item probe set, as MM4's pickups
  JSR $F0F8                     ; Obj_MoveVertical
  PLA
  STA $99
  BCC .air
  LDA $0468,x                   ; landed: bounce twice
  CMP #$02
  BCS .air
  INC $0468,x
  LDA #$0B
  STA $03D8,x
  LDA #$01
  STA $03F0,x
.air:
  LDA $0528,x                   ; can only be touched while drawn
  BPL .rts
  JSR Player_OverlapObj
  BCS .rts
  LDA {QPN}                     ; "+N" above Quote (hud.asm)
  CLC
  ADC $04F8,x
  CMP #99
  BCC +
  LDA #99
+
  STA {QPN}
  LDA #$24                      ; 36 frames (Cave Story: 30 at 50 fps)
  STA {QPT}
  LDA $04F8,x
  JSR Quote_AddExp
  LDA #$29                      ; MM4's energy tick
  JSR Sound_Play
  JMP Obj_Delete
.rts:
  RTS

; Cave Story: each weapon keeps its own level and EXP. QLV/QEXP hold the equipped
; weapon's; when $A0 changes they are filed away and the new weapon's loaded.
Quote_SyncWeapon:
  LDA $A0
  CMP {QCUR}
  BEQ .rts
  LDY {QCUR}
  CPY #$10
  BCS .load
  LDA {QLV}
  STA {LVTAB},y
  LDA {QEXP}
  STA {EXTAB},y
.load:
  LDY $A0
  STY {QCUR}
  LDA {LVTAB},y
  CMP #$03
  BCC +
  LDA #$00                      ; (never trust a corrupt level)
+
  STA {QLV}
  LDA {EXTAB},y
  STA {QEXP}
.rts:
  RTS

; A = EXP to add (to the equipped weapon)
Quote_AddExp:
  PHA
  JSR Quote_SyncWeapon
  PLA
  CLC
  ADC {QEXP}
  STA {QEXP}
  JSR Quote_NeedIdx              ; (X kept: the crystal)
  LDA {QLV}
  CMP #$02
  LDA {QEXP}
  BCC .grow
  CMP Quote_ExpNeed,y           ; Lv3: the bar just fills up
  BCC .rts
  LDA Quote_ExpNeed,y
  STA {QEXP}
  LDA #$13                      ; full Lv3 EXP: replenish one Whimsical Star
  JSR Quote_FarCall
.rts:
  RTS
.grow:
  CMP Quote_ExpNeed,y
  BCC .rts
  INC {QLV}
  LDA #$00
  STA {QEXP}
  JSR Quote_StartCaret          ; "LEVEL UP!" (A = 0)
  LDA #$1F                      ; level up: MM4's 1-up/E-tank sound
  JMP Sound_Play

; {QARG} = damage taken. Cave Story weapons lose it (weapons.asm, Quote_CSReady).
Quote_LoseExp:
  LDA {RFLAGS}
  AND #$01
  BEQ +
  LDA {QARG}                    ; Arms Barrier: ceil(damage / 2)
  LSR
  ADC #$00
  STA {QARG}
+
  LDY $A0
  LDA Quote_CSReady,y
  BEQ .rts
  JSR Quote_SyncWeapon
  LDA {QEXP}
  SEC
  SBC {QARG}
  STA {QEXP}
  BCS .rts                      ; still >= 0
  LDY {QLV}
  BEQ .zero                     ; Lv1: just empty the bar
  DEY
  STY {QLV}                     ; level down: fall back into the lower bar
  JSR Quote_NeedIdx
  CLC
  ADC Quote_ExpNeed,y
  BCS +
  LDA #$00
+
  STA {QEXP}
  LDA #$05
  JSR Quote_StartCaret          ; "LEVEL DOWN"
  LDA #$2B                      ; MM4's "dink"
  JMP Sound_Play
.zero:
  LDA #$00
  STA {QEXP}
.rts:
  RTS

; Y = $A0 x 3 + level (into Quote_ExpNeed). A, X kept.
Quote_NeedIdx:
  PHA
  LDA $A0
  ASL
  ADC $A0
  ADC {QLV}
  TAY
  PLA
  RTS
; EXP for Lv2, Lv3, and the Lv3 bar, per weapon (CSE2 MycParam.cpp gArmsLevelTable; also
; in menu.asm Menu_ExpNeed and weapons.asm Quote_ExpK, tools/test_exp.py checks they match)
Quote_ExpNeed:
  db 10, 20, 10                 ; 0 Polar Star
  db 10, 20, 10,  10, 20, 10,  10, 20, 10   ; 1-3 Rush (not shown)
  db 30, 40, 16                 ; 4 Snake
  db 10, 20, 20                 ; 5 Fireball
  db 10, 20, 10                 ; 6 Missile Launcher
  db 10, 20, 5                  ; 7 Bubbler
  db 10, 20, 10,  10, 20, 10    ; 8, 9 empty
  db 30, 60, 0                  ; 10 Blade
  db 40, 60, 200                ; 11 Spur

; (the HUD itself is in hud.asm)
Quote_Bank27End2:
  warnpc $C000
