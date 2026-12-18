"""CPU check of Fire Mario's SMB3 sound effects (tools/mario_sfx.py) on the built ROM:
MM4's driver plus the frame hook play ids $47-$4B so that a model of the pulse channel hears,
frame by frame, what SMB3's own routines produce (hack/gen/mario_sfx.json), and the channel is
silent once each ends. A native sound effect still plays, and replacing a Mario sound with a
native one of higher priority stops its stream. Does not prove the in-game trigger points
(Mesen: tools/verify_mario_sfx.py) or how it sounds next to the music.
    python3 -I tools/test_mario_sfx.py
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import mario_sfx as M

fails = M.check(json.load(open(M.JSON)))
for f in fails: print("FAIL", f)
if not fails: print("PASS every Mario sound matches the SMB3 model and ends silent")

# a native sound effect (MM4's buster $21) still plays through the hooked entry
got, _ = M.driver_frames(0x21, 6)
ok = any(w for g in got for w in g)
print("PASS" if ok else "FAIL", "native sound $21 still writes the pulse registers")
fails += [] if ok else ["native"]

# a higher-priority native sound replacing the jump stops the stream
import cpu6502
c = cpu6502.CPU(banks=(0x1E, 0x1F), rom=open("build/mm4quote.nes", "rb").read()[16:])
c.a = 0x47; c.call(0x8003)
for _ in range(3): c.call(0x8000)
c.a = 0x21; c.call(0x8003)                       # buster, priority 8 > 7
s = len(c.apu); c.call(0x8000); c.call(0x8000)
mine = c.ram[0xD1] == c.sram[0xD4] and c.ram[0xD0] == c.sram[0xD3]
print("PASS" if not mine else "FAIL", "Quote's buster sound replaces Mario's jump (stream stops)")
fails += ["replace"] if mine else []
# no song or sound header points into the reused space (track $07 named it: the Dust fixture hung)
rom = open("build/mm4quote.nes", "rb").read()[16:]
def rd(a): return rom[0x1E * 0x2000 + a - 0x8000] if a < 0xA000 else rom[0x1F * 0x2000 + a - 0xA000]
inside = [t for t in range(rd(0x8A40)) if M.DATA_START <= (rd(0x8A43 + 2 * t) << 8 | rd(0x8A44 + 2 * t)) < M.DATA_END]
print("PASS" if not inside else "FAIL", "no track header in the reused song space", inside or "")
fails += ["tracks"] if inside else []
sys.exit(1 if fails else 0)
