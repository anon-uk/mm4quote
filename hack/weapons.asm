; Phase 8: the Cave Story arsenal in MM4's 8 boss-weapon slots (PLAN.md, 'Revised scope')
;
; $A0:  0 Polar Star, 1 Snake, 2 Fireball, 3 Missile Launcher, 4 Bubbler,
;       5 Blade, 6 Super Missile, 7 Nemesis, 8 Spur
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

; A = bank $20 + table: the boss weapons use the buster's; Rush, Wire and Balloon keep theirs
Quote_DamageBank:
  LDA $11
  CMP #$09
  BCS +
  LDA #$00
+
  ORA #$20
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

; $12 = $12 x Cave Story damage[$A0][level], at most 255. X preserved.
Quote_Damage:
  LDA $A0
  CMP #$09
  BCS .rts                      ; not a Cave Story weapon
  ASL
  ADC $A0
  ADC {QLV}
  TAY
  LDA Quote_CSDamage,y
  TAY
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
  RTS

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

; CSE2 Bullet.cpp gBulTbl, damage at Lv1/2/3. The missiles' bullets do 0 there and
; their explosions 1 (Missile) / 2 (Super Missile) per hit; those values stand in
; until the missiles exist.
Quote_CSDamage:
  db 1, 2, 4                    ; Polar Star
  db 4, 6, 8                    ; Snake
  db 2, 3, 3                    ; Fireball
  db 1, 1, 1                    ; Missile Launcher (explosion)
  db 1, 2, 2                    ; Bubbler
  db 15, 6, 1                   ; Blade
  db 2, 2, 2                    ; Super Missile Launcher (explosion)
  db 4, 4, 1                    ; Nemesis
  db 4, 8, 12                   ; Spur
Quote_WeaponsEnd:
  warnpc $C000
