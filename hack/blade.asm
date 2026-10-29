; ===========================================================================
; Blade ($A0 = 10), from CSE2 Shoot.cpp ShootBullet_Sword, Bullet.cpp ActBullet_Sword1-3
; and ActBullet_Edge, 50 -> 60 fps (docs/WEAPONS_RESEARCH.md):
; * One blade at a time; a B press throws it from behind Quote (up: from his feet, down:
;   from his head) at 3.33 px/f (0x800); it passes through walls and breaks blocks.
; * Lv1: 15 damage, one hit, 36 frames (30). Lv2: 6 damage, 3 hits, 22 frames (18).
; * Lv3, the King's blade: 1 damage a Cave Story frame, flying 36 frames, dropping a slash
;   every 4 Cave Story frames (alternately to the left and right); on its first hit it
;   stops, does no more damage, and for 50 Cave Story frames throws slashes at random
;   spots within 64 px (1 in 3 frames). It flickers every other Cave Story frame.
; * Slash (ActBullet_Edge): starts 12 px up and 16 px back, moves 1.67 px/f forward and
;   down (2 px), 5 frames of 3 Cave Story frames; 2 damage on its 2nd frame, else 1, a
;   hit each Cave Story frame.
; Not copied: Lv2 and Lv3 facing right are the left frames mirrored (Cave Story has its
; own; Lv1 and the slashes are exact mirrors anyway); the King's blade has 1 of its 2
; frames and the same one up/down; slashes 2 of their 5 frames; 3 single-pixel tiles per
; page (tile budget). Slashes only fit the free shot slots (3).
; ===========================================================================
define BL_LV1   $A3             ; anims (quote2chr.py)
define BL_LV2   $A4
define BL_LV3   $A5             ; the King's blade
define BL_EDGE  $A6             ; slash frames a / b
define BL_EDGEB $A7
define BL_END   $A8

; --- bank $46 ---------------------------------------------------------------------
bank $46
org Quote_BubblerEnd

; X = 0 (player), every frame the Blade is equipped
Quote_BladeFire:
  LDY #$04                      ; CountArmsBullet(9) > 0: nothing (slashes don't count)
-
  LDA $0300,y
  BEQ +
  LDA $0558,y
  CMP #{BL_LV1}
  BCC +
  CMP #{BL_EDGE}
  BCC .rts
+
  DEY
  BNE -
  JSR Quote_Trigger
  BCC .rts
  JSR Quote_SyncWeapon
  JSR Quote_FreeShot
  BCS .rts
  STY $07
  JSR Quote_Aim
  ; direction: forward = the way Quote faces, up 1, down 3
  LDX $02
  LDA Quote_MisAimDir,x
  BPL +
  LDA #$00
  LDX $31
  CPX #$01
  BNE +
  LDA #$02
+
  STA $03
  LDX #$00
  LDA #{BL_LV1}
  CLC
  ADC {QLV}
  JSR $F452                     ; at the player
  JSR Quote_BladeInit
  ; Shoot.cpp's offsets: forward from behind (+6 facing left, -6 facing right, -3);
  ; up (+/-1, +4); down (+/-1, -6) (+1 facing right)
  LDX $02
  LDA Quote_BladeDX,x
  LDX $31
  CPX #$01
  BEQ +
  EOR #$FF
  CLC
  ADC #$01
+
  JSR Quote_AddX
  LDX $02
  LDA Quote_BladeDY,x
  CLC
  ADC #$04
  CLC
  ADC $0378,y
  STA $0378,y
  LDX {QLV}
  LDA Quote_BladeHits,x
  STA $0450,y
  LDA Quote_BladeShape,x
  STA $0408,y
  CPX #$02
  BNE +
  JSR Quote_BladeGo             ; Lv3 moves on its first frame already (act 0 falls through)
+
  LDX #$00
  LDA #$21                      ; (Cave Story: sound 34)
  JMP Sound_Play
.rts:
  RTS
Quote_BladeDX:
  db -6, 1, 1                   ; facing right: forward (from behind), up, down
Quote_BladeDY:
  db -3, 4, -6
Quote_BladeHits:
  db 0, 3, 100                  ; gBulTbl life: 1, 3, 100 hits
