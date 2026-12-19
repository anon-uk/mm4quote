# Excitebike stage: design (2026-12-18, decided; not implemented)

**Build instructions for Antigravity: [HANDOFF_ANTIGRAVITY_EXCITEBIKE.md](HANDOFF_ANTIGRAVITY_EXCITEBIKE.md)** (2026-12-19). Where the two differ, the handoff is newer: object types `$7C/$7D` are Misery's (not free), and the race camera follows the bike (Excitebike's own behaviour, to confirm) instead of auto-scrolling.

Status: design decided by the user (see Decisions). Nothing here is built. Excitebike facts were
checked against web sources (see the next section), not yet against its disassembly
(cyneprepou4uk/NES-Games-Disassembly, `Excitebike/`; the earlier read-only checkout
under `build/references/` is not in the current workspace). Check each against the
source before implementing.

## What the stage has to carry over from Excitebike
Checked on the web (2026-12-19; snippets from search results, not full pages):
- **Temperature bar at the bottom of the screen.** B gives more acceleration but
  heats the engine; when the bar fills, the bike is stuck for several seconds while it
  cools. **Driving over an arrow** brings the temperature down at once. A crash
  clears the overheat. (Wikipedia; Prima guide; a GameSpot user review.)
- **Ramps and lanes**: you shift between lanes and jump ramps; the D-pad also
  balances the bike in the air, and pushing left raises the front wheel to clear high
  obstacles. (Wikipedia; Prima guide.)
- **Track pieces**: gaps, rough patches that slow you down, and bottlenecks where
  only two lanes are open (Wikipedia). Design Mode has 19 pieces, A to S (NES manual,
  via a search snippet).
- **Trackside**: grandstands full of spectators (about 16,000 by the sprite count,
  per the Super Mario Wiki), people with cameras along the sidelines, onlookers who
  react as you pass (GameSpot and FunTrivia, weak sources).
Not confirmed: whether the pieces include mud or low hurdles by name, banners or
flags, and the exact palette. Check these and the 19 pieces in the disassembly or
manual before drawing anything.

## Stage shape: on foot, with one riding section (chosen by the user)
Mega Man stays on foot for most of the stage, as in the other guest stages, and
Excitebike's track pieces become stage pieces. The middle section puts him on a bike.

Setting: **Excite Stadium on race day.** Mega Man arrives outside the stadium, gets
through the paddock, climbs the grandstand, races one heat himself, and meets the
champion at the finish line. Everything is drawn from Excitebike's own tiles and
palette where they exist (riders, bikes, track, ramps, arrows, crowd, stands,
spectators); where the stage needs something the game does not have (gates, pit
garages, scaffolding), it is built from those tiles in the same style.

