; Grasstown's Cave Story enemies, ported from CSE2 (user, 2026-12-18: "fix the enemies AI
; and behavior to be exact to cave story"): ActNpc028 Flying Critter, 026 bat, 031 hanging
; bat, 095 Jelly, 094 Kulala, 035 Mannan, 103 Mannan's shot, 104 frog. Each actor's states,
; tests and transitions follow its CSE2 function line by line. Units, so the game plays at
; Cave Story's speed on a 60 Hz NES (CS runs at 50):
;   speeds  CS xm * 5/12   -> NES 8.8 px/frame  (0x200 -> 213, 0x5FF -> 640)
;   accels  CS a  * 25/72  -> NES 8.8 px/frame² (0x10 -> 6, 0x20 -> 11, 0x40 -> 22, 0x80 -> 44)
;   timers  CS n  * 6/5 frames                  (8 -> 10, 20 -> 24, 100 -> 120)
;   anim    "++ani_wait > N" -> > round((N+1)*1.2)-1 (N 0/1/2/5 -> 0/1/3/6)
;   chance  Random(0,120)==k -> 1/145 a frame, Random(0,50)==k -> 1/61
;   shock   a hit (HP drop) -> 19 frames (CS 16, re-armed below 14 -> 17)
; Positions are MM4's (x px + page, y px); state in battery RAM (CS_* in grasstown.asm).
; Collision: MM4's own terrain routines ($F3ED walls, $F0F8 floor/ceiling with gravity 0);
; as in CS, the flags of the last move are what the next frame tests, a floor/ceiling hit
; zeroes ym, a wall keeps xm. Objects with CS's NPC_IGNORE_SOLIDITY move freely.
; Deviations: Random(0,255) angles use a 32-step table; contact damage is per MM4 type, not
; per state; sounds are left out; two frames that don't fit the 95-pattern set repeat a
; neighbour (Mannan ani 3 -> 2, shot ani 2 -> 0). Map direction (CS placement) = facing
; Mega Man when spawned.
bank $5C
; $8800 weather entry aliases physical $A800 when mapped for AI.
; Leave $A800-$A8FF reserved; the roster body begins after that entry.
org $A900
define CS_RNG2 $7E81

; ---------------------------------------------------------------------------
; Y = species (SP_*). X = slot.
CS_Init:
  TYA
  STA {CS_SP},x
  LDA #CS_Tick
  STA $0588,x
  LDA #CS_Tick>>8
  STA $05A0,x
  LDA #0
  STA $0480,x
  STA $0468,x
  STA {CS_XL},x
  STA {CS_XH},x
  STA {CS_YL},x
  STA {CS_YH},x
  STA {CS_C1},x
  STA {CS_C2},x
  STA {CS_AW},x
  STA {CS_AN},x
  STA {CS_SHK},x
  STA {CS_FLG},x
  CPY #{SP_SHOT}
  BNE .face
  LDA #2                        ; the shot: the Mannan's direction ($0420: 1 right, 2 left)
  LDY $0420,x
  CPY #1
  BEQ +
  LDA #0
+
  STA {CS_DIR},x
  JMP .life
.face:
  JSR CS_FacePlayer
.life:
  LDY {CS_SP},x
  LDA CS_Life,y
  STA $0450,x
  STA {CS_HP},x
  LDA CS_Shape,y
  BEQ +
  STA $0408,x
+
  JMP CS_Draw0
CS_Life:                        ; npc.tbl life
  db 5, 4, 4, 4, 50, 100, 1, 10
