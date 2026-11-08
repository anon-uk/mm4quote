# MM3 enemies in Doc Robot's stages: porting MM3's own code (plan)

User (2026-11-08): "the doors need to be proper doors, now add the mini bosses and enemies and
everything else, it should have been a straight forward port". Choices: doors look and open
like MM3's shutters and each stage really ends; **reuse MM3's code** (not rewrites); enemies
first, then the 8 mid/end Doc Robots.

## Why not run MM3 itself
MM3 animates and changes sprite sets by switching CHR-ROM banks every frame; this cartridge has
CHR-RAM only (MM4). Its whole engine would also replace Quote (weapons, HUD, Booster).

## Inventory (MM3's object list `$AB00-$AE00` of stages 8-11 -> bank 0's `enemy_main_ID_g` ->
`sprite_main_ptr` names in bank1C_1D.asm)
28 routines, ~2,850 source lines: bikky, bolton_and_nutton, bubukan, cannon, doc_robot_intro,
elecn, electric_gabyoall, giant_springer, gyoraibo, hammer_joe, hari_harry, hologran,
item_pickup(.large), jamacy, junk_block, mechakkero, metall_dx, needle_press, nitron, parasyu,
peterchy, potton, spinning_wheel, trap_platform, unknown_0C, unknown_14, walking_bomb, yambow;
plus giant_met (bank 12) and surprise_box. About 60 shared helpers (movement with MM3's tile
collision `code_1FF580/5C4/606/642`, `face_player`, `reset_sprite_anim`, slot finding, gravity).

## Design: MM3 behaviour, MM4 body ("proxies")
- Each MM3 object is an ordinary MM4 object (new type per stage/kind) in MM4's slots: MM4 does
  the spawning from the map list, Quote's weapons and damage (all Cave Story weapon rules),
  contact damage, hit flash, death explosion, drops and drawing.
- Its behaviour is MM3's own main routine, reassembled from the disassembly into free banks
  `$73-$7C` with MM3's object RAM relocated (`$0300-$05FF` -> a 32-slot image in battery RAM
  `$7900-$7BFF`; zero-page engine variables to shadows). Each frame the proxy's AI copies its
  MM4 slot into the image slot, runs the MM3 routine, and copies position/facing/animation back.
  MM3 slot `$10+i` <-> MM4 slot `8+i`; children MM3 code spawns (`find_enemy_freeslot_y`) get
  MM4 proxies the same frame. MM3 slot 0 (Mega Man) mirrors Quote.
- Terrain: MM3's own collision code, reading an MM3-format copy of each stage's collision
  (screens/blocks/metatile attributes with this hack's adaptations) mapped at `$A000`.
  MM3's "fixed bank" helpers sit in the `$8000` bank (they switch `$A000`); main routines in
  `$A000` banks chosen per routine (as MM3's own `$F5` selection).
- Drawing: MM3 animation sequences (banks 1A/1B, OAM IDs) converted at build time to MM4
  sprite-bank animations (as done for Doc Robot, tools/docrobot2chr.py); the proxy sets MM4's
  anim id/frame from MM3's `$05C0/$05A0` each frame. Sprite tiles packed per stage into the
  sprite CHR-RAM MM4 leaves for enemies (room overlay sets, bank `$29`).
- Sounds: MM3 sound ids mapped to MM4's nearest. Items: MM3 pickups become MM4 pickups.
- Platforms (spinning wheel, trap platform, Bolton & Nutton, junk block): need MM4's ride
  mechanism; researched when reached.

## Steps
1. `tools/mm3_port.py`: extract routines by label closure from the entry points, rewrite RAM
   operands, emit `hack/gen/mm3_port.asm`; report sizes and unresolved dependencies.
2. Adapter (`hack/mm3_port.asm`): proxy AI, image sync, bank mapping (`select_PRG_banks`
   stand-in), MM3 collision data per stage.
3. Graphics conversion and per-stage sprite tile packing.
4. Stage by stage: place MM3's objects in the MM4 map lists; Mesen checks per enemy (spawns,
   moves as MM3 recordings, hurts Quote, dies to Quote's weapons).
5. Shutters (MM3 art + animation, real stage end), then the Doc Robots.

## Findings so far (2026-11-08)
- `tools/mm3_port.py report|emit`: the closure of the 30 main routines is ~8.2 KB (430 blocks:
  1C 2.2 KB, 1D 2.9 KB, 1F 2.6 KB, 12 0.5 KB, 1E small); emitted MM3 code references nothing
  undefined except the adapter's own routines (`MM3A_select_PRG_banks`, `submit_sound_ID(_D9)`,
  `update_CHR_banks`, `check_player_hit`, `check_spinning` = MM3's `JSR $8003`). Tables MM3
  reads by raw address (~90; the disassembly decodes some as code, e.g. `$1C:8DC4`) are emitted
  as MM3's own bytes up to the next label. Layout: `$8000` bank = 1C + fixed-bank helpers (they
  switch `$A000` for collision data and restore it), `$A000` bank = 1D + bank 12 code.
- Engine variables the closure touches: scratch `$00-$13`, collision `$20/$21/$28/$2F/$40/$41/$68`,
  stage `$22` (MM3 numbers 8-11), player `$30/$39/$3D`, camera `$F8/$F9/$FC`, RNG `$E4-$E7`,
  frame `$92/$95`, `$5A/$5D/$5E` (Spark freeze etc.), `$B0/$B3/$B9`, `$ED`, `$F5`. Plan: one MM3
  batch per frame with MM4's zero page swapped out and MM3's swapped in.
- MM4 map-id tables (bank `$38`, + map id, ids `$00-$8F`): `$817F` world flags, `$820F` object
  type, `$829F` damage flags, `$832F` initial anim, `$83BF` HP, `$844F` ?. Unused map ids
  include `$04-$12`. Type pointers: bank `$3A` `$85B3/$8683/$8753` + type (AI bank, lo, hi);
  sprite bank `$3F:$DFFA` + type. Bright Man's boss type `$8B` is unused since his fight was cut.
  One map id + one proxy type for every MM3 object: the proxy finds its MM3 kind by matching
  its spawn (screen, x, y) against the stage's MM3 object list.
- MM3 sprite tiles: Mega Man pages `$EA/$EB` (CHR 0/1) plus per-room set `$AA60[2*room]` ->
  bank 1 `$A200` (`$EC/$ED` 1 KB pages) and `$A030` (sprite palettes 2/3). Tiles the stages'
  enemies draw, per room set: at most 83 from the room pages + 18 shared -> fits MM4's 96 free
  sprite tiles per set, not per stage; animations are converted per (room set, OAM id).
