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
- No two notes in quick turns on the triangle (2026-12-22, after the user heard "a bubble machine" and "a loud pulsing" in Strike the
  Earth): it has no volume, so a trill on it bubbles at full level. Movement of 9-32 a second in the 400-900 Hz band, source / before /
  now: Grasstown 896-1023 5 / 40 / 2%; Eyes of Flame 128-255 8 / 17 / 4%, 256-383 7 / 29 / 4%, 512-639 6 / 18 / 6%.
- Grasstown ($59:$8000, 3,631 of 4,096 bytes): pulse 1 melody, answer, high pad, last melody; pulse 2 ostinato, chord 1, arpeggio
  and echo; triangle ostinato, chord 2, counter line, low pad; from 896 half of each note of the high pad, then of the low one. Chords alternate every 3 ticks on
  pulse 2 at 512-639. Track 3 heard 63 -> 100%, track 4 52 -> 99%.
- Eyes of Flame (bank $42 -> $6100, 2,919 bytes): pulse 1 chord top, lead, track 5's melody at 384-511, echo and second guitar in
  the rests; pulse 2 chords and echo; triangle second guitar, the chord bottom at 384-511, else track 5's long line, held. The second
  guitar has its own channel for 102 of 358 notes, otherwise it doubles the bass. Tracks 3, 5, 7: 59, 81, 65 -> 94-100%. Track 4, the chord bottom (B, which the bass
  also has an octave down): 61 -> 60%, 81% counting the bass; it was 98% while it took turns with the long line.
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


# The songs arranged from the user's MIDIs (2026-12-22): common points

MMZ3 boss, Straight Ahead and Last Cave: one tool each, the MIDI in an environment variable, otherwise the committed
`hack/gen` file is kept. All three have the bass on the sample channel (`tools/dmc_bass.py`), so the drums no longer cut it
and the triangle carries a part that had no channel. `Fortress_Read` (`hack/music_ste.asm`) maps the song's $C000-$FFFF
pages to its banks by `$60B3`, which `Running_Init` sets from the song's header.
- `python3 -I tools/test_custom_music.py` with the MIDIs set: every source note in the driver's own output. Heard: MMZ3
  gtr 98%, stab 98%, lead and bass 100% (75% of the 8 opening hits: a run of notes under two frames); Straight Ahead 95-100%;
  Last Cave 99-100%.
- `python3 -I tools/verify_custom_music.py [ahead cave mmz3 madf]` (Mesen, ~3 min): the sample notes in order and on time while
  the stage or fight runs, the triangle's notes for the two fortress songs.
