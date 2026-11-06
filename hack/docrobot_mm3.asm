; ===================================================================================
; Doc Robot's paired weapons: Mega Man 3's Robot Master weapons (type {MM3_TYPE}, bank DOC_AI)
; User, 2026-11-06: "add the mega man 3 boss weapons, using those as the pair weapon".
; Below half HP each MM4 pattern also fires one MM3 weapon (Doc_Pair -> MM3_Fire; the
; pattern -> kind table Doc_PartKind and the art: tools/docrobot_mm3weapons.py). Movement
; follows the MM3 boss code (refreshing-lemonade/megaman3-disassembly) and the Mesen
; recordings of the MM3 fights (tools/mm3_boss_probe.py), in MM4's units:
;   0 Needle Cannon  aimed at Quote, 4 px/frame (MM3 code_04A887: aimed, speed 4)
;   1 Magnet Missile level toward Quote 2 px/frame until above him (|dx| < 6), then dives
;                    4 px/frame to the floor (MM3 code_06A472)
;   2 Gemini Laser   level toward Quote 3 px/frame; off a wall it turns 45 degrees and
;                    bounces off walls, floor and ceiling (MM3 code_05A7BE)
;   3 Top Spin top   rises forward diagonally for 24 frames, hovers 16, then flies at Quote
;                    4 px/frame (MM3 code_06A62B: diagonal up, wait, aim)
;   4 Search Snake   drops to the floor, crawls toward Quote 1.5 px/frame, climbs the wall
;                    it meets (MM3 code_05A87D)
;   5 Spark Shock    aimed at Quote, 3 px/frame
;   6 Shadow Blade   aimed at Quote, 4 px/frame, spinning (MM3 code_06A8E0)
;   7 Hard Knuckle   level toward Quote 2.5 px/frame, following his height 1 px/frame
;                    (MM3 code_07A277 / code_1FF883)
; Arena-specific (Doc Robot only fights in Skull Man's room): floor and walls are constants.
; Fields (MM4's spawn $F452 clears $0468-$0510): $04F8 kind, $0480 state, $0468 age,
; $0510 timer, x speed $0498/$04B0 and y speed $04C8/$04E0 (8.8 signed).
define MM3_FLOOR  188            ; object y of a weapon lying on the arena floor
define MM3_LEFT   20             ; the walls (object x)
define MM3_RIGHT  236
define MM3_LIFE   240            ; frames before any weapon is gone

MM3_Fire:                        ; X = Doc Robot; Y, X clobbered (Doc_Pair restores X)
  JSR $FB6C                      ; free slot -> Y
  BCS .rts
  STY $0D
  LDY {DOC_PAT}
  LDA Doc_PartKind,y
  STA $0C
  TAY
  LDA MM3_Anim,y
  LDY $0D
  JSR $F452                      ; Y at Doc Robot's position, his facing, animation A
  LDA #{MM3_TYPE}
  STA $0300,y
  LDA #1
  STA $0450,y
  LDX $0C
  LDA MM3_Flags,x
  STA $0408,y
  TXA
  STA $04F8,y
  TYA
  TAX
  JSR $F4DC                      ; face Quote: $0420 1 = right, 2 = left; $0528 bit 6
  JSR $F4F6                      ; (uses $00: the set-up pointer is read after it)
  LDY $04F8,x
  LDA MM3_SetLo,y
  STA $00
  LDA MM3_SetHi,y
  STA $01
  JMP ($0000)
.rts:
  RTS

MM3_Init:
  LDA #MM3_Tick
  STA $0588,x
  LDA #MM3_Tick>>8
  STA $05A0,x
  RTS

MM3_Tick:
  INC $0468,x
  LDA $0468,x
  CMP #{MM3_LIFE}
  BCS MM3_Kill
  LDY $04F8,x
  LDA MM3_TickLo,y
  STA $00
  LDA MM3_TickHi,y
  STA $01
  JMP ($0000)
MM3_Kill:
  JMP $DC00                      ; Obj_Delete

; --- spawn set-ups (X = the weapon) --------------------------------------------------
MM3_SetNeedle:
MM3_SetShadow:
  LDA #$00
  LDY #$04
  BNE MM3_SetAim
MM3_SetSpark:
  LDA #$00
  LDY #$03
MM3_SetAim:                      ; speed Y.A px/frame at Quote
  STA $0D
  STY $0E
  TXA
  TAY
  JMP MM3_Aim
MM3_SetMagnet:
  LDA #$00
  LDY #$02
  JMP MM3_Level
MM3_SetGemini:
  LDA #$00
  LDY #$03
  JMP MM3_Level
MM3_SetHard:
  LDA #$80
  LDY #$02
  JMP MM3_Level
MM3_SetTop:                      ; forward-up 1.5 px/frame each way
  LDA #$80
  LDY #$01
  JSR MM3_Level
  LDA #$80
  STA $04C8,x
  LDA #$FE
  STA $04E0,x                    ; -1.5
  LDA #24
  STA $0510,x
  RTS
MM3_SetSnake:                    ; falls first
  LDA #$00
  STA $04C8,x
  LDA #$03
  STA $04E0,x
  RTS

; x speed Y.A toward the facing direction ($0420 1 = right)
MM3_Level:
  STA $0498,x
  TYA
  STA $04B0,x
  LDA $0420,x
  LSR
  BCS +
  LDA #$00
  SEC
  SBC $0498,x
  STA $0498,x
  LDA #$00
  SBC $04B0,x
  STA $04B0,x
+
  RTS

; --- per-frame behaviour -------------------------------------------------------------
MM3_TickMove:                    ; Needle, Spark, Shadow: straight on
  JSR MM3_Move
  BCC +
  JMP MM3_Kill
+
  RTS

MM3_TickMagnet:
  LDA $0480,x
  BNE .dive
  LDA $0330
  SEC
  SBC $0330,x
  BCS +
  EOR #$FF
  ADC #$01
+
  CMP #6
  BCS MM3_TickMove
  INC $0480,x                    ; above Quote: dive
  LDA #$00
  STA $0498,x
  STA $04B0,x
  STA $04C8,x
  LDA #$04
  STA $04E0,x
  LDA #$78
  JSR $F446
.dive:
  JSR MM3_Move
  BCC +
  JMP MM3_Kill
+
  LDA $0378,x
  CMP #{MM3_FLOOR}
  BCC +
  JMP MM3_Kill
+
  RTS

MM3_TickGemini:
  JSR MM3_Move
  BCC +
  JMP MM3_Kill
+
  LDA $0330,x                    ; walls: x speed reversed; the first bounce turns it 45 degrees up
  CMP #{MM3_LEFT}
  BCC .left
  CMP #{MM3_RIGHT}
  BCC .floor
  LDA $04B0,x
  BMI .floor
  BPL .wall
.left:
  LDA $04B0,x
  BPL .floor
.wall:
  JSR MM3_NegX
  LDA $04E0,x
  ORA $04C8,x
  BNE .floor
  LDA #$FD                       ; -3: up
  STA $04E0,x
.floor:
  LDA $0378,x                    ; floor / ceiling: y speed reversed
  CMP #{MM3_FLOOR}
  BCC .ceil
  LDA $04E0,x
  BMI .anim
  BPL .bounce
.ceil:
  CMP #40
  BCS .anim
  LDA $04E0,x
  BPL .anim
.bounce:
  JSR MM3_NegY
.anim:                           ; level: $79; diagonal: $7A, mirrored for "\"
  LDA $04E0,x
  ORA $04C8,x
  BNE .diag
  LDA #$79
  JMP MM3_SetAnim
.diag:                           ; "/" (up-right, down-left) unmirrored; "\" mirrored
  LDA $04E0,x
  EOR $04B0,x
  AND #$80
  EOR #$80                       ; $80: the two speeds have the same sign
  LSR
  STA $00
  LDA $0528,x
  AND #$BF
  ORA $00
  STA $0528,x
  LDA #$7A
  JMP MM3_SetAnim

MM3_TickTop:
  LDA $0480,x
  BEQ .rise
  CMP #1
  BEQ .hover
  JMP MM3_TickMove
.rise:
  JSR MM3_Move
  BCS .kill
  DEC $0510,x
  BNE .rts
  INC $0480,x
  LDA #16
  STA $0510,x
  RTS
.hover:
  DEC $0510,x
  BNE .rts
  INC $0480,x
  LDA #$00
  STA $0D
  LDA #$04
  STA $0E
  TXA
  TAY
  JMP MM3_Aim
.kill:
  JMP MM3_Kill
.rts:
  RTS

MM3_TickSnake:
  LDA $0480,x
  BEQ .fall
  CMP #1
  BEQ .crawl
  JMP MM3_TickMove               ; climbing
.fall:
  JSR MM3_Move
  BCS .kill
  LDA $0378,x
  CMP #{MM3_FLOOR}
  BCC .rts
  LDA #{MM3_FLOOR}
  STA $0378,x
  INC $0480,x
  LDA #$00
  STA $04C8,x
  STA $04E0,x
  JSR $F4DC                      ; crawl toward Quote
  JSR $F4F6
  LDA #$80
  LDY #$01
  JMP MM3_Level
.crawl:
  JSR MM3_Move
  BCS .kill
  LDA $0330,x
  CMP #{MM3_LEFT}
  BCC .climb
  CMP #{MM3_RIGHT}
  BCC .rts
.climb:                          ; up the wall it met, 1.5 px/frame
  INC $0480,x
  LDA #$00
  STA $0498,x
  STA $04B0,x
  LDA #$80
  STA $04C8,x
  LDA #$FE
  STA $04E0,x
  LDA #$7D
  JMP MM3_SetAnim
.kill:
  JMP MM3_Kill
.rts:
  RTS

MM3_TickHard:
  LDA $0378,x                    ; follow Quote's height
  CMP $0378
  BEQ +
  BCS .up
  INC $0378,x
  BNE +
.up:
  DEC $0378,x
+
  JMP MM3_TickMove

MM3_SetAnim:
  CMP $0558,x
  BEQ +
  JMP $F446
+
  RTS

MM3_NegX:
  LDA #$00
  SEC
  SBC $0498,x
  STA $0498,x
  LDA #$00
  SBC $04B0,x
  STA $04B0,x
  RTS
MM3_NegY:
  LDA #$00
  SEC
  SBC $04C8,x
  STA $04C8,x
  LDA #$00
  SBC $04E0,x
  STA $04E0,x
  RTS

; x += $0498/$04B0, y += $04C8/$04E0 (8.8 signed) -> carry set when off the screen
; (as hack/misery.asm Proj_Move)
MM3_Move:
  LDA $0318,x
  CLC
  ADC $0498,x
  STA $0318,x
  LDA $0330,x
  ADC $04B0,x
  STA $0330,x
  LDA $04B0,x
  BMI +
  BCS .off
  BCC .y
+
  BCC .off
.y:
  LDA $0360,x
  CLC
  ADC $04C8,x
  STA $0360,x
  LDA $0378,x
  ADC $04E0,x
  STA $0378,x
  CMP #$E8
  BCS .off
  CMP #$10
  BCC .off
  CLC
  RTS
.off:
  SEC
  RTS

; Y = object: speed $0E.$0D (px.frac) toward Quote -> Y's x speed $0498/$04B0 and y speed
; $04C8/$04E0 (8.8 signed); major axis = speed, minor = speed * min / max. Keeps X.
; (hack/misery.asm Misery_Aim, same arithmetic)
MM3_Aim:
  STX $0F
  LDA #$00
  STA $02                        ; bit 0: dx < 0, bit 1: dy < 0
  LDA $0330
  SEC
  SBC $0330,y
  BCS +
  EOR #$FF
  ADC #$01
  INC $02
+
  STA $03                        ; |dx|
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
  STA $04                        ; |dy|
  CMP $03
  BCS .ymajor
  LDA $04
  LDX $03
  JSR MM3_Ratio
  JSR MM3_Scale
  LDA $05
  STA $04C8,y
  LDA $06
  STA $04E0,y
  LDA $0D
  STA $0498,y
  LDA $0E
  STA $04B0,y
  JMP .signs
.ymajor:
  LDA $03
  LDX $04
  JSR MM3_Ratio
  JSR MM3_Scale
  LDA $05
  STA $0498,y
  LDA $06
  STA $04B0,y
  LDA $0D
  STA $04C8,y
  LDA $0E
  STA $04E0,y
.signs:
  LDX $0F
  LDA $02
  LSR
  BCC +
  JSR MM3_NegX
+
  LDA $02
  AND #$02
  BEQ +
  JSR MM3_NegY
+
  RTS

; A = small, X = large (small <= large) -> A = small * 256 / large (0 if large = 0)
MM3_Ratio:
  STX $07
  CPX #$00
  BNE +
  LDA #$00
  RTS
+
  STA $08
  LDA #$00
  STA $09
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

; A = q -> $05/$06 = ($0E.$0D * q) >> 8
MM3_Scale:
  STA $0A
  LDA $0E
  JSR MM3_Mul8
  LDA $0B
  STA $05
  LDA $0C
  STA $06
  LDA $0D
  JSR MM3_Mul8
  LDA $05
  CLC
  ADC $0C
  STA $05
  LDA $06
  ADC #$00
  STA $06
  RTS
; A * $0A -> $0B (lo) / $0C (hi)
MM3_Mul8:
  STA $0B
  LDA #$00
  STA $0C
  LDX #$08
  LSR $0B
-
  BCC +
  CLC
  ADC $0A
+
  ROR
  ROR $0B
  DEX
  BNE -
  STA $0C
  RTS

; per kind: 0 needle 1 magnet 2 gemini 3 top 4 snake 5 spark 6 shadow 7 hard
MM3_Anim:
  db $76,$77,$79,$7B,$7C,$7E,$7F,$80
MM3_Flags:
  db $8F,$80,$8F,$80,$8F,$8F,$80,$8F   ; $0408: hurts Quote, not shootable; hitbox
  ; $0F small shot / $00 20x16
MM3_SetLo:
  db MM3_SetNeedle,MM3_SetMagnet,MM3_SetGemini,MM3_SetTop,MM3_SetSnake,MM3_SetSpark,MM3_SetShadow,MM3_SetHard
MM3_SetHi:
  db MM3_SetNeedle>>8,MM3_SetMagnet>>8,MM3_SetGemini>>8,MM3_SetTop>>8,MM3_SetSnake>>8,MM3_SetSpark>>8,MM3_SetShadow>>8,MM3_SetHard>>8
MM3_TickLo:
  db MM3_TickMove,MM3_TickMagnet,MM3_TickGemini,MM3_TickTop,MM3_TickSnake,MM3_TickMove,MM3_TickMove,MM3_TickHard
MM3_TickHi:
  db MM3_TickMove>>8,MM3_TickMagnet>>8,MM3_TickGemini>>8,MM3_TickTop>>8,MM3_TickSnake>>8,MM3_TickMove>>8,MM3_TickMove>>8,MM3_TickHard>>8
