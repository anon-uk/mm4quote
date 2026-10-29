; Phase 3: Quote's movement (docs/PHASE3.md)
;
; Quote keeps MM4's coordinate convention (feet on the floor at y+12) so floor,
; ladder and screen-transition code is unchanged. His box is 10x16: x-5..x+4,
; y-4..y+11. Speeds are Cave Story's, converted from 50 to 60 fps (PLAN.md).
;
; New RAM (never referenced by MM4, see docs/PHASE1.md):
define QX_LO $05D0             ; Quote's signed X speed, 8.8 fixed point,
define QX_HI $05D1             ; positive = right

; ---------------------------------------------------------------------------
; Fixed bank: player-only hooks (71 unused bytes before the vectors)
; ---------------------------------------------------------------------------
bank $3F
org $FFB3

; Terrain_ProbeHorizontal looks up its probe set here. The player (X=0) using
; sets 0/1 gets Quote's narrower, shorter wall probes; everyone else is unchanged.
Quote_HProbePtr:
  CPX #$00
  BNE .orig
  CPY #$02
  BCS .orig
  LDA Quote_HSetLo,y
  STA $5A
  LDA #Quote_HSet0>>8
  STA $5B
  RTS
.orig:
  LDA $D808,y
  STA $5A
  LDA $D848,y
  STA $5B
  RTS

Quote_HSetLo:
  db Quote_HSet0, Quote_HSet1
; count-1, dx, then dy steps: walls checked at y-3, y+4, y+11
Quote_HSet0:
  db $02, $05, $FD, $07, $07    ; right side, x+5
Quote_HSet1:
  db $02, $FB, $FD, $07, $07    ; left side, x-5

; Player_OverlapObj: shrink MM4's player-vs-object box to Quote's.
; Out: $00 = height limit, $01 = width limit, $02 = player centre Y.
Quote_OverlapBox:
  LDA $00
  SEC
  SBC #$04                      ; half-height 12 -> 8
  STA $00
  LDA $F9F4,y
  SEC
  SBC #$03                      ; half-width 8 -> 5
  STA $01
  LDA $0378
  CLC
  ADC #$04                      ; box centre is 4px below the sprite origin
  STA $02
  RTS
Quote_FixedEnd:
  warnpc $FFFA

; --- patches into MM4's fixed-bank routines ---
bank $3E
org $D42E                       ; Terrain_ProbeHorizontal: pointer lookup
  JSR Quote_HProbePtr
  JMP $D438

bank $3F
org $F97C                       ; Player_OverlapObj: the old slide special case
  JSR Quote_OverlapBox
  JMP $F98A
org $F99F                       ; width test against Quote's width
  CMP $01
  NOP
org $F9A4                       ; height test from Quote's box centre
  LDA $02
  NOP

; vertical probe sets $3B (feet) and $3C (head) were unused (they pointed at
; $D808); point them at Quote's sets in bank $3C
bank $3E
org $D6D9
  db Quote_VSet0, Quote_VSet1
org $D719
  db Quote_VSet0>>8, Quote_VSet1>>8

; ---------------------------------------------------------------------------
; Bank $3C: player engine
; ---------------------------------------------------------------------------
bank $3C

; --- remove the charge shot: skip the charge counter and flash ---
org $804A
  JMP $80CF
; freed: $804D-$80CE
org $804D

; Every frame on the ground (state 0) or in the air (state 1): Cave Story's
; acceleration, friction and top speed, then MM4's own collision move.
Quote_MoveX:
  LDA $30
  CMP #$02
  BCC .active
  LDA #$00                      ; ladders, hurt, cutscenes: no momentum
  STA {QX_LO}
  STA {QX_HI}
  RTS
.active:
  LDY #$00                      ; Y = 0 ground, 1 air, +2 in water
  LDA $30
  BEQ +
  INY
+
  LDA $44
  CMP #$60
  BNE +
  INY
  INY
