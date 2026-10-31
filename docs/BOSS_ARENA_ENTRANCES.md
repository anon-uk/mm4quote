# Matching arena and select-screen entrances

MM4 uses shared type $B8 for the falling arena entrance before replacing it with
the combat boss. `boss_arena_intro.py` repacks its eight animations into bank $61.
Misery ($45) uses the same hover/blink/cast sequence and timing as selection, at
her **combat size**; the selection screen retains its 2x artwork. Shovel Knight
($46) mirrors the approved sequence in the arena so he faces Quote. His selection
art is unchanged. The other six animations preserve native appearance.

Misery's arena set loads her combat patterns directly. Her combat initialization
restores the generated tile-page count with rendering off. Shovel Knight's atomic
pose streamer takes over after his entrance. Landing, native bar fill to 31 HP,
combat handoff and existing clear/reward logic remain intact.

Mario still uses a native combat implementation pending his guest fight. Samus is
superseded by the user's confirmed Mega Man replacement; the three additional
bosses are also planned, not implemented. See `HANDOFF_GPT.md` for the current roster.

`test_spritebank.py` compares each frame/attribute/offset/timing against its
intended combat-size, mirrored or native source. `verify_boss_arena_intro.py`
walks real checkpoint corridors/doors in Mesen and checks actor, exact CHR,
palettes, 31-HP handoff and restored Misery combat CHR. No uploaded art is needed.
