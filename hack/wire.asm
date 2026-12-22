; Slot 5. Run after player movement, before enemy AI, even when the player
; cannot fire. $7FC0-$7FEF follow Split_RamEnd, before SPLIT_CUR.
define W_STATE $7FC0            ; 1 cast, 2 attached, 3 shield, 4 thrown, 5 burst, 6 coast, 7 fetch
define W_DIR $7FC1
define W_X $7FC2                ; world X (low, page), Y
define W_PAGE $7FC3
define W_Y $7FC4
define W_SLOT $7FC5
define W_TYPE $7FC6
define W_MAX $7FC7
define W_TIME $7FC8
define W_DX $7FC9
define W_DY $7FCA
define W_LEN $7FCB
define W_HIT $7FCC
define W_DMG $7FCD
define W_BLAST $7FCE
define W_HURT $7FCF
define W_SX $7FD0
define W_SY $7FD1
define W_DIST $7FD2
define W_AX $7FD3
define W_AY $7FD4
define W_TMP $7FD5
define W_BOUNCE $7FD6
define W_FRAME $7FD7
define W_CRIT $7FD8
define W_ROOM $7FD9
define W_HP $7FDA
; State 3 reuses swing scratch for a native projectile.
define W_CHILD $7FD0
define W_CHILD_TYPE $7FD1
define W_NEXT $7FD2
define W_USES $60E7

; Bank $27, entered from $3A. Native damage code needs $3A mapped.
Wire_Update:
  LDA $3D
  BEQ .check
  LDA $30
  CMP #6
  BCS .check
  LDA $3C
  BNE .check
  JSR $8243
.check:
  LDA {W_STATE}
  BNE .tick
  LDA $A0
  CMP #6
  BEQ .tick
  CMP #5
  BEQ .tick
  JMP .end
.tick:
  LDY #$46
  LDA #1
  JSR Quote_BankY
  LDA {W_HIT}
  ORA {W_BLAST}
  BEQ .hurt
  LDX #23
.loop:
  LDA $0300,x
  BEQ .next
  LDA $0408,x
  AND #$40
  BEQ .next
  LDA $05B8,x
  BNE .next
  CPX {W_HIT}
  BEQ .direct
  LDA {W_BLAST}
  BEQ .next
  JSR Wire_Near
  BCS .next
  LDA {W_BLAST}
  BNE .apply
.direct:
  LDA {W_DMG}
.apply:
  STA $12
  STX {W_TMP}
  LDA #3                       ; fixed damage, still respect boss phases
  LDY #$46
  JSR Quote_BankY
  LDA $12
  BEQ .next
  JSR $830F
  LDX {W_TMP}
.next:
  DEX
  CPX #8
  BCS .loop
.hurt:
  LDA {W_HURT}
  BEQ .end
  LDA $B0
  AND #31
  SEC
  SBC #4
  BCC .dead
  BEQ .dead
  ORA #$80
  STA $B0
  LDX #0
  JSR $81EF
  JMP .end
.dead:
  JSR $823F
.end:
  LDX #1
  STX $EB
  RTS

; Carry clear inside the blast, including across a page boundary.
Wire_Near:
  LDA #32
  LDY {W_STATE}
  CPY #11
  BNE +
  LDA #48
+
  STA $01
  ASL
  ORA #1
  STA $02
  LDA $0330,x
  SEC
  SBC {W_X}
  TAY
  LDA $0348,x
  SBC {W_PAGE}
  STA $00
  TYA
  CLC
  ADC $01
  TAY
  LDA $00
  ADC #0
  BNE .far
  CPY $02
  BCS .far
  LDA $0378,x
  SEC
  SBC {W_Y}
  CLC
  ADC $01
  CMP $02
  RTS
.far:
  SEC
  RTS

; The native renderer handles facing. Turn the entire metasprite upside
; down on alternate facings, reflecting only the tiles it just emitted.
Wire_Tumble:
  LDA {W_STATE}
  CMP #4
  BNE .done
  LDA {W_FRAME}
  AND #4
  BEQ .done
  LDX {W_TMP}
.loop:
  CPX $97
  BEQ .done
  LDA {W_Y}
  ASL
  SEC
  SBC #10
  SEC
  SBC $0200,x
  STA $0200,x
  LDA $0202,x
  EOR #$80
  STA $0202,x
  INX
  INX
  INX
  INX
  JMP .loop
.done:
  RTS
