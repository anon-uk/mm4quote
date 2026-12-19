# Mad Forest room engine (stage 6)

Castlevania III's Forest of Madness, all ten rooms, as MM4 stage 6, linked the way CV3 links
them. User, 2026-12-19: "Change MM4's camera/room engine", "Real CV3 stairs".

- Data: `tools/madforest_stage.py` (reads the CV3 disassembly through `tools/cv3_forest.py`)
  writes `hack/gen/madforest_stage.asm`: stage bank $26 (map), CHR bank $40, engine tables in
  bank $41 $9800/$B400.
- Code: `hack/madforest_engine.asm` (bank $41, small trampolines in bank $50).
- Test: `tools/verify_madforest_route.py` (Mesen, ~2 min): the whole route by controller,
  R0 -> R9 -> Trevor's arena.

## Rooms

MM4 room = position in `ROOM_ORDER`; R10 is the arena (drawn from (0,0) screen 1).

| Sub-level | Rooms (CV3 key) | Linked by |
|---|---|---|
| 0 | R0 (0,0), R1 (0,1) | stairs up/down |
| 1 | R2 (1,0) | R1's stairs up -> R2 start; R2 right edge -> sub-level 2 |
| 2 | R3 (2,0), R4 (2,1) | stairs both ways; R3 right edge -> sub-level 3 |
| 3 | R5 (3,2), R6 (3,1), R7 (3,0) | stairs down; R7 left edge -> sub-level 4 |
| 4 | R8 (4,1), R9 (4,0) | stairs; R9's boss door (MM4's) -> R10 |

Sources: stairs `bank_8E _off051`; stair transfer bytes `bank_90 _off044`; sub-level starts
`bank_88 _off048`. The edge exits (R2/R3 right, R7 left) are inferred from the room art and
the stairs; CV3's own door code was not located.

Checkpoints: 1 = sub-level 2's start (R3), 2 = R9 (the boss corridor; `goto_boss("dive")`).

## Stairs

- Mount: hold Up at a bottom end or Down at a top end, feet within 6 px and X within 13 px of
  the end (CV3's window). CV3 walks Trevor to the stair; here Mega Man snaps to it.
- On stairs (player state 3 with `MF_ON` = 1): 1 px a frame on each axis; Up or the rising
  direction climbs, Down or the other way descends; can fire (stands still while firing, as
  CV3 does while attacking); cannot jump. Steps off at the segment's end.
- Leaving the room's top (y < $14) or bottom (y >= $D4) on stairs goes to the room above or
  below: camera screen + the CV3 byte, same screen X, Y -/+ 192, still on the same stairs.
- Floors a staircase passes through are ladder tops ($40) in the map. MM4 kills the player
  when either of two points 4 px above and below his centre is in a solid cell
  ($3A:808A, probe $3E); CV3's stairs pass through floors. Ladder tops are stood on like the
  floor. MM4's ladder grab on one is cancelled (Mad Forest has no ladders), and Mega Man is put
  back where he stood the frame before (`MF_PX`/`MF_PY`, saved at the end of every MF_Tick):
  the grab centres him on the 'ladder' and moves him 12 px down, so without that the mount
  check missed unless Down was pressed at the stair end's exact pixel, and he dropped into the
  stair shaft (R4's down stairs: a pit with no way on; reported by the user, fixed 2026-12-19).
  Out of reach of an end he just keeps standing (vertical speed reset, no bob).

## How it hooks MM4

- Every frame: Core_Hooks -> Plains_WaterTick -> (stage 6) MF_Tick50 -> bank $41 MF_Tick:
  `$2E` = camera screen - room start; mounts; edge and stair transfers.
- Player state 3: the state table entry ($3C:$80FD/$8111) points at `Plains_Far` itself.
  Player_Update jumps there with A = >Plains_Far, which the bank $50 dispatcher sends to
  MF_Stair50. MF_Stair returns the bank $3C routine to continue with (MM4's ladder off stairs,
  else Player_FireWeapon) and MF_Stair50 puts it on the stack under Plains_Far's return, so
  Plains_Far's last RTS goes there with bank $3C mapped again. No fixed-bank bytes are used.
  (A first version put an 8-byte wrapper at $3F:$E259, which stage_select.asm already uses:
  the stage select broke.)
- Room flags `$B530`: only R0 and the arena keep flag $20. MM4's scrolling walks on into
  room + 1 at a room's right end when that room has $20 ($3E:CB11); only R9 -> arena (the boss
  door) should. MF_Body keeps $20 in `$2B` (horizontal room; the pause menu's redraw reads it).
- A transfer redraws 33 columns with rendering off, then turns rendering on. CV3 scrolls
  vertically between rooms; this is an approximation.

## RAM

`$6040` MF_SEG, `$6041` MF_ON, `$6042` MF_T, `$6043` MF_UP, `$6044-45` MF_C, `$6046` MF_N,
`$6047` MF_ROOM, `$6048-49` MF_PX, `$604A` MF_PY (battery RAM, free before; arbitrary at power-on, so every use is guarded by
`$22 = 6`).

## Not done

- CV3's enemies and candles (spawner columns: `bank_94 off_95B9..off_96BD`, decoded in
  ACTIONS.md). The stage has no enemies now; the earlier approximate enemies in
  `hack/madforest_enemies.asm` are not spawned.
- Vertical scrolling between rooms (redrawn instead).
