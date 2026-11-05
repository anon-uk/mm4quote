; Doc Robot (Mega Man 3), logical Skull slot7. Medley room banks73..7C, engine/AI7D,
; boss tiles/metadata51, Running Sky52. SRAM60B3 only: music bank selector.
; Doc Robot's $0408 flags: shootable + hurts Quote, hitbox $10 (24x24 half-extents in the
; $F9B4/$F9F4 tables: his 32x40 body; Mega Man's $01 was 19x16); E-tank: not shootable
define DOC_FLAGS $D0
define DOC_FLAGS_TANK $90
incsrc ../hack/gen/docrobot_stage.asm
incsrc ../hack/gen/docrobot_gfx.asm
incsrc ../hack/gen/music_running_sky.asm
incsrc ../hack/gen/docrobot_presentation.asm

; Add a stage7 case ahead of the existing Plains bank mapper. These30 bytes
; replace unreferenced vanilla inline-dispatch bytes, not live movement code.
bank $3E
org $C4B8
Doc_DataBank:
  LDA $F6
  CMP #$27
  BNE .native
  LDA $22
  CMP #7
  BNE .native
  LDA $2B
  AND #15
  CMP #10
  BCS .native
  CLC
  ADC #$73
  STA $F4
  RTS
.native:
  JMP Plains_DataBank
  warnpc $C4D7
org $C8E3
  db 8,4,0,1,16,8,0,1
; Render the requested screen's metatiles, including the first column of the
; next room which MM4 queues before advancing $2B. Collision probes retain
; the ordinary current-room mapper above.
org $D2D4
  JSR Doc_RenderBank
bank $3F
org $FF4E
  JSR Doc_DataBank
  NOP

; Unused sprite-bank entries D0-D2 and E0-FF. Ordinary AI types stop at CF;
; the existing DE/DF intro sprite entries at E0D8/E0D9 are preserved.
org $E0CA
Doc_RenderNative:
  JMP $FF37
org $E0DA
Doc_RenderBank:
  LDA $22
  CMP #7
  BNE Doc_RenderNative
  TYA
  CPY #17
  BNE +
  LDA #18                     ; single-screen corridor16, arena17
+
  LSR
  CLC
  ADC #$73
  STA $F4
  PHA
  LDA #7
  STA $8000
  PLA
  STA $8001
  RTS
  warnpc $E0FB

; Isolated entry from the established bank50 transition trampoline.
bank $50
org $8500
Doc_LoadFar:
  LDA $F6
  PHA
  LDA #$27                    ; Quote_BankY lives in the shared $A000 helper tail
  STA $F6                     ; initial graphics still has bank $30 mapped here
  JSR $FF37
  LDA #0
  LDY #$7D
  JSR Quote_BankY             ; restores bank $50 before returning
  PLA
  STA $F6
  JMP $FF37
Doc_Horizontal:
  JSR $FF37
  JSR $CEE1
  JSR $C369
  JSR Doc_LoadFar
  LDX #15
  LDA #15
-
  STA $0600,x
  DEX
  BPL -
  STA $0610
  LDA #$FF
  STA $18
  LDA #1
  STA $60B2
  JMP $C373
  warnpc $8800

bank $7D
org $8000
Doc_LoadScene:
  TXA
  PHA                         ; Quote_BankY's caller keeps its object index
  LDA $F6
  PHA
  LDA $FF
  AND #$FE                    ; sequential PPU writes, like native DA05
  STA $2000
  LDA $2B
  AND #15
  CMP #10
  BCC +
  LDA #0
+
  TAX
  LDA Doc_SceneLo,x
  STA $02
  LDA Doc_SceneHi,x
  STA $03
  LDY #0
.pal:
  LDA ($02),y
  STA $0618,y
  STA $0638,y
  INY
  CPY #8
  BNE .pal
