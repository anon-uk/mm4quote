; Slot 6 and Wire are mutually exclusive. Use the same world coordinates,
; terrain probes, damage queue and OAM hook. 8 riding, 9 parked, 10 diving,
; 11 exploding. Only state 8 bypasses enemy contact, never terrain damage.
define B_SECONDS $7FC7
define B_FRAMES  $7FC8
define B_GRACE   $7FCB
define B_LIFT    $7FD6
define B_DRAIN   $7FDA
define B_LOCK    $7FC6

bank $3C
org $8F17
  RTS                          ; replace the vanilla three floating platforms
bank $3A
org $81C6
  JSR Balloon_Contact
bank $3E
org $DEE6                      ; between relocated HUD entries
Balloon_Contact:
  LDA {W_STATE}
  CMP #8
  BEQ +
  JMP $81CC
+
  RTS
  warnpc $DEF2

bank $46
org $8000
Balloon_Tick:
  LDA $A0
  CMP #6
  BNE .reset
  LDA {W_STATE}
  BEQ .summon
  CMP #11
  BNE +
  DEC {B_FRAMES}
  BEQ .reset
  RTS
+
  CMP #10
  BNE +
  JMP Balloon_Dive
+
  CMP #9
  BNE +
  LDA {B_GRACE}
  BNE +
  LDA $14
  AND #$40
  BNE .summon
+
  JSR Balloon_Platform
  JMP Balloon_Clock
.reset:
  JMP Wire_Reset
.summon:
  LDA $30
  CMP #2
  BCS .done
  LDA $14
  AND #$40
  BEQ .done
  LDA $B6
  AND #31
  BEQ .done
  LDA {W_STATE}                ; replacing a parked balloon keeps partial drain
  BNE +
  LDA #120
  STA {B_DRAIN}
+
  LDA $2B
  STA {W_ROOM}
  LDA #$FF
  STA {W_SLOT}
  LDA #8
  STA {W_STATE}
  STA {B_SECONDS}
  LDA #60
  STA {B_FRAMES}
  LDA #16
  STA {B_LIFT}
  LDA #0
  STA {B_LOCK}
  STA {B_GRACE}
  STA {W_DX}
  STA {W_DY}
  JSR Balloon_Follow
  LDA #{W_FETCH_SFX}
  JMP Sound_Play
.done:
  RTS

Balloon_Follow:
  JSR Wire_Player
  CLC
  ADC #20                      ; deck at player's feet, center eight below
  STA {W_Y}
  RTS

Balloon_Platform:
  LDA {W_STATE}
  CMP #8
  BEQ .aboard
  LDA {B_LOCK}
  BEQ +
  DEC {B_LOCK}
  RTS
+
  ; Land from above. A stationary platform keeps its world X on scroll.
  LDA $30
  CMP #1
  BNE .done
  LDA $03F0
  BEQ +
  BPL .done
+
  LDA $0378
  CLC
  ADC #22
  SEC
  SBC {W_Y}
  CMP #10
  BCS .done
  LDA $0330
  SEC
  SBC {W_X}
  TAY
  LDA $0348
  SBC {W_PAGE}
  STA $00
  TYA
  CLC
  ADC #14
  TAY
  LDA $00
  ADC #0
  BNE .done
  CPY #29
  BCS .done
  LDA {W_Y}
  SEC
  SBC #20
  STA $0378
  LDA #8
  STA {W_STATE}
  LDA #{W_LATCH_SFX}
  JSR Sound_Play
.aboard:
  LDA $30
  CMP #2
  BCS .park
  LDA $14
  BMI .jump
  AND #$40
  BEQ +
  LDA {B_GRACE}
  BNE +
  JSR Balloon_Arm
  INC {B_GRACE}                 ; Clock runs again on this tick
+
  JMP Balloon_Fly
.jump:
  JSR Wire_JumpOff
.park:
  LDA #9
  STA {W_STATE}
  LDA #10
  STA {B_LOCK}
  LDA #0
  STA {B_LIFT}
.done:
  RTS

Balloon_Fly:
  ; MM4 moves X and checks walls before this hook. Track direction for
  ; ballistic drift. Once armed, keep the launch heading through grace.
  LDA {B_GRACE}
  BNE .vertical
  LDA $16
  AND #3
  TAY
  LDA Balloon_Drift,y
  STA {W_DX}
.vertical:
  LDA #1
  STA $30
  STA $0498
  LDA #0
  STA $03D8
  LDA {B_LIFT}
  BEQ .steer
  DEC {B_LIFT}
  JMP .up
.steer:
  LDA $16
  AND #8
  BNE .up
  LDA $16
  AND #4
  BEQ .hover
  JSR Wire_Player
  CLC
  ADC #36                      ; next bottom edge, leave spikes to MM4
  BCS .hover
  CMP #240
  BCS .hover
  STA {W_Y}
  JSR Wire_Solid
  BNE .hover
  LDA #$FE
  BNE .set
