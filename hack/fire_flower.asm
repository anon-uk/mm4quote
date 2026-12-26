; Mario's Fire Flower: the shot (object type $0C; slot 11, see the head of weapons_mm.asm). In bank $78 until 2026-12-26, which is full.
bank $3A
org $85B3+$0C
  db $8A
bank $8A
org $A000
; X = the shot. MM4 has set anim, direction ($0420: 1 right / 2 left, +8 up / +4 down)
; and its own straight-line speeds.
Fb_Init:
  LDA #$00
  STA $0468,x                   ; walls hit in a row
  LDA $0558,x
  SEC
  SBC #$46                      ; $47/$48/$49 -> 1/2/3
  BEQ .one
  CMP #$04
  BCC +
.one:
  LDA #$01
+
  CMP #$03
  BNE +
  LDA #$01                      ; full charge: MM4 already triples anim $49's damage
+
  STA $0450,x                   ; damage multiplier (shots never use HP)
  LDA $0558,x
  CMP #$48
  BCC +
  JSR Weapon_SpendAmmo          ; charged: one more unit than MM4 spends
+
  LDA #{FB_LIFE}
  STA $0480,x
  LDA #$AB                      ; 1.67 px/frame, Quote's fireball
  STA $03A8,x
  LDA #$01
  STA $03C0,x
  LDA #$00
  STA $03D8,x
  STA $03F0,x                   ; forward: starts level, then falls
  LDA $0420,x
  AND #$08
  BEQ +
  LDA #$80                      ; Up: thrown up at 2.5 px/frame
  STA $03D8,x
  LDA #$02
  STA $03F0,x
+
  LDA $0420,x
  AND #$04
  BEQ +
  LDA #$00                      ; Down: thrown down at 2 px/frame
  STA $03D8,x
  LDA #$FE
  STA $03F0,x
+
  LDA $0420,x
  AND #$03
  STA $0420,x                   ; vertical motion by speed from now on
  LDA #Fb_AI
  STA $0588,x
  LDA #Fb_AI>>8
  STA $05A0,x
Fb_AI:
  DEC $0480,x
  BNE +
.gone:
  JMP Obj_Delete
+
  LDA $0480,x                   ; off the screen: gone (it kept one of the three shots busy; user, 2026-12-26)
  CMP #{FB_LIFE}-2
  BCS +
  LDA $0528,x
  BPL .gone
+
  LDY #$2A                      ; Pharaoh Shot's probe sets
  JSR Obj_MoveVertical          ; gravity; C set = landed while falling
  BCC +
  LDA #$00
  STA $03D8,x
  LDA #{FB_BOUNCE}
  STA $03F0,x
+
  LDY #$30
  JSR Obj_MoveHorizontal        ; C set = wall
  BCS +
  LDA #$00
  STA $0468,x
  RTS
+
  INC $0468,x                   ; a wall twice running: wedged in, gone (it hung there for the rest of its 2 s)
  LDA $0468,x
  CMP #$02
  BCS .gone
  LDA $0420,x
  EOR #$03
  STA $0420,x
  LDA $0528,x
  EOR #$40
  STA $0528,x
  RTS
Fb_End:
  warnpc $A200