.next:
  LDA ($02),y
  CMP #$FF
  BEQ .done
  STA $F6
  INY
  LDA ($02),y
  STA $04
  INY
  LDA ($02),y
  PHA
  AND #$20                    ; native descriptors address a 16 KB bank pair
  BEQ +
  INC $F6                     ; $A000 source belongs to the second 8 KB bank
+
  PLA
  AND #$1F
  ORA #$A0
  STA $01
  INY
  LDA $2002
  LDA ($02),y
  STA $2006
  LDA #0
  STA $2006
  STA $00
  INY
  STY $07
  JSR $FF37
  LDY #0
.copy:
  LDA ($00),y
  STA $2007
  INY
  CPY #16
  BNE .copy
  LDA $00
  CLC
  ADC #16
  STA $00
  BCC +
  INC $01
+
  DEC $04
  BEQ .copied
  LDA $01
  CMP #$C0
  BNE .tile
  LDA #$A0
  STA $01
  INC $F6
  JSR $FF37
.tile:
  LDY #0
  JMP .copy
.copied:
  LDY $07
  JMP .next
.done:
  LDA #$FF
  STA $18
  STA {QTILES}                ; room reload overwrote the streamed weapon page
  STA {QTWANT}
  LDA #0
  STA {QTPOS}
  PLA
  STA $F6
  JSR $FF37
  PLA
  TAX
  RTS
  warnpc $8580

; Native Skull map/boss identity remains71, including defeat/rewards/refights.
bank $3A
org $8624
  db $7D
org $86F4
  db Doc_Init
org $87C4
  db Doc_Init>>8
org $8484
  db 4
bank $49
org $9E71
  db 4
bank $3F
org $E06B
  db $51

; Dedicated formerly-unused regular actorCF for enemy buster and weapon shots.
; Types used by Misery and stage enemies are deliberately left untouched.
bank $3A
org $8682
  db $7D
org $8752
  db Doc_ShotInit
org $8822
  db Doc_ShotInit>>8
org $84E2
  db 3
org $85B2
  db 0
bank $49
org $9ECF
  db 3
bank $20
org $B7CF
  db 0
bank $3F
org $E0C9
  db $51

bank $7D
org $8800
  JMP Doc_LoadScene
org $A900
Doc_Init:
  LDA #0
  STA $60B5                    ; armour's carried half point (Doc_HealGuard)
  LDA #Doc_Tick
  STA $0588,x
  LDA #Doc_Tick>>8
  STA $05A0,x
  LDA $0378,x
  STA $04B0,x                  ; original arena floor/root
  LDA #0
  STA $0480,x
  STA $04C8,x                  ; attack index0 buster,1..8 Robot Master weapons
  STA $04F8,x
  STA $0498,x                  ; E-tank unused, once per fight
  STA $0510,x                  ; phase-two latch survives E-tank recovery
  STA $04E0,x
  STA $03D8,x
  STA $03F0,x
  STA $0360,x
  LDA #54
  STA $0468,x
  LDA #{DOC_FLAGS}
  STA $0408,x
  LDA #1
  JMP Doc_Anim
Doc_Tick:
  LDA $04F8,x
  BNE .active
  LDA $BF
  AND #31
  CMP #31
  BEQ +
  RTS
+
  INC $04F8,x
.active:
  LDA $0450,x
  CMP #16
  BCS +
  LDA #1
  STA $0510,x
+
  LDA $0480,x
  CMP #5
  BNE +
  JMP Doc_Heal
+
  LDA $0498,x
  BNE .normal
  LDA $0450,x
  CMP #5
  BCS .normal
  LDA #1
  STA $0498,x
  LDA #5
  STA $0480,x
  LDA #60
  STA $0468,x
  JMP Doc_Heal
.normal:
  JSR Doc_Jump               ; airborne motion survives attack/state changes
  LDA $0480,x
  CMP #4
  BNE +
  JMP Doc_Slide
+
  LDA $0480,x
  BEQ Doc_Run
  CMP #1
  BNE +
  JMP Doc_Tell
