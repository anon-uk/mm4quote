; Strike the Earth! (Shovel Knight) as the music of Drill Man's stage (track $03).
; Song data: hack/gen/music_ste.asm (tools/strike_the_earth.py), in expansion bank
; {STE_BANK}. MM4's driver reads song bytes through code_1E803A: below $C000 directly,
; $C000-$DFFF from bank $1D mapped at $A000. Here $E000-$FFFF reads bank {STE_BANK}
; the same way. The code sits in track $03's old song data, unused now.
incsrc ../hack/gen/music_ste.asm
incsrc ../hack/gen/music_flower_man.asm ; Doc Robot's boss theme, $E000-$FFFF in bank {FLOWER_BANK}
incsrc ../hack/gen/music_grasstown.asm ; virtual $F000-$FFFF, separate from STE’s $E000-$EFFF

bank $1E
org $8047                       ; code_1E803A, song address >= $C000 (A = high byte)
  JMP Flower_Check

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
  BNE .boss
  LDA $C1
  CMP #{RUNNING_HEADER_LO}
  BNE .boss
  INX                           ; 1: Running Sky
  BNE .store
.boss:
  ; Doc Robot (stage 7) has his own boss theme, Flower Man (tools/flower_man.py): the
  ; shared boss theme's header (track $11) is swapped for his, and 2 routes its reads
  LDA $22
  CMP #7
  BNE .store
  LDA $C2
  CMP #{BOSS_HEADER_HI}
  BNE .store
  LDA $C1
  CMP #{BOSS_HEADER_LO}
  BNE .store
  LDA #{FLOWER_HEADER_LO}
  STA $C1
  LDA #{FLOWER_HEADER_HI}
  STA $C2
  LDX #2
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
; Song bytes at $E000+ while Flower Man plays ($60B3 = 2) come from bank {FLOWER_BANK}, through
; the $A000 window as Ste_Read does; $C000-$DFFF stays MM4's bank $1D (sound effects).
Flower_Check:
  CMP #$E0
  BCC .native
  PHA
  LDA $60B3
  CMP #2
  BEQ .flower
  PLA
.native:
  JMP Ste_Read
.flower:
  PLA
  SEC
  SBC #$40
  STA $C2
  LDA #$07
  STA $8000
  LDA #{FLOWER_BANK}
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
  warnpc $9B98
