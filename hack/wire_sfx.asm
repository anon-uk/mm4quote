; Short pulse-2 gestures. Share the register-stream player and the normal
; priority / music return path in gen/mario_sfx.asm. The higher-priority
; hurt and boss hit sounds can interrupt Wire at any point.
define W_CAST_SFX    $4C
define W_LATCH_SFX   $4D
define W_GRAB_SFX    $4E
define W_RELEASE_SFX $4F
define W_THROW_SFX   $50
define W_BLOCK_SFX   $51
define W_BOUNCE_SFX  $52
define W_FETCH_SFX   $53

bank $1E
org $8106
  JMP Wire_SfxPlay

bank $1F
org $A9B0                       ; remainder of the retired track $07
Wire_SfxPlay:
  CMP #{W_CAST_SFX}
  BCC .other
  CMP #$57
  BCS .other
  SBC #$4B                      ; carry clear
  TAX
  LDA #8
  CMP $CE
  BCC .done
  LDA Wire_SfxTable,x
  STA $60D1
  LDA #$AA
  STA $60D2
  STA $60D4
  LDA #Wire_SfxEnd
  STA $60D3
  LDA #4
  STA $60D5
  LDY #Wire_SfxHold
  LDA #$AA
  JSR $803A
  JMP $8129
.done:
  RTS
.other:
  CMP #$57
  BCC +
  CMP #$73                      ; $57-$72: the AI agents', in RAM (agents.asm)
  BCC .agents
+
  JMP Mario_SfxPlay
.agents:
  JMP $7900
  warnpc $AA00
org $AA00
Wire_SfxHold:
  db $08,$02,$FF,$07,$02,$05,$00,$00,$00
Wire_SfxEnd:
  db $80
Wire_SfxTable:
  db Wire_Zip,Wire_Lock,Wire_Clamp,Wire_Retract
  db Wire_Fling,Wire_Block,Wire_Clank,Wire_Pull
  db Balloon_Beep,Balloon_Whistle,Balloon_Hum

; Eight frames per cue. Mask $0F starts a pulse (duty/volume, sweep,
; period low/high), $05 changes volume and pitch, $01 volume only.
Wire_Zip:                       ; descending ratchet
  db $0F,$79,$08,$37,$08, $05,$75,$4D, $05,$79,$54, $05,$74,$68
  db $05,$77,$7A, $05,$74,$90, $05,$72,$AC, $01,$70
Wire_Lock:                      ; two hard clicks and a high ring
  db $0F,$3C,$08,$73,$08, $05,$35,$54, $01,$30, $05,$7B,$32
  db $05,$76,$35, $01,$74, $01,$72, $01,$70
Wire_Clamp:                     ; lower double stop
  db $0F,$BC,$08,$BE,$08, $05,$B7,$E0, $01,$B0, $05,$7C,$68
  db $05,$78,$A0, $05,$75,$D2, $01,$72, $01,$70
Wire_Retract:
  db $0F,$77,$08,$AA,$08, $05,$77,$84, $05,$76,$64, $05,$75,$4E
  db $05,$74,$3C, $05,$73,$2C, $01,$71, $01,$70
Wire_Fling:
  db $0F,$B7,$08,$40,$08, $05,$BA,$58, $05,$BC,$7C, $05,$B9,$9C
  db $05,$B7,$BC, $05,$B4,$CF, $05,$B2,$ED, $01,$B0
Wire_Block:
  db $0F,$3C,$08,$26,$08, $05,$3A,$7B, $05,$37,$37, $05,$34,$8A
  db $01,$32, $01,$30, $00, $00
Wire_Clank:
  db $0F,$79,$08,$B0,$08, $05,$77,$80, $05,$75,$58, $01,$73
  db $01,$70, $00, $00, $00
Wire_Pull:
  db $0F,$77,$08,$6B,$08, $00, $05,$74,$6B, $05,$78,$47
  db $00, $01,$75, $01,$73, $01,$70
Balloon_Beep:
  db $0F,$B8,$08,$3E,$08, $00,$00,$01,$B4,$01,$B0,$00,$00,$00
Balloon_Whistle:
  db $0F,$78,$08,$2A,$08,$04,$32,$04,$40,$04,$50
  db $04,$64,$04,$7C,$04,$94,$01,$70
Balloon_Hum:
  db $0F,$B2,$08,$CE,$08,$00,$04,$CB,$00,$04,$C8,$00,$01,$B1,$01,$B0
  warnpc $AB00