+
  LDA $16
  AND #$03
  BEQ .nodir
  CMP #$03                      ; left+right together: treat as neither
  BEQ .nodir
  STA $31                       ; facing follows the d-pad at once
  CMP #$01
  BNE .left
  LDA {QX_LO}                     ; right: speed up while below the cap
  CMP Quote_MaxLo,y
  LDA {QX_HI}
  SBC Quote_MaxHi,y
  BVC +
  EOR #$80
+
  BPL .move
  LDA {QX_LO}
  CLC
  ADC Quote_Accel,y
  STA {QX_LO}
  LDA {QX_HI}
  ADC #$00
  STA {QX_HI}
  JMP .move
.left:
  LDA {QX_LO}                     ; left: speed + cap > 0 means still below it
  CLC
  ADC Quote_MaxLo,y
  LDA {QX_HI}
  ADC Quote_MaxHi,y
  BMI .move
  LDA {QX_LO}
  SEC
  SBC Quote_Accel,y
  STA {QX_LO}
  LDA {QX_HI}
  SBC #$00
  STA {QX_HI}
  JMP .move
.nodir:
  JMP Quote_Friction
.move:
  JMP Quote_ApplyX
Quote_ChargeEnd:
  warnpc $80CF

; freed: $8156-$81D5 (Player_StartSlide)
org $8147
  BNE $814F                     ; Down+A: quick weapon switch (was the slide, weapons.asm)
org $8149
  JSR Quote_Jump                ; Cave Story jump impulse
  JMP Player_State01_Air
  JMP Quote_SwitchTramp         ; $814F
org $8156
Quote_Friction:
  LDA $30                       ; no friction in the air
  BNE .apply
  LDA {QX_HI}
  BMI .neg
  LDA {QX_LO}
  SEC
  SBC Quote_Fric,y
  STA {QX_LO}
  LDA {QX_HI}
  SBC #$00
  STA {QX_HI}
  BPL .apply
  BMI .zero
.neg:
  LDA {QX_LO}
  CLC
  ADC Quote_Fric,y
  STA {QX_LO}
  LDA {QX_HI}
  ADC #$00
  STA {QX_HI}
  BMI .apply
.zero:
  LDA #$00
  STA {QX_LO}
  STA {QX_HI}
.apply:
  JMP Quote_ApplyX

Quote_Jump:
  LDY #$00
  LDA $44
  CMP #$60
  BNE +
  INY
+
  LDA Quote_JumpLo,y
  STA $03D8
  LDA Quote_JumpHi,y
  STA $03F0
  RTS

; ground state's common tail: move, then MM4's weapon code as before
Quote_GroundTail:
  JSR Quote_MoveX
  JMP Player_FireWeapon
; tables: index 0 land-ground, 1 land-air, 2 water-ground, 3 water-air
Quote_Accel:
  db $1E, $0B, $0F, $05
Quote_Fric:
  db $12, $12, $09, $09
Quote_MaxLo:
  db $52, $52, $A9, $A9
Quote_MaxHi:
  db $01, $01, $00, $00
; gravity: land normal, land held, water normal, water held. MM4 only applies
; gravity every 3rd frame in water, so the water values are tripled.
Quote_Grav:
  db $1C, $0B, $2A, $11
Quote_JumpLo:
  db $15, $0B
Quote_JumpHi:
  db $02, $01
Quote_FallLo:
  db $80, $C0       ; -2.50 / -1.25 px/f
Quote_FallHi:
  db $FD, $FE
; vertical probe sets: count-1, dy, dx steps
Quote_VSet0:
  db $02, $0C, $FB, $05, $04    ; feet: y+12 at x-5, x, x+4
Quote_VSet1:
  db $01, $FC, $FB, $09         ; head: y-4 at x-5, x+4
Quote_SlideEnd:
  warnpc $81D6

