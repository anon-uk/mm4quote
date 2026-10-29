; ===========================================================================
; Spur ($A0 = 11), from CSE2 Shoot.cpp ShootBullet_Spur, Bullet.cpp ActBullet_Spur /
; ActBullet_SpurTail and gBulTbl 37-42, MycParam.cpp AddExpMyChar, 50 -> 60 fps:
; * Holding B charges: +2 EXP every Cave Story frame into the Spur's own level (Lv2 at
;   40, Lv3 after 60 more, full at 200: gArmsLevelTable), with no LEVEL UP (code 13);
;   letting go empties it (ZeroExpMyChar).
; * At Lv1 a press fires the Polar Star's Lv3 shot (bullet 6). Letting go after a charge
;   at Lv2 / Lv3 fires the laser (bullet 37 / 38, 39 when the bar was full): 6.67 px/f
;   (0x1000) after its first frame, for 36 frames (30); it goes through walls; each hit
;   does its hits left (4 / 8 / 12, 1 less each hit) and it goes at 0.
; * Nothing fires while a laser or its trail is out (CountArmsBullet(13) / (14)).
; * The trail: Cave Story leaves a tail bullet (3 / 6 / 11 damage, 6 px boxes, 22 Cave
;   Story frames) every frame along the laser's way. Here (user's choice) the same
;   stretch -- from where the head was 26 frames ago to the head -- hurts what is in it
;   (12 px across) through up to 3 invisible hit boxes put on those things each frame,
;   and 3 trail sprites follow the head.
; Not copied: a tail hits once, the trail here as often as MM4's invulnerability frames
; allow; the charge sounds (59-61, 65: MM4's tick at Lv2, Lv3 and full); the shoot caret;
; Lv2's 4 px across (6 / 4 here: MM4 has no 4 x 6 box).
; ===========================================================================
define SP_TAIL  $AD             ; anims (quote2chr.py): trail level 1-3 x (h, v) x frame 0/1
define SP_BOX   $B7             ; the invisible hit box
define SP_HEAD  $BB             ; laser heads: level 1-3 x (h, v)
define SP_END   $C1
define QSPC     $6105           ; spur_charge != 0 (B held)
define QSPT     $6106           ; Cave Story frame clock for the charge
define QSPS     $6110           ; the beam's 3 hit boxes ($6110-2) and 3 sprites ($6113-5)

; --- bank $46 ($8000-$87FF: free since the weapon pages moved to bank $48) ----------
bank $46
org $8000

; X = 0, every frame the Spur is equipped (Player_FireWeapon)
Quote_SpurFire:
  JSR Quote_SyncWeapon
  LDA {QLV}                     ; ShootBullet_Spur's level: this frame's, before letting go
  STA $0D
  LDA #$00
  STA $0C                       ; bShot
  LDA $16
  AND #$40
  BEQ .released
  LDA #$01
  STA {QSPC}
  LDA {QSPT}                    ; AddExpMyChar(2) each Cave Story frame
  CLC
  ADC #$05
  CMP #$06
  BCC +
  SBC #$06
  STA {QSPT}
  JSR Quote_SpurCharge
  JMP .gate
+
  STA {QSPT}
  JMP .gate
.released:
  LDA {QSPC}
  STA $0C                       ; a charge let go: shoot
  LDA #$00
  STA {QSPC}
  LDA $0D
  CMP #$02
  BNE +
  LDA {QEXP}
  CMP #200
  BCC +
  INC $0D                       ; full at Lv3 (bMax): bullet 39
+
  LDA #$00                      ; ZeroExpMyChar
  STA {QLV}
  STA {QEXP}
.gate:
  LDY #$04                      ; a laser or its boxes out: nothing fires
-
  LDA $0300,y
  BEQ +
  LDA $0558,y
  CMP #{SP_BOX}
  BCC +
  CMP #{SP_END}
  BCC .rts
+
  DEY
  BNE -
  LDA $0D
  BNE .laser
  LDA {QLV}                     ; Lv1: a press fires bullet 6 (the Polar Star's Lv3)
  PHA
  LDA #$02
  STA {QLV}
  JSR Quote_Fire
  PLA
  STA {QLV}
  RTS
.laser:
  LDA $0C
  BEQ .rts
  JMP Quote_SpurLaser
.rts:
  RTS

; +2 EXP; Lv3 stops at full. X = 0 kept.
Quote_SpurCharge:
  LDA $A0
  ASL
  ADC $A0
  ADC {QLV}
  TAY
  LDA {QEXP}
  CMP Quote_ExpNeed,y
  BCS .rts                      ; full already
  ADC #$02
  STA {QEXP}
  CMP Quote_ExpNeed,y
  BCC .rts
  LDA {QLV}
  CMP #$02
  BCS .full
  INC {QLV}
  LDA #$00
  STA {QEXP}
  BEQ .tick
.full:
  LDA Quote_ExpNeed,y
  STA {QEXP}
.tick:
  LDA #$29                      ; MM4's energy tick (Cave Story: none / sound 65 when full)
  JMP Sound_Play
.rts:
  RTS

; the laser, level $0D (1 / 2 / 3 = charged to Lv2 / Lv3 / full: bullets 37-39), in a
; free shot slot, with its parts
Quote_SpurLaser:
  JSR Quote_FreeShot
  BCC +
  RTS
+
  STY $07
  JSR Quote_Aim                 ; $02: 0 forward, 1 up, 2 down
  LDX $02
  LDA Quote_MisAimDir,x
  BPL +
  LDA #$00
  LDX $31
  CPX #$01
  BNE +
  LDA #$02
+
  STA $03                       ; direction 0 left, 1 up, 2 right, 3 down
  LDY $07
  LDX #$00
  LDA #{SP_BOX}
  JSR $F452                     ; at the player
  JSR Quote_BladeInit           ; type 2, cleared, direction, shown (mirrored unless left)
  LDA #$00
  STA $04F8,y
  STA $0420,y                   ; flying
  LDX $0D
  TXA
  STA $04E0,y                   ; its level 1-3 (bullets 37-39)
  LDA Quote_SpurLife-1,x
  STA $0480,y                   ; hits left = its damage
  LDA #100
  STA $0450,y                   ; (MM4's hit count: the life above says when it goes)
  ; Shoot.cpp's offsets from Quote's centre: forward (+6, +3), up (+1, -8), down (+1, +8)
  LDX $02
  LDA Quote_SpurDX,x
  LDX $31
  CPX #$01
  BEQ +
  EOR #$FF
  CLC
  ADC #$01
+
  JSR Quote_AddX
  LDX $02
  LDA Quote_SpurDY,x
  CLC
  ADC #$04
  CLC
  ADC $0378,y
  STA $0378,y
  ; the trail's far end starts here ($0498 fraction, $04B0/$04C8 along)
  LDA #$00
  STA $0498,y
  LDA $0330,y
  STA $04B0,y
  LDA $0348,y
  STA $04C8,y
  LDA $03
  AND #$01
  BEQ +
  LDA $0378,y
  STA $04B0,y
  LDA #$00
  STA $04C8,y
+
  ; anim and hit box: (level - 1) x 2 + vertical
  LDA $04E0,y
  SEC
  SBC #$01
  ASL
  STA $00
  LDA $03
  AND #$01
  ORA $00
  TAX
  LDA Quote_SpurShape,x
  STA $0408,y
  TXA
  CLC
  ADC #{SP_HEAD}
  JSR $F490
  STY $06
  ; 3 hit boxes (shot slots, none when they're full), 3 trail sprites (slots 8-23)
  LDX #$00
.part:
  STX $05
  CPX #$03
  BCS .spr
  JSR Quote_FreeShot
  BCS .none
  BCC .new
.spr:
  JSR $FB6C                     ; a free object slot 8-23 (C clear, Y)
  BCS .none
.new:
  LDX $06
  LDA #{SP_BOX}
  JSR $F452                     ; at the head
  JSR Quote_BladeInit
  LDA #$00
  STA $0528,y                   ; hidden, no hits, until the head places it
  STA $04F8,y
  LDA #$04
  STA $0408,y                   ; 2x2: it sits on what it hits
  LDA #100
  STA $0450,y
  LDA $06
  STA $0420,y                   ; its head
  LDA #{SP_BOX}
  JSR $F490
  TYA
  BNE .set
.none:
  LDA #$00
.set:
  LDX $05
  STA {QSPS},x
  INX
  CPX #$06
  BNE .part
  LDX #$00
  LDA #$21                      ; MM4's buster sound (Cave Story: 62-64)
  JMP Sound_Play

Quote_SpurLife:
  db 4, 8, 12                   ; gBulTbl 37-39 life (= damage)
Quote_SpurTailDmg:
  db 3, 6, 11                   ; gBulTbl 40-42 damage
Quote_SpurShape:                ; hit shapes ($3FFACE half y, x) by (level - 1) x 2 + vertical
  db 1, 23, 2, 23, 2, 2         ; Lv1 2 px across (2x6 / 7x4), Lv2 4 (6x6 / 7x4), Lv3 6
Quote_SpurDX:
  db 6, 1, 1
Quote_SpurDY:
  db 3, -8, 8

; Quote_Damage46 for the Spur: Y = shot slot -> A = Cave Story damage
Quote_SpurDamage:
  LDA $0558,y
  CMP #{SP_HEAD}
  BCS .head
  CMP #{SP_BOX}
  BEQ .tail
  LDA #$04                      ; bullet 6, the Polar Star's Lv3
  RTS
.head:
  LDA $0480,y                   ; its hits left, one less after this hit
  BEQ +
  SEC
  SBC #$01
  STA $0480,y
  ADC #$00                      ; (C set: the 1 back)
+
  RTS
.tail:
  LDA $0420,y
  TAY
  LDA $04E0,y
  TAY
  LDA Quote_SpurTailDmg-1,y
  RTS

; ---------------------------------------------------------------------------
; Type 2 AI (X = slot) for the laser head, which runs its trail; parts wait
; ---------------------------------------------------------------------------
Quote_SpurAI:
  LDA $0558,x
  CMP #{SP_HEAD}
  BCS .head
  LDA $0420,x                   ; a part whose head is gone (a reset, a stage change): go
  TAY
  LDA $0300,y
  CMP #$02
  BNE .del
  LDA $0558,y
  CMP #{SP_HEAD}
  BCC .del
  RTS
.del:
  JMP Obj_Delete
.head:
  INC $0468,x
  LDA #100
  STA $0450,x
  LDA $0468,x
  CMP #120
  BCS .end                      ; (never kept past this)
  LDA $0420,x
  BNE .trail                    ; gone already: only the trail is left
  LDA $0480,x
  BEQ .die                      ; out of hits
  LDA $0468,x
  CMP #37
  BCS .die                      ; count1 > life_count (30)
  CMP #$01
  BEQ .trail                    ; act 0: only the speed
  CMP #$02
  BNE +
  LDA #$AB                      ; 6.67 px/f
  STA $04
  LDA #$06
  STA $05
  STX $07
  JSR Quote_BubSpawn.along
  LDX $07
+
  JSR Quote_BubMove             ; (through walls; off the screen it goes)
  BCC .trail
.die:
  INC $0420,x
  LDA #$00
  STA $0528,x                   ; not drawn, no hits
.trail:
  JSR Quote_SpurNear
  LDA $0468,x
  CMP #28
  BCC .live                     ; the far end waits 26 frames, then follows the head
  JSR Quote_SpurFar
  ; the trail is over when the far end gets to the head
  LDA $0510,x
  CMP #$02
  BCS +
  LDA $00                       ; left / up: far <= near
  CMP $04B0,x
  LDA $01
  SBC $04C8,x
  BCS .end
  BCC .live
+
  LDA $04B0,x                   ; right / down: far >= near
  CMP $00
  LDA $04C8,x
  SBC $01
  BCS .end
.live:
  LDA $00
  STA $08
  LDA $01
  STA $09
  JSR Quote_SpurBoxes
  JMP Quote_SpurSprites
.end:
  LDY #$05                      ; its parts go, then the head
-
  JSR Quote_SpurPartY
  BCS +
  LDY $0F
  JSR $FCCF                     ; (delete slot Y)
  LDY $0E
+
  LDA #$00
  STA {QSPS},y
  DEY
  BPL -
  JMP Obj_Delete

; Y = part 0-5 of head X: C clear, A and $0F = its slot if it is still there.
; X and Y kept, $0E = Y.
Quote_SpurPartY:
  STY $0E
  LDA {QSPS},y
  BEQ .no
  TAY
  LDA $0300,y
  CMP #$02
  BNE .no
  LDA $0558,y
  CMP #{SP_TAIL}
  BCC .no
  CMP #{SP_HEAD}
  BCS .no
  TXA
  CMP $0420,y
  BNE .no
  STY $0F
  LDY $0E
  LDA $0F
  CLC
  RTS
.no:
  LDY $0E
  SEC
  RTS

; the far end moves on 6.67 px the head's way
Quote_SpurFar:
  LDA $0510,x
  CMP #$02
  BCS +
  LDA $0498,x
  SEC
  SBC #$AB
  STA $0498,x
  LDA $04B0,x
  SBC #$06
  STA $04B0,x
  LDA $04C8,x
  SBC #$00
  STA $04C8,x
  RTS
+
  LDA $0498,x
  CLC
  ADC #$AB
  STA $0498,x
  LDA $04B0,x
  ADC #$06
  STA $04B0,x
  LDA $04C8,x
  ADC #$00
  STA $04C8,x
  RTS

; $00/$01 = the head's along coordinate (x, or y)
Quote_SpurNear:
  LDA $0510,x
  AND #$01
  BNE +
  LDA $0330,x
  STA $00
  LDA $0348,x
  STA $01
  RTS
+
  LDA $0378,x
  STA $00
  LDA #$00
  STA $01
  RTS

; the hit boxes onto shootable things inside the trail: between the far end and the
; near one ($08/$09), 6 px either side of the head's line
Quote_SpurBoxes:
  LDA $04B0,x                   ; $0A/$0B = low end, $08/$09 = high end
  STA $0A
  LDA $04C8,x
  STA $0B
  LDA $08
  CMP $0A
  LDA $09
  SBC $0B
  BCS +
  LDA $08
  LDY $0A
  STA $0A
  STY $08
  LDA $09
  LDY $0B
  STA $0B
  STY $09
+
  LDA #$00
  STA $0C                       ; boxes used
  LDY #$17
.scan:
  LDA $0300,y
  BEQ .next
  CMP #$02
  BEQ .next                     ; (shots, crystals, effects)
  LDA $0528,y
  BPL .next
  AND #$04
  BNE .next
  JSR Quote_SpurInside
  BCC .next
  STY $0D
  LDY $0C
  JSR Quote_SpurPartY
  LDY $0D
  BCS .next                     ; (no box there)
  STX $0D
  TAX
  LDA $0330,y
  STA $0330,x
  LDA $0348,y
  STA $0348,x
  LDA $0378,y
  STA $0378,x
  LDA #$80
  STA $0528,x
  LDX $0D
  INC $0C
  LDA $0C
  CMP #$03
  BCS .rts
.next:
  DEY
  CPY #$07
  BNE .scan
  LDY $0C                       ; the rest hit nothing
-
  CPY #$03
  BCS .rts
  JSR Quote_SpurPartY
  BCS +
  STX $0D
  TAX
  LDA #$00
  STA $0528,x
  LDX $0D
+
  INY
  BNE -
.rts:
  RTS

; C set if object Y overlaps the trail of head X: along within $0A/$0B..$08/$09 plus its
; half size, across within 6 px plus its half size of the head's line. X, Y kept.
Quote_SpurInside:
  STX $0E
  LDA $0408,y
  AND #$3F
  TAX
  LDA $FB1C,x                   ; half width
  STA $04
  LDA $FADC,x                   ; half height
  STA $05
  LDX $0E
  LDA $0510,x
  AND #$01
  BNE .vert
  LDA $0378,y                   ; across: |y - the head's| - half height < 6
  SEC
  SBC $0378,x
  BCS +
  EOR #$FF
  ADC #$01
+
  SEC
  SBC $05
  BCC +
  CMP #$06
  BCS .no
+
  LDA $0330,y                   ; along: x + w >= low, x - w <= high (16-bit)
  CLC
  ADC $04
  STA $00
  LDA $0348,y
  ADC #$00
  STA $01
  LDA $00
  CMP $0A
  LDA $01
  SBC $0B
  BCC .no
  LDA $0330,y
  SEC
  SBC $04
  STA $00
  LDA $0348,y
  SBC #$00
  STA $01
  LDA $08
  CMP $00
  LDA $09
  SBC $01
  BCC .no
  SEC
  RTS
.no:
  CLC
  RTS
.vert:
  LDA $0330,y                   ; across: |x - the head's| - half width < 6
  SEC
  SBC $0330,x
  STA $00
  LDA $0348,y
  SBC $0348,x
  BEQ .xpos
  CMP #$FF
  BNE .no
  LDA $00
  EOR #$FF
  CLC
  ADC #$01
  BEQ .no                       ; (256 apart)
  BNE .xabs
.xpos:
  LDA $00
.xabs:
  SEC
  SBC $04
  BCC +
  CMP #$06
  BCS .no
+
  LDA $0378,y                   ; along: y + h >= low, y - h <= high
  CLC
  ADC $05
  BCS +
  CMP $0A
  BCC .no
+
  LDA $0378,y
  SEC
  SBC $05
  BCC +
  CMP $08
  BEQ +
  BCS .no
+
  SEC
  RTS

; the 3 trail sprites 8, 16, 24 px behind the head while the trail reaches there,
; the last one fading (frame 1)
Quote_SpurSprites:
  LDA $04E0,x                   ; anim: (level - 1) x 4 + vertical x 2 (Lv3: one look)
  SEC
  SBC #$01
  ASL
  ASL
  STA $0D
  CMP #$08
  BEQ +
  LDA $0510,x
  AND #$01
  ASL
  ORA $0D
  STA $0D
+
  LDY #$03
.spr:
  JSR Quote_SpurPartY
  BCC +
  JMP .next
+
  STY $0C
  TYA                           ; distance behind the head: (part - 2) x 8
  SEC
  SBC #$02
  ASL
  ASL
  ASL
  STA $02
  JSR Quote_SpurNear
  LDA $0510,x
  CMP #$02
  BCS +
  LDA $00                       ; going left / up: behind = +
  CLC
  ADC $02
  STA $00
  LDA $01
  ADC #$00
  STA $01
  LDA $04B0,x                   ; inside while far >= it
  CMP $00
  LDA $04C8,x
  SBC $01
  JMP .inside
+
  LDA $00                       ; going right / down: behind = -
  SEC
  SBC $02
  STA $00
  LDA $01
  SBC #$00
  STA $01
  LDA $00                       ; inside while it >= far
  CMP $04B0,x
  LDA $01
  SBC $04C8,x
.inside:
  LDY $0F
  LDA #$00
  BCC .show                     ; outside: hidden
  LDA $0510,x
  AND #$01
  BNE .v
  LDA $00
  STA $0330,y
  LDA $01
  STA $0348,y
  LDA $0378,x
  STA $0378,y
  JMP .anim
.v:
  LDA $00
  STA $0378,y
  LDA $0330,x
  STA $0330,y
  LDA $0348,x
  STA $0348,y
.anim:
  LDA $0D
  LDY $0C
  CPY #$05
  BNE +
  ORA #$01                      ; the last one: frame 1
+
  CLC
  ADC #{SP_TAIL}
  LDY $0F
  CMP $0558,y
  BEQ +
  STA $0558,y
  LDA #$00
  STA $0540,y
  STA $0570,y
+
  LDA #$80
  LDY $0510,x
  BEQ +
  LDA #$C0                      ; mirrored unless going left
+
  LDY $0F
.show:
  STA $0528,y
  LDY $0C
.next:
  INY
  CPY #$06
  BEQ +
  JMP .spr
+
  RTS
Quote_SpurEnd:
  warnpc $8800

; ===========================================================================
; Cave Story's HUD (CSE2 MycParam.cpp PutArmsEnergy / PutMyLife), Quote46_Table #10,
; from Quote_HUD (hud.asm) with X = the OAM index; leaves it in $97. Bars are 24 px
; (Cave Story 40), at most 6 sprites a row (user, 2026-10-29):
;   y 16/24  [icon]  nn      the weapon icon (tiles $9A-$9D of its page, hud.asm);
;            [icon] /nn      ammo / maximum, or -- / --
;   y 32     Lv n [EXP===]   (full at Lv3: the bar flashes, for Cave Story's MAX)
;   y 40     <3 nn [HP===]   life, its damage trail in the weapon's colour (8 px steps),
;                            the number following the trail as Cave Story's
; The icon, ammo, Lv and EXP slide in from 16 px right on a weapon change
; (gArmsEnergyX). MM4's weapons (Rush, Wire, Balloon): no icon, energy number + bar.
; ===========================================================================
define QHX   $6107              ; gArmsEnergyX
define QHA   $6108              ; the weapon it was drawn for
define QLBR  $6109              ; gMC.lifeBr (the trail)
define QLBC  $610A              ; gMC.lifeBr_count
define QHTK  $610B              ; Cave Story frame clock
Quote_HUD46:
  LDA $A0
  CMP {QHA}
  BEQ +
  STA {QHA}
  LDA #32                       ; ChangeArmsNext: from 16 px right
  STA {QHX}
+
  LDA #$00
  STA $0F                       ; bit 7: a Cave Story frame
  LDA {QHTK}
  CLC
  ADC #$05
  CMP #$06
  BCC +
  SBC #$06
  ROR $0F
+
  STA {QHTK}
  BIT $0F
  BPL +
  LDA {QHX}                     ; 2 px a Cave Story frame towards 16
  CMP #16
  BEQ +
  BCC .right
  SBC #$02
  BCS .setx
.right:
  ADC #$02
.setx:
  AND #$FE                      ; (even: battery RAM can start odd)
  STA {QHX}
+
  LDA $A0
  JSR Quote_IsCS
  BCS .cs
  JMP .mm4
.cs:
  ; --- the icon ---
  LDA #$00
  STA $0A
  LDA #16
  STA $0C
  LDA {QHX}
  STA $0B
  LDA #$9A
  JSR Quote_Spr
  LDA #$9B
  JSR Quote_Spr
  LDA #24
  STA $0C
  LDA {QHX}
  STA $0B
  LDA #$9C
  JSR Quote_Spr
  LDA #$9D
  JSR Quote_Spr
  ; --- ammo: n over / max (Cave Story's PutNumber4 at x + 32, right-aligned) ---
  LDA #$01
  STA $0A
  LDA {QHX}                     ; the slash, row 24
  CLC
  ADC #32
  STA $0B
  LDA #{HUD_SLASH}
  JSR Quote_Spr
  LDA $A0
  CMP #$06
  BNE +
  LDA {QAMMO}                   ; Missile Launcher: n / 10
  LDY {RMAX}
  BNE .missilemax
  LDY #10
.missilemax:
  JSR Quote_HUDAmmo2
  JMP .lv
+
  CMP #$07
  BNE .none
  LDA #16                       ; Bubbler: nnn / 100
  STA $0C
  LDA {QHX}
  CLC
  ADC #40
  STA $0B
  LDA {QBAMMO}
  JSR Quote_HUDNum3
  LDA #24
  STA $0C
  LDA {QHX}
  CLC
  ADC #40
  STA $0B
  LDA #100
  JSR Quote_HUDNum3
  JMP .lv
.none:
  LDA #16                       ; -- / --
  JSR Quote_HUDDashes
  LDA #24
  JSR Quote_HUDDashes
.lv:
  ; --- Lv n and the EXP bar ---
  LDA #32
  STA $0C
  LDA {QHX}
  CLC
  ADC #$08
  STA $0B
  LDA #{HUD_LV}
  JSR Quote_Spr
  LDY {QLV}
  LDA Quote_Digits+1,y
  JSR Quote_Spr
  LDA {QEXPU}
  STA $0D
  LDA #$01
  STA $0A
  LDY {QPT}                     ; collecting EXP: the bar flashes (exp_wait)
  BNE .flash
  LDA {QLV}
  CMP #$02
  BNE .bar
  LDA $0D
  CMP #12
  BNE .bar                      ; full at Lv3: flashing (Cave Story's MAX)
.flash:
  LDA {QFR}
  AND #$04
  LSR
  LSR
  EOR #$01                      ; palettes 1 / 0 in turn
  STA $0A
.bar:
  JSR Quote_Bar3
  JMP .life
.mm4:
  ; MM4's weapons: energy number at the ammo's place, its bar at the EXP's
  LDA #$00
  STA $0A
  LDA #16
  STA $0C
  LDA {QHX}
  CLC
  ADC #48
  STA $0B
  LDY $A0
  LDA $00B0,y
  AND #$1F
  PHA
  JSR Quote_Num2
  LDA #32
  STA $0C
  LDA {QHX}
  CLC
  ADC #24
  STA $0B
  PLA
  TAY
  LDA Quote_Scale28,y
  STA $0D
  JSR Quote_Bar3
.life:
  ; --- life: the trail (PutMyLife), heart, number, bar ---
  LDA $B0
  AND #$1F
  STA $0E                       ; life
  LDY {QLBR}
  CPY #29
  BCS .up                       ; (battery RAM at power-on)
  CMP {QLBR}
  BCC +
.up:
  STA {QLBR}                    ; lifeBr < life: up with it
  LDA #$00
  STA {QLBC}
  BEQ .draw
+
  BIT $0F
  BPL .draw
  INC {QLBC}                    ; ++lifeBr_count > 30: one less a Cave Story frame
  LDA {QLBC}
  CMP #31
  BCC .draw
  DEC {QLBC}
  DEC {QLBR}
.draw:
  LDA #40
  STA $0C
  LDA #16
  STA $0B
  LDA #$00
  STA $0A
  LDA #{HUD_HEART}
  JSR Quote_Spr
  LDA #$01
  STA $0A
  LDA {QLBR}
  JSR Quote_Num2                ; (x 24-39)
  LDY $0E
  LDA Quote_Scale28,y
  STA $0D                       ; life, 2 px units
  LDY {QLBR}
  LDA Quote_Scale28,y
  STA $09                       ; the trail
  LDA #$03
  STA $08
.seg:
  LDA #$01
  STA $0A
  LDA $0D
  BNE +
  LDA $09                       ; no life left in this tile: the trail's, if it reaches
  BEQ +
  LDA #$00
  STA $0A                       ; (the full tile in the weapon's colours)
  LDY #$04
  BNE .tile
+
  LDA $0D
  CMP #$04
  BCC +
  LDA #$04
+
  TAY
.tile:
  LDA $0D                       ; both on by a tile
  SEC
  SBC #$04
  BCS +
  LDA #$00
+
  STA $0D
  LDA $09
  SEC
  SBC #$04
  BCS +
  LDA #$00
+
  STA $09
  LDA Quote_BarTiles,y
  JSR Quote_Spr
  DEC $08
  BNE .seg
  STX $97
  RTS

; A at row 16, Y at row 24, right-aligned at x + 48 / 56
Quote_HUDAmmo2:
  STY $0E
  PHA
  LDA #16
  STA $0C
  LDA {QHX}
  CLC
  ADC #48
  STA $0B
  PLA
  JSR Quote_Num2
  LDA #24
  STA $0C
  LDA {QHX}
  CLC
  ADC #48
  STA $0B
  LDA $0E
  JMP Quote_Num2

; "--" at row A, x + 48 / 56
Quote_HUDDashes:
  STA $0C
  LDA {QHX}
  CLC
  ADC #48
  STA $0B
  LDA #{HUD_DASH}
  JSR Quote_Spr
  LDA #{HUD_DASH}
  JMP Quote_Spr

; A = 0-255 in 3 cells from $0B (blank hundreds when 0)
Quote_HUDNum3:
  LDY #$00
.h:
  CMP #100
  BCC .hdone
  SBC #100
  INY
  BNE .h
.hdone:
  PHA
  TYA
  BEQ .two
  LDA Quote_Digits,y
  JSR Quote_Spr
  PLA
  LDY #$00                      ; two digits, leading zero kept
.t:
  CMP #10
  BCC .tdone
  SBC #10
  INY
  BNE .t
.tdone:
  PHA
  LDA Quote_Digits,y
  JSR Quote_Spr
  PLA
  TAY
  LDA Quote_Digits,y
  JMP Quote_Spr
.two:
  LDA $0B
  CLC
  ADC #$08
  STA $0B
  PLA
  JMP Quote_Num2
Quote_HUD46End:
  warnpc $8800
