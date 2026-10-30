# Shovel Knight replacement: review proposal

Portrait reference (2026-10-29 EDT): user supplied the close-up helmet/head image
in the Codex conversation and selected it for the boss portrait. Use its visor,
helmet and horn silhouette when preparing the NES portrait. Portrait conversion
and stage-select/intro integration are still pending; no portrait patch is claimed.

Source-based portrait preview: user then supplied Dialogue.png.zip. Its 36x36 PNG
contains exactly that image; foreground bounds [1,1,33,33] yield native32x32 art.
Run `python3 -I tools/shovel_portrait.py build/shovel/dialogue.png` to produce
256-byte CHR (16 tiles), 4x4 tile IDs, one attribute byte, four NES palettes and a
PNG decoded from those binary outputs. Default output: build/shovel/portrait/.
The quadrant palette choices are [2,3,0,0], attribute $0E. 53 source-mapped pixels
are approximated to obey four-colour limits per16x16 area. Green is removed as
background; no rescaling or image generation is used in the conversion. The
decoder roundtrip and a corrupted-bit detection check pass. Native32px and
nearest-neighbour512px PNGs are previews of actual encoded data, not ROM captures.
Scene palette allocation and stage-select/intro insertion still need integration.
Raw source and generated preview/binary files remain ignored.

Status: approved sprites and refined AI are integrated into the actual boss.
All 14 poses render through atomic, prefetched CHR buffers under standard NES
limits. Real shovel-tip contact is 4 damage; native body contact remains 8.
Name/portraits and stage music are still pending. **Stage design and tileset
mapping are assigned to Claude**, per the user; see
[HANDOFF_CLAUDE_STAGE.md](HANDOFF_CLAUDE_STAGE.md).

## Proposed fight

Replace Drill Man (stage 2, object `$7E`) with Shovel Knight in the existing arena.
Retain 28 HP, MM4's 48-frame boss invulnerability and existing weapon damage rules;
all seven retained weapons must be able to defeat him. Keep the Whimsical Star
reward and normal stage/boss progression.

| Move | Tell | Attack | Opening afterward |
|---|---|---|---|
| Advance and shovel swing | Slow approach, then 24-frame raised shovel | Short ground swing for 12 frames, aimed where Quote stood at windup | 30-frame recovery |
| Shovel drop | 24-frame crouch | Jump toward Quote's takeoff position, then plunge shovel-first; no tracking during descent | 36 frames after landing |
| Dash | 24-frame low stance | Short horizontal dash, limited by arena walls | 36-frame recovery |

Use a predictable swing -> drop -> dash cycle. Below half HP, the drop becomes
two clearly separated bounces, with retargeting only between jumps. Avoid
underground invulnerability, surprise offscreen strikes and additional projectiles.
Suggested initial damage for review: 8 contact, 4 shovel/dash; tune only if the
user agrees or testing exposes an unavoidable hit. These are proposed values,
not values already implemented. Initial motion/timing must be tuned in Mesen so
walking, jumping and the passive Booster all provide practical evasions.

Also replace Drill Man's stage-select/intro name and portrait. Keep the existing
stage terrain and stage palettes for the first implementation; the optional
Plains recolour/retiling remains undecided and outside this proposal.

## NES colour study

Run:

```
python3 -I tools/shovel_preview.py SOURCE.png build/shovel/nes-color-preview.png
```

The sprite ZIP supplied by the user contains the 560x3514 PNG described in the
handoff. It was unpacked to ignored `build/shovel/source.png`. The first preview
incorrectly selected a back-facing frame as a jump. The user identified row 6
as jump and row 7 as fall (source cells starting at Y175 and Y211); the revised
preview has separate jump/fall poses using those cells.

The revised generator removes sheet backgrounds, trims padding and limits width
to 32 pixels. It preserves the source's defining colour roles: black outlines,
deep-teal armour shadows, cyan armour, white visor/horn/shovel highlights, and
orange horns/handle. Two palettes are used:

- Body: `$0F / $1C / $2C` (black, deep teal, cyan).
- Accents: `$0F / $30 / $27` (black, white, orange).

Instead of recolouring a whole 8x8 tile by its majority colour, masked accent
pieces preserve white/orange pixels where blue pixels share a tile. A grid search
reduces redundant pieces and puts outline-only/horn regions in one piece where
possible. The current detailed study peaks at 7/8/8/7/6/5 sprites per scanline
for stand/walk A/walk B/jump/fall/drop respectively. **This is an art study, not
an integration-ready NES sprite layout.** Quote and shots still share the limit;
further packing or small source-faithful sprite edits must reduce that cost before
in-game validation. Do not claim the prior four-sprite budget for this revision.

Revised review image: `build/shovel/nes-color-preview-v2.png`.

Source art, NSF, WAV sample and preview PNG are intentionally untracked. This
follows the handoff's asset-handling requirement; the generator is committed.

## Music review and implementation plan

