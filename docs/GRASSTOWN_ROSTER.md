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

Behavior (2026-12-18, user: "fix the enemies AI and behavior to be exact to cave
story"): `hack/grasstown_roster.asm` is a line-by-line port of CSE2's ActNpc028
(Flying Critter), 026 (bat), 031 (hanging bat), 095 (Jelly), 094 (Kulala), 035
(Mannan), 103 (Mannan's shot) and 104 (frog): same act numbers, tests, transitions,
speeds, gravity, clamps and random chances. `hack/grasstown.asm` only picks the
species (Weed_Init/Weed_BatInit -> CS_Init). Conversions, so it plays at Cave
Story's speed on a 60 Hz NES (CS runs at 50 fps): speed x5/12 (0x200 -> 213/256 px
a frame), acceleration x25/72, timers x6/5, anim waits rounded the same way,
Random(0,120)/(0,50) == k -> 1/145 and 1/61 a frame. A hit (HP drop) sets CS's
shock (19 frames = CS 16). Life from npc.tbl: Critter 5, bat/hanging bat/Jelly 4,
Kulala 50, Mannan 100, frog 10; MM4's buster does 1, as Polar Star Lv1 does 1-2.
So, as in CS: Mannans spit a shot when hit and turn into a harmless statue after
10 damage (then stay, as in CS); Kulala sleeps until hit, then drifts toward Mega
Man, pulsing upward, and closes into a shot-proof shell for ~1 s after a hit;
Jellies pulse up and drift back to their start X; bats circle a random point and
dive; hanging bats drop when you walk away from under them and chase.
Terrain: MM4's routines; walls keep xm, floors/ceilings zero ym (CS's rule). The
wall probe is chosen inside the floor/ceiling probe's height ($0E -> $20, $0A ->
$1C): with MM4's taller $22 probe, an actor touching a ceiling read it as a wall
and was pushed 16 px a frame (found in cynes on Kulala).
Deviations: angles use a 32-step table instead of Random(0,255); contact damage is
per MM4 type, not per state (CS changes the Critter's damage while it flies);
sounds are not ported; two frames that don't fit the 95-pattern set repeat a
neighbour (Mannan ani 3 = ani 2, shot ani 2 = ani 0); map direction = facing Mega
Man at spawn. The earlier Kulala bounds (X88..200/Y56..84) are gone: walls bound it.
CS state lives in $7D00-$7E81 (CS_* defines in grasstown.asm).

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
use actual buster shots. Kulala's fixture uses its actual native chamber;
its wounded-shell case pins Mega Man's aim position while keeping damage and AI real.
Route verification limitations and final results are recorded in ACTIONS.md.
