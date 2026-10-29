; ===========================================================================
; Curly in place of Eddie (user, 2026-10-29; tools/curly2chr.py, hack/gen/curly_gfx.asm).
; Eddie (object types $42/$43) keeps MM4's AI; his sprite bank is Curly's ($4C). Her 16
; tiles go into sprite tiles $E0-$EF (Eddie's) through MM4's PPU queue, 32 bytes a frame,
; whenever one is present and they haven't been sent since (a new one, or after none).
; Called every frame from Quote_HUD (bank $27) as bank $4B's routine 0.
; ===========================================================================
define QCST  $60A6               ; Curly's tile chunks sent (0-8), 0 again when none is present

bank $4B
org $8000
Curly_Frame:
  LDY #$17
-
  LDA $0300,y
  CMP #$42
  BEQ .here
  CMP #$43
  BEQ .here
  DEY
  CPY #$07
  BNE -
  LDA #$00                      ; none: send them again for the next one
  STA {QCST}
  RTS
.here:
  LDA {QCST}
  CMP #$08
  BCS .rts                      ; all 256 bytes sent
  LDA $19
  BNE .rts                      ; MM4's PPU queue is in use this frame
  LDA #$1E                      ; PPU $1E00 + 32 x chunk: tiles $E0-$EF
  STA $0780
  LDA {QCST}
  ASL
  ASL
  ASL
  ASL
  ASL
  STA $0781
  TAX
  LDA #31
  STA $0782
  LDY #$00
-
  LDA Curly_Tiles,x
  STA $0783,y
  INX
  INY
  CPY #32
  BNE -
  LDA #$FF
  STA $0783,y
  STA $19
  INC {QCST}
.rts:
  RTS
Curly_CodeEnd:
  warnpc $8800

org $8800                       ; Quote_BankY's table (Y = $4B)
  JMP Curly_Frame               ; 0
