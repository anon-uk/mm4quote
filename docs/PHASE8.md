# Phase 8: Cave Story arsenal

## Findings
- **Checkpoints:** `$1F` = checkpoint (0 start, 1 mid, 2 late). Stage init (`$3EC558`) reads screen and section from `$3EC8A7 + stage*8 + checkpoint*4`. Checkpoint 2 is the boss corridor in every stage. Poking `$1F` on the boss-intro screen starts there (`Game.goto_boss` / `Run.goto_boss`).
- **Stage ids (`$22`):** 0 Bright, 1 Toad, 2 Drill, 3 Pharaoh, 4 Ring, 5 Dust, 6 Dive, 7 Skull.
- **Bosses:** always object slot 23, 28 HP in `$BF` (mirrored in `$0450,x`). Types: Ring `$75`, Dive `$7C`, Skull `$71`, Pharaoh `$84`, Bright `$8B`, Toad `$8D`, Drill `$7E`, Dust `$79`.
- **Weapon fire routines** (`Player_FireWeapon`, lo `$3C91EB` / hi `$3C91F9` by `$A0`): 0 `$8CCC` (buster → Polar Star), 1-3 `$8DD5` (**Rush Coil / Marine / Jet**: summons Rush into object slot 4; see 'Slot remap' below), 4 `$8E3B`, 5 `$8E9D` (needs Up+B), 6 `$8F17`, 7-10 `$8F98`, 11 `$9045`, 12 `$914E`, 13 `$91C2`. So `$A0` is not simply stage+1.
- **Damage:** `Obj_UpdateAll` sets `$11 = $A0`, maps bank `$20+$11` and reads `$B700[enemy type]`. `$11` is only read there for this purpose. MM4's buster table (bank `$20`) holds only 0 (bounce) or 1.

## Damage without weaknesses (done)
- `Quote_DamageBank` (`$3A8110`): weapons 0-8 use the buster's table; Rush, Wire and Balloon keep theirs.
- `Quote_ShotDamage` (`$3A814E`): table value × `Quote_CSDamage[$A0][level]` (bank `$27`, via far call 5). Values from CSE2 `gBulTbl`; the missiles use their explosion damage (1 / 2) until they exist.
- Since the buster table is 0/1, every hit does exactly Cave Story's damage, on every boss (28 HP).
- Tests: `tools/test_weapons.py` (all 9 weapons × 3 levels × 8 bosses, CPU-level); `tools/verify_damage.py` (Mesen: Polar Star Lv1-3 and slot 1 at Lv3 on all 8 bosses).

## Multi-hit bullets (done)
- Cave Story (`NpcHit.cpp`): a bullet damages an NPC every frame it overlaps and loses 1 life per touch; it dies at 0. Ordinary NPCs have no hit invulnerability.
- Here: a shot's remaining hits live in `$0450,y` (enemy HP, unused for shots; `Obj_DeleteY` clears it). `$3A830C` (was `JSR Obj_DeleteY`) calls `Quote_ShotHitStub` (fixed bank `$FFF4`) → far call 6 → `Quote_ShotHit`: 0 = delete (every MM4 shot and the Polar Star), else count down.
- **Kept from MM4:** bosses' hit invulnerability (`Enemy_TakeDamage`, `$05B8`). A multi-hit bullet still spends a hit each frame it touches an invulnerable boss, so through a boss it does one hit's damage. Without this, multi-hit weapons would kill a 28-HP boss in one shot.
- Tests: `tools/test_weapons.py` (CPU), `tools/verify_multihit.py` (Mesen).

## Fireball, weapon 2 (done)
From CSE2 `ShootBullet_FireBall` / `ActBullet_FireBall`, 50 → 60 fps (speeds ×5/6, accelerations ×25/36, times ×6/5):

