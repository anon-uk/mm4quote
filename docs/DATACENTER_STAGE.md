# Data centre stage and the AI agents' boss fight (design)

User, 2026-12-24: "another normal stage boss ... the three AI agents as the boss with the boss health bar being divided evenly into
three parts ... at the top of the boss room is a command prompt ... hops around at different height intervals until hopping and
entering the command prompt a command for an attack ... once the attack finishes the agent comes back ... a small non command
prompt attack in-between ... One agent on stage at a time ... a data center with small subagent-like enemies"; "shrunk because they
are too big"; "an original stage layout too".

**State, 2026-12-24: all of it is in the ROM.** The stage is top left on the stage select (portrait, introduction, credits, saves, weapon, own music:
`tools/mmu_music.py`). The debug ROM's stage list starts it in the hall before the boss. Not done: a route from the start to the boss door played by
controller alone (the Server Hall is the open part; rooms, transitions, pauses and every screen's enemies are checked one by one). The fight's section decides
where it differs from the design below.

**Sprites per line:** the PPU draws 8 sprites on a line. The enemies of 2026-12-24 (second set, below) take 5 or fewer each, Dolly lying flat 7; with two of them and Mega Man at one
height parts still flicker, which the user accepts ("flicker is fine"). At most 64 sprites in all: the Captcha's light and the Pop-ups (gone since, now the Cursor) were made
smaller for that. The Twin Orchestrators' room asks for more than 64: Mega Man, the bars and the twin whose turn it is are always drawn, the rest takes turns (`hack/boss_pages.asm`). Open: the hall before the boss turns from purple to teal when its door opens, while it is still on the screen.

## The fight as built
- **Energy:** 93 = 3 x 31, 31 as on the other bosses; a buster shot takes 1. Every agent has its own full bar, in its colour, that fills when its name is typed (`Dc_BarDraw`). An agent always faces Mega Man.
- **Commands**, four each, never the same twice running (`AG_CMD` 0-11): Clawd `spawn 3`, `rm floor`, `drop --all`, `compact`; Codex `strike --all`,
  `git push -f`, `grep -r`, `git merge`; Gemini `starfall`, `orbit 6`, `ping 6`, `sine`.
- **`compact`** (replaced `fork bomb`, which the user found too easy): an arrow shows a place in the other half of the room, two walls of four blocks close in on it, then the gap
  wanders for four seconds and stands still 14 frames before it turns. Walls cannot be shot or jumped over. Four blocks, not five: with both bars five need more than 64 sprites.
- **Fast mode** at 15 of 31 or less: at once to the prompt, "fast mode", two commands in a row, three with 6 or less. Commands: gaps and warnings three eighths shorter
  (`Ag_Beat`), half as many again of everything (`Ag_More`), quicker cursors, blocks, subagents and orbit. Outside: a hop less, always its small attack, Clawd runs at 3.4, Codex throws two.
- **The end:** "Usage Quota Reached." in red (`Ag_Quota`, driven by `Dc_Bar`: the explosion takes every object slot).
- **Sounds:** 28, ids $57-$72, `tools/agents_sfx.py`; player and data are copied to RAM $7900-$7CFF and $7E00-$7EFF when the fight begins.
  Never put anything of this stage at $7D6E: bank $45 (Mad Forest) clears it in every stage. That broke Codex's cursor sound and hung the sound driver.
- **Tests (Mesen):** `python3 -I tools/verify_agents.py [fight shot tint cmd0-cmd11 fast face hurt menu]`; CPU: `python3 -I tools/test_agents_sfx.py`.

**The design: art and map drawn (`tools/datacenter_art.py`: `map`, `sprites`, `check`).** Numbers are per frame at
60 fps and are starting values, to be tuned in the ROM. Proposals of Claude's, not asked for by the user, are marked (P).

## The fight
- **Slot (P):** Ring Man's (stage 4), cut and unreachable. Bright Man's (0) stays free for the street brawler idea.
- **Size:** about 24 x 24 pixels (Clawd 24 x 16, Codex 24 x 21, the star 24 x 24), Mega Man's size. Three sprites wide instead of four, so agent,
  Mega Man (3) and two more fit the NES's 8 sprites on a line.
- **Health:** 31 for each agent, as on every other boss, each with its own bar scaled to 28 units like theirs (user, 2026-12-24: it had
  been 14 on a 28-unit bar, so a buster shot took two units). A buster shot takes 1. Damage beyond an agent's own is lost, so one
  charged shot never hits two agents. Fast Mode from 15 down; three commands in a row from 6 down.
- **Order (P):** shuffled at each try, so no agent is always first or last.

### One round
| Step | What | Frames |
|---|---|---|
| 1 Arrive | drops out of the prompt to the side Mega Man is not on; cannot hurt until its feet leave the window | ~50 |
| 2 Hops, 2 or 3 | low / middle / high, see below; never the same height three times | 45-75 each |
| 3 Small attack | once per round, after hop 1 or 2 | 40-90 |
| 4 Hop, 1 or 2 | as 2 | |
| 5 Into the prompt | crouches 20 frames, jumps in; cannot be hit once inside | 64 |
| 6 Command | typed letter by letter, 5 frames each: the warning, always readable before anything happens | 40-60 |
| 7 Attack | agent away, Mega Man dodges | 130-260 |
| 8 "done" | window flashes, 26 frames later step 1. After landing the agent rests 30 frames: the best moment to hit it | 56 |

**Hops.** Gravity 0.25 as Mega Man's. The crouch before a hop tells its height:
| Hop | Speed up | Height | In the air | Crouch | Answer |
|---|---|---|---|---|---|
| low | 3.4 | 23 px | 27 | 8 | jump over |
| middle | 4.9 | 48 px | 39 | 14 | step back, shoot the landing |
| high | 6.4 | 82 px | 51 | 20 | run or slide under |

Target of a hop: Mega Man's place when the crouch starts (not followed in the air), at most 80 px away, kept 24 px off the walls. Within
40 px of a wall and Mega Man closer than 48 px: always a high hop over him, so nobody gets stuck in a corner. After each landing 12 frames of rest.

**Tired and angry.** With 4 or less of its 10 left an agent rests 6 frames instead of 12, and its commands use the second numbers below.

### Commands and small attacks
| Agent | Small attack | Command 1 | Command 2 |
|---|---|---|---|
| Clawd | crab run: eyes narrow 18 frames, runs sideways 104 px at 2.6. Jump over | `spawn 3`: three subagents drop from marked places, walk at 0.8 and turn at walls. 1 HP, may drop energy. Ends when all are gone or after 300 frames (4 of them) | `rm floor`: three stretches of floor, 32 px each, blink 60 frames, then burn for 70. Always 48 px safe in a row. Twice (three times) |
| Codex | cursor: throws a `>` at 2.4 at chest height; it turns after 55 frames. Jump twice, or duck under by sliding | `strike --all`: lightning in 5 of 14 columns, marked top and bottom 46 frames, 22 frames of bolt; then other columns, always one free within 32 px (three times) | `git push -f`: blocks slide in along the floor at 1.6, one or two high, 64 px or more apart. Three (five) |
| Gemini star | shards: 14 frames of red, then three to each side at 0, 12 and 31 degrees. Stand between or jump | `starfall`: the lights go down (palette only), 11 stars fall slanted at 0.7 / 1.7, one each 14 frames, never on top of each other (both slants) | `orbit 6`: six stars circle the middle and widen from 16 to 104 px in 180 frames, with a gap of two stars that turns with them (faster) |

- The two commands alternate, the first is chosen at random.
- The star has no face (user): it spins all the time, faster in the air; its colour is its mood: own colours calm, red before an attack, yellow when
  it arrives, white when hit.
- **Changing agents:** its part empty, it flashes 30 frames, everything it made disappears, it goes into the prompt, `exit 1`. The next name is typed, the
  next agent drops out. The third one ends the fight with MM4's own explosion and victory.
- While the prompt is empty (steps 1-5) shots pass in front of it; it is scenery.

### How it fits the NES
- Agents one at a time: one page of 64 sprite tiles per agent with the way of `hack/boss_pages.asm`; palette 3 changes with the agent, palette 2 stays
  the energy bar's (its three colours are the three parts), subagents and shards use it too.
- Lightning is background: each of the 14 columns of the arena is one repeated tile, so a bolt is the change of a tile's picture (16-32 bytes
  a column, five columns fit one frame). Text and window are background as on the last screen. Burning floor and `starfall`'s dark: tile pictures and palette.
