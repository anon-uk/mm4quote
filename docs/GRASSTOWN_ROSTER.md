# Expanded Grasstown roster

The original conversion included Flying Critters, flying bats, and frogs. The
user requested the missing Grasstown enemies and explicitly included Kulala.
CSE2's `Stage/Weed.pxe` confirms Mannan35, hanging bat31, Jelly95 and Kulala94;
non-enemy NPCs, fans and event markers are not counted as missing combat actors.

The ROM now includes all seven species. Mannans replace a few Critter placements
on broad landings. Small Jellyfish and hanging bats replace selected flying bats
in open lanes. One Kulala occupies the upper pocket of native room3/screen15;
that chamber has no other species. Checkpoint landings and gate approaches stay
clear, with pickups and Misery's trigger retained. No map collision bits change.

Behavior sources: `NpcAct020.cpp` ActNpc031/035, `NpcAct080.cpp` ActNpc094/095,
`NpcAct100.cpp` ActNpc103. Mannans stand still and retaliate when damaged with an
accelerating projectile. Hanging bats wake when Quote approaches below and chase.
Jellyfish contract, pulse upward and drift back toward their starting X. Kulala
waits for a hit, then contracts/pulses/rises and retreats into an unshootable shell
when hit again. These are adaptations to MM4: native damage/death/drop machinery,
Mannan12HP, Jelly/bats4HP, Kulala31HP; its first waking hit costs1HP. Kulala is
bounded to X88..200/Y56..84 to fit the existing upper pocket above its solid wall.
It is an ordinary miniboss, granting no stage clear, boss upgrade or boss bar.
Mannan's damaged statue aftermath is replaced by normal enemy defeat.

`grasstown_enemies.py` packs three96-tile sets, each reserving tileFF for rain:
regular86 patterns, frog85, Kulala86. Shared actors have identical CHR indices in
regular/frog sets. Kulala's room has a dedicated set. Bank5E retains the frog set;
62/63 hold regular/Kulala sets. Sprite metadata remains below5D:A800, where the
Plains enemy metadata begins. Graphics sets5B/5C use compact palette-inheriting
commands in verified zero padding29:B7C1..B7CC. Stage/checkpoint graphics load the
regular set. Stage-local dispatch reuses map IDs8A/8B/8C/8E without changing their
Shovel-stage behavior. No additional global AI types are allocated.

Bank5C's weather entry at8800 aliases A800 physically when mapped for AI. Additional
AI starts atA900, and the Plains AI has an A800 assembly guard. An intermediate
build overlapped weather; Mesen write tracing identified it, and that build was
never published. All source uploads and test ROMs remain untracked under build/.

Verification scripts: `verify_grasstown_roster.py`, `verify_grasstown.py`,
`verify_grasstown_enemies.py`, `verify_grasstown_route.py`. Actor fixtures initialize
native checkpoints and place one real actor; Mannan retaliation and Kulala waking
use actual Polar Star shots. Kulala's fixture uses its actual native chamber;
its wounded-shell case pins Quote's aim position while keeping damage and AI real.
Route verification limitations and final results are recorded in ACTIONS.md.
