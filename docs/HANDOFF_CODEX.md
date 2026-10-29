# Handoff to Codex (from Claude, 2026-10-29)

The user is passing the next work to you. Read `CLAUDE.md` and `docs/ACTIONS.md` first
(working agreement, claims table, emulator rule: Mesen decides pass/fail, cynes only for
probing). Repository state at handoff: `main` at the commit that adds this file; full Mesen
suite last passed on `912e74e` (Curly) apart from the known intermittent `verify_bossbar`
Pharaoh case (MM4 boss randomness; passes on rerun).

## 1. Main task: Shovel Knight replaces Drill Man; Drill Man's stage plays "Strike the Earth!"

User request, verbatim: "I would like to replace drill man with the shovel knight from
shovel knight and have there stage theme be strike the earth".

### Assets (the user must give them to you; they are not in the repository)
Claude received these as uploads in its own container; you will not see them. Ask the user
to attach them to your session:
- **Sprite sheet:** "PC / Computer - Shovel Knight: Treasure Trove - Playable Characters -
  Shovel Knight" (Spriters Resource asset 67117). 560x3514 PNG, 43 colours, frames about
  32x32 on solid green (0,255,0) cells over a teal (0,128,128) background. Main colours:
  black outline, white, light blue (56,192,252), blue/teal (0,136,148), orange horns
  (252,160,72), greys (96,96,96)/(120,128,132), reds (140,24,0)/(252,56,0).
- **Music NSF:** "Shovel Knight OST" by Jake Kaufman, 51 tracks, **VRC6 expansion**
  (header byte $7B = $01), banked (4 KB pages, $5FF8-$5FFF), load/init $8000, play $8003.
- **WAV:** "Shovel Knight OST - Strike the Earth (Plains of Passage)", 48 kHz stereo, 97.7 s.
- Do not commit any of them (Yacht Club Games / Jake Kaufman material). Generated data
  derived from them follows the same pattern as the Cave Story conversions (generator
  script committed, source asset path supplied by the user, e.g. via an environment
  variable or a gitignored `assets/` folder).
- spriters-resource.com blocks automated download (Cloudflare check); don't work around it.

### Music
- `tools/nsf.py` (committed): runs an NSF track on `tools/cpu6502.py` and logs 2A03 and
  VRC6 register writes per frame; `channel_states()` gives frequency/volume/duty per
  channel (`p1 p2 tri noise v1 v2 saw`); `render()` writes a rough WAV.
  `python3 -I tools/nsf.py <nsf> <track> <seconds> out.wav`.
- Track identification: pitch-class profiles of all 51 tracks vs the WAV: **track 4**
  best (similarity 0.72; next best 0.59). Very likely "Strike the Earth!", **not yet
  confirmed by ear** - render it and ask the user before arranging.
- Arrangement: MM4's driver has the 2A03 channels only (square 1, square 2, triangle,
  noise). The VRC6 parts (two pulses, sawtooth) must be folded in by hand, as Claude did
  for Eyes of Flame (8 Organya tracks -> 4 channels). Follow `tools/eyes_of_flame.py`
  (arrangement), `tools/music.py` (MM4 format encoder/decoder), `tools/apu_render.py`
  (renders through MM4's own driver), `tools/test_music.py`, and `docs/MUSIC.md` (format,
  instrument choices: avoid instruments $04, $0E, $0F, $18).
