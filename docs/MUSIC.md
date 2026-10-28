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
