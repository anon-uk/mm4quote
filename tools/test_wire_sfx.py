"""Exercise Wire and Balloon cues through the assembled sound driver. Optional WAV sampler."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mario_sfx import driver_frames, hear, wav

sounds = set()
preview = []
for sid in range(0x4C, 0x57):
    frames, cpu = driver_frames(sid, 12)
    notes = hear([f[1] for f in frames], 2)
    assert notes[0][1] and not any(v for _, v, _ in notes[7:]), (sid, notes)
    assert not cpu.ram[0xCE] and not cpu.ram[0xD1], sid
    sounds.add(tuple(notes))
    if sid < 0x54:
        preview.extend(notes + [(0, 0, 0)] * 9)
assert len(sounds) == 11
print("PASS eight Wire and three Balloon cues play, decay and release pulse 2")
if "--wav" in sys.argv:
    wav(preview, "build/wire_sfx.wav")