Quote_BladeShape:
  db $05, $05, $02              ; hit shapes ($3FFACE): 10x10 (gBulTbl 8, 10), 6x6 (6)

; Y = a free shot slot (1-4), C clear; C set if none
Quote_FreeShot:
  LDY #$04
-
  LDA $0300,y
  BEQ +
  DEY
  BNE -
  SEC
  RTS
+
  CLC
  RTS

; slot Y, just spawned: type 2, cleared, direction $03 (mirrored unless it goes left)
Quote_BladeInit:
  LDA #$02
  STA $0300,y
  LDA #$00
  STA $05A0,y
  STA $0318,y
  STA $0360,y
  STA $03A8,y
  STA $03C0,y
  STA $03D8,y
  STA $03F0,y
  STA $0468,y
  STA $0480,y
  STA $04C8,y
  STA $04E0,y
  LDA #$01
  STA $0498,y                   ; Cave Story frame clock (ticks at once)
  LDA $03
  STA $0510,y
  LDA #$90                      ; shown, on the map (bit 4: drawn relative to the camera)
  LDX $03
  BEQ +
  LDA #$D0                      ; mirrored: Cave Story's right-hand frames
+
  STA $0528,y
  RTS

; slot Y: 3.33 px/f (0x800) the way it goes
Quote_BladeGo:
  LDA #$55
  STA $04
  LDA #$03
  STA $05
  STY $07
  JMP Quote_BubSpawn.along

; ---------------------------------------------------------------------------
; Type 2 AI (X = slot), via Quote_ShotAI: blades and slashes
; ---------------------------------------------------------------------------
Quote_BladeAI:
  LDA $0558,x
  CMP #{BL_LV3}
  BNE +
  JMP Quote_KingAI
+
  BCC +
  JMP Quote_EdgeAI
+
  ; Lv1 / Lv2 (ActBullet_Sword1/2): ++count1 > life: gone; the first frame only sets the speed
  INC $0468,x
  LDY #36                       ; Lv1: 30 Cave Story frames
  CMP #{BL_LV1}
  BEQ +
  LDY #22                       ; Lv2: 18
+
  TYA
  CMP $0468,x
  BCS +
  JMP Obj_Delete
+
  LDA $0468,x
  CMP #$01
  BNE .move
  TXA
  TAY
  JMP Quote_BladeGo
.move:
  JSR Quote_BubMove
  BCC +
  JMP Obj_Delete
+
  LDA $0468,x                   ; the swing sound every 5 / 7 Cave Story frames (6 / 8 here)
  AND #$07
  LDY $0558,x
  CPY #{BL_LV1}
  BNE +
  LDA $0468,x
  JSR Quote_Mod6
+
  CMP #$01
  BNE .rts
  LDA #$21                      ; (Cave Story: sound 34 / 106)
  JSR Sound_Play
.rts:
  RTS

; A mod 6
Quote_Mod6:
-
  CMP #$06
  BCC +
  SBC #$06
  BCS -
+
  RTS

; Lv3: the King's blade (ActBullet_Sword3); its counters run in Cave Story frames
Quote_KingAI:
  JSR Quote_CSTick
  ROR $00                       ; bit 7: a Cave Story frame
  LDA $04E0,x
  BNE .stopped
  ; flying: its first hit (life below 100) stops it
  LDA $0450,x
  CMP #100
  BCS .fly
  LDA #$01
  STA $04E0,x
  LDA #$00
  STA $0480,x                   ; act_wait
  STA $03A8,x
  STA $03C0,x
  STA $03D8,x
  STA $03F0,x
  BEQ .stopped
.fly:
  JSR Quote_BubMove
  BCC +
  JMP Obj_Delete
+
  BIT $00
  BPL .look
  INC $0480,x                   ; ++act_wait % 4 == 1: a slash, left / right in turn
  LDA $0480,x
  AND #$03
  CMP #$01
  BNE .count
  LDA #$21                      ; (Cave Story: sound 106)
  JSR Sound_Play
  INC $0468,x
  LDA $0468,x
  AND #$01
  EOR #$01
  ASL                           ; odd: left (0), even: right (2)
  STA $03
  LDA #$00
  STA $0A
  STA $0B
  JSR Quote_EdgeSpawn
.count:
  INC $0468,x                   ; ++count1 > 30: gone
  LDA #30
  CMP $0468,x
  BCS .look
  JMP Obj_Delete
