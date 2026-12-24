; Mega Man's boss weapons (user, 2026-12-17). MM4 slots: Toad 4 = Misery, Drill 9 =
; Shovel Knight, Pharaoh 11 = Mario, Skull 13 = Doc Robot. AI/fire code in bank $78
; (mapped at $A000 as an object AI bank); damage changes in bank $46 (core.asm entry 0).

; ===========================================================================
; Mario's Fire Flower (slot 11, MM4's Pharaoh Shot): "does the same thing as Quote's
; fireball; the longer Mega Man charges, the stronger the fireballs and the more
; weapon energy used."
; * MM4's Pharaoh Shot firing is kept: a tap fires at once, holding B charges over
;   Mega Man's head (anims $47 tap, $48 half, $49 full), Up/Down aim diagonally.
; * The shot (object type $0C) now bounces like Quote's fireball: gravity, a hop
;   on every floor, it turns round at walls, and lives 2 s.
; * Charge level 1/2/3: damage x1/x2/x3 (x2: Wpn_DamageMod; x3 and piercing: MM4's own
;   rule for anim $49), energy 1/2/3 (MM4 spends 1, or 2 for $49; Fb_Init one more).
; ===========================================================================

define FB_LIFE   120            ; frames
define FB_BOUNCE $03            ; px/frame up after each floor (sub $00)

bank $3A
org $85BF                       ; type $0C: AI bank
  db $78
org $868F                       ; init pointer lo / hi
  db Fb_Init
org $875F
  db Fb_Init>>8

org $85BC                       ; type 9 (Drill Bomb object): dirt clods
  db $78
org $868C
  db Dirt_Init
org $875C
  db Dirt_Init>>8

