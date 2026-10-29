# Shovel Knight replacement: review proposal

Status: preparation only; fight, music arrangement and ROM integration await user
review required by [Claude's handoff](HANDOFF_CODEX.md). No boss AI, palette,
stage layout, game music or ROM build inputs have changed in this preparation.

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
handoff. It was unpacked to ignored `build/shovel/source.png`. The generator
removes only the sheet's green/teal cell backgrounds, trims empty borders and
compresses the 34-pixel standing width to 32 pixels. Other selected poses fit
within 32 pixels after trimming. It uses one palette per 8x8 piece, with no
additional face/horn overlay sprites:

- Body: `$0F / $1C / $2C` (black, deep teal, cyan).
- Horns/shovel: `$0F / $30 / $27` (black, white, orange).

The reviewed poses are standing, two walking frames, jumping and shovel drop.
Stand/walk need at most four sprites per scanline; jump/drop need three. This
is a resource estimate, not an in-game flicker guarantee: Quote, shots, HUD and
other effects still share the hardware limit of eight. Palette selection is a
per-tile colour approximation; it loses some source highlights. The first wider
study needed five sprites on a row and was revised before review.

Source art, NSF, WAV sample and preview PNG are intentionally untracked. This
follows the handoff's asset-handling requirement; the generator is committed.

## Music review and implementation plan

The supplied NSF reports Shovel Knight OST / Jake Kaufman, 51 tracks, VRC6.
`tools/nsf.py` rendered a 20-second **track 4** sample to
`build/shovel/track-04-preview.wav`. It is a rough NSF render for identification,
including the expansion channels, not the final MM4 arrangement. Claude's earlier
pitch match identified track 4 as the strongest candidate for Strike the Earth;
user listening confirmation is still required. No reference WAV was attached in
this session, so that earlier comparison was not independently repeated.

After confirmation, arrange the lead/harmony/bass/drums for MM4's two pulses,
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
`$3A85B3 / $3A8683 / $3A8753`; its original drawing bank is `$04`. No dispatch
or music table has been patched during preparation.