.up:
  LDA $0378
  CMP #17
  BCC .hover
  LDA #2
  BNE .set
.hover:
  LDA #0
.set:
  STA $03F0
  JMP Balloon_Follow
Balloon_Drift:
  db 0,2,-2,0

Balloon_Clock:
  LDA {W_STATE}
  CMP #8
  BNE .grace
  DEC {B_DRAIN}
  BNE .grace
  LDA #120
  STA {B_DRAIN}
  LDA $B6
  AND #31
  BEQ .grace
  DEC $B6
  LDA $B6
  AND #31
  BNE .grace
  LDA {B_GRACE}
  BEQ Balloon_Arm
.grace:
  LDA {B_GRACE}
  BEQ .count
  DEC {B_GRACE}
  BEQ .drop
  LDA {B_GRACE}
  AND #15
  BEQ .beep
  RTS
.count:
  LDA {W_STATE}
  CMP #8
  BNE .done
  DEC {B_FRAMES}
  BNE .done
  LDA #60
  STA {B_FRAMES}
  DEC {B_SECONDS}
  BEQ Balloon_Arm
  LDA {B_SECONDS}
  CMP #4
  BCC .beep
  LDA #$56
  JMP Sound_Play
.beep:
  LDA #$54
  JMP Sound_Play
.drop:
  LDA {W_STATE}
  CMP #8
  BNE +
  JSR Wire_JumpOff
+
  LDA #10
  STA {W_STATE}
  LDA #2
  STA {W_DY}
  LDA #$55
  JMP Sound_Play
.done:
  RTS
Balloon_Arm:
  LDA $16
  AND #3
  BEQ +
  TAY
  LDA Balloon_Drift,y
  STA {W_DX}
+
  LDA #0
  STA {B_SECONDS}
  LDA #90
  STA {B_GRACE}
  LDA #$54
  JMP Sound_Play

Balloon_Dive:
  LDA {W_DX}
  JSR Wire_AddX
  LDA {W_Y}
  CLC
  ADC {W_DY}
  STA {W_Y}
  CMP #240
  BCS .pop
  LDA {W_DY}
  CMP #7
  BCS +
  INC {W_DY}
+
  JSR Wire_Find
  BCS .ground
  STX {W_HIT}
  LDA #10
  STA {W_DMG}
  JMP .pop
.ground:
  LDA {W_Y}
  CLC
  ADC #8
  STA {W_Y}
  JSR Wire_Solid
  BEQ +
  LDA {W_Y}
  AND #$F0
  SEC
  SBC #1
  STA {W_Y}
  JMP .pop
+
  LDA {W_Y}
  SEC
  SBC #8
  STA {W_Y}
  RTS
.pop:
  LDA #11
  STA {W_STATE}
  LDA #6
  STA {W_BLAST}
  LDA #21
  STA {B_FRAMES}
  LDA #$27
  JMP Sound_Play
  warnpc $8800

; Render from the weapon CHR page, in either OAM order. The digit is
; emitted ahead of the balloon so that it covers the central panel.
Balloon_Draw:
  LDX $97
  BEQ .done
  LDA $A0
  CMP #6
  BNE .done
  JSR Wire_Visible
  BCS .done
  LDA {W_X}
  SEC
  SBC $FC
  STA $00
  LDA {W_Y}
  STA $01
  LDA {W_STATE}
  CMP #11
  BNE +
  JMP Balloon_BlastArt
+
  LDA {B_LIFT}
  CMP #11
  BCC .full
  LDA #$7F
  JMP Wire_Dot
.full:
  LDY {B_SECONDS}
  LDA Balloon_Digits,y
  JSR Wire_Dot
  CPX #0
  BEQ .done
  CPY #5
  BNE +
  LDA #$40                    ; 5 is the horizontal reflection of 2
  STA $01FE,x
+
  LDA #0
  STA $04
  CPY #4
  BCS .body
  LDA {W_FRAME}
  AND #4
  BEQ .body
  INC $04                     ; flash between red and the face palette
.body:
  LDY #10
  LDA {B_LIFT}
  CMP #6
  BCC +
  LDY #5
+
  JSR Balloon_Parts
  CPX #0
  BEQ .done
  LDA {W_STATE}
  CMP #8
  BNE .done
  LDA $0378
  STA $01
  LDA #1
  STA $04
  LDY #22
  JSR Balloon_Parts
.done:
  RTS

Balloon_Parts:
  LDA $00
  CLC
  ADC Balloon_X,y
  CMP #249
  BCS .skip
  STA $0203,x
  LDA $01
  CLC
  ADC Balloon_Y,y
  CMP #239
  BCS .skip
  STA $0200,x
  LDA Balloon_Tile,y
  STA $0201,x
  LDA Balloon_Flip,y
  ORA $04
  STA $0202,x
  INX
  INX
  INX
  INX
  STX $97
  BEQ .done