+
  CMP #2
  BNE +
  JMP Doc_Attack
+
  JMP Doc_Recover
Doc_Run:
  ; Reposition into a firing band, never pursue into contact range.
  LDA #{DOC_FLAGS}
  STA $0408,x
  JSR Doc_Spacing
  DEC $0468,x
  BEQ .tell
  RTS
.tell:
  JSR $F4DC
  JSR $F4F6                  ; lock heading before the advertised attack
  LDA #1
  STA $0480,x
  LDA #24
  STA $0468,x
  LDA #4
  JMP Doc_Anim
Doc_Spacing:
  JSR $F4DC
  LDA $0330,x
  SEC
  SBC $0330
  BCS +
  EOR #$FF
  CLC
  ADC #1
+
  CMP #80
  BCC .retreat
  CMP #144
  BCS .walk
  LDA #1
  JMP Doc_Anim
.retreat:
  LDA $0420,x
  EOR #3
  STA $0420,x
.walk:
  JSR $F4F6
  LDA #1
  STA $03C0,x
  LDA #$4C
  STA $03A8,x
  JSR Doc_MoveX
  LDA #2
  JMP Doc_Anim
Doc_Tell:
  LDA #{DOC_FLAGS}
  STA $0408,x
  ; Stand still throughout the wind-up; direction is already committed.
  DEC $0468,x
  BEQ .attack
  RTS
.attack:
  LDA #2
  STA $0480,x
  LDA #72
  STA $0468,x
  LDA #0
  STA $04E0,x
  LDA $04C8,x
  CMP #1                    ; Bright: hop, then a spaced volley
  BEQ .jump
  CMP #4                    ; Pharaoh: jump-and-shoot
  BEQ .jump
  CMP #5                    ; Ring: high hop, then a short committed run
  BNE .ready
.jump:
  LDA #3
  JSR Doc_Anim
  LDA #$00
  STA $03D8,x
  LDA #5
  STA $03F0,x
  LDA $04C8,x
  CMP #5
  BNE .ready
  INC $03F0,x               ; Ring's higher jump
.ready:
  RTS
Doc_Attack:
  LDA #4
  LDY $03F0,x
  BNE .airPose
  LDY $03D8,x
  BEQ .pose
.airPose:
  LDA #3
.pose:
  JSR Doc_Anim
  ; Every weapon stays damageable: an invisible immunity phase is unfair.
  LDA #{DOC_FLAGS}
  STA $0408,x
  JSR Doc_ProfileMotion
.fire:
  LDA $0468,x
  CMP #72
  BEQ .spawn
  CMP #48
  BEQ .spawn
  CMP #24
  BNE .advance
  LDA $04C8,x
  BEQ .charged
  CMP #4
  BNE .spawn
  JMP .advance                 ; Pharaoh charges one larger shot after two small ones
.charged:
  LDA #1
  STA $04E0,x
.spawn:
  JSR Doc_Fire
.advance:
  DEC $0468,x
  BEQ .recover
  RTS
.recover:
  LDA #{DOC_FLAGS}
  STA $0408,x
  LDA #3
  STA $0480,x
  LDA #30
  STA $0468,x
  LDA #1
  JSR Doc_Anim
  RTS
Doc_Recover:
  DEC $0468,x
  BEQ .next
  RTS
.next:
  INC $04C8,x
  LDA $04C8,x
  CMP #9
  BCC +
  LDA #0
  STA $04C8,x
+
  LDA #0
  STA $0480,x
  LDA #54
  STA $0468,x
  RTS
Doc_Heal:
  LDA #{DOC_FLAGS_TANK}          ; visible, not shootable while using the tank
  STA $0408,x
  JSR Doc_Jump               ; finish a jump before the drinking pose
  LDA $0378,x
  CMP $04B0,x
  BEQ .drink
  LDA #3
  JMP Doc_Anim
