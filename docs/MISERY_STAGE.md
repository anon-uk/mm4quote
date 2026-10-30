# Misery's stage: Grasstown scenery on Toad Man's route

The user selected keeping Toad Man's route (2026-10-30), using the supplied Grasstown
map as an art/design reference. The cues are grass-rimmed blue rock, dark recessed
vine walls, ruined masonry and narrow shafts, with structures interrupting open
passages. This is a scenery conversion, not a copy of Grasstown's map geometry.

`tools/misery_stage.py` reads the committed CSE2 `Stage/PrtWeed.pbm` and `bkBlue.pbm`.
The rock backdrop is composed under Weed's transparent navy pixels, as the source
reference needs both layers. Four NES background palettes separate stone, grass/rock,
native water and recessed vines. The exact 4 KB background set lives in bank `$58`;
stage-1 graphics set 1 loads it through `$28:$B909`.

All original metatile collision/control bits, blocks, screen list, room connections,
checkpoints, enemy placements and doors are retained. Palette selectors and art change.
The native middle-stage CHR overlay occupies `$0800-$0CFF`: those tile slots are
reserved, with exact live-CHR checks at each checkpoint. Native special/hazard/door
metatile graphics remain exact. Native water palette animation remains; new terrain
palettes have their own stable colours.

Adding a later bank exposed an xkas gap-fill issue: the unused tail of Misery's sprite
animation table became zero instead of the previous expansion fill `$FF`. That could
delete her during the native intro. `tools/misery2chr.py` now explicitly initializes
the animation high-pointer table before writing its live pointers.

## Music

`tools/on_to_grasstown.py` arranges CSE2 `Weed.org` (On to Grasstown). Grasstown's script
selects `<CMU0005`, and `Stage.cpp` maps music 5 to WEED. Two pulses carry melody,
octave-answer and reduced harmony/countermelody; triangle carries bass; noise merges
kick/snare/hat parts. The original 256-step intro and 768-step repeat are retained.

The 3,463-byte compressed song is in bank `$59`, addressed by the driver at
`$F000-$FFFF`. Toad's native stage track is `$01`, header `$1E:$9073`.
`hack/music_ste.asm` now distinguishes Grasstown's `$F000+` window from Strike the
Earth's `$E000-$EFFF` window (bank `$53`). Boss music remains the RAM copy of Eyes of
Flame. No new song state occupies battery RAM.

Preview: `build/audio/on_to_grasstown.wav`, rendered from the built ROM. The user
requested listening before committing; the user approved the arrangement after listening.

## Verification and limits

- `tools/verify_misery_stage.py`: native geometry/control-byte invariants, Mesen start
  and movement at all three checkpoints, exact CHR/overlay/palette checks, boss access
  and stage-to-boss music transition. `--baseline ROM` compares 60 opening ground-motion
  updates, aligned by the game's update counter instead of video-frame samples.
- `tools/test_grasstown_music.py`: actual MM4 driver pitches, tempo, intro/loop, noise,
  generated storage and optional Strike the Earth output comparison.
- `tools/verify_misery.py`: independent AI/damage/defeat checks plus real projectile
  collisions. A type-$75 bat formerly inherited Ring Man's `$77` boss-death response;
  projectile deaths now use ordinary enemy death, while Misery retains boss defeat.
- `tools/test_boss_health.py` and `tools/verify_boss_health.py`: 31 HP (the five-bit
  maximum), repeat-entry protection, full-bar/phase resets, proportional HUD and actual
  weapon damage. The common entrance includes fortress/refights; Wily phases each
  have their own 31-HP pool. This does not establish a full fortress playthrough.

A continuous start-to-finish stage run and human difficulty assessment are not proven
by checkpoint fixtures. Native subbosses/enemies remain MM4 content. Misery's new intro uses 2x CSE2 hover/blink/cast poses, her existing name/portrait,
and the native intro timing. `tools/verify_misery_intro.py` checks live pose tiles,
name, sprite limit, stage landing, and preservation of Shovel Knight’s intro.

User requested wrapping up. Remaining known failure: low-HP Misery measures 15
sprites on a play-area scanline against the existing 14-sprite test threshold.
Full final regression and full-stage/fortress traversal remain unverified.
