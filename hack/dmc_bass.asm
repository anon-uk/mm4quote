; The fifth channel (user, 2026-12-22: "allow the fifth channel from now on for all tracks"): a bass line on the
; NES's sample channel, which MM4's driver never uses, so the triangle can carry a fourth melodic voice.
; Samples, note tables and the stream format: tools/dmc_bass.py. Included by music_ste.asm right after
; Running_Init's tables (bank $1E, old song data); Running_Init sets BS_ST = $80 and BS_HL/HH for every song.
; The bass counts the driver's own ticks ($C7) with the driver's own arithmetic, so it cannot drift from the song.
define BS_ST   $60E9            ; 0 no bass, 1 playing, 2 register song, $80 a song was just set up
define BS_HL   $60EA            ; the song's header address
define BS_HH   $60EB
define BS_BANK $60EC            ; its stream: bank ($A000 window), address
define BS_PL   $60ED
define BS_PH   $60EE
define BS_RL   $60EF            ; return address of a called run
define BS_RH   $60F0
define BS_REM  $60F1            ; ticks left of the note
define BS_NOTE $60F2            ; 0 = rest
define BS_LEV  $60F3            ; the channel's output level ($4011), let down slowly after a song: no click
define BS_OFF  $60F4            ; 1 = silent (music paused, or faded low)

define BASS_LEVEL $34            ; = tools/dmc_bass.py LEVEL (before its use: xkas would read an unknown define as 0)

Bass_Play:                      ; $8000, once a frame
  JSR $A7D5                     ; MM4's driver
  LDA $C0
  LSR
  BCS .rts                      ; the main thread is setting up a song
  LDA {BS_ST}
  BMI .new
  CMP #1
  BEQ .play
  BCS .rts                      ; 2: a register song (hack/register_song.asm) has the channel
.idle:
  LDA {BS_LEV}
  BEQ .rts
  SEC
  SBC #2
  BCS +
  LDA #0
+
  STA {BS_LEV}
  STA $4011
.rts:
  RTS

.new:
  LDX #Bass_SongsEnd-Bass_Songs-5
-
  LDA Bass_Songs,x
  CMP {BS_HL}
  BNE +
  LDA Bass_Songs+1,x
  CMP {BS_HH}
  BEQ .found
+
  TXA
  SEC
  SBC #5
  TAX
  BPL -
.none:                          ; no bass in this song, or it is over
  LDA #$0F
  STA $4015
  LDA #0
  STA {BS_ST}
  RTS
.found:
  LDA Bass_Songs+2,x
  STA {BS_BANK}
  LDA Bass_Songs+3,x
  STA {BS_PL}
  LDA Bass_Songs+4,x
  STA {BS_PH}
  LDA #0
  STA {BS_REM}
  STA {BS_NOTE}
  STA {BS_OFF}
  LDA #1
  STA {BS_ST}
.play:
  LDA $0753                     ; pulse 1's place in the song: 0 = stopped
  ORA $0757
  BEQ .none
  LDX #1
  LDA $C0
  AND #2                        ; paused
  BNE .mute
  LDA $CC                       ; fading: $CD is the loudness limit (bit 7 of $CC) or its complement
  ASL
  LDA $CD
  BCS +
  EOR #$FF
+
  CMP #$60
  BCC .mute
  DEX
.mute:
  CPX {BS_OFF}
  BEQ +
  STX {BS_OFF}
  JSR Bass_Sound                ; stops it, or strikes the current note again
+
  LDA $C0
  AND #2
  BNE .out
  LDA {BS_REM}
  BEQ .next
  SEC
  SBC $C7
  STA {BS_REM}
  BEQ .next
  BCC .next
.out:
  RTS
.next:
  LDA #7
  STA $8000
  LDA {BS_BANK}
  STA $8001
  LDA {BS_PL}
  STA $C1
  LDA {BS_PH}
  STA $C2
.read:
  LDY #0
  LDA ($C1),y
  CMP #$FD
  BCS .flow
  STA {BS_NOTE}
  INY
  LDA ($C1),y
  CLC
  ADC {BS_REM}
  STA {BS_REM}
  LDA $C1
  CLC
  ADC #2
  STA {BS_PL}
  LDA $C2
  ADC #0
  STA {BS_PH}
  LDA #7
  STA $8000
  LDA #$1F
  STA $8001
  JMP Bass_Sound
.flow:                          ; $FD return, $FE call, $FF jump
  BEQ .ret
  CMP #$FF
  BEQ .jump
  LDA $C1
  CLC
  ADC #3
  STA {BS_RL}
  LDA $C2
  ADC #0
  STA {BS_RH}
.jump:
  INY
  LDA ($C1),y
  PHA
  INY
  LDA ($C1),y
  STA $C2
  PLA
  STA $C1
  JMP .read
.ret:
  LDA {BS_RL}
  STA $C1
  LDA {BS_RH}
  STA $C2
  JMP .read