- Objects at the worst moment: `spawn` 4 x 4 sprites, `push` 4 blocks x 4, `starfall` 8 x 1, `orbit` 6 x 1. All below 64 with Mega Man and bars.

## The stage
21 screens, original layout. `python3 -I tools/datacenter_art.py map out.png` draws it, `check` proves each room can be crossed with jumps of 3
blocks up and across, slides and ladders, without any item.

| Room | Screens | Idea |
|---|---|---|
| 1 Loading bay | 3 | a Bug on a container, a Cursor over the way, a Dolly before the ladder |
| 2 Riser | 1, up | ledges with Bugs, a Cursor in the middle |
| 3 Server hall | 5 | jumps over racks with Bugs on them; the Orchestrator and its two, once in the open and once before the ladder; cache blocks |
| 4 Cold drop | 1, down | slide under a duct; **checkpoint** |
| 5 Cooling duct | 4 | choice: slide low (health) or walk above past a Dolly; short jumps under sparks with a Cursor; a Dolly before the E-tank |
| 6 Free fall, 6B | 2, down | fall and steer; then the Twin Orchestrators (mini-boss); a lock closes the hatch of the ladder |
| 7 The core | 3 | Captcha over a Bug, a Cursor over cache blocks, both ideas together |
| 8 Gate, 9 Terminal | 1 + 1 | door, second checkpoint (P), arena |