; freed: $8353-$83C2 (slide state; $83C3+ is still used by another state)
org $8353
; Player_State01_Air's vertical step with Cave Story gravity: lighter while
; rising with A held (no MM4 jump cut), heavier otherwise, max fall 2.5 px/f.
Quote_Fall:
  LDA #$0E                      ; -> Quote_BoostTramp: the Booster 2.0 (booster.asm)
  JSR Quote_FarCall
  LDY #$00
  STY $A4
  LDA $44
  CMP #$60
  BNE +
  LDY #$02                      ; water
+
  LDA $03F0
  BMI .heavy                    ; falling
  ORA $03D8
  BEQ .heavy
  LDA $16
  AND #$80
  BEQ .heavy
  INY                           ; rising with A held
.heavy:
  LDA $99
  PHA
  JSR Quote_GravY               ; (none while boosting)
  LDY #$3B                      ; Quote's feet/head probe sets
  JSR $F0F8                     ; Obj_MoveVertical
  PLA
  STA $99
  PHP
  LDY #$00
  LDA $44
  CMP #$60
  BNE +
  INY
+
  LDA $03F0                     ; clamp the fall speed
  BPL .ok
  CMP Quote_FallHi,y
  BCC .clamp
  BNE .ok
  LDA $03D8
  CMP Quote_FallLo,y
  BCS .ok
.clamp:
  LDA Quote_FallHi,y
  STA $03F0
  LDA Quote_FallLo,y
  STA $03D8
.ok:
  PLP
  RTS

Quote_FallEnd:
  warnpc $83C3

; freed: $8CCF-$8D2E (old buster body; Weapon_FireBuster jumps to the Polar Star)
org $8CCF                       ; (Weapon_FireBuster now jumps to the Polar Star, see polarstar.asm)
; move by |speed| in its direction with MM4's wall collision, then face $31
Quote_ApplyX:
  LDA {QX_LO}
  ORA {QX_HI}
  BEQ .face
  LDA {QX_HI}
  BMI .neg
  STA $03C0
  LDA {QX_LO}
  STA $03A8
  LDA #$01
  BNE .go
.neg:
  LDA #$00
  SEC
  SBC {QX_LO}
  STA $03A8
  LDA #$00
  SBC {QX_HI}
  STA $03C0
  LDA #$02
.go:
  STA $0420
  LDY #$00
  JSR Obj_MoveHorizontal        ; C=1: hit a wall
  BCC .face
  LDA #$00
  STA {QX_LO}
  STA {QX_HI}
.face:
  LDA $31
  BEQ .done
  STA $0420
  LDA $0528                     ; sprite faces $31, not the direction of travel
  AND #$BF
  LDY $31
  CPY #$01
  BNE +
  ORA #$40
+
  STA $0528
.done:
  JMP Quote_AimPose               ; Up/Down aim poses (polarstar.asm)

Quote_ReleaseEnd:
  warnpc $8D2F

; --- hook the new routines into MM4's player states ---
org $82C8                       ; Player_State01_Air: vertical step
  JSR Quote_Fall
  NOP
  NOP
  NOP
  NOP
org $8316                       ; no jump cut when A is released
  NOP
  NOP
  NOP
  NOP
  NOP
  NOP
  NOP
  NOP
org $833D                       ; air: horizontal move
  JSR Quote_MoveX
  JMP $834B
org $8269                       ; ground walk: MM4's fixed-speed move removed
  NOP
  NOP
  NOP
  NOP
  NOP
org $82A9                       ; ground: momentum every frame
  JSR Quote_GroundTail
; other player states that fall with MM4's probe sets: use Quote's ($3B/$3C).
; ($878C, $87A7 and $8C65 also reuse that Y=0 to clear $32/$33, so they keep MM4's.)
org $86AE
  db $3B
org $873B
  db $3B
org $8858
  db $3B
org $8896
  db $3B
org $8D3A                       ; buster: never start a charge
  NOP
  NOP
