# Plains of Passage enemies

The user's supplied enemy sheets now produce Beeto, **green Blorb** (the green
row only), Divedrake, and Boneclang in the ROM. Uploaded PNGs/ZIPs stay out of Git.
The native 23-screen Drill route, checkpoints, pickups, hazards and boss trigger
remain. The 2026-11-02 cleanup removes the13 native attackers that were accidentally
retained by the earlier pickup whitelist (map5C/6B/72, runtime8E/A1/B0). Only
true C1 pickups56/5A/7C and the B8 boss-entrance trigger79 remain from MM4's
spawn list. Static ROM decoding checks every runtime room bank; the continuous
route also audits live hostile types.

| Actor | NES behavior | HP |
|---|---|---:|
| Beeto | Patrols, collides with terrain, turns at walls | 4 |
| Green Blorb | Rests, hops toward Quote, lands and rests again | 3 |
| Divedrake | Flaps, detects Quote below, telegraphs, dives and returns | 3 |
| Boneclang | Approaches, telegraphs a close slash, recovers; hops at obstacles | 8 |

**Divedrake correction remains unfinished.** The user reports that its current
prototype does not behave like the original. State/CHR tests only establish that
it runs; they do not establish source fidelity. A requested Plains playthrough
review is blocked by HTTP proxy 403 for YouTube/Fandom; see the handoff.

These are purpose-written NES adaptations. Timings, speeds, detection ranges and
HP are tuning choices; the sprite sheets alone do not establish original-game
AI timings. A continuous protected opening-to-clear Plains run now passes in Mesen
(`tools/verify_plains_route.py --clear`); see PLAINS_ROUTE.md for survival coverage.
Human difficulty review remains open. The tests document their checkpoint/actor fixtures.

Rebuild with `./build.sh`. Regenerate art with
`SHOVEL_ENEMY_ZIP=/path/to/sprites.zip ./build.sh`; without that variable the
committed CHR/pose data in `hack/gen/shovel_enemies.asm` is retained, while
placement arrays and all spawn indices always regenerate without the ZIP. `shovel_enemy_sprites.py`
exports the complete converted frames and a review sheet under `build/`.
`shovel_stage_enemies.py` selects frames that fit: 75 outdoor and 81 cave patterns,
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

Boneclang now faces Quote while approaching at 0.75 px/update, with a 22-pixel
attack trigger instead of the former 72-pixel stop. Its walking body uses the
thin contact box; its slash uses a wider box reaching the target. The former
slash box was narrower than its body. `verify_boneclang_encounter.py` initializes
a safe corridor encounter, then observes 360 frames without further health,
position or enemy-state writes. It requires at least 30 pixels of approach,
a slash within 24 pixels and actual two-HP contact damage in the slash state.
This proves functionality, not exact original-game timing or difficulty.

The approved detailed scenery and waterfalls are now integrated through per-room
background sets. See `PLAINS_SCENERY.md` for allocation, exact protected art,
measured packing compromises and remaining traversal coverage.

## Animation polish (2026-10-31)

Boneclang's old damaging attack displayed source frame 9, the raised-sword
wind-up. Animation $26 now shows that pose during the existing 16-update tell;
$24 shows actual swing frame 10 during the existing 12-update attack. The attack
cells are wider/taller than walking cells, so their body root moves (-8,-3)
relative to the former centre to keep the feet on the walking baseline. Recovery
returns to the walking pose and narrow body collision box. Attack timing, HP,
placement and damage stay unchanged.

A lossless grid search in `shovel_stage_enemies.py` reuses patterns across poses,
without exceeding any pose's original source-grid scanline pressure. All source pixels,
opaque black outlines and colours survive. Outdoor patterns drop 94 to 75;
caves use 81 instead of 82 despite adding the full swing. Upload allocations
remain 96 patterns, and both sets retain identical shared green Blorb slots.
No source-correct Divedrake behavior is claimed by this packing work.

`tools/test_shovel_enemy_packing.py /path/to/enemies.zip` independently decodes
compiled CHR/metadata and compares every installed pose against the source sheet
in both facings and both relevant sets. It checks palette selection, green Blorb
row, row pressure and Boneclang's foot baseline. The source ZIP is required for
that additional check and remains outside Git. `verify_boneclang_encounter.py`
checks actual wind-up/swing animations and collision-box recovery in Mesen.

## Source-behaviour rewrite (2026-12-17, Claude)

Source: the Shovel Knight wiki's Treasure Trove entries for Beeto, Blorb, Divedrake and
Boneclang (page source read through the Fandom API; HTML pages return 403 here).
Gameplay footage could not be fetched (YouTube asks for sign-in), so timings remain tuning.

| Actor | Source | Now |
|---|---|---|
| Beeto | 1 HP; walks off ledges; a hit flips it upside down into the air, harmless, juggleable | HP 16 is a hit sentinel: any damage launches it upside down (`$0408=$41`, anim $27 = V-flipped walk frames), further hits juggle it, landing pops it through MM4's native death ($3A:8382, so EXP/drops are unchanged). A single hit of 16+ still kills natively. |
| Blorb | 2 HP; creeps slowly towards the foe, sometimes jumps | 2 HP; creeps 0.25 px/frame towards Quote, hops (2-3 px/frame up) every 50-113 frames. |
| Divedrake | 2 HP; most fly back and forth, up and down or across; some follow and dive | 2 HP; variant in spawn X&3: 0 back and forth (0.75 px/frame, 80 px legs, bob), 1 up/down (±24 px), 2 follows Quote and dives. Screens 3/17 across, 12 up/down, 14 follower. |
| Boneclang | 2 HP; 1 contact / 2 swipe; walks backwards to dodge; darts in and out | 2 HP; steps back 24 px after every swing, when shot, and at random on entering 56 px; tells and swings inside 20 px. |

Fixes found on the way: Boneclang's walking box (index 1, half-height 9) let Quote's
standing shots pass under it; it now uses index $0D (28x28) outside the swing. Its slash
only reaches about 20 px, so the trigger moved from 22 to 20 px. The upside-down frames
are generated from the committed metadata (`hack/gen/shovel_enemies_extra.asm`), so no
source ZIP is needed. Contact damage stays type-wide (2, shared with Grasstown).
Checks: `verify_shovel_stage_enemies.py` (all five fixtures plus flip/pop and dodge-on-hit),
`verify_boneclang_encounter.py`, `verify_plains_scenery.py`, `verify_plains_route.py` (both modes).

## Placement by habitat (2026-12-17, Claude)
User: placement should "match the real Plains". `PLAN` in `tools/shovel_stage_enemies.py`: Beetos in
twos on the open fields (screens 1, 3, 4, 12, 15, 18; one elsewhere), Divedrakes over open sky from
mid-stage (12, 13, 14, 16, 17, 19; variants across / up-down / follower), Blorbs and Boneclangs in the
caves (5-7, 9). Screen 8 (spike-pit gauntlet) has none: a Blorb hit there knocked Quote into the pit.
Start/checkpoint/gate screens (0, 2, 10, 11, 20-22) stay clear. Second spots need 5 tiles' distance.
