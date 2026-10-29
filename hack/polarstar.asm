; Phase 4: the Mega Buster becomes the Polar Star (docs/PHASE4.md)
;
; * B press fires (no charge), at most 2 shots on screen, like Cave Story.
; * Up+B fires up (ground or air), Down+B fires down (air only).
; * Speed 6.67 px/f, lifetime 10/14/19 frames for Lv1/2/3 (64/96/128 px).
; * Damage: see weapons.asm (MM4's buster damage x Cave Story's 1/2/4).
; Shots are MM4's buster objects (type 2, deflected = type 3), drawn from
; Quote's sprite bank (anims $44-$49) and run by new AI in bank $27.

define QLV   $6005              ; Polar Star level - 1 (0..2), battery save RAM (save.asm)
define QAIM  $05D3              ; aim anim currently forced on Quote, or 0
define QSAVE $05D4              ; MM4's own anim to restore when aiming stops

; ---------------------------------------------------------------------------
; Bank $27 ($A000 window): 2 KB free after weapon 7's damage table
; ---------------------------------------------------------------------------
bank $27
org $B7C0

; Called with X=0 (player) from Weapon_FireBuster's trampoline.
Quote_Fire:
  JSR Quote_Trigger
  BCS .go                       ; B newly pressed (and the cooldown over)
.ret:
  RTS
.go:
  JSR Quote_SyncWeapon
  LDA #$00
  STA $00                       ; shots alive
  STA $01                       ; a free slot
  LDY #$03
.scan:
  LDA $0300,y
  BEQ .free
  INC $00
  BNE .next
.free:
  STY $01
.next:
  DEY
  BNE .scan
  LDA $00
  CMP #$02
  BCS .ret                      ; 2 shots already out
  LDY $01
  BEQ .ret

  LDA #$00                      ; $02 = direction bits, $03 = 1 if vertical
  STA $03
  LDA $30
  CMP #$02
  BCS .fwd                      ; only standing/walking/jumping can aim
  LDA $16
  AND #$08
  BEQ .notup
  LDA #$08
  BNE .vert
.notup:
  LDA $30
  BEQ .fwd                      ; down only in the air
  LDA $16
  AND #$04
  BEQ .fwd
  LDA #$04
.vert:
  INC $03
  BNE .dir
.fwd:
  LDA $31
.dir:
  STA $02

  LDA {QLV}                     ; anim $44 + level*2 + vertical
  ASL
  CLC
  ADC #$44
  ADC $03
  JSR $F452                     ; spawn at the player: position, flags, anim
  LDA $02
  STA $0420,y
  LDA #$02
  STA $0300,y
  LDA #$00
  STA $0408,y                   ; hit shape: buster pellet
  STA $03A8,y
  STA $03C0,y
  STA $03D8,y
  STA $03F0,y
  LDX {QLV}
  LDA Quote_ShotLife,x
  STA $0480,y
  LDA $03
  BNE .vspeed
  LDA #$AB
  STA $03A8,y
  LDA #$06
  STA $03C0,y
  BNE .pos
.vspeed:
  LDA #$AB
  STA $03D8,y
  LDA #$06
  STA $03F0,y
.pos:
  LDX #$00                      ; offset row: 0 fwd, 2 up, 4 down; +1 facing left
  LDA $03
  BEQ .side
  LDX #$02
  LDA $02
  CMP #$08
  BEQ .side
  LDX #$04
.side:
  LDA $31
  CMP #$01
  BEQ +
  INX
+
  LDA $0330,y
  CLC
  ADC Quote_ShotDX,x
  STA $0330,y
  LDA Quote_ShotDX,x
  BMI .left
  LDA $0348,y
  ADC #$00
  JMP .setx
.left:
  LDA $0348,y
  ADC #$FF
.setx:
  STA $0348,y
  LDA $0378,y
  CLC
  ADC Quote_ShotDY,x
  STA $0378,y
  LDX #$00
  LDA {QLV}
  CMP #$02
  LDA #$21                      ; MM4's buster sound
  BCC +
  LDA #$3D                      ; Lv3: MM4's full-charge sound
+
  JMP Sound_Play

; Type 2 AI: count down the lifetime, then move on whichever axis is set.
Quote_ShotAI:
  LDA $04F8,x                   ; EXP crystals are type 2 too (exp.asm)
  BEQ +
  JMP Quote_CrystalAI
+
  LDA $0558,x                   ; Cave Story weapons (weapons.asm), by anim
  CMP #$53
  BCC +
  CMP #$56
  BCS .snake
  LDA #$01                      ; -> Quote_FireballAI
  JMP Quote_Bank46
