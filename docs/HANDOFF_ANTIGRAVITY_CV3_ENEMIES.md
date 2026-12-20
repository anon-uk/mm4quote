# Handoff: exact Castlevania III enemies for Mad Forest (from Claude, 2026-12-19)

**Status 2026-12-20: done by Claude** (the user asked Claude to finish it). The port as built
is described in docs/MADFOREST_ENGINE.md, section "CV3's enemies"; the log is in
docs/ACTIONS.md. Kept below for reference.

The user asked Claude to stop this task and leave precise instructions for Google
Antigravity. This file has everything Claude decoded, the chosen design, and the steps to
finish. Read it fully before starting.

**Goal (the user's words):** Mad Forest's enemies must be exact to Castlevania III: placement,
health, AI and sprites. The current enemies "are somewhat glitchy and not-exact to CV3".

**Where things stand:**
- The stage is complete, with no enemies spawned yet. It has all ten CV3 rooms, the room
  engine, real CV3 stairs, and Trevor in the arena.
- Only the arena's boss trigger ($79) is in the spawn list.
- The old approximate enemy code still sits in `hack/madforest_enemies.asm`. It is assembled
  but nothing spawns it.

## 0. Before anything

1. Read, in this order:
   - `CLAUDE.md`;
   - `docs/HANDOFF_ANTIGRAVITY.md` ("Before anything" and "Rules that bite");
   - `docs/MADFOREST_ENGINE.md` (rooms, stairs, RAM `$6040-$604A`);
   - the last entries of `docs/ACTIONS.md`.
2. Work on `main`. The starting commit is the one that adds this file; the commit before it
   is af81d6c.
   - Last sent ROM SHA1: `d32c2122d6e1b9d7e4bd892b656dc0140b868988`.
   - Debug ROM SHA1: `6de0a696dbd78964d985af1c4d2b5561e9cb0781`.
3. CV3 disassembly: `cyneprepou4uk/NES-Games-Disassembly`, folder `Castlevania 3`. Clone it
   and symlink it as `build/references/NES-Games-Disassembly` (gitignored); tools read it
   through `CV3_DIR`. **Do not build or run CV3 itself.** Claude's attempt was refused by its
   safety checks. Use only the disassembly's code, data and `CHR_ROM.chr`.
4. Emulator rule (user's decision): cynes only for exploration. Every pass/fail check, and
   every check before a ROM is sent, runs in Mesen. If they disagree, Mesen is right.
5. Each ROM you send must come with the debug ROM (`python3 -I tools/debug_rom.py`, then
   `tools/verify_debug_rom.py`). Never commit ROMs. Log every action in `docs/ACTIONS.md`.

## 1. Reference tool (committed)

`tools/cv3_enemy_ref.py` reads bytes straight from the listings and draws any CV3 metasprite
with the exact sprite CHR banks of a Forest room:
- `mem(file)` returns `{cpu address: byte}` for one bank file;
- `anim_entries(type)` and `sprite(type, id)` return the animation and sprite data;
- `sheet(...)` draws a contact sheet.

Example (all Forest enemies, written to `build/cv3_forest_enemies.png`):
```
python3 -I tools/cv3_enemy_ref.py sheet build/cv3_forest_enemies.png "07 0,0 08 a 04" \
  "08a 0,0 08 a 23" "08b 0,0 08 a 02" "09 0,1 08 a 17" "0Aa 0,1 08 s AC" "0Ab 0,1 08 s EE" \
  "63e 1,0 12 s 0A" "17 2,0 08 a 22" "0E 2,1 08 s 4E" "12 2,1 08 s 3E" "22 3,1 08 a 20" \
  "0C 3,1 08 a 07" "04 3,2 08 a 01" "1D 4,1 08 a 1C"
```
Each item is `LABEL ROOM TYPE KIND VALUE`:
- ROOM is CV3 `blk_id_lo,blk_id_fr`;
- TYPE is the CV3 obj_type;
- KIND `a` is an animation-table index; KIND `s` is a static sprite id.

## 2. How CV3's enemies work (decoded; addresses are CPU addresses in the named bank file)

### Spawners (`bank_94`)
- **Per-room column lists.** Each Forest room has a spawner list (`off_95B9..off_96BD`, labels
  containing `Forest_of_Madness`). Each entry covers one 64 px column and holds (template,
  candle).
- **Templates.** A template indexes `tbl_A03F_spawner_templates_data`, which gives the spawner
  script id (`con_sp_en_XX`), X offset, Y, cfg and delay.
- **Script and object id.** The spawner script id indexes `tbl_9282_spawning_ai_script` (the
  AI script) and `tbl_92DA_spawning_obj_id` (the object id).
- **HP.** `sub_9332_set_hp_for_enemy` gives `tbl_934F[obj - $40]` for obj >= $40, $20 for
  obj 8, else $40. The player's HP is also $40 (bank_80 `$90C1`).
- **Spawner handlers** (`tbl_8527_enemy_spawners` → `ofs_040_XX_...`) are code. Some spawn
  once per column. Others are generators:
  - `$48` spawns Medusa Heads at the screen edge, at the player's Y ± a table (`$882E`).
  - `$2D` spawns every $80 frames at the side the player faces, at the player's Y (`$894C`).
  - `$29` respawns its object $80 frames after it dies (`$8C15`).
- **Spawn routine.** `sub_8DFF_spawn_object` clears the slot (`sub_0x03FEE7`), sets anim id 0,
  X/Y, `ai_script` and `obj_id`. It does not set obj_type.

### The Forest's placements, scripts, objects and HP
Rooms are `(blk_id_lo, blk_id_fr)`. MM4 room numbers are from `tools/madforest_stage.py`.

| CV3 room | MM4 room | Spawner @ column X (Y) | AI script | Obj | HP ($40 = full) | Enemy (from its sprites) |
|---|---|---|---|---|---|---|
| (0,0) | R0 | $48 @ $140, $2C0 | 07 | $4B | 4 | Medusa Head (edge generator, sine flight) |
| (0,0) | R0 | $18 @ $280 | 08 | $4C | 12 | sprouting ghoul (grows from a drop, then hops) |
| (0,1) | R1 | $16 @ $080, $1C0 | 09 | $4D | 2 | bone-throwing Skeleton |
| (0,1) | R1 | $17 @ $140 | 0A | $4E | 2 | chain-whip Skeleton |
| (1,0) | R2 | $44 ×10 @ $1C0..$4C0 (Y $70-$8C) | 63 | $5F | 4 | Owl (eyes in the dark, then flies) |
| (2,0) | R3 | $19 @ $0C0 | 17 | $5B | 4 | Mud Man (rises from a mound) |
| (2,0) | R3 | $0B @ $100 | 0E | $52 | 4 | Fleaman |
| (2,0) | R3 | $42 @ $3C0 | 00 | $74 | 64 | special object (not an enemy script; check what $74 is) |
| (2,1) | R4 | $0E ×2 | 12 | $56 | 36 | Bone Pillar |
| (2,1) | R4 | $0B ×2 | 0E | $52 | 4 | Fleaman |
| (2,1) | R4 | $08 ×3 | special | — | — | special spawner (obj 00/02) |
| (3,0) | R7 | $17 | 0A | $4E | 2 | chain-whip Skeleton |
| (3,1) | R6 | $2D ×3 (Y $A0) | 0C | $50 | 4 | yellow jellyfish flyer (edge generator) |
| (3,1) | R6 | $2E ×4 (Y $B8) | 22 | $5E | 4 | swamp bubble (2-frame, yellow) |
| (3,2) | R5 | $27 | 04 | $49 | 2 | Raven (perched, then flies) |
| (4,0) | R9 | $13 | 21 | $57 | 4 | Mud Man / whip Skeleton combination |
| (4,0) | R9 | $09, $0A, $08, $06 | special | — | — | special spawners (obj 00/02) |
| (4,1) | R8 | $29 ×4 (Y $30) | 1D | $5D | 4 | ceiling Spider (descends, shoots) |
| (4,1) | R8 | $17 ×2 | 0A | $4E | 2 | chain-whip Skeleton |

**Get exact columns, Y and candles from the data. Do not copy them from this table.** Claude's
decoder was a scratch script; port its logic into a tool:
- parse each room's list;
- for entry `c`, column X = `c * 64`;
- template data = `[script, X offset, Y, cfg, delay]`.

Claude identified the enemy names from the sprites. Treat the names as inferences; the
script, object id, HP and positions are data.

### AI scripts (`bank_96`)
- **Format.** `tbl_BEA1_ai_scripts_data[ai_script]` points at 4-byte steps: opcode plus three
  arguments. The interpreter is at `bank_96 $BCF8..$BD4E`. Opcodes below $80 use
  `tbl_BD4F_ai_subscript_handlers`; $80 and up use the same table + $100. Handler names are
  `ofs_039_ai_subscript_XXXX_NN`.
- **Size.** The 13 Forest scripts have 181 steps and use 57 distinct opcodes.
  - Counts per script: 04:6, 07:5, 08:9, 09:12, 0A:14, 0C:7, 0E:12, 12:9, 17:21, 1D:17,
    21:31, 22:2, 63:36.
  - Bones, fire and other projectiles are created by handlers (for example
    `sub_8E6F_prepare_enemy_projectile_data`) and run their own scripts. Include those.
- **Objects with obj_id >= $10 run bank_96 scripts.** bank_92's `tbl_89EF` system is for ids
  below $10; ignore it.

### Graphics
- **obj_type and animation.** obj_type (even) selects both tables:
  - `bank_FF tbl_EFB4_animation_data[type]`: entries are (first sprite id, timer, 2 × frames).
    Frames are id, id+2, and so on.
  - `bank_9A tbl_823E_sprite_data[type]`: word per sprite id; the sprite format is in
    `tools/cv3_enemy_ref.py: sprite()`.
- **Where each enemy gets its graphics:**
  - opcode `13` (type, animation index): animated (`sub_EF5C_prepare_animation`);
  - opcode `set_obj_type_and_anim` (type, sprite id): one static frame;
  - opcode `07` calls `sub_8259`: type 08, animation `tbl_826C[obj_id - $48]` (the table is
    printed in ACTIONS.md, 2026-12-19);
  - opcodes `95`, `8C`, `8D` pick the type/animation from the room's CHR bank
    (`tbl_82CD`, `tbl_82D1`, `tbl_8305`, comparing `$48`/`$49`). Example: script 07 in (0,0)
    gets type 08, animation 04.
- **Sprite CHR per room.** These are 1 KB banks of `CHR_ROM.chr`:
  - `$5122`/`$5123`: `bank_80` tables `$8314..$8324`;
  - `$5124` = $40, `$5125` = $36 ($4C in (4,0)), `$5126` = $4D, `$5127` = $43;
  - the tile → slot rule is in the tool. All values are in `ROOMS` in the tool.

## 3. Chosen design: run CV3's own AI code (Claude's recommendation)

Hand-translating 57 opcodes plus their helpers invites exactly the "not exact" result the user
complained about. Copy CV3's AI bank and run it instead.

1. **Banks.** Copy `bank_96` (16 KB, CPU `$8000-$BFFF`) into empty ROM banks `$7B` (→
   `$8000`) and `$7C` (→ `$A000`). They were checked empty on 2026-12-19; `tools/expand.py`
   says `$40-$7D` belong to the hack. Map both, run, then restore `$F5`/`$F6` + `Bank_Apply`.
   - Precedent: `tools/mm3_port.py` (docs/MM3_PORT_PLAN.md) extracts and relocates MM3's
     object code for the Doc Robot stages. Reuse its approach: label closure, RAM
     relocation, replaced engine routines.
   - You may extract only the closure of the Forest scripts' handlers instead of the whole bank.
2. **RAM.**
   - CV3's object arrays are `$0400-$07FF`, stride 1, slot = X; slot 0 is the player.
     Relocate absolute references in that range to `$7900-$7CFF`. That battery RAM is the
     MM3 Doc stages' image, unused in stage 6.
   - Zero page: CV3 uses `$00-$17` temporaries plus globals that clash with MM4 (`$1A` frame,
     `$1F` random, `$32-$34` block ids, `$68` scroll type, `$6C` object index, `$6E` camera
     speed, `$AB` stopwatch, `$BA`, ...).
   - Either remap those globals to absolute RAM when reassembling (changes instruction sizes,
     fine when reassembling from source), or swap a 256-byte zero-page image around each call
     (copied bytes cannot change size).
   - Set the globals for the Forest: `ram_blk_id_hi` = 2, `blk_id_lo`/`blk_id_fr` from
     `MF_ROOM` (table in `madforest_stage.py`), `ram_quest` = 0, `ram_chr_bank_5122/5123`
     from `ROOMS` (scripts 07/04 branch on them).
3. **Fixed-bank calls** to replace with shims in bank `$7B`/`$7C`:
   - `clear_XY_speed` FED8; `play_sound` E26F (map to MM4 sounds or no-op);
   - `check_for_reaching_position` FC2E; `jump_to_pointers_after_JSR_A` E87D;
   - `clear_object_speed_and_data` FEE7; `check_tile` FC26 (must read MM4's collision
     through MF terrain);
   - `prepare_animation` EF6C and `object_animation_handler` EF85 (copy these, with
     `tbl_EFB4`);
   - `add_points_for_killing` E7DC, `kill_enemy` E7D1, `calculate_weapon_drop` E7BB,
     `add_points`/`hearts`/`life` E787/E770/E758 (map to MM4 drops or no-op);
   - `find_empty_object_slot_01_0C` FEC9; E621, E7C6, E7EC, E77C, FF40, FF9A, FFBA, FF8A
     (read each one).
   Claude counted 27 distinct external targets:
   `grep -oE "(JSR|JMP) (sub|loc)_0x0[0-9A-F]{5}\w*" bank_96.asm | sort | uniq -c`.
4. **Bridge, every frame in stage 6** (hook next to `MF_Tick50` in `hack/plains_water.asm` /
   `hack/madforest_engine.asm`):
   - Mirror Mega Man into CV3 slot 0: screen X = world X − camera X, plus Y and facing.
   - Run the interpreter (`$BCF8` entry) for each live CV3 slot with `X` = slot.
   - CV3 positions are screen coordinates (8-bit). Keep a world X per slot and re-derive
     screen X each frame. CV3 also shifts objects by the camera speed elsewhere (`$6E`); do
     that in the bridge.
   - Draw and collide through one MM4 proxy object per CV3 enemy. Give it a new MM4 type in
     bank `$45`, choosing unused types as described at the top of
     `hack/madforest_enemies.asm`.
   - Proxy behaviour: position from CV3, frame chosen by (obj_type, anim_id) → MM4 metasprite,
     HP from CV3 (scale: CV3 $40 = full player bar; MM4's buster/whip damage table is in
     bank `$44`), MM4 handles shots, contact damage and death.
   - When MM4 kills the proxy, clear the CV3 slot (`ram_obj_id` = 0).
5. **Spawning.**
   - Write a tool (in `tools/madforest_stage.py` or a new `tools/madforest_spawns.py`) that
     turns each room's CV3 spawner columns into MM4 spawn records. Use real positions: CV3
     column X + template X offset, template Y.
   - Each record creates a "spawner proxy" running the CV3 spawner handler, or a simplified
     equivalent that keeps CV3's rules: one-shot per column, the `$48`/`$2D` edge generators
     with their delays and Y tables, and `$29` respawn after $80 frames.
   - Spawn data must regenerate in `build.sh` like the existing stage data.
   - Candles (`con_sp_cndl_XX`) are optional. Ask the user before adding them.
6. **Sprites.**
   - Extend `tools/madforest_gfx.py`: build each frame from CV3 metasprites with the room's
     CHR (use `tools/cv3_enemy_ref.py`), pack the tiles, and emit MM4 metasprites.
   - MM4 has only sprite palettes 2/3 free for enemies. Map CV3 palettes like Trevor's
     (`CV3_PAL`) and document every compromise.
   - Rooms use different CHR. Upload each room's enemy tiles during `MF_Transfer` (rendering
     is already off there) or keep one merged set if it fits `TILE_LIMIT`.
   - **The user rejects visible glitches** (black squares, colour corruption). Check
     screenshots after the pause menu too.
7. **Remove the approximate enemies** in `hack/madforest_enemies.asm` once the port works.
   Keep Trevor's code, which is shared in the same banks; check before deleting.

Fallback if the copied engine proves impossible: hand-port each script step for step from the
handler code with the exact constants, one enemy at a time, and say so in the docs. Do not
invent behaviour.

## 4. Definition of done (Mesen)

- New Mesen script `tools/verify_madforest_enemies.py`:
  - per room, the enemy objects appear at the CV3 positions with the CV3 HP;
  - each enemy's first N frames of motion follow its script (for example the Medusa Head's
    sine and X speed $0110; the Owl wakes when the player is near; the Spider stops at Y $30);
  - the whip and buster kill them;
  - no OAM overflow flicker beyond MM4's normal;
  - screenshots per room, before and after the pause menu.
- `tools/verify_madforest_route.py` still passes. With enemies present, it may need to hold
  HP or pause enemies. Say so honestly, and keep one protected and one unprotected run as the
  Plains route does (docs/PLAINS_ROUTE.md).
- Full suite (`docs/HANDOFF_ANTIGRAVITY.md` "Test suite") plus `verify_trevor`,
  `verify_madforest_tiles`, `verify_debug_rom`.
- Update `CLAUDE.md` (new tests and tools), `docs/MADFOREST_ENGINE.md`, `docs/ACTIONS.md`.
  Send the ROM plus the debug ROM.

## 5. Still open with the user

- Whip ammo: should Trevor's Vampire Killer be unlimited like CV3's, or keep costing 1 energy
  per crack? Unanswered; don't change it without asking.
- After the enemies, the user wants Shovel Knight's stage rebuilt as the real Plains of
  Passage (assets in `assets/plains/`).
