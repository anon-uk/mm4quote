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

; ---- Cossack 3, the Cockroach Twins (user, 2026-12-26: "the cockroach fight ... doesn't work"). What each of them turns into when it is
; beaten ($49: explosion, then the second one; $4A: explosion, then the end of the stage) had its type number taken by enemies of ours
; (shadow_enemies.asm, mario_enemies.asm): the first one vanished and the room never ended. They are $AB and $AF now, two objects of
; MM4's Wily 2, which this game doesn't have. tools/test_types.py looks for more of the kind.
define TWIN1_END $AB
define TWIN2_END $AF
bank $3A
org $84E3+$9E
  db {TWIN1_END}
org $84E3+$A2
  db {TWIN2_END}
org $8413+{TWIN1_END}
  db 0
org $84E3+{TWIN1_END}
  db 0
org $85B3+{TWIN1_END}
  db $35
org $8683+{TWIN1_END}
  db $9E
org $8753+{TWIN1_END}
  db $B2
org $8413+{TWIN2_END}
  db 0
org $84E3+{TWIN2_END}
  db 0
org $85B3+{TWIN2_END}
  db $35
org $8683+{TWIN2_END}
  db $EB
org $8753+{TWIN2_END}
  db $B2
bank $3F
org $DFFA+{TWIN1_END}
  db $0F                        ; sprite bank
org $DFFA+{TWIN2_END}
  db $0F