The supplied NSF reports Shovel Knight OST / Jake Kaufman, 51 tracks, VRC6.
`tools/nsf.py` rendered a 20-second **track 4** sample to
`build/shovel/track-04-preview.wav`. It is a rough NSF render for identification,
including the expansion channels, not the final MM4 arrangement. Claude's earlier
pitch match identified track 4 as the strongest candidate for Strike the Earth;
the user confirmed this is Strike the Earth on 2026-10-29. No reference WAV was attached in
this session, so that earlier comparison was not independently repeated.

Next, arrange the lead/harmony/bass/drums for MM4's two pulses,
triangle and noise, folding the VRC6 voices into those parts. Preserve the boss
music and its protected `$6100-$7522` RAM range. First measure encoded song size;
prefer separate nonoverlapping storage if it fits. If it does not fit, explicitly
record the stage/boss song-swap design and test restoration before integrating.
No overlapping song RAM or silent shortening of the loop is approved by this
proposal.

## Required validation after implementation

Mesen: actual boss spawn and moves, readable tells, damage with every retained
weapon, defeat/reward/progress, stage theme selection, and boss-theme restoration.
CPU: dispatch targets, damage/invulnerability contracts, palette/tile bounds and
music pitches/looping. Run affected and full regression suites before a release.
Current preparation only checks the sheet conversion and WAV output; it does
not claim a playable Shovel Knight build.

## Static integration mapping

Native stage initialization at `$3EC67F` indexes `$3EC85B` by `$22`,
then requests music via `$FF6BC` (which stores `$D9` before queuing sound).
Drill stage 2 selects track `$03`. This is a static disassembly/vanilla-ROM
reading; dynamic music-selection verification remains part of implementation.
Object `$7E` dispatches to `$38:B045` via the bank/pointer tables at
`$3A85B3 / $3A8683 / $3A8753`; its original drawing bank is `$0F` (the type-table address crosses into fixed bank `$3F`). No dispatch
or music table has been patched during preparation.

## Animated movement/attack preview

`python3 -I tools/shovel_motion_preview.py SOURCE.png build/shovel/boss-attacks-preview.gif`
creates a looping 9.2-second, 768x720 preview of walking, shovel windup/swing,
jump/drop, dash, recovery and the below-half-HP double drop. It uses the approved
row-6 jump and row-7 fall poses and the corrected five-colour rendering.
The extended swing cells keep their full source width so shovel reach is visible.

This is a labelled motion mockup in a neutral demonstration arena. The HP change
demonstrates the second phase; it is not a simulated hit. It is not Mesen footage,
does not implement boss collision/AI, and does not prove NES sprite-budget fit.
The orange landing marker stays locked during each jump. JSON frame metadata and
a contact-sheet PNG accompany the ignored GIF.

Dash pose correction (user): use the supplied three-frame strip sequentially:
first = low stance, second = ready to launch, third = dash. The preview divides
the existing 24-frame tell into 12-frame stance and 12-frame ready stages, then
holds the third pose throughout the 52-frame dash. These source cells are row
Y104, X128 / X170 / X212. Revised GIF: `boss-attacks-preview-v3.gif`.

Shovel-drop windup correction (user): use the front-facing raised-shovel pose
from source cell `(2,3142,56,3178)`. Reduce only its oversized blade-head region
from 18x22 to 10x12 with nearest-neighbour sampling, preserving its shaft
connection. Body, horns, hands and shaft stay at source scale. Use this pose
before the initial drop, low-HP double drop and between bounces. Dash poses and
all timing stay unchanged. Latest preview: `boss-attacks-preview-v4.gif`; close
view of the corrected NES pose: `drop-ready-nes.png`. Still a mockup, not ROM
integration or in-game validation.


## First in-game AI milestone

The object `$7E` AI dispatch now targets expansion bank `$4D`, with entry at
`$A000`. Only this object's AI bank and initial pointer are patched. The native
spawner, HP, weapon damage, 48-frame hurt immunity, defeat transition, boss clear
bit and Whimsical Star award remain in MM4's existing pipeline.

The AI uses per-object fields, never battery RAM:

| Field | Meaning |
|---|---|
| `$0468,x` | state timer |
| `$0480,x` | state 0-10 |
| `$0498,x` | horizontal target locked at takeoff |
| `$04B0,x` | ground Y captured from the native arena spawn |
| `$04C8,x` | remaining extra bounce |
| `$04F8,x` | native intro/HP-bar fill completed |

Cycle: 60-frame approach, 24-frame swing tell, 12-frame swing window, 30-frame
recovery, 24-frame drop tell, jump/drop, 36-frame landing recovery, 24-frame dash
tell, 52-frame dash, 36-frame recovery. Below 14 HP, the first landing instead
leads to a 12-frame bounce tell and a second jump, then normal landing recovery.
The dash's approved two-part visual windup will be mapped when its artwork is
integrated; the current AI timer covers the whole 24-frame tell.