**Cache blocks** come and go in a fixed order: 80 frames there, blinking the last 20, the next one appears 30 before it goes. All in view at once.

## The enemies (second set, 2026-12-24)
User: "these enemies are not great at all, so let's start from the beginning with those and properly brainstorm enemy ideas". Of twelve ideas shown the user dropped Patch Eel, Firewall,
Seeker, Tape Reel, Zombie Process and the Coolant Tank. The first set (Runner, Crawler, Scout, Reviewer, Fork Rack) is gone from the ROM. The user also asked: the Orchestrator's eyes must
not turn orange (they stay white, only its brow shows anger), whoever walks needs a proper walk cycle, the Orchestrator floats around instead of staying in one place.

| Enemy | Energy | Touch | Behaviour |
|---|---|---|---|
| **Bug** 24 x 16 | 3 | 2 | Crawls, turns at walls and edges, rests now and then. An ordinary shot splits it into two small ones that run at 1.375 (1 energy each); a charged shot ends it without |
| **Dolly** 24 x 40 | 3 and 3 crates | 4 | Patrols, stops, rams. Each shot knocks a crate off, which falls; fewer crates, faster. The last one gone it lies flat and races: jump over it |
| **Orchestrator** 24 x 32 | 6 | 3 | Floats in a figure eight, 40 px to either side and 10 up and down. Points: its two subagents charge. Raises the baton: they stack into a wall in front of it (shots bounce off), go along with it, then jump at Mega Man |
| its **subagents** | 1 | 2 | Without their Orchestrator they panic, bump into walls and are gone after a while |
| **Captcha** 24 x 32 | 5 | 3 | Its light looks for Mega Man. Who moves in it is shot at; who stands still ticks off its squares, then the eye shuts and it can be hurt |
| **Twin Orchestrators** (mini-boss) 48 x 48 | 16 each | 4 | Below. (They replaced the Load Balancer, a pair of scales, on the user's request) |
| **Cursor** 16 x 24 | 1 | 3 | A mouse arrow with an eye. Within 104 pixels it sends four corners to Mega Man; 36 frames on him (they lose him while he slides, climbs or outruns them) and it is locked on: a pointing hand flies to where he *was*. If he is there it takes him by the head, lifts him and drags him to one of two places of that screen, chosen at random (`Cur_Grab`, `.x/.y`; on screens 1, 11, 14 and 17 one of them is over the contacts). Ten presses of jump, left or right free him (left and right shake the hand); so does being hurt or shooting it before. If he isn't there it looks left and right with a question mark for 2 seconds. After a drop it rests as an hourglass. Its touch does no damage |

### Twin Orchestrators
User, 2026-12-24: "Change the load balancer boss to be a bigger version of the orchestrator", "With a proper health bar", "How about the fight is twin orchestrators", "Maybe repurpose the sine wave
attack for them but a lighter version but musical notes", "when all notes are on screen they stop and drop in a random order".

- Purple and orange, each with a bar of its own (16 points; `Twin_Bar`, `hack/draw_fast.asm`). They float down while the bars fill and cannot be hurt until then. A jumping buster shot reaches both.
- They take turns: while one conducts the subagent they share, the other sends notes or swoops at Mega Man. Every fifth step they change sides.
- **Notes:** six, one every 16 frames, go to the far side along a wave of 20 px up and down. When the sixth is out all of them stop, tremble and drop one by one in one of eight orders.
- Whoever is left acts half as fast again and has two subagents. With both gone the lock on the hatch goes too.
- Code: `hack/datacenter.asm`, `Twin_*`, `Note_*`; art: `twin`, `note`, `bar`, `lock` in `tools/datacenter_foes.py`.
- **Speed:** the room held 30 steps of the game per 60 frames when it was first built, now 48-60. What it took: the unrolled loops of `hack/draw_fast.asm`; no calls for other stages' extras (`Core_Hooks`,
  `Core_Rain`); subagents and notes do not ask for the blocks of a flat floor (`Work_Fall`); the moving background tiles wait while notes are out (`Twin_Bars`).

