# Mega Man native boss AI handoff

2026-11-05. The user wants Mega Man to use the actual attack patterns of all
eight MM4 Robot Masters. This supersedes the earlier request for an
MM4-inspired mix. Match native attack ordering, timing, reactions, movement,
projectile behavior and recovery. Preserve the Mega Man presentation, hallway
test start and Select bypass, one E-tank refill, and paired weapons after half
health. The scheduler that combines the eight original patterns is custom.
Document where its transitions and the two-weapon rule affect native behavior.

The playable baseline is `cc78429bd7549ff0821e673bfb62d1e91649d8a9` on
`wip/megaman-medley-running-sky`. Its ROM SHA-1 is
`56dcd6161579ca7b238f38c981741d459d4737c3`. The local bundle is
`outputs/mm4quote-mixed-boss-preview.zip`, beside the partial source snapshot.
The native-AI investigation ended before implementation. The baseline still
runs the approximations in `Mega_ProfileMotion` in `hack/megaman.asm`.
Its 30 CPU checks and Mesen presentation, refill, paired weapons, SFX and
fight completion checks describe that build. Fight automation protects Quote's
health. There is no native-pattern parity result yet.

## Verified source map

The following entries were read from the original object dispatch tables in
the locally assembled MM4 (U) ROM, SHA-1
`2ae9a049dafc8c7577584b4b9256f7ef8932b29c`. The annotated source is
`megaman4-disassembly/bank38_3F.asm`.

| Robot Master | Object type | Native dispatch entry |
| --- | --- | --- |
| Bright | $8B | $38:$B53C |
| Toad | $8D | $38:$B747 |
| Drill | $87 | $3D:$B148 |
| Pharaoh | $84 | $38:$B330 |
| Ring | $75 | $38:$AA6A |
| Dust | $79 | $38:$AD28 |
| Dive | $7E | $38:$B045 |
| Skull | $71 | $38:$A800 |

These are object dispatch entries. Identify each combat entry and natural
cycle boundary separately. In particular, Drill's entry includes entrance
and HP-bar setup. The bank table is `$3A:$85B3+type` and the pointer tables
are `$8683+type` and `$8753+type`. All eight source types select sprite
bank `$0F` through the fixed `$DFFA+type` table.

The object loop at `$3A:$802E–$804F` maps the AI bank into the
`$A000` window and dispatches through the per-object pointer in
`$0588,x/$05A0,x`. Original AI changes that pointer to advance its state.
It also reads animation and frame counters `$0558,x/$0540,x` to time
transitions and attacks. Matching movement constants alone will miss those
events. Keep original frame counts, timing and control flags when mapping
native animation frames to Mega Man poses.

The current ROM differs from vanilla in bank `$38` at CPU addresses
`A298–A29E`, `A328–A32E`, `A3B8–A3BE`, `A448–A44E`, and `B86F`.
Bank `$3D` differs at `A5B9`, `B207`, `B6F1`, and `BAEE`.
Check the relevant bytes and their dependencies against vanilla before
calling through these banks. Banks `$43` and `$5F` read as all zero in
the baseline ROM. Confirm repository allocations before reusing either.

## Implementation and verification

1. Capture reference traces for each original boss through a complete attack
   cycle. Include scripted movement and fire inputs, RNG state, HP thresholds,
   AI pointer, animation/frame, positions, projectile lifecycle and SFX.
   Record the starting positions and arena geometry so comparisons have a
   common reference.
2. Keep the original state machines where practical. A trampoline that remains
   mapped across the `$A000` bank switch could call them. A RAM trampoline was
   considered but has neither been allocated nor tested. Audit reset, SRAM
   ownership and interrupts first. The boss theme uses 21 pages starting at
   `$6100`. Save native continuation pointers and scratch state separately from
   the medley scheduler and E-tank state. Audit writes to global player, music
   and boss health registers before integrating an original routine.
3. Resolve native projectile dispatch before running live boss code. Several
   original IDs are reused by Misery or Grasstown. Preserve their existing
   behavior in other stages and account for bosses that wait on a projectile
   of a specific type. Preserve native collision flags and projectile timing.
   Use a stage-scoped mapping or isolated actor dispatch after auditing those
   dependencies. Keep Mega Man's boss identity and reward path intact.
4. Compare one complete pattern from each port against the native trace before
   validating the mixed sequence. Compare all attacks and projectiles, not only
   the boss's position. At integration, verify the heal cannot be skipped by
   lethal damage, can happen only once, and leaves paired weapons latched.
   Verify that switching patterns cannot strand actors or leave transient
   native globals active. Recheck hallway entry, presentation, sounds and the
   normal defeat and reward sequence in Mesen.

Build from the complete repository with `build.sh` and its existing
dependencies. This workspace contains a partial snapshot, so the last ROM used
xkas with `assemble.asm ../hack/main.asm` from `megaman4-disassembly`, then
`tools/plains_post.py`, `tools/megaman_post.py`, and `tools/expand.py` on
the output. The committed generators and existing verification entry points
are listed in `docs/DOCROBOT_PREVIEW.md`. Use the original source and the
locally assembled vanilla ROM for reference. Keep ROMs and preview assets
outside Git.
