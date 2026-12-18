# Excitebike stage: design (2026-12-18, decided; not implemented)

Status: design decided by the user (see Decisions). Nothing here is built. Excitebike facts below are
from general knowledge of the game, not yet checked against its disassembly
(cyneprepou4uk/NES-Games-Disassembly, `Excitebike/`; the earlier read-only checkout
under `build/references/` is not in the current workspace). Check each against the
source before implementing.

## What the stage has to carry over from Excitebike
- **Four lanes** on a flat track, switched with Up/Down.
- **Ramps** of several sizes, including long jumps and double ramps. Landing angle
  matters: you lean in the air with Left/Right and crash if you land nose-first or
  tail-first.
- **Mud and grass patches** that slow you down.
- **Low hurdles** (barriers) that make you crash.
- **Temperature gauge**: B (turbo) is faster but heats the engine. At the top it
  overheats and the bike stops until it cools. A ("normal") heats more slowly.
  **Cooling arrows** on the track reset the temperature.
- **Rival riders**: touching their rear wheel crashes you; you can make them crash.
- Crash: the rider tumbles off, runs back to the bike and remounts.
- Look: crowd stands and billboards behind a brown track, side view, scrolling right.

## Stage shape: on foot, with one riding section (chosen by the user)
Mega Man stays on foot for most of the stage, as in the other guest stages, and
Excitebike's hazards become stage pieces. One middle section puts him on the bike.

1. **Paddock (on foot, ~4 screens).** Garage and pit area. Enemies: mechanics and
   rival riders pushing their bikes, who mount and charge at Mega Man when he is in
   front of them. Ramps are terrain (slopes he can walk up and jump from). Mud
   patches slow his walking speed; hurdles are low walls to jump.
2. **Grandstand climb (on foot, vertical, ~3 screens).** Up the stands and
   scaffolding, billboards as platforms. This is where MM4's vertical rooms and
   ladders go. Enemies: riders jumping off ramps above and arcing down.
3. **The race (riding, auto-scroll, ~6 screens).** Mega Man rides a bike: Up/Down
   switch lanes, Left/Right lean in the air, B for turbo with the temperature gauge
   in place of the weapon bar, cooling arrows, rival riders, ramps, mud and hurdles.
   A crash costs a little health and a few seconds, like a remount. It can shoot
   (normal buster) so rivals can be knocked out.
4. **Boss corridor (on foot).** Off the bike at the finish line, into the arena.

Cheaper alternative: skip section 3 and keep the stage on foot throughout. The
riding section is the most work in the whole stage: a new player mode, lane depth
and an auto-scroll camera (see Risks).

## Boss: the Excitebike racer
Arena: one screen of track with a small ramp at each end.
- **Charge**: rides across at speed; jumping over him is the answer.
- **Ramp jump**: takes a ramp and lands on Mega Man's position; the landing kicks up
  dirt that travels along the ground.
- **Turbo**: a faster charge that raises his own temperature gauge (shown above
  him). Three turbos in a row overheat the bike: he stops, the engine smokes, he
  climbs off and kicks it. That pause is the big damage window: he takes
  double damage while overheated, normal damage otherwise.
- **Crash**: a hit during a jump makes him crash and tumble, then run back to the
  bike, as in the original.
- Low health: faster charges, ramp jumps chain into each other.

## Weapon reward: Turbo Bike
**Turbo Bike**: Mega Man summons a small bike that races along the ground in front of
him, jumping off slopes and hitting what it meets. Weapon energy works like the
temperature gauge: each shot heats it, it cools over time, and firing at full heat
overheats it for a moment (it can't be used until it cools). Charge (as with the
other new weapons): Mega Man rides it for a short dash that hurts enemies.
Alternative: a plain turbo dash for Mega Man with the heat gauge.

## Music
Excitebike's music is short (title, race start jingle, results). The race theme
would have to be extended into a loop, the way Strike the Earth! was arranged for
Plains. Boss music: same approach as the other guest bosses.

## Where it fits in the ROM
- **Slot**: the stage select has four live bosses; the cut ones are Bright/Ring/Dust/
  Dive. Doc Robot's stage uses MM4 stages 0/4/5/7, so **Dive Man's stage (6)** is the
  free one. Restoring a cut slot means: making it selectable again, its portrait and
  name, the "beaten" bit ($A9 |= $71 currently marks the cut four as beaten), rewards
  (hack/rewards.asm) and save progress. That work is shared with Billy Lee and Trevor
  Belmont, so it is best planned once for all three.
- **Object types**: Dive's own `$7C/$7D` are free; Dust's `$7A/$7B` are taken by
  Grasstown. The boss keeps MM4's boss object pipeline (HP bar, damage, defeat,
  rewards) as Misery, Shovel Knight and Mario do.
- **Banks**: new stage art, CHR and code go in free expansion banks (check the
  current map in docs before allocating).

## Risks / unknowns
- The riding section is a new player mode on MM4's engine: lanes are pseudo-depth (a
  Y offset and a draw order), MM4 has no auto-scroll camera, and the HUD must show
  the temperature. Feasible, but it is the biggest single piece of work so far.
- Excitebike's graphics are sparse; the paddock and grandstand rooms need art that
  stays in its style (crowd, stands, billboards are in the original; garages and
  scaffolding are not).
- Sprite limits: four riders on one line flicker on the NES (the original flickers
  too).
- Everything must stay playable start to finish and be checked in Mesen.

## Decisions (all made)
1. ~~Stage shape~~ **Decided (user, 2026-12-18): on foot plus riding** (paddock,
   grandstand climb, the race on the bike, boss corridor).
2. **Decided (user, 2026-12-18): Dive Man's stage (6).**
3. **Decided (user, 2026-12-18): double damage while his bike is overheated**; normal
   damage the rest of the time.
4. **Decided (user, 2026-12-18): Turbo Bike** (heat gauge as its weapon energy).

All design decisions are made. Next: check the Excitebike facts against the
disassembly, then plan the slot restoration together with Billy Lee and Trevor
Belmont before building.
