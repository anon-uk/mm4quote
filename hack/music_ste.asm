; Strike the Earth! (Shovel Knight) as the music of Drill Man's stage (track $03).
; Song data: hack/gen/music_ste.asm (tools/strike_the_earth.py), in expansion bank
; {STE_BANK}. MM4's driver reads song bytes through code_1E803A: below $C000 directly,
; $C000-$DFFF from bank $1D mapped at $A000. Here $E000-$FFFF reads bank {STE_BANK}
; the same way. The code sits in track $03's old song data, unused now.
incsrc ../hack/gen/music_ste.asm
incsrc ../hack/gen/music_grasstown.asm ; virtual $F000-$FFFF, separate from STE’s $E000-$EFFF

bank $1E
org $8047                       ; code_1E803A, song address >= $C000 (A = high byte)
  JMP Ste_Read

org $9786                       ; track $03's old channel data ($9786-$9B97)
Ste_Read:
  CMP #$E0
  BCS .ext
  SEC                           ; MM4's own path: $C000-$DFFF in bank $1D
  SBC #$20
  STA $C2
  LDA #$07
  STA $8000
  LDA #$1D
  STA $8001
  LDA ($C1),y
  PHA
  LDA #$07
  STA $8000
  LDA #$1F
  STA $8001
  LDA #$20
  CLC
  ADC $C2
  STA $C2
  PLA
  RTS
.ext:
  PHA
  LDA $60B3
  BEQ +
  PLA
  JMP Running_Read
+
  PLA
  CMP #$F0
  BCS .grass
  SEC                           ; $E000-$FFFF in bank {STE_BANK}
  SBC #$40
  STA $C2
  LDA #$07
  STA $8000
  LDA #{STE_BANK}
  STA $8001
  LDA ($C1),y
  PHA
  LDA #$07
  STA $8000
  LDA #$1F
  STA $8001
  LDA #$40
  CLC
  ADC $C2
  STA $C2
  PLA
  RTS
.grass:
  SEC                           ; $F000-$FFFF in Grasstown’s separate song bank
  SBC #$50
  STA $C2
  LDA #$07
  STA $8000
  LDA #{GRASS_MUSIC_BANK}
  STA $8001
  LDA ($C1),y
  PHA
  LDA #$07
  STA $8000
  LDA #$1F
  STA $8001
  LDA #$50
  CLC
  ADC $C2
  STA $C2
  PLA
  RTS
  warnpc $9B98

; Song initialization selects the expansion bank by header identity, independent
; of stage number. Boss/theme/game-over/SFX therefore cannot inherit the bank.
bank $1E
org $816F
  JSR Running_Init
  NOP
org $9A00
Running_Init:
  LDX #0
  LDA $C2
  CMP #{RUNNING_HEADER_HI}
  BNE .store
  LDA $C1
  CMP #{RUNNING_HEADER_LO}
  BNE .store
  INX
.store:
  STX $60B3
  LDX #1
  STX $C9
  LDA #0
  RTS
  warnpc $9A40
org $9A40
Running_Read:
  SEC
  SBC #$40
  STA $C2
  LDA #7
  STA $8000
  LDA #$52
  STA $8001
  LDA ($C1),y
  PHA
  LDA #7
  STA $8000
  LDA #$1F
  STA $8001
  LDA $C2
  CLC
  ADC #$40
  STA $C2
  PLA
  RTS
  warnpc $9B98