CS_Shape:                       ; $0408 (0: the map table's)
  db 0, 0, $C1, 0, $E2, $DB, $81, 0

CS_Tick:
  LDA $0450,x                   ; a hit (HP drop) = shock
  CMP {CS_HP},x
  STA {CS_HP},x
  BCS +
  LDA {CS_SHK},x
  CMP #17
  BCS +
  LDA #19
  STA {CS_SHK},x
+
  LDY {CS_SP},x
  LDA CS_TickLo,y
  STA $00
  LDA CS_TickHi,y
  STA $01
  JSR CS_Go
  LDA $0300,x
  BNE +
  RTS                           ; deleted
+
  LDA {CS_SHK},x
  BEQ CS_Draw0
  DEC {CS_SHK},x
CS_Draw0:                       ; anim = the sprite of (species, ani_no); facing = direct
  LDY {CS_SP},x
  LDA CS_SprBase,y
  CLC
  ADC {CS_AN},x
  TAY
  LDA CS_SprTab,y
  CLC
  ADC #$40
  CMP $0558,x
  BEQ +
  JSR $F446
+
  LDA $0528,x
  AND #$BF
  LDY {CS_DIR},x
  BEQ +
  ORA #$40
+
  STA $0528,x
  RTS
CS_Go:
  JMP ($0000)
CS_TickLo:
  db CS_Critter, CS_Bat, CS_Hang, CS_Jelly, CS_Kulala, CS_Mannan, CS_Shot, CS_Frog
CS_TickHi:
  db CS_Critter>>8, CS_Bat>>8, CS_Hang>>8, CS_Jelly>>8, CS_Kulala>>8, CS_Mannan>>8, CS_Shot>>8, CS_Frog>>8
CS_SprBase:
  db 0, 6, 10, 15, 19, 24, 28, 31
CS_SprTab:                      ; sprite ids (tools/grasstown_enemies.py) by ani_no
  db 1, 2, 3, 4, 5, 6           ; critter (rcLeft 0-5)
  db 7, 8, 9, 10                ; bat
  db 14, 15, 7, 8, 9            ; hanging bat
  db 16, 17, 18, 19             ; Jelly
  db 24, 25, 26, 27, 28         ; Kulala
  db 20, 21, 22, 22             ; Mannan
  db 23, 30, 23                 ; shot
  db 11, 12, 13                 ; frog

; ---------------------------------------------------------------------------
; Helpers
CS_Rand:                        ; A = random byte (16-bit Galois LFSR, 8 steps)
  LDA {CS_RNG}
  ORA {CS_RNG2}
  BNE +
  LDA #$A5
  STA {CS_RNG}
+
  TYA
  PHA
  LDY #8
-
  LSR {CS_RNG2}
  ROR {CS_RNG}
  BCC +
  LDA {CS_RNG2}
  EOR #$B4
  STA {CS_RNG2}
+
  DEY
  BNE -
  PLA
  TAY
  LDA {CS_RNG}
  RTS
CS_Chance:                      ; Y:A = threshold; C clear = hit (random 16-bit < threshold)
  STA $06
  STY $07
  JSR CS_Rand
  STA $08
  JSR CS_Rand
  STA $09
  LDA $08
  CMP $06
  LDA $09
  SBC $07
  RTS
CS_DX:                          ; $00/$01 = Mega Man's x - x
  LDA $0330
  SEC
  SBC $0330,x
  STA $00
  LDA $0348
  SBC $0348,x
  STA $01
  RTS
CS_DY:                          ; $00/$01 = Mega Man's y - y
  LDA $0378
  SEC
  SBC $0378,x
  STA $00
  LDA #0
  SBC #0
  STA $01
  RTS
CS_DTX:                         ; $00/$01 = tgt_x - x
  LDA {CS_TX},x
  SEC
  SBC $0330,x
  STA $00
  LDA {CS_TXP},x
  SBC $0348,x
  STA $01
  RTS
CS_DTY:                         ; $00/$01 = tgt_y - y
  LDA {CS_TY},x
  SEC
  SBC $0378,x
  STA $00
  LDA #0
  SBC #0
  STA $01
  RTS
CS_Within:                      ; A = n, Y = p: A = 1 (BNE) if -n < $00/$01 < p
  STA $04
  STY $05
  LDA $01
  BEQ .pos
  CMP #$FF
  BNE .no
  LDA $00
  BEQ .no
  EOR #$FF
  CLC
  ADC #1
  CMP $04
  BCC .yes
.no:
  LDA #0
  RTS
.pos:
  LDA $00
  CMP $05
  BCS .no
.yes:
  LDA #1
  RTS
CS_PBox:                        ; -$0A < dx < $0A and -$0B < dy < $0C: A = 1 (BNE)
  JSR CS_DX
  LDA $0A
  LDY $0A
  JSR CS_Within
  BEQ +
  JSR CS_DY
  LDA $0B
  LDY $0C
  JMP CS_Within
+
  RTS
CS_FacePlayer:                  ; direct = (Mega Man's x < x) ? 0 : 2
  JSR CS_DX
  LDA #2
  LDY $01
  BPL +
  LDA #0
+
  STA {CS_DIR},x
  RTS
CS_AddX:                        ; xm += Y:A
  CLC
  ADC {CS_XL},x
  STA {CS_XL},x
  TYA
  ADC {CS_XH},x
  STA {CS_XH},x
  RTS
CS_AddY:                        ; ym += Y:A
  CLC
  ADC {CS_YL},x
  STA {CS_YL},x
  TYA
  ADC {CS_YH},x
  STA {CS_YH},x
  RTS
CS_SetX:                        ; xm = Y:A
  STA {CS_XL},x
  TYA
  STA {CS_XH},x
  RTS
CS_SetY:                        ; ym = Y:A
  STA {CS_YL},x
  TYA
  STA {CS_YH},x
  RTS
CS_TowardX:                     ; xm += A toward the sign of $00/$01 (0: nothing)
  STA $04
  LDY #0
  LDA $01
  BMI .neg
  ORA $00
  BEQ .rts
  LDA $04
  JMP CS_AddX
.neg:
  LDA #0
  SEC
  SBC $04
  LDY #$FF
  JMP CS_AddX
.rts:
  RTS
CS_TowardY:                     ; ym += A toward the sign of $00/$01
  STA $04
  LDY #0
  LDA $01
  BMI .neg
  ORA $00
  BEQ .rts
  LDA $04
  JMP CS_AddY
.neg:
  LDA #0
  SEC
  SBC $04
  LDY #$FF
  JMP CS_AddY
.rts:
  RTS
CS_ClampX:                      ; -(Y:A) <= xm <= Y:A
  STA $02
  STY $03
  LDA {CS_XL},x
  STA $04
  LDA {CS_XH},x
  STA $05
  JSR CS_Clamp
  LDA $04
  STA {CS_XL},x
  LDA $05
  STA {CS_XH},x
  RTS
CS_ClampY:
  STA $02
  STY $03
  LDA {CS_YL},x
  STA $04
  LDA {CS_YH},x
  STA $05
  JSR CS_Clamp
  LDA $04
  STA {CS_YL},x
  LDA $05
  STA {CS_YH},x
  RTS
CS_MaxY:                        ; ym <= Y:A
  STA $02
  STY $03
  LDA {CS_YH},x
  BMI .rts
  LDA $02
  CMP {CS_YL},x
  LDA $03
  SBC {CS_YH},x
  BCS .rts
  LDA $02
  STA {CS_YL},x
  LDA $03
  STA {CS_YH},x
.rts:
  RTS
CS_Clamp:                       ; $04/$05 into +-$02/$03
  LDA $05
  BMI .neg
  LDA $02
  CMP $04
  LDA $03
  SBC $05
  BCS .ok
  LDA $02
  STA $04
  LDA $03
  STA $05
.ok:
  RTS
.neg:
  LDA $04
  CLC
  ADC $02
  LDA $05
  ADC $03
  BPL .ok
  LDA #0
  SEC
  SBC $02
  STA $04
  LDA #0
  SBC $03
  STA $05
  RTS
CS_HalfX:                       ; xm /= 2
  LDA {CS_XH},x
  CMP #$80
  ROR
  STA {CS_XH},x
  ROR {CS_XL},x
  RTS
CS_ZeroY:
  LDA #0
  STA {CS_YL},x
  STA {CS_YH},x
  RTS
CS_Flag:                        ; A = flags & A (Z: none)
  AND {CS_FLG},x
  RTS
CS_Anim:                        ; ++ani_wait > A: ani_no++; ani_no > Y: ani_no = $06
  STA $04
  STY $05
  INC {CS_AW},x
  LDA {CS_AW},x
  CMP $04
  BCC +
  BEQ +
  LDA #0
  STA {CS_AW},x
  INC {CS_AN},x
+
  LDA {CS_AN},x
  CMP $05
  BCC +
  BEQ +
  LDA $06
  STA {CS_AN},x
+
  RTS
CS_YSpeed:                      ; MM4's +up speed $03D8/$03F0 = -ym
  LDA #0
  SEC
  SBC {CS_YL},x
  STA $03D8,x
  LDA #0
  SBC {CS_YH},x
  STA $03F0,x
  RTS
CS_MoveFree:                    ; x += xm, y += ym, through walls (NPC_IGNORE_SOLIDITY)
  LDA $0318,x
  CLC
  ADC {CS_XL},x
  STA $0318,x
  LDA $0330,x
  ADC {CS_XH},x
  STA $0330,x
  LDA {CS_XH},x
  AND #$80
  BEQ +
  LDA #$FF
+
  ADC $0348,x
  STA $0348,x
  JSR CS_YSpeed
  JMP $F2B8
CS_MoveSolid:                   ; Y = MM4's vertical probe set. Flags -> CS_FLG
  TYA
  PHA
  LDA #0
  STA {CS_FLG},x
  LDA {CS_XL},x
  ORA {CS_XH},x
  BEQ .y
  LDA {CS_XH},x
  BMI .left
  LDA {CS_XL},x
  STA $03A8,x
  LDA {CS_XH},x
  STA $03C0,x
  LDA #1
  BNE .xmove
.left:
  LDA #0
  SEC
  SBC {CS_XL},x
  STA $03A8,x
  LDA #0
  SBC {CS_XH},x
  STA $03C0,x
  LDA #2
.xmove:
  STA $0420,x
  PLA                           ; wall probe inside the floor/ceiling probe's height
  PHA                           ; ($0E: +-8 -> $20 x+-8 y+-5; $0A: -8/+16 -> $1C x+-12 y+-7)
  LDY #$20
  CMP #$0A
  BNE +
  LDY #$1C
+
  JSR $F3ED
  BCC .y
  LDA #4
  LDY {CS_XH},x
  BPL +
  LDA #1
+
  STA {CS_FLG},x
.y:
  JSR CS_YSpeed
  PLA
  TAY
  LDA $99
  PHA
  LDA #0
  STA $99
  JSR $F0F8
  PLA
  STA $99
  BCC .done
  LDA #8
  LDY {CS_YH},x
  BPL +
  LDA #2
+
  ORA {CS_FLG},x
  STA {CS_FLG},x
  JSR CS_ZeroY
.done:
  RTS

; ---------------------------------------------------------------------------
; ActNpc026: bat
CS_Bat:
  LDA $0480,x
  BNE .act
  JSR CS_Rand                   ; xm = cos(deg), tgt_x = x + cos(deg + 64) * 8
  STA $0C
  LSR
  LSR
  LSR
  TAY
  LDA CS_CosVL,y
  STA {CS_XL},x
  LDA CS_CosVH,y
  STA {CS_XH},x
  LDA $0C
  CLC
  ADC #$40
  LSR
  LSR
  LSR
  TAY
  LDA CS_CosP,y
  LDY #0
  ORA #0
  BPL +
  DEY
+
  CLC
  ADC $0330,x
  STA {CS_TX},x
  TYA
  ADC $0348,x
  STA {CS_TXP},x
  JSR CS_Rand                   ; ym = sin(deg), tgt_y = y + sin(deg + 64) * 8
  STA $0C
  SEC
  SBC #$40
  LSR
  LSR
  LSR
  TAY
  LDA CS_CosVL,y
  STA {CS_YL},x
  LDA CS_CosVH,y
  STA {CS_YH},x
  LDA $0C
  LSR
  LSR
  LSR
  TAY
  LDA CS_CosP,y
  CLC
  ADC $0378,x
  STA {CS_TY},x
  LDA #1
  STA $0480,x
  LDA #144                      ; count1 = 120
  STA {CS_C1},x
  LDA #1
.act:
  CMP #1
  BEQ .a1
  JMP .a3
.a1:
  JSR CS_FacePlayer
  JSR CS_DTX
  LDA #6
  JSR CS_TowardX
  JSR CS_DTY
  LDA #6
  JSR CS_TowardY
  LDA #213
  LDY #0
  JSR CS_ClampX
  LDA #213
  LDY #0
  JSR CS_ClampY
  LDA {CS_C1},x
  CMP #144
  BCS +
  INC {CS_C1},x
  JMP .free
+
  LDA #8                        ; x-8 < px < x+8, y < py < y+96: dive
  STA $0A
  LDA #0
  STA $0B
  LDA #96
  STA $0C
  JSR CS_PBox
  BEQ .free
  JSR CS_HalfX
  JSR CS_ZeroY
  LDA #3
  STA $0480,x
  JMP .a3
.free:
  JSR CS_MoveFree
  LDA #0
  STA $06
  LDA #1
  LDY #2
  JMP CS_Anim
.a3:
  LDA #22
  LDY #0
  JSR CS_AddY
  LDA #$80
  LDY #$02
  JSR CS_MaxY
  LDA #8
  JSR CS_Flag
  BEQ +
  JSR CS_ZeroY                  ; landed: back up, xm * 2
  ASL {CS_XL},x
  ROL {CS_XH},x
  LDA #0
  STA {CS_C1},x
  LDA #1
  STA $0480,x
  JMP .free
+
  LDY #$0E
  JSR CS_MoveSolid
  LDA #3
  STA {CS_AN},x
  RTS

; ---------------------------------------------------------------------------
; ActNpc028: Flying Critter
CS_Critter:
  LDA $0480,x
  BNE +
  LDA $0378,x                   ; y += 3
  CLC
  ADC #3
  STA $0378,x
  LDA #1
  STA $0480,x
+
  CMP #1
  BEQ .a1
  CMP #2
  BNE +
  JMP .a2
+
  CMP #3
  BNE +
  JMP .a3
+
  CMP #4
  BNE +
  JMP .a4
+
  JMP .a5
.a1:
  LDA $0468,x
  CMP #10
  BCC .far
  LDA #128
  STA $0A
  STA $0B
  LDA #48
  STA $0C
  JSR CS_PBox
  BEQ .far
  JSR CS_FacePlayer
  LDA #1
  STA {CS_AN},x
  JMP .look
.far:
  LDA $0468,x
  CMP #10
  BCS +
  INC $0468,x
+
  LDA #0
  STA {CS_AN},x
.look:
  LDA {CS_SHK},x
  BNE .jump
  LDA $0468,x
  CMP #10
  BCC .tp
  LDA #96
  STA $0A
  STA $0B
  LDA #48
  STA $0C
  JSR CS_PBox
  BEQ .tp
.jump:
  LDA #2
  STA $0480,x
  LDA #0
  STA {CS_AN},x
  STA $0468,x
  JMP .phys
.tp:
  JMP .phys
.a2:
  INC $0468,x
  LDA $0468,x
  CMP #11
  BCC .tp
  LDA #3
  STA $0480,x
  LDA #2
  STA {CS_AN},x
  LDA #$00                      ; ym = -0x4CC
  LDY #$FE
  JSR CS_SetY
  JSR CS_FacePlayer
  LDA #107                      ; xm = +-0x100
  LDY #0
  LDA {CS_DIR},x
  BNE +
  LDA #$95
  LDY #$FF
  JSR CS_SetX
  JMP .phys
+
  LDA #107
  JSR CS_SetX
  JMP .phys
.a3:
  LDA {CS_YH},x                 ; ym > 0x100: hover
  BMI .tp
  BNE +
  LDA {CS_YL},x
  CMP #108
  BCC .tp
+
  LDA $0378,x
  STA {CS_TY},x
  LDA #4
  STA $0480,x
  LDA #3
  STA {CS_AN},x
  LDA #0
  STA $0468,x
  JMP .phys
.a4:
  JSR CS_DX                     ; direct = (x < px) ? 2 : 0
  LDA #0
  LDY $01
  BMI +
  ORA $00
  BEQ +
  LDA #2
+
  STA {CS_DIR},x
  INC $0468,x
  LDA #7
  JSR CS_Flag
  BNE +
  LDA $0468,x
  CMP #121
  BCC .flutter
+
  LDA #5                        ; (damage 3 in CS)
  STA $0480,x
  LDA #2
  STA {CS_AN},x
  JSR CS_HalfX
  JMP .phys
.flutter:
  LDA #8
  JSR CS_Flag
  BEQ +
  LDA #$2B                      ; ym = -0x200
  LDY #$FF
  JSR CS_SetY
+
  LDA #3
  STA $06
  LDA #0
  LDY #5
  JSR CS_Anim
  JMP .phys
.a5:
  LDA #8
  JSR CS_Flag
  BEQ .phys
  LDA #0
  STA {CS_XL},x
  STA {CS_XH},x
  STA $0468,x
  STA {CS_AN},x
  LDA #1
  STA $0480,x
.phys:
  LDA $0480,x
  CMP #4
  BEQ .hover
  LDA #22                       ; gravity 0x40, max 0x5FF
  LDY #0
  JSR CS_AddY
  LDA #$80
  LDY #$02
  JSR CS_MaxY
  JMP .move
.hover:
  JSR CS_DX                     ; xm += (x < px) ? 0x20 : -0x20
  LDA $01
  BMI .l
  ORA $00
  BEQ .l
  LDA #11
  LDY #0
  BEQ .ax
.l:
  LDA #$F5
  LDY #$FF
.ax:
  JSR CS_AddX
  LDA $0378,x                   ; ym += (y > tgt_y) ? -0x10 : 0x10
  CMP {CS_TY},x
  BEQ .d
  BCC .d
  LDA #$FA
  LDY #$FF
  BNE .ay
.d:
  LDA #6
  LDY #0
.ay:
  JSR CS_AddY
  LDA #213
  LDY #0
  JSR CS_ClampY
  LDA #213
  LDY #0
  JSR CS_ClampX
.move:
  LDY #$0E
  JMP CS_MoveSolid

; ---------------------------------------------------------------------------
; ActNpc031: hanging bat
CS_Hang:
  LDA $0480,x
  BNE +
  LDA #1
  STA $0480,x
+
  CMP #1
  BEQ .a1
  CMP #2
  BEQ .a2
  CMP #3
  BNE +
  JMP .a3
+
  CMP #4
  BNE +
  JMP .a4
+
  JMP .a5
.a1:
  LDA #$C4                      ; Random(0,120) == 10: blink
  LDY #$01
  JSR CS_Chance
  BCS +
  LDA #2
  STA $0480,x
  LDA #0
  STA $0468,x
  LDA #1
  STA {CS_AN},x
+
  LDA #8                        ; x-8 < px < x+8, y-8 < py < y+96
  STA $0A
  STA $0B
  LDA #96
  STA $0C
  JSR CS_PBox
  BEQ .move
  LDA #0
  STA {CS_AN},x
  LDA #3
  STA $0480,x
  JMP .move
.a2:
  INC $0468,x
  LDA $0468,x
  CMP #11
  BCC .move
  LDA #1
  STA $0480,x
  LDA #0
  STA {CS_AN},x
.move:
  LDY #$0E
  JMP CS_MoveSolid
.a3:
  LDA #0
  STA {CS_AN},x
  LDA {CS_SHK},x
  BNE .drop
  JSR CS_DX                     ; px < x-20 or px > x+20
  LDA #20
  LDY #21
  JSR CS_Within
  BNE .move
.drop:
  LDA #1
  STA {CS_AN},x
  LDA #0
  STA {CS_AW},x
  STA $0468,x
  LDA #4
  STA $0480,x
  JMP .move
.a4:
  LDA #11                       ; ym += 0x20, max 0x5FF
  LDY #0
  JSR CS_AddY
  LDA #$80
  LDY #$02
  JSR CS_MaxY
  INC $0468,x
  LDA #8
  JSR CS_Flag
  BNE +
  LDA $0468,x
  CMP #24
  BCC .move
  JSR CS_DY                     ; y > py - 16
  LDA $01
  BMI +
  LDA $00
  CMP #16
  BCS .move
+
  LDA #0
  STA {CS_AW},x
  LDA #2
  STA {CS_AN},x
  LDA #5
  STA $0480,x
  LDA $0378,x
  STA {CS_TY},x
  LDA #8
  JSR CS_Flag
  BEQ .move
  LDA #$2B
  LDY #$FF
  JSR CS_SetY
  JMP .move
.a5:
  LDA #2
  STA $06
  LDA #1
  LDY #4
  JSR CS_Anim
  JSR CS_FacePlayer
  JSR CS_DX
  LDA #6
  JSR CS_TowardX
  JSR CS_DTY
  LDA #6
  JSR CS_TowardY
  LDA #213
  LDY #0
  JSR CS_ClampX
  LDA #213
  LDY #0
  JSR CS_ClampY
  LDA #8
  JSR CS_Flag
  BEQ +
  LDA #$2B
  LDY #$FF
  JSR CS_SetY
+
  LDA #2
  JSR CS_Flag
  BEQ +
  LDA #213
  LDY #0
  JSR CS_SetY
+
  JMP .move

; ---------------------------------------------------------------------------
; ActNpc095: Jelly
CS_Jelly:
  LDA $0480,x
  BNE .notinit
  LDA #1
  STA $0480,x
  JSR CS_Rand                   ; act_wait = Random(0, 50)
  STA $00
  LDA #61
  JSR CS_Mul8
  STA $0468,x
  LDA $0378,x
  STA {CS_TY},x
  LDA $0330,x
  STA {CS_TX},x
  LDA $0348,x
  STA {CS_TXP},x
  LDA #213                      ; xm = direct == 0 ? 0x200 : -0x200
  LDY #0
  LDA {CS_DIR},x
  BNE +
  LDA #213
  JSR CS_SetX
  JMP .a1
+
  LDA #$2B
  LDY #$FF
  JSR CS_SetX
  LDA #1
.notinit:
  CMP #1
  BNE .n1
.a1:
  DEC $0468,x
  BEQ +
  LDA $0468,x
  BMI +
  JMP .phys
+
  LDA #10
  STA $0480,x
  LDA #0
  STA $0468,x
.n1:
  LDA $0480,x
  CMP #10
  BNE .n10
  INC $0468,x
  LDA $0468,x
  CMP #13
  BCC .phys
  LDA #0
  STA $0468,x
  STA {CS_AW},x
  LDA #11
  STA $0480,x
  JMP .phys
.n10:
  CMP #11
  BNE .a12
  INC {CS_AW},x
  LDA {CS_AW},x
  CMP #7
  BCC +
  LDA #0
  STA {CS_AW},x
  INC {CS_AN},x
+
  LDA {CS_AN},x
  CMP #2
  BNE +
  LDA #89                       ; xm += direct ? 0x100 : -0x100; ym -= 0x200
  LDY #0
  LDA {CS_DIR},x
  BNE .r
  LDA #$A7
  LDY #$FF
  BNE .ax
.r:
  LDA #89
.ax:
  JSR CS_AddX
  LDA #$4E
  LDY #$FF
  JSR CS_AddY
  LDA {CS_AN},x
+
  CMP #3
  BCC .phys
  LDA #12
  STA $0480,x
  LDA #3
  STA {CS_AN},x
  JMP .phys
.a12:
  INC $0468,x
  LDA {CS_TY},x                 ; y > tgt_y and act_wait > 10
  CMP $0378,x
  BCS .phys
  LDA $0468,x
  CMP #13
  BCC .phys
  LDA #0
  STA $0468,x
  STA {CS_AN},x
  LDA #10
  STA $0480,x
.phys:
  JSR CS_DTX                    ; direct = (x > tgt_x) ? 0 : 2
  LDA #2
  LDY $01
  BPL +
  LDA #0
+
  STA {CS_DIR},x
  LDA #1
  JSR CS_Flag
  BEQ +
  LDA #2
  STA {CS_DIR},x
+
  LDA #4
  JSR CS_Flag
  BEQ +
  LDA #0
  STA {CS_DIR},x
+
  LDA #11                       ; ym += 0x20
  LDY #0
  JSR CS_AddY
  LDA #8
  JSR CS_Flag
  BEQ +
  LDA #$55                      ; ym = -0x400
  LDY #$FE
  JSR CS_SetY
+
  LDA #107
  LDY #0
  JSR CS_ClampX
  LDA #213
  LDY #0
  JSR CS_ClampY
  LDA {CS_SHK},x                ; shocked: half speed
  BEQ .full
  LDA {CS_XL},x
  PHA
  LDA {CS_XH},x
  PHA
  LDA {CS_YL},x
  PHA
  LDA {CS_YH},x
  PHA
  JSR CS_HalfX
  LDA {CS_YH},x
  CMP #$80
  ROR
  STA {CS_YH},x
  ROR {CS_YL},x
  LDY #$0E
  JSR CS_MoveSolid
  PLA                           ; (a floor/ceiling hit keeps ym = 0)
  TAY
  PLA
  STA $00
  LDA {CS_YL},x
  ORA {CS_YH},x
  BEQ +
  LDA $00
  STA {CS_YL},x
  TYA
  STA {CS_YH},x
+
  PLA
  STA {CS_XH},x
  PLA
  STA {CS_XL},x
  RTS
.full:
  LDY #$0E
  JMP CS_MoveSolid
CS_Mul8:                        ; A = ($00 * A) >> 8
  STA $01
  LDA #0
  LDY #8
-
  LSR $01
  BCC +
  CLC
  ADC $00
+
  ROR
  DEY
  BNE -
  RTS

; ---------------------------------------------------------------------------
; ActNpc094: Kulala
CS_Kulala:
  LDA $0480,x
  BNE .n0
  LDA #4
  STA {CS_AN},x
  LDA {CS_SHK},x
  BEQ .ts
  LDA #0
  STA {CS_AN},x
  STA $0468,x
  LDA #10
  STA $0480,x
  JMP .shock
.n0:
  CMP #10
  BNE .n10
  LDA #$E2                      ; shootable
  STA $0408,x
  INC $0468,x
  LDA $0468,x
  CMP #49
  BCC .ts
  LDA #0
  STA $0468,x
  STA {CS_AW},x
  LDA #11
  STA $0480,x
  JMP .shock
.ts:
  JMP .shock
.n10:
  CMP #11
  BNE .n11
  LDA #0
  STA $06
  LDA #6
  LDY #99
  JSR CS_Anim
  LDA {CS_AN},x
  CMP #3
  BCC .ts
  LDA #12
  STA $0480,x
  LDA #3
  STA {CS_AN},x
  JMP .shock
.n11:
  CMP #12
  BNE .a20
  LDA #$72                      ; ym = -0x155
  LDY #$FF
  JSR CS_SetY
  INC $0468,x
  LDA $0468,x
  CMP #25
  BCC .shock
  LDA #0
  STA $0468,x
  STA {CS_AN},x
  LDA #10
  STA $0480,x
  JMP .shock
.a20:
  JSR CS_HalfX
  LDA #11
  LDY #0
  JSR CS_AddY
  LDA {CS_SHK},x
  BNE .shock
  LDA #36
  STA $0468,x
  LDA #0
  STA {CS_AN},x
  LDA #10
  STA $0480,x
.shock:
  LDA {CS_SHK},x                ; shocked over 12 frames running: the shell
  BEQ .noshock
  INC {CS_C2},x
  LDA {CS_C2},x
  CMP #15
  BCC .drift
  LDA #20
  STA $0480,x
  LDA #4
  STA {CS_AN},x
  LDA #$A2                      ; not shootable (shots clink), still harmful
  STA $0408,x
  JMP .drift
.noshock:
  STA {CS_C2},x
.drift:
  LDA $0480,x
  CMP #10
  BCC .clamp
  LDA #1
  JSR CS_Flag
  BEQ +
  LDA #60
  STA {CS_C1},x
  LDA #2
  STA {CS_DIR},x
+
  LDA #4
  JSR CS_Flag
  BEQ +
  LDA #60
  STA {CS_C1},x
  LDA #0
  STA {CS_DIR},x
+
  LDA {CS_C1},x
  BEQ .aim
  DEC {CS_C1},x
  LDA {CS_DIR},x
  BNE +
  LDA #$D4                      ; xm -= 0x80
  LDY #$FF
  BNE .ax
+
  LDA #44
  LDY #0
.ax:
  JSR CS_AddX
  JMP .fall
.aim:
  LDA #60
  STA {CS_C1},x
  JSR CS_DX                     ; direct = (x > px) ? 0 : 2
  LDA #2
  LDY $01
  BPL +
  LDA #0
+
  STA {CS_DIR},x
.fall:
  LDA #6                        ; ym += 0x10
  LDY #0
  JSR CS_AddY
  LDA #8
  JSR CS_Flag
  BEQ .clamp
  LDA #$55                      ; ym = -0x400
  LDY #$FE
  JSR CS_SetY
.clamp:
  LDA #107
  LDY #0
  JSR CS_ClampX
  LDA #$40                      ; 0x300 -> 320
  LDY #$01
  JSR CS_ClampY
  LDY #$0A
  JMP CS_MoveSolid

; ---------------------------------------------------------------------------
; ActNpc035: Mannan (never moves; NPC_IGNORE_SOLIDITY)
CS_Mannan:
  LDA $0480,x
  CMP #3
  BCS .act
  LDA $0450,x                   ; life < 90 (10 hits): a harmless statue
  CMP #90
  BCS .act
  LDA $0408,x
  AND #$3F
  STA $0408,x
  LDA #3
  STA $0480,x
  LDA #0
  STA $0468,x
  LDA #2
  STA {CS_AN},x
  RTS
.act:
  LDA $0480,x
  CMP #2
  BCC .a1
  BEQ .a2
  CMP #3
  BNE .rts
  INC $0468,x                   ; blinks at 50/53 and 60/63, done at 100
  LDA $0468,x
  CMP #60
  BEQ .shut
  CMP #72
  BEQ .shut
  CMP #64
  BEQ .open
  CMP #76
  BEQ .open
  CMP #121
  BCC .rts
  LDA #4
  STA $0480,x
.rts:
  RTS
.shut:
  LDA #3
  STA {CS_AN},x
  RTS
.open:
  LDA #2
  STA {CS_AN},x
  RTS
.a2:
  INC $0468,x
  LDA $0468,x
  CMP #25
  BCC .rts
  LDA #0
  STA $0468,x
  STA {CS_AN},x
  LDA #1
  STA $0480,x
  RTS
.a1:
  LDA {CS_SHK},x
  BEQ .rts
  JSR $FB6C                     ; the shot (ActNpc103) at x -+ 8, y + 8
  BCS .tell
  LDA #$32
  JSR $F452
  LDA #$7B
  STA $0300,y
  LDA #$00
  STA $05A0,y                   ; its init (CS_Init, species SP_SHOT) on its first update
  LDA #$81
  STA $0408,y
  LDA #$90
  STA $0528,y
  LDA $0378,y
  CLC
  ADC #8
  STA $0378,y
  LDA {CS_DIR},x
  BNE .right
  LDA #2
  STA $0420,y
  LDA $0330,y
  SEC
  SBC #8
  STA $0330,y
  LDA $0348,y
  SBC #0
  STA $0348,y
  JMP .tell
.right:
  LDA #1
  STA $0420,y
  LDA $0330,y
  CLC
  ADC #8
  STA $0330,y
  LDA $0348,y
  ADC #0
  STA $0348,y
.tell:
  LDA #1
  STA {CS_AN},x
  LDA #2
  STA $0480,x
  LDA #0
  STA $0468,x
  RTS

; ActNpc103: the Mannan's shot (through walls, speeds up, 100 frames)
CS_Shot:
  LDA {CS_DIR},x
  BNE +
  LDA #$F5                      ; xm -+= 0x20
  LDY #$FF
  BNE .ax
+
  LDA #11
  LDY #0
.ax:
  JSR CS_AddX
  LDA #0
  STA $06
  LDA #0
  LDY #2
  JSR CS_Anim
  JSR CS_MoveFree
  INC {CS_C1},x
  LDA {CS_C1},x
  CMP #121
  BCC +
  JMP $DC00                     ; gone
+
  RTS

; ---------------------------------------------------------------------------
; ActNpc104: frog
CS_Frog:
  LDA $0480,x
  BNE .n0
  LDA #1
  STA $0480,x
  LDA #0
  STA $0468,x
  STA {CS_XL},x
  STA {CS_XH},x
  JSR CS_ZeroY
  LDA #1
.n0:
  CMP #1
  BNE .n1
  INC $0468,x
  LDA #$32                      ; Random(0,50) == 1: blink
  LDY #$04
  JSR CS_Chance
  BCS .jumpq
  LDA #2
  STA $0480,x
  LDA #0
  STA $0468,x
  STA {CS_AN},x
  STA {CS_AW},x
  JMP .jumpq
.n1:
  CMP #2
  BNE .n2
  INC $0468,x
  LDA #0
  STA $06
  LDA #3
  LDY #1
  JSR CS_Anim
  LDA $0468,x
  CMP #23
  BCC .jumpq
  LDA #1
  STA $0480,x
  JMP .jumpq
.n2:
  LDA #1                        ; act 10/11: bounce off walls, land
  JSR CS_Flag
  BEQ +
  LDA {CS_XH},x
  BPL +
  JSR CS_NegX
  LDA #2
  STA {CS_DIR},x
+
  LDA #4
  JSR CS_Flag
  BEQ +
  LDA {CS_XH},x
  BMI +
  ORA {CS_XL},x
  BEQ +
  JSR CS_NegX
  LDA #0
  STA {CS_DIR},x
+
  LDA #8
  JSR CS_Flag
  BEQ .jumpq
  LDA #0
  STA $0480,x
  STA {CS_AN},x
  STA $0468,x
.jumpq:
  LDA $0480,x                   ; act < 10, act != 3, act_wait > 10
  CMP #10
  BCS .phys
  LDA $0468,x
  CMP #13
  BCC .phys
  LDA {CS_SHK},x
  BNE .jump
  JSR CS_DX                     ; px-160 <= x <= px+160, py-64 <= y <= py+64
  LDA #161
  LDY #161
  JSR CS_Within
  BEQ .phys
  JSR CS_DY
  LDA #65
  LDY #65
  JSR CS_Within
  BEQ .phys
  LDA #$32                      ; Random(0,50) == 2
  LDY #$04
  JSR CS_Chance
  BCS .phys
.jump:
  JSR CS_DX                     ; direct = (x < px) ? 2 : 0
  LDA #0
  LDY $01
  BMI +
  ORA $00
  BEQ +
  LDA #2
+
  STA {CS_DIR},x
  LDA #10
  STA $0480,x
  LDA #2
  STA {CS_AN},x
  LDA #$80                      ; ym = -0x5FF
  LDY #$FD
  JSR CS_SetY
  LDA {CS_DIR},x
  BNE +
  LDA #$2B                      ; xm = -+0x200
  LDY #$FF
  BNE .sx
+
  LDA #213
  LDY #0
.sx:
  JSR CS_SetX
.phys:
  LDA #44                       ; gravity 0x80, max 0x5FF
  LDY #0
  JSR CS_AddY
  LDA #$80
  LDY #$02
  JSR CS_MaxY
  LDY #$0A
  JMP CS_MoveSolid
CS_NegX:
  LDA #0
  SEC
  SBC {CS_XL},x
  STA {CS_XL},x
  LDA #0
  SBC {CS_XH},x
  STA {CS_XH},x
  RTS

; cos(i * 360/32 degrees): speed (0x200 -> 213, 8.8) and 8 px offsets
CS_CosVL:
  db $D5,$D1,$C5,$B1,$97,$76,$52,$2A,$00,$D6,$AE,$8A,$69,$4F,$3B,$2F
  db $2B,$2F,$3B,$4F,$69,$8A,$AE,$D6,$00,$2A,$52,$76,$97,$B1,$C5,$D1
CS_CosVH:
  db $00,$00,$00,$00,$00,$00,$00,$00,$00,$FF,$FF,$FF,$FF,$FF,$FF,$FF
  db $FF,$FF,$FF,$FF,$FF,$FF,$FF,$FF,$00,$00,$00,$00,$00,$00,$00,$00
CS_CosP:
  db 8,8,7,7,6,4,3,2,0,$FE,$FD,$FC,$FA,$F9,$F9,$F8
  db $F8,$F8,$F9,$F9,$FA,$FC,$FD,$FE,0,2,3,4,6,7,7,8
Weed_RosterEnd:
  warnpc $B800
