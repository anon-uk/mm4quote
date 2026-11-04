; Phase 8: the Cave Story arsenal in MM4's 8 boss-weapon slots (PLAN.md, 'Revised scope')
;
; $A0:  0 Polar Star (MM4's buster), 4 Snake, 5 Fireball, 6 Missile Launcher, 7 Bubbler,
;       10 Blade, 11 Spur: MM4's boss-weapon slots 4-11 (Quote_IsCS). 8 and 9 stay empty
;       (save.asm Quote_Arsenal; MM4 has special cases for them). 1-3 Rush Coil / Jet /
;       Marine, 12 Wire and 13 Balloon retain MM4's routines (Jet/Balrog is slot 2).
;
; Damage has no weaknesses: every weapon reads the buster's table (bank $20,
; $B700[enemy type]), so only what can be hurt at all stays MM4's. The hit does
; that value x the weapon's Cave Story damage at its current level. Shots can hit
; several times (Cave Story's bullet life, Quote_ShotHit). Slots that
; still fire their MM4 weapon use the Cave Story damage of the weapon replacing them.

; ---------------------------------------------------------------------------
; Bank $3A: in the old charged-shot pierce check ($82EF-$830B)
; ---------------------------------------------------------------------------
bank $3A
org $8110                       ; Obj_UpdateAll: map the hitting weapon's damage table
  JSR Quote_DamageBank
  NOP

org $814E                       ; Obj_UpdateAll: shot hit an enemy
  JSR Quote_ShotDamage
  NOP
  NOP

org $82EF
  BNE $830C                     ; (Z=0 here) skip the charged-shot check
; Y = enemy type, damage table mapped. Returns the damage in A and $12, Z set if 0.
Quote_ShotDamage:
  LDA $B700,y
  STA $12
  BEQ .out                      ; can't be hurt: MM4's bounce
  LDA #$05                      ; -> Quote_Damage
  JSR Quote_FarCall
  LDA $12
.out:
  RTS

Quote_DamageEnd:
  warnpc $830C

org $830C                       ; shot hit an enemy: was JSR Obj_DeleteY ($FCCF)
  JSR Quote_ShotHitStub

; ---------------------------------------------------------------------------
; Fixed bank $3F (6 bytes after movement.asm)
; ---------------------------------------------------------------------------
bank $3F
org Quote_FixedEnd
Quote_ShotHitStub:
  LDA #$06                      ; -> Quote_ShotHit
  JMP Quote_FarCall
Quote_Fixed2End:
  warnpc $FFFA

; ---------------------------------------------------------------------------
; Bank $27
; ---------------------------------------------------------------------------
bank $27
org Quote_SaveEnd

; $12 = $12 x Cave Story damage[$A0][level] (bank $46: Quote_Damage46). X preserved.
Quote_Damage:
  LDA #$0B
  JMP Quote_Bank46

; Cave Story bullet life: a shot hits once per frame while it overlaps, and dies
; after its number of hits ($0450,y; MM4's shots leave it 0 = one hit).
Quote_ShotHit:
  LDY $10                       ; the shot
  LDA $0450,y
  BEQ .del
  SEC
  SBC #$01
  STA $0450,y
  BNE .rts
.del:
  JMP $FCCF                     ; Obj_DeleteY
.rts:
  RTS

; C set: B newly pressed and accepted. Cave Story takes a new press only 4 frames after
; the last one (Shoot.cpp ShootBullet, soft_rensha): 5 frames here, counted down by the HUD.
Quote_Trigger:
  LDA $14
  AND #$40
  BEQ .no
  LDA {QREN}
  BNE .no
  LDA #$05
  STA {QREN}
  SEC
  RTS
.no:
  CLC
  RTS

; A = a weapon ($A0): C set for the Cave Story slots (0, 4-11). A kept.
Quote_IsCS:
  CMP #$0C
  BCS .no
  CMP #$04
  BCS .rts
  CMP #$01
  BCC .yes
.no:
  CLC
  RTS
.yes:
  SEC
.rts:
  RTS
Quote_WeaponsEnd:
  warnpc $C000

; ===========================================================================
; Fireball ($A0 = 5), from CSE2 Shoot.cpp ShootBullet_FireBall and Bullet.cpp
; ActBullet_FireBall, 50 -> 60 fps (speeds x5/6, accelerations x25/36, times x6/5):
; * B fires; at most 2/3/4 on screen at Lv1/2/3. Up+B throws it up with Quote's own
;   X speed, Down+B (in the air) throws it down; otherwise it flies forward.
; * Speed 1.67 px/f; gravity 30/256 px/f^2, falling at most 1.66 px/f. It bounces
;   off floors (up at 1.67 px/f) and walls, lives 121 frames and 2 hits.
; * Lv1 orange, Lv2/3 blue (Quote's weapon palette, set per level). Each level's
;   look has its own weapon tile page, streamed in when the level changes (Quote_TileFrame).
; Not copied: Cave Story's Lv2/3 trail sparks (decoration only), and the break when
; squeezed between floor and ceiling or two walls in the same frame.
; ===========================================================================
define FB_LV1  $53              ; anims (quote2chr.py): Lv1 spin (mirrored by facing)
define FB_LV2L $54              ; Lv2/3 moving left
define FB_LV2R $55              ; Lv2/3 moving right (spins the other way, not mirrored)
define TILE_CHUNK 32            ; tile bytes streamed per frame (2 tiles), well inside vblank

; --- bank $3A ---------------------------------------------------------------
bank $3A
org $80A0                       ; Obj_UpdateAll: weapon 4's charged-shot path (Pharaoh Shot) is unused now
  db $FF                        ; (CMP #$04 -> CMP #$FF), freeing $80DB-$8107

org $80DB
; A shot that hits something it can't hurt: MM4 bounces it away (type 3); Cave
; Story's bullets vanish (NpcHit.cpp). C set = skip the bounce (shot already deleted).
Quote_Deflect:
  LDA $A0
  CMP #$0D
  BEQ .skip                     ; Balloon: as MM4
  CMP #$0C
  BCS .mm4                      ; Wire
  CMP #$04
  BCS .skip                     ; Cave Story weapons in the boss slots...
  CMP #$01
  BCC .skip                     ; ...and the Polar Star
.mm4:
  CLC
  RTS
.skip:
  SEC
  RTS
; A = bank $20 + table: the boss weapons use the buster's; Rush, Wire and Balloon keep theirs
Quote_DamageBank:
  LDA $11
  CMP #$04
  BCC +                         ; buster, Rush
  CMP #$0C
  BCS +                         ; Wire, Balloon
  LDA #$00
+
  ORA #$20
  RTS
Quote_Free3AEnd:
  warnpc $8108

org $817D                       ; was LDA $A0 / CMP #$0D / BEQ $81B2
  JSR Quote_Deflect
  BCS $81B2
  NOP

; --- bank $3C ---------------------------------------------------------------
bank $3C
org $91EF                       ; Player_FireWeapon, weapons 4-7
  db Quote_CSFireTramp, Quote_CSFireTramp, Quote_CSFireTramp, Quote_CSFireTramp
org $91FD
  db Quote_CSFireTramp>>8, Quote_CSFireTramp>>8, Quote_CSFireTramp>>8, Quote_CSFireTramp>>8
org $91F5                       ; Player_FireWeapon, weapons 10-11
  db Quote_CSFireTramp, Quote_CSFireTramp
org $9203
  db Quote_CSFireTramp>>8, Quote_CSFireTramp>>8
org $82B2                       ; after firing weapon 5 with Up held MM4 sets an anim (Ring
  db $FF                        ; Boomerang's): CMP #$05 -> CMP #$FF, never

org $97AD                       ; menu closed: MM4 loads the weapon's graphics set $30+$A0
  JSR Quote_EquipGfx
  NOP
  NOP
  NOP
  NOP
  NOP

org Quote_BusterEnd             ; rest of the old buster body
Quote_CSFireTramp:
  LDA #$07                      ; -> Quote_CSFire
  JMP Quote_FarCall
Quote_EquipGfx:
  LDA $A0
  ORA #$30
  TAX
  JSR $DA05
  LDA #$FF                      ; stream the weapon's page in (its set may be MM4's: $30)
  STA {QTILES}
  LDA #$0D                      ; -> Quote_MenuClose: the tiles the menu borrowed
  JMP Quote_FarCall
; Down+A on the ground (MM4's slide input): next weapon, then carry on as if A wasn't pressed
Quote_SwitchTramp:
  LDA #$08                      ; -> Quote_QuickSwitch
  JSR Quote_FarCall
  JMP $813B                     ; Player_GrabLadderBelow, the ground state's no-jump path
Quote_Bank3CEnd:
  warnpc $8DD4

; --- fixed banks: data only ---------------------------------------------------
bank $3E
org $D6DC                       ; terrain probe sets $3E/$3F (unused) -> RAM {QVSET}, set per object
  db $E6, $E9
org $D71C
  db $05, $05
bank $3F
org $FAC2                       ; Weapon_HitTest: slots 1-4 for weapons 4-7 and 10
  db $04, $04, $04, $04
org $FAC8
  db $04, $04
bank $3C
org $9B14                       ; weapon 4's player palette: outline, white, Snake green
  db $0F, $30, $2A
org $9B18                       ; weapon 5's player palette: outline, white, fire colour
  db $0F, $30, $27
org $9B1C                       ; weapon 6's: the Lv1 missile's green
  db $0F, $30, $2A
org $9B20                       ; weapon 7's: the Lv1 bubbles' green
  db $0F, $30, $2A
org $9B0C                       ; weapon 2's (Rush Jet = Balrog, Cossack 2): black, white, orange
  db $0F, $30, $27
org $9B2C                       ; weapon 10's: the blade's blue
  db $0F, $30, $11
org $9B30                       ; weapon 11's: the Polar Star's (the Spur fires its shots)
  db $0F, $30, $16
bank $3D
org $A5B9                       ; hits weapon 4 counts on the enemy at $3DA4A8 (0 = none):
  db $01                        ; the buster's, so the Snake can break it

; --- bank $27 -----------------------------------------------------------------
bank $27
org Quote_WeaponsEnd

; Player_FireWeapon for the Cave Story weapons in slots 4-11
Quote_CSFire:
  LDY $A0
  LDA Quote_FireCode,y          ; routine in bank $46, $FF = MM4's own
  BMI +
  JMP Quote_Bank46
+
  RTS
Quote_FireCode:
  db $FF, $FF, $FF, $FF, $04, $00, $06, $0C, $FF, $FF, $0E, $10

; Run routine A of Quote46_Table with bank $46 at $8000 (Quote_Bank47: bank $47's),
; then the caller's $8000 bank again. X preserved; A, Y not.
Quote_Bank47:                   ; (the same for bank $47's table, menu.asm)
  LDY #$47
  BNE Quote_BankY
Quote_Bank46:
  LDY #$46
Quote_BankY:
  STY {QBANK}
  STA {QB46}
  ASL
  ADC {QB46}                    ; x3: a JMP each
  STA {QPTR}
  LDA #$88                      ; both tables are at $8800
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
; Down+A: the next weapon Quote owns among the Polar Star and slots 4-11, with what
; MM4's menu does on closing (palette; the graphics are streamed by Quote_TileFrame).
; X = 0 on return.
Quote_QuickSwitch:
  LDA $A0
  JSR Quote_IsCS
  BCC .rts                      ; Rush / Wire / Balloon out: use the menu
  TAY
-
  INY
  CPY #$0C
  BCC +
  LDY #$00                      ; the Polar Star is always there
  BEQ .take
+
  CPY #$04
  BCC -                         ; Rush: menu only
  LDA $00B0,y
  BPL -                         ; not owned
.take:
  CPY $A0
  BEQ .rts
  LDX $A0
  LDA Quote_CSReady,x
  BNE .keep                     ; Cave Story keeps its bullets flying...
  LDX #$04                      ; ...MM4's menu clears weapon slots 1-4 (its weapons rely on it)
-
  JSR Obj_Delete
  DEX
  BNE -
  STX $04C8
.keep:
  STY $A0
  TYA
  ASL
  ASL
  TAY
  LDX #$00
-
  LDA $9B04,y                   ; weapon palette (bank $3C is mapped: the player code called)
  STA $0611,x
  STA $0631,x
  INY
  INX
  CPX #$03
  BNE -
  LDA #$FF
  STA $18                       ; NMI: upload the palettes
  STA {QTILES}                  ; stream the weapon's tiles in
  JSR Quote_SyncWeapon
  LDX #$00
  LDA #$30                      ; MM4's menu "chosen" sound
  JMP Sound_Play
.rts:
  LDX #$00
  RTS

; Every frame from the HUD: keep sprite tiles $90-$9F (PPU $1900) = the equipped
; weapon's page for its level, streamed TILE_CHUNK bytes a frame through MM4's NMI
; PPU queue ($0780). Key = weapon x 2 (+1 = the Lv2/3 page, Quote_LvLook).
Quote_TileFrame:
  LDA $A0
  JSR Quote_IsCS
  BCC .rts                      ; Rush etc.: MM4's own graphics
  ASL                           ; (C = 0 again)
  ADC $A0
  ADC {QLV}
  TAY
  LDA Quote_PageKey,y           ; the page for the weapon at this level
  CMP {QTILES}
  BEQ .rts
  CMP {QTWANT}
  BEQ +
  STA {QTWANT}
  LDA #$00
  STA {QTPOS}
+
  LDA $19
  BNE .rts                      ; MM4's PPU queue is in use this frame
  LDA #$19                      ; PPU $1900 + position
  STA $0780
  LDA {QTPOS}
  STA $0781
  STA $00
  LDA #{TILE_CHUNK}-1
  STA $0782
  LDY {QTWANT}
  LDA Quote_PageSrc,y
  STA $01
  LDA $F5
  PHA
  LDA Quote_PageBank,y
  STA $F5
  JSR Bank_Apply                ; source bank at $8000
  LDY #$00
-
  LDA ($00),y
  STA $0783,y
  INY
  CPY #{TILE_CHUNK}
  BNE -
  PLA
  STA $F5
  JSR Bank_Apply                ; (keeps Y)
  LDA #$FF
  STA $0783,y
  STA $19
  LDA {QTPOS}
  CLC
  ADC #{TILE_CHUNK}
  STA {QTPOS}
  BNE .rts
  LDA {QTWANT}
  STA {QTILES}                  ; whole page sent
.rts:
  RTS

; Weapon tile pages, as MM4's graphics sets $30-$3B load them (sets $34/$35 are now the
; Snake's and Fireball's), seen from $8000: bank, page. A page at $A000+ is the next bank's.
; Two per weapon: Lv1, Lv2/3. tools/test_weapons.py checks these against the sets.
; By page key: key $A0 x 2 is what the weapon's graphics set loads (its Lv1 look),
; $A0 x 2 + 1 a second look, 24 the Blade's Lv3.
Quote_PageBank:
  db $04, $04,  $00, $00,  $00, $00,  $00, $00,  $48, $48,  $48, $48
  db $48, $48,  $48, $48,  $03, $03,  $03, $03,  $48, $48,  $48, $03,  $48
Quote_PageSrc:
  db $93, $93,  $89, $89,  $8A, $8A,  $8B, $8B,  $82, $81,  $80, $81
  db $83, $84,  $85, $86,  $8C, $8C,  $8A, $8A,  $87, $88,  $8A, $8B,  $89
; the page key per weapon ($A0 x 3 + level)
Quote_PageKey:
  db 0, 0, 0,     2, 2, 2,     4, 4, 4,     6, 6, 6
  db 8, 9, 9                    ; 4 Snake: Lv2/3 share the Fireball's Lv2/3 cells
  db 10, 11, 11                 ; 5 Fireball
  db 12, 13, 12                 ; 6 Missile Launcher: Lv2 fat, Lv1/3 thin
  db 14, 14, 15                 ; 7 Bubbler: Lv1 + Lv2, then Lv3 + spines
  db 16, 16, 16,  18, 18, 18
  db 20, 21, 24                 ; 10 Blade: one page a level
  db 22, 22, 22

; 1 = the slot already works as its Cave Story weapon (HUD shows Lv/EXP, hits drain EXP)
Quote_CSReady:
  db 1, 0, 0, 0, 1, 1, 1, 1, 0, 0, 1, 1, 0, 0, 0, 0
Quote_Weapons2End:
  warnpc $C000

; --- bank $46: weapon code (tile pages from $8000, quote2chr.py) --------------
bank $46
org $8800
Quote46_Table:                  ; entries must stay at $8800 + 3n
  JMP Quote_FireballFire        ; 0
  JMP Quote_FireballAI          ; 1
  JMP Quote_WeaponFrame         ; 2
  JMP Quote_BossBar             ; 3
  JMP Quote_SnakeFire           ; 4
  JMP Quote_SnakeAI             ; 5
  JMP Quote_MissileFire         ; 6 (missile.asm)
  JMP Quote_MissileAI           ; 7
  JMP Quote_MisDeflect          ; 8
  JMP Quote_MisPickup           ; 9
  JMP Quote_HUD46              ; 10 (spur.asm: the HUD)
  JMP Quote_Damage46            ; 11
  JMP Quote_BubFire             ; 12 (bubbler.asm)
  JMP Quote_BubAI               ; 13
  JMP Quote_BladeFire           ; 14 (blade.asm)
  JMP Quote_BladeAI             ; 15
  JMP Quote_SpurFire            ; 16 (spur.asm)
  JMP Quote_SpurAI              ; 17

; B newly pressed and fewer than A of the weapon's shots in slots 1-4: C clear,
; Y = a free slot, $02 = aim (0 forward, 1 up, 2 down, as the Polar Star's), level synced.
Quote_ShotSlot:
  STA $03
  JSR Quote_Trigger
  BCC .no                       ; B not newly pressed (or too soon)
  JSR Quote_SyncWeapon
  LDA #$00
  STA $00                       ; shots alive
  STA $01                       ; a free slot
  LDY #$04
.scan:
  LDA $0300,y
  BEQ .free
  INC $00
  BNE .next
.free:
  STY $01
.next:
  DEY
  BNE .scan
  LDA $00
  CMP $03
  BCS .no
  LDY $01
  BEQ .no
  JSR Quote_Aim
  LDY $01
  CLC
  RTS
.no:
  SEC
  RTS

; $02 = Quote's aim: 0 forward, 1 up, 2 down (down only in the air). Only standing,
; walking and jumping can aim. A changed.
Quote_Aim:
  LDA #$00
  STA $02
  LDA $30
  CMP #$02
  BCS .ok
  LDA $16
  AND #$08
  BEQ .notup
  LDA #$01
  BNE .set
.notup:
  LDA $30
  BEQ .ok
  LDA $16
  AND #$04
  BEQ .ok
  LDA #$02
.set:
  STA $02
.ok:
  RTS

; ===========================================================================
; Snake ($A0 = 4), from CSE2 ShootBullet_Frontia1 / ActBullet_Frontia1/2, 50 -> 60 fps:
; * up to 4 on screen; it passes through walls (bbits 4) but breaks blocks.
; * Lv1: straight at 2.5 px/f for 24 frames (Cave Story 3 px/f, 20).
; * Lv2/3: starts at 0.83 px/f and speeds up 0.17 px/f^2 along its way, zigzagging
;   1.67 px/f sideways, the side flipping every 6 frames (Cave Story every 5); each
;   shot starts to the other side from the last. 28 / 36 frames (Cave Story 23 / 30).
; Speeds here are signed ($03A8/$03C0 X, $03D8/$03F0 Y, down positive): the Snake
; moves itself, not with MM4's movers. $0498: bit 0 = up/down shot, bit 7 = zigzag;
; $04B0 = frames alive; $04E0 = zigzag phase (0-5).
; ===========================================================================
define SN_LV1L $56              ; anims (quote2chr.py): Lv1 moving left
define SN_LV1R $57              ; Lv1 otherwise
define SN_LV23 $58              ; Lv2/3
define QSNK $05F1               ; the side the last Lv2/3 shot started to (bit 0)

Quote_SnakeFire:
  LDA #$04
  JSR Quote_ShotSlot
  BCC +
  RTS
+
  LDX #$00
  LDA #{SN_LV1R}
  JSR $F452                     ; at the player (slot Y)
  LDA #$02
  STA $0300,y
  LDA #$00
  STA $0408,y                   ; hit shape: as the Polar Star (Cave Story: 4x4)
  STA $0450,y                   ; one hit
  STA $0468,y                   ; not moved yet
  STA $03A8,y
  STA $03C0,y
  STA $03D8,y
  STA $03F0,y
  LDA $0528,y                   ; never mirrored: Cave Story has its own frames each way
  AND #$BF
  STA $0528,y
  LDX {QLV}
  LDA Quote_SnakeLife,x
  STA $0480,y
  ; direction: $0420 = the way it flies (1 right, 2 left, 4 down, 8 up)
  LDX $02
  LDA Quote_SnakeDir,x
  BNE +
  LDA $31                       ; forward: the way Quote faces
+
  STA $0420,y
  LDX #$00
  LSR
  LSR
  BEQ +
  INX                           ; up/down shot
+
  TXA
  LDX {QLV}
  BEQ +
  ORA #$80                      ; Lv2/3: zigzag
+
  STA $0498,y
  ; speed along the way: Lv1 2.5 px/f, Lv2/3 0.83 px/f
  LDA {QLV}
  BEQ +
  LDA #$01
+
  TAX
  LDA Quote_SnakeV0Lo,x
  STA $04
  LDA Quote_SnakeV0Hi,x
  STA $05
  LDA $0420,y
  AND #$0A                      ; left or up: negative
  BEQ +
  JSR Quote_Neg45
+
  LDA $0498,y
  AND #$01
  TAX                           ; X = 0: along X, 1: along Y
  LDA $04
  STA $03A8,y                   ; ($03A8 + $30 = $03D8)
  CPX #$00
  BEQ +
  STA $03D8,y
  LDA #$00
  STA $03A8,y
+
  LDA $05
  CPX #$00
  BNE +
  STA $03C0,y
  BEQ .side
+
  STA $03F0,y
.side:
  ; Lv2/3: 1.67 px/f to one side, the other side each shot
  LDA $0498,y
  BPL .anim
  LDA {QSNK}
  EOR #$01
  STA {QSNK}
  LSR
  LDA #$AB
  STA $04
  LDA #$01
  STA $05
  BCC +
  JSR Quote_Neg45
+
  LDA $0498,y
  AND #$01
  BNE +
  LDA $04                       ; along X: sideways = Y
  STA $03D8,y
  LDA $05
  STA $03F0,y
  JMP .anim
+
  LDA $04                       ; along Y: sideways = X
  STA $03A8,y
  LDA $05
  STA $03C0,y
.anim:
  LDA #{SN_LV23}
  LDX {QLV}
  BNE +
  LDA #{SN_LV1R}
  LDX $0420,y
  CPX #$02
  BNE +
  LDA #{SN_LV1L}
+
  JSR $F490                     ; anim A on slot Y
  ; spawn offsets (Cave Story's, +4 px down for MM4's player origin)
  LDX $02
  LDA Quote_SnakeDX,x
  LDX $31
  CPX #$01
  BEQ +
  EOR #$FF
  CLC
  ADC #$01
+
  STA $00
  CLC
  ADC $0330,y
  STA $0330,y
  LDA $00
  BMI .left
  LDA $0348,y
  ADC #$00
  JMP .setx
.left:
  LDA $0348,y
  ADC #$FF
.setx:
  STA $0348,y
  LDX $02
  LDA $0378,y
  CLC
  ADC Quote_SnakeDY,x
  STA $0378,y
  LDX #$00
  LDA #$21                      ; MM4's buster sound (Cave Story: 33)
  JMP Sound_Play

; $04/$05 = -$04/$05
Quote_Neg45:
  LDA $04
  EOR #$FF
  CLC
  ADC #$01
  STA $04
  LDA $05
  EOR #$FF
  ADC #$00
  STA $05
  RTS

Quote_SnakeLife:
  db 24, 28, 36                 ; frames (Cave Story 20, 23, 30)
Quote_SnakeDir:
  db 0, $08, $04                ; forward (Quote's facing), up, down
Quote_SnakeV0Lo:
  db $80, $D5                   ; Lv1 2.5 px/f, Lv2/3 0.83 px/f
Quote_SnakeV0Hi:
  db $02, $00
Quote_SnakeDX:
  db 6, 3, 3                    ; forward, up, down (facing right; mirrored for left)
Quote_SnakeDY:
  db 6, -6, 14

; Type 2 AI for Snake objects (X = slot), via Quote_ShotAI (which then checks blocks)
Quote_SnakeAI:
  DEC $0480,x
  BNE +
  JMP Obj_Delete
+
  INC $04B0,x
  LDA $0468,x
  BMI .move
  LDA #$80                      ; first frame: Cave Story only sets the speeds
  STA $0468,x
  RTS
.move:
  LDA $0498,x
  BPL .step
  ; Lv2/3: speed up along the way...
  AND #$01
  TAY                           ; 0: along X ($03A8), 1: along Y ($03D8)
  LDA $0420,x
  AND #$0A
  BEQ .plus
  LDA #$D4                      ; -0.17 px/f^2
  STA $04
  LDA #$FF
  BNE .acc
.plus:
  LDA #$2C                      ; +0.17 px/f^2
  STA $04
  LDA #$00
.acc:
  STA $05
  CPY #$00
  BNE .accy
  LDA $03A8,x
  CLC
  ADC $04
  STA $03A8,x
  LDA $03C0,x
  ADC $05
  STA $03C0,x
  JMP .zig
.accy:
  LDA $03D8,x
  CLC
  ADC $04
  STA $03D8,x
  LDA $03F0,x
  ADC $05
  STA $03F0,x
.zig:
  ; ...and every 6 frames swing to the other side
  INC $04E0,x
  LDA $04E0,x
  CMP #$06
  BCC +
  LDA #$00
  STA $04E0,x
+
  CMP #$02
  BNE .step
  CPY #$00
  BNE .zigx
  LDA $03F0,x                   ; along X: flip the Y speed to +/-1.67
  JSR .flip
  STA $03F0,x
  LDA $04
  STA $03D8,x
  JMP .step
.zigx:
  LDA $03C0,x
  JSR .flip
  STA $03C0,x
  LDA $04
  STA $03A8,x
.step:
  ; move by the signed speeds, through walls
  LDA $0318,x
  CLC
  ADC $03A8,x
  STA $0318,x
  LDA $0330,x
  ADC $03C0,x
  STA $0330,x
  LDA $03C0,x
  BMI .xneg
  LDA $0348,x
  ADC #$00
  JMP .xset
.xneg:
  LDA $0348,x
  ADC #$FF
.xset:
  STA $0348,x
  LDA $0360,x
  CLC
  ADC $03D8,x
  STA $0360,x
  LDA $0378,x
  ADC $03F0,x
  STA $0378,x
  LDA $03F0,x                   ; off the top or bottom of the screen: gone
  BMI .yneg
  BCS .gone
  RTS
.yneg:
  BCC .gone
  RTS
.gone:
  JMP Obj_Delete
; A = the old sideways speed's high byte -> the new one (+/-1.67 px/f), $04 = its low byte
.flip:
  BMI +
  LDA #$55                      ; was going + : now -1.67
  STA $04
  LDA #$FE
  RTS
+
  LDA #$AB
  STA $04
  LDA #$01
  RTS

; X = 0 (player)
Quote_FireballFire:
  LDA {QLV}
  CLC
  ADC #$02                      ; 2/3/4 on screen
  JSR Quote_ShotSlot
  BCC .go
  RTS
.go:
  ; X speed as signed $04 (lo) / $05 (hi), Y speed $06/$07
  LDA $02
  BNE .vert
  LDA #$AB                      ; forward: 1.67 px/f the way Quote faces
  STA $04
  LDA #$01
  STA $05
  LDA $31
  CMP #$01
  BEQ +
  JSR .negx
+
  LDA #$00
  STA $06
  STA $07
  BEQ .spawn
.vert:
  LDA {QX_LO}                   ; up/down: Quote's own X speed...
  STA $04
  LDA {QX_HI}
  STA $05
  LDA #$80                      ; down: 2.5 px/f
  STA $06
  LDA #$FD
  STA $07
  LDA $02
  CMP #$01
  BNE .spawn
  LDA #$80                      ; up: 2.5 px/f...
  STA $06
  LDA #$02
  STA $07
  LDA #$35                      ; ...and 0.21 px/f more the way Quote faces
  LDX $31
  CPX #$01
  BEQ +
  LDA #$CB
  CLC
  ADC $04
  STA $04
  LDA $05
  ADC #$FF
  STA $05
  JMP .spawn
+
  CLC
  ADC $04
  STA $04
  LDA $05
  ADC #$00
  STA $05

.spawn:
  LDX #$00
  LDA #{FB_LV1}
  JSR $F452                     ; at the player: position, flags, anim (slot Y)
  LDA #$02
  STA $0300,y
  LDA #121
  STA $0480,y                   ; lifetime
  LDA #$02
  STA $0450,y                   ; hits
  LDA #$00
  STA $0468,y                   ; contacts / moved
  STA $03A8,y
  STA $03C0,y
  LDA #$04                      ; hit shape: Lv1's box is bigger (see docs/PHASE8.md)
  LDX {QLV}
  BEQ +
  LDA #$00
+
  STA $0408,y
  LDA $06
  STA $03D8,y
  LDA $07
  STA $03F0,y
  LDA #$01                      ; direction: by the X speed's sign (0 = right)
  LDX $05
  BPL +
  JSR .negx
  LDA #$02
+
  STA $0420,y
  LDA $04
  STA $03A8,y
  LDA $05
  STA $03C0,y
  LDX #$00
  ; sprite: Lv1 faces its way; Lv2/3 never mirror and pick the anim instead
  LDA $0528,y
  AND #$BF
  LDX {QLV}
  BNE .lv23
  LDX $0420,y
  CPX #$01
  BNE +
  ORA #$40
+
  STA $0528,y
  JMP .pos
.lv23:
  STA $0528,y
  TYA
  TAX
  LDA #{FB_LV2L}
  LDY $0420,x
  CPY #$01
  BNE +
  LDA #{FB_LV2R}
+
  JSR Obj_SetAnim
  TXA
  TAY
.pos:
  ; spawn offsets (CS's from Shoot.cpp, +4 px down for MM4's player origin)
  LDX $02
  LDA Quote_FbDX,x
  LDX $31
  CPX #$01
  BEQ +
  EOR #$FF
  CLC
  ADC #$01
+
  STA $00
  CLC
  ADC $0330,y
  STA $0330,y
  LDA $00
  BMI .left
  LDA $0348,y
  ADC #$00
  JMP .setx
.left:
  LDA $0348,y
  ADC #$FF
.setx:
  STA $0348,y
  LDX $02
  LDA $0378,y
  CLC
  ADC Quote_FbDY,x
  STA $0378,y
  LDX #$00
  LDA #$21                      ; MM4's buster sound
  JMP Sound_Play

; $04/$05 = |$04/$05|
.negx:
  LDA $04
  EOR #$FF
  CLC
  ADC #$01
  STA $04
  LDA $05
  EOR #$FF
  ADC #$00
  STA $05
  RTS

Quote_FbDX:
  db 6, 4, 4                    ; forward, up, down (facing right; mirrored for left)
Quote_FbDY:
  db 6, -4, 12

; Type 2 AI for Fireball objects (X = slot), via Quote_ShotAI
Quote_FireballAI:
  DEC $0480,x
  BNE +
  JMP Obj_Delete
+
  LDA $0468,x
  BMI .move
  ORA #$80                      ; first frame: Cave Story only sets the speeds
  STA $0468,x
  RTS
.move:
  ; last frame's contacts, as Cave Story: floor, else left wall, else right wall
  AND #$08
  BEQ .nofloor
  LDA #$AB                      ; bounce up at 1.67 px/f
  STA $03D8,x
  LDA #$01
  STA $03F0,x
  BNE .gravity
.nofloor:
  LDA $0468,x
  AND #$01
  BEQ .noleft
  LDA #$01                      ; off a wall on the left: go right
  BNE .bounce
.noleft:
  LDA $0468,x
  AND #$04
  BEQ .gravity
  LDA #$02
.bounce:
  STA $0420,x
  LDA #$AB
  STA $03A8,x
  LDA #$01
  STA $03C0,x
.gravity:
  ; before moving, as Cave Story: 30/256 px/f^2, at most 1.66 px/f down
  LDA $03D8,x
  SEC
  SBC #$1E
  STA $03D8,x
  LDA $03F0,x
  SBC #$00
  STA $03F0,x
  BPL .gok
  CMP #$FE
  BCC .clamp
  BNE .gok
  LDA $03D8,x
  CMP #$56
  BCS .gok
.clamp:
  LDA #$56
  STA $03D8,x
  LDA #$FE
  STA $03F0,x
.gok:
  LDA #$80
  STA $0468,x                   ; contacts cleared

  ; walls: one probe 4 px out (sets $1E/$1F)
  LDA $03A8,x
  ORA $03C0,x
  BEQ .vertical
  LDY #$1E
  JSR Obj_MoveHorizontal
  BCC .vertical
  LDA #$04                      ; wall on the right...
  LDY $0420,x
  CPY #$01
  BEQ +
  LDA #$01                      ; ...or on the left
+
  ORA $0468,x
  STA $0468,x

.vertical:
  ; floor/ceiling: one probe 2 px (Lv1) or 4 px (Lv2/3) out, via RAM sets $3E/$3F
  LDA #$02
  LDY $0558,x
  CPY #{FB_LV1}
  BEQ +
  LDA #$04
+
  STA {QVSET}+1
  EOR #$FF
  CLC
  ADC #$01
  STA {QVSET}+4
  LDA #$00
  STA {QVSET}
  STA {QVSET}+2
  STA {QVSET}+3
  STA {QVSET}+5
  LDA $03D8,x
  STA {QYS}
  LDA $03F0,x
  STA {QYS}+1
  LDA $99
  PHA
  LDA #$00                      ; gravity was applied above
  STA $99
  LDY #$3E
  JSR Obj_MoveVertical
  PLA
  STA $99                       ; (PLA keeps C)
  BCC .air
  LDA $0468,x                   ; landed
  ORA #$08
  STA $0468,x
  BNE .sound
.air:
  LDA {QYS}                     ; no floor: keep the speed (MM4 resets it on a ceiling;
  STA $03D8,x                   ; Cave Story just holds the bullet under it)
  LDA {QYS}+1
  STA $03F0,x
.sound:
  LDA $0468,x
  AND #$0D
  BEQ .look
  LDA #$21                      ; Cave Story plays the fire sound on each bounce
  JSR Sound_Play

.look:
  LDA $0558,x
  CMP #{FB_LV1}
  BEQ .rts                      ; Lv1: MM4 mirrors it by the move direction
  LDA $0528,x
  AND #$BF
  STA $0528,x
  LDA #{FB_LV2L}
  LDY $0420,x
  CPY #$01
  BNE +
  LDA #{FB_LV2R}
+
  CMP $0558,x
  BEQ .rts
  JMP Obj_SetAnim
.rts:
  RTS

; Every frame from the HUD: the EXP bar's fill ({QEXPU}, 0-12 units), then the equipped
; weapon's colour for its level (palette 0, colour 3)
Quote_WeaponFrame:
  LDA {QREN}                    ; fire cooldown (Quote_Trigger)
  BEQ +
  DEC {QREN}
+
  JSR Quote_ExpUnits
  LDA $A0
  JSR Quote_IsCS                ; (bank $27 is at $A000)
  BCC .rts
  ASL                           ; (C = 0 again)
  ADC $A0
  ADC {QLV}
  TAY
  LDA Quote_LvColour,y
  BEQ .rts                      ; the weapon keeps MM4's colour
  CMP $0613
  BEQ .rts
  STA $0613
  STA $0633
  LDA #$FF
  STA $18                       ; NMI: upload the palettes
.rts:
  RTS

; ===========================================================================
; Boss bar, as Cave Story's (BossLife.cpp): at the bottom of the screen, a "Boss"
; label and the boss's life, with a trail that shows the damage just taken: it stays
; 30 Cave Story frames (36 here), then drains. 8 sprites in a row (the NES limit):
; label 2 + bar 6 tiles = 24 two-pixel units for 31 HP. The life takes the
; boss's own colour (palette 2, as MM4's boss bar), the trail pale yellow (palette 1).
; The label is in weapon-page tiles $9E/$9F, so it shows only where they hold it.
; A tile holding both the end of the life and part of the trail shows the trail.
; ===========================================================================
define BOSSBAR_X $60
define BOSSBAR_Y $D0
; X = OAM index (kept), from the HUD
Quote_BossBar:
  LDA $0132                     ; MM4's boss bar on? (bit 7; low bits = its HP slot)
  BMI .on
  LDA #$00
  STA {QBON}
  RTS
.on:
  AND #$7F
  TAY
  LDA $00B0,y
  AND #$1F
  BNE +
  RTS                           ; Cave Story hides it once the boss is down
+
  TAY
  LDA Quote_Scale24,y
  STA $0D                       ; life, in units
  LDA {QBON}
  BNE +
  INC {QBON}                    ; first frame of the fight
  LDA $0D
  STA {QBR}
+
  LDA $0D
  CMP {QBR}
  BCC .drain
  STA {QBR}                     ; filling up, or no damage: the trail follows
  LDA #$00
  STA {QBC}
  BEQ .draw
.drain:
  INC {QBC}
  LDA {QBC}
  CMP #36                       ; Cave Story: count > 30 (at 50 fps)
  BCC .draw
  CMP #39
  BCC .draw
  LDA #36                       ; then a unit every 3 frames
  STA {QBC}
  DEC {QBR}

.draw:
  LDA #{BOSSBAR_Y}
  STA $0C
  LDA #{BOSSBAR_X}
  STA $0B
  LDA #$01
  STA $0A
  LDY $A0
  LDA Quote_HasLabel,y
  BEQ .nolabel
  LDA #$9E
  JSR Quote_Spr
  LDA #$9F
  JSR Quote_Spr
  JMP .bar
.nolabel:
  LDA #{BOSSBAR_X}+16
  STA $0B
.bar:
  LDA #$00
  STA $0E                       ; units before this tile
-
  LDA {QBR}                     ; trail units in this tile (0-4)
  JSR .part
  STA $0F
  LDA $0D                       ; life units in this tile
  JSR .part
  CMP $0F
  BCS .life
  LDY $0F                       ; the trail reaches further here: one sprite, one colour,
  LDA #$01                      ; so the trail's (the bar reads short while it shows)
  BNE .put
.life:
  TAY
  LDA #$02                      ; the boss's colour
.put:
  STA $0A
  LDA Quote_BarTiles,y
  JSR Quote_Spr
  LDA $0E
  CLC
  ADC #$04
  STA $0E
  CMP #24
  BNE -
.rts:
  RTS
; A = units -> how many fall in this tile, 0-4 (Z set if 0)
.part:
  SEC
  SBC $0E
  BCS +
  LDA #$00
+
  CMP #$05
  BCC +
  LDA #$04
+
  CMP #$00
  RTS

Quote_BarTiles:
  db {HUD_BARS}                 ; 0, 2, 4, 6, 8 px filled
Quote_Scale24:                  ; boss HP 0-31 -> units of 2 px (24 = full)
  db 0,1,2,3,4,4,5,6,7,7,8,9,10,11,11,12,13,14,14,15,16,17,18,18,19,20,21,21,22,23,24,24
; weapon pages with the label in $9E/$9F (quote2chr.py; some MM4 pages are full)
Quote_HasLabel:
  db {WEAPON_LABELS}

; {QEXPU} = round(EXP x 12 / the level's EXP), from Quote_ExpK = 12 x 256 / it
; (0 = the bar is always full: the Blade's Lv3). X kept.
Quote_ExpUnits:
  LDA $A0
  ASL
  ADC $A0
  ADC {QLV}
  TAY
  LDA Quote_ExpKHi,y
  STA $05
  LDA Quote_ExpKLo,y
  STA $01
  ORA $05
  BNE +
  LDA #12
  BNE .set
+
  LDA {QEXP}
  STA $00
  STA $04
  JSR Quote_Mul8                ; EXP x k (low byte) -> A hi, $02 lo
  STA $03
  LDA $02
  CLC
  ADC #$80                      ; (rounded)
  LDA $03
  ADC #$00
  STA $03
  LDA $04
  STA $00
  LDA $05
  STA $01
  JSR Quote_Mul8                ; EXP x k (high byte): its low byte counts
  LDA $02
  CLC
  ADC $03
  CMP #13
  BCC .set
  LDA #12
.set:
  STA {QEXPU}
  RTS
Quote_ExpKLo:                   ; by $A0 x 3 + level (exp.asm Quote_ExpNeed)
  db $33, $9A, $33, $33, $9A, $33, $33, $9A, $33, $33, $9A, $33, $66, $4D, $C0, $33, $9A, $9A, $33, $9A, $33, $33, $9A, $66, $33, $9A, $33, $33, $9A, $33, $66, $33, $00, $4D, $33, $0F
Quote_ExpKHi:
  db $01, $00, $01, $01, $00, $01, $01, $00, $01, $01, $00, $01, $00, $00, $00, $01, $00, $00, $01, $00, $01, $01, $00, $02, $01, $00, $01, $01, $00, $01, $00, $00, $00, $00, $00, $00

Quote_LvColour:                 ; per weapon ($A0), Lv1-3 (0 = leave MM4's)
  db 0, 0, 0                    ; 0 Polar Star
  db 0, 0, 0,  0, 0, 0,  0, 0, 0  ; 1-3 Rush
  db $2A, $21, $21              ; 4 Snake: green, then the blue Lv2/3 cells
  db $27, $21, $21              ; 5 Fireball: orange, light blue
  db $2A, $11, $11              ; 6 Missile Launcher: green, then blue
  db $2A, $11, $2A              ; 7 Bubbler: green rings, blue bubbles, green
  db 0, 0, 0,  0, 0, 0          ; 8, 9
  db $11, $11, $11              ; 10 Blade: blue
  db 0, 0, 0                    ; 11
; Bank $46 table #11 (far call 5 from Obj_UpdateAll, X = the enemy, $10 = the shot):
; $12 = $12 x Cave Story damage[$A0][level], at most 255. X preserved.
Quote_Damage46:
  LDA $A0
  JSR Quote_IsCS
  BCC .rts                      ; not a Cave Story weapon
  CMP #$0B
  BNE +
  LDY $10                       ; the Spur (spur.asm)
  JSR Quote_SpurDamage
  TAY
  JMP .times
+
  CMP #$0A
  BNE .notblade
  LDY $10                       ; the Blade's Lv3 parts (blade.asm)
  LDA $0558,y
  CMP #$A5
  BCC .mul
  JSR Quote_BladeDamage
  TAY
  JMP .times
.notblade:
  CMP #$07
  BNE +
  LDY $10                       ; the Bubbler's spines: 3 (gBulTbl 22)
  LDA $0558,y
  CMP #$A1                      ; (bubbler.asm BB_SPH / BB_SPV)
  BCC .mul
  LDY #$03
  BNE .times
+
  CMP #$06
  BNE .mul
  LDY $10                       ; the Missile Launcher: only its explosion hurts
  LDA $0558,y
  CMP #$68                      ; (missile.asm MS_BOOM)
  BCS .mul
  LDA #$00
  BEQ .set
.mul:
  LDA $A0
  ASL                           ; (C = 0 again)
  ADC $A0
  ADC {QLV}
  TAY
  LDA Quote_CSDamage,y
  TAY
.times:
  BEQ .set
  LDA #$00
  CLC
-
  ADC $12
  BCS .max
  DEY
  BNE -
  BEQ .set
.max:
  LDA #$FF
.set:
  STA $12
.rts:
  JMP Mega_HealGuard

; CSE2 Bullet.cpp gBulTbl, damage at Lv1/2/3, by $A0. The Missile's bullet does 0
; there and its explosion 1 per hit; that value stands in until the Missile exists.
Quote_CSDamage:
  db 1, 2, 4                    ; 0 Polar Star
  db 1, 1, 1                    ; 1-3 Rush (not used)
  db 1, 1, 1
  db 1, 1, 1
  db 4, 6, 8                    ; 4 Snake
  db 2, 3, 3                    ; 5 Fireball
  db 1, 1, 1                    ; 6 Missile Launcher (explosion)
  db 1, 2, 2                    ; 7 Bubbler
  db 1, 1, 1                    ; 8, 9 empty
  db 1, 1, 1
  db 15, 6, 1                   ; 10 Blade
  db 4, 8, 12                   ; 11 Spur

Quote_Bank46End:
  warnpc $A000
