; ===================================================================================
; Doc Robot's MM3 half: the paired weapons (type {MM3_TYPE}) and the MM3 move turns.
; Code in bank $50 $9200-$9FFF (free after the Plains water frames), mapped at $8000 by
; Doc_Far (hack/docrobot.asm, bank DOC_AI) for Doc Robot's own code and for the weapons'
; per-frame AI, through this jump table. Bank DOC_AI stays mapped at $A000 meanwhile
; (Doc_PartKind, Doc_Anim, Doc_Fall are read/called there).
;
; Weapons (user, 2026-11-06: "add the mega man 3 boss weapons, using those as the pair
; weapon"). Below half HP each MM4 pattern is followed by its MM3 move turn (the
; pattern -> kind table Doc_PartKind and the art: tools/docrobot_mm3weapons.py). Movement
; follows the MM3 boss code (refreshing-lemonade/megaman3-disassembly) and the Mesen
; recordings of the MM3 fights (tools/mm3_boss_probe.py), in MM4's units:
;   0 Needle Cannon  aimed at Quote, 4 px/frame (MM3 code_04A887: aimed, speed 4)
;   1 Magnet Missile level toward Quote 2 px/frame until above him (|dx| < 6), then dives
;                    4 px/frame to the floor (MM3 code_06A472)
;   2 Gemini Laser   level toward Quote 3 px/frame; off a wall it turns 45 degrees and
;                    bounces off walls, floor and ceiling (MM3 code_05A7BE)
;   3 Top Spin top   rises forward diagonally, hovers 16 frames, then flies at Quote
;                    4 px/frame (MM3 code_06A62B: diagonal up, wait, aim)
;   4 Search Snake   drops to the floor, crawls toward Quote 1.5 px/frame, climbs the wall
;                    it meets (MM3 code_05A87D)
;   5 Spark Shock    aimed at Quote, 3 px/frame
;   6 Shadow Blade   aimed at Quote, 4 px/frame, spinning (MM3 code_06A8E0)
;   7 Hard Knuckle   level toward Quote 2.5 px/frame, following his height 1 px/frame
;                    (MM3 code_07A277 / code_1FF883)
; Volleys (MM3 move turns, $0A = 1, $0B = shot index), as the recorded MM3 fights fire them:
; Needle 2 aimed 10 frames apart; Magnet 3, 18 apart; Gemini 3 together rising at slightly
; different angles; Top 3 together at 4 / 2.75 / 1.75 px/frame diagonally up; Snake 2, 16
; apart; Spark 8 together, one per direction at 1 px/frame; Shadow 2 together, one above and
; one below the aim; Hard 2, 28 apart.
;
; Move turns (user, 2026-11-07, "mix in MM3 movement"): below half HP, after each MM4
; pattern's turn Doc Robot plays one turn of that pattern's paired MM3 Robot Master
; (Doc_MM3Turn), from a script per Robot Master (M3_Script), after the recorded MM3 fights:
;   Needle: high, low, high jumps toward Quote, 2 needles at each apex
;   Magnet: two hops toward Quote, then a high jump that hangs while 3 missiles fire
;   Gemini: fire 3 lasers, run across the room, fire, run on, fire
;   Top:    throw 3 tops, then spin-dash to the far wall
;   Snake:  hop, high jump, 2 snakes, hop
;   Spark:  jump that hangs while the 8-way burst fires, twice
;   Shadow: jump with 2 blades at the apex, slide toward Quote, twice
;   Hard:   2 knuckles, then a jump that lands on Quote (the slam)
; Not copied: Gemini's clone, Magnet's pull, Hard's screen shake and stun, Needle's head
; spike; Top's spin uses Doc Robot's jump pose (he has no spin frames).
; Arena-specific (Doc Robot only fights in Skull Man's room): floor and walls are constants.
; Weapon fields (MM4's spawn $F452 clears $0468-$0510): $04F8 kind, $0480 state, $0468 age,
; $0510 timer, x speed $0498/$04B0 and y speed $04C8/$04E0 (8.8 signed).
define MM3_FLOOR  188            ; object y of a weapon lying on the arena floor
define MM3_LEFT   20             ; the walls (object x)
define MM3_RIGHT  236
define MM3_LIFE   240            ; frames before any weapon is gone
; move-turn state (battery RAM, unused before)
define DM_PC  $60C7              ; script position (M3_Script)
define DM_T   $60C8              ; op timer
define DM_PH  $60C9              ; op phase (0: not started)
define DM_VN  $60CA              ; volley shots still to fire
define DM_VT  $60CB              ; frames to the next volley shot
define DM_VI  $60CC              ; next volley shot's index
define DM_FL  $60CD              ; the jump's flags: 1 volley at the apex, 2 hang there meanwhile

bank $50
org $9200
  JMP M3_FireOne                 ; +0: single shot entry (X = Doc Robot)
  JMP M3_Tick                    ; +3: a weapon's frame (X = the weapon)
  JMP M3M_Frame                  ; +6: a move turn's frame (X = Doc Robot) -> C = 1: done
  JMP M3M_Start                  ; +9: start the move turn of the current pattern's partner

M3_FireOne:
  LDA #0
  STA $0A
  STA $0B
; X = Doc Robot; $0A = 1 in a volley, $0B = the shot's index. X, Y clobbered.
MM3_Fire:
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

M3_Tick:
  INC $0468,x
  LDA $0468,x
  CMP #{MM3_LIFE}
  BCS MM3_Kill
  ; OAM budget: MM4 draws HUD, slots 0-23 on even frames ($95, counted by the draw) and the
  ; reverse on odd ones, so Doc Robot (slot 23) comes last every other frame. With 12+
  ; sprites of MM3 weapons alive, they are not drawn on those frames ($0528 bit 2: MM4's
  ; draw skips such an object; bit 7 is the draw's own on-screen mark), so he
  ; always is; big volleys flicker as in MM3. (Mesen: Spark's burst / Shadow's blades
  ; filled the 64 sprites and he went missing.)
  LDY #22
  LDA #0
  STA $02
-
  LDA $0300,y
  CMP #{MM3_TYPE}
  BNE +
  STY $03
  LDA $04F8,y
  TAY
  LDA M3_Sprites,y
  CLC
  ADC $02
  STA $02
  LDY $03
+
  DEY
  CPY #8
  BCS -
  LDY $02
  CPY #12
  BCC .show
  LDA $95                        ; odd now: the draw's increment makes it even (forward)
  LSR
  BCC .show
  LDA $0528,x
  ORA #$04
  BCS .set
.show:
  LDA $0528,x
  AND #$FB
.set:
  STA $0528,x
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
  LDA #$00
  LDY #$04
  BNE MM3_SetAim
MM3_SetShadow:                   ; volley: one blade 1 px/frame above the aim, one below
  LDA #$00
  LDY #$04
  JSR MM3_SetAim
  LDA $0A
  BEQ .rts
  LDY $0B
  LDA $04E0,x
  CLC
  ADC M3_ShadowDY,y
  STA $04E0,x
.rts:
  RTS
MM3_SetSpark:
  LDA $0A
  BNE MM3_SparkBurst
  LDA #$00
  LDY #$03
MM3_SetAim:                      ; speed Y.A px/frame at Quote
  STA $0D
  STY $0E
  TXA
  TAY
  JMP MM3_Aim
MM3_SparkBurst:                  ; volley: one of eight directions, 1 px/frame
  LDY $0B
  LDA M3_SparkXL,y
  STA $0498,x
  LDA M3_SparkXH,y
  STA $04B0,x
  LDA M3_SparkYL,y
  STA $04C8,x
  LDA M3_SparkYH,y
  STA $04E0,x
  RTS
MM3_SetMagnet:
  LDA #$00
  LDY #$02
  JMP MM3_Level
MM3_SetGemini:
  LDA $0A
  BNE .rise
  LDA #$00
  LDY #$03
  JMP MM3_Level
.rise:                           ; volley: forward and up, three angles
  LDY $0B
  LDA M3_GemYL,y
  STA $04C8,x
  LDA M3_GemYH,y
  STA $04E0,x
  LDA M3_GemXL,y
  PHA
  LDA M3_GemXH,y
  TAY
  PLA
  JMP MM3_Level
MM3_SetHard:
  LDA #$80
  LDY #$02
  JMP MM3_Level
MM3_SetTop:                      ; forward-up 1.5 px/frame each way for 24 frames; volley:
  LDA #24                        ; 4 / 2.75 / 1.75 px/frame, the fast ones rising shorter
  STA $0510,x
  LDA #$80
  LDY #$01
  STA $0D
  STY $0E
  LDA $0A
  BEQ +
  LDY $0B
  LDA M3_TopT,y
  STA $0510,x
  LDA M3_TopVL,y
  STA $0D
  LDA M3_TopVH,y
  STA $0E
+
  LDA $0D
  LDY $0E
  JSR MM3_Level
  LDA #$00                       ; y speed = -(the same)
  SEC
  SBC $0D
  STA $04C8,x
  LDA #$00
  SBC $0E
  STA $04E0,x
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
MM3_Flags:                       ; $0408: hurts Quote, not shootable; hitbox $0F small shot / $00 20x16
  db $8F,$80,$8F,$80,$8F,$8F,$80,$8F
MM3_SetLo:
  db MM3_SetNeedle,MM3_SetMagnet,MM3_SetGemini,MM3_SetTop,MM3_SetSnake,MM3_SetSpark,MM3_SetShadow,MM3_SetHard
MM3_SetHi:
  db MM3_SetNeedle>>8,MM3_SetMagnet>>8,MM3_SetGemini>>8,MM3_SetTop>>8,MM3_SetSnake>>8,MM3_SetSpark>>8,MM3_SetShadow>>8,MM3_SetHard>>8
MM3_TickLo:
  db MM3_TickMove,MM3_TickMagnet,MM3_TickGemini,MM3_TickTop,MM3_TickSnake,MM3_TickMove,MM3_TickMove,MM3_TickHard
MM3_TickHi:
  db MM3_TickMove>>8,MM3_TickMagnet>>8,MM3_TickGemini>>8,MM3_TickTop>>8,MM3_TickSnake>>8,MM3_TickMove>>8,MM3_TickMove>>8,MM3_TickHard>>8
M3_Sprites:                      ; sprites per frame (largest frame)
  db 1,4,1,4,2,4,9,2
M3_VolCount:
  db 2,3,3,3,2,8,2,2
M3_VolGap:                       ; frames between shots (0: all in one frame)
  db 10,18,0,0,16,0,0,28
; volley variants (8.8 px/frame), from the recorded MM3 fights
M3_GemXL:
  db $50,$B0,$D0
M3_GemXH:
  db $02,$02,$02
M3_GemYL:                        ; up: -2.06 / -2.44 / -2.81
  db $F0,$90,$30
M3_GemYH:
  db $FD,$FD,$FD
M3_TopVL:
  db $00,$C0,$C0
M3_TopVH:
  db $04,$02,$01
M3_TopT:
  db 10,16,22
M3_SparkXL:                      ; right, down-right, down, down-left, left, up-left, up, up-right
  db $00,$B8,$00,$48,$00,$48,$00,$B8
M3_SparkXH:
  db $01,$00,$00,$FF,$FF,$FF,$00,$00
M3_SparkYL:
  db $00,$B8,$00,$B8,$00,$48,$00,$48
M3_SparkYH:
  db $00,$00,$01,$00,$00,$FF,$FF,$FF
M3_ShadowDY:
  db $FF,$01

; ============================================== move turns (X = Doc Robot, slot 23) ==
; Script ops: 0 end | 1 n: stand n frames | 2 vy mode flags: jump at vy px/frame (mode 0
; toward Quote 1.5 px/frame, 1 straight up, 2 landing on Quote; flags 1 volley at the apex,
; 2 hang there until it is fired) | 3 speed frames mode anim: run at speed px/frame (mode 0
; toward Quote, 1 away from the nearer wall, 2 on as facing) until a wall or frames | 4 fire
; the volley, standing.
M3M_Start:
  LDY {DOC_PAT}
  LDA Doc_PartKind,y
  TAY
  LDA M3_ScriptAt,y
  STA {DM_PC}
  LDA #0
  STA {DM_PH}
  STA {DM_VN}
  CLC
  RTS

M3M_Frame:
  JSR M3M_Volley
  LDY {DM_PC}
  LDA M3_Script,y
  BNE +
  SEC                            ; 0: the turn is over
  RTS
+
  CMP #1
  BNE +
  JMP M3M_Wait
+
  CMP #2
  BNE +
  JMP M3M_Jump
+
  CMP #3
  BNE +
  JMP M3M_Run
+
  JMP M3M_FireOp

M3M_Next:                        ; A = this op's length
  CLC
  ADC {DM_PC}
  STA {DM_PC}
  LDA #0
  STA {DM_PH}
  CLC
  RTS

M3M_Wait:
  LDA {DM_PH}
  BNE +
  INC {DM_PH}
  LDA M3_Script+1,y
  STA {DM_T}
  LDA #$70
  JSR Doc_Anim
+
  JSR Doc_Fall
  DEC {DM_T}
  BNE M3M_Busy
  LDA #2
  JMP M3M_Next
M3M_Busy:
  CLC
  RTS

M3M_Jump:
  LDA {DM_PH}
  BNE .air
  INC {DM_PH}                    ; phase 1: rising
  LDA M3_Script+3,y
  STA {DM_FL}
  LDA #0
  STA $03D8,x
  STA $03A8,x
  STA $03C0,x
  LDA M3_Script+1,y
  STA $03F0,x
  JSR $F4DC
  JSR $F4F6
  LDA M3_Script+2,y
  BEQ .toward
  CMP #1
  BEQ .anim
  LDA M3_Script+1,y              ; 2: land on Quote: air time 8 vy frames (MM4 gravity 0.25)
  ASL
  ASL
  ASL
  STA $04
  JSR M3M_DxQuote
  LDY #0
-
  CMP $04
  BCC +
  SBC $04
  INY
  BNE -
+
  STA $05                        ; (remainder)
  TYA
  STA $03C0,x
  LDA $05
  LDX $04
  JSR MM3_Ratio                  ; remainder * 256 / air time
  LDX $EB
  STA $03A8,x
  JMP .anim
.toward:
  LDA #$80
  STA $03A8,x
  LDA #$01
  STA $03C0,x
.anim:
  LDA #$72
  JSR Doc_Anim
  CLC
  RTS
.air:
  CMP #1
  BNE .move
  LDA $03F0,x                    ; the apex: y speed turns downward
  BPL .move
  INC {DM_PH}                    ; phase 2: falling
  LDA {DM_FL}
  LSR
  BCC .move
  JSR M3M_StartVolley
  LDA #$73
  JSR Doc_Anim
.move:
  LDA {DM_FL}
  AND #2
  BEQ .go
  LDA {DM_PH}
  CMP #2
  BNE .go
  LDA {DM_VN}                    ; hanging at the apex until the volley is out
  BNE .busy
.go:
  LDY #$14
  JSR $F3ED                      ; Obj_MoveHorizontal (wall collision)
  JSR Doc_Fall                   ; MM4's gravity and floor -> C = 1 landed
  BCC .busy
  LDA {DM_PH}
  CMP #2
  BCC .busy
  LDA #0
  STA $03A8,x
  STA $03C0,x
  LDA #$70
  JSR Doc_Anim
  LDA #4
  JMP M3M_Next
.busy:
  CLC
  RTS

M3M_Run:
  LDA {DM_PH}
  BNE .run
  INC {DM_PH}
  LDA M3_Script+1,y
  STA $03C0,x
  LDA #0
  STA $03A8,x
  LDA M3_Script+2,y
  STA {DM_T}
  LDA M3_Script+4,y
  PHA
  LDA M3_Script+3,y
  BNE +
  JSR $F4DC                      ; 0: toward Quote
  JMP .face
+
  CMP #2
  BEQ .facing                    ; 2: on as facing
  LDA #1                         ; 1: away from the nearer wall
  LDY $0330,x
  BPL +
  LDA #2
+
  STA $0420,x
.face:
  JSR $F4F6
.facing:
  PLA
  JSR Doc_Anim
.run:
  LDY #$14
  JSR $F3ED
  BCS .done                      ; a wall
  JSR Doc_Fall
  DEC {DM_T}
  BNE .busy
.done:
  LDA #0
  STA $03C0,x
  LDA #5
  JMP M3M_Next
.busy:
  CLC
  RTS

M3M_FireOp:
  LDA {DM_PH}
  BNE +
  INC {DM_PH}
  LDA #12
  STA {DM_T}
  JSR M3M_StartVolley
  LDA #$73
  JSR Doc_Anim
+
  JSR Doc_Fall
  LDA {DM_VN}
  BNE .busy
  DEC {DM_T}
  BNE .busy
  LDA #$70
  JSR Doc_Anim
  LDA #1
  JMP M3M_Next
.busy:
  CLC
  RTS

M3M_StartVolley:
  JSR M3M_Kind
  LDA M3_VolCount,y
  STA {DM_VN}
  LDA #1
  STA {DM_VT}
  LDA #0
  STA {DM_VI}
  RTS
M3M_Kind:                        ; -> Y = the current pattern's MM3 kind
  LDY {DOC_PAT}
  LDA Doc_PartKind,y
  TAY
  RTS
M3M_Volley:                      ; the volley's due shots
  LDA {DM_VN}
  BEQ .rts
  DEC {DM_VT}
  BNE .rts
.shot:
  LDA #1
  STA $0A
  LDA {DM_VI}
  STA $0B
  JSR MM3_Fire
  LDX $EB
  INC {DM_VI}
  DEC {DM_VN}
  BEQ .rts
  JSR M3M_Kind
  LDA M3_VolGap,y
  STA {DM_VT}
  BEQ .shot                      ; gap 0: the whole volley in one frame
.rts:
  RTS
M3M_DxQuote:                     ; -> A = |Quote x - Doc Robot x|
  LDA $0330
  SEC
  SBC $0330,x
  BCS +
  EOR #$FF
  ADC #$01
+
  RTS

M3_ScriptAt:
  db M3S_Needle-M3_Script,M3S_Magnet-M3_Script,M3S_Gemini-M3_Script,M3S_Top-M3_Script
  db M3S_Snake-M3_Script,M3S_Spark-M3_Script,M3S_Shadow-M3_Script,M3S_Hard-M3_Script
M3_Script:
M3S_Needle:
  db 2,6,0,1, 1,18, 2,4,0,1, 1,18, 2,6,0,1, 1,16, 0
M3S_Magnet:
  db 2,3,0,0, 2,3,0,0, 2,7,1,3, 1,16, 0
M3S_Gemini:
  db 4, 1,18, 3,3,40,1,$71, 1,18, 4, 1,18, 3,3,40,2,$71, 1,18, 4, 1,16, 0
M3S_Top:
  db 4, 1,30, 3,4,80,1,$72, 1,16, 0
M3S_Snake:
  db 2,3,0,0, 2,6,0,0, 4, 1,16, 2,3,0,0, 0
M3S_Spark:
  db 2,5,1,3, 1,20, 2,5,0,3, 1,16, 0
M3S_Shadow:
  db 2,5,0,1, 1,18, 3,4,32,0,$73, 1,18, 2,5,0,1, 1,18, 3,4,32,0,$73, 1,8, 0
M3S_Hard:
  db 4, 1,8, 2,7,2,0, 1,30, 0
M3_End:
  warnpc $9C00                    ; $9C00+: the desert stage's animation (mario_desert.asm)
