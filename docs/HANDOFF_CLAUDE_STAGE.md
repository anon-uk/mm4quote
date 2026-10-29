# Stage-design handoff to Claude

User instruction, 2026-10-29: "I'll leave stage design and tileset mapping to
claude, note that down for claude". Stage design and tileset mapping are Claude's
work. Codex has stopped those tasks.

The requested target is a **close recreation of Shovel Knight's original Plains
of Passage**, using the supplied map and tileset, replacing the Drill/Shovel
Knight stage (stage ID 2). Preserve functional checkpoints, Quote-compatible
routes, boss access and normal game progression. The user later explicitly
requested the supplied tileset and map be added to this repository:

- `assets/plains/plainsOfPassage.png` — 400x400 RGBA tileset.
- `assets/plains/shovel-knight-plains-pc-map.webp` — 6832x1280 reference map.

They were unpacked unchanged from the two user-supplied ZIPs. This explicit
request supersedes the earlier generic handoff rule about keeping source assets
uncommitted, for **these two files only**. Shovel Knight's playable-character
sheet and music NSF remain untracked local uploads.

## Preview rejection

The user said Codex's stage preview "Looks a little wrong" and reassigned the
work. **That preview/mapping is not approved.** It was a rough local palette/tile
study of an opening map crop, not an implemented stage. It approximated rare
patterns to fit 256 tiles and used automatic per-attribute palette selection;
Claude should make their own design and mapping decisions from the source assets.
The experimental tool is archived locally at `build/shovel/plains_palette_study.py`
and its results are ignored. Neither is a stage build dependency.

No stage layout or background-tile conversion was patched into the ROM. The
native stage-2 metatile, collision, block and screen data through $B516 were
verified unchanged from vanilla at this handoff.

## Boss checkpoint to preserve

Codex integrated Shovel Knight's approved poses and colours in `hack/shovel.asm`
and `hack/gen/shovel_gfx.asm`, plus `tools/shovel2chr.py`. Keep those changes when
working on the stage; see `docs/SHOVEL_KNIGHT.md` for the current implementation.
The boss is built for the existing flat arena; a changed arena must preserve or
revalidate ground-height assumptions and movement bounds.

The approved fight has readable tells, a three-pose dash sequence, the corrected
jump/fall frames, the user-selected drop-ready pose with normal-size shovel head,
and a low-HP double bounce. Shovel-tip contact is 4; body contact remains 8. The
Whimsical Star reward stays. Native name/portraits and stage music are still
pending; the user confirmed NSF track 4 is Strike the Earth.

Final boss checkpoint SHA1: `f1b8a476fad9def4fb8f9bcf80dba4b20064acbc`.
443 CPU checks and 149 Mesen checks passed before any stage modifications. Logs
are in ignored `build/shovel/integration/`. These do not prove the future stage
recreation or a full-game playthrough.
