; Register songs (tools/register_song.py; user, 2026-12-22): a song kept as the sound chip's registers, frame by
; frame, so that every vibrato, volume curve and duty change of the original is there. MM4's driver plays a silent
; song meanwhile and keeps doing the sound effects, pauses, fades and stops; this writes the channels no effect is using.
; Code: bank $1E, in Toad Man's old song data ($907C-$977C, unread since On to Grasstown).
define RS_ON    $7000           ; 1 = a register song is playing
define RS_FORCE $7001           ; 1 = write every register again (after a sound effect, a pause)
define RS_ATT   $7002           ; fade: taken off every volume
define RS_T     $7003
define RS_HELD  $7004           ; 1 = paused or faded out: the samples are off
define RS_V     $7005
define RS_PL    $7008           ; per channel (pulse 1, pulse 2, triangle, noise, samples): place in its stream
define RS_PH    $700D
define RS_BK    $7012           ; bank
define RS_WAIT  $7017           ; frames left of the event
define RS_SP    $701C           ; the channel's number + 5 per run being played
define RS_M     $7021           ; registers set this frame (bits 5-7)
define RS_R0    $7026
define RS_R1    $702B
define RS_R2    $7030
define RS_LEFT  $7035           ; stack, 4 deep: events left of the run, the place after it
define RS_BL    $7049
define RS_BH    $705D

bank $1E
org $9080
Rs_Frame:                       ; $8000, once a frame
  LDA {BS_ST}
  PHA
  JSR Bass_Play                 ; MM4's driver, and the bass of driver songs
  PLA
  TAX
  LDA $C0
  LSR
  BCS .rts                      ; the main thread is setting up a song
  TXA
  BPL .old
  LDA #0
  STA {RS_ON}
  LDX #Rs_SongsEnd-Rs_Songs-17
-
  LDA Rs_Songs,x
  CMP {BS_HL}
  BNE +
  LDA Rs_Songs+1,x
  CMP {BS_HH}
  BEQ .start
+
  TXA
  SEC
  SBC #17
  TAX
  BPL -
.rts:
  RTS
.start:
  LDY #0
-
  LDA Rs_Songs+2,x
  STA {RS_BK},y
  LDA Rs_Songs+3,x
  STA {RS_PL},y
  LDA Rs_Songs+4,x
  STA {RS_PH},y
  LDA #1
  STA {RS_WAIT},y
  LDA #0
  STA {RS_R0},y
  STA {RS_R1},y
  STA {RS_R2},y
  TYA
  STA {RS_SP},y
  INX
  INX
  INX
  INY
  CPY #5
  BNE -
  LDA #0
  STA {BS_OFF}
  STA {BS_NOTE}
  STA {RS_HELD}
  LDA #1
  STA {RS_ON}
  STA {RS_FORCE}
  LDA #2
  STA {BS_ST}
.old:
  LDA {RS_ON}
  BEQ .rts
  LDA {BS_ST}                   ; (power-on: RAM is random, but then the song state was not set by this code)
  CMP #2
  BNE .rts
  LDA $0753                     ; the driver's silent song: 0 = stopped
  ORA $0757
  BNE +
  STA {RS_ON}
  STA {BS_ST}
.quiet:
  LDA #$0F
  STA $4015
  RTS
+
  LDA $C0
  AND #2                        ; paused
  BEQ +
  LDA #1
  STA {RS_FORCE}
  STA {RS_HELD}
  BNE .quiet
+
  LDX #4
.channel:
  LDA #0
  STA {RS_M},x
  DEC {RS_WAIT},x
  BNE .next
  JSR Rs_Event
.next:
  DEX
  BPL .channel
  LDA #7
  STA $8000
  LDA #$1F
  STA $8001
  JMP Rs_Write

Rs_Event:                       ; X = channel, kept
  LDA #7
  STA $8000
  LDA {RS_BK},x
  STA $8001
  LDA {RS_PL},x
  STA $C1
  LDA {RS_PH},x
  STA $C2
.read:
  LDY #0
  LDA ($C1),y
  BEQ .run
  STA {RS_T}
  AND #$1F
  STA {RS_WAIT},x
  LDA {RS_T}
  AND #$E0
  STA {RS_M},x
  AND #$20
  BEQ +
  INY
  LDA ($C1),y
  STA {RS_R0},x
+
  BIT {RS_T}
  BVC +
  INY
  LDA ($C1),y
  STA {RS_R1},x
+
  BIT {RS_T}
  BPL +
  INY
  LDA ($C1),y
  STA {RS_R2},x
+
  TYA
  SEC
  ADC $C1
  STA $C1
  BCC .counted
  INC $C2
