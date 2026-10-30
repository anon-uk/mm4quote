#!/usr/bin/env python3
"""Source-aware Plains art audit; see docs/PLAINS_ART_CHECK.md.

Writes reports only. It does not edit the stage, its generators, or the ROM.
"""
import argparse
import copy
import hashlib
import html
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def metrics(expected, actual, mask=None):
    if expected.shape != actual.shape or expected.ndim != 3 or expected.shape[2] != 3:
        raise ValueError("comparison requires equally sized RGB images")
    if mask is None:
        mask = np.ones(expected.shape[:2], bool)
    if mask.shape != expected.shape[:2] or not mask.any():
        raise ValueError("comparison mask must select at least one pixel")
    changed = np.any(expected != actual, axis=2) & mask
    ys, xs = np.nonzero(changed)
    return {
        "pixels_checked": int(mask.sum()), "pixels_changed": int(changed.sum()),
        "tiles_changed": len(set(zip((ys // 8).tolist(), (xs // 8).tolist()))),
        "bounds": [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        if len(xs) else None,
    }


def difference(expected, actual, mask=None):
    out = (actual.astype(np.uint16) // 4).astype(np.uint8)
    changed = np.any(expected != actual, axis=2)
    if mask is not None:
        changed &= mask
    out[changed] = (255, 0, 128)
    return out


def quantize(rgb, palette):
    """Independent nearest-colour conversion into an explicit four-colour palette."""
    colours = np.asarray(palette, np.int32)
    if colours.shape != (4, 3) or np.any(colours < 0) or np.any(colours > 255):
        raise ValueError("reference palette must contain four RGB colours")
    distance = ((rgb.astype(np.int32)[:, :, None] - colours) ** 2).sum(3)
    return colours[distance.argmin(2)].astype(np.uint8)


def decode_screen(rom, screen, room, tset, banks):
    """Decode iNES -> stage list -> blocks -> metatiles -> CHR and ROM palette.

    No encoder/generator table or render helper is used here. Returns 256x256 RGB,
    plus the 16x16 collision nibble grid, including the normally hidden last row.
    """
    if rom[:4] != b"NES\x1a" or len(rom) < 16:
        raise ValueError("expected an iNES ROM")
    if rom[6] & 4:
        raise ValueError("trainer ROMs are unsupported")
    if rom[7] & 12 == 8:
        raise ValueError("NES 2.0 ROMs are unsupported")
    size = rom[4] * 16384
    if not size or len(rom) < 16 + size:
        raise ValueError("truncated or unsupported PRG size")
    prg = memoryview(rom)[16:16 + size]

    def bank(n):
        if n < 0 or (n + 1) * 8192 > len(prg):
            raise ValueError(f"ROM lacks bank ${n:02X}")
        return prg[n * 8192:(n + 1) * 8192]

    if not 0 <= screen < 48 or not 0 <= room < 16:
        raise ValueError("screen/room index out of range")
    data = bank(banks[tset])
    layout = data[0x1500 + screen]
    if layout >= 32:
        raise ValueError(f"screen {screen}: invalid layout {layout}")
    pal_id = data[0x1550 + room]
    # Palettes end at BFFF; do not let corrupt data index another bank.
    if 0x1590 + pal_id * 20 + 16 > 8192:
        raise ValueError(f"room {room}: invalid palette set {pal_id}")
    pal = np.array(data[0x1590 + pal_id * 20:0x1590 + pal_id * 20 + 16])
    if np.any(pal > 63):
        raise ValueError(f"room {room}: non-NES palette value")
    # Standard background rule: the three extra colour-0 entries mirror $3F00.
    pal[::4] = pal[0]
    patterns = bank(banks["chr"])
    chr_base = 0 if tset == "out" else 4096
    out = np.zeros((256, 256, 3), np.uint8)
    collision = np.zeros((16, 16), np.uint8)
    # Read the project's display palette only, independently of its stage encoder.
    import plains2chr as P
    nes = np.array(P.NES, np.uint8)
    for br in range(8):
        for bc in range(8):
            block = data[0x900 + layout * 64 + br * 8 + bc]
            for k in range(4):
                mt = data[0x500 + block * 4 + k]
                r, c = br * 2 + k // 2, bc * 2 + k % 2
                attr = data[0x400 + mt]
                collision[r, c] = attr & 0xF0
                colours = nes[pal[(attr & 3) * 4:(attr & 3) * 4 + 4]]
                for q in range(4):
                    tid = data[q * 256 + mt]
                    start = chr_base + tid * 16
                    tile = patterns[start:start + 16]
                    y, x = r * 16 + q // 2 * 8, c * 16 + q % 2 * 8
                    for ty in range(8):
                        indices = [((tile[ty] >> (7 - tx)) & 1) |
                                   (((tile[ty + 8] >> (7 - tx)) & 1) << 1)
                                   for tx in range(8)]
                        out[y + ty, x:x + 8] = colours[indices]
    return out, collision


def expected_collision(cells):
    codes = {".": 0, "#": 0x10, "^": 0x30, "H": 0x20, "T": 0x40,
             "D": 0x50, "E": 0x10, "F": 0x10}
    out = np.zeros((16, 16), np.uint8)
    for r in range(16):
        for c in range(16):
            ch = cells[r, c]
            out[r, c] = 0x40 if ch == "H" and r > 0 and cells[r - 1, c] != "H" else codes[ch]
    return out


def reduction_stages(builder, screens):
    """Observe the actual reduction pipeline without copying its budget constants."""
    raw = copy.deepcopy(screens)
    blocks = copy.deepcopy(screens)
    original = builder.reduce_blocks

    def observe_blocks(current, tset, *args, **kwargs):
        result = original(current, tset, *args, **kwargs)
        for i, screen in enumerate(current):
            if screen["set"] == tset:
                blocks[i] = copy.deepcopy(screen)
        return result

    try:
        builder.reduce_blocks = observe_blocks
        builder.reduce_all(screens)
    finally:
        builder.reduce_blocks = original
    return {"raw": raw, "blocks": blocks, "packed": screens}


def reference(spec, palette_rgb):
    path = Path(spec["source"])
    path = path if path.is_absolute() else ROOT / path
    source = np.array(Image.open(path).convert("RGBA"))
    x0, y0, x1, y1 = spec["crop"]
    if not 0 <= x0 < x1 <= source.shape[1] or not 0 <= y0 < y1 <= source.shape[0]:
        raise ValueError(f"{spec['name']}: source crop outside image")
    crop = source[y0:y1, x0:x1]
    mask = crop[:, :, 3] != 0
    if "mask_colours" in spec:
        mask &= np.any(np.all(crop[:, :, None, :3] == np.array(spec["mask_colours"]), axis=3), axis=2)
    for rect in spec.get("exclude", []):
        a, b, c, d = rect
        if not 0 <= a < c <= crop.shape[1] or not 0 <= b < d <= crop.shape[0]:
            raise ValueError(f"{spec['name']}: exclusion outside crop")
        mask[b:d, a:c] = False
    if not mask.any():
        raise ValueError(f"{spec['name']}: empty reference mask")
    palette = spec.get("rgb_palette", palette_rgb[spec.get("palette", 0)])
    return crop[:, :, :3], quantize(crop[:, :, :3], palette), mask, digest(path)


def best_shift(ref, target, mask, x, y, radius):
    """Find a better integer translation, reporting offset from intended position.

    Search is diagnostic only; it never shifts expected placement or relaxes a check.
    Ties prefer no/smaller movement. Every candidate must contain the full crop.
    """
    h, w = ref.shape[:2]
    candidates = sorted(((dx, dy) for dy in range(-radius, radius + 1)
                         for dx in range(-radius, radius + 1)),
                        key=lambda p: (abs(p[0]) + abs(p[1]), p))
    best = None
    for dx, dy in candidates:
        xx, yy = x + dx, y + dy
        if xx < 0 or yy < 0 or xx + w > target.shape[1] or yy + h > target.shape[0]:
            continue
        count = int((np.any(ref != target[yy:yy + h, xx:xx + w], axis=2) & mask).sum())
        if best is None or count < best["pixels_changed"]:
            best = {"dx": dx, "dy": dy, "pixels_changed": count}
    return best


def panel(path, entries, scale=1):
    """Rows of labelled, nearest-neighbour images; optional mask already applied."""
    width = max(256, max(a.shape[1] for _, a in entries))
    height = sum(a.shape[0] + 22 for _, a in entries)
    canvas = Image.new("RGB", (width, height), (24, 24, 24))
    draw, y = ImageDraw.Draw(canvas), 0
    for label, arr in entries:
        draw.text((4, y + 3), label, fill="white")
        canvas.paste(Image.fromarray(arr), (0, y + 22))
        y += arr.shape[0] + 22
    canvas.resize((width * scale, height * scale), Image.Resampling.NEAREST).save(path)


def validate_manifest(data, count):
    if not isinstance(data, dict) or not isinstance(data.get("features", []), list):
        raise ValueError("manifest must be an object with a features list")
    if data.get("version") != 1:
        raise ValueError("unsupported alignment manifest version (expected 1)")
    names = set()
    for spec in data.get("features", []):
        name = spec["name"]
        if not isinstance(name, str) or not name or name in names:
            raise ValueError("feature names must be nonempty and unique")
        names.add(name)
        if type(spec["screen"]) is not int or not 0 <= spec["screen"] < count:
            raise ValueError(f"{name}: screen outside route")
        for key, length in (("crop", 4), ("at", 2)):
            if len(spec[key]) != length or any(type(v) is not int for v in spec[key]):
                raise ValueError(f"{name}: {key} must contain {length} integers")
        x, y = spec["at"]
        a, b, c, d = spec["crop"]
        if c <= a or d <= b or x < 0 or y < 0 or x + c - a > 256 or y + d - b > 240:
            raise ValueError(f"{name}: invalid crop/target rectangle")
        if type(spec.get("approved", False)) is not bool:
            raise ValueError(f"{name}: approved must be a boolean")
        if type(spec.get("max_changed_pixels", 0)) is not int or spec.get("max_changed_pixels", 0) < 0:
            raise ValueError(f"{name}: invalid pixel tolerance")
        if type(spec.get("palette", 0)) is not int or not 0 <= spec.get("palette", 0) < 4:
            raise ValueError(f"{name}: palette index must be 0..3")


def audit(args):
    import plains_build as B
    import plains2chr as P
    tracked_inputs = [args.rom, args.manifest, Path(P.MAP), Path(P.KIT)] + [ROOT / "tools" / n for n in
                      ("plains_build.py", "plains_scenery.py", "plains2chr.py")]
    input_hashes = {str(p): digest(p) for p in tracked_inputs}
    manifest = json.loads(args.manifest.read_text())
    validate_manifest(manifest, sum(len(wins) for _, _, wins in B.ROUTE))
    # The builder's pickle key omits source asset hashes. Bypass it for this audit,
    # without deleting/replacing its cache or modifying generator files.
    def fresh_analysis():
        image, kit = P.load_map(), P.load_kit()
        tile, cls = P.classify(image, kit)
        collision = P.collision(cls)
        return image, tile, cls, collision, P.outdoor_mask(image, cls, collision)
    original = B.analyse
    try:
        B.analyse = fresh_analysis
        print("Analysing source assets (ignoring stage classification cache)...", flush=True)
        screens = B.build()
    finally:
        B.analyse = original
    validate_manifest(manifest, len(screens))
    selected = list(range(len(screens))) if args.screens is None else sorted(set(args.screens))
    if not selected or any(s < 0 or s >= len(screens) for s in selected):
        raise ValueError("selected screen outside route")
    print("Comparing block and tile reductions...", flush=True)
    stages = reduction_stages(B, screens)
    rgb = {label: [np.array(B.render(s)) for s in ss] for label, ss in stages.items()}
    rooms = [r for r, (_, _, wins) in enumerate(B.ROUTE) for _ in wins]
    rom = args.rom.read_bytes()
    banks = {"out": B.OUT_BANK, "cave": B.CAVE_BANK, "chr": B.CHR_BANK}
    decoded = [decode_screen(rom, i, rooms[i], s["set"], banks) for i, s in enumerate(screens)]
    rgb["rom"] = [im[:240] for im, _ in decoded]
    args.out.mkdir(parents=True, exist_ok=True)
    report = {
        "version": 1, "created_utc": datetime.now(timezone.utc).isoformat(),
        "rom_sha256": hashlib.sha256(rom).hexdigest(), "manifest_sha256": input_hashes[str(args.manifest)],
        "scope": selected, "route_screens": len(screens), "features": [], "screens": [], "seams": [],
        "source_sha256": {str(p): digest(p) for p in (Path(P.MAP), Path(P.KIT))},
        "generator_sha256": {str(p.relative_to(ROOT)): digest(p) for p in
                             (ROOT / "tools" / n for n in ("plains_build.py", "plains_scenery.py", "plains2chr.py"))},
        "budgets": {k: B.budgets(v) for k, v in stages.items()},
        "notes": ["Source expectations are separate from generator output; unapproved references require review.",
                  "ROM decoding is static; it does not verify live CHR uploads, scrolling, or route playability.",
                  "Pink marks differing pixels. Seam changes are measured against the pre-compression join."],
    }
    rows = []
    hard_failure = False
    review_needed = False
    for i in selected:
        entry = {"screen": i, "room": rooms[i], "set": screens[i]["set"], "window": screens[i]["win"]}
        for key, a, b in (("block_loss", "raw", "blocks"), ("tile_loss", "blocks", "packed"),
                          ("rom_difference", "packed", "rom")):
            entry[key] = metrics(rgb[a][i], rgb[b][i])
        entry["collision_cells_changed"] = int(np.count_nonzero(
            expected_collision(screens[i]["coll"]) != decoded[i][1]))
        bad = entry["rom_difference"]["pixels_changed"] or entry["collision_cells_changed"]
        hard_failure |= bool(bad)
        review_needed |= bool(entry["block_loss"]["pixels_changed"] or entry["tile_loss"]["pixels_changed"])
        entry["status"] = "fail" if bad else "review" if (entry["block_loss"]["pixels_changed"] or entry["tile_loss"]["pixels_changed"]) else "pass"
        entry["image"] = f"screen-{i:02}.png"
        panel(args.out / entry["image"], [(k, rgb[k][i]) for k in rgb] +
              [("Packed vs ROM: differences", difference(rgb["packed"][i], rgb["rom"][i]))])
        report["screens"].append(entry)
        rows.append((f"Screen {i} ({entry['set']})", entry))
    for n, spec in enumerate(manifest.get("features", [])):
        i = spec["screen"]
        if i not in selected:
            continue
        colours = [[P.NES[P.BACK]] + [P.NES[c] for c in p] for p in B.PALS[screens[i]["set"]]]
        source, ref, mask, sha = reference(spec, colours)
        x, y = spec["at"]
        h, w = ref.shape[:2]
        entry = dict(spec, source_sha256=sha, comparisons={})
        entries = [("Source crop", source), ("Palette reference (excluded pixels dark)", np.where(mask[:, :, None], ref, 24).astype(np.uint8))]
        for label, ims in rgb.items():
            actual = ims[i][y:y + h, x:x + w]
            entry["comparisons"][label] = metrics(ref, actual, mask)
            entries += [(label, actual), (f"{label}: source differences", difference(ref, actual, mask))]
        entry["best_translation"] = best_shift(ref, rgb["rom"][i], mask, x, y, args.search)
        mismatch = entry["comparisons"]["rom"]["pixels_changed"] > spec.get("max_changed_pixels", 0)
        entry["status"] = "fail" if mismatch and spec.get("approved", False) else "review" if mismatch else "pass"
        hard_failure |= entry["status"] == "fail"
        review_needed |= entry["status"] == "review"
        entry["image"] = f"feature-{n:02}.png"
        panel(args.out / entry["image"], entries, scale=2)
        report["features"].append(entry)
        rows.append((spec["name"], entry))
    report["skipped_features"] = [s["name"] for s in manifest.get("features", []) if s["screen"] not in selected]
    # Only adjacent screens within the same horizontal room are meaningful joins.
    horizontal = {r for r, (flags, _, _) in enumerate(B.ROUTE) if flags & 0x20}
    for i in selected:
        j = i + 1
        if j not in selected or rooms[i] != rooms[j] or rooms[i] not in horizontal:
            continue
        joins = {k: np.concatenate((v[i][:, -32:], v[j][:, :32]), axis=1) for k, v in rgb.items()}
        entry = {"screens": [i, j], "image": f"seam-{i:02}-{j:02}.png",
                 "compression_difference": metrics(joins["raw"], joins["packed"]),
                 "rom_difference": metrics(joins["packed"], joins["rom"])}
        panel(args.out / entry["image"], list(joins.items()) +
              [("Compression differences", difference(joins["raw"], joins["packed"]))], scale=2)
        report["seams"].append(entry)
        rows.append((f"Seam {i} to {j}", entry))
    report["status"] = "fail" if hard_failure else "review" if review_needed else "pass"
    report["summary"] = {
        "rom_pixels_changed": sum(s["rom_difference"]["pixels_changed"] for s in report["screens"]),
        "collision_cells_changed": sum(s["collision_cells_changed"] for s in report["screens"]),
        "block_pixels_changed": sum(s["block_loss"]["pixels_changed"] for s in report["screens"]),
        "tile_pixels_changed": sum(s["tile_loss"]["pixels_changed"] for s in report["screens"]),
        "references_needing_review": sum(f["status"] == "review" for f in report["features"]),
        "references_failed": sum(f["status"] == "fail" for f in report["features"]),
    }
    if any(digest(Path(p)) != sha for p, sha in input_hashes.items()):
        raise ValueError("an input changed during analysis; rerun against a stable checkout/ROM")
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    items = []
    rows.sort(key=lambda item: 0 if "comparisons" in item[1] else 1 if "screen" in item[1] else 2)
    for title, entry in rows:
        description = {k: v for k, v in entry.items() if k != "image"}
        items.append(f"<details><summary>{html.escape(title)} — {html.escape(entry.get('status', 'diagnostic'))}</summary>"
                     f"<pre>{html.escape(json.dumps(description, indent=2))}</pre>"
                     f"<a href='{entry['image']}'><img loading='lazy' src='{entry['image']}' alt='{html.escape(title, quote=True)}'></a></details>")
    (args.out / "index.html").write_text(
        "<!doctype html><meta charset='utf-8'><title>Plains art audit</title>"
        "<style>body{background:#171a20;color:#eee;font:16px system-ui;max-width:1100px;margin:2em auto;padding:1em}"
        "details{border:1px solid #555;padding:1em;margin:1em 0}summary{cursor:pointer}"
        "img{image-rendering:pixelated;max-width:100%;height:auto}pre{white-space:pre-wrap}a{color:#8df}</style>"
        f"<h1>Plains art audit: {report['status'].upper()}</h1>"
        "<p>Compare source, raw composition, block reduction, tile reduction, and decoded ROM. "
        "Pink marks differences. Reference mismatches need art review; this report does not certify playability.</p>"
        f"<p>ROM SHA256: {report['rom_sha256']}<br>Screens: {html.escape(str(selected))}</p>"
        f"<pre>{html.escape(json.dumps(report['summary'], indent=2))}</pre>"
        "<p><a href='report.json'>Machine-readable report</a></p>" + "".join(items))
    print(f"{report['status'].upper()}: {len(selected)} screens, {len(report['features'])} references, "
          f"{len(report['seams'])} seams; {args.out / 'index.html'}", flush=True)
    return 1 if hard_failure or (args.strict and review_needed) else 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROOT / "build/mm4quote.nes")
    parser.add_argument("--manifest", type=Path, default=ROOT / "assets/plains/alignment.json")
    parser.add_argument("--out", type=Path, default=ROOT / "build/plains-art-check")
    parser.add_argument("--screens", nargs="+", type=int, help="limit report to these route screen numbers")
    parser.add_argument("--search", type=int, default=16, help="translation search radius, 0..32 pixels")
    parser.add_argument("--strict", action="store_true", help="also fail on unapproved reference or compression differences")
    args = parser.parse_args()
    if not 0 <= args.search <= 32:
        parser.error("--search must be 0..32")
    # Generator asset paths are relative to the repository root.
    import os
    for name in ("rom", "manifest", "out"):
        setattr(args, name, getattr(args, name).resolve())
    os.chdir(ROOT)
    try:
        return audit(args)
    except (ValueError, KeyError, IndexError, OSError, TypeError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