.drink:
  LDA #14
  JSR Doc_Anim
  LDA $0468,x
  AND #1
  BNE .timer
  LDA $0450,x
  CMP #31
  BCS .timer
  INC $0450,x
  LDA $0450,x
  STA $BF
  AND #3
  BNE .timer
  LDA #$29                    ; native energy refill
  JSR Sound_Play
.timer:
  DEC $0468,x
  BNE .done
  LDA #31
  STA $0450,x
  STA $BF
  LDA #{DOC_FLAGS}
  STA $0408,x
  LDA #3
  STA $0480,x
  LDA #45
  STA $0468,x
  LDA #1
  JMP Doc_Anim
.done:
  RTS
Doc_ProfileMotion:
  LDA $04C8,x
  CMP #1
  BNE +
  JMP .hop
+
  CMP #2
  BNE +
  JMP .toad
+
  CMP #3
  BNE +
  JMP .drill
+
  CMP #4
  BNE +
  JMP .hop
+
  CMP #5
  BNE +
  JMP .ring
+
  CMP #7
  BNE +
  JMP .dive
+
  CMP #8
  BNE +
  JMP .skull
+
  RTS                        ; buster / Dust: hold ground and fire
.hop:
  LDA $0378,x
  CMP $04B0,x
  BNE +
  JMP .done
+
  LDA #1
  STA $03C0,x
  LDA #$00
  STA $03A8,x
  JMP Doc_MoveX
.toad:
  LDA $0468,x
  CMP #36
  BCS +
  JMP .hop
+
  LDA $0378,x
  CMP $04B0,x
  BNE .hop
  LDA $14                    ; native Toad reacts to a new player B press
  AND #$40
  BNE +
  JMP .done
+
  LDA #6
  STA $03F0,x
  LDA #0
  STA $03D8,x
  RTS
.drill:
  LDA $0468,x
  CMP #56
  BCS .rush
  CMP #48
  BCC +
  JMP .done
+
  CMP #32
  BCS .rush
  CMP #24
  BCC +
  JMP .done
+
  CMP #8
  BCS +
  JMP .done
+
.rush:
  LDA #2
  STA $03C0,x
  LDA #0
  STA $03A8,x
  LDA #2
  JSR Doc_Anim
  JMP Doc_MoveX
.ring:
  LDA $0468,x
  CMP #24
  BCC +
  JMP .hop
+
  JMP .rush
.dive:
  LDA $0468,x
  CMP #72
  BEQ .aim
  CMP #48
  BEQ .aim
  CMP #24
  BNE .charge
.aim:
  JSR $F4DC
  JSR $F4F6                  ; aim once per charge, never track during it
.charge:
  LDA $0468,x
  SEC
.loop:
  SBC #24
  BCS .loop
  ADC #24
  CMP #12
  BCS +
  JMP .done
+
  LDA #3
  STA $03C0,x
  LDA #0
  STA $03A8,x
  LDA #5
  JSR Doc_Anim
  JMP Doc_MoveX
.skull:
  LDA $0468,x
  CMP #36
  BCC +
  JMP .done                  ; wait and fire, then counter-advance
+
  CMP #18
  BCS +
  JMP .done
+
  JMP .rush
.done:
  RTS
Doc_Slide:
  ; Same speed and duration as Player_StartSlide ($3C8156).
  ; Facing is locked for the slide, as with held directional input.
  LDA #2
  STA $03C0,x
  LDA #$80
  STA $03A8,x
  JSR Doc_MoveX
  DEC $0468,x
  BNE .done
  LDA #0
  STA $0480,x
  LDA #23                     ; resume after the slide trigger, then attack
  STA $0468,x
.done:
  RTS
Doc_MoveX:
  LDA $0420,x
  AND #1
  BEQ .left
  JSR $F22D                   ; native fractional X integration
  JMP .clamp
.left:
  JSR $F24B
.clamp:
  LDA $0330,x
  CMP #232
  BCC +
  LDA #232
  BNE .set
