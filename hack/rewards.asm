; Phase 9. Boss state $A9 is the source of truth for permanent upgrades.
; Stage order: Bright, Toad, Drill, Pharaoh, Ring, Dust, Dive, Skull.
; Four bosses (user, 2026-10-30): Bright, Ring, Dust and Dive are cut (always counted as
; beaten, shovel_names.asm) and give nothing; their rewards moved, two per boss:
; Toad: Missile +5 and Capsule +4; Drill: Whimsical Star (3 absorbed hits) and Capsule;
; Pharaoh: Capsule and Missile; Skull: Arms Barrier and Capsule.

; Bank $27 dispatch bridges. Save/title bodies moved to $49 to free shared space.
bank $27
org Quote_MissileEnd
Reward_ContactTramp:
  LDA #$02
  JMP Quote_Bank49
Reward_AwardTramp:
  LDA #$03
  JMP Quote_Bank49
Reward_HealthTramp:
  LDA #$04
  JMP Quote_Bank49
Reward_FrameTramp:
  LDA #$05
  JMP Quote_Bank49
Reward_ExpTramp:
  LDA #$06
  JMP Quote_Bank49
Reward_TankTramp:
  LDA #$07
  JMP Quote_Bank49
Reward_TextTramp:
  LDA #$08
  JMP Quote_Bank49
Reward_BridgesEnd:
  warnpc $C000

; Replace only the contact HP subtraction; the existing hurt/death states remain.
bank $3A
org $81D6
  STY {QARG}                    ; enemy type -> copied contact table in $49
  LDA #$0F
  JSR Quote_FarCall
  LDA $0F                       ; 0 ignore, 1 hurt, 2 fatal
  BEQ $823E
  CMP #$02
  BEQ $823F
  JMP $81F4
Reward_HealthStub:
  STY {QARG}                    ; pickup animation $1A large / $1B small
  LDA #$11
  JSR Quote_FarCall
  JMP $BC3B                     ; existing pickup cleanup
  warnpc $81F5

bank $3B
org $BC11
  JMP Reward_HealthStub
  NOP

bank $39
org $8CBC                       ; first boss clear only (MM4 checks $A9 beforehand)
  LDA #$10
  JSR Quote_FarCall
  NOP
  NOP                           ; wrapper also performs $C457 and sets $97 = 4
org $8D72                       ; replace the old weapon grant and weapon-name line
  LDA #$15
  JSR Quote_FarCall
  JMP $8D7F

bank $3C
org $96E8                       ; E-tank: refill base HP and reserve, keeping refill ticks
  LDA #$14
  JSR Quote_FarCall
  LDA $0F
  BEQ $96DD                     ; no tank or already full: remain in menu
  JMP $970F                     ; original post-refill menu cleanup

bank $49
org $8800
Quote49_Table:
  JMP Quote_Save49
  JMP Quote_Title49
  JMP Reward_Contact
  JMP Reward_Award
  JMP Reward_Health
  JMP Reward_Frame
  JMP Reward_Exp
  JMP Reward_Tank
  JMP Reward_Text

org $8900
Reward_New:
  LDA #$00
  STA {RMASK}
  STA {RCAP}
  STA {RHP}
  STA {RFLAGS}
  STA {RSTAR}
  STA {RSTATE}
  LDA #10
  STA {RMAX}
  LDA #$D9
  STA {RVER}
  RTS

Reward_Ensure:
  LDA {RVER}
  CMP #$D9
  BEQ .rts
  JSR Reward_New
.rts:
  RTS

; Rebuild permanent capacities/flags from cleared bosses, including legacy saves
; and passwords. Grant only the newly added reserve capacity / newly owned stars.
Reward_Reconcile:
  JSR Reward_Ensure
  LDA $A9                       ; the cut bosses always count as beaten (passwords, saves)
  ORA #$71
  STA $A9
  CMP {RMASK}
  BNE +
  RTS