bank $28                        ; weapon set $34 (slot 4's tile page): bank $79 $8000
org $BBE4
  db $79
org $BBE6
  db $80
org $BBF3                       ; slot 7's tile page: bank $79 $8200 (CV3 whip)
  db $79
org $BBF5
  db $82
org $BC0C                       ; weapon set $3D (slot 13's tile page): bank $79 $8100
  db $79
org $BC0E
  db $81
bank $3F                        ; sprite bank by type ($3EDFFA + type): $0E bat, $0F shield
org $E001                       ; $07 Vampire Killer's whip (its sprites: bank $4A, weapon_gfx)
  db $4A
org $E008
  db $78, $78

bank $3A
org $85C1                       ; type $0E: Misery's homing bats
  db $78
org $8691
  db MBat_Init
org $8761
  db MBat_Init>>8

bank $3C                        ; Mega Man's colours by weapon ($3C:$9B03, 4 bytes each): slot 7
org $9B03+4*7                   ; = CV3's whip palette 0 ($08 outline; $37/$26 swapped to match
  db $0F, $08, $37, $26         ; tools/weapon_gfx.py's tiles)
org $9B03+4*8                   ; slot 8 (PROMPT): a terminal, grey with green
  db $0F, $0F, $2A, $00
bank $3C                        ; Player_FireWeapon by $A0: slots 4, 9 and 13; 11 (Mario)
bank $39
org $8D72                       ; weapon get: the weapon's name (WGet_Weapon, bank $78)
  LDA #$03
  JSR Wpn_T78
  JMP $8D7F
org $8E5D                       ; weapon get: RUSH JET / RUSH MARINE (WGet_Rush)
  LDA #$04
  JSR Wpn_T78
  JMP $8E69
bank $3C
org $8126                       ; 10 unused bytes between MM4's tables and code
Menu_NamesTramp:
  LDA #$02                      ; -> Menu_Names (bank $78)
  JSR Wpn_T78
  JMP $98D0                     ; code_3C98D0 (E-tank / lives counts)
  warnpc $8130
org $96B0                       ; pause menu, after every slot is drawn: was JSR code_3C98D0
  JSR Menu_NamesTramp
org $9CA2                       ; selected-icon sprites ($9C70 + 16 per icon, y/tile/attr/x):
  db $03                        ; Misery (cursor 2): sprite palette 3
org $9CA6
  db $03
org $9CAA
  db $03
org $9CAE
  db $03
org $9CC0                       ; Mario (cursor 4): tiles $08/$09/$18/$19 (Ring's), palette 0
  db 111, $08, $00, 32, 111, $09, $00, 40, 119, $18, $00, 32, 119, $19, $00, 40
org $9CD0                       ; the AI agents (cursor 5): tiles $02/$03/$12/$13 (Bright's, Pharaoh's, Skull's), palette 3
  db 127, $02, $03, 32, 127, $03, $03, 40, 135, $12, $03, 32, 135, $13, $03, 40
org $9CF0                       ; Trevor / Vampire Killer (cursor 8): tiles $0C/$0D/$1C/$1D, palette 2
  db 47, $0C, $02, 144, 47, $0D, $02, 152, 55, $1C, $02, 144, 55, $1D, $02, 152
org $9D00                       ; Doc Robot (cursor 9): tiles $0A/$0B/$1A/$1B (Dust's), palette 2
  db 63, $0A, $02, 144, 63, $0B, $02, 152, 71, $1A, $02, 144, 71, $1B, $02, 152
org $91F6                       ; through Wpn_MarioTramp: the buster's charge sound and
  db Wpn_MarioTramp             ; flash (Wpn_ChargeFx), then MM4's own Pharaoh Shot code
org $9204
  db Wpn_MarioTramp>>8
org $91F8
  db Wpn_FireTramp
org $9206
  db Wpn_FireTramp>>8
org $91EF
  db Wpn_FireTramp
org $91FD
  db Wpn_FireTramp>>8
org $91F4
  db Wpn_FireTramp
org $9202
  db Wpn_FireTramp>>8
bank $3E
; MM4's "delete every object" (code_3EC438, 25 bytes), rewritten in place with a second
; entry. Misery's shield (type $0F in weapon slots 1-3) now carries through screen
; transitions (user: "so you don't have to summon a brand new one every time"): the door
; ($CB6B) and vertical ($CDE6) transitions use Obj_ClearKeepShield; everything else
; (stage start, death, cut scenes) still deletes every object at $C438.
org $C438
Obj_ClearAll:                   ; = code_3EC438
  LDY #$FF                      ; (no object type to keep)
  db $2C                        ; BIT abs: skips the LDY below
Obj_ClearKeepShield:            ; $C43B
  LDY #$0F
  LDX #$17
Obj_ClearLoop:
  CPX #$04
  BCS Obj_ClearDel
  TYA
  CMP $0300,x
  BEQ Obj_ClearNext
Obj_ClearDel:
  JSR Obj_Delete
Obj_ClearNext:
  DEX
  BNE Obj_ClearLoop
  RTS
  warnpc $C451
org $CB6B                       ; door transition (was JSR code_3EC438)
  JSR Obj_ClearKeepShield
org $CDE6                       ; vertical transition
  JSR Obj_ClearKeepShield
org $C0E7                       ; free since plains_split.asm's NMI patch jumps over it
Wpn_MarioTramp:
  JSR Wpn_FireTramp             ; bank $78: MarioW_Fx
  JMP $9045                     ; MM4's Pharaoh Shot (bank $3C), the $A000 bank back
  warnpc $C0EE                  ; (exact fit: ends at $C0ED, where the NMI goes on)
bank $3F
org $FAC2                       ; Weapon_HitTest: slot 4's in slots 1-3 (shield, bats)
  db $03
org $FAC7                       ; slot 9's in slots 1-3 (dirt)
  db $03
org $FD92                       ; Weapon_SpendAmmo: slot 4 costs 2 a shield
  db $02
org $FACB                       ; slot 13 (Doc Robot)'s shots in slots 1-3
  db $03
org $FD9B                       ; slot 13: 1 a weapon
  db $01
org $FD97                       ; Weapon_SpendAmmo: slot 9 costs 2 a pile drive
  db $02

; --- fixed bank $3F, free since Quote ($FFB3-$FFF9) ---
bank $3F
org $FFB3
; Obj_UpdateAll ($3A:8110, was LDA $11 / ORA #$20): A = the damage table's bank, $10 = the
; shot. Misery's weapon (slot 4) uses the buster's, so everything the buster can hurt it can;
; but her shield, like Doc Robot's Skull Barrier (slot 13, kind 5), uses Skull's: MM4's
; Skull path ($3A:8119, now "is the table Skull's?") destroys the enemy shots it touches
; (bit 7 entries; user: "the misery shield also blocks bullets"), but only unshootable
; ones ($3A:811F below); shootable enemies take the shield's own damage (Wpn_DamageMod).
Wpn_DmgBank:
  LDY $10
  LDA $11
  CMP #$04
  BEQ .misery
  CMP #$08                      ; PROMPT: the buster's (Wpn_DamageMod multiplies it)
  BEQ .buster
  CMP #$0D                      ; Doc Robot's: the buster's (Wpn_DamageMod then uses the
  BNE .bank                     ; table of the MM4 weapon each shot copies), but the Skull
  LDA $0510,y                   ; Barrier keeps Skull's
  CMP #$05
  BNE .buster
.skull:
  LDA #$0D
.bank:
  CMP #$07                      ; the Vampire Killer: its own table (tools/vk_damage_post.py)
  BEQ .vk
  ORA #$20
  RTS
.vk:
  LDA #$44
  RTS
.misery:
  LDA $0300,y
  CMP #$0F
  BEQ .skull
.buster:
  LDA #$20
  RTS
; Enemy_HitByWeapon ($3A:82B9, was LDA $A0 / CMP #$08 / BEQ $82E2): Z set = the shot
; passes through and hurts only when the enemy's 8-frame hit flash ($05B8) is over, as
; Ring Boomerang (8) does: also the shots on Skull's table (Misery's shield, Doc Robot's
; Skull Barrier). A = $A0 otherwise.
Wpn_Pierce:
  LDA $F6
  CMP #$2D
  BEQ +
  LDA $A0
  CMP #$08
+
  RTS
; ($3A:817A clink, $3A:830C hit; was JSR Obj_DeleteY, Y = the shot): slot 4's shots are
; and slot 13's are handled in bank $78 (MBat_Hit / DocW_Hit)
Wpn_ShotHit:
  JSR Wpn_NoDeflect             ; Z = slot 4 or 13
  BEQ +
  JMP code_3FFCCF
+
  LDA #$01                      ; -> MBat_Hit (core.asm Wpn_T78)
  JMP Wpn_T78
Wpn_FixedEnd:
  warnpc $FFFA

bank $3E                        ; after core.asm's fixed code
org Core_FixedEnd
; ($3A:817D, was LDA $A0 / CMP #$0D / BEQ): Z set = this weapon is never deflected
Wpn_NoDeflect:
  LDA $A0
  CMP #$0D
  BEQ +
  CMP #$04
+
  RTS
Wpn_Fixed3EEnd:
  warnpc $DF60                  ; (exact fit)

bank $3A
org $80A0                       ; Obj_UpdateAll: was CMP #$04 (Rain Flush's screen-wide rain,
  db $FF                        ; which skips shot collision); slot 4 collides like any shot
org $8110
  JSR Wpn_DmgBank
  NOP
org $8119                       ; was LDA $A0 / CMP #$0D: MM4's Skull Barrier path for the
  LDA $F6                       ; shots on Skull's table (Wpn_DmgBank)
  CMP #$2D
org $817D
  JSR Wpn_NoDeflect
  BEQ $81B2
  NOP
org $811F                       ; MM4 deleted any enemy whose entry in Skull's table has bit 7
  LDA $0408,x                   ; ($FF: every Grasstown enemy). Now (user, 2026-12-18: "deletes
  AND #$40                      ; enemies as opposed to deal damage") a shootable enemy takes
  BNE $8141                     ; a normal, piercing hit (Wpn_DamageMod sets the damage);
  LDY $0300,x                   ; only unshootable bit-7 objects (enemy shots) are deleted
  LDA $B700,y
  BPL $813C                     ; (unshootable, harmful: blocks the shot, as before)
  NOP
  NOP
  NOP
  JSR Obj_Delete                ; $8131
  warnpc $8135                  ; (exact fit)
org $8136                       ; slot 13's shot touching a harmful unshootable object (was
  JSR Wpn_ShotHit               ; JSR Obj_DeleteY): Doc's Skull Barrier blocks it
org $817A
  JSR Wpn_ShotHit
org $82B9
  JSR Wpn_Pierce
  NOP
org $830C
  JSR Wpn_ShotHit

bank $78
org $A000
; X = the shot. MM4 has set anim, direction ($0420: 1 right / 2 left, +8 up / +4 down)
; and its own straight-line speeds.
Fb_Init:
  LDA $0558,x
  SEC
  SBC #$46                      ; $47/$48/$49 -> 1/2/3
  BEQ .one
  CMP #$04
  BCC +
.one:
  LDA #$01
+
  CMP #$03
  BNE +
  LDA #$01                      ; full charge: MM4 already triples anim $49's damage
+
  STA $0450,x                   ; damage multiplier (shots never use HP)
  LDA $0558,x
  CMP #$48
  BCC +
  JSR Weapon_SpendAmmo          ; charged: one more unit than MM4 spends
+
  LDA #{FB_LIFE}
  STA $0480,x
  LDA #$AB                      ; 1.67 px/frame, Quote's fireball
  STA $03A8,x
  LDA #$01
  STA $03C0,x
  LDA #$00
  STA $03D8,x
  STA $03F0,x                   ; forward: starts level, then falls
  LDA $0420,x
  AND #$08
  BEQ +
  LDA #$80                      ; Up: thrown up at 2.5 px/frame
  STA $03D8,x
  LDA #$02
  STA $03F0,x
+
  LDA $0420,x
  AND #$04
  BEQ +
  LDA #$00                      ; Down: thrown down at 2 px/frame
  STA $03D8,x
  LDA #$FE
  STA $03F0,x
+
  LDA $0420,x
  AND #$03
  STA $0420,x                   ; vertical motion by speed from now on
  LDA #Fb_AI
  STA $0588,x
  LDA #Fb_AI>>8
  STA $05A0,x
Fb_AI:
  DEC $0480,x
  BNE +
  JMP Obj_Delete
+
  LDY #$2A                      ; Pharaoh Shot's probe sets
  JSR Obj_MoveVertical          ; gravity; C set = landed while falling
  BCC +
  LDA #$00
  STA $03D8,x
  LDA #{FB_BOUNCE}
  STA $03F0,x
+
  LDY #$30
  JSR Obj_MoveHorizontal        ; C set = wall
  BCC +
  LDA $0420,x
  EOR #$03
  STA $0420,x
  LDA $0528,x
  EOR #$40
  STA $0528,x
+
  RTS

; ===========================================================================
; Player_FireWeapon for slots 4, 9, 13 (core.asm Wpn_FireTramp). Called every frame
; while Mega Man stands, walks or is in the air with the weapon equipped.
; ===========================================================================
; core.asm Wpn_T78, $0F = 0: Player_FireWeapon (X = 0 after); 1: Wpn_ShotHit (MBat_Hit)
Wpn_Dispatch78:
  LDA $0F
  BNE +
  JSR Wpn_Fire78
  LDX #$00
  RTS
+
  CMP #$01
  BNE +
  JMP MBat_Hit
+
  CMP #$02
  BNE +
  JMP Menu_Names
+
  CMP #$03
  BNE +
  JMP WGet_Weapon
+
  JMP WGet_Rush
Wpn_Fire78:
  LDA $A0
  CMP #$09
  BNE +
  JMP PD_Fire
+
  CMP #$04
  BNE +
  JMP MS_Fire
+
  CMP #$0D
  BNE +
  JMP DocW_Fire
+
  CMP #$0B
  BNE +
  JMP MarioW_Fx
+
  CMP #$07
  BNE +
  JMP VK_Fire
+
  CMP #$08
  BNE +
  JMP PR_Fire
+
  RTS

; ---------------------------------------------------------------------------
; The buster's charge sound and flash for the charging weapons (user: "when charging a
; weapon, do the charge sound effect and the charge visual as with the Mega Buster").
; MM4's own tick ($3C:8073, Player_ChargeTick) runs for the buster only ($A0 = 0); this is
; the same, with its own count (DOC_CH, not $35): $22 at 50 frames, $27 from 100 (the
; count then loops 92-99), Mega Man's colours from $3C:926D/927D/928D (bank $3C is at
; $8000). Wpn_ChargeFx: B pressed or held; Wpn_ChargeEnd: released (colours back).
; ---------------------------------------------------------------------------
MarioW_Fx:                      ; slot 11, every frame before MM4's Pharaoh Shot code
  LDY $A0
  LDA $00B0,y
  AND #$7F
  BEQ .end
  LDA $16
  AND #$40
  BNE Wpn_ChargeFx
.end:
  JMP Wpn_ChargeEnd
Wpn_ChargeFx:
  LDA {DOC_CH}
  BEQ .start
  LDA {WCH_W}
  CMP $A0
  BEQ .tick
  LDA #$00                      ; another weapon's count (weapon changed): start over
  STA {DOC_CH}
.start:
  LDA $14
  AND #$40
  BEQ .rts
  LDA $A0
  STA {WCH_W}
  LDX #$02
-
  LDA $0611,x
  STA {WCH_PAL},x
  DEX
  BPL -
  LDA #$01
  STA {DOC_CH}
.rts:
  RTS
.tick:
  LDA $30                       ; (MM4 pauses it in states 4 and up)
  CMP #$04
  BCS .rts
  INC {DOC_CH}
  LDA {DOC_CH}
  CMP #$32
  BNE +
  LDA #$22
  JSR Sound_Play
+
  LDA {DOC_CH}
  CMP #$64
  BCC +
  LDA #$5C
  STA {DOC_CH}
  LDA #$27
  JSR Sound_Play
+
  LDA {DOC_CH}
  LSR
  LSR
  LSR
  AND #$FC
  BEQ .rts
  STA $00
  LDA {DOC_CH}
  LSR
  AND #$03
  ORA $00
  TAY
  LDA $926D,y
  STA $0611
  STA $0631
  LDA $927D,y
  STA $0612
  STA $0632
  LDA $928D,y
  STA $0613
  STA $0633
  INC $18
  RTS
Wpn_ChargeEnd:
  LDA {DOC_CH}
  BEQ .rts
  LDA #$00
  STA {DOC_CH}
  LDA {WCH_W}
  CMP $A0
  BNE .rts
  LDX #$02
-
  LDA {WCH_PAL},x
  STA $0611,x
  STA $0631,x
  DEX
  BPL -
  INC $18
.rts:
  RTS

; ===========================================================================
; Misery's Black Wind (slot 4, MM4's Rain Flush): "the same circle shield but smaller
; that Misery does; it kills small enemies that touch it (as long as they are not
; shielded) and when you fire the shield it fires homing bats that explode on enemy
; contact." Since 2026-12-18 (user) it damages whatever touches it instead.
; * B: the shield (MM4's Skull Barrier object, type $0F, anim $50) circles Mega Man.
;   It stays when it hits and does 2 a touch (bosses 1; enemy hit flash spaces hits);
;   enemy shots (unshootable objects) it touches are destroyed.
; * B again (user, 2026-12-18): one bat (type $0E) a press, launched forward, homing on
;   the nearest enemy for 1.5 s, 3 damage; each takes a ring off the shield and the rest
;   spin faster; the 6th press sends the last ring off as the last bat.
; * Fetch (user, 2026-12-18): a bat launched with a pickup (health, weapon energy, 1-up,
;   E-tank) within MS_FETCH px of Mega Man flies to it and carries it back; a bat that
;   misses or finds nothing turns back too. Back at Mega Man the shield gets a ring (a bat
;   back while the shield is itself out as the 6th is owed: MS_PEND). Hitting an enemy
;   spends the bat (and drops what it carried).
; * Energy: 2 for a shield (the bats are free).
; ===========================================================================
define MS_BATLIFE 150
define MS_SHIELD_DMG 2
define MS_BAT_DMG 3
define MS_PEND $603B             ; rings owed to a shield that is itself out as the 6th bat
define MS_OUT 90                 ; frames a bat flies out before coming back (missed / no target)
define MS_SEEK 150               ; frames a bat may take to reach a pickup
define MS_BACK 240               ; frames a bat may take to come back (then it's lost)
define MS_FETCH 112              ; a pickup this close to Mega Man (px, either side) is fetched
MS_Fire:
  LDA $0301                     ; the shield (always slot 1) hidden for a screen transition
  CMP #$0F                      ; (plains.asm Shield_TransStart): back on, onto Mega Man
  BNE +                         ; (kept cheap: this stage runs near the frame's CPU budget)
  LDA $0529
  AND #$04
  BEQ +
  EOR $0529
  ORA #$10
  STA $0529
  LDA $0378
  STA $0379
  LDA $0390
  STA $0391
  LDA $0330
  STA $0331
  LDA $0348
  STA $0349
+
  LDY $A0
  LDA $00B0,y
  AND #$7F
  BEQ .rts
  LDA $14
  AND #$40
  BEQ .rts
  LDA $0301
  CMP #$0F
  BEQ .bats
  ORA $0302
  ORA $0303
  BNE .rts                      ; bats still out
  LDX #$00
  LDY #$01
  LDA #{MS_ANIM_SHIELD}         ; six small rings circling
  JSR code_3FF452
  LDA #$0F
  STA $0301
  LDA #$06
  STA $0409                     ; hit shape: the barrier's
  LDA #$00
  STA {MS_PEND}
  JSR Weapon_SpendAmmo
  LDA #$19
  JMP Sound_Play
.bats:                          ; shield up: one bat a press (user, 2026-12-18: six bats,
  LDA $0559                     ; each takes a ring off; the rest spin faster)
  CMP #{MS_ANIM_RING1}
  BEQ .last                     ; the last ring: the shield itself flies off as the 6th
  LDY #$02
  LDA $0302
  BEQ +
  INY
  LDA $0303
  BNE .rts                      ; both bat slots busy
+
  JSR MS_Bat
  LDA $0559
  CMP #{MS_ANIM_SHIELD}
  BNE +
  LDA #{MS_ANIM_RING5_PREV}
+
  CLC
  ADC #$01
  LDY #$01
  JSR code_3FF490               ; one ring fewer (resets the anim's frame counter)
  JMP .snd
.last:
  LDY #$01
  JSR MS_Bat
.snd:
  LDA #$21
  JMP Sound_Play
.rts:
  RTS
MS_Bat:                         ; Y = slot 1-3: a bat from Mega Man
  LDX #$00
  LDA #{MS_ANIM_BAT}
  JSR code_3FF452
  LDA #$0E
  STA $0300,y
  LDA #$00
  STA $05A0,y                   ; -> MBat_Init
  RTS

; type $0E: a homing bat. X = slot 1-3. Speeds are signed 8.8: $03A8/$03C0 X,
; $03D8/$03F0 Y (+ = down), applied straight to the position (bats fly through walls).
MBat_Init:
  CPX #$04
  BNE +
  LDA #12                       ; slot 4: a bat's burst (MBat_Hit)
  STA $0480,x
  LDA #MBat_Burst
  STA $0588,x
  LDA #MBat_Burst>>8
  STA $05A0,x
  RTS
+
  LDA $A0
  CMP #$0D
  BNE +
  JMP DocW_Init
+
  LDA #$00                      ; forward at 2 px/frame (MM4: $0528 bit 6 = facing right)
  STA $03A8,x
  LDA $0528,x
  AND #$40
  BEQ +
  LDA #$04                      ; (+4 - 2 = +2)
+
  SEC
  SBC #$02
  STA $03C0,x
  LDA #$00
  STA $03D8,x
  LDA #$FF                      ; and up at 1
  STA $03F0,x
  LDA #$04
  STA $0408,x                   ; hit shape: small
  LDA #MBat_AI
  STA $0588,x
  LDA #MBat_AI>>8
  STA $05A0,x
  LDA #$00                      ; mode 0: out, homing on enemies
  STA $0498,x
  LDA #{MS_OUT}
  STA $0480,x
  JSR MBat_Item                 ; a pickup near Mega Man: fetch it (user, 2026-12-18)
  BCS MBat_AI
  TYA
  STA $04B0,x
  LDA #$01
  STA $0498,x
  LDA #{MS_SEEK}
  STA $0480,x
; Modes ($0498): 0 out (homing on enemies), 1 to a pickup ($04B0 = its slot), 2 carrying
; it back, 3 coming back empty. Back at Mega Man, the pickup is put on him (its own code
; collects it) and the shield gets a ring back. A bat that hits an enemy is spent.
MBat_AI:
  LDA $0498,x
  BNE .notout
  DEC $0480,x
  BNE +
  JMP MBat_Return               ; missed, or nothing to hit
+
  JSR MBat_Steer
  JSR MBat_Move
  LDA $0300,x
  CMP #$0E
  BNE .rts0
  LDA $0330,x                   ; at the screen's edge: turn back (MM4 removes objects
  SEC                           ; that leave the screen)
  SBC $FC
  CMP #$14
  BCC .turn
  CMP #$EC
  BCS .turn
  LDA $0378,x
  CMP #$14
  BCC .turn
  CMP #$DC
  BCC .rts0
.turn:
  JMP MBat_Return
.rts0:
  RTS
.notout:
  CMP #$01
  BNE .back
  JSR MBat_ItemOk               ; Y = the pickup, still there
  BCS .ret
  DEC $0480,x
  BNE +
.ret:
  JMP MBat_Return
+
  JSR MBat_Seek
  JSR MBat_Move
  LDA $0300,x
  CMP #$0E
  BNE +                         ; gone off screen
  LDY $04B0,x                   ; reached: carry it
  LDA #$0A
  JSR MBat_Near
  BCS +
  LDA $0588,y                   ; its own code parked on an RTS ($3B:BBC2) while carried:
  STA $04C8,x                   ; not moved, not collected until handed over
  LDA $05A0,y
  STA $04E0,x
  LDA #$C2
  STA $0588,y
  LDA #$BB
  STA $05A0,y
  LDA #$02
  STA $0498,x
  LDA #{MS_BACK}
  STA $0480,x
+
  RTS
.back:
  DEC $0480,x
  BNE +
  JMP MBat_Del                  ; lost on the way back
+
  LDY #$00
  JSR MBat_Seek
  JSR MBat_Move
  LDA $0300,x
  CMP #$0E
  BNE .rts                      ; gone off screen
  LDA $0498,x
  CMP #$02
  BNE .home
  JSR MBat_ItemOk
  BCS .lost
  LDA $0330,x                   ; the pickup hangs under the bat
  STA $0330,y
  LDA $0348,x
  STA $0348,y
  LDA $0378,x
  CLC
  ADC #$06
  STA $0378,y
  JMP .home
.lost:
  LDA #$03
  STA $0498,x
.home:
  LDY #$00
  LDA #$0C
  JSR MBat_Near
  BCS .rts
  LDA $0498,x                   ; back at Mega Man
  CMP #$02
  BNE +
  JSR MBat_ItemOk
  BCS +
  LDA $0330                     ; hand it over
  STA $0330,y
  LDA $0348
  STA $0348,y
  LDA $0378
  STA $0378,y
  JSR MBat_Drop
+
  JSR MS_Ring
  BCS .rts                      ; this bat became the shield
  JMP MBat_Del
.rts:
  RTS
MBat_Return:
  LDA #$03
  STA $0498,x
  LDA #{MS_BACK}
  STA $0480,x
  RTS

; Y = target: straight at it, speed d/16 px a frame each way, +-2.5 at most (no overshoot)
MBat_Seek:
  LDA $0330,y
  SEC
  SBC $0330,x
  STA $00
  LDA $0348,y
  SBC $0348,x
  STA $01
  JSR MBat_Prop
  STA $03C0,x
  LDA $02
  STA $03A8,x
  LDA $0378,y
  SEC
  SBC $0378,x
  STA $00
  LDA #$00
  SBC #$00
  STA $01
  JSR MBat_Prop
  STA $03F0,x
  LDA $02
  STA $03D8,x
  RTS
MBat_Prop:                      ; $00/$01 = signed d: A:$02 = d * 16, within +-$0280
  LDA $01
  BMI .neg
  BNE .maxp
  LDA $00
  CMP #40
  BCS .maxp
  BCC .mul
.neg:
  CMP #$FF
  BNE .maxn
  LDA $00
  CMP #$D9
  BCC .maxn
.mul:
  ASL $00
  ROL $01
  ASL $00
  ROL $01
  ASL $00
  ROL $01
  ASL $00
  ROL $01
  LDA $00
  STA $02
  LDA $01
  RTS
.maxp:
  LDA #$80
  STA $02
  LDA #$02
  RTS
.maxn:
  LDA #$80
  STA $02
  LDA #$FD
  RTS

; A = range, Y = slot: C clear if the bat X is within A px of it both ways (same screen)
MBat_Near:
  STA $00
  LDA $0330,y
  SEC
  SBC $0330,x
  STA $01
  LDA $0348,y
  SBC $0348,x
  BEQ .px
  CMP #$FF
  BNE .far
  LDA $01
  EOR #$FF
  ADC #$00
  STA $01
  JMP .x
.px:
  LDA $01
.x:
  CMP $00
  BCS .far
  LDA $0378,y
  SEC
  SBC $0378,x
  BCS +
  EOR #$FF
  ADC #$01
+
  CMP $00
  RTS
.far:
  SEC
  RTS

; Y = this bat's pickup: C set if it is gone (collected, timed out or replaced)
MBat_ItemOk:
  LDY $04B0,x
  LDA $0300,y
  BEQ .no
  JMP MBat_IsItem
.no:
  SEC
  RTS
; Y = a slot: C clear if it holds a pickup (MM4's item code, $3B:BBC3/$BC44/$BC4A/$BC7A,
; anims $1A-$1F: health, weapon energy, 1-up, E-tank)
MBat_IsItem:
  LDA $0528,y
  BPL .no
  LDA $0558,y
  CMP #$1A
  BCC .no
  CMP #$20
  BCS .no
  LDA $05A0,y
  CMP #$BB
  BEQ .ok
  CMP #$BC
  BNE .no
.ok:
  CLC
  RTS
.no:
  SEC
  RTS

; Y = the pickup nearest Mega Man within MS_FETCH px that no other bat is after; C set if none
MBat_Item:
  LDA #{MS_FETCH}
  STA $02                       ; best distance
  LDA #$00
  STA $03
  LDY #$17
.scan:
  LDA $0300,y
  BEQ .next
  JSR MBat_IsItem
  BCS .next
  STX $04
  LDX #$01                      ; taken by another bat?
-
  CPX $04
  BEQ +
  LDA $0300,x
  CMP #$0E
  BNE +
  LDA $0498,x
  BEQ +
  CMP #$03
  BEQ +
  TYA
  CMP $04B0,x
  BEQ .taken
+
  INX
  CPX #$04
  BNE -
  LDX $04
  LDA $0330,y                   ; |dx| to Mega Man
  SEC
  SBC $0330
  STA $00
  LDA $0348,y
  SBC $0348
  BEQ .pos
  CMP #$FF
  BNE .next
  LDA $00
  EOR #$FF
  ADC #$00
  JMP .cmp
.taken:
  LDX $04
  JMP .next
.pos:
  LDA $00
.cmp:
  CMP $02
  BCS .next
  STA $02
  STY $03
.next:
  DEY
  CPY #$07
  BNE .scan
  LDY $03
  BEQ +
  CLC
  RTS
+
  SEC
  RTS

; A bat X is back: the shield gets a ring. C set: the bat's slot is now the shield.
MS_Ring:
  CPX #$01
  BEQ .self
  LDA $0301
  CMP #$0F
  BEQ .add
  CMP #$0E
  BNE .new
  LDA {MS_PEND}                 ; the shield is out as the 6th bat: owed when it's back
  CMP #$05
  BCS +
  INC {MS_PEND}
+
  CLC
  RTS
.add:
  LDA $0559
  CMP #{MS_ANIM_SHIELD}
  BEQ .done                     ; already six
  SEC
  SBC #$01                      ; one ring more
  CMP #{MS_ANIM_RING5_PREV}
  BNE +
  LDA #{MS_ANIM_SHIELD}         ; (5 rings + 1 = the full shield)
+
  LDY #$01
  JSR code_3FF490
.done:
  CLC
  RTS
.new:
  LDA #$00
  STA {MS_PEND}
.self:
  JSR MS_Shield
  CPX #$01
  BEQ +
  CLC
  RTS
+
  SEC
  RTS
; the shield in slot 1 with 1 + MS_PEND rings (MS_PEND cleared). Keeps X.
MS_Shield:
  STX $05
  LDA $10
  PHA
  LDA {MS_PEND}
  LDY #$00
  STY {MS_PEND}
  CMP #$05
  BCC +
  LDA #{MS_ANIM_SHIELD}         ; six
  BNE .anim
+
  STA $00
  LDA #{MS_ANIM_RING1}
  SEC
  SBC $00
.anim:
  LDX #$00
  LDY #$01
  JSR code_3FF452
  LDA #$0F
  STA $0301
  LDA #$00                      ; tick hi 0: MM4 starts the slot as a new type $0F, as
  STA $05A1                     ; Obj_Delete leaves it (the 6th bat becoming the shield kept its
                                ; bat tick, then run in type $0F's bank $3B; Claude, 2026-12-19)
  LDA #$06
  STA $0409
  PLA
  STA $10
  LDX $05
  LDA #$21
  JMP Sound_Play
; bat X carrying a pickup lets go of it: the pickup's own code back
MBat_Drop:
  LDA $0498,x
  CMP #$02
  BNE +
  JSR MBat_ItemOk
  BCS +
  LDA $04C8,x
  STA $0588,y
  LDA $04E0,x
  STA $05A0,y
  LDA #$03
  STA $0498,x
+
  RTS
; a bat X ends: if it was the shield's own (slot 1), rings owed come back as the shield
MBat_Del:
  JSR MBat_Drop
  JSR Obj_Delete
  CPX #$01
  BNE +
  LDA {MS_PEND}
  BEQ +
  DEC {MS_PEND}
  JSR MS_Shield
+
  RTS

; X = a homing object (bat, Doc's Dive Missile): speeds toward the nearest enemy, +-2.5 max
MBat_Steer:
  JSR MBat_Target                ; Y = nearest enemy, or none (C set)
  BCC MBat_SteerY
  RTS
MBat_SteerY:                    ; toward object Y
  ; steer: X speed toward the target
  LDA $0330,y
  SEC
  SBC $0330,x
  LDA $0348,y
  SBC $0348,x                   ; sign of target - bat (16-bit)
  BMI .left
  LDA $03A8,x
  CLC
  ADC #$20
  STA $03A8,x
  LDA $03C0,x
  ADC #$00
  STA $03C0,x
  JMP .vy
.left:
  LDA $03A8,x
  SEC
  SBC #$20
  STA $03A8,x
  LDA $03C0,x
  SBC #$00
  STA $03C0,x
.vy:
  LDA $0378,y
  CMP $0378,x
  BCC .up
  LDA $03D8,x
  CLC
  ADC #$20
  STA $03D8,x
  LDA $03F0,x
  ADC #$00
  STA $03F0,x
  JMP .clamp
.up:
  LDA $03D8,x
  SEC
  SBC #$20
  STA $03D8,x
  LDA $03F0,x
  SBC #$00
  STA $03F0,x
.clamp:
  LDA $03C0,x                   ; |speed| < 2.5 px/frame each way
  JSR MBat_Clamp
  STA $03C0,x
  BCC +
  LDA #$80
  STA $03A8,x
+
  LDA $03F0,x
  JSR MBat_Clamp
  STA $03F0,x
  BCC +
  LDA #$80
  STA $03D8,x
+
  RTS

; X += signed vx ($03A8/$03C0), Y += signed vy ($03D8/$03F0, + = down), through walls;
; gone off the top or bottom; faces the way it flies
MBat_Move:
  LDA $0318,x                   ; X += vx (sub-pixel $0318)
  CLC
  ADC $03A8,x
  STA $0318,x
  LDA $0330,x
  ADC $03C0,x
  STA $0330,x
  LDY #$00
  LDA $03C0,x
  BPL +
  DEY
+
  TYA
  ADC $0348,x
  STA $0348,x
  LDA $0360,x                   ; Y += vy (sub-pixel $0360)
  CLC
  ADC $03D8,x
  STA $0360,x
  LDA $0378,x
  ADC $03F0,x
  STA $0378,x
  CMP #$08                      ; off the top or bottom: gone
  BCC .gone
  CMP #$F0
  BCC .face
.gone:
  LDA $A0
  CMP #$04
  BEQ +
  JMP Obj_Delete
+
  JMP MBat_Del
.face:
  LDA $0528,x                   ; face the way it flies
  AND #$BF
  LDY $03C0,x
  BMI +
  ORA #$40
+
  STA $0528,x
  RTS

; A = speed high byte: C set and A clamped to +2 / -3 (with low $80 = +-2.5) when beyond
MBat_Clamp:
  BMI .neg
  CMP #$02
  BCC .ok
  LDA #$02
  SEC
  RTS
.neg:
  CMP #$FD
  BCS .ok
  LDA #$FD
  SEC
  RTS
.ok:
  CLC
  RTS

; Y = the nearest live, shootable enemy (slots 8-23) by X distance; C set if none
MBat_Target:
  LDA #$FF
  STA $00                       ; best distance
  LDA #$00
  STA $01                       ; best slot
  LDY #$17
.scan:
  LDA $0300,y
  BEQ .next
  LDA $0528,y
  BPL .next                     ; not active/visible
  LDA $0408,y
  AND #$40
  BEQ .next                     ; not shootable
  LDA $0330,y
  SEC
  SBC $0330,x
  STA $02
  LDA $0348,y
  SBC $0348,x
  BEQ .pos
  CMP #$FF
  BNE .next                     ; a screen or more away
  LDA $02
  EOR #$FF                      ; |dx| for a negative difference
  STA $02
.pos:
  LDA $02
  CMP $00
  BCS .next
  STA $00
  STY $01
.next:
  DEY
  CPY #$07
  BNE .scan
  LDY $01
  BEQ .none
  CLC
  RTS
.none:
  SEC
  RTS

; ===========================================================================
; Doc Robot's weapon (slot 13, MM4's Skull Barrier): "fire a random MM4 weapon every
; time; at normal shot it only fires one thing, charge it up and it fires two."
; * B: one of six MM4 weapons at random (Pharaoh Shot, Ring Boomerang, Dive Missile,
;   Drill Bomb, Dust Crusher, Skull Barrier; Rain Flush and Flash Stopper act on the
;   whole screen and are left out), with MM4's own tiles and damage tables.
; * Hold B to the buster's full charge (92 frames; its sound and flash) and release:
;   two different ones at once.
; * Energy: 1 a weapon. Objects: type $0E (like the bats), kind in $0510.
; Kinds: 0 Pharaoh, 1 Ring, 2 Dive, 3 Drill, 4 Dust, 5 Skull, 6 Dust piece.
; ===========================================================================
define DOC_FULL $5C              ; the buster's full charge (its big shot from $5C)
define DOC_SKULL_HITS 10        ; (user: the barrier survives 10 consecutive hits)
DocW_Fire:
  LDY $A0
  LDA $00B0,y
  AND #$7F
  BNE +
  JMP Wpn_ChargeEnd
+
  LDA $14
  AND #$40
  BEQ .held
  LDA #$00                      ; new press: one, and start charging
  STA $0F
  JSR DocW_Rand
  JSR DocW_Shoot
  JMP Wpn_ChargeFx
.held:
  LDA {DOC_CH}
  BEQ .rts
  LDA $16
  AND #$40
  BEQ .release
  JMP Wpn_ChargeFx
.rts:
  RTS
.release:
  LDA {DOC_CH}
  PHA
  JSR Wpn_ChargeEnd
  PLA
  CMP #{DOC_FULL}
  BCC .rts
  JSR DocW_Rand                  ; charged: two different ones, 8 px apart
  PHA
  LDA #$FC
  STA $0F
  PLA
  PHA
  JSR DocW_Shoot
  JSR DocW_Rand5
  STA $00
  PLA
  SEC                           ; (first + 1 + 0..4) mod 6
  ADC $00
  CMP #$06
  BCC +
  SBC #$06
+
  JSR DocW_OneSkull
  LDY #$04
  STY $0F
  JMP DocW_Shoot

; A = 0-5 at random (no Skull Barrier while one is out)
DocW_Rand:
  JSR DocW_Rnd
-
  CMP #$06
  BCC +
  SBC #$06
  JMP -
+
DocW_OneSkull:                  ; A = kind: Skull Barrier becomes Pharaoh Shot while one is out
  CMP #$05
  BNE .rts
  LDY #$03
-
  LDA $0300,y
  CMP #$0E
  BNE +
  LDA $0510,y
  CMP #$05
  BNE +
  LDA #$00                      ; Pharaoh Shot instead
  RTS
+
  DEY
  BNE -
  LDA #$05
.rts:
  RTS
DocW_Rand5:
  JSR DocW_Rnd
-
  CMP #$05
  BCC +
  SBC #$05
  JMP -
+
  RTS
DocW_Rnd:
  LDA {DOC_RNG}
  ASL
  ASL
  CLC
  ADC {DOC_RNG}
  CLC
  ADC #$1B
  ADC $92                       ; MM4's frame counter
  STA {DOC_RNG}
  RTS

; A = kind, $0F = y offset: one MM4 weapon from Mega Man (needs energy and a free slot 1-3)
DocW_Shoot:
  STA $0E
  LDY $A0
  LDA $00B0,y
  AND #$7F
  BEQ .rts
  LDY #$03
-
  LDA $0300,y
  BEQ +
  DEY
  BNE -
.rts:
  RTS
+
  LDA #$02
  STA $0420,y
  LDA $0528
  AND #$40
  BEQ +
  LDA #$01
  STA $0420,y
+
  LDA $0420,y
  AND #$01
  STA $10
  LDX $0E
  LDA DocW_Anim,x
  LDX #$00
  JSR code_3FF49C
  LDA #$0E
  STA $0300,y
  LDA $0E
  STA $0510,y
  LDA $0378,y
  CLC
  ADC $0F
  STA $0378,y
  LDA #$00
  STA $05A0,y                   ; -> DocW_Init
  LDA #$10                      ; shooting pose (as MM4's own weapons)
  STA $32
  LDA $33
  BNE +
  LDA #$01
  STA $33
  INC $0558
+
  JSR Weapon_SpendAmmo
  LDX $0E
  LDA DocW_Sound,x
  JSR Sound_Play
  LDX #$00
  RTS

; X = a new Doc shot (kind in $0510, $0420 bit 0 = right)
DocW_Init:
  LDY $0510,x
  LDA DocW_Shape,y
  STA $0408,x
  LDA DocW_Life,y
  STA $0480,x
  LDA #$00
  STA $03A8,x
  STA $03D8,x
  STA $04B0,x
  STA $04E0,x
  STA $0468,x
  STA $04F8,x                   ; Skull Barrier: hits taken
  LDA DocW_VX,y
  STA $03C0,x
  LDA DocW_VY,y
  STA $03F0,x
  LDA DocW_AX,y
  STA $0498,x
  BPL +
  DEC $04B0,x                   ; sign-extended
+
  LDA DocW_AY,y
  STA $04C8,x
  BPL +
  DEC $04E0,x
+
  CPY #$06
  BNE .dir
  LDA DocW_PieceVX-1,x           ; Dust Crusher's pieces: left / up / right by slot,
  STA $03C0,x                   ; unseen and harmless for 6 frames (they start on the enemy)
  LDA #$06
  STA $0468,x
  LDA $0528,x
  AND #$7F
  STA $0528,x
  JMP .go
.dir:
  LDA $0420,x
  AND #$01
  BNE .go
  LDA #$00                      ; facing left: negate the x speed and acceleration
  SEC
  SBC $03A8,x
  STA $03A8,x
  LDA #$00
  SBC $03C0,x
  STA $03C0,x
  LDA #$00
  SEC
  SBC $0498,x
  STA $0498,x
  LDA #$00
  SBC $04B0,x
  STA $04B0,x
.go:
  LDA #DocW_AI
  STA $0588,x
  LDA #DocW_AI>>8
  STA $05A0,x
DocW_AI:
  DEC $0480,x
  BNE +
  JMP Obj_Delete
+
  LDY $0510,x
  CPY #$05
  BNE +
  LDA $0330                     ; Skull Barrier: around Mega Man
  STA $0330,x
  LDA $0348
  STA $0348,x
  LDA $0378
  STA $0378,x
  RTS
+
  LDA $0468,x                   ; a piece's harmless start
  BEQ +
  DEC $0468,x
  BNE +
  LDA $0528,x
  ORA #$80
  STA $0528,x
+
  CPY #$02
  BNE +
  JSR MBat_Steer                ; Dive Missile homes in
+
  LDA $03A8,x                   ; speeds += accelerations
  CLC
  ADC $0498,x
  STA $03A8,x
  LDA $03C0,x
  ADC $04B0,x
  STA $03C0,x
  LDA $03D8,x
  CLC
  ADC $04C8,x
  STA $03D8,x
  LDA $03F0,x
  ADC $04E0,x
  STA $03F0,x
  LDA $0510,x                   ; Drill Bomb: up to 4 px/frame
  CMP #$03
  BNE .move
  LDA $03C0,x
  BPL +
  EOR #$FF
+
  CMP #$04
  BCC .move
  LDA #$00
  STA $0498,x
  STA $04B0,x
.move:
  JMP MBat_Move

; Wpn_ShotHit: Y = a Doc shot that touched enemy X
DocW_Hit:
  LDA $0510,y
  CMP #$05
  BNE .other
  LDA $0300,x                   ; Skull Barrier: an object MM4 just destroyed ($3A:8131,
  BNE .rts                      ; Skull's table bit 7: enemy shots) counts as a hit; other
  LDA $04F8,y                   ; enemies wear it down in Wpn_DamageMod; the 10th breaks it
  CLC
  ADC #$01
  STA $04F8,y
  CMP #{DOC_SKULL_HITS}
  BCC .rts
  JMP code_3FFCCF
.other:
  PHA
  JSR code_3FFCCF
  PLA
  CMP #$04
  BEQ .dust
  CMP #$03
  BNE .rts
  LDA #{DOC_ANIM_BOOM}          ; Drill Bomb bursts
  JMP MBat_BurstAt
.dust:
  LDA $10                       ; Dust Crusher: three pieces from the enemy
  PHA
  LDY #$03
-
  LDA $0300,y
  BNE +
  STY $01
  LDA #{DOC_ANIM_PIECE}
  JSR code_3FF452
  LDY $01
  LDA #$0E
  STA $0300,y
  LDA #$06
  STA $0510,y
  LDA #$00
  STA $05A0,y
+
  DEY
  BNE -
  PLA
  STA $10
  LDA #{DOC_ANIM_BOOM}
  JMP MBat_BurstAt
.rts:
  RTS

;                kind:  Phar  Ring  Dive  Drill Dust  Skull Piece
DocW_Anim:
  db {DOC_ANIM_PHARAOH}, {DOC_ANIM_RING}, {DOC_ANIM_DIVE}, {DOC_ANIM_DRILL}, {DOC_ANIM_DUST}, {DOC_ANIM_SKULL}, {DOC_ANIM_PIECE}
DocW_Sound:
  db $21, $19, $21, $1A, $21, $21, $21
DocW_Shape:
  db $00, $02, $04, $02, $02, $06, $00
DocW_Life:
  db 64, 96, 120, 90, 80, 240, 40
DocW_VX:                         ; whole px/frame forward
  db $04, $05, $02, $01, $03, $00, $00
DocW_VY:                         ; whole px/frame, + = down
  db $00, $00, $00, $00, $00, $00, $FD
DocW_AX:                         ; 1/256 px/frame/frame forward (Ring comes back)
  db $00, $E8, $00, $10, $00, $00, $00
DocW_AY:
  db $00, $00, $00, $00, $00, $00, $28
DocW_PieceVX:
  db $FE, $00, $02

; Wpn_ShotHit: Y = a slot 4 shot that touched enemy X. The shield stays; a bat is gone,
; with a burst (slot 4, outside the hit-tested slots 1-3) on the enemy.
MBat_Hit:
  LDA $A0
  CMP #$0D
  BNE +
  JMP DocW_Hit
+
  LDA $0300,y
  CMP #$0F
  BEQ +
  TYA                           ; a bat carrying a pickup lets go of it
  PHA
  TXA
  PHA
  TYA
  TAX
  JSR MBat_Drop
  PLA
  TAX
  PLA
  TAY
  PHA
  JSR code_3FFCCF
  PLA
  CMP #$01                      ; the shield's own bat (the 6th) spent: rings owed by
  BNE .burst                    ; bats that came back meanwhile form the shield again
  LDA {MS_PEND}
  BEQ .burst
  DEC {MS_PEND}
  JSR MS_Shield
.burst:
  LDA #{MS_ANIM_BURST}
  JMP MBat_BurstAt
+
  RTS

; A = anim: a burst at enemy X's position in slot 4 (if free; slot 4 is outside the
; hit-tested slots 1-3). Keeps X and $10.
MBat_BurstAt:
  LDY $0304
  BNE .rts
  STA $00
  LDA $10
  PHA
  LDA $00
  LDY #$04
  JSR code_3FF452
  LDA #$0E
  STA $0304
  LDA #$00
  STA $05A0+4                   ; -> MBat_Init, which makes slot 4 a burst
  PLA
  STA $10
.rts:
  RTS
MBat_Burst:
  DEC $0480,x
  BNE +
  JMP Obj_Delete
+
  RTS

; ===========================================================================
; Shovel Knight's Pile Drive (slot 9, MM4's Drill Bomb): "shoots Mega Man forward in
; the air a bit and once it stops and he lands it shakes the ground and spreads dirt
; which does splash damage."
; * Hold B to charge (the buster's charge sound and flash, Wpn_ChargeFx), release to
;   launch, on the ground or in the air (user, 2026-12-18: "the longer it's charged the
;   higher and further"); energy 2. Levels by frames held (DOC_CH): under 50 / 50-99 /
;   full: up 4 / 5 / 6 px/frame, pushed forward 1.5 / 2 / 2.5 px/frame for 28 / 36 / 44
;   frames on top of his own walking (A released doesn't cut it). One launch until he
;   lands; not while dirt is still flying. Invulnerable from launch to landing.
; * Landing: the ground shakes 16 frames and three clods of dirt fly out (left, right,
;   and high forward); they hurt with Drill Bomb's damage and vanish on landing.
; ===========================================================================
PD_Fire:
  LDA {PD_STATE}
  BEQ .idle
  LDA $30
  BEQ .land
  LDA $3C                       ; invulnerable until he lands (user, 2026-12-18): MM4's
  BNE +                         ; invincibility timer, kept at 1 (it is decremented before
  INC $3C                       ; this runs, and at 0 there is no blink; contact damage and
+                               ; spikes check it non-zero)
  LDA {PD_T}
  BEQ .rts
  DEC {PD_T}
  LDA $0420                     ; push forward, with MM4's own wall collision
  PHA
  LDA $03A8
  PHA
  LDA $03C0
  PHA
  LDY {PD_LV}
  LDA PD_PushL,y
  STA $03A8
  LDA PD_PushH,y
  STA $03C0
  LDA {PD_DIR}
  STA $0420
  LDX #$00
  LDY #$00
  JSR Obj_MoveHorizontal
  PLA
  STA $03C0
  PLA
  STA $03A8
  PLA
  STA $0420
.rts:
  RTS
.land:
  STA {PD_STATE}                ; (A = 0)
  JMP PD_Impact
.idle:
  LDY $A0
  LDA $00B0,y
  AND #$7F
  BNE +
  JMP Wpn_ChargeEnd
+
  LDA $14
  AND #$40
  BEQ .held
  JMP Wpn_ChargeFx              ; B newly pressed: start charging
.held:
  LDA {DOC_CH}
  BEQ .rts
  LDA $16
  AND #$40
  BEQ .release
  JMP Wpn_ChargeFx
.release:
  LDA {DOC_CH}
  LDY #$00
  CMP #$32
  BCC +
  INY
  CMP #{DOC_FULL}
  BCC +
  INY
+
  STY {PD_LV}
  JSR Wpn_ChargeEnd
  LDA $0301                     ; not while dirt is still flying
  ORA $0302
  ORA $0303
  BNE .rts
  JSR Weapon_SpendAmmo
  LDA #$02
  STA {PD_DIR}
  LDA $0528
  AND #$40
  BEQ +
  LDA #$01
  STA {PD_DIR}
+
  LDA #$01
  STA $30                       ; in the air (or still)
  STA $0498                     ; A released doesn't cut the hop
  STA {PD_STATE}
  LDA $3C                       ; invulnerable from this frame on (see above)
  BNE +
  INC $3C
+
  LDY {PD_LV}
  LDA #$00
  STA $03D8
  LDA PD_Up,y
  STA $03F0
  LDA PD_Time,y
  STA {PD_T}
  LDA #$21                      ; MM4's buster sound
  JMP Sound_Play
PD_Up:
  db 4, 5, 6
PD_Time:
  db 28, 36, 44
PD_PushL:
  db $80, $00, $80
PD_PushH:
  db $01, $02, $02

PD_Impact:
  LDA #16
  STA {SHAKE}
  LDA #$2E                      ; MM4's landing thud
  JSR Sound_Play
  LDY #$01
.slot:
  LDA $0300,y
  BNE .next
  LDA PD_Side-1,y
  STA $10                       ; spawn offset: 0 left, 1 right of Mega Man
  LDA #$46                      ; Drill Bomb's anim (dirt art: weapon page, later)
  LDX #$00
  JSR code_3FF49C               ; at the player, slot Y
  LDA #$09
  STA $0300,y                   ; type 9 -> Dirt_Init
  LDA #$00
  STA $05A0,y                   ; init pointer on its first update
.next:
  INY
  CPY #$04
  BNE .slot
  LDX #$00
  RTS
PD_Side:
  db 0, 1, 1

; type 9 (MM4's Drill Bomb object): a clod of dirt. X = slot 1-3 = which clod.
Dirt_Init:
  LDA Dirt_Dir-1,x
  CPX #$03
  BNE +
  LDA {PD_DIR}                  ; the third flies the way Mega Man faced
+
  STA $0420,x
  LDA Dirt_VXL-1,x
  STA $03A8,x
  LDA Dirt_VXH-1,x
  STA $03C0,x
  LDA Dirt_VYL-1,x
  STA $03D8,x
  LDA Dirt_VYH-1,x
  STA $03F0,x
  LDA #48
  STA $0480,x
  LDA #$04                      ; hit shape: Pharaoh Shot's small one
  STA $0408,x
  LDA #Dirt_AI
  STA $0588,x
  LDA #Dirt_AI>>8
  STA $05A0,x
Dirt_AI:
  DEC $0480,x
  BEQ .del
  LDY #$2A
  JSR Obj_MoveVertical
  BCS .del                      ; landed
  LDY #$30
  JSR Obj_MoveHorizontal
  BCS .del
  RTS
.del:
  JMP Obj_Delete
Dirt_Dir:
  db 2, 1, 1
Dirt_VXL:
  db $80, $80, $00
Dirt_VXH:
  db $01, $01, $01
Dirt_VYL:
  db $80, $80, $00
Dirt_VYH:
  db $02, $02, $04

; ---------------------------------------------------------------------------
; Pause menu names (user: "do the menu names"): MM4 draws its boss names from the menu
; screen's own map; after it has drawn every slot (rendering off, $3C:96B0 -> $3C:8126 ->
; Wpn_T78 2), the four new weapons' names replace TOAD / DRILL / PHARAOH / SKULL when
; owned. Letters are the menu font's BG tiles; the font has no Y, so one is uploaded over
; tile $1B (unused by the menu; tiles $00-$7F are reloaded when the menu closes).
; ---------------------------------------------------------------------------
Menu_Names:
  LDY #0                        ; MenuY_Queue: Y, C, F, V, W, one glyph a flush: the
.glyph:                         ; PPU queue must stay below $07A0, where MM4 keeps the
  LDX #0                        ; stage palette while the menu is open (a 90-byte queue
-                               ; overwrote it: corrupt colours after closing the menu)
  LDA MenuY_Queue,y
  STA $0780,x
  INY
  INX
  CPX #19
  BNE -
  LDA #$FF
  STA $0780,x
  TYA
  PHA
  JSR code_3EC330
  PLA
  TAY
  CPY #95
  BNE .glyph
  JSR Menu_Icons
  LDX #$05
.name:
  STX $0F
  LDY MenuName_Slot,x
  LDA $00B0,y
  BPL .next                     ; not owned: MM4 has blanked the line
  LDA #$04                      ; = $3C:9885's address: the slot's bar, one row up
  STA $0780
  LDA $2B
  AND #$20
  BEQ +
  ASL $0780
+
  LDA $9B4E,y
  ORA $0780
  STA $0780
  LDA $9B3F,y
  SEC
  SBC #$20
  STA $0781
  LDY MenuName_Len,x
  DEY
  STY $0782
  LDA MenuName_Off,x
  TAX
  LDY #$00
-
  LDA MenuName_Text,x
  STA $0783,y
  INX
  INY
  CPY $0782
  BCC -
  BEQ -
  LDA #$FF
  STA $0783,y
  JSR code_3EC330
  LDX $0F
.next:
  DEX
  BPL .name
  RTS
; The five weapons' icons (tools/menu_icons.py): grey BG tiles and the selected sprite,
; written straight to the PPU (rendering is off). Tiles are reloaded when the menu closes.
Menu_Icons:
  LDA $00
  PHA
  LDA $01
  PHA
  LDA #MenuIcon_Data
  STA $00
  LDA #MenuIcon_Data>>8
  STA $01
  LDX #$14                      ; 5 icons x 4 chunks (BG/spr x 2 rows) = 20 chunks
.chunk:
  LDY #$00
  LDA ($00),y
  STA $2006
  INY
  LDA ($00),y
  STA $2006
-
  INY
  LDA ($00),y
  STA $2007
  CPY #$21
  BNE -
  LDA $00
  CLC
  ADC #$22
  STA $00
  BCC +
  INC $01
+
  DEX
  BNE .chunk
  LDA $01                       ; then PROMPT's, which lies apart
  CMP #PromptIcon_Data>>8
  BEQ +
  LDA #PromptIcon_Data
  STA $00
  LDA #PromptIcon_Data>>8
  STA $01
  LDX #$04
  BNE .chunk
+
  PLA
  STA $01
  PLA
  STA $00
  RTS
MenuName_Slot:
  db $04, $09, $0B, $0D, $07, $08
MenuName_Len:
  db 10, 11, 11, 6, 8, 6
MenuName_Off:
  db 0, 10, 21, 32, 38, 46
; The weapons' own names, as on the weapon get screen. Menu font: A $0D B $42 D $34 E $46
; G $0B H $0C I $0A K $7F L $35 M $39 N $37 O $70 P $36 R $47 S $44 T $45 U $43 . $1C
; blank $00; uploaded with the menu (MenuY_Queue): Y $1B, and C $74 F $75 V $76 W $77
; (unused BG tiles < $80, keeping slot 7's icon tiles $54/$55/$64/$65 free).
; Left names fit 11 (cols 7-17), right 9 (cols 21-29).
MenuName_Text:
  db $42, $35, $0D, $74, $7F, $00, $77, $0A, $37, $34               ; BLACK WIND
  db $44, $0C, $70, $76, $46, $35, $00, $34, $47, $70, $36          ; SHOVEL DROP
  db $75, $0A, $47, $46, $00, $75, $35, $70, $77, $46, $47          ; FIRE FLOWER
  db $34, $1C, $44, $36, $0A, $37                                   ; D.SPIN
  db $76, $1C, $7F, $0A, $35, $35, $46, $47                         ; V.KILLER
  db $36, $47, $70, $39, $36, $45                                   ; PROMPT
MenuY_Queue:                    ; 5 records of 19 bytes: PPU address, count, 16 bytes
  db $01, $B0, $0F
  db $00, $66, $66, $3C, $18, $18, $18, $00   ; Y, plane 0 (the font's colour 1)
  db $00, $00, $00, $00, $00, $00, $00, $00
  db $07, $40, $0F
  db $00, $3C, $66, $60, $60, $66, $3C, $00   ; C (tile $74)
  db $00, $00, $00, $00, $00, $00, $00, $00
  db $07, $50, $0F
  db $00, $7E, $60, $78, $60, $60, $60, $00   ; F (tile $75)
  db $00, $00, $00, $00, $00, $00, $00, $00
  db $07, $60, $0F
  db $00, $66, $66, $66, $66, $3C, $18, $00   ; V (tile $76)
  db $00, $00, $00, $00, $00, $00, $00, $00
  db $07, $70, $0F
  db $00, $C6, $C6, $D6, $D6, $FE, $6C, $00   ; W (tile $77)
  db $00, $00, $00, $00, $00, $00, $00, $00
MenuY_QueueEnd:                 ; (Menu_Names: CPY #95 = its length)

  incsrc ../hack/gen/menu_icons.asm
  incsrc ../hack/prompt_fire.asm      ; the AI agents' PROMPT (slot 8): its trigger
Wpn78End:
  warnpc $B000                  ; $B000-$B64F: Misery's weapon sprites (weapon_gfx.asm)

; ---------------------------------------------------------------------------
; Weapon get (bank $39, after a boss): "YOU GOT" + the weapon's name, then RUSH JET /
; RUSH MARINE after stages 2 / 1. Placed in bank $78 $B650-$B7FF (after weapon_gfx).
; ---------------------------------------------------------------------------
org $B650
WGet_Weapon:                    ; $39:8D72: was LDY $22 / LDX $93B1,y / LDA #$9C / STA $B0,x
  LDY $22                       ; / INY / JSR code_399281
  LDX $93B1,y
  LDA #$9C
  STA $B0,x
  INY
  JMP WGet_Print
WGet_Rush:                      ; $39:8E5D: was LDY #9 / (stage 2: +0, else +1) / JSR ...
  LDY #$09
  LDA $22
  CMP #$02
  BEQ WGet_Print
  INY
WGet_Print:                     ; Y = MM4's text entry
  LDX #$07
-
  TYA
  CMP WGet_Entry,x
  BEQ +
  DEX
  BPL -
  JMP code_399281               ; an entry MM4 still has
+
  STY $04
  LDA WGet_Lo,x
  STA $02
  LDA WGet_Hi,x
  STA $03
  JMP $928D                     ; code_399281 after its table lookup
WGet_Entry:
  db 2, 3, 4, 7, 8, 9, 10, 5
WGet_Lo:
  db WGet_R2, WGet_R3, WGet_R4, WGet_R7, WGet_R8, WGet_R9, WGet_R10, WGet_R5
WGet_Hi:
  db WGet_R2>>8, WGet_R3>>8, WGet_R4>>8, WGet_R7>>8, WGet_R8>>8, WGet_R9>>8, WGet_R10>>8, WGet_R5>>8
WGet_R2:                       ; BLACK WIND
  db $21, $8F, $81, $8B, $80, $82, $8A, $9A, $96, $88, $8D, $83, $FF
WGet_R3:                       ; SHOVEL DROP
  db $21, $8F, $92, $87, $8E, $95, $84, $8B, $9A, $83, $91, $8E, $8F, $FF
WGet_R4:                       ; FIRE FLOWER
  db $21, $8F, $85, $88, $91, $84, $9A, $85, $8B, $8E, $96, $84, $91, $FF
WGet_R5:                       ; PROMPT
  db $21, $8F, $8F, $91, $8E, $8C, $8F, $93, $FF
WGet_R7:                       ; VAMPIRE KILLER
  db $21, $8F, $95, $80, $8C, $8F, $88, $91, $84, $9A, $8A, $88, $8B, $8B, $84, $91, $FF
WGet_R8:                       ; D.SPIN (user, 2026-12-18; was DOC ROULETTE)
  db $21, $8F, $83, $9C, $92, $8F, $88, $8D, $FF
WGet_R9:                       ; RUSH JET
  db $21, $8F, $91, $94, $92, $87, $9A, $89, $84, $93, $FF
WGet_R10:                       ; RUSH MARINE
  db $21, $8F, $91, $94, $92, $87, $9A, $8C, $80, $91, $88, $8D, $84, $FF
; --- Vampire Killer (slot 7, $B7): tap = chain whip, full charge = longer morning star.
; Either crack counts towards the same four-crack energy cost and deals the same damage.
VK_Fire:
  LDY $A0
  LDA $00B0,y
  AND #$7F
  BEQ .vk_end
  LDA $16                       ; B held?
  AND #$40
  BEQ .vk_rel
  JMP Wpn_ChargeFx              ; charge sound & flash
.vk_rel:
  LDA {DOC_CH}
  BEQ .vk_rts
  PHA                           ; save charge count
  JSR Wpn_ChargeEnd
  PLA
  LDY $0302                     ; one whip at a time (slot 2 draws it)
  BNE .vk_rts
  CMP #50                       ; full charge -> morning star
  BCC .vk_tap
  LDA #{VK_ANIM_STAR}
  LDY #{VK_REACH_STAR}
  LDX #$06                      ; hitbox +-22 px around the chain's middle
  JSR VK_Spawn
  LDA #$24                      ; charged whip crack SFX
  BNE .vk_crack
.vk_tap:
  LDA #{VK_ANIM_CHAIN}
  LDY #{VK_REACH_CHAIN}
  LDX #$03                      ; hitbox +-14 px
  JSR VK_Spawn
  LDA #$28                      ; whip crack SFX
.vk_crack:
  PHA
  INC {VK_CRACKS}
  LDA {VK_CRACKS}
  CMP #4
  BCC +
  LDA #0
  STA {VK_CRACKS}
  JSR Weapon_SpendAmmo
+
  PLA
  JMP Sound_Play
.vk_end:
  JMP Wpn_ChargeEnd
.vk_rts:
  RTS
VK_Spawn:                       ; A = anim, Y = reach px, X = hitbox (for the hitter)
  STY $00
  STX $01
  LDY #$02
  LDX #$00
  JSR code_3FF452               ; Mega Man's position/facing, anim A (zeroes $0468/$0480,y)
  LDA $00
  STA $0480,y
  LDA $0528,y                   ; at the whip's middle from the first frame (VK_WhipTick)
  AND #$40
  BEQ .left
  LDA $0330,y
  CLC
  ADC $00
  STA $0330,y
  LDA $0348,y
  ADC #$00
  STA $0348,y
  JMP .placed
.left:
  LDA $0330,y
  SEC
  SBC $00
  STA $0330,y
  LDA $0348,y
  SBC #$00
  STA $0348,y
.placed:
  LDA $01
  STA $0408,y
  LDA #{VK_LIFE}
  STA $0468,y
  LDA #$00                      ; tick hi 0: started as type $07 (VK_WhipInit)
  STA $05A0,y
  LDA #$07
  STA $0300,y
  LDA #{VK_LIFE}                ; shooting pose (arm out) for the whole crack, as CV3's
  STA $32                       ; Trevor holds his whip pose
  LDA $33
  BNE +
  LDA #$01
  STA $33
  INC $0558
+
  RTS
WGet78End:
  warnpc $B800                  ; $B800-$BFFF: sprite/offset/anim pointer tables

bank $18                        ; the text font (tiles $80-$9B, loaded from $9800): tile $9C,
org $99C0                       ; blank in MM4, becomes a period for D.SPIN
  db $00, $00, $00, $00, $00, $00, $C0, $C0
  db $00, $00, $00, $00, $00, $00, $00, $00

; ===========================================================================
; Damage changes (bank $46, core.asm entry 0). X = enemy, $10 = the shot, $12 = MM4's
; damage (nonzero). Then the bosses' guards.
; ===========================================================================
bank $46
org Core46End
Wpn_DamageMod:
  LDA $0300,x                   ; Ballos: he has the type of MM4's last capsule, which only two weapons can hurt
  CMP #$C4                      ; (and two of its table entries are graphics data now). His bones, bolts and
  BNE .table                    ; spikes share the type but cannot be shot: unchanged
  LDA $0408,x
  AND #$40
  BEQ .table
  LDY $A0
  LDA Wpn_Ballos,y
  STA $12
.table:
  LDA $12
  BEQ .none
  LDA $A0
  CMP #$04
  BNE .mario
  LDY $10                       ; Misery's shield 2, a bat 3, to everything they touch
  LDA $0300,y                   ; (user, 2026-12-18: damage, no more instant kills)
  LDY #{MS_BAT_DMG}
  CMP #$0E
  BEQ +
  LDY #{MS_SHIELD_DMG}
  CPX $0146                     ; bosses: 1 from the shield, as before
  BNE +
  LDY #$01
+
  STY $12
  BNE .guard
.mario:
  CMP #$0D
  BEQ .doc
  CMP #$08
  BEQ .prompt
  CMP #$0B
  BNE .guard
  LDY $10                       ; Mario's fireballs: x charge level
  LDA $0450,y
  CMP #$02
  BCC .guard
  TAY
  LDA $12
  CLC
-
  ADC $12
  DEY
  CPY #$01
  BNE -
  STA $12
.guard:
  JMP Doc_HealGuard
.none:
  RTS
.prompt:                        ; PROMPT: spawn x2, strike x4, orbit x3 (its slot is the command); Ballos as above
  LDA $0300,x
  CMP #$C4
  BEQ .guard
  LDY $10
  LDA Prompt_Mult-1,y
  TAY
  LDA #$00
  CLC
-
  ADC $12
  DEY
  BNE -
  STA $12
  JMP .guard
.doc:                           ; Doc Robot's shots: the copied MM4 weapon's own damage
  LDA $0300,x                   ; (bank $20 + its index), else the buster's
  CMP #$C4
  BEQ +                         ; (Ballos: Wpn_Ballos)
  LDY $10
  LDA $0510,y
  TAY
  LDA DocW_WBank,y
  STA $00
  LDA $F6
  PHA
  LDA $00
  STA $F6
  JSR $FF37
  LDY $0300,x
  LDA $B700,y
  AND #$7F
  STA $00
  PLA
  STA $F6
  JSR $FF37
  LDA $00
  BEQ +
  STA $12
+
  LDY $10                       ; Skull Barrier: a real hit (the enemy's hit flash is over,
  LDA $0510,y                   ; Wpn_Pierce) counts; the 10th breaks it
  CMP #$05
  BNE .guard
  LDA $05B8,x
  BNE .guard
  LDA $0408,x                   ; a shootable enemy (an unshootable one only clinks)
  AND #$40
  BEQ .guard
  LDA $04F8,y
  CLC
  ADC #$01
  STA $04F8,y
  CMP #{DOC_SKULL_HITS}
  BCC .guard
  LDA #$01                      ; gone on its next frame (DocW_AI; deleting a shot here
  STA $0480,y                   ; upsets the rest of MM4's hit handling)
  JMP .guard
DocW_WBank:                      ; kind -> $20 + MM4 weapon index
  db $2B, $28, $27, $29, $2A, $2D, $2A
Wpn_Ballos:                     ; by weapon slot ($A0), buster 2: he has 31 points in each of his four phases
  db 2,2,2,2,2,2,2,4,2,3,2,3,2,2
Prompt_Mult:
  db 2, 4, 3
Wpn46End:
