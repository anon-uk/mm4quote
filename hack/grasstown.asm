; Grasstown integration. CSE2 ActNpc028 (flying Critter), 026 (bat), 104 (frog).
; Native terrain/collision, hurt/death/drop machinery; no native MM4 stage enemies.
incsrc ../hack/gen/grasstown_enemies.asm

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
Weed_Rain:
  LDA $0130                     ; native HUD enabled only in gameplay
  BPL .done
  LDA $22
  CMP #$01
  BNE .done
  LDA $F9
  CMP #$08
  BCS .done
  LDY #$00
.loop:
  CPX #$00
  BEQ .done
  LDA {QFR}
  ASL
  ASL
  CLC
  ADC Weed_RainY,y
  AND #$7F
  CLC
  ADC #$40                      ; y 64..191: leave HUD rows alone
  STA $0200,x
  LDA #$FF
  STA $0201,x
  LDA #$02                      ; stage palette 2, front of background
  STA $0202,x
  LDA Weed_RainX,y
  SEC
  SBC {QFR}
  STA $0203,x
  INX
  INX
  INX
  INX
  INY
  CPY #12
  BNE .loop
.done:
  RTS
Weed_RainX:
  db 12,44,76,108,140,172,204,236,28,92,156,220
Weed_RainY:
  db 0,19,38,57,76,95,114,5,45,81,109,27
  warnpc $9000

org $A000                       ; object AI, $A000 mapping
Weed_Init:
  LDA $22
  CMP #2
  BNE +
  JMP Plains_GroundInit
+
  LDA $0558,x
  CMP #$20
  BNE +
  JMP Weed_MannanInit
+
  CMP #$21
  BNE +
  JMP Weed_JellyInit
+
  CMP #$22
  BNE +
  JMP Weed_KulalaInit
+
  LDA #Weed_Tick
  STA $0588,x
  LDA #Weed_Tick>>8
  STA $05A0,x
  LDA $0558,x
  CMP #7
  LDA #$00
  ADC #$00                      ; initial anim 7 -> frog, otherwise flying Critter
  STA $0510,x
  LDA #$00
  STA $0480,x
  STA $03A8,x
  STA $03C0,x
  LDA #16
  STA $0468,x
  RTS

Weed_Tick:
  JSR $F4DC                     ; face Quote using native world coordinates
  JSR $F4F6
  LDA $0480,x
  BEQ .wait
  CMP #1
  BEQ .crouch
  JMP .air
.wait:
  LDA $0510,x
  BEQ +
  LDA #7
  BNE .idleanim
+
  LDA #1
.idleanim:
  CMP $0558,x
  BEQ +
  JSR $F446
+
  JSR Weed_Ground
  LDA $0468,x
  BEQ +
  DEC $0468,x
  RTS
+
  JSR $F6D7                     ; do not aggro through a different floor
  CMP #80
  BCC +
  RTS
+
  JSR $F6E6                     ; native unsigned horizontal distance
  LDY $0510,x
  BEQ .critterrange
  CMP #160                      ; frog's source awareness range
  BCC .frogroll
  RTS
.frogroll:
  LDA $05B8,x
  BNE .wake
  LDA $E4                       ; native RNG, roughly CS Random(0,50) at 60Hz
  AND #$3F
  CMP #2
  BEQ .wake
  RTS
.critterrange:
  CMP #96
  BCC .wake
  LDA $05B8,x                   ; react to a weapon hit too (CS shock)
  BNE .wake
  RTS
.wake:
  INC $0480,x
  LDA #10                       ; CS 8-frame warning at 50Hz -> 10 at 60Hz
  STA $0468,x
  LDA $0510,x
  BEQ +
  LDA #8
  JMP $F446
+
  LDA #2
  JMP $F446
.crouch:
  JSR Weed_Ground
  DEC $0468,x
  BEQ +
  RTS
+
  INC $0480,x
  LDA #$D5                      ; CS xm=$100 -> 0.4167 px/NES update
  STA $03A8,x
  LDA #$00
  STA $03C0,x
  STA $03D8,x
  LDA #$02                      ; flying Critter: 2px upward impulse (CS $4CC)
  LDY $0510,x
  BEQ +
  LDA #$AB                      ; frog: 1.667 px horizontally, 2.5 upward
  STA $03A8,x
  LDA #$01
  STA $03C0,x
  LDA #$80
  STA $03D8,x
  LDA #$02
+
  STA $03F0,x
  LDA $0510,x
  BEQ +
  LDA #9
  JMP $F446
+
  LDA #3
  JMP $F446
