"""Debug ROM (user, 2026-12-18): build/mm4quote.nes with all weapons except the Wire pickup unlocked and full,
sent alongside each ROM. Writes build/mm4quote_debug.nes (never committed).

Byte patch, bank $49 (core.asm's Core_Title49, run when a title option is chosen: new
game, password or CONTINUE): its JSR Sound_Play becomes JSR Dbg_AllWeapons, at $9F80 in
the free end of the bank, which sets $B1-$BD (weapon and Rush/Eddie energy, bit 7 = owned)
to $9C except for Wire ($B5), then plays the sound as before. A continued game saves them too. The stage
select then clears the cut bosses' slots (7, 8, $0A, $0C: hack/stage_select.asm).
    python3 -I tools/debug_rom.py [--with-wire] [in.nes] [out.nes]
    --with-wire also grants Wire and defaults to build/mm4quote_wire.nes.
"""
import argparse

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
open(OUT, "wb").write(rom)
print(f"{OUT}: Core_Title49 ${0x8000 + at:04X} -> Dbg_AllWeapons ${DBG:04X}")
