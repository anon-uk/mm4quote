# Mega Man medley checkpoint — 2026-11-03

This is an unfinished prototype, not a playable release. Keep it on the WIP
branch until the new startup, complete route and fight pass in Mesen.

## User direction

Mega Man replaces Samus in Skull's progress slot. His stage connects snippets
from all eight MM4 Robot Master stages, keeping their respective native enemies.
The supplied Running Sky.nsf is the stage theme. The user chose a fight that
also uses the eight MM4 Robot Master weapons. Do not publish environment changes.

## Implemented source and generated data

- `tools/megaman_stage.py`: eight two-screen native excerpts, corridor/arena,
  source metatiles and collision, native enemy records, joining edge columns,
  ten data banks73..7C, isolated native Mega Man poses in bank51.
- `hack/megaman.asm`: stage7 bank mapping, scene CHR loading, checkpoints,
  native Skull boss/reward identity71, prototype AI and dedicated projectileCF.
  All Robot Master weapon behaviors/art are **not complete**. Mega Man portrait/name/intro are now replaced; see DOCROBOT_PREVIEW.md. Do not call this a finished
  Mega Man fight or a faithful implementation of all eight weapons.
- `tools/megaman_post.py`: copy assembled Quote helpersB7C0..BFFF from logical
  bank27 into each room bank, because Quote far calls also map bank27.
- `tools/running_sky.py`: transcribes the supplied NSF into MM4 driver commands.
  Native pulse melody/countermelody, dedicated N163 bass voice0 and noise drums
  are retained. One-frame attack scoops resolve to settled pitches; quieter
  echoes, repeated attacks and pulse duty changes are retained on the source
  six-frame grid. Repeating passage1584..6384 frames; arrangement3004bytes.
  Extra expansion chord voices are omitted. NSF remains untracked; regenerate
  with `RUNNING_SKY_NSF`. Revised130second driver-synthesized WAV produced on
  2026-11-04. This remains a four-channel adaptation.
- The song-reader hook selects bank52 by song-header identity; starting another
  song clears60B3. CPU checks observed flag1 for track06 and0 for another song,
  and restoration of driver banks1E/1F. Header is1F:A3A8 (compare lowA8).
- `encode_channel` now includes explicit intro/end cut points for songs whose
  intro isn't an integral number of bars. Existing music CPU suite passes.

## Evidence and unresolved defects

Assembly succeeds and `tools/check.sh` reports identical vanilla MM4(U). Python
compilation and `git diff --check` pass. CPU save/music/weapons/Shovel pass.
Existing spritebank and reward tests fail their unchanged-object-bank/contact
expectations because the prototype changes71/CF; those assertions have not been
updated to accept new behavior without runtime evidence.

Mesen `tools/mesen.py skull` failed with:

```
timed out waiting for skull: teleport
```

A bounded probe remained in the intro with EA=1, F5=7D and PC8582. The scene loader
had switched its own executable bank50 out while its return address still pointed
inside50. The latest source uses the existing fixed `Quote_BankY` trampoline,
with a7D:8800 dispatch entry and AI moved toA900 to avoid the physical8800/A800
alias. That correction still needs a fresh Mesen startup check. Do not infer a
successful stage route, playable boss, or all-weapon clear from compilation.

The first failing probe also exposed missing bank27 helpers, corrected by the
post-pass. Other room mapping, palette, menu restore, enemy graphics, edge joins,
checkpoint/gate and projectile contracts still require independent verification.

## Audio preview and sharing

`build/running-sky/running-sky-mm4-preview.wav` is a130second rendering of the
arrangement executed by MM4's own sound driver through `tools/apu_render.py`.
The APU output is synthesized by that tool; it is not a Mesen audio recording.
An MP3 copy is beside it. No claim was made that the audio was listened to.
An initial bank-selector comparison usedA9 instead ofA8; corrected before the
final WAV/MP3 were rendered. The final render reports63213 APU writes.
The user requested Dropbox upload; Dropbox tools were unavailable and the
installation request failed. No upload succeeded. WAV/MP3/ROM/NSF are not in Git.

## Next work

Reassemble with the fixed trampoline; run startup and each room/checkpoint/menu
case in Mesen. Complete native Mega Man presentation and all eight weapon attacks
with readable tells; verify real collision/damage/death/rewards. Then record a
continuous medley run, all-weapon clears, and required integration regressions.
The remote main advanced independently to75b67ad during this work; this WIP is
based on38b4764 and must be integrated with newer Plains cleanup/route work.
