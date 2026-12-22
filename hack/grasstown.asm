; Grasstown integration. CSE2 ActNpc028 (flying Critter), 026 (bat), 104 (frog).
; Native terrain/collision, hurt/death/drop machinery; no native MM4 stage enemies.
incsrc ../hack/gen/grasstown_enemies.asm

; Cave Story species (grasstown_roster.asm CS_Init) and their per-slot state in battery
; RAM $7D00-$7E97 (24 slots per array; unused before: MM3's Doc stages use $7900-$7CFF).
define SP_CRITTER 0
define SP_BAT     1
define SP_HANG    2
define SP_JELLY   3
define SP_KULALA  4
define SP_MANNAN  5
define SP_SHOT    6
define SP_FROG    7
define CS_XL  $7D00             ; xm: signed 8.8 NES px/frame (CS xm * 5/12)
define CS_XH  $7D18
define CS_YL  $7D30             ; ym: + = down, as in Cave Story
define CS_YH  $7D48
define CS_TX  $7D60             ; tgt_x (x, page)
define CS_TXP $7D78
define CS_TY  $7D90             ; tgt_y
define CS_C1  $7DA8             ; count1
define CS_AW  $7DC0             ; ani_wait
define CS_AN  $7DD8             ; ani_no
define CS_DIR $7DF0             ; direct: 0 left, 2 right
define CS_SHK $7E08             ; shock (NES frames left)
define CS_HP  $7E20             ; HP last frame (a drop = a hit = shock)
define CS_FLG $7E38             ; collision flags of the last move: 1 left wall, 2 ceiling, 4 right wall, 8 floor
define CS_C2  $7E50             ; count2
define CS_SP  $7E68             ; species
define CS_RNG $7E80             ; (2 bytes) random state

bank $3E
org $C86C                       ; stage-1 player priority, used by native player states
  db $00                        ; was $20 (behind BG for vanilla's rain tiles)
org $CFA1                       ; stage-1 room-specific priority cutoff (not water physics)
  fill $10,$00                  ; native value 1 puts every sprite behind opaque BG

bank $38                        ; previously empty map IDs: Critter, bat, frog
org $8208                       ; $817F+$89: ordinary world-object flags
  db $90
org $820C                       ; $817F+$8D
  db $90
org $820E                       ; $817F+$8F
  db $90
org $8298                       ; $820F+$89: object type
  db $7A
org $829C
  db $7B
org $829E
  db $7A
org $8328                       ; $829F+$89: hurt/shootable, small hitbox
  db $C1
org $832C
  db $C1
org $832E
  db $CB                        ; frog's 32px body: native 18x24 damage box
org $83B8                       ; $832F+$89: initial animation selects species
  db $01
org $83BC
  db $05
org $83BE
  db $07
org $8448                       ; $83BF+$89: HP
  db $05                        ; CSE2 npc.tbl: Flying Critter
org $844C
  db $04                        ; flying bat
org $844E
  db $0A                        ; frog
org $84D8                       ; $844F+$89: X-speed preset (AI sets it explicitly)
  db $00
org $84DC
  db $00
org $84DE
  db $00

bank $3A
org $862D                       ; AI bank $85B3+$7A
  db $5C,$5C
org $86FD                       ; AI entry lo $8683+$7A
  db Weed_Init,Weed_BatInit
org $87CD
  db Weed_Init>>8,Weed_BatInit>>8
org $855D                       ; ordinary explosion, never native boss death
  db $00,$00
org $848D
  db $02,$02
bank $49
org $9E7A
  db $02,$02
bank $20
org $B77A                       ; shared weapon collision/damage table
  db $01,$01
bank $3F
org $E074                       ; sprite bank by type
  db $5D,$5D

bank $5C
org $8800                       ; Quote_BankY dispatch, $8000 mapping
  JMP Weed_Rain
Weed_Rain:                      ; the rain is now in the background (grasstown_fx.asm)
  RTS
  warnpc $9000

org $A000                       ; object AI, $A000 mapping
; Grasstown's Cave Story enemies (user, 2026-12-18: "exact to cave story"): the AI is in
; grasstown_roster.asm (CS_*), ported from CSE2's ActNpc026/028/031/035/094/095/103/104.
; Type $7A: initial anim $20 Mannan, $21 Jelly, $22 Kulala, 7 frog, else Flying Critter.
; Type $7B: $30 hanging bat, $32 Mannan shot, else bat. Stage 2 (Plains) reuses the
; types with its own code (shovel_stage_enemies.asm).
Weed_Init:
  LDA $22
  CMP #12
  BCC +
  JMP Egg_Actor
+
  CMP #2
  BNE +
  JMP Plains_GroundInit
+
  LDA $0558,x
  LDY #{SP_MANNAN}
  CMP #$20
  BEQ .go
  LDY #{SP_JELLY}
  CMP #$21
  BEQ .go
  LDY #{SP_KULALA}
  CMP #$22
  BEQ .go
  LDY #{SP_FROG}
  CMP #7
  BEQ .go
  LDY #{SP_CRITTER}
.go:
  JMP CS_Init
Weed_BatInit:
  LDA $22
  CMP #2
  BNE +
  JMP Plains_DiveInit
+
  LDA $0558,x
  LDY #{SP_HANG}
  CMP #$30
  BEQ .go
  LDY #{SP_SHOT}
  CMP #$32
  BEQ .go
  LDY #{SP_BAT}
.go:
  JMP CS_Init
Weed_BatWave:
  db 0,2,4,6,8,10,11,12,12,12,11,10,8,6,4,2
  db 0,$FE,$FC,$FA,$F8,$F6,$F5,$F4,$F4,$F4,$F5,$F6,$F8,$FA,$FC,$FE
Weed_CodeEnd:
  warnpc $B800