.snake:
  CMP #$59
  BCS .missile
  LDA #$05                      ; -> Quote_SnakeAI
  JSR Quote_Bank46
  LDA $0300,x
  BEQ .gone
  JMP $884B                     ; MM4's breakable-block check, as the Polar Star
.gone:
  RTS
.missile:
  CMP #$6A
  BCS .bubbler
  LDA #$07                      ; -> Quote_MissileAI (missiles, explosions, smoke)
  JMP Quote_Bank46
.bubbler:
  CMP #$6D
  BCC .bub
  CMP #$A1
  BCC +
  CMP #$A3
  BCC .bub
  CMP #$A8
  BCS .spur
  LDA #$0F                      ; -> Quote_BladeAI (blades, slashes)
  JSR Quote_Bank46
  JMP .blocks
.bub:
  LDA #$0D                      ; -> Quote_BubAI (bubbles, spines)
  JSR Quote_Bank46
.blocks:
  LDA $0558,x
  CMP #$A1
  BCC .gone2
  LDA $0300,x
  BEQ .gone2
  JMP $884B                     ; spines, blades, slashes break blocks (gBulTbl bbits 0x20)
.gone2:
  RTS
.spur:
  CMP #$AD
  BCC +
  CMP #$C1
  BCS +
  LDA #$11                      ; -> Quote_SpurAI (laser heads, the trail's parts)
  JSR Quote_Bank46
  JMP .blocks                   ; (the laser breaks blocks: bbits 0x40)
+
  DEC $0480,x
  BNE .live
  JMP Obj_Delete
.live:
  JSR $F413                     ; horizontal, by $0420 bits 0-1
  JSR $F434                     ; vertical, by $0420 bits 2-3
  JMP $884B                     ; MM4's breakable-block check (bank $3A)

Quote_ShotLife:
  db 10, 14, 19
; spawn offsets from Cave Story's Shoot.cpp, moved into MM4's player frame
; (CS's centre is 4px below MM4's player origin)
Quote_ShotDX:
  db 6, -6, 1, -1, 1, -1        ; fwd R/L, up R/L, down R/L
Quote_ShotDY:
  db 7, 7, -4, -4, 12, 12
Quote_Bank27End:
  warnpc $C000

; --- shots use the new AI (their sprite bank is set in gen/quote_gfx.asm) ---
bank $3A
org $8685                       ; type 2 AI pointer lo / hi / bank
  db Quote_ShotAI
org $8755
  db Quote_ShotAI>>8
org $85B5
  db $27

; ---------------------------------------------------------------------------
; Bank $3C: trampoline + aim poses (in the old buster body, $8D2F-$8DD3)
; ---------------------------------------------------------------------------
bank $3C
org $8CCC                       ; Weapon_FireBuster
  JMP Quote_FireTramp

org $8D2F
Quote_FireTramp:
  LDA $F6
  PHA
  LDA #$27
  STA $F6
  JSR Bank_Apply
  JSR Quote_Fire
  PLA
  STA $F6
  JMP Bank_Apply

; After every ground/air frame (end of Quote_ApplyX): Up shows the aim-up
; poses, Down in the air the aim-down pose. MM4's own anim is saved and put
; back when the button is released.
Quote_AimPose:
  LDA $16
  AND #$08
  BEQ .notup
  LDA $30
  BNE .airup
  LDA {QX_LO}
  ORA {QX_HI}
  BEQ +
  LDA #$41                      ; walking, aiming up
  BNE .want
+
  LDA #$40                      ; standing, aiming up
  BNE .want
.airup:
  LDA #$42
  BNE .want
.notup:
  LDA $30
  BEQ .none
  LDA $16
  AND #$04
  BEQ .none
  LDA #$43                      ; in the air, aiming down
.want:
  STA $00
  LDA {QAIM}
  BEQ .save
  CMP $0558
  BEQ .keep
.save:
  LDA $0558                     ; MM4 set its own anim since: remember it
  STA {QSAVE}
.keep:
  LDA $00
  STA {QAIM}
  CMP $0558
  BEQ .rts
  LDX #$00
  JMP Obj_SetAnim
.none:
  LDA {QAIM}
  BEQ .rts
  CMP $0558
  BNE .clear                    ; MM4 already changed the anim
  LDA {QSAVE}
  LDX #$00
  JSR Obj_SetAnim
.clear:
  LDA #$00
  STA {QAIM}
.rts:
  RTS
Quote_BusterEnd:
  warnpc $8DD4