Enemy rule (docs/MISERY_STAGE.md, HANDOFF_GPT: each guest stage uses its own
series' enemies): Excitebike's only "enemies" are the **CPU riders**, so the cast is
rider variants plus track hazards. Anything else (pit mechanics, thrown tools) would
be new characters: only with the user's approval.

### 1. Paddock (on foot, ~4 screens, horizontal)
- **Look**: the stadium's outer track: brown dirt floor, a row of parked bikes, tyre
  stacks, a low fence with spectators behind it. The crowd's heads bob (a CHR cycle,
  like Grasstown's rain), and the sideline photographers' cameras flash now and then.
- **Terrain**: ramps are real slopes (MM4 has none in its tiles, so they are stairs
  of small steps that look like a ramp); rough patches halve Mega Man's walking
  speed; gaps are pits.
- **Enemies**:
  - *Parked rider*: sits on a stopped bike; when Mega Man is ahead within half a
    screen, revs (exhaust puffs, ~0.5 s) and charges in a straight line. Hits a wall
    or slope wrong: crashes, tumbles, runs back and remounts (as in Excitebike).
  - *Ramp rider*: rides back and forth over a ramp, jumping at its top.
  - *Turbo rider* (red bike): faster, but overheats after two runs and stops,
    smoking, for 3 s (shootable without risk then).
- **Hazards**: cooling arrows do nothing on foot (decoration that teaches the
  symbol for later).

### 2. Grandstand climb (on foot, ~3 screens, vertical)
- **Look**: inside the stands: tiers of the crowd as background, stairs and
  scaffolding, billboards and the scoreboard as platforms. The crowd does a wave as
  Mega Man climbs past (CHR cycle).
- **Terrain**: ladders are the stand stairways; some tiers are one-way platforms
  (drop through with Down + A, as MM4 already does where it has them; check).
- **Enemies**: riders on the upper tiers' service ramps jump off and arc down
  across the shaft; a rider crashing above sends the bike tumbling down the stairs
  (a falling hazard).
- Top: the press box; a door leads to the start line of section 3 (checkpoint).

### 3. The race (riding, auto-scroll, ~6 screens)
- **Look**: Excitebike's own track screen: four lanes, the grandstand at the top,
  spectators at the sides, the **temperature bar at the bottom** as in the original
  (replacing the weapon bar for this section).
- **Controls** (Excitebike's): A = throttle, B = turbo (heats the engine),
  Up/Down = change lane, Left/Right in the air = lean. The NES pad has no button
  left for the buster: shoot with Select, or no shooting in this section (open
  question below).
- **Track**, in order: open stretch (learn lanes) -> small ramps -> rough patches ->
  cooling arrows -> a two-lane bottleneck with riders -> a double ramp over a gap ->
  long jump -> finish line.
- **Crash**: a bad landing, a rival's rear wheel or a hurdle: Mega Man tumbles,
  loses a few HP, runs back to the bike and remounts (the original's crash), and the
  overheat clears (as in the original).
- **Riders**: CPU riders in the other lanes; touching one's rear wheel crashes you;
  shooting one or landing on it crashes it.
- **No timer.** Superseded 2026-12-19: the camera follows the bike, as Excitebike's
  does (to confirm in Mesen), so there is no left-edge rule.

### 4. Boss corridor (on foot)
The finish line: chequered stripe, the stadium's end wall, a short walk to the
boss shutter. A refill pickup before the shutter.

## Boss: the Excitebike champion
**Arena**: one screen of track. A small ramp at each end (Excitebike's smallest ramp
piece), a **cooling arrow strip** in the middle of the floor, grandstand behind.
**HP**: MM4's standard 28. **Size**: rider + bike, about 24x24 px.
**Intro**: he rides in from the left, pulls a wheelie and stops facing Mega Man (in
place of MM4's boss pose).

**His heat**: a small three-segment gauge above his head, and his bike's palette goes
from normal to orange to flashing red. Turbo adds one segment; crossing the arrow
strip empties it.

**Attacks** (picked by MM4's RNG from the ones allowed by his heat and position):
1. **Charge** (normal speed, ~2.5 px/frame): revs for 30 frames (exhaust puffs),
   rides across, turns at the far ramp with a wheelie. Answer: jump over him.
2. **Ramp leap**: rides up an end ramp and jumps in an arc that lands where Mega
   Man was; on landing, two dirt clods slide out left and right along the floor
   (jump them).
3. **Turbo charge** (~4.5 px/frame): one heat segment; leaves a short flame trail on
   the floor for 1 s.
4. **Cooling run**: with two segments, he may aim for the arrow strip to cool down.
   **If Mega Man hits him while he is on the strip, the cooling fails.** Pushing him
   into a third turbo is the player's job.

**Overheat** (three segments): the bike stalls and smokes; he climbs off and kicks
it for 3 s. **Double damage** in this window (user decision). Then he remounts with
the gauge empty.

**Crash**: any hit while he is in the air (ramp leap) makes him land badly: he and
the bike tumble apart, he runs back and remounts (~2 s, normal damage). This is
the original's crash, and the second way to open him up.

**Second half** (14 HP or less):
- A **rival rider** crosses the arena every few seconds in the front lane. It hurts
  Mega Man, but if the champion touches its rear wheel he crashes (the original's
  rule): the player can try to time it.
- Ramp leap can chain straight into a turbo charge.
- Overheats after **two** turbos instead of three.

**Weakness (proposal)**: Shovel Drop. A Pile Drive landing on him while he rides
knocks him off the bike (crash). Weapons that hit him in the air crash him anyway.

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
- **Object types**: correction (2026-12-19): Dive's `$7C/$7D` are **not** free; Misery's
  lightning bolt and falling block use them (`hack/misery.asm`), and Dust's `$7A/$7B` are
  Grasstown's. New types come from those only vanilla stage 6 used (see the handoff). The boss keeps MM4's boss object pipeline (HP bar, damage, defeat,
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

## Decisions
1. ~~Stage shape~~ **Decided (user, 2026-12-18): on foot plus riding** (paddock,
   grandstand climb, the race on the bike, boss corridor).
2. **Decided (user, 2026-12-18): Dive Man's stage (6).**
3. **Decided (user, 2026-12-18): double damage while his bike is overheated**; normal
   damage the rest of the time.
4. **Decided (user, 2026-12-18): Turbo Bike** (heat gauge as its weapon energy).

Open questions from the fleshed-out draft (2026-12-19):
5. Shooting during the race: Select fires the buster, or no shooting (crash riders
   only by landing on them).
6. Boss weakness: Shovel Drop (proposal).
7. Non-rider enemies (pit mechanics, thrown tools): leave them out to keep to
   Excitebike's own cast (recommended), or allow new style-matched characters.

The original four decisions are made. Next: check the Excitebike facts against the
disassembly, then plan the slot restoration together with Billy Lee and Trevor
Belmont before building.