+
  TXA
  PHA
  LDA {RCAP}
  STA $08
  LDA #$00
  STA {RCAP}
  LDA #10
  STA {RMAX}
  LDA $A9
  STA {RMASK}
  STA $09
  LDX #$00
.boss:
  LSR $09
  BCC .next
  LDA Reward_Kinds,x
  JSR Reward_Grant
  LDA Reward_Kinds2,x
  JSR Reward_Grant
.next:
  INX
  CPX #$08
  BCC .boss
  LDA {RCAP}
  SEC
  SBC $08
  BCC .clamp
  CLC
  ADC {RHP}
  STA {RHP}
.clamp:
  LDA {RHP}
  CMP {RCAP}
  BCC +
  LDA {RCAP}
  STA {RHP}
+
  LDA {RFLAGS}
  STA $08
  LDA #$00
  STA {RFLAGS}
  LDA $A9
  AND #$80
  BEQ +
  INC {RFLAGS}                  ; Skull: Arms Barrier
+
  LDA $A9
  AND #$04
  BEQ .nostar
  LDA {RFLAGS}
  ORA #$02
  STA {RFLAGS}
  LDA $08
  AND #$02
  BNE .done
  LDA #$03
  STA {RSTAR}
  BNE .done
.nostar:
  LDA #$00
  STA {RSTAR}
.done:
  PLA
  TAX
  RTS

Reward_Kinds:                   ; 1 capsule, 2 missile pack (3 barrier, 4 star: flags below)
  db 0, 2, 4, 1, 0, 0, 0, 3
Reward_Kinds2:
  db 0, 1, 1, 2, 0, 0, 0, 1

; A = reward kind: 1 capsule (+4 reserve capacity), 2 missile pack (+5 missiles)
Reward_Grant:
  CMP #$01
  BNE .missile
  LDA {RCAP}
  CLC
  ADC #$04
  STA {RCAP}
  RTS
.missile:
  CMP #$02
  BNE .rts
  LDA {RMAX}
  CLC
  ADC #$05
  STA {RMAX}
.rts:
  RTS

Reward_StagePick:
  JSR Reward_Reconcile
  LDA {RCAP}
  STA {RHP}                     ; stage starts refill health, including reserve
  LDA #$00
  STA {RSTATE}
  RTS

Reward_Save:
  LDA #$D9
  STA {RSAVE}
  LDA {RHP}
  STA {RSAVE}+1
  LDA {RSTAR}
  STA {RSAVE}+2
  RTS

Reward_Load:
  JSR Reward_New
  JSR Reward_Reconcile
  LDA {RSAVE}
  CMP #$D9
  BNE .rts                      ; older save: derive upgrades, start with full reserve
  LDA {RSAVE}+1
  CMP {RCAP}
  BCC +
  LDA {RCAP}
+
  STA {RHP}
  LDA {RFLAGS}
  AND #$02
  BEQ .rts
  LDA {RSAVE}+2
  CMP #$04
  BCC +
  LDA #$03
+
  STA {RSTAR}
.rts:
  RTS

Reward_Award:
  JSR Reward_Reconcile
  JSR $C457                     ; displaced original screen transition
  LDA #$04
  STA $97
  RTS

; X = colliding object. QARG = type. No change to MM4's hazards/death triggers.
Reward_Contact:
  TXA
  PHA
  JSR Reward_Ensure
  LDY {QARG}
  LDA Reward_ContactDamage,y
  BEQ .ignore
  STA {QARG}
  LDA #$00
  STA $AD                       ; original contact handler's reset
  LDA {RSTAR}
  BEQ .reserve
  DEC {RSTAR}                   ; one star absorbs this whole contact hit
  JMP .hurt
.reserve:
  LDA {RHP}
  SEC
  SBC {QARG}
  BCC .spill
  STA {RHP}
  JMP .exp
.spill:
  EOR #$FF
  CLC
  ADC #$01
  STA $08                       ; damage remaining after reserve
  LDA #$00
  STA {RHP}
  LDA $B0
  AND #$1F
  SEC
  SBC $08
  BEQ .dead
  BCC .dead
  ORA #$80
  STA $B0