| | Cave Story | Here |
|---|---|---|
| On screen | 2 / 3 / 4 (Lv1/2/3) | same |
| Forward speed | 0x400 = 2 px/f | `$01.AB` = 1.67 px/f |
| Up / Down throw | Y ∓0x5FF, X = Quote's X speed (+0x80 the way he faces when up) | ∓`$02.80`, Quote's signed speed ±`$35` |
| Gravity / max fall | 85, 0x3FF | 30/256 px/f², 1.66 px/f |
| Bounce | floor: up at 0x400; walls: turn round at 0x400 | same (converted); checked in that order, from last frame's contacts, gravity before the move |
| Life | 100 frames, 2 hits | 121 frames, 2 hits |
| Damage | 2 / 3 / 3 | same |
| Map box | 4×2 (Lv1), 4×4 (Lv2/3) half-sizes, one centre probe each way | walls: probe sets `$1E/$1F` (±4); floor/ceiling: RAM probe sets `$3E/$3F` (±2 / ±4) |
| Can't-hurt target | bullet vanishes | vanishes (all Cave Story weapons; MM4's still bounce) |

- **Graphics:** Lv1 (15 tiles) and Lv2/3 (12 tiles) each get a weapon page in bank `$46`. MM4's menu loads graphics set `$32` (now Lv1's page) into sprite tiles `$90-$9F`; `Quote_EquipGfx` notes it, and `Quote_WeaponFrame` (every frame from the HUD) streams the level's page through MM4's NMI PPU queue (`$0780`, 32 bytes a frame) when it differs. Anims `$53` (Lv1, mirrored by facing), `$54`/`$55` (Lv2/3 left / right: Cave Story spins them the other way rather than mirroring).
- **Colours:** palette 0 (Quote's weapon palette, table `$3C9B04`): `0F 30 27`; the fire colour is set per level, `$27` orange at Lv1, `$21` light blue at Lv2/3. Quote's shirt takes the same colour, as MM4's weapon recolour does.
- **HUD / EXP:** `Quote_CSReady` marks converted weapons. They show Lv/EXP (not MM4's energy) and lose EXP when Quote is hurt, as in Cave Story.
- **Menu:** MM4's menu still shows MM4's names; the Fireball is slot 12 (down, down, right, up from the top). Phase 11 replaces the menu.
- **Not copied:** the Lv2/3 trail sparks (decoration), breaking when squeezed between two surfaces in one frame, and the exact hit box against enemies (Lv1 uses MM4 hit shape 4, Lv2/3 shape 0; Cave Story's Lv1 box is taller). The bounce plays MM4's buster sound.
- Tests: `tools/verify_fireball.py` (Mesen: menu equip, speed, bounce, lifetime, limits, tiles, palettes, HUD/EXP), `tools/verify_damage.py` (Fireball on all bosses), `tools/test_weapons.py` (vanish rule).

## Quick weapon switch: Down+A (done)
- The user's idea: MM4's slide input (Down+A on the ground) now switches to the next weapon, Polar Star → slots 1-8 → Polar Star, skipping ones Quote doesn't own. Rush, Wire and Balloon stay in the menu. Ground only, so it never clashes with jumping or the Booster.
- `$3C8147` (the old slide branch) → `Quote_SwitchTramp` → far call 8 `Quote_QuickSwitch`: sets `$A0`, the weapon palette (`$3C9B04`), plays MM4's menu sound `$30`, and continues the ground state without a jump.
- Graphics without turning the screen off: `Quote_TileFrame` (every frame, from the HUD) keeps PPU `$1900` equal to the equipped weapon's page (`Quote_PageBank/Src`, matching MM4's sets `$30-$38`; the Fireball's Lv2/3 page as variant 1), 32 bytes a frame through MM4's NMI queue. A switch takes 8 frames to finish loading.
- Leaving a weapon that still runs MM4 code clears object slots 1-4 and `$04C8`, as MM4's menu does (some MM4 weapons leave objects that block others). Cave Story weapons' bullets keep flying, as in Cave Story.
- Death resets to the Polar Star and its page (checked in Mesen).
- Found on the way: MM4's slot-5 weapon (`$8E9D`) only fires on Up+B while standing, but Up has been Quote's aim pose since Phase 4, so it can't fire. Slot 5 becomes the Blade.
- Tests: `tools/test_weapons.py` (cycle order, ownership, palette, slot clearing, page table vs MM4's sets), `tools/verify_switch.py` (Mesen: all 9 weapons, no jump, palette, tiles, firing).

## Cave Story boss bar (done)
- Cave Story (`BossLife.cpp`): box at the bottom with "Boss", the life bar, and a trail behind it showing damage just taken: it waits 30 frames after a hit, then drains.
- NES limit: 8 sprites per scanline, so the bar is the label (2 tiles) + 6 bar tiles = 48 px, 24 units of 2 px for MM4's 28 HP, at the bottom centre (`$60,$D0`). Cave Story's is ~200 px; a full-width version would need a background bar with a screen split (offered, not chosen).
- Colours: the life takes the boss's own colour (sprite palette 2, as MM4's boss bar); the trail is pale yellow (palette 1). Box black, frame white. Bosses repaint palettes 2/3, so Cave Story's exact red/orange can't be reserved.
- Trail: 36 frames (Cave Story's 30 at 50 fps), then a unit every 3 frames. Where the end of the life and the trail share a tile, the tile shows the trail, so a hit always shows at once (the bar reads up to a tile short while it does).
- Label tiles: weapon-page tiles `$9E/$9F` (`LABEL_PAIRS` in `quote2chr.py`), written into every weapon page where they're free. MM4's pages for slots 1, 3 and 5 are full, so with those weapons the bar has no label until they're converted (`Quote_HasLabel`).
- Fixed on the way: boss rooms reload sprite tiles `$80-$8F` from per-boss pages (bank `$03`), which wiped the LEVEL UP/DOWN text tiles `$80-$84` in 5 of 8 boss fights since Phase 5b. `quote2chr.py` now writes the text tiles into those pages too.
- Tests: `tools/test_exp.py` (layout, scale, trail timing, label), `tools/verify_bossbar.py` (Mesen, all 8 bosses: position, label, text tiles, trail).

## Snake, weapon 1 (done)
From CSE2 `ShootBullet_Frontia1` / `ActBullet_Frontia1/2`, 50 → 60 fps:

| | Cave Story | Here |
|---|---|---|
| On screen | 4 | 4 |
| Lv1 | straight, 0x600 = 3 px/f, 20 frames | 2.5 px/f (`$02.80`), 24 frames |
| Lv2/3 | 0x200 along its way +0x80/f, ±0x400 sideways flipping every 5 frames (each shot starts the other side), 23 / 30 frames | 0.83 px/f +0.17 px/f², ±1.67 px/f sideways flipping every 6 frames, 28 / 36 frames |
| Walls | passes through (bbits 4), breaks blocks | moves itself (no terrain probes); MM4's block check `$3A884B` after each step |
| Damage, hits | 4 / 6 / 8, one hit | same |
| Look | Lv1: 3 turning green squares + an empty frame; Lv2/3: the Fireball's Lv2/3 cells | same; green (`$2A`) at Lv1, light blue at Lv2/3 |

- Speeds are signed (the Snake moves itself), lifetime `$0480`, frame count `$04B0`, zigzag phase `$04E0`, kind `$0498` (bit 0 up/down, bit 7 zigzag).
- **Differences:** MM4 deletes objects that leave the screen, so a fast Lv3 Snake can end a few frames early near the edge. Frame id 0 ends an MM4 animation (and deletes the object), so Cave Story's empty frame is a frame of one blank tile.
- Shared with the Fireball now: `Quote_ShotSlot` (B pressed, free slot under the limit, aim), per-weapon tables `Quote_FireCode`, `Quote_LvColour`, `Quote_LvLook`, page tables.
- Found on the way: xkas assembles an undefined label as `$0000` without an error; `tools/test_weapons.py` now checks the bank `$46` jump table.
- Tests: `tools/verify_snake.py` (Mesen: Down+A equip, pages, colours, speeds, zigzag, lifetimes, limit, Up+B), `tools/verify_damage.py` (slot 1 at Lv3 = 8 on all bosses).

## Arsenal (2026-10-29)
- The user dropped the Nemesis and the Super Missile: slots 6 and 7 are never owned (`Quote_Arsenal`, applied at every stage select, so a boss can't give them either). Down+A cycles 0, 1, 2, 3, 4, 5, 8. Tests: `tools/test_save.py`, `tools/verify_switch.py`.

## Slot remap (2026-10-29)
- **Error found:** `$A0` 1-3 are Rush Coil, Rush Jet and Rush Marine, not boss weapons (a new game owns `$B1`; MM4's menu shows R.COIL there). The boss weapons are `$A0` 4-11; 12 Wire, 13 Balloon. The Snake (slot 1) and the Fireball (slot 2) had replaced Rush Coil and Rush Jet, so those builds broke MM4's Rush sections. **Later correction (2026-10-29):** earlier notes had the Jet/Marine names reversed. Native Jet is slot 2 / anim `$24`, Marine slot 3 / anim `$26`; the menu and Balrog mapping now follow those identities. See `PHASE9.md`.
- **New layout** (`hack/weapons.asm` header, `Quote_IsCS`): 0 Polar Star, 4 Snake, 5 Fireball, 6 Missile Launcher, 7 Bubbler, 10 Blade, 11 Spur. 8 and 9 stay empty (`Quote_Arsenal`): MM4 has special cases for them (`$3A8167`, `$3A82B9`, `$3C9036`, object `$3B`). Rush 1-3, Wire and Balloon are MM4's again: fire routine, hit-test count (`$3FFABF`), palettes (`$3C9B08`/`$9B0C`), graphics sets `$31`/`$32`.
- Per-slot specials handled: weapon 4's pierce path (`$3A80A0`, already off); weapon 5's Up+B anim (`$3C82B2`: `CMP #$05` → `CMP #$FF`); the enemy at `$3DA4A8` counts hits per weapon from `$3DA5B5` (weapon 4 was 0 = immune) → 1, as the buster.
- All `$A0`-indexed tables now run 0-11 (12-13 are filtered by `Quote_IsCS`). The menu's ARMS row lists only the 7 Cave Story weapons, in Cave Story's order (`menu2chr.py` `ARMS`), mapped to their slots; the ITEM row equips Rush 1-3, Wire 12 and Balloon 13 by their real MM4 cursor slots (computed from `$3C9B71`).
- Old saves: levels are stored by `$A0`, so a Snake/Fireball level saved under slots 1/2 doesn't carry over.
- Tests: `tools/test_weapons.py` (Rush restored, new slots, the `$82B2` patch), `tools/test_save.py`, `tools/verify_switch.py`, `verify_snake.py`, `verify_fireball.py` (equips through the new menu), `verify_damage.py`, `tools/verify_menu.py` (Mesen: every ARMS/ITEM entry equips; Rush 1-3 still summon Rush).

## Missile Launcher ($A0 = 6, `hack/missile.asm`, 2026-10-29)
Read from CSE2: `Shoot.cpp` ShootBullet_Missile, `Bullet.cpp` ActBullet_Missile / ActBullet_Bom and gBulTbl, `NpcHit.cpp` HitNpCharBullet (the explosion hits every Cave Story frame; a missile that touches anything explodes, without the 'ping'), `NpChar.cpp` SetDestroyNpCharUp, `NpcAct000.cpp` ActNpc004 (smoke), `MycHit.cpp` / `ArmsItem.cpp` (pickups), `Head.tsc` (`<AM+0005:0010`: 10 ammo).

| | Cave Story (50 fps) | here (60 fps) |
|---|---|---|
| Fire | B; Lv1/2/3 while at most 0/1/3 missiles and 0/1/3 explosions are out; Lv3 fires 3 | same (Lv3's second volley fits only the free shot slots: 4 at most) |
| Ammo | 10 (expansions +5); empty: sound 37 + "EMPTY!" | 10, refilled at every stage pick; empty: a click (no text: no tiles) |
| Acceleration | 0x80/512 px/f² (Lv3: 0x80, 0x40, 0x33 in turn) | $2C/256 ($16, $12) |
| Top speed | 0xA00 = 5 px/f | $042B = 4.17 px/f |
| Lv3 | drift ±0x100 away from Quote's centre line, random ±0x200 along its way, pulled back 0x20/f² | ±0.42 px/f, ±0.83 px/f, $0B/256 px/f² |
| Life | 50/70/90 frames, then gone (no explosion) | 60/84/108 |
| Hits a wall ahead / anything | explodes | same (wall probe at the map box 2/4/0 px; MM4's ±4 px probe with the missile moved for it) |
| Missile damage | 0 | 0 (`Quote_Damage`) |
| Explosion | 11/16/6 frames, 16 px half-size, 1 damage every frame it overlaps, 100 hits, never deflected | 13/19/7 frames, 14 px (`$3FFACE` shape 3), hurts on 5 of 6 frames, 100 hits, never deflected |
| Smoke | every 3rd frame, 2 puffs around a random point within ±16/32/40 px (each ±16 px more); 1-3 px/f, ×20/21 a frame, a frame every 5 frames from a random one of the first 5 | same in Cave Story frames; 2 of the 7 smoke frames (tile budget), in palette 1; free object slots 8-23 |
| Pickups | missile drops +1 / +3 (enemies worth > 6 EXP) | MM4's weapon energy capsules: small +1, large +3, whenever a Cave Story weapon is equipped (with Rush/Wire/Balloon MM4 refills them) |

- Graphics: pages `missile1` (thin missile, Lv1 and Lv3; Lv3 is the same shape but for a 1 px tail) and `missile2` (fat, Lv2) in bank `$46`, each with the 2 smoke frames; level colours green `$2A` / blue `$11` / blue `$11`. `Quote_LvLook` now holds a level bitmask (the missile's second page is Lv2 only). Frames past MM4's first frame table go into its second one (`$B900`, anim header bit 7).
- HUD: the ammo count after the level digit. Menu: `n/10` for the Missile Launcher.
- MM4 code changed: `$3A8162` (can't-hurt path) calls `Quote_PreDeflect` first; weapon 9's special case at `$3A82BF` is gone (slot 9 is never owned) and holds `Quote_AmmoStub`, called from `$3BBC15` (weapon energy pickup).
- Not copied: the shoot / exhaust / explosion-flash carets and the EMPTY! text (no tiles or object slots to spare).
- Boss i-frames: MM4 bosses can't be hurt again for a while after a hit, so an explosion does 1 damage to a boss instead of up to 10/15/5 at Lv1/2/3 (open question for the user, with the boss balance).
- Bank `$27` is now full: the next weapons' bank `$27` code must move tables into bank `$46` first.
- Tests: `tools/test_weapons.py` (CPU: fire limits, ammo, speeds, lifetimes, the Lv3 volley, up/down, walls, explosion frames and smoke counts, hit frames, pickups), `tools/verify_missile.py` (Mesen: equip, pages, colours, flight, volley, 10 shots, explosions with smoke hurting Bright Man and Dive Man, menu ammo).

## Cross-cutting fixes (2026-10-29)
- Per-weapon EXP (CSE2 `MycParam.cpp gArmsLevelTable`): `exp.asm Quote_ExpNeed` (by `$A0` x 3 + level) for level-ups, level-downs and the Lv3 cap; the HUD bar from `Quote_ExpUnits` (bank `$46`, round(EXP x 12 / need)); the menu's box and "EXP e/n" from `Menu_ExpNeed`. Tests: `tools/test_exp.py`.
- Fire cooldown (CSE2 `Shoot.cpp ShootBullet`, `soft_rensha`): a B press within 4 Cave Story frames (5 here) of the last accepted one is ignored (`Quote_Trigger`, every weapon). Tests: `tools/test_polarstar.py`.
- Still as Phase 5 decided: hits drain the weapon's EXP by MM4's contact damage, where Cave Story drains damage x 2 (in its own HP scale).

## Bubbler ($A0 = 7, `hack/bubbler.asm`, 2026-10-29)
Read from CSE2 `Shoot.cpp` ShootBullet_Bubblin1/2, `Bullet.cpp` ActBullet_Bubblin1-3 / Spine and gBulTbl, `Comu.tsc` (`<AM+0007:0100`). Numbers in `docs/WEAPONS_RESEARCH.md`; at 60 fps:
- Ammo 100, refilled at every stage pick; recharge in Cave Story frames (Lv1 +1 per 21 while B isn't pressed, Lv2/3 +1 per 2 while released). HUD shows 3 digits, the menu `nnn/100`.
- Lv1: press to fire, at most 4 out; 2.5 px/f slowing $0F/256 a frame (it drifts back, as Cave Story's); 49 frames; gone on any wall within its 2 px box.
- Lv2: held B fires every 7 Cave Story frames (8-9 here); random +/-0.42 px/f sideways; slows $06/256; 73 frames; gone on a wall ahead.
- Lv3: same fire; random start, pulled $0B/256 a frame towards Quote, bounces off walls at 1.67 px/f; B released or 121 frames: a spine the way Quote aims, 4.17-6.67 px/f, 38 frames, gone on a floor, breaks blocks.
- Damage 1/2/2, spines 3 (`Quote_Damage46`). Tiles: pages `bubbler1` (Lv1 + Lv2) and `bubbler2` (Lv3 + spines); colours green / blue / green.
- Not copied: 16 bubbles at Lv2/3 (4 shot slots; when they're full no shot and no ammo used), pop / dissipation carets, EMPTY! text.
- Tests: `tools/test_weapons.py` (CPU), `tools/verify_bubbler.py` (Mesen).

## Blade ($A0 = 10, `hack/blade.asm`, 2026-10-29)
Read from CSE2 `Shoot.cpp` ShootBullet_Sword, `Bullet.cpp` ActBullet_Sword1-3 / Edge and gBulTbl, `NpcHit.cpp` (hits on things it can't hurt: gone with the 'ping', as the others). At 60 fps:
- One blade at a time (slashes don't count); B press; thrown from behind Quote (forward: -6/+6 px and 3 up from his centre; up: from his feet, down: from his head) at 3.33 px/f after a still first frame. Passes walls, breaks blocks.
- Lv1: 15 damage, 1 hit, 36 frames. Lv2: 6 damage, 3 hits, 22 frames.
- Lv3: 1 damage while flying, a slash every 4 Cave Story frames (left, right in turn), gone after count1 > 30 (count1 also counts each slash: ~29 frames); its first hit stops it: no damage, and for 50 Cave Story frames a 1-in-3 chance each of a slash within 64 px. It flickers every other Cave Story frame.
- Slash: 12 px up and 16 px back, 1.67 px/f forward and down, 5 frames x 3 Cave Story frames; 2 damage on its 2nd frame else 1, only on Cave Story frames (`Quote_BladeDamage`; the zeroed frames stay in play through `Quote_MisDeflect`).
- Tiles (bank `$48`, one page a level, the page table now keyed per level: `Quote_PageKey`): Lv2/Lv3 facing right = the left frames mirrored (exact for Lv1 and the slashes); the King's blade 1 of its 2 frames, the same one up/down; slashes 2 of 5 frames; single-pixel tiles left out (3 per page). Colour blue `$11`.
- Weapon tile pages moved from bank `$46` to `$48` (10 pages reached the bank `$46` code at `$8800`).
- Tests: `tools/test_weapons.py` (CPU), `tools/verify_blade.py` (Mesen).

## Spur ($A0 = 11, `hack/spur.asm`, 2026-10-29)
Read from CSE2 `Shoot.cpp` ShootBullet_Spur, `Bullet.cpp` ActBullet_Spur / SpurTail and gBulTbl 37-42, `BulHit.cpp` (bbits 0x40: through walls, breaks blocks), `MycParam.cpp` AddExpMyChar (code 13: no LEVEL UP). At 60 fps:
- Holding B: +2 EXP per Cave Story frame into the Spur's level (Lv2 at 24 frames, Lv3 at 60, full at 180); letting go empties it. MM4's energy tick at Lv2, Lv3 and full in place of the charge sounds.
- Lv1: a press fires the Polar Star's Lv3 shot (4 damage). Letting go at Lv2 / Lv3 / full fires laser level 1 / 2 / 3: 6.67 px/f after a still first frame, 36 frames, through walls; each hit does its hits left (4 / 8 / 12, then 1 less) and it goes at 0. Nothing fires while a laser or its trail is out.
- Trail (user's choice "full damage, short visual"): the stretch from where the head was 26 frames ago (a tail's 22 Cave Story frames) to the head, 6 px either side, hurts what is in it: 3 invisible hit boxes (anim `$B7`, the other shot slots) are put each frame on shootable objects inside it; damage 3 / 6 / 11 (`Quote_SpurDamage`). 3 trail sprites (slots 8-23) are drawn 8 / 16 / 24 px behind the head, the last one fading.
- Heads use anims `$BB-$C0` (unused by MM4) on the Polar Star's bullet frames, as Cave Story's rects are the same; trail tiles in page `spur1` (bank `$48`). Body colour: the Polar Star's.
- Not copied: a tail hits once (here as often as MM4's invulnerability allows); Lv2's 4 px-wide box (MM4 has no 4x6 shape: 6x6 / 7x4); the shoot caret.
- Tests: `tools/test_weapons.py` (CPU), `tools/verify_spur.py` (Mesen).

## Cave Story HUD (2026-10-29, user request; `hack/spur.asm` Quote_HUD46, `hack/hud.asm`)
From CSE2 `MycParam.cpp` PutArmsEnergy / PutMyLife, bars 24 px (Cave Story 40), at most 6 sprites a row (user):
- y 16/24: the weapon's 16x16 icon (ArmsImage.pbm) at x 16, ammo `n` over `/max` (Missile 10, Bubbler 100) or `--` over `/--`, at Cave Story's x + 32-63.
- y 32: `Lv` + digit + EXP bar at x 40. Full at Lv3 the bar flashes (Cave Story's MAX art left out); collecting EXP it flashes as before.
- y 40: heart, life number, life bar. The damage trail (lifeBr): held 30 Cave Story frames, then 1 HP a Cave Story frame; the number shows the trail value, as Cave Story's.
- Weapon change: icon, ammo and Lv slide in from 16 px right (gArmsEnergyX, 2 px a Cave Story frame).
- MM4's weapons (Rush, Wire, Balloon): no icon; energy number and bar in the ammo / EXP places.
- Tiles (user's choice "stream icons, 1-frame crystal"): each weapon page now holds 10 tiles of its own, the icon ($9A-$9D) and the BOSS label. To fit: the EXP crystal spins in 1 frame (was 3); the slash, dash and heart took those slots and the old gun icon's; the Lv1/3 missile's right/down frames are its left/up mirrored (Cave Story's differ by 1 px); the Blade drops tiles under 4 px (Lv2), 6 px (King's blade), 12 px (slashes); the Spur trail's fade frame is gone. Blank frames use MM4's empty tile `$6F`. The Polar Star has its own page (`polar1`, only the icon); MM4's set `$30` is shared, so the page is re-streamed after the menu, while the HUD is hidden, and every 256 frames.
- Not copied: the full weapon list sliding along the top (7 icons on one row is past the NES's 8 sprites); the life bar's red and the trail's yellow (no free palette: the bar keeps palette 1, the trail is drawn in the weapon's colour to the nearest 8 px); blinking while invulnerable.
- Tests: `tools/test_exp.py` (CPU: layout, ammo, slide, MAX flash, trail timing, rows), `tools/verify_menu.py` (Mesen: each weapon's page and icon after the menu).