- **Art:** `tools/datacenter_foes.py` (`python3 -I tools/datacenter_foes.py OUT.png` draws all of it): pictures as shapes, cut into 8 x 8 tiles per room; at most 96 tiles a room. Walkers have
  four pictures whose steps fit their speed. Colours: two sprite palettes per room (`ROOMS`).
- **Tables:** `tools/datacenter_stage.py` `foes()` writes bank `$80/$81` (sprite lists, animations), `$83` (tile pages) and `hack/gen/datacenter_foes.asm` (pages and palettes per room).
- **Loading:** `hack/datacenter_foes_load.asm`, bank `$84`. On the way into another room the old enemies are deleted, then only the pages that differ are sent, 5 tiles a frame.
- **Behaviour:** `hack/datacenter.asm`, bank `$82`. The index of the object at work is in `$EB` (not `$96`). Labels are global over all files: a second one of the same name silently wins.
- **Damage:** `tools/datacenter_stage.py`, `soft` and `hard`.
- **Tests (Mesen):** `tools/verify_datacenter_foes.py [split charged crates conductor still moves grab places_a places_b places_c escape pause miss shoot twins fair]` (what they do), `tools/verify_datacenter_enemies.py [screen ...]` (each comes, moves
  smoothly), `tools/verify_datacenter_rooms.py [room ...]` (tiles, colours, pauses, room changes).

## Weapon: PROMPT (in the ROM)
Slot 8 (`$B8`), chosen by the user on 2026-12-24 over a weapon with only the subagent and one with closing walls. `hack/prompt.asm` (objects), `hack/prompt_fire.asm`
(trigger), art in `tools/weapon_gfx.py` (`prompt_art`), menu icon in `tools/menu_icons.py`. One command from each agent, by the D-pad when B is let go:

| Input | Command | What it does | Units | Damage |
|---|---|---|---|---|
| B | `spawn` | a subagent runs at 2 px a frame for up to 150 frames, falls off edges, climbs steps (up to 36 px, as many as come) and one higher wall; ends at the second | 1 | buster x2 |
| Up + B | `strike` | a bolt falls through the whole screen, walls too, 48 px ahead | 2 | x4 |
| Down + B | `orbit` | three stars circle outward to 26 px round Mega Man, 44 frames, and go with him | 2 | x3 |
| full charge, let go | Fast Mode | orbit (72 frames), after 8 frames strike three times, 32 px further each, after 16 a subagent at 3 px a frame | 6 | the same |

Each command is there once at a time. Nothing stops them; an enemy is hit again when its hit flash is over. No boss is weak to it. Ballos loses 2, as to most weapons.
Beating the agents gives it ("YOU GOT PROMPT"); the stage select no longer clears `$B8`. Test: `tools/verify_prompt.py`.
Limits: beside Gemini on the floor there are up to 11 sprites on a line, so the subagent is partly not drawn there (it still hits). It sinks in Mario's quicksand.

## Room in the ROM
| Need | Where |
|---|---|
| Map, blocks, screens | bank `$24` (Doc Gemini's leftovers; keep the weapon table at `$B700`) |
| Background tiles, 4 KB | `$5A:$A200` (Doc Gemini's) |
| Code and sprites, about 8 KB | bank `$25` below `$B700` and `$4C:$A100` (Doc Spark's leftovers) |
Doc Gemini and Doc Spark have not been reachable since Doc Robot's stage was cut to one, apart from the debug ROM's stage list. Before use: search for
other readers of these banks.

## Order of work and proof
1. Arena and fight, reachable from the debug stage list. Mesen: every command seen, dodged by script and hit by script; the three parts empty in turn;
   no more than 8 sprites a line for longer than a blink; death and retry in each step.
2. Stage and subagents. Mesen: each state of each enemy by its own fixture; a controller-only run from start to the door.
3. Stage select picture and name (AGENTS), intro, credits entry, battery save, fortress condition (six bosses instead of five).
4. Music: a new song or an existing one, user's choice.
