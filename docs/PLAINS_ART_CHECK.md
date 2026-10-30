# Plains artwork alignment checker

Run from the repository after `./build.sh`:

```sh
python3 -I tools/check_plains_art.py
```

Open `build/plains-art-check/index.html`. It links labelled PNG comparisons and a
machine-readable `report.json`. The checker needs Pillow and NumPy (the same
dependencies as the stage generator). It writes only its report directory; the
stage, source images and ROM are never rewritten. Claude's stage ownership is
unchanged.

For an opening-only report or strict diagnostic check:

```sh
python3 -I tools/check_plains_art.py --screens 0 1 2 --out build/plains-opening
python3 -I tools/check_plains_art.py --strict
python3 -I tools/test_plains_art.py
```

Analysis and compression still cover the whole route when selecting screens:
the generator's shared tile budget depends on all rooms. The checker deliberately
bypasses the generator's classification pickle, whose cache key omits source asset
hashes. Allow time for fresh source classification. No network or emulator is needed.

## What the report checks

- **Source placement:** independent source-image crops, intended screen/pixel
  coordinates, selected NES palette, and optional masks/exclusions. Each feature
  shows the original crop, palette reference, raw composition, block reduction,
  tile reduction, ROM rendering, and difference images. Pink pixels differ.
  Translation search reports whether an offset up to 16 pixels (configurable
  with `--search 0..32`) improves the match. It never moves the reference or
  changes the pass criteria. Partial missing shapes still appear as differences.
- **Compression damage:** count changed pixels and 8x8 cells separately for the
  32x32 block merge and 8x8 pattern merge on every selected screen. This includes
  changes to palettes, not just colour indices.
- **ROM integrity:** independently decode the iNES PRG banks, screen list,
  32x32 blocks, metatiles, CHR bitplanes and palette tables. Compare the resulting
  pixels with the generator's post-compression image. Compare all 256 collision
  nibbles too, including the hidden bottom row and ladder-top conversion. This
  catches stale builds, changed tile placement, palettes and collision entries.
- **Screen seams:** display both sides of each horizontal, same-room join at
  each pipeline step. Count changes from the original uncompressed join rather
  than declaring every abrupt edge a defect. Room transitions are excluded.
- **Reproducibility:** record ROM, manifest, source asset and generator SHA256
  hashes, selected screen numbers, route windows and tile budgets in JSON.
  Inputs changing during analysis cause an error instead of a completed report.

This is a static art audit. Mesen remains required to verify CHR uploads, palette
changes in play, scrolling, collision behaviour and the route. A passing report
does not establish those behaviours or decide whether artwork looks good.

## Reference manifest

`assets/plains/alignment.json` contains initial opening cloud/tower references at
their supplied-map positions. They are **unapproved diagnostic references**:
the source is a visible composite, with sky and occlusions, and is not a clean
parallax layer. No new artwork approval is implied. The report exposes these
differences for the stage designer; intentional changes can be documented explicitly.

Each feature has:

```json
{
  "name": "Example tower region",
  "source": "assets/plains/shovel-knight-plains-pc-map.webp",
  "crop": [348, 656, 404, 720],
  "screen": 1,
  "at": [76, 16],
  "palette": 1,
  "approved": false,
  "max_changed_pixels": 0,
  "exclude": [[0, 48, 8, 64]],
  "note": "Example exclusion for an intentional foreground overlap"
}
```

All rectangles are `[left, top, right, bottom]` with exclusive right/bottom bounds.
`at` is the top-left placement in the selected 256x240 screen. Source paths are
repository-relative (absolute paths also work). Source alpha masks transparent
pixels. Optional `mask_colours` lists exact source RGB triples to include;
`exclude` rectangles use coordinates local to the crop. Without those fields all
opaque source pixels are checked. Empty masks and out-of-bounds rectangles fail.
There is no automatic rescaling or rearrangement.

`palette` selects one of the stage's four BG palettes, including the common
background colour. Conversion uses independent nearest-RGB-colour matching.
Optional `rgb_palette` supplies four explicit RGB triples instead, to freeze a
reviewed conversion even if the stage palette later changes. A source crop crossing
different NES attribute palettes should be split into separate references. Use
`approved: true` only for an accepted placement/conversion, with any deliberate
tolerance in `max_changed_pixels`. Changing a tolerance is a design decision,
not a remedy for an unexpected mismatch.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | No ROM/collision or approved-reference failures. Unapproved art/compression differences may still have report status `review`. |
| 1 | ROM/collision or approved-reference failure; with `--strict`, any reference/compression review issue also fails. |
| 2 | Bad inputs, unsupported ROM or an analysis error; inspect stderr. |

The default report is expected to say `REVIEW` on the current work-in-progress
stage. `--strict` is useful for making all differences visible to automation;
its failure is not by itself a game regression. Scope is explicit: using
`--screens` records skipped source features and does not claim whole-stage coverage.
