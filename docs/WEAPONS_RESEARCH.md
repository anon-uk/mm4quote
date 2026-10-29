# Remaining weapons and cross-cutting fixes: notes from CSE2 (read, not guessed)

Source files: `CSE2/src/Shoot.cpp`, `Bullet.cpp` (gBulTbl and ActBullet_*), `BulHit.cpp`,
`MycParam.cpp`, data `Comu.tsc` / `Head.tsc`. Speeds are Cave Story units (1/512 px per
50 fps frame); at 60 fps: speed x 5/6, acceleration x 25/36, time x 6/5.

## Cross-cutting fixes (affect the weapons already built)
- **EXP per level differs by weapon** (`MycParam.cpp gArmsLevelTable`, by arms code):
  Polar Star 10/20/10, Snake 30/40/16, Fireball 10/20/20, Missile 10/20/10, Bubbler
  10/20/5, Blade 30/60/0, Spur 40/60/200. The hack uses the Polar Star's for every weapon
  (`exp.asm Quote_ExpNeed`, the HUD scale, `menu.asm Menu_ExpNeed`).
- **Fire cooldown** (`Shoot.cpp ShootBullet`, `soft_rensha`): a new B press is ignored
  within 4 frames of the last accepted one (about 5 frames here). Not in the hack yet.
- Map collision (`BulHit.cpp HitBulletMap`): bullets only get contact flags; each
  ActBullet decides what a wall does. bbits 4 = no map collision; bbits 0x20/0x40 = breaks
  breakable blocks (0x20 alone: and dies there).

## Bubbler ($A0 = 7), arms code 7; ammo 100 (`Comu.tsc <AM+0007:0100`), recharging
- Lv1 (bullet 19: 1 dmg, 1 hit, box 2): one per B press while at most 4 are out; 1 ammo
  each; when B isn't pressed this frame, +1 ammo every 21 frames. Starts 0x600 (3 px/f),
  slows 0x2A/frame along its way, gone after 41 frames or on any wall contact. Spawn:
  forward (+/-6, +3), up (+/-1, -2), down (+/-1, +2).
- Lv2 (20: 2 dmg, box 2) / Lv3 (21: 2 dmg, box 4): auto-fire while B is held, one every
  7 frames (rensha), at most 16 out; +1 ammo every 2 frames while B is released. Spawn
  forward (+/-6, +3), up (+/-3, -8), down (+/-3, +8).
  - Lv2 (ActBullet_Bubblin2): 0x600 along, Random(-0x100,0x100) across, slows 0x10/frame,
    61 frames, gone on a wall ahead.
  - Lv3 (ActBullet_Bubblin3): random start (0x200-0x400 out, +/-0x400 across; down
    0x80-0x100), pulled 0x20/frame towards Quote on both axes, bounces off walls at
    0x400; when B is released or after 100 frames it becomes a spine (22: 3 dmg, box 2)
    in Quote's aim direction: Random(10,16)/2 px/f, 32 frames, gone on a floor.
- Sound 48 on firing. Tiles: 8x8 bubbles, 4 frames per level + spine 2x2 frames.
- NES limit: 4 weapon slots against Cave Story's 16 bubbles (Lv2/3).

## Blade ($A0 = 10), arms code 9; no ammo
- One blade at a time; B press; sound 34. Spawn up (+/-1, +4), down (+/-1, -6),
  forward: from behind Quote (+6 facing left / -6 facing right, -3), flying forward.
- Lv1 (25: 15 dmg, 1 hit, 30 frames, box 8): 0x800 (4 px/f), spin frames every 2 frames
  (16x16, 4 frames), sound every 5 frames; passes walls (breaks breakable blocks).
- Lv2 (26: 6 dmg, 3 hits, 18 frames, box 10): same flight, 24x24 frames, sound 106 every 7.
- Lv3 (27: 1 dmg, 100 hits, 30 frames): flies 0x800 dropping a slash (23, ActBullet_Edge)
  every 4 frames; on its first hit it stops (no more damage) and for 50 frames throws
  slashes at random spots within +/-64 px (1 in 3 frames). Edge: 24x24, moves 2 px
  forward-down a frame, 5 frames x 3, 2 dmg on its 2nd frame else 1, 100 hits.
- Tiles: the main problem (Lv2/Lv3/slash are 24x24 = 9 tiles a frame).

## Spur ($A0 = 11), arms code 13; ammo none
- Holding B charges: +2 EXP a frame (the weapon's own level bar), the level is the
  charge; releasing B fires at the charged level and the EXP resets. Lv1 (no charge):
  a press fires the Polar Star Lv3 bullet (6). Lv2/3 release: Spur laser 37/38
  (39 when Lv3 is full), at most one laser at a time.
- Laser (ActBullet_Spur): 0x1000 (8 px/f) for 30 frames, damage = its remaining life
  (4/8/12 hits), and a tail bullet (40-42, ActBullet_SpurTail) left every frame that
  stays 20 frames and fades 3: a beam on screen. Tail damage 3/6, life 100.
- NES limit: the beam is dozens of bullets in Cave Story; needs a different drawing
  (a few long sprites or background tiles) -- a design decision.