+
  CMP #24
  BCS .done
  LDA #24
.set:
  STA $0330,x
  LDA #0
  STA $0318,x
.done:
  RTS
Doc_Jump:
  LDA $03F0,x
  ORA $03D8,x
  BNE .air
  LDA $0378,x
  CMP $04B0,x
  BNE .air
  RTS
.air:
  LDA $0360,x
  SEC
  SBC $03D8,x
  STA $0360,x
  LDA $0378,x
  SBC $03F0,x
  STA $0378,x
  LDA $03D8,x
  SEC
  SBC #$40                    ; native player gravity $00.40
  STA $03D8,x
  LDA $03F0,x
  SBC #0
  STA $03F0,x
  BPL .done
  LDA $0378,x
  CMP $04B0,x
  BCC .done
  LDA $04B0,x
  STA $0378,x
  LDA #0
  STA $03F0,x
  STA $03D8,x
  STA $0360,x
  LDA #$23                    ; native player landing
  JSR Sound_Play
.done:
  RTS
Doc_Fire:
  ; Phase two starts at half of the native 31 HP bar, rounded down.
  LDA $BF
  AND #31
  BEQ .done
  CMP #16
  BCS .phase
  LDA #1
  STA $0510,x
.phase:
  LDA $0510,x
  BEQ .single
  LDA $04C8,x
  PHA
  ; Convert buster to a boss weapon; pair opposite entries in the roster.
  BNE +
  LDA #1
+
  STA $04C8,x
  JSR Doc_Spawn
  LDA $04C8,x
  CLC
  ADC #3
  AND #7
  CLC
  ADC #1
  STA $04C8,x
  JSR Doc_Spawn
  PLA
  STA $04C8,x
.done:
  RTS
.single:
  JMP Doc_Spawn
Doc_Spawn:
  JSR $FB6C
  BCS .done
  LDA #10
  JSR $F452
  LDA #$CF
  STA $0300,y
  LDA #$90
  STA $0528,y
  LDA #$81
  STA $0408,y
  LDA $04C8,x
  STA $0510,y
  LDA $04E0,x
  STA $04E0,y
  LDA $0420,x
  STA $0420,y
  LDA $0330,x
  PHA
  LDA $0420,x
  AND #1
  BEQ .muzzleLeft
  PLA
  CLC
  ADC #12
  JMP .muzzle
.muzzleLeft:
  PLA
  SEC
  SBC #12
.muzzle:
  STA $0330,y
  LDA $0378,x
  SEC
  SBC #6
  STA $0378,y
  LDA #120
  STA $0468,y
  JSR Doc_ShotSfx
.done:
  RTS
Doc_ShotSfx:
  LDY $04C8,x
  LDA Doc_WeaponSfx,y
  CPY #0
  BNE .play
  LDY $04E0,x
  BEQ .play
  LDA #$3D                    ; fully charged native buster
.play:
  CMP #0
  BEQ .done                   ; native Rain Flush launch is silent
  JSR Sound_Play
.done:
  RTS
Doc_WeaponSfx:
  db $21,$21,$00,$21,$1B,$19,$1A,$21,$17
Doc_ShotInit:
  LDA #Doc_ShotTick
  STA $0588,x
  LDA #Doc_ShotTick>>8
  STA $05A0,x
  LDA #0
  STA $0480,x
  STA $04C8,x
  LDA #4
  STA $03C0,x
  LDA #$33                    ; native buster speed $04.33
  STA $03A8,x
  LDA #0
  STA $0318,x
  LDA #10
  LDY $0510,x
  BNE .pose
  LDY $04E0,x
  BEQ .pose
  LDA #13                     ; original charged buster animation
.pose:
  JMP Doc_Anim
Doc_ShotTick:
  DEC $0468,x
  BNE +
  JMP $DC00
+
  LDA $0510,x
  BNE +
  JMP Doc_BusterStep
