; Misery (Cave Story) in Toad Man's slot: CSE2 NpcAct240.cpp ActNpc247-249, docs/BOSSES.md.
; Milestone 1: hover, charge, aimed orb burst, teleport. Native MM4 spawner, HP (28),
; weapon damage, hurt immunity, defeat and reward stay as they are (like hack/shovel.asm).
; Types: $8D Misery (Toad Man's), $8B orb (Bright Man's, cut), $8C sparkle (Bright's).
; Code bank $56 ($A000), sprite bank $57 (tools/misery2chr.py), tiles bank $55.
; Per-object fields (MM4's spawn clears $0468-$0510):
;   Misery: $0480 state, $0468 timer, $0498 target y, $04B0 cycle, $04C8 HP at hover
;           start, $04E0 teleport target index, $04F8 intro done; $03D8/$03F0 y speed.
;   orb:    $0498/$04B0 x speed (8.8 signed), $04C8/$04E0 y speed, $0468 age.
;   sparkle: $0420 direction (1 right), $0468 age.
incsrc ../hack/gen/misery_gfx.asm

define Obj_SetAnim $F446
define Obj_Free    $FB6C        ; free slot -> Y, carry set: none
define Obj_AtMe    $F452        ; Y at X's position, anim A
define Obj_Kill    $DC00        ; Obj_Delete
define M_HOVER_Y   104          ; Cave Story: 64 px below the room top

bank $3A                        ; object tables: AI bank, init pointer lo/hi, contact damage
org $8640                       ; $85B3 + $8D
  db $56
org $8710
  db Misery_Init
org $87E0
  db Misery_Init>>8
org $863E                       ; $85B3 + $8B
  db $56
org $870E
  db Orb_Init
org $87DE
  db Orb_Init>>8
org $863F                       ; $85B3 + $8C
  db $56
org $870F
  db Spark_Init
org $87DF
  db Spark_Init>>8
org $849E                       ; $8413 + $8B orb: 4 damage (Cave Story 6 of Quote's early HP)
  db $04
org $849F                       ; $8413 + $8C sparkle: harmless
  db $00

bank $3F                        ; sprite bank by type ($3EDFFA + type)
org $E087                       ; $8D
  db $57
org $E085                       ; $8B, $8C
  db $57, $57

bank $29                        ; Toad's arena sprite set $2E: Misery's palettes and tiles
org $BBD5
  db {MISERY_PAL2}, {MISERY_PAL3}
  db $55, {MISERY_TILES}, $80, $1A

bank $56
org $A000
Misery_Init:
  LDA #Misery_Tick
  STA $0588,x
  LDA #Misery_Tick>>8
  STA $05A0,x
  LDA #{M_HOVER_Y}
  STA $0498,x
  LDA #$00
  STA $0480,x
  STA $04B0,x
  STA $04E0,x
  STA $04F8,x
  STA $03D8,x
  STA $03F0,x
  STA $0360,x
  LDA #$01
  JMP {Obj_SetAnim}

Misery_Tick:
  LDA $04F8,x
  BNE .go
  LDA $BF
  AND #$1F
  CMP #28
  BEQ +
  RTS                           ; the native intro fills the boss bar first
+
  INC $04F8,x
.go:
  LDY $0480,x
  LDA Misery_StateLo,y
  STA $00
  LDA Misery_StateHi,y
  STA $01
  JMP ($0000)
Misery_StateLo:
  db Misery_HoverInit, Misery_Hover, Misery_ChargeInit, Misery_Charge, Misery_Burst, Misery_TeleInit, Misery_Tele
Misery_StateHi:
  db Misery_HoverInit>>8, Misery_Hover>>8, Misery_ChargeInit>>8, Misery_Charge>>8, Misery_Burst>>8, Misery_TeleInit>>8, Misery_Tele>>8

Misery_HoverInit:               ; act 100: 240 frames (CS 200) or 4 HP (CS 80 of 500)
  LDA $04B0,x
  BNE +                         ; first hover: MM4's boss intro clears the fields set at init
  LDA #{M_HOVER_Y}
  STA $0498,x
+
  LDA #240
  STA $0468,x
  LDA $BF
  AND #$1F
  STA $04C8,x
  LDA #$01
  JSR {Obj_SetAnim}
  INC $0480,x
Misery_Hover:
  JSR $F4DC                     ; face Quote
  JSR $F4F6
  JSR Misery_Bob
  LDA $BF
  AND #$1F
  CLC
  ADC #$04
  CMP $04C8,x
  BCC .end
  BEQ .end
  DEC $0468,x
  BNE .rts
.end:
  INC $0480,x
.rts:
  RTS

Misery_ChargeInit:              ; act 110: stop, flash for 36 frames (CS 30)
  LDA #36
  STA $0468,x
  LDA #$00
  STA $03D8,x
  STA $03F0,x
  LDA #$02
  JSR {Obj_SetAnim}
  INC $0480,x
  RTS
Misery_Charge:
  DEC $0468,x
  BNE .rts
  INC $04B0,x                   ; (every 3rd cycle: the falling block, milestone 2)
  LDA #36
  STA $0468,x
  LDA #$03
  JSR {Obj_SetAnim}
  INC $0480,x
.rts:
  RTS

Misery_Burst:                   ; act 112: an aimed orb every 7 frames (CS 6), 36 frames
  LDA $0468,x
  LDY #7
  JSR Misery_Mod
  BNE +
  JSR Misery_Orb
+
  DEC $0468,x
  BNE .rts
  INC $0480,x
.rts:
  RTS

Misery_TeleInit:                ; act 150: vanish, sparkles out of the old spot
  JSR Misery_Sparkles
  LDA #$04
  JSR {Obj_SetAnim}
  LDA #60
  STA $0468,x
  INC $04E0,x
  LDA $04E0,x
  AND #$07
  STA $04E0,x
  INC $0480,x
  RTS
Misery_Tele:                    ; act 151: 50 frames (CS 50 at 50 fps -> 60)
  DEC $0468,x
  LDA $0468,x
  CMP #10                       ; CS frame 42 of 50: sparkles where she reappears
  BNE +
  JSR Misery_ToTarget
  JSR Misery_Sparkles
+
  LDA $0468,x
  BNE .rts
  JSR Misery_ToTarget
  LDA #$00
  STA $03D8,x
  LDA #$FF                      ; CS: ym = -0x200 on reappearing (-1 px/frame)
  STA $03F0,x
  LDA #$00
  STA $0480,x                   ; (Quote far away: lightning balls, milestone 2)
.rts:
  RTS
Misery_ToTarget:
  LDY $04E0,x
  LDA Misery_TeleX,y
  STA $0330,x
  LDA Misery_TeleY,y
  STA $0378,x
  STA $0498,x
  RTS
Misery_TeleX:                   ; CS: random tiles 9-31 of the room, here a fixed shuffle
  db 72, 184, 120, 56, 200, 96, 160, 136
Misery_TeleY:                   ; CS: tiles 5-7
  db 88, 104, 80, 112, 96, 88, 104, 80

; act 101: accelerate 0x20 toward the target height, at most 1 px/frame
Misery_Bob:
  LDA $0378,x
  CMP $0498,x
  BCS .up
  LDA $03D8,x
  CLC
  ADC #$20
  STA $03D8,x
  LDA $03F0,x
  ADC #$00
  STA $03F0,x
  BMI .move
  CMP #$01
  BCC .move
  LDA #$01                      ; clamp +1.00
  STA $03F0,x
  LDA #$00
  STA $03D8,x
  BEQ .move
.up:
  LDA $03D8,x
  SEC
  SBC #$20
  STA $03D8,x
  LDA $03F0,x
  SBC #$00
  STA $03F0,x
  BPL .move
  CMP #$FF
  BCS .move
  LDA #$FF                      ; clamp -1.00
  STA $03F0,x
  LDA #$00
  STA $03D8,x
.move:
  LDA $0360,x
  CLC
  ADC $03D8,x
  STA $0360,x
  LDA $0378,x
  ADC $03F0,x
  STA $0378,x
  RTS

; A mod Y -> A (Z set when 0)
Misery_Mod:
  STY $00
-
  CMP $00
  BCC +
  SBC $00
  JMP -
+
  CMP #$00
  RTS

; two sparkles flying apart from Misery's position (CS 249)
Misery_Sparkles:
  LDA #$00
  JSR Misery_Spark1
  LDA #$01
Misery_Spark1:
  PHA
  JSR {Obj_Free}
  PLA
  BCS .rts
  PHA
  LDA #$8C
  STA $0300,y
  LDA #$00
  STA $0408,y
  LDA #$06
  JSR {Obj_AtMe}
  PLA
  STA $0420,y
.rts:
  RTS

; an orb aimed at Quote at 3 px/frame (CS 248: 4 px/frame at 50 fps)
Misery_Orb:
  STX $0F
  JSR {Obj_Free}
  BCC +
  RTS
+
  LDA #$8B
  STA $0300,y
  LDA #$8F                      ; hurts Quote, MM4's small-shot hitbox
  STA $0408,y
  LDA #$01
  STA $0450,y
  LDA #$05
  JSR {Obj_AtMe}
  LDA $0378,y
  CLC
  ADC #$04
  STA $0378,y
  ; dx = Quote x - orb x, dy = Quote y - orb y (one-screen arena): signs + magnitudes
  LDA #$00
  STA $02                       ; bit 0: dx < 0, bit 1: dy < 0
  LDA $0330
  SEC
  SBC $0330,y
  BCS +
  EOR #$FF
  ADC #$01
  INC $02
+
  STA $03                       ; |dx|
  LDA $0378
  SEC
  SBC $0378,y
  BCS +
  EOR #$FF
  ADC #$01
  PHA
  LDA $02
  ORA #$02
  STA $02
  PLA
+
  STA $04                       ; |dy|
  ; major axis 3.00 px/frame, minor = 3 * min / max
  LDA $03
  CMP $04
  BCS .xmajor
  LDA $03                       ; y major: q = |dx| * 256 / |dy|
  LDX $04
  JSR Misery_Ratio
  STA $05
  LDA #$00
  STA $06
  JSR Misery_Times3             ; $05/$06 = 3q (8.8)
  LDA $05
  STA $0498,y
  LDA $06
  STA $04B0,y
  LDA #$00
  STA $04C8,y
  LDA #$03
  STA $04E0,y
  JMP .signs
.xmajor:
  LDA $04
  LDX $03
  JSR Misery_Ratio
  STA $05
  LDA #$00
  STA $06
  JSR Misery_Times3
  LDA $05
  STA $04C8,y
  LDA $06
  STA $04E0,y
  LDA #$00
  STA $0498,y
  LDA #$03
  STA $04B0,y
.signs:
  LDX $0F                       ; (Misery_Ratio clobbered X)
  LDA $02
  LSR
  BCC +
  LDA #$00                      ; negate x speed
  SEC
  SBC $0498,y
  STA $0498,y
  LDA #$00
  SBC $04B0,y
  STA $04B0,y
+
  LDA $02
  AND #$02
  BEQ +
  LDA #$00
  SEC
  SBC $04C8,y
  STA $04C8,y
  LDA #$00
  SBC $04E0,y
  STA $04E0,y
+
  RTS

; A = small, X = large (small <= large, large > 0) -> A = small * 256 / large
; (clobbers X: Misery_Orb keeps Misery's slot in $0F)
Misery_Ratio:
  STX $07
  CPX #$00
  BNE +
  LDA #$00
  RTS
+
  STA $08                       ; remainder
  LDA #$00
  STA $09                       ; quotient
  LDX #$08
-
  ASL $09
  ASL $08
  BCS .sub
  LDA $08
  CMP $07
  BCC .next
.sub:
  LDA $08
  SEC
  SBC $07
  STA $08
  INC $09
.next:
  DEX
  BNE -
  LDA $09
  RTS
Misery_Times3:                  ; $05/$06 (lo/hi) *= 3
  LDA $05
  STA $07
  LDA $06
  STA $08
  ASL $05
  ROL $06
  LDA $05
  CLC
  ADC $07
  STA $05
  LDA $06
  ADC $08
  STA $06
  RTS

; --- orb (type $8B) ------------------------------------------------------------------
Orb_Init:
  LDA #Orb_Tick
  STA $0588,x
  LDA #Orb_Tick>>8
  STA $05A0,x
  RTS
Orb_Tick:
  INC $0468,x
  LDA $0468,x
  CMP #250                      ; CS: gone after 300 frames
  BCS .kill
  LDA $0318,x
  CLC
  ADC $0498,x
  STA $0318,x
  LDA $0330,x
  ADC $04B0,x
  STA $0330,x
  LDA $04B0,x                   ; left the screen sideways?
  BMI +
  BCS .kill
  JMP .y
+
  BCC .kill
.y:
  LDA $0360,x
  CLC
  ADC $04C8,x
  STA $0360,x
  LDA $0378,x
  ADC $04E0,x
  STA $0378,x
  CMP #$E8
  BCS .kill
  CMP #$10
  BCC .kill
  RTS
.kill:
  JMP {Obj_Kill}

; --- teleport sparkle (type $8C): 2 px/frame sideways for 9 frames (CS 249) ----------
Spark_Init:
  LDA #Spark_Tick
  STA $0588,x
  LDA #Spark_Tick>>8
  STA $05A0,x
  RTS
Spark_Tick:
  INC $0468,x
  LDA $0468,x
  CMP #10
  BCS .kill
  LDA $0420,x
  BNE .right
  DEC $0330,x
  DEC $0330,x
  RTS
.right:
  INC $0330,x
  INC $0330,x
  RTS
.kill:
  JMP {Obj_Kill}
Misery_CodeEnd:
  warnpc $C000
