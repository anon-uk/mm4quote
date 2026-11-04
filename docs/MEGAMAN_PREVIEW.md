# Mega Man boss-test preview - 2026-11-04

Selecting the stage in Skull's slot now starts Quote in the boss hallway.
Hold Select throughout stage loading to start at the full medley opening.
Existing midpoint and hallway checkpoints remain available.

The build includes aligned section joins, the revised NSF-derived Running Sky
arrangement, native buster graphics and speed, and an18-frame warning before
rain falls on its locked target. At15/31 HP, volleys pair two distinct boss
weapons. The boss is still an adaptation: remaining weapon art/effects, slide
hurtbox and select/intro presentation need more work.

Validated with assembled CPU tests, music and weapon checks, plus Mesen hallway
entry, Select full-stage entry, checkpoints, phase-two and real-shot defeat/
save/reward checks. Fight automation protects player health; distributed ROM
uses normal damage. Full-game completion and natural difficulty unverified.

ROM SHA1: `296af4c93b2c8cfa29fe768f71c9d254f3df67bb`

Regenerate music with `RUNNING_SKY_NSF` pointing to the supplied untracked NSF.
Run `python3 -I tools/test_running_sky.py` after assembly/postprocessing.
`python3 -I tools/verify_megaman.py hallway` checks default entry without
checkpoint memory writes; `startup`, `boss` and `phase` cover other fixtures.
The WAV preview is offline driver synthesis, not a Mesen recording.