+
  CMP #1
  BEQ .bright
  CMP #2
  BEQ .rain
  CMP #5
  BEQ .ring
  CMP #6
  BEQ .dust
  CMP #7
  BEQ .dive
  JMP .straight
.bright:
  ; Flash Stopper adaptation: a slow expanding shot, not an unavoidable full
  ; screen freeze of Quote. Collision/hurt remains the normal engine contract.
  LDA #11
  JSR Doc_Anim
  JMP .straight
.rain:
  LDA #11
  JSR Doc_Anim
  LDA $0480,x
  BNE .fall
  LDA $0330
  STA $0330,x
  LDA $0348
  STA $0348,x
  LDA #64
  STA $0378,x
  INC $0480,x
.fall:
  LDA $0468,x
  CMP #102                    ; 18-frame warning; no continued tracking
  BCS .done
  LDA $0378,x
  CLC
  ADC #3
  STA $0378,x
  CMP #216
  BCC .done
  JMP $DC00
.ring:
  LDA $0468,x
  CMP #85
  BNE .straight
  LDA $0420,x
  EOR #3                      ; facing is 1/right or 2/left
  STA $0420,x
  JMP .straight
.dust:
  LDA #12
  JSR Doc_Anim
  LDA $0468,x
  CMP #90
  BNE .straight
  ; Scrap burst becomes two perpendicular fragments at the impact point.
  LDA #1
  STA $04C8,x
  JMP .straight
.dive:
  LDA $0468,x
  AND #7
  BNE .straight
  JSR $F4DC
  JSR $F4F6
  LDA $0378,x
  CMP $0378
  BEQ .straight
  BCC .down
  DEC $0378,x
  JMP .straight
.down:
  INC $0378,x
.straight:
  LDA $0420,x
  AND #1
  BEQ .left
  LDA $0330,x
  CLC
  ADC #3
  STA $0330,x
  BCS .kill
  JMP .vertical
.left:
  LDA $0330,x
  SEC
  SBC #3
  STA $0330,x
  BCC .kill
.vertical:
  LDA $04C8,x
  BEQ .done
  INC $0378,x
.done:
  RTS
.kill:
  JMP $DC00
Doc_BusterStep:
  LDA $0420,x
  AND #1
  BEQ .left
  JSR $F22D
  LDA $0330,x
  CMP #244
  BCS .kill
  RTS
.left:
  JSR $F24B
  LDA $0330,x
  CMP #12
  BCC .kill
  RTS
.kill:
  JMP $DC00
; Keep native animation timers running when the requested pose is unchanged.
Doc_Anim:
  CMP $0558,x
  BEQ .done
  JMP $F446
.done:
  RTS
Doc_CodeEnd:
  warnpc $B580

; Every weapon passes through this bank46 damage calculation. Preserve X/Y;
; cap only the first lethal hit, so the AI gets a turn to consume its E-tank.
bank $46
org Quote_BladeEnd
Doc_HealGuard:
  LDA $22
  CMP #7
  BNE .done
  LDA $0300,x
  CMP #$71
  BNE .done
  ; Armour (user: "he should have a lot of HP"; MM4's bar holds 31): every hit does half,
  ; the odd half point carried to the next hit ($60B5), so Doc Robot takes twice the
  ; damage of a normal boss, before his E-tank refill.
  LDA $12
  CLC
  ADC $60B5
  ROR                           ; (damage + carry) / 2, 9-bit
  STA $12
  LDA #0
  ROL
  STA $60B5
  LDA $0480,x
  CMP #5
  BEQ .immune
  LDA $0498,x
  BNE .done
  LDA $0450,x
  CMP $12
  BCC .cap
  BEQ .cap
.done:
  RTS
.cap:
  LDA $0450,x
  BEQ .immune
  SEC
  SBC #1
  STA $12
  RTS
.immune:
  LDA #0
  STA $12
  RTS
  warnpc $A000
