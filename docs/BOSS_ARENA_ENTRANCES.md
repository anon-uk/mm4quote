# Matching arena and select-screen entrances

MM4 uses shared typeB8 for the falling arena entrance before replacing it with the
combat boss. It still selected the original sprite bank0F, although the select
screen already used the approved guest poses. Changing the combat AI's idle pose
would not fix this earlier phase.

`boss_arena_intro.py` repacks typeB8's eight native animations into bank61. Misery45
and Shovel Knight46 reuse the approved select-screen tiles, offsets, palettes,
frame order and duration exactly. The other six animations preserve their native
appearance. The arena sprite sets load the matching intro CHR; Misery's combat
init restores her smaller combat tiles with rendering off, while Shovel Knight's
existing atomic pose streamer takes over. Landing, health-bar fill, damage,
combat AI and stage-clear/reward logic remain native/existing.

This fixes the two implemented guest bosses. Mario and Samus still have native
combat implementations; their guest combat sprites/AI and matching arena entrances
remain part of their pending boss implementation, not completed by this patch.

`test_spritebank.py` compares every entrance frame/attribute/offset/timing to its
select/native source. `verify_boss_arena_intro.py` walks through real checkpoint
corridors/doors in Mesen and checks intro actor, exact CHR, palettes,31HP handoff,
and Misery's restored combat CHR. No uploaded source art is needed to rebuild.