- The triangle and the samples have no volume, so a quiet part put there comes out loud (Strike the Earth, 2026-12-22: "a loud
  pulsing"). Compared by ear-weighted level with each MIDI on a General MIDI sound set, against everything sounding at the
  time: MMZ3's triangle is 2-5 dB over its bass part and under the guitars; Last Cave's is within 3 dB of the square bass and of
  the counter-melody; Straight Ahead's within 3 dB of the chords, 4-6 dB over the brass's lower note (5-frame stabs, level
  with the upper note on pulse 2). Held triangle notes cut by a drum's thump: under one in two seconds in all three.

# MMZ3 boss theme (the eight stage bosses, track $11 on stages 0-7)

User, 2026-12-22: "Use this track for all normal boss fights". `tools/mmz3_boss.py` (`MMZ3_BOSS_MID`) ->
`hack/gen/music_mmz3_boss.asm`, 13,306 bytes, header $9B8C, `$60B3 = 6`: $C100 bank $4C:$B100, $D000/$E000 bank $43, $F000
$48:$B600; bass $4D:$B600. `Running_Init` swaps track $11's header on stages 0-7; the fortress bosses keep Eyes of Flame.
- 150 BPM, 72 sixteenths of intro, then a loop of 546.
- Pulse 1: the guitar's fifth, the second guitar's stabs (struck from the lower note up), the lead with its bends. Pulse 2: the
  guitar's root; at 310-502 root and fifth alternate every 2 ticks. Triangle: the stabs' lower note and the guitar's fifth, else the
  bass an octave up; kicks and snares as two-tick thumps. Samples: the bass as written.
- Not in the MIDI: listed at the top of the tool.

# Straight Ahead (Dr. Cossack's stages 8-11, track $08)

`tools/straight_ahead.py` (`STRAIGHT_AHEAD_MID`) -> `hack/gen/straight_ahead.asm`, 14,586 bytes, header $9B70, `$60B3 = 4`: banks
$56, $58, $5B, $79 (each at $B000); bass $49:$AFF6. Version 6: the fifth version (lead and rhythm of 2, chords and
backing of 3: "mix v2 and v3 fully", "not layered") with the fifth channel.
- 160 BPM, 48 bars, the whole song loops.
- Pulse 1: guitar chords and chugs, the verse's top line with echoes, the chorus melody an octave up. Pulse 2: the brass's upper note
  and its echo, the second note of the charang chords, the drone, the bass chord's root. Triangle: the brass's lower note, the lowest
  note of the charang chords, the fifth of the bass chords, thumps, toms in the fills. Samples: the bass an octave up (31-78 Hz as
  written is below what the samples do well).

# Running Hell v2 (Blood Stained Sanctuary, stage 15)

The stage requests $16, shared with the Balcony. Running_Init selects header $9A33 and mode 8 only for stage 15.
The other fortress tracks and boss music keep their existing headers. After ROM expansion,
`tools/sanctuary_music.py` installs the native arrangement from `tools/running_hell.py` and Hell.org,
including its solo and DMC bass. The standalone NSF exporter uses this same arrangement.
The 25 bank bytes at $9A01 and 25 page bytes at $9A1A map successive 512-byte blocks.
Run `python3 tools/test_sanctuary_music.py` and `python3 tools/verify_custom_music.py hell cave mmz3`.

# Last Cave (Doctor stages 12–14, tracks $09 and $16)

`tools/last_cave.py` (`LAST_CAVE_MID`) -> `hack/gen/last_cave.asm`, 8,649 bytes, header $9B80, `$60B3 = 5`: banks $40, $59, $74
(each at $B000); bass $48:$A600.
- 129 BPM, 8 bars of intro, then a loop of 40.
- Pulse 1: the square bass line in the intro, then the melody, with the square bass or the counter-melody in its rests. Pulse 2: the
  sawtooth sixteenths, with the counter-melody softly between them at bars 25-40. Triangle: the square bass an octave up (bars 9-24),
  then the lower part of the counter-melody (two parts an octave apart). Samples: the bass as written. The MIDI's volume
  changes become volume steps.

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
`tools/mad_forest_music.py` (`CV3_DIR` = the disassembly's "Castlevania 3" folder, not committed) -> `hack/gen/music_mad_forest.asm`,
3,414 bytes in bank $74:$B200 after Last Cave, read as $C200+ with `$60B3 = 7`; kicks $4E:$A151.
- It interprets Castlevania III's own song data (bank_8A channels `off_ch_00/01/02/05_*_50_mad_forest`) as CV3's driver
  (`bank___8001_875D.asm`) does: note = pitch nibble + length nibble (length = speed x (n + 1) frames), C = rest, D =
  speed/instrument, E0-E5 octave (E5 lowest), EA transpose, FB/FE repeat, FD call/return, FE FF jump. All channels loop after
  2688 frames (384 sixteenths of 7 frames); MM4 plays 7.014 frames a sixteenth. Pitches are exact.
- Pulses follow CV3 frame by frame: attack, one volume step a frame, sustain, the low release with its echo of an earlier
  note, vibrato after its delay. Two instruments of our own sit in empty slots of MM4's table. CV3's volumes of 1-4 disappear
  under MM4's effects, so the pulses are 4.5 dB up; the triangle, which has no volume, is therefore 4.5 dB lower against them than in
  CV3, never louder.
- Triangle: CV3's linear counter lengths. Noise: CV3's drum effects. CV3's DPCM kick: an own bass drum sample ($3F:$EF40).
- Not carried over: the 12.5% duty of each note's first frame, releases under 2 ticks.
- Checks: `tools/test_mad_forest_music.py` (CPU: every CV3 note against MM4's driver, two passes; `CV3_DIR` for the source part),
  `tools/verify_mad_forest_music.py` and `tools/verify_custom_music.py madf` (Mesen).

## The Doctor stages' three songs (2026-12-23)
Own arrangements from CSE2's Organya files for the NES channels; nobody has judged them by ear yet, only the checks below.

| Song | Track | Where | Made by | Checks |
|---|---|---|---|---|
| Hero's End (Requiem.org), first sentence | `$44`, one-shot, 384 frames like the `$3B` it replaces | Doctor stage map | `tools/heros_end.py` | `test_heros_end.py`, `verify_heros_end.py` (Mesen) |
| The Way Back Home (Ending.org), in the manner of MM4's `$13` | `$13` | the ending: the train ride with the staff's names (asked for `$0B` before), and on without a break through the credits roll (docs/CREDITS.md) to MM4's fade before PRESENTED BY CAPCOM (269 s) | `tools/way_back_home.py` | `test_way_back_home.py`, `verify_way_back_home.py` (Mesen) |
| Last Battle (LastBtl3.org), five channels | `$45` as before; on stage 15 `Final_Pick` gives it this song's header | Ballos, all four phases | `tools/last_battle.py`, `hack/last_battle.asm` | `test_last_battle.py`, `verify_last_battle.py song death defeat` (Mesen) |

- MM4's own ending song, track `$0B`, is still in the ROM but nothing asks for it (`$1B:$A1D1` holds the number).
- Each generator's head comment says what is from the source and what was added.
- The songs' data is spread over free ends of banks; `tools/boss_pages.py` (`FREE`) hands out free space too. Before adding to
  either, check both lists: they collided once (`$27:$BAB1`).

## Sound effects of the AI agents' fight (2026-12-24)
Ids $57-$72, made by `tools/agents_sfx.py` (names, priorities and curves there), passed on by `hack/wire_sfx.asm` to a player in RAM ($7900) that the fight loads
(`Ag_LoadSfx`, banks $6B-$6D at $8EC0). They exist only during that fight. Each is a placeholder rest for MM4's driver plus a register stream for `Mario_SfxFrame`.
A placeholder with channel mask 0 makes MM4's driver loop for ever, so the player refuses one. Test: `python3 -I tools/test_agents_sfx.py [out.wav]`.

## Data centre, stage select, stage start (Claude, 2026-12-24)
The user's three Mega Man Unlimited recordings (Yokuman's stage, stage select, stage start; not committed), written down as scores: `tools/datacenter_music.py`
(stage 4, track `$02`) and `tools/mmu_music.py` (tracks `$10` and `$0F`), which also places all three -> `hack/gen/mmu_music.asm`.
- **Reader:** `$60B3` = 13, `hack/mmu_music.asm` (bank `$1E`, old data of track `$02`). The songs share one line of addresses from `$C000`, cut into 11 pieces in
  free places of banks `$1D/$1F` (old songs no table points at) and `$48/$59/$5E/$60`; 213 bytes are left. `Bass_Songs` moved to `$1E:$95C0`.
- **Read cost matters.** The first version searched the pieces from the front, as Last Battle's reader does: 23000 cycles in the worst frame of the stage select,
  the next interrupt came inside that one, and the game hung. `Mmu_Page` looks the piece up. Last Battle still searches (its worst frame is the heaviest of all songs).
- **`$0D v` is a pitch slide**, not a vibrato: towards the new note in a straight line of the period, v / 2 timer steps a frame from C3 to B3 (timer 452-904), half
  of that in each octave above; at most 127. A tied note with `$0D 0` keeps the OLD pitch: slide, or strike the note again. Toms, scoops, the zap and the
  yoku block's sound are such slides (`datacenter_music.fall`).
- **Tests:** `python3 -I tools/test_mmu_music.py [--baseline old.nes [part/of]]` (CPU: every note against the scores; other tracks unchanged),
  `python3 -I tools/verify_mmu_music.py` (Mesen: from the title by controller, the notes and their frames, past the loop, pause, buster).

## Weapon get, menu, "Tyrant" (Claude, 2026-12-26)
`tools/mmu_menus.py`: scores and arrangement; `tools/mmu_music.py` places them with the three songs above (same reader).
- GET (track `$14`, 178 BPM, 16 bars) and MENU (track `$0D`, 112 BPM, 4 bars and a loop of 20) come from the user's Mega Man Unlimited recordings (not committed). Both are chip music, so the voices were read off
  with a non-negative fit of pulse and triangle spectra per sixteenth. Pitch likeness to the recordings 0.92 / 0.92.
- TYRANT (track `$07`, 93.75 BPM, 16 bars) is Cave Story's `Dr.org`: one deep voice and drums. Triangle at pitch, pulse 1 an octave up, pulse 2 softly two up.
- A song without an intro never gets its tempo from `voices.encode`: make the first bar the intro and play it again at the end.

