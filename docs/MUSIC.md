# Eyes of Flame (boss theme)

Source: `tools/eyes_of_flame.py` (arrangement), `tools/music.py` (Organya reader, MM4 music decoder/encoder), `tools/apu_render.py` (runs MM4's own sound driver on the 6502 interpreter and renders a WAV). Tests: `python3 tools/test_music.py` (10 checks, all pass). Listen: `build/audio/eyes_of_flame.wav`, rendered from the built ROM.

## How it gets into the game
- Cave Story's `FireEye.org`, arranged after a reference NES cover (aligned and compared with `tools/ref_analysis.py`):

  | NES channel | Intro (8 bars) | Main section |
  |---|---|---|
  | Square 1 | chord, top note | lead (track 6, accents kept); quiet chord arpeggio in the lead's rests |
  | Square 2 | chord, bottom note | the lead's one-step echo (track 7); the strings (track 5) where the echo rests; else chord arpeggio |
  | Triangle | bass (track 1) | bass |
  | Noise | kick / snare / toms / hats (tracks 8-11), each with its own instrument and volume | same |

  Everything sits an octave above Organya key + 24, as in the reference cover.
- Instruments were chosen by measuring every MM4 instrument through the driver (`$10` sustain with gentle vibrato for the lead and echo, `$19` slow swell for the strings, `$12` sharp hit for chords and kick, `$01` decaying hit for snare and hats). Instruments `$04`, `$0E`, `$0F` and `$18` have large built-in pitch swings and are avoided.
- Tempo is the original's: 80 ms per step = 187.5 BPM, with a step as a sixteenth note (6 driver ticks, tempo `$01.40`). The 8-bar intro plays once, then the main section loops, as in Cave Story.
- The song (5,155 bytes) lives in expanded bank `$42`. The title menu copies it into battery RAM at `$6100`.
- MM4's sound driver reads any song address below `$C000` directly, so it plays the song from RAM **with no driver changes**. Only track `$11`'s 9-byte header changes, to point its 4 channels at the copy.
- Track `$11` is the theme for every boss except stage `$0F`'s, which uses track `$45` and is unchanged.

## MM4 music format (Capcom, as decoded here)
| Byte | Meaning |
|---|---|
| `$20-$FF` | note: bits 7-5 = length (3, 6, 12, 24, 48, 96, 192 ticks; quarter note = 24), bits 4-0 = pitch within the octave (0 = rest) |
| `$00` / `$01` / `$02` / `$03` | toggle triplet / toggle tie / dot next note / toggle octave+2 |
| `$04 f` | set flags · `$05 hi lo` tempo (ticks per frame, 8.8) · `$06 g` gate (note held g/256 of its length) |
| `$07 v` / `$08 i` / `$09 o` | volume / instrument / octave |
| `$0A t` / `$0B t` / `$0C d` / `$0D v` | global transpose / channel transpose / detune / vibrato |
| `$0E-$11 n hi lo` | loop counters 0-3 (repeat n more times) · `$12-$15 n hi lo` loop breaks |
| `$16 hi lo` / `$17` | jump / end · `$18 d` duty |

Pitch: squares play MIDI = 12 × octave + p + 23, the triangle an octave lower, and the noise period index is 16 − p. The per-channel timer is one byte, so no single note piece may exceed 255 ticks. The first render caught this: a dotted whole note wrapped around and cut the intro short.

# Strike the Earth! (Shovel Knight's stage, Drill Man's slot, track $03): a register song

From the user's Shovel Knight NSF, track 4 (2026-12-22; not committed). `STRIKE_NSF=<nsf> python3 -I tools/strike_nsf.py` writes
`hack/gen/music_ste.asm`; without it the committed data is kept. It replaces five arrangements of a MIDI, all of which the user
heard notes missing from: that MIDI has more than three pitches above the bass 57% of the time.

- The song is not notes for MM4's driver but the sound chip's registers, frame by frame, so vibrato, volume curves and duty
  changes are the original's. The NSF has eight voices (the NES's four and three of the VRC6). Five NES channels only, no add-on
  chip (user: "extra compatability").
- Pulse 1: the lead, exact in all 4,574 frames where its volume is over 2. Pulse 2: the arpeggio, exact in all 4,150. In their rests
  of 8 frames or more they play other notes of the pad, at a 12.5% duty. Triangle: the bass line and its kicks, exact. Noise: exact.
  Samples (fifth channel): the pad, which is the three VRC6 voices and always one chord: one held note of it, on soft looped samples
  in two sizes that follow the original's volume (loud from 7 up, silent under 1.5).
- History: the pad was first on the triangle, one note a frame (user: "a bubble machine is in the background"), then one held note
  (v7; user: "a loud pulsing in the background, I think it's the triangle"). The original pad is a 1/16-duty pulse that fades from
  volume 10 to 2; the triangle has no volume, so it droned at full level and every kick cut it. Never put the pad on the triangle.
