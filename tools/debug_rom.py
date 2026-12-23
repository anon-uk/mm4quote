"""Debug ROM (user, 2026-12-18): build/mm4quote.nes with all weapons except the Wire pickup unlocked and full,
sent alongside each ROM. Writes build/mm4quote_debug.nes (never committed).

Byte patch, bank $49 (core.asm's Core_Title49, run when a title option is chosen: new
game, password or CONTINUE): its JSR Sound_Play becomes JSR Dbg_AllWeapons, at $9F80 in
the free end of the bank, which sets $B1-$BD (weapon and Rush/Eddie energy, bit 7 = owned)
to $9C except for Wire ($B5), then plays the sound as before. A continued game saves them too. The stage
select then clears the cut bosses' slots (7, 8, $0A, $0C: hack/stage_select.asm).
A stage list (user, 2026-12-23): Select on the stage select opens it, Up/Down and A or Start go to any
of the 16 stages; Select + Start inside a stage goes back to the stage select (hack/debug_stages.asm).
    python3 -I tools/debug_rom.py [--with-wire] [in.nes] [out.nes]
    --with-wire also grants Wire and defaults to build/mm4quote_wire.nes.
"""
import argparse, os, subprocess

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--with-wire", action="store_true")
parser.add_argument("src", nargs="?", default="build/mm4quote.nes")
parser.add_argument("out", nargs="?")
args = parser.parse_args()
SRC = args.src
OUT = args.out or ("build/mm4quote_wire.nes" if args.with_wire else "build/mm4quote_debug.nes")
BANK = 0x49
TITLE = bytes([0x8A, 0x48, 0xA9, 0x2A, 0x20])     # Core_Title49: TXA / PHA / LDA #$2A / JSR
DBG = 0x9F80

rom = bytearray(open(SRC, "rb").read())
base = 16 + BANK * 0x2000
bank = rom[base:base + 0x2000]
at = bank.find(TITLE)
assert at >= 0 and bank.find(TITLE, at + 1) < 0, "Core_Title49 not found once in bank $49"
jsr = at + 4
sound = bank[jsr + 1] | bank[jsr + 2] << 8
assert sound >= 0xC000, f"Sound_Play ${sound:04X} isn't in the fixed banks"
code = bytes([
    0xA2, 0x0C,                     # LDX #$0C
    0xA9, 0x9C,                     # LDA #$9C      (owned, full, including Wire)
    0xE0, 0xFF,                     # CPX #$FF      (never skip Wire)
    0xF0, 0x02,                     #   BEQ +
    0x95, 0xB1,                     #   STA $B1,X
    0xCA,                           #   DEX
    0x10, 0xF7,                     #   BPL -
    0xA9, 0x2A,                     # LDA #$2A      (the confirm sound, as before)
    0x4C, sound & 0xFF, sound >> 8, # JMP Sound_Play
])
off = DBG - 0x8000
assert not any(bank[off:off + len(code)]), "Dbg_AllWeapons' space in bank $49 isn't free"
rom[base + off:base + off + len(code)] = code
rom[base + jsr + 1:base + jsr + 3] = bytes([DBG & 0xFF, DBG >> 8])
# Center portrait. A selects Doctor, B and Select supply the stage index.
# Use the spare bytes after Sel_ClearCut, then skip the castle cutscene.
select = 16 + 0x39 * 0x2000
assert rom[select+0xE1:select+0xE7] == bytes.fromhex("a4 a9 c0 ff d0 d9")
assert rom[select+0xF2:select+0xF4] == bytes.fromhex("b0 0a")
rom[select+0xE1:select+0xE7] = bytes.fromhex("a5 16 4a 20 72 94")
# LDA buttons / LSR x5 / AND #7 / ORA #8 / RTS (last 9 bytes at $9472)
rom[select+0x1472:select+0x147B] = bytes.fromhex("4a 4a 4a 4a 29 07 09 08 60")
rom[select+0xF3] = 3
# The stage list: its text and stages, then hack/debug_stages.asm over the copy.
LIST = ((4, "GRASSTOWN", "MISERY", 1), (5, "PLAINS", "SHOVEL KNIGHT", 2), (6, "DESERT", "MARIO", 3),
        (7, "MAD FOREST", "TREVOR", 6), (8, "DOC SHADOW", "DOC ROBOT", 7),
        (10, "COSSACK 1", "", 8), (11, "COSSACK 2", "", 9), (12, "COSSACK 3", "", 10), (13, "COSSACK 4", "", 11),
        (15, "EGG CORRIDOR", "DOCTOR 1", 12), (16, "LAST CAVE", "DOCTOR 2", 13), (17, "BALCONY", "DOCTOR 3", 14),
        (18, "SANCTUARY", "DOCTOR 4", 15),
        (21, "DOC NEEDLE", "", 0), (22, "DOC GEMINI", "", 4), (23, "DOC SPARK", "", 5))
assert sorted(e[3] for e in LIST) == list(range(16))
def tiles(text): return [0x10 if c == " " else 0xF0 + int(c) - 1 if c.isdigit() else 0x80 + ord(c) - 65 for c in text]
def db(v): return "  db " + ",".join(f"${x:02X}" for x in v)
def line(row, col, text): return db([0x20 + row * 32 // 256, (row * 32 + col) % 256, *tiles(text), 0xFF])
text = [line(2, 10, "STAGE LIST")]
for row, name, boss, _ in LIST:
    text.append(line(row, 4, name))
    if boss: text.append(line(row, 18, boss))
text += [line(20, 4, "UNUSED"), line(25, 4, "A GO   B BACK"), line(26, 4, "IN A STAGE  SELECT START"), db([0xFF])]
hint = tiles("SELECT  STAGE LIST")
os.makedirs("build", exist_ok=True)
with open("build/debug_stages_text.asm", "w") as f:
    f.write("\n".join(["; written by tools/debug_rom.py", "Dbg_Stage:", db([e[3] for e in LIST]),
        "Dbg_Row:", db([e[0] * 8 - 1 for e in LIST]), "Dbg_Arrow:", db([0x40, 0x60, 0x70, 0x78, 0x70, 0x60, 0x40, 0] + [0] * 8),
        "Dbg_Hint0:", db([0x23, 0x87, len(hint) - 1, *hint, 0xFF]), "Dbg_HintEnd:", "Dbg_Text:", *text]) + "\n")
peek = lambda bank, a, n: rom[16 + bank * 0x2000 + (a & 0x1FFF):][:n]
assert not any(peek(0x50, 0xA22F, 0xA500 - 0xA22F)), "the stage list's space in bank $50 isn't free"
assert peek(0x39, 0x80B4, 3).hex() == "2059e2" and peek(0x39, 0x80BD, 3).hex() == "203782" and peek(0x39, 0x8C7C, 4).hex() == "a530c907"
for b in (0x3E, 0x7E): assert peek(b, 0xC731, 15).hex() == "a93c85f52037ffa93020bef6200096"
part = OUT + ".part"
open(part, "wb").write(rom)
subprocess.run(["../tools/bin/xkas", "-o", os.path.abspath(part), "../hack/debug_stages.asm"], cwd="megaman4-disassembly", check=True)
new = open(part, "rb").read()
assert len(new) == len(rom) and new[16 + 0x39 * 0x2000 + 0xFE:][:4].hex() == "a5142920", "the stage list was not assembled"
os.replace(part, OUT)
print(f"{OUT}: Core_Title49 ${0x8000 + at:04X} -> Dbg_AllWeapons ${DBG:04X}")