.exp:
  LDA #$02                      ; existing EXP-loss path, including Arms Barrier
  JSR Quote_FarCall
.hurt:
  LDA #$24
  JSR Sound_Play
  LDA #$01
  BNE .result
.dead:
  LDA #$02
  BNE .result
.ignore:
  LDA #$00
.result:
  STA $0F
  PLA
  TAX
  RTS

; Health drops fill the 28-HP base first, then the reserve, retaining pickup sizes.
Reward_Health:
  TXA
  PHA
  JSR Reward_Ensure
  LDA #$02
  LDY {QARG}
  CPY #$1A
  BNE +
  LDA #10
+
  STA $08
.point:
  LDA $B0
  AND #$1F
  CMP #28
  BCS .reserve
  CLC
  ADC #$01
  ORA #$80
  STA $B0
  JMP .next
.reserve:
  LDA {RHP}
  CMP {RCAP}
  BCS .done
  INC {RHP}
.next:
  DEC $08
  BNE .point
.done:
  LDA #$29
  JSR Sound_Play
  PLA
  TAX
  RTS

; Full weapon bar + another crystal: regain one absorbed star (at most three).
Reward_Exp:
  LDA {RFLAGS}
  AND #$02
  BEQ .rts
  LDA {RSTAR}
  CMP #$03
  BCS .rts
  INC {RSTAR}
.rts:
  RTS

Reward_Frame:
  JSR Reward_Reconcile
  LDA $30
  CMP #$07
  BNE .respawn
  LDA #$00
  STA {RHP}
  STA {RSTAR}
  LDA #$01
  STA {RSTATE}
.respawn:
  LDA $30
  CMP #$0A
  BNE .state
  LDA {RSTATE}
  BEQ .state
  LDA {RCAP}
  STA {RHP}
  LDA #$00
  STA {RSTATE}
.state:
  LDA $0130
  BMI +
  RTS
+
  LDX $97
  LDA {RCAP}
  BEQ .stars
  LDA #48                       ; separate reserve row: +nn/nn, six sprites maximum
  STA $0C
  LDA #16
  STA $0B
  LDA #$01
  STA $0A
  LDA #{TXT_PLUS}
  JSR Quote_Spr
  LDA {RHP}
  JSR Quote_Num2
  LDA #{HUD_SLASH}
  JSR Quote_Spr
  LDA {RCAP}
  JSR Quote_Num2
.stars:
  STX $97
  LDA $30
  CMP #$06
  BCS .rts                      ; hide during hurt/death/teleport
  LDA {RSTAR}
  BEQ .rts
  STA $0D
  LDA {QFR}
  LSR
  LSR
  LSR
  AND #$07
  STA $0E
.orbit:
  LDY $0E
  LDA $0330
  SEC
  SBC $FC
  CLC
  ADC Reward_OrbitX,y
  SEC
  SBC #$04
  STA $0B
  LDA $0378
  CLC
  ADC Reward_OrbitY,y
  SEC
  SBC #12
  STA $0C
  LDA #$01
  STA $0A
  LDA #{HUD_STAR}
  JSR Quote_Spr
  LDA $0E
  CLC
  ADC #$03
  AND #$07
  STA $0E
  DEC $0D
  BNE .orbit
  STX $97
.rts:
  RTS
Reward_OrbitX:
  db 16, 11, 0, -11, -16, -11, 0, 11
Reward_OrbitY:
  db 0, 11, 16, 11, 0, -11, -16, -11

; E-tank use from the menu; cannot consume one when both health pools are full.
Reward_Tank:
  JSR Reward_Ensure
  LDA #$00
  STA $0F
  LDA $A2
  BEQ .rts
  LDA $B0
  CMP #$9C
  BNE .use
  LDA {RHP}
  CMP {RCAP}
  BEQ .rts
