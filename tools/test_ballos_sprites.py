"""Unit checks for Ballos' converted sprites (pages, sprites per line) and Phase 2-4 BG tile audit."""
from collections import Counter
from ballos_sprites import ANIMATIONS, compile_phase1, compile_phase2_to_4, audit_phase2_to_4, render_preview


def check(compiled, numbers):
    poses, fixed, pages = compiled
    assert set(poses) == set(numbers), sorted(poses)
    # $A0-$BF are always there, $C0-$FF are one page of 64 (hack/boss_pages.asm)
    assert len(fixed) <= 32 and all(len(p) <= 64 for p in pages), (len(fixed), [len(p) for p in pages])
    rows = 0
    for i, pose in poses.items():
        assert 0 < len(pose.parts) <= 48, (i, len(pose.parts))
        lines = Counter(dy + k for _, _, dy, _ in pose.parts for k in range(8))
        rows = max(rows, *lines.values())
        # MM4 needs every animation's tiles in $A0-$FF at once
        assert any({canonical(t) for t, *_ in pose.parts} <= {canonical(t) for t in (*fixed, *page)} for page in pages), i
    assert rows <= 8, rows
    return rows


def canonical(tile):
    rows = [tile[i:i + 8] for i in range(0, 64, 8)]
    turned = (rows, [r[::-1] for r in rows], rows[::-1], [r[::-1] for r in rows[::-1]])
    return min(b''.join(r) for r in turned)


def test_ballos_phase1():
    check(compile_phase1(), range(16))


def test_ballos_phase2_to_4():
    check(compile_phase2_to_4(), range(16, 28))
    assert {f for _, seq in ANIMATIONS.values() for f in seq} == set(range(28))


def test_ballos_phase2_to_4_audit():
    per_frame, total_bg = audit_phase2_to_4()
    assert len(per_frame) == 4, per_frame
    # Each 120x120 frame is 15x15 = 225 tiles max; fits in a single 256-tile BG table.
    assert all(0 < n <= 225 for n in per_frame), per_frame
    assert total_bg > 0


if __name__ == '__main__':
    test_ballos_phase1()
    test_ballos_phase2_to_4()
    test_ballos_phase2_to_4_audit()
    render_preview('build/doctor-sections/ballos_preview.png')
    print('Passed Ballos sprites, pages and Phase 2-4 BG audit')
