; =============================================================================
; Vampire Killer (Stage 6 Boss Weapon, Slot 7 / $B7) — Bank $4A + Bank $78 hook
; =============================================================================
; Tap B:   Quick Leather Whip crack 22px in front of Mega Man (14 frames, 1 ammo)
; Hold B:  Charge with Mega Buster sound/flash (Wpn_ChargeFx); release at full
;          charge for extended Morning Star Chain Whip (2 segments: 22px + 42px
;          reach, 20 frames, 2 ammo, piercing hit).
; Uses player-shot object type $07 (Dive Missile's unused slot) in slots 1-2.

define VK_TYPE $07

; --- Player_FireWeapon table (bank $3C: $91EB + 7 = $91F2, $91F9 + 7 = $9200) ---
bank $3C
org $91F2
  db Wpn_FireTramp
org $9200
  db Wpn_FireTramp>>8

; --- Weapon_HitTest ($FAC2 + 3 = $FAC5) & Weapon_SpendAmmo ($FD92 + 3 = $FD95) ---
bank $3F
org $FAC5
  db $03                        ; slots 1-3 participate in hit test
org $FD95
  db $01                        ; 1 ammo per whip crack (charged spends 1 extra = 2)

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
  ; Track Mega Man's position + signed horizontal offset ($0480,x = dist px)
  LDA $0378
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
  LDA #0
  STA $0300,x
  STA $05A0,x                   ; tick hi 0, as Obj_Delete leaves a slot
  RTS

VK_CodeEnd:
  warnpc $A100