.use:
  DEC $A2
.tick:
  LDA $B0
  CMP #$9C
  BCS .reserve
  INC $B0
  JMP .sound
.reserve:
  LDA {RHP}
  CMP {RCAP}
  BCS .done
  INC {RHP}
.sound:
  LDA #$29
  JSR Sound_Play
  LDX #$08
  JSR $FF15                     ; same per-point delay as MM4's refill animation
  JMP .tick
.done:
  LDA #$01
  STA $0F
.rts:
  RTS

; Use MM4's weapon-get font (A=$80, space=$9A), replacing its second text line.
Reward_Text:
  LDY $22
  CPY #$08
  BCC +
  RTS
+
  LDA Reward_NameLo,y
  STA $02
  LDA Reward_NameHi,y
  STA $03
  LDA #$8F                      ; first reward on MM4's weapon-name line
  JSR Reward_Line
  LDY $22
  LDA Reward_Name2Lo,y
  STA $02
  LDA Reward_Name2Hi,y
  STA $03
  LDA #$CF                      ; second reward on the line below
Reward_Line:
  STA $0781
  LDA #$21
  STA $0780
  LDA #$00
  STA $0782
  LDY #$00
.char:
  LDA ($02),y
  CMP #$FF
  BEQ .rts
  STA $0783
  LDA #$FF
  STA $0784
  STA $19
  LDA #$35
  JSR Sound_Play
  LDX #$0A
  JSR $FF15
  INC $0781
  INY
  BNE .char
.rts:
  RTS
Reward_NameLo:
  db Reward_NoName, Reward_MissileName, Reward_StarName, Reward_CapsuleName, Reward_NoName, Reward_NoName, Reward_NoName, Reward_BarrierName
Reward_NameHi:
  db Reward_NoName>>8, Reward_MissileName>>8, Reward_StarName>>8, Reward_CapsuleName>>8, Reward_NoName>>8, Reward_NoName>>8, Reward_NoName>>8, Reward_BarrierName>>8
Reward_Name2Lo:
  db Reward_NoName, Reward_CapsuleName, Reward_CapsuleName, Reward_MissileName, Reward_NoName, Reward_NoName, Reward_NoName, Reward_CapsuleName
Reward_Name2Hi:
  db Reward_NoName>>8, Reward_CapsuleName>>8, Reward_CapsuleName>>8, Reward_MissileName>>8, Reward_NoName>>8, Reward_NoName>>8, Reward_NoName>>8, Reward_CapsuleName>>8
Reward_NoName:
  db $FF
Reward_CapsuleName:
  db $8B,$88,$85,$84,$9A,$82,$80,$8F,$92,$94,$8B,$84,$FF
Reward_MissileName:
  db $8C,$88,$92,$92,$88,$8B,$84,$9A,$8F,$80,$82,$8A,$FF
Reward_StarName:
  db $96,$87,$88,$8C,$92,$88,$82,$80,$8B,$9A,$92,$93,$80,$91,$FF
Reward_BarrierName:
  db $80,$91,$8C,$92,$9A,$81,$80,$91,$91,$88,$84,$91,$FF

; Existing save/title bodies relocated here; the public bank-$27 entry labels
; remain compatible. $A000 stays mapped to $27 for their shared helpers/data.
; stage select: a stage was picked (replaces MM4's confirm sound)
Quote_Save49:
  TXA
  PHA
  JSR Reward_StagePick
  JSR Quote_SyncWeapon          ; equipped weapon's values are now in QLV/QEXP...
  LDY {QCUR}
  LDA {QLV}                     ; ...and filed in the tables
  STA {LVTAB},y
  LDA {QEXP}
  STA {EXTAB},y
  LDA {RMAX}                    ; expanded Missile Launcher capacity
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
  JSR Reward_Save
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
Quote_Title49:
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
  JSR Reward_Load
  JMP .cur
.fresh:
  JSR Reward_New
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
Reward_CodeEnd:
  warnpc $9E00
