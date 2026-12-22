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
  The resumed state handler receives X = 0, the player object slot, as in native
  Player_Update. `tools/verify_ladders.py` checks a native ladder and the R3-to-R4 stair transfer.
  (A first version put an 8-byte wrapper at $3F:$E259, which stage_select.asm already uses:
  the stage select broke.)
- Room flags `$B530`: only R0 and the arena keep flag $20. MM4's scrolling walks on into
  room + 1 at a room's right end when that room has $20 ($3E:CB11); only R9 -> arena (the boss
  door) should. MF_Body keeps $20 in `$2B` (horizontal room; the pause menu's redraw reads it).
- A transfer redraws 33 columns with rendering off, then turns rendering on. CV3 scrolls
  vertically between rooms; this is an approximation.

## RAM

`$6040` MF_SEG, `$6041` MF_ON, `$6042` MF_T, `$6043` MF_UP, `$6044-45` MF_C, `$6046` MF_N,
`$6047` MF_ROOM, `$6048-49` MF_PX, `$604A` MF_PY; CV3 bridge `$7D00-$7DC2` and CV3's objects
`$7900-$7CFF`, collision bitmap `$7E00-$7E8F` (battery RAM, free before; arbitrary at power-on, so every use is guarded by
`$22 = 6`).

## CV3's enemies (Claude, 2026-12-20)

CV3's own enemy code runs on CV3's own data; MM4 only hosts it. Files:
`tools/cv3_port.py` (the image), `hack/madforest_cv3.asm` (runner + bridge + sprites),
`tools/cv3_sprites.py` (sprites), `hack/madforest_enemies.asm` (proxy types).

- **Code image (banks $7B/$7C):** CV3's bank_96 (object AI interpreter, collision, damage)
  in place at $8000-$BFFF, plus the parts of bank_94 (spawner columns, spawner scripts),
  bank_88/8C and the fixed bank_FF it calls, relocated into bank_96's free holes. CV3's
  $0400-$07FF object RAM is moved +$7500 ($7900-$7CFF). The AI scripts kept are the
  Forest's, found as a fixed point: the rooms' spawner scripts, every script a kept handler
  sets (`LDA #n` .. `STA $05EF`), the death scripts (bank_88 tbl_B6A1) and the Bone
  Pillar fireball's ($60). A missing script once let a handler run over reused bytes and
  write the MMC3 bank-select register (room 4 hang).
- **Runner (bank $7C):** NMI off, zero-page swap (45 bytes; unrolled, `CV3_ZPIn/Out`,
  14 cycles a byte), then CV3's room set-up (bank_94 $8047) or one frame: spawner columns
  as the camera moves ($808A), per slot 1-$12: MM4's damage handed in as CV3's own
  (bank_96 $B4C4), camera shift, AI, movement/animation, off-screen removal; then spawners.
- **Bridge (bank $41, `CB_Frame` from MF_Tick):** camera and Mega Man into CV3's RAM (slot 0:
  screen X, Y - 4, facing), the runner, then one MM4 proxy object per CV3 object CV3 would
  hit-test (types $37/$4E/$39/$3A/$3E/$5F by CV3 damage class, `CB_HitTab`). Proxies carry
  MM4's contact damage and take MM4's weapons; damage goes back to CV3 (CB_DMG) the next frame.
- **Wire** reserves the captured CV3 slot in `CB_HELD` ($7D83). The runner skips that
  slot during ordinary movement while the MM4 proxy controls position and facing.
  CB_Assist runs the held attack script with an outward aim point. CB_FRIEND tracks
  newly spawned attacks so they hit enemies without receiving hostile MM4 proxies.
  CB_WhipContact checks frame $EE for hostile whip reach. Shield HP is the remaining
  CV3 HP divided by four, rounded up. The proxy's normal $40 damage counter is temporary
  bookkeeping. When the proxy disappears, the bridge retires its CV3 object as well.
- **Sprites:** `tools/cv3_sprites.py` turns every frame the Forest's enemies use into MM4
  8x8 sprites. Each distinct pattern has a slot in sprite tiles $A0-$FF (PPU $1A00-$1FFF)
  for the whole stage; a room uploads its patterns (up to 74) and its two enemy palettes
  (MM4 sprite palettes 2/3, from CV3's palettes 1-3 and the room's tbl_89CE colours) with
  rendering off: `CB_Upload`, called by MF_Transfer (`MF_Chr41`) and the stage start
  (`MF_Chr50` from Plains_InitialGfx, room = `$46`). `CB_Draw` (bank $45, Quote_BankY from
  Core_Rain, after MM4's objects) places CV3 slots 1-$12 with bank_9A $8079's rules
  (facing, spr_A palette override, carry rule for screen edges), starting slot rotating each
  frame, at most `CB_MAXSPR` (32) sprites a frame.
- **Floor alignment:** Enemy sprites and proxies use the enemy's CV3 Y in the same
  coordinates as the room tiles. OAM stores one less than the first visible scanline.
  The wave bat probes under both wings during low flight. The hopper clips to the
  floor after movement, then runs its usual landing behavior on the following tick.
- **CPU time:** MM4's own frame in this stage reaches ~20k cycles; CV3's frame is ~5-8k and
  the draw ~1-5k. Room R2 (four ravens) still drops about one frame in five (it was one in
  two before the unrolled swap and the faster draw). `tools/profile_madforest.py` measures it.
- **Left to MM4:** contact damage and weapon hits (proxies), sound, drops/score/hearts.

## Not done

- Candles (left out; the user decides).
- CV3's sound effects for enemies.
- Vertical scrolling between rooms (redrawn instead).
- Further CPU savings (proxies, MM4's own frame) so R2 never slows down.
