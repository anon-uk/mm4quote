"""Adversarial fixtures for the art checker; no emulator or game build required."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_plains_art as C
import plains2chr as P


def fixture():
    rom = bytearray(16 + 42 * 16384)
    rom[:5] = b"NES\x1a\x2a"
    rom[6] = 0x40
    data = 16 + 0x22 * 8192
    for q in range(4):
        rom[data + q * 256] = 1
    rom[data + 0x400] = 0x11  # solid, palette 1
    rom[data + 0x1590:data + 0x15A0] = bytes([15, 0x30, 0x31, 0x1C, 15, 0x16, 0x27, 0x30,
                                                          15, 0x17, 0x27, 0x37, 15, 0x1A, 0x2A, 0x30])
    rom[16 + 0x51 * 8192:16 + 0x52 * 8192] = rom[data:data + 8192]
    chr_ = 16 + 0x52 * 8192
    rom[chr_ + 16:chr_ + 24] = bytes([0x80] * 8)
    rom[chr_ + 4096 + 24:chr_ + 4096 + 32] = bytes([255] * 8)
    return rom


class ArtCheckTests(unittest.TestCase):
    banks = {"out": 0x22, "cave": 0x51, "chr": 0x52}

    def test_independent_decode_has_correct_bit_order_palette_and_collision(self):
        image, collision = C.decode_screen(fixture(), 0, 0, "out", self.banks)
        self.assertEqual(image.shape, (256, 256, 3))
        self.assertTrue(np.all(image[:, ::8] == P.NES[0x16]))
        self.assertEqual(image[0, 1].tolist(), list(P.NES[15]))
        self.assertTrue(np.all(collision == 0x10))

    def test_cave_uses_other_chr_half(self):
        image, _ = C.decode_screen(fixture(), 0, 0, "cave", self.banks)
        self.assertTrue(np.all(image == P.NES[0x27]))

    def test_shifted_tile_is_detected(self):
        before, _ = C.decode_screen(fixture(), 0, 0, "out", self.banks)
        rom = fixture()
        # Shift only pattern 1's low plane one pixel right.
        pos = 16 + 0x52 * 8192 + 16
        rom[pos:pos + 8] = bytes([0x40] * 8)
        after, _ = C.decode_screen(rom, 0, 0, "out", self.banks)
        result = C.metrics(before, after)
        self.assertEqual(result["pixels_changed"], 2 * 32 * 256)
        self.assertEqual(result["tiles_changed"], 1024)

    def test_palette_corruption_is_detected(self):
        rom = fixture()
        before, _ = C.decode_screen(rom, 0, 0, "out", self.banks)
        rom[16 + 0x22 * 8192 + 0x1595] = 0x30
        after, _ = C.decode_screen(rom, 0, 0, "out", self.banks)
        self.assertEqual(C.metrics(before, after)["pixels_changed"], 32 * 256)

    def test_collision_corruption_is_detected_even_with_identical_pixels(self):
        rom = fixture()
        before, col_before = C.decode_screen(rom, 0, 0, "out", self.banks)
        rom[16 + 0x22 * 8192 + 0x400] = 0x31
        after, col_after = C.decode_screen(rom, 0, 0, "out", self.banks)
        self.assertEqual(C.metrics(before, after)["pixels_changed"], 0)
        self.assertEqual(np.count_nonzero(col_before != col_after), 256)

    def test_bad_layout_and_truncated_rom_are_rejected(self):
        rom = fixture()
        rom[16 + 0x22 * 8192 + 0x1500] = 32
        with self.assertRaisesRegex(ValueError, "invalid layout"):
            C.decode_screen(rom, 0, 0, "out", self.banks)
        with self.assertRaisesRegex(ValueError, "truncated"):
            C.decode_screen(fixture()[:-1], 0, 0, "out", self.banks)

    def test_missing_bank_and_bad_palette_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "lacks bank"):
            C.decode_screen(fixture(), 0, 0, "out", dict(self.banks, chr=100))
        rom = fixture()
        rom[16 + 0x22 * 8192 + 0x1595] = 255
        with self.assertRaisesRegex(ValueError, "non-NES"):
            C.decode_screen(rom, 0, 0, "out", self.banks)

    def test_translation_search_reports_real_offset_without_changing_reference(self):
        ref = np.zeros((8, 8, 3), np.uint8)
        ref[1:7, 3:5] = 255
        actual = np.zeros((24, 24, 3), np.uint8)
        actual[7:15, 9:17] = ref
        mask = np.ones((8, 8), bool)
        shift = C.best_shift(ref, actual, mask, 6, 5, 5)
        self.assertEqual(shift, {"dx": 3, "dy": 2, "pixels_changed": 0})
        self.assertGreater(C.metrics(ref, actual[5:13, 6:14])["pixels_changed"], 0)

    def test_mask_excludes_only_explicit_pixels_and_empty_mask_fails(self):
        ref = np.zeros((8, 8, 3), np.uint8)
        changed = ref.copy()
        changed[0, 0] = 255
        self.assertEqual(C.metrics(ref, changed)["pixels_changed"], 1)
        mask = np.ones((8, 8), bool)
        mask[0, 0] = False
        self.assertEqual(C.metrics(ref, changed, mask)["pixels_changed"], 0)
        with self.assertRaisesRegex(ValueError, "at least one"):
            C.metrics(ref, changed, np.zeros((8, 8), bool))

    def test_source_crop_mask_and_palette_are_independent(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "source.png"
            src = np.zeros((16, 16, 4), np.uint8)
            src[:, :, :3] = (240, 10, 10)
            src[:, :, 3] = 255
            src[0, 0, 3] = 0
            Image.fromarray(src).save(path)
            spec = {"name": "fixture", "source": str(path), "crop": [0, 0, 8, 8],
                    "exclude": [[0, 1, 2, 3]], "palette": 0}
            colours = [[(0, 0, 0), (255, 0, 0), (0, 255, 0), (255, 255, 255)]]
            source, converted, mask, sha = C.reference(spec, colours)
            self.assertEqual(converted[2, 2].tolist(), [255, 0, 0])
            self.assertEqual(source[2, 2].tolist(), [240, 10, 10])
            self.assertEqual(int(mask.sum()), 59)
            self.assertEqual(len(sha), 64)

    def test_bad_reference_manifest_cannot_silently_pass(self):
        spec = {"name": "x", "source": "unused", "screen": 0, "crop": [0, 0, 16, 16], "at": [250, 0]}
        with self.assertRaisesRegex(ValueError, "target"):
            C.validate_manifest({"version": 1, "features": [spec]}, 1)
        spec["at"] = [0, 0]
        spec["approved"] = "false"
        with self.assertRaisesRegex(ValueError, "boolean"):
            C.validate_manifest({"version": 1, "features": [spec]}, 1)

    def test_default_manifest_is_valid(self):
        C.validate_manifest(json.loads((C.ROOT / "assets/plains/alignment.json").read_text()), 38)

    def test_rare_protected_outline_survives_pattern_reduction(self):
        import plains_build as B
        image = np.zeros((256, 256), np.uint8)
        image[:8, :8] = 1
        image[8:16, :8] = 2
        keep = image[:8, :8].tobytes()
        screens = [{"set": "out", "img": image, "pal": np.zeros((16, 16), np.uint8)}]
        B.reduce_tiles(screens, "out", 2, [keep])
        self.assertEqual(image[:8, :8].tobytes(), keep)

    def test_protected_art_cannot_silently_exceed_tile_budget(self):
        import plains_build as B
        image = np.zeros((256, 256), np.uint8)
        image[:8, :8] = 1
        screens = [{"set": "out", "img": image, "pal": np.zeros((16, 16), np.uint8)}]
        with self.assertRaisesRegex(ValueError, "protected art"):
            B.reduce_tiles(screens, "out", 1, [bytes(64), bytes([1] * 64)])

    def test_observer_keeps_block_stage_before_later_tile_changes(self):
        screens = [{"set": "out", "pixels": [0]}, {"set": "cave", "pixels": [0]}]
        def block(current, tset, budget):
            for s in current:
                if s["set"] == tset:
                    s["pixels"][0] = budget
        builder = SimpleNamespace(reduce_blocks=block)
        def reduce_all(current):
            for tset in ("out", "cave"):
                builder.reduce_blocks(current, tset, 7)
                for s in current:
                    if s["set"] == tset:
                        s["pixels"][0] += 2
        builder.reduce_all = reduce_all
        stages = C.reduction_stages(builder, screens)
        self.assertEqual([s["pixels"][0] for s in stages["raw"]], [0, 0])
        self.assertEqual([s["pixels"][0] for s in stages["blocks"]], [7, 7])
        self.assertEqual([s["pixels"][0] for s in stages["packed"]], [9, 9])
        self.assertIs(builder.reduce_blocks, block)


if __name__ == "__main__":
    unittest.main()