.air:
  LDA $0510,x
  BNE .fall
  LDA $0480,x
  CMP #3
  BEQ .hover
  CMP #4
  BEQ .fall
  LDA $03F0,x
  BPL .fall
  INC $0480,x
  LDA #120                      ; CS hover for 100 updates, scaled to 60Hz
  STA $0468,x
  LDA $0378,x
  STA $04C8,x
  LDA #4
  JSR $F446
.hover:
  DEC $0468,x
  BEQ .drop
  LDA $0378,x
  CMP $04C8,x
  BCC .down
  LDA $03D8,x
  CLC
  ADC #$0B
  STA $03D8,x
  LDA $03F0,x
  ADC #$00
  STA $03F0,x
  JMP .flymove
.down:
  LDA $03D8,x
  SEC
  SBC #$0B
  STA $03D8,x
  LDA $03F0,x
  SBC #$00
  STA $03F0,x
.flymove:
  JSR $F2B8                     ; integrate hover Y without gravity
  LDY #$22
  JSR $F3ED                     ; horizontal terrain collision
  RTS
.drop:
  LDA #4
  STA $0480,x
  LDA #3
  JSR $F446
.fall:
  JSR Weed_Ground
  BCC .return
  LDA $03F0,x
  BPL .return                   ; ceiling collision is not a landing
  LDA #$00
  STA $0480,x
  STA $03A8,x
  STA $03C0,x
  LDA #40
  STA $0468,x
.return:
  RTS

Weed_Ground:
  LDA $99
  PHA
  LDA #$16                      ; CS $40 gravity, 50Hz -> 60Hz
  LDY $0510,x
  BEQ +
  LDA #$2C                      ; frog gravity is twice Critter's
+
  STA $99
  LDY #$0E
  LDA $0510,x
  BEQ +
  LDY #$0A                      ; frog floor/ceiling at +/-16px
+
  JSR $F0F8
  PHP
  LDY #$22
  JSR $F3ED
  PLP
  PLA
  STA $99
  RTS

Weed_BatInit:
  LDA $22
  CMP #2
  BNE +
  JMP Plains_DiveInit
+
  LDA $0558,x
  CMP #$30
  BNE +
  JMP Weed_HangInit
+
  CMP #$32
  BNE +
  JMP Weed_MannanShotInit
+
  LDA #Weed_BatTick
  STA $0588,x
  LDA #Weed_BatTick>>8
  STA $05A0,x
  LDA $0330,x
  STA $0498,x
  LDA $0348,x
  STA $04B0,x
  LDA $0378,x
  STA $04C8,x
  LDA #$00
  STA $0480,x
  STA $0510,x
  STA $03D8,x
  STA $03F0,x
  STA $03A8,x                   ; slot reuse must not inherit an old object's X speed
  STA $03C0,x
  LDA #120
  STA $0468,x
  RTS
Weed_BatTick:
  JSR $F4DC
  JSR $F4F6
  LDA $0480,x
  BEQ .hover
  CMP #2
  BEQ .returnhome
  JMP .dive
.hover:
  INC $04E0,x
  LDA $04E0,x
  LSR
  LSR
  AND #$1F
  TAY
  LDA Weed_BatWave,y
  CLC
  ADC $04C8,x
  STA $0378,x
  TYA
  CLC
  ADC #8
  AND #$1F
  TAY
  LDA Weed_BatWave,y
  STA $00
  CLC
  ADC $0498,x
  STA $0330,x
  LDA $04B0,x
  LDY $00
  BPL +
  ADC #$FF
  JMP .page
+
  ADC #$00
.page:
  STA $0348,x
  LDA $0468,x
  BEQ +
  DEC $0468,x
  RTS
+
  JSR $F6E6
  CMP #8
  BCS .rts
  LDA $0378
  SEC
  SBC $0378,x
  BCC .rts
  CMP #96
  BCS .rts
  INC $0480,x
  LDA #$00
  STA $03D8,x
  STA $03F0,x
  LDA #6
  JMP $F446
.dive:
  JSR Weed_Ground
  BCC .rts
  LDA #2
  STA $0480,x
  LDA #144
  STA $0468,x
  LDA #5
  JMP $F446
.returnhome:
  LDA $0378,x
  CMP $04C8,x
  BCC .home
  BEQ .home
  DEC $0378,x                   ; recover gradually, never snap up from a landing
  RTS
.home:
  LDA #0
  STA $0480,x
  STA $04E0,x
.rts:
  RTS
Weed_BatWave:
  db 0,2,4,6,8,10,11,12,12,12,11,10,8,6,4,2
  db 0,$FE,$FC,$FA,$F8,$F6,$F5,$F4,$F4,$F4,$F5,$F6,$F8,$FA,$FC,$FE
Weed_CodeEnd:
  warnpc $B800