Bass_Sound:
  LDA #$0F
  STA $4015
  LDX {BS_NOTE}
  BEQ .rts
  LDA {BS_OFF}
  BNE .rts
  LDA Bass_Rate-26,x            ; 26 = tools/dmc_bass.py LOW
  STA $4010
  LDA Bass_Addr-26,x
  STA $4012
  LDA Bass_Len-26,x
  STA $4013
  LDA #{BASS_LEVEL}
  STA $4011
  STA {BS_LEV}
  LDA #$1F
  STA $4015
.rts:
  RTS
  warnpc $9A01

org $9AC0                       ; (free: track $03's old data, after Running_Read)
Bass_Keep:                      ; the driver turns the channels on after a song's start, a pause and every sound effect
  LDA $4015
  AND #$10
  ORA #$0F
  STA $4015
  LDA #1
  STA $7001                     ; RS_FORCE: a register song writes all its registers again
  RTS
; Last Battle's part of Fortress_Read (music_ste.asm, which is full; hack/last_battle.asm)
Final_Try:                      ; A = $60B3
  CMP #{FINAL_SONG}
  BNE +
  JMP Final_Read
+
  CMP #{MMU_SONG}               ; the data centre, stage select and boss introduction (hack/mmu_music.asm)
  BNE +
  JMP Mmu_Read
+
  CMP #8
  JMP Fortress_Song
Final_Map:                      ; (in this bank: the caller's code is in the window being switched)
  STY $8001
  JMP Fortress_Mapped
  warnpc $9B01

org $8000
  JMP Rs_Frame
org $8218                       ; end of code_1E81F1
  JMP Bass_Keep

; The controllers are read until two readings agree: the sample channel's memory reads can add a bit to one
bank $3E
org $C37D
  JSR Pad_Read
  JMP $C3A9

incsrc ../hack/gen/dmc_bass.asm ; samples ($3F:$E840-$EEBF), note tables ($1E:$9600), then on at $3F:$EEC0
Pad_Read:
  LDY #4
  JSR .once
.again:
  LDA $14
  PHA
  LDA $15
  PHA
  JSR .once
  PLA
  CMP $15
  BNE .differs
  PLA
  CMP $14
  BEQ .done
  BNE .next
.differs:
  PLA
.next:
  DEY
  BNE .again
.done:
  RTS
.once:
  LDX #1
  STX $4016
  DEX
  STX $4016
  LDX #8
-
  LDA $4016
  LSR
  ROL $14
  LSR
  ROL $00
  LDA $4017
  LSR
  ROL $15
  LSR
  ROL $01
  DEX
  BNE -
  LDA $00
  ORA $14
  STA $14
  LDA $01
  ORA $15
  STA $15
  RTS
  warnpc $EF41                  ; the bass drum sample (tools/dmc_bass.py KICK_AT)

bank $1E
org $95B8                       ; old data of track $02, after hack/mmu_music.asm
Bass_Songs:                     ; header address, stream bank, stream address (tools/dmc_bass.py emit)
  db {BASS_GRASS_HL},{BASS_GRASS_HH},{BASS_GRASS_BANK},{BASS_GRASS_LO},{BASS_GRASS_HI}
  db {BASS_EYES_HL},{BASS_EYES_HH},{BASS_EYES_BANK},{BASS_EYES_LO},{BASS_EYES_HI}
  db {BASS_MMZ3_HL},{BASS_MMZ3_HH},{BASS_MMZ3_BANK},{BASS_MMZ3_LO},{BASS_MMZ3_HI}
  db {BASS_AHEAD_HL},{BASS_AHEAD_HH},{BASS_AHEAD_BANK},{BASS_AHEAD_LO},{BASS_AHEAD_HI}
  db {BASS_CAVE_HL},{BASS_CAVE_HH},{BASS_CAVE_BANK},{BASS_CAVE_LO},{BASS_CAVE_HI}
  db {BASS_MADF_HL},{BASS_MADF_HH},{BASS_MADF_BANK},{BASS_MADF_LO},{BASS_MADF_HI}  ; the bass drum only
  db $33,$9A,$61,$00,$B6        ; Running Hell v2
  db {BASS_BALLOS_HL},{BASS_BALLOS_HH},{BASS_BALLOS_BANK},{BASS_BALLOS_LO},{BASS_BALLOS_HI}  ; Last Battle
  db {BASS_DATACENTRE_HL},{BASS_DATACENTRE_HH},{BASS_DATACENTRE_BANK},{BASS_DATACENTRE_LO},{BASS_DATACENTRE_HI}  ; the bass drum only, as the next two
  db {BASS_SELECT_HL},{BASS_SELECT_HH},{BASS_SELECT_BANK},{BASS_SELECT_LO},{BASS_SELECT_HI}
  db {BASS_START_HL},{BASS_START_HH},{BASS_START_BANK},{BASS_START_LO},{BASS_START_HI}
  db {BASS_GET_HL},{BASS_GET_HH},{BASS_GET_BANK},{BASS_GET_LO},{BASS_GET_HI}  ; the weapon-get screen (tools/mmu_menus.py)
  db {BASS_TYRANT_HL},{BASS_TYRANT_HH},{BASS_TYRANT_BANK},{BASS_TYRANT_LO},{BASS_TYRANT_HI}
Bass_SongsEnd:
  warnpc $9601
bank $3F
