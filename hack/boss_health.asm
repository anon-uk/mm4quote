; All boss encounters use the largest five-bit HP value, 31 (user, 2026-10-30).
; Keep native intro timing, fight state, damage, invulnerability and defeat logic.
; The common entrance sets real object HP; each native intro fills $BF to 31.
bank $3F
org $FDC5
  LDA #$05                      ; far-dispatch entry 5: Quote_BossBegin (core.asm)
  JSR Quote_FarCall
  NOP
  NOP
  RTS                           ; preserve existing branches to $FDCC

; Native full-bar comparisons (not unrelated animation IDs equal to $1C).
bank $35
org $A0C4
  db {QBOSS_MAX}
org $A50B
  db {QBOSS_MAX}
org $A86B
  db {QBOSS_MAX}
org $AAE8
  db {QBOSS_MAX}
org $ACF3
  db {QBOSS_MAX}
org $B517
  db {QBOSS_MAX}
; Native refight/phase respawns explicitly reset real HP after the entrance.
org $A893
  db {QBOSS_MAX}
org $AC42
  db {QBOSS_MAX}
org $B2D8
  db {QBOSS_MAX}

bank $38
org $B86F
  db {QBOSS_MAX}
bank $3D
org $B207
  db {QBOSS_MAX}
org $B6F1
  db {QBOSS_MAX}
org $BAEE
  db {QBOSS_MAX}

; Wily's first phase formerly displayed its 14 HP plus the second phase's 14.
; Each phase now has its own 31-HP pool and displays that pool directly.
bank $3A
org $8373
  ; (Claude, 2026-12-19) A kill switches the type ($839D, e.g. to the $77 boss
  ; explosion) but keeps the animation frame index, and the object is drawn once
  ; with the new type's sprite bank before its own code resets the animation. A
  ; frame index past that bank's anim reads frame id 0 and $3E:DD43 deletes the
  ; object, so a boss killed late in a long animation (Trevor's 21-entry throw)
  ; vanished without the victory. Restart the animation when HP reaches 0.
  LDA $0450,x
  BNE +
  LDA #8                       ; Core_BossDefeat handles the midpoint separately
  JSR Quote_FarCall
+
  fill $0005,$EA
  warnpc $8383