Movement is bounded within the existing flat Drill arena (local X 24-232, native
arena page retained). Ground Y is captured from the spawn (176 in stage 2).
The jump launches at 3.75 px/frame with .125 px/frame-squared gravity and a
2.5 px/frame downward drop. Its horizontal target is locked at takeoff; it
approaches that target without retargeting during descent. This is tailored to
the existing arena, not a general terrain pathfinder.

Checks: `tools/test_shovel.py` (23 CPU checks), `tools/verify_shovel.py` (Mesen,
optional `moves` or weapon IDs `0 4 5 6 7 10 11`). Movement verification protects
player HP so it measures a complete cycle rather than a player's survival.
The low-HP case sets boss HP13 as an explicit fixture. Weapon checks protect
player HP/levels/ammo but leave boss damage and defeat handling real. Missile
and Blade use a controller-driven pursuit/aim fixture rather than firing from
a stationary starting position. These
fixtures do not establish a no-damage human playthrough or final fight fairness.

Current code SHA1: `db59af5adbc5f97cc10186e5ed84a684fd9938a9`. Mesen verified the complete state cycle, the conditional low-HP bounce and real
defeat/Whimsical Star award with all seven retained weapons. Logs are split:
`shovel-first-mesen.log` (movement cases and Polar Star),
`shovel-stationary-weapons-mesen.log` (Snake, Fireball, Bubbler and Spur pass;
its Missile/Blade timeout failures are superseded), and
`shovel-clear-diagnostic.log` (aimed Missile/Blade both pass). The initial fixed
post-KO wait was too short for these latter fights; the fixture now allows
2400 frames for the native post-KO/reward sequence. No AI change was needed to
resolve those test limitations. Logs: `build/shovel/code/`; captures: `build/shots/shovel_*`.

Next implementation work: actual approved art and palettes with a verified
sprite/CHR budget; real shovel attack shapes and proposed 4-damage attacks
versus native body contact; intro/select name and portrait; then stage music
integration. A labelled preview GIF is not evidence of any of those being done.


## Integrated sprite and AI checkpoint

Code build: `f1b8a476fad9def4fb8f9bcf80dba4b20064acbc`. The preceding
prototype section is historical; native Drill stand-in art has now been replaced.

- `tools/shovel2chr.py` packs the approved source poses; optional `SHOVEL_SHEET`
  regenerates data, otherwise fresh builds retain committed generated assets.
  Copyrighted character-sheet and NSF uploads are not included.
- Bank `$4E` contains the loader, metadata and 5,184 CHR bytes. Bank `$4F`
  contains buffer-specific metasprites, including a valid native spawn anim.
  The correct object draw entry is fixed bank `$3F:$E078`.
- Two 48-tile buffers use sprite tiles `$A0-$CF` and `$D0-$FF`. A 64-byte PPU
  queue stream prepares an inactive buffer while the displayed frame remains
  intact. Prefetch occurs during tells/recoveries. Ground timers wait for the
  requested visible pose; airborne movement continues during streaming.
- Transient cache fields `$60A7-$60AF` are outside protected music RAM. The early
  HUD hook loads art during spawn/intro; the AI also services the stream.
- Approach stops at close range before its tell; dash recovers at arena walls.
  The three user-selected dash poses map to stance, ready and dash. Row-6 jump,
  row-7 fall, normal-sized drop-ready shovel and the other approved poses render.
- Only five repeated shaft pixels were removed from the extended swing to keep
  its boss-only peak at eight sprites/scanline. Other defining details are retained.
  Standard NES overlap/total-OAM limits still apply; no relaxed emulator setting
  is required or enabled, and a flicker-free overlapping fight is not claimed.
- Owned invisible type `$7F` shovel-tip boxes activate only with the matching
  visible swing, descent or dash. They disappear outside attacks/after owner
  deletion. Native body damage stays 8; reused tip damage is 4 in both native
  and reward-aware contact tables.

Final verification: nine CPU suites, **443 passing checks**. Mesen: graphics58,
fight37, bossmusic2, menu29, Curly6 and all-stage starts17, **149 passing checks**.
All poses are observed, packed CHR matches before display, every metasprite piece
reaches OAM, palettes match the approved colours, actual tip/body collision damage
is checked, and all seven weapons defeat the boss and earn the Whimsical Star.
See `build/shovel/integration/*-final.log`, `graphics-final.log` and
`fight-final.log`; earlier failed probes are retained separately.

## Names, portrait, intro pose, music (Claude, 2026-10-30)
- Stage select: SHOVEL / KNIGHT and the user's 32x32 helmet portrait (background palette 3 = 0F 1C 2C 30; orange horns are 4 overlay sprites in sprite palette 3; the centre logo moved to palette 1). Boss intro: SHOVEL KNIGHT, and the user's 4-frame pose strip played in order (8 ticks each, last held). Ending roll call: SHOVEL KNIGHT / YACHT CLUB (not seen on screen yet). Music: Strike the Earth! on Drill's stage. All in Mesen except the ending.
- Code/data: hack/stage_select.asm; generators tools/stage_select.py (all four portraits), tools/shovel_intro.py (SHOVEL_POSE), tools/strike_the_earth.py (SHOVEL_NSF).
