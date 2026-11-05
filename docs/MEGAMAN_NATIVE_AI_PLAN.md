# Mega Man with the eight native Robot Master patterns: design (Claude, 2026-11-05)

Follows `docs/MEGAMAN_NATIVE_AI_HANDOFF.md`. Nothing here is implemented yet; the
facts below were read from the vanilla ROM / disassembly in this session.

## Facts that decide the design
- **AI bank comes from the type, not the pointer.** `Obj_UpdateAll` ($3A:$8018) loads
  the init pointer only while `$05A0,x` is positive, then each frame maps
  `$85B3+type` at `$A000` and `JMP ($0588/$05A0)`. Native boss code stores its next
  state's address there, so a native routine cannot run under type `$71` (AI bank
  `$7D`) unchanged.
- **Native timing lives in the sprite bank.** All eight Robot Masters and their
  projectiles use animation IDs `$00`-`$6F` of sprite bank `$0F` (header: frame count,
  frame duration, sprite IDs; `$BE00/$BF00` pointers). Their AI reads `$0540/$0558`
  (frame/timer) to time state changes and shots.
- Native code ranges (bank `$38` unless noted): Skull `$A800`, Ring `$AA6A`, Dust
  `$AD28`, Dive `$B045`, Pharaoh `$B330`, Bright `$B53C`, Toad `$B747`, Drill `$3D:$B148`.
- Projectile types they spawn: Skull `$72/$81`, Ring `$76`, Dust `$7A/$7B/$7D`, Dive
  `$7F/$82/$CC`, Pharaoh `$85/$86`, Bright `$8C`, Toad `$A0`, Drill `$8A`.
  Now reused elsewhere: `$76/$7D/$8C` (Misery), `$7A/$7B` (Grasstown), `$7F` (Shovel).
- Types never spawned by vanilla maps, immediates or the death table (candidates
  for remapped projectiles after a byte-scan): `$17 $39 $47 $55 $6F` (+ some low IDs
  whose weapon use must be checked first).

## Plan
1. **Bank hook.** Replace `LDA $85B3,y` at `$3A:$8043` with a JSR into free bank `$3A`
   space: type `$71` in stage 7 returns the bank held in a reserved RAM byte (set by
   the scheduler: `$38` or `$3D` during a native pattern, `$7D` otherwise).
2. **Sprite bank for Mega Man.** Bank `$51`'s anim table gets IDs `$00`-`$6F` with the
   native headers copied byte-for-byte (counts and durations) and each frame mapped
   to a Mega Man pose (per-boss pose map in the generator). Mega Man's own scheduler/
   E-tank anims move to IDs `$70+`.
3. **Projectiles.** Native projectile types keep their own AI and art (bank `$0F`).
   The six colliding types are remapped for stage 7 only (same hook idea for init
   pointer / AI bank / sprite bank / contact / hit tables), or the native boss code
   is copied into a free bank with those type immediates patched. Their tiles must be
   in sprite CHR while their pattern runs (load per pattern at the switch).
4. **Scheduler** (custom, documented): runs a pattern from its native entry to its
   natural cycle boundary (the native idle-state pointer), then switches bank/pointer
   to the next boss; restores Mega Man's arena floor/position contract between
   patterns and deletes leftover projectiles that must not outlive their pattern.
5. **Parity tests**: Mesen traces of each vanilla boss for one full cycle (pointer,
   anim/frame, positions, projectiles, SFX) against the same pattern run by Mega Man.

## Decisions needed from the user
- "Paired weapons after half health" with native AI: native patterns use one weapon.
  Options: (a) after half HP, also fire a second boss's projectile at that pattern's
  shot frames; (b) alternate two patterns more quickly; (c) drop pairing.
- Arena-specific natives: Toad's rain-pull, Dive's water (Dive's arena is underwater),
  Pharaoh's, Ring's jump heights assume their own floors. Run them in Skull's arena
  as-is (keeps code native, gameplay may differ) or adapt.