.skip:
  DEY
  BMI .done
  CPY #10
  BNE Balloon_Parts
.done:
  RTS
Balloon_Digits:
  db $90,$91,$92,$93,$98,$92,$9D,$9E,$9F
Balloon_Tile:
  db $99,$9A,$99,$9B,$9C,$9B,$94,$94,$95,$96,$97
  db $60,$61,$61,$60,$62,$62,$62,$62,$60,$61,$61,$60
Balloon_X:
  db -12,-4,4,-12,-4,4,-8,0,4,-4,-12
  db -16,-8,0,8,-16,8,-16,8,-16,-8,0,8
Balloon_Y:
  db -13,-13,-13,-5,-5,-5,3,3,11,11,11
  db -17,-17,-17,-17,-9,-9,-1,-1,7,7,7,7
Balloon_Flip:
  db 0,$40,$40,0,$40,$40,0,$40,$40,$40,$40
  db 0,0,$40,$40,0,$40,$80,$C0,$80,$80,$C0,$C0

; Expanding eight-way ring plus a central native explosion.
Balloon_BlastArt:
  LDA $00
  STA $05
  LDA #21
  SEC
  SBC {B_FRAMES}
  ASL
  STA $06
  LSR
  CLC
  ADC $06
  STA $06
  LDY #7
.loop:
  LDA $05
  JSR Balloon_Offset
  STA $00
  INY
  INY
  LDA {W_Y}
  JSR Balloon_Offset
  STA $01
  DEY
  DEY
  LDA $00
  CMP #4
  BCC .skip
  CMP #252
  BCS .skip
  LDA $01
  CMP #5
  BCC .skip
  CMP #236
  BCS .skip
  LDA #$7E
  JSR Wire_Dot
  CPX #0
  BEQ .done
.skip:
  DEY
  BPL .loop
  JMP Wire_Explosion
.done:
  RTS
Balloon_Offset:
  PHA
  LDA Balloon_Axis,y
  BEQ .zero
  BMI .minus
  PLA
  CLC
  ADC $06
  BCS .clip
  RTS
.minus:
  PLA
  SEC
  SBC $06
  BCS .done
.clip:
  LDA #0
.done:
  RTS
.zero:
  PLA
  RTS
Balloon_Axis:
  db 1,1,0,-1,-1,-1,0,1,1,1
  warnpc $8800

; Preserve all eight tiles used by the original full Balloon. The other
; eight now hold X, 1, 2/5, 3, 4, 6, 7, 8. Only slot 6 loads this page.
bank $28
org $BBEE
  db $46,$01,$99,$19,$FF
bank $46
org $9900
  db $22,$55,$2A,$14,$2A,$55,$22,$00,$00,$22,$14,$08,$14,$22,$00,$00
  db $08,$14,$24,$14,$14,$22,$1C,$00,$00,$08,$18,$08,$08,$1C,$00,$00
  db $3E,$41,$3D,$41,$5E,$41,$3E,$00,$00,$3E,$02,$3E,$20,$3E,$00,$00
  db $3E,$41,$3D,$21,$3D,$41,$3E,$00,$00,$3E,$02,$1E,$02,$3E,$00,$00
  db $FF,$F4,$F4,$F4,$7F,$0E,$0E,$07,$00,$7F,$7F,$7F,$00,$07,$07,$00
  db $0F,$10,$18,$0F,$07,$00,$00,$00,$00,$0F,$0F,$07,$00,$00,$00,$00
  db $3C,$FF,$2C,$FF,$3C,$18,$00,$00,$18,$00,$DB,$00,$18,$00,$00,$00
  db $E0,$F0,$18,$08,$F0,$00,$00,$00,$00,$E0,$F0,$F0,$00,$00,$00,$00
  db $22,$55,$5D,$41,$3D,$05,$02,$00,$00,$22,$22,$3E,$02,$02,$00,$00
  db $00,$00,$00,$00,$0E,$1F,$33,$27,$00,$00,$00,$00,$00,$0E,$1E,$1D
  db $00,$00,$00,$3C,$FF,$81,$00,$00,$00,$00,$00,$00,$3C,$FF,$FF,$FF
  db $6F,$7F,$7F,$7F,$3F,$3F,$1F,$0F,$3D,$3D,$3D,$3D,$1D,$1E,$0E,$07
  db $7E,$FF,$FF,$FF,$FF,$FF,$FF,$FF,$FF,$FF,$FF,$FF,$FF,$FF,$FF,$7E
  db $3E,$41,$5E,$41,$5D,$41,$3E,$00,$00,$3E,$20,$3E,$22,$3E,$00,$00
  db $3E,$41,$3D,$0A,$14,$14,$08,$00,$00,$3E,$02,$04,$08,$08,$00,$00
  db $3E,$41,$5D,$41,$5D,$41,$3E,$00,$00,$3E,$22,$3E,$22,$3E,$00,$00