.counted:                       ; one less to play of the run, and of the run around it when that was its last
  TXA
  CMP {RS_SP},x
  BEQ .save
  LDY {RS_SP},x
  LDA {RS_LEFT}-5,y
  SEC
  SBC #1
  STA {RS_LEFT}-5,y
  BNE .save
  LDA {RS_BL}-5,y
  STA $C1
  LDA {RS_BH}-5,y
  STA $C2
  TYA
  SEC
  SBC #5
  STA {RS_SP},x
  JMP .counted
.save:
  LDA $C1
  STA {RS_PL},x
  LDA $C2
  STA {RS_PH},x
  RTS
.run:
  INY
  LDA ($C1),y
  BEQ .jump
  LDY {RS_SP},x
  STA {RS_LEFT},y
  LDA $C1
  CLC
  ADC #4
  STA {RS_BL},y
  LDA $C2
  ADC #0
  STA {RS_BH},y
  TYA
  CLC
  ADC #5
  STA {RS_SP},x
.jump:
  LDY #2
  LDA ($C1),y
  PHA
  INY
  LDA ($C1),y
  STA $C2
  PLA
  STA $C1
  JMP .read

Rs_Write:
  LDA $CC                       ; fading: $CD is the loudness limit (bit 7 of $CC) or its complement
  ASL
  LDA $CD
  BCC +
  EOR #$FF
+
  LSR
  LSR
  LSR
  LSR
  STA {RS_ATT}
  LDA {RS_FORCE}
  BEQ +
  LDX #3
-
  LDA {RS_M},x
  ORA #$E0
  STA {RS_M},x
  DEX
  BPL -
  LDA #0
  STA {RS_FORCE}
+
  LDA $CF                       ; bits 0-3: pulse 1, pulse 2, triangle, noise belong to a sound effect
  STA {RS_T}
  LDX #0
  LDY #0
.pulse:
  LSR {RS_T}
  BCS .taken
  JSR Rs_Volume
  STA $4000,y
  LDA {RS_M},x
  ASL
  BPL +
  PHA
  LDA {RS_R1},x
  STA $4002,y
  PLA
+
  BCC .taken
  LDA {RS_R2},x
  STA $4003,y
.taken:
  LDY #4
  INX
  CPX #2
  BNE .pulse
  LSR {RS_T}
  BCS .noise
  LDA {RS_ATT}
  CMP #10
  LDA {RS_R0}+2
  BCC +
  LDA #0                        ; faded low: the triangle has no volume
  STA {RS_FORCE}
  INC {RS_FORCE}
+
  STA $4008
  LDA {RS_R1}+2
  STA $400A
  LDA {RS_M}+2
  AND #$A0
  ORA {RS_FORCE}
  BEQ .noise
  LDA {RS_R2}+2                 ; (this write starts the linear counter: also when it is switched on or off)
  ORA #$08
  STA $400B
.noise:
  LSR {RS_T}
  BCS .samples
  LDX #3
  JSR Rs_Volume
  STA $400C
  LDA {RS_R1}+3
  STA $400E
  LDA {RS_M}+3
  BPL .samples                  ; (bit 7: only when everything is written again)
  LDA #$08
  STA $400F
.samples:
  LDX #0
  LDA {RS_ATT}
  CMP #10
  BCC +
  INX
+
  LDA {RS_R0}+4
  STA {BS_NOTE}
  CPX {BS_OFF}
  BNE .strike
  LDA {RS_HELD}
  ORA {RS_M}+4
  BEQ .out
.strike:
  STX {BS_OFF}
  LDA #0
  STA {RS_HELD}
  JMP Bass_Sound
.out:
  RTS

Rs_Volume:                      ; X = channel -> A = its volume register, less the fade
  LDA {RS_R0},x
  AND #$0F
  SEC
  SBC {RS_ATT}
  BCS +
  LDA #0
+
  STA {RS_V}
  LDA {RS_R0},x
  AND #$F0
  ORA {RS_V}
  RTS

Rs_Songs:                       ; the song's header address, then bank and address of each stream
  db {SONG_STE_HL},{SONG_STE_HH}
  db {SONG_STE_p1_BANK},{SONG_STE_p1_LO},{SONG_STE_p1_HI}
  db {SONG_STE_p2_BANK},{SONG_STE_p2_LO},{SONG_STE_p2_HI}
  db {SONG_STE_tri_BANK},{SONG_STE_tri_LO},{SONG_STE_tri_HI}
  db {SONG_STE_noise_BANK},{SONG_STE_noise_LO},{SONG_STE_noise_HI}
  db {SONG_STE_bass_BANK},{SONG_STE_bass_LO},{SONG_STE_bass_HI}
Rs_SongsEnd:
  warnpc $9601                  ; the samples' note tables (tools/dmc_bass.py TABLES), to $9777
org $9778
  db $E0,$16,$97,$78            ; the driver's silent song: a long rest, again and again
org $977D                       ; track $03 (Drill Man's stage): only pulse 1 has a part
  db $00,$97,$78,$00,$00,$00,$00,$00,$00