.stopped:
  BIT $00
  BPL .look
  INC $0480,x
  JSR Quote_Random              ; Random(-1, 1) == 0: a slash within 64 px, left or right
  STA $00
  LDA #$03
  STA $01
  JSR Quote_Mul8
  CMP #$01
  BNE .wait
  JSR Quote_Random
  AND #$02
  STA $03
  LDA #129
  JSR Quote_RandomRange
  STA $0A
  LDA #129
  JSR Quote_RandomRange
  STA $0B
  JSR Quote_EdgeSpawn
.wait:
  LDA #50
  CMP $0480,x
  BCS .look
  JMP Obj_Delete
.look:
  ; act_wait odd: not drawn (it can't be hit then either)
  LDA $0528,x
  AND #$7F
  STA $00
  LDA $0480,x
  AND #$01
  BNE +
  LDA #$90
  ORA $00
  STA $00
+
  LDA $00
  STA $0528,x
  RTS

; a slash from slot X's position + ($0A, $0B) px, direction $03 (0 left, 2 right)
Quote_EdgeSpawn:
  STX $06
  JSR Quote_FreeShot
  BCS .none
  LDA #{BL_EDGE}
  JSR $F452                     ; at the blade
  JSR Quote_BladeInit
  LDA #$00
  STA $0450,y
  LDA #100
  STA $0450,y                   ; hits (gBulTbl 23)
  LDA #$05
  STA $0408,y                   ; 10x10 (gBulTbl 8)
  ; ActBullet_Edge act 0: 12 px up, 16 px back
  LDA #-16
  LDX $03
  BEQ +
  LDA #16
+
  EOR #$FF                      ; back: + for a left slash, - for a right one
  CLC
  ADC #$01
  CLC
  ADC $0A
  JSR Quote_AddX
  LDA $0378,y
  SEC
  SBC #12
  CLC
  ADC $0B
  STA $0378,y
  ; 1.67 px/f the way it goes and down (2 px at 50 fps)
  LDA #$AB
  STA $03D8,y
  LDA #$01
  STA $03F0,y
  LDA #$AB
  STA $03A8,y
  LDA #$01
  STA $03C0,y
  LDA $03
  BNE .none2
  LDA #$55
  STA $03A8,y
  LDA #$FE
  STA $03C0,y
.none2:
.none:
  LDX $06
  RTS

; the slash (ActBullet_Edge): a frame every 3 Cave Story frames, gone after the 5th
Quote_EdgeAI:
  JSR Quote_CSTick
  LDA #$00
  ROR
  STA $04B0,x                   ; bit 7: a Cave Story frame (it can hurt: Quote_Damage46)
  JSR Quote_BubMove
  BCC +
  JMP Obj_Delete
+
  LDA $04B0,x
  BPL .rts
  INC $0480,x                   ; ++ani_wait > 2: next frame
  LDA $0480,x
  CMP #$03
  BCC .rts
  LDA #$00
  STA $0480,x
  INC $04C8,x                   ; ani_no
  LDA $04C8,x
  CMP #$05
  BCC +
  JMP Obj_Delete
+
  LDY #{BL_EDGE}
  CMP #$02
  BCC +
  LDY #{BL_EDGEB}
+
  TYA
  CMP $0558,x
  BEQ .rts
  JMP Obj_SetAnim
.rts:
  RTS

; Quote_Damage46 for the Blade's Lv3 parts (Y = the shot): A = 0-2, Cave Story's damage
; this frame. The King's blade only before its first hit; a slash 2 on its 2nd frame, else
; 1, only on Cave Story frames ({QGATE} = 1 when that is all that stops it).
Quote_BladeDamage:
  LDA #$00
  STA {QGATE}
  LDA $0558,y
  CMP #{BL_LV3}
  BNE .edge
  LDA $04E0,y
  BNE .zero                     ; stopped: Cave Story's damage -1
  LDA #$01
  RTS
.edge:
  LDA $04B0,y
  BMI +
  INC {QGATE}
.zero:
  LDA #$00
  RTS
+
  LDA $04C8,y
  CMP #$01
  BEQ +
  LDA #$01
  RTS
+
  LDA #$02
  RTS
Quote_BladeEnd:
  warnpc $A000
