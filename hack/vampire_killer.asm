; =============================================================================
; Vampire Killer (Stage 6 Boss Weapon, Slot 7 / $B7) — Bank $4A + Bank $78 hook
; =============================================================================
; Tap B:   chain whip.
; Hold B:  Charge with Mega Buster sound/flash (Wpn_ChargeFx); release at full
;          charge for the longer morning star. Both cost one energy per four cracks.
; Type $07 (Dive Missile's) objects at the whip's middle: slot 2 draws the whip (not
; hit-tested: $FAC5 = 1); on the extended frame it puts a hidden hitter in slot 1 for 9
; frames, so only that frame hurts and a hit never cuts the drawn whip short ($0528 bit 7
; can't gate hits: the draw routine $3E:DC5D sets it for every on-screen object).
; Art: tools/weapon_gfx.py (sprite bank $4A).

define VK_TYPE $07
define VK_LEVEL 3               ; the arm of Mega Man's sheet is that much under the middle MM4's shots start from

; --- Player_FireWeapon table (bank $3C: $91EB + 7 = $91F2, $91F9 + 7 = $9200) ---
bank $3C
org $91F2
  db Wpn_FireTramp
org $9200
  db Wpn_FireTramp>>8

; --- Weapon_HitTest ($FAC2 + 3 = $FAC5) & Weapon_SpendAmmo ($FD92 + 3 = $FD95) ---
bank $3F
org $FAC5
  db $01                        ; only slot 1 (the hidden hitter) is hit-tested; slot 2 draws
org $FD95
  db $01                        ; VK_Fire spends one unit every four successful cracks

; --- Runtime object tables (bank $3A: type $07 -> bank $4A VK_WhipInit) ---
bank $3A
org $85B3+{VK_TYPE}
  db $4A
org $8683+{VK_TYPE}
  db VK_WhipInit
org $8753+{VK_TYPE}
  db VK_WhipInit>>8

; =============================================================================
; Bank $4A: Vampire Killer Whip Segment Runtime AI (tracks Mega Man's hand!)
; =============================================================================
bank $4A
org $A000

VK_WhipInit:
  LDA #VK_WhipTick
  STA $0588,x
  LDA #VK_WhipTick>>8
  STA $05A0,x
  RTS

VK_WhipTick:
  ; Count down lifetime ($0468,x); despawn when 0
  DEC $0468,x
  BEQ .done
  CPX #$02                      ; the drawn whip (slot 2): on CV3's extended frame, the
  BNE .track                    ; hitter (slot 1, hidden: $0528 bit 2) for its 9 frames
  LDA $0468,x
  CMP #{VK_HIT}
  BNE .track
  LDY #$01
  LDA $0558,x
  JSR code_3FF452               ; slot 2's position/facing
  LDA $0528,y
  ORA #$04
  STA $0528,y
  LDA $0480,x
  STA $0480,y
  LDA $0408,x
  STA $0408,y
  LDA #{VK_HIT}-1                ; (+ its spawn frame: VK_HIT frames)
  STA $0468,y
  LDA #$00                      ; -> VK_WhipInit
  STA $05A0,y
  LDA #{VK_TYPE}
  STA $0300,y
.track:
  ; Track Mega Man's position + signed horizontal offset ($0480,x = dist px)
  LDA #0                        ; at the height of his arm, as the buster's shots (Shot_LevelY, hack/shot_level.asm; user, 2026-12-26):
  CMP $30                       ; carry = on the ground, where it is a pixel lower than in the air
  LDA $0378
  ADC #{VK_LEVEL}-1
  STA $0378,x
  LDA $0528                     ; Mega Man's facing (bit 6); $0390 is the Y screen
  AND #$40
  STA $00
  LDA $0528,x
  AND #$BF
  ORA $00
  STA $0528,x
  LDA $0348
  STA $0348,x
  LDA $00
  BNE .right
  ; Facing left: x = player_x - offset
  LDA $0330
  SEC
  SBC $0480,x
  STA $0330,x
  BCS .ok
  DEC $0348,x
.ok:
  RTS
.right:
  ; Facing right: x = player_x + offset
  LDA $0330
  CLC
  ADC $0480,x
  STA $0330,x
  BCC .ok
  INC $0348,x
  RTS
.done:
  JMP $DC00                     ; Obj_Delete

VK_CodeEnd:
  warnpc $A091                  ; from $A090 on: Ballos' sprites (hack/gen/doctor_stages.asm)