- **Where the song lives:** MM4's driver runs with its banks ($1E/$1F) mapped, so a song
  must be in battery RAM or in the driver banks. Eyes of Flame is copied at the title to
  battery RAM **$6100-$7522**, and nothing else may use that range (`test_music.py`
  enforces it; `verify_bossmusic.py` checks it in play). Free battery RAM: $60A7-$60FF,
  $7523-$75FF, $78D0-$7FFF (about 2.1 KB total; $7600-$78CF is the menu's tile buffer).
  If "Strike the Earth!" doesn't fit, options: (a) copy it into $6100+ when Drill Man's
  stage starts and copy Eyes of Flame back before the boss theme (the two never play at
  once); (b) free space in banks $1E/$1F; (c) shorten the loop. Decide and record it.
- Still to find: Drill Man's stage track id and where MM4 picks a stage's track
  (stage table / `$22`). Drill Man is stage 2.
- Test: extend `test_music.py` (pitches follow the NSF parts, loops) and add a Mesen check
  that the track plays in Drill Man's stage and that the boss theme is still intact.

### Boss
- Drill Man = object type **$7E** (`tools/test_weapons.py` BOSSES). Still to map: his
  AI entry ($3A8683/$8753 by type, bank $3A85B3), sprite bank ($3EDFFA + type), anims,
  tiles (boss-room CHR), palette, HP handling ($BF, 28), intro screen name and portrait
  (stage select + boss intro), weapon-get/reward screen (Phase 9 gives the **Whimsical
  Star** for Drill Man; keep that unless the user says otherwise).
- Proven pattern for a new look on an existing object: `tools/curly2chr.py` +
  `hack/curly.asm` (Curly in place of Eddie): a sprite bank of its own (patch $3EDFFA for
  the type), tiles streamed into the object's tile slots through MM4's PPU queue
  ($0780, 32 bytes a frame, only when $19 == 0), keep MM4's frame counts where the AI
  reads frame numbers. Free expansion banks start at $4D (used: $40-$4C).
- Shovel Knight has no source code to port. **Write a fight proposal and get the user's
  approval before coding** (e.g. walk + shovel swing, jump with the bouncing downward
  shovel drop, dash). Keep the boss beatable with every weapon (no weaknesses; damage via
  `Quote_Damage46`, MM4 boss invulnerability 48 frames) and fair with MM4's arena.
- Art limits: NES sprites 3 colours + transparent per palette; at most 8 sprites per
  scanline (Quote, shots and the HUD share it); his ~32-px width is 4 sprites. The horns
  (orange) and armour (blues) need two palettes; show the user a colour preview first
  (as `docs/balrog_preview.png` / `docs/curly_preview.png` were done).
- Tests: a `verify_shovel.py` in Mesen (boss room via `goto_boss("drill")`, spawns, his
  moves happen, every weapon hurts him, he can be beaten, reward screen), plus the full
  suite before any ROM goes to the user.

### Stage look (optional, ask the user)
Claude offered: recolour (palettes) or retile Drill Man's stage towards Shovel Knight's
Plains; new layouts are high-risk (route audit). Not decided.

## 2. Claude's open claims, released to you
Both are in the claims table as Claude's; treat them as yours now.
- **Phase 11 menu polish**, remaining items (see `hack/menu.asm`, `tools/menu2chr.py`):
  - items Quote doesn't own leave gaps in the ITEM grid; Cave Story packs owned items
  - the REST icon (Quote's head) is pale; the mockup shows red/white
  - the bottom description line lacks the weapon name ("FIREBALL LV1 EXP 4/10" in the mockup)
  - a stray white line under the name row (the EXP box's top edge)
- **Booster 2.0 polish** (`hack/booster.asm`): exhaust carets (no free resident tiles),
  the boost sound ($2A is a placeholder, never chosen by ear), Cave Story's water speed
  limit (0x2FF) not applied.

## 3. Known caveats
- Curly (`verify_curly.py`) is checked with a placement fixture; Eddie's real rooms have
  not been reached by play. Her tiles overwrite sprite tiles $E0-$EF while she is present.
- `verify_bossbar.py` Pharaoh case is intermittent (boss AI randomness).
- Rules learned the hard way: shown map objects need `$0528` bit 4; battery-RAM variables
  must stay out of $6100-$7522; boss/stage features must be checked on `build/vanilla.nes`
  before calling odd behaviour a bug.
