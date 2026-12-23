"""Unit checks for Ballos Phase 1 sprite compilation and Phase 2-4 BG tile audit."""
from ballos_sprites import compile_phase1, audit_phase2_to_4, render_preview


def test_ballos_phase1():
    chosen, ids, packed, max_row = compile_phase1(tile_limit=96)
    assert 0 < len(chosen) <= 96, len(chosen)
    assert len(packed) == 16, len(packed)
    # 48px wide Phase 1 Ballos must never exceed 6 sprites on a scanline (NES limit 8).
    assert max_row <= 6, max_row
    for i, parts in packed.items():
        assert len(parts) > 0, i
        for t, _, _, _ in parts:
            assert t in ids, i


def test_ballos_phase2_to_4_audit():
    per_frame, total_bg = audit_phase2_to_4()
    assert len(per_frame) == 4, per_frame
    # Each 120x120 frame is 15x15 = 225 tiles max; fits in a single 256-tile BG table.
    assert all(0 < n <= 225 for n in per_frame), per_frame
    assert total_bg > 0


if __name__ == '__main__':
    test_ballos_phase1()
    test_ballos_phase2_to_4_audit()
    tiles, max_row = render_preview('build/doctor-sections/ballos_preview.png')
    print(f'Passed Ballos Phase 1 ({tiles}/96 tiles, max {max_row} sprites/row) and Phase 2-4 BG audit')
