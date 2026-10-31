# Plains of Passage enemies

The user's supplied enemy sheets now produce Beeto, **green Blorb** (the green
row only), Divedrake, and Boneclang in the ROM. Uploaded PNGs/ZIPs stay out of Git.
The native 23-screen Drill route, checkpoints, pickups, hazards and boss trigger
remain. All native stage attackers are removed.

| Actor | NES behavior | HP |
|---|---|---:|
| Beeto | Patrols, collides with terrain, turns at walls | 4 |
| Green Blorb | Rests, hops toward Quote, lands and rests again | 3 |
| Divedrake | Flaps, detects Quote below, telegraphs, dives and returns | 3 |
| Boneclang | Approaches, telegraphs a close slash, recovers; hops at obstacles | 8 |

These are purpose-written NES adaptations. Timings, speeds, detection ranges and
HP are tuning choices; the sprite sheets alone do not establish original-game
AI timings. A continuous opening-to-clear Plains run and human difficulty review
remain open. The tests document their checkpoint/actor fixtures.

Rebuild with `./build.sh`. Regenerate art with
`SHOVEL_ENEMY_ZIP=/path/to/sprites.zip ./build.sh`; without that variable the
committed `hack/gen/shovel_enemies.asm` is retained. `shovel_enemy_sprites.py`
exports the complete converted frames and a review sheet under `build/`.
`shovel_stage_enemies.py` selects frames that fit: 94 outdoor and 82 cave patterns,
inside the 96-pattern enemy region. Black outlines remain opaque. Blue/fire Blorb
rows are excluded. Both room sets load all96 tiles through the asynchronous loader;
the synchronous stage/checkpoint loader instead counts six256-byte pages.

Map IDs8A/8B/8C/8E share ordinary types7A/7B with Grasstown, with stage-local init
routing. Grasstown's corresponding IDs dispatch to its own species. Shared sprite
bank5D holds Plains metadata atA800; bank60 holds the two CHR sets. Graphics
sets5D/5E are new. No boss-death responses or rewards are attached to these actors.

Checks: `verify_shovel_stage_enemies.py` exercises real AI/CHR and ordinary Polar
Star death in Mesen; `verify_plains_scenery.py` independently decodes every runtime
screen and checks route bits, checkpoints, cave/menu transitions and boss access.
Enemy tables are checked separately from the unchanged room/gate/checkpoint hash.

The approved detailed scenery and waterfall animation under `docs/previews/plains`
still require ROM packing/integration. This enemy pass uses the existing runtime
reskin; it does not install that separate art preview.