- Measured against the NSF (level of a band, and its movement 1-12 times a second as a share of the whole song):
  350-700 Hz -10.6 dB / 10.5%, v7 -7.1 / 13.2, v8 -8.8 / 11.6; 40-160 Hz movement 21.1%, v7 25.8, v8 23.1. Fast movement (the bubble,
  14-32 a second, 400-900 Hz): 7.3%, v6 14.2, v8 7.7. Notes less than 6 dB over the spectrum around them: lead, arpeggio and bass 0%,
  the pad's voices 21, 7 and 26% (v7: 22, 5, 24): one of its three notes at a time is what five channels leave.
- `tools/register_song.py`: format, packing (repeats inside repeats, 4 deep) and the decoder that checks it. 750-frame intro, then
  a 5,120-frame loop; 8,309 bytes in banks $54, $5E, $60.
- `hack/register_song.asm` (bank $1E:$9080-$9777, Toad Man's unread song data; state at $7000-$7070): MM4's driver plays a silent
  song ($9778) and keeps doing effects, fades, pauses and stops; the player writes the channels that no effect uses ($CF) and
  writes everything again after an effect or a pause ($7001).
- Checks: `tools/test_register_song.py` (CPU: every frame of the intro and two passes, pause, fades, stop, restart, next song;
  `STRIKE_NSF` also compares with the NSF), `tools/verify_register_song.py` (Mesen: in play, menu, death, boss fight).

# The fifth channel (samples) as a bass

User, 2026-12-22: "allow the fifth channel from now on for all tracks". `hack/dmc_bass.asm` plays a bass line on the sample channel
beside MM4's driver; `tools/dmc_bass.py` makes the looped samples and encodes a line (`emit`). Samples: $3F:$E840-$EEBF, the bass
drum $EF40; note tables $1E:$9600 (behind the register player). Bass: six loops, E1-E4 within 13.5 cents, except F1, C#4 and D#4,
which no song uses (`emit` refuses them). Pad (`pad()`, Strike the Earth only): seven loops in two sizes, 22 notes within 22 cents.
The channel has no volume; a sample's size is its loudness. A song is recognised by its header in the `Bass_Songs` table. The samples disturb controller reading, so `Pad_Read`
($3E:$C37D) reads twice. `tools/heard.py` measures how much of each part is audible; `tools/verify_fifth_channel.py` (Mesen) checks
the notes in play and 1,400 controller readings.

# On to Grasstown and Eyes of Flame: all parts, bass on the fifth channel (2026-12-22)

Both from CSE2's .org files (`tools/on_to_grasstown.py`, `tools/eyes_of_flame.py`); `tools/voices.py` places the parts and writes
repeats once with the driver's four loop counters. Bass streams $5C:$B633 and $5B:$A8ED.
- Grasstown ($59:$8000, 4,005 of 4,096 bytes): pulse 1 melody, answer, high pad, last melody; pulse 2 ostinato, chord 1, arpeggio
  and echo; triangle ostinato, chord 2, counter line, low pad. Chords alternate every 3 ticks on pulse 2 at 512-639, pads on the
  triangle from 896. Track 3 heard 63 -> 100%, track 4 52 -> 99%.
- Eyes of Flame (bank $42 -> $6100, 3,620 bytes): pulse 1 chord top, lead, track 5's melody at 384-511, echo and second guitar in
  the rests; pulse 2 chords and echo; triangle second guitar, then track 5's long line in turns with the chord bottom. The second
  guitar has its own channel for 102 of 358 notes, otherwise it doubles the bass. Tracks 3, 4, 5, 7: 59, 61, 81, 65 -> 98-100%.
- Checks: `tools/test_grasstown_music.py`, `tools/test_music.py` (CPU, every note), `tools/verify_song_channels.py` (Mesen).

# On to Grasstown (Misery/Toad stage, track $01): the first version (2026-10-30, history)

`tools/on_to_grasstown.py` arranges CSE2 `Weed.org` into two pulse channels, triangle
bass and noise percussion. The melody/octave answer and harmonic movement come from
the source notes, with the original 256-step intro and 768-step repeat. The user
approved `build/audio/on_to_grasstown.wav` after listening (2026-10-30).

The compressed 3,463-byte song is in bank $59, virtual $F000-$FFFF. The stage uses
track $01 (native header $1E:$9073); track $02 was an initial assignment error caught
by the live checkpoint checks. No extra battery RAM is used.

`tools/test_grasstown_music.py` checks actual MM4 driver pitches (263 lead, 461
harmony/countermelody, 328 bass note midpoints), tempo, loop repeat and noise. An
optional baseline comparison confirms Strike the Earth still produces identical
driver output. `tools/verify_misery_stage.py` checks the live stage track at all three
checkpoints and the switch back to the shared Eyes of Flame boss theme.


# MMZ3 boss theme (the eight stage bosses, track $11 on stages 0-7)

User, 2026-12-22: "Use this track for all normal boss fights". `tools/mmz3_boss.py` (`MMZ3_BOSS_MID`; committed data
otherwise) -> `hack/gen/music_mmz3_boss.asm`, 14,349 bytes, `$60B3 = 6`: $C100 bank $4C:$B100, $D000/$E000 $43, $F000 $48:$B600.
`Running_Init` swaps track $11's header on stages 0-7; the fortress bosses keep Eyes of Flame. The MM11 section below is
history: its tool and data are no longer built.

# MM11 boss theme (the eight Robot Master fights)

- User, 2026-11-07: the supplied "MM 11 - Boss Theme [8 bit]" NSF (WeaseL) is the boss theme
  of every Robot Master fight, Doc Robot included. It replaces Doc Robot's Flower Man theme
  (tools/flower_man.py and its data removed); the fortress bosses keep Eyes of Flame.
- tools/mm11_boss.py (source: MM11_BOSS_NSF, default build/mm11/MM11_Boss_Theme.nsf,
  untracked) -> hack/gen/music_mm11_boss.asm: 2A03 only, so pulse 1 / pulse 2 / triangle /
  noise map one to one. Sixteenth = 5.5 source frames (onset fit), 85-sixteenth intro then a
  588-sixteenth loop (~54 s), in bank $43 ($E000 window, Flower Man's former bank).
- Refined (user, 2026-11-07: "refine it further"), each choice scored by rendering through
  MM4's driver against the source frame by frame (pitch agreement, volume error):
  half-sixteenth timing (3 driver ticks) for pulses and triangle, so fast runs and the
  triangle's kick sweep (taken from each half-step's first frame) survive; instrument $1A,
  gate $F0 on both pulses (best of $00-$1F; the first version's $11 was among the worst);
  pulse volumes rounded to 15/12/9/6 and the lead's own duty per note; drums at 9/6/3/1.
  Only changed style commands are written (music.DIFF_STYLES) to fit 8 KB: 7,489 bytes.
  Lead 0.79 -> 0.88 pitch agreement, volume error 3.8 -> 1.8; bass 0.60 -> 0.74; drum onsets
  0.64 -> 0.74. Over 73 s the driver's tempo step (5.505 vs 5.5 frames) drifts ~4 frames;
  lead agreement stays 0.85-0.99 per 10 s window, 0.92 after the loop restarts.
  Not reproduced: vibrato, slides, one-frame grace notes.
- hack/music_ste.asm Running_Init: on stages 0-7 ($22 < 8) track $11's header is swapped
  for the MM11 header and $60B3 = 2 routes its $E000+ reads to bank $43 (Boss_Check).
- Checks: tools/verify_bossmusic.py (Mesen: Mario's and Doc Robot's fights play it; the Eyes
  of Flame battery copy stays intact); tools/test_music.py renders Eyes of Flame on a fortress
  stage (apu_render.run_driver stage=8). Listen: build/audio/mm11_boss_theme.wav
  (`python3 -I tools/apu_render.py 11 75 build/audio/mm11_boss_theme.wav build/mm4quote.nes`).

# Mad Forest (Castlevania stage, track $05)
`tools/mad_forest_music.py` reads Castlevania III's own song data (the disassembly's
bank_8A channels `off_ch_00/01/02/05_*_50_mad_forest`) by interpreting the bytecode as
CV3's driver (`bank___8001_875D.asm`) does: note = pitch nibble + length nibble
(length = speed x (n + 1) frames), C = rest, D = speed/instrument, E0-E5 octave (E5 lowest),
EA transpose, FB/FE repeat, FD call/return, FE FF jump; the noise channel's nibbles are
drums. All four channels loop after 2688 frames (384 sixteenths of 7 frames). MM4
plays it at 6 ticks per sixteenth with tempo $00DB (7.014 frames per sixteenth, 0.2%
slow). Pitches are exact. Approximated: CV3's volume envelopes, release and vibrato
(MM4 instrument $11, gate $E0, CV3 volumes 7/8/9 -> 12/14/15, CV3 duty kept), the drums
(CV3's noise effects $02/$03/$05 as MM4 noise notes; its DPCM kick becomes a low noise
hit). Storage: bank $4B, read as $E000+ when `$60B3 = 3`, which `Running_Init`
(hack/music_ste.asm, moved to $1E:$9808) sets when track $05's header ($1E:$9FAB) starts.
Checks: `tools/test_mad_forest_music.py` (CPU: every CV3 note against MM4's driver, two
passes; CV3_DIR for the source part) and `tools/verify_mad_forest_music.py` (Mesen).
