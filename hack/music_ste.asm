; Strike the Earth! (Shovel Knight), Drill Man's stage (track $03): a register song (tools/strike_nsf.py,
; hack/register_song.asm; user's NSF, 2026-12-22). The code here sits in track $03's old song data: MM4's driver reads song
; bytes through code_1E803A, below $C000 directly, $C000-$DFFF from bank $1D mapped at $A000;
; $E000-$FFFF is added for On to Grasstown (bank {GRASS_MUSIC_BANK}) and Running Sky.
incsrc ../hack/gen/music_ste.asm
incsrc ../hack/gen/straight_ahead.asm ; stages 8-11 (tools/straight_ahead.py): $60B3 = 4
incsrc ../hack/gen/last_cave.asm ; stages 12-15 (tools/last_cave.py): $60B3 = 5
incsrc ../hack/gen/music_mmz3_boss.asm ; the stage bosses' theme (MMZ3; user, 2026-12-22): $60B3 = 6, Fortress_Read
define BOSS_HEADER_HI $BB               ; track $11's own header: Eyes of Flame, the fortress bosses
define BOSS_HEADER_LO $85
define FINAL_SONG 12            ; $60B3 for Ballos's theme (hack/last_battle.asm)
incsrc ../hack/gen/last_battle.asm ; Ballos (stage 15's boss): Last Battle (tools/last_battle.py): $60B3 = 12
incsrc ../hack/gen/music_grasstown.asm ; virtual $F000-$FFFF
incsrc ../hack/gen/music_mad_forest.asm ; Mad Forest (CV3), stage 6 (track $05): $60B3 = 7
incsrc ../hack/gen/heros_end.asm ; Hero's End, the Doctor map (track $44): $60B3 = 7, page $F
define MMU_SONG 13              ; $60B3 for the next three
incsrc ../hack/gen/mmu_music.asm ; the data centre, stage select and boss introduction (tools/mmu_music.py): $60B3 = 13
incsrc ../hack/gen/way_back_home.asm ; the credits' song (track $13): song 7's $Dxxx and $Exxx pages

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
  PLA                           ; $F000-$FFFF: On to Grasstown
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
  JSR Hero_Init                 ; Running_Init, then Hero's End (hack/gen/heros_end.asm)
  NOP
org $9808                       ; (was $9A00; moved for the Mad Forest check, 2026-12-19)
Running_Init:
  LDX #0
  LDA $C2
  CMP #$9B
  BNE +
  LDA $C1
  CMP #$80
  BNE .cossack
  LDX #5
  LDA $22
  CMP #15
  BNE .store
  LDA #$33
  STA $C1
  LDA #$9A
  STA $C2
  LDX #8
  BNE .store
.cossack:
  CMP #$70
  BNE +
  LDX #4
  BNE .store
+
  LDA $C2
  CMP #{MADF_HEADER_HI}         ; 7: Mad Forest (tools/mad_forest_music.py)
  BNE +
  LDA $C1
  CMP #{MADF_HEADER_LO}
  BNE +
  LDX #7
  BNE .store
+
  LDA $C2
  CMP #{CREDITS_HEADER_HI}      ; the credits (tools/way_back_home.py; the only header on this page)
  BNE +                         ; share song 7's page tables
  LDX #7
  BNE .store
+
  CMP #{RUNNING_HEADER_HI}      ; (A is still $C2)
  BNE .boss
  LDA $C1
  CMP #{RUNNING_HEADER_LO}
  BNE .boss
  INX                           ; 1: Running Sky
  BNE .store
.boss:
  ; The eight stage bosses (0-7; user, 2026-12-22) have the MMZ3 boss theme
  ; (tools/mmz3_boss.py): the shared boss theme's header (track $11) is swapped for its
  ; own, and 6 routes its reads. The fortress bosses keep Eyes of Flame.
  JSR Final_Pick                ; stage 15's boss: Last Battle (hack/last_battle.asm); carry = the stage is not 0-7
  BCS .store
  LDA $C2
  CMP #{BOSS_HEADER_HI}
  BNE .store
  LDA $C1
  CMP #{BOSS_HEADER_LO}
  BNE .store
  LDA #{MMZ3_HEADER_LO}
  STA $C1
  LDA #{MMZ3_HEADER_HI}
  STA $C2
  LDX #6
.store:
  STX $60B3
  LDA $C1                       ; the fifth channel looks the song up by its header (hack/dmc_bass.asm)
  STA $60EA
  LDA $C2
  STA $60EB
  LDA #$80
  STA $60E9
  LDX #1
  STX $C9
  LDA #0
  RTS
; Fortress_Read's pages: bank and $A000-$BFFF window page by 4 * song + the address's high digit (28 = song 4, $Cxxx)
Fortress_Banks:
  db $56,$58,$5B,$79            ; 4 Straight Ahead
  db $40,$59,$74,$74            ; 5 Last Cave
  db $4C,$43,$43,$48            ; 6 tools/mmz3_boss.py PAGES ($C100 up; $Fxxx at $B600)
  db {MADF_BANK},$4D,$4E,$51    ; 7 Mad Forest ($C200 up, after Last Cave); $D721 up, $ED08 up: the credits; $Fxxx: Hero's End
Fortress_Pages:
  db $B0,$B0,$B0,$B0
  db $B0,$B0,$B0,$B0
  db $B0,$A0,$B0,$B6
  db $B0,$B0,$B0,$A5
incsrc ../hack/dmc_bass.asm
bank $1E
org $9A01
  fill $003B,$00
incsrc ../hack/register_song.asm
bank $1E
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
  warnpc $9AC1

; Straight Ahead ($60B3 = 4), Last Cave (5), the MMZ3 boss theme (6) and Mad Forest (7)
; use the MM4 driver, each in 4 KB pages (song address $C/$D/$E/$Fxxx). Route only music fetches so
; sound effects can keep using their native $C000 pointers in bank $1D.
bank $1E
org $8A53
  db $9B,$70
org $8A6D
  db $9B,$70
; Doctor 1-2 (track $09) and 3-4 ($16)
org $8A55
  db $9B,$80
org $8A6F
  db $9B,$80
org $85A0
  JMP Fortress_Read
org $9B00
Fortress_Read:
  PHA
  LDA $60B3
  CMP #4
  BCS .song
  PLA
  JMP $803A
.song:
  STY $C1
  JMP Final_Try                 ; Last Battle first (hack/last_battle.asm); else CMP #8 and back
Fortress_Song:
  BNE .regular
  ; Running Hell uses 512-byte segments (tools/sanctuary_music.py).
  PLA
  PHA
  SEC
  SBC #$C0
  LSR
  TAY
  LDA #7
  STA $8000
  LDA $9A01,y
  STA $8001
  LDA $9A1A,y
  ADC #0
  JMP Fortress_Mapped
.regular:
  PLA
  PHA
  LSR
  LSR
  LSR
  LSR
  STA $C2
  LDA $60B3
  ASL
  ASL                           ; (carry clear)
  ADC $C2
  TAY                           ; 4 * song + page: 28 = Straight Ahead's $Cxxx
  LDA #7
  STA $8000
  LDA Fortress_Banks-28,y
  STA $8001
  PLA
  PHA
  AND #$0F
  CLC
  ADC Fortress_Pages-28,y       ; where in the $A000-$BFFF window the page starts
Fortress_Mapped:
  STA $C2
  LDY #0
  LDA ($C1),y
  PHA
  LDA #7
  STA $8000
  LDA #$1F
  STA $8001
  PLA
  TAY
  PLA
  STA $C2
  TYA
  LDY #0
  ORA #0
  RTS
  warnpc $9B70
