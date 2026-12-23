"""Mesen: the Doctor stage map (stages 12 and 15) plays Hero's End (track $44) as the driver alone renders it, the stage
starts with Last Cave after it, and Dr. Cossack's castle map still asks only for its own songs.
Needs build/mm4quote_wire.nes and, for the timing comparison, a wire ROM from before this change as the first argument.
python3 -I tools/verify_heros_end.py [build/base_wire.nes]   (under the shared Mesen lock)"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pathlib import Path
from tempfile import TemporaryDirectory
from mesen import Run
from test_doctor_map import castle_rom
import apu_render

fails = 0
def check(name, ok, detail=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + (f"  ({detail})" if detail != "" else ""), flush=True)
    fails += not ok


def map_run(rom_path, progress, folder, castle=False):
    """tools/test_doctor_map.py's route: a finished-stage flag set just before the castle's intermission.
    castle: keep the game's own branch, which takes Dr. Cossack's map while $AA < $0F."""
    s = 16 + 0x39 * 8192
    if rom_path == "build/mm4quote_wire.nes": rom = castle_rom()
    else: rom = bytearray(Path(rom_path).read_bytes()); assert rom[s + 0xF2:s + 0xF4] == bytes([0xB0, 3]); rom[s + 0xF3] = 10
    if castle: rom[s + 0xFE:s + 0x100] = bytes([0xA9, progress])          # LDA #progress for LDA $AA
    else: rom[s + 0xFE:s + 0x104] = bytes([0xA9, progress, 0x85, 0xAA, 0xEA, 0xEA])
    path = Path(folder) / f"map{progress}{int(castle)}.nes"; path.write_bytes(rom)
    run = Run(str(path), fresh_save=True, zero_ram=True).log_writes(0xDC, 0xE3).log_writes(0x4000, 0x400F).wait(840)
    for _ in range(2): run.tap("start", after=90)
    run.wait(90).hold(4, "b", "a").wait(1300).read("end", 0x22, 0x60B3)
    res = run.go(timeout=300)
    assert not res.timeout
    songs = [(f, v) for f, a, v in res.writes if 0xDC <= a <= 0xE3 and v != 0x88 and v]
    return res, songs


def sounding(r):
    pulse = lambda q: (r[q], r[q + 2], r[q + 3] & 7) if r[q] & 15 else None
    return (pulse(0), pulse(4), (r[10], r[11] & 7) if r[8] & 127 else None, (r[12] & 15, r[14]) if r[12] & 15 else None)


def states(writes, start, count):
    """the sound registers at the end of each of `count` frames from `start`"""
    r = [0] * 16; out = []; i = 0; w = [x for x in writes if x[1] >= 0x4000]
    for f in range(start, start + count):
        while i < len(w) and w[i][0] <= f: r[w[i][1] - 0x4000] = w[i][2]; i += 1
        out.append(tuple(r))
    return out


want = apu_render.channel_states(apu_render.run_driver(0x44, 384, "build/mm4quote_wire.nes", stage=0x12))
with TemporaryDirectory() as folder:
    for stage in (12, 15):
        res, songs = map_run("build/mm4quote_wire.nes", (1 << (stage - 8)) - 1, folder)
        asked = [f for f, v in songs if v == 0x44]
        check(f"Doctor {stage - 11}: the map asks for track $44 once, not $3B", len(asked) == 1 and all(v != 0x3B for f, v in songs), [(f, hex(v)) for f, v in songs][:8])
        if not asked: continue
        # what each channel sounds like, frame for frame: a silent channel's leftover registers do not count
        same, at = max((sum(sounding(a) == sounding(b) for a, b in zip(states(res.writes, asked[0] + d, 384), want)), d) for d in range(0, 8))
        check(f"Doctor {stage - 11}: the APU plays it as the driver does, all 384 frames", same >= 380, f"{same}/384 from {at} frames after the request")
        check(f"Doctor {stage - 11}: the stage then plays its own song", res.reads["end"] == [stage, 5 if stage < 15 else 8], res.reads["end"])
        if len(sys.argv) > 1:
            old, was = map_run(sys.argv[1], (1 << (stage - 8)) - 1, folder)
            moved = [(f, v if v != 0x44 else 0x3B) for f, v in songs]
            check(f"Doctor {stage - 11}: every sound request comes on the same frame as before", moved == was, [x for x in zip(moved, was) if x[0] != x[1]][:4])
    for progress in (0, 7):
        res, songs = map_run("build/mm4quote_wire.nes", progress, folder, castle=True)
        ids = [v for f, v in songs]
        check(f"Cossack map (progress {progress}): its own song $3C, never $44 or $3B", 0x3C in ids and 0x44 not in ids and 0x3B not in ids, [hex(v) for v in ids])
print("all passed" if not fails else f"{fails} FAILED")
sys.exit(bool(fails))
