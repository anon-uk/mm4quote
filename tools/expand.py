# Grow the assembled ROM to 1 MB PRG (emulator-only; see PLAN.md).
# MMC3 always maps the last two 8 KB banks at $C000/$E000, so MM4's fixed
# banks $3E/$3F are copied to $7E/$7F. Banks $40-$7D are free for the hack;
# the copies at $3E/$3F stay so bank numbers in MM4's code are unaffected.
import sys
path = sys.argv[1]
d = bytearray(open(path, "rb").read())
hdr, prg = d[:16], d[16:]
B = 0x2000
if len(prg) < 0x40 * B:
    sys.exit("expand.py: ROM smaller than 512 KB?")
out = bytearray(b"\xFF" * (0x80 * B))
out[:len(prg[:0x7E * B])] = prg[:0x7E * B]
out[0x7E * B:0x80 * B] = prg[0x3E * B:0x40 * B]
hdr[4] = 0x40                       # 64 x 16 KB = 1 MB PRG
hdr[6] |= 0x02                      # battery-backed PRG-RAM ($6000-$7FFF): save file
# NES 2.0 (2026-12-17): 32 KB CHR-RAM for the Plains sky/ground pattern split (hack/plains_split.asm)
hdr[7] = (hdr[7] & 0xF3) | 0x08     # NES 2.0 identifier
hdr[8] = hdr[9] = 0                 # mapper/submapper high bits, ROM size high bits
hdr[10] = 0x70                      # 8 KB battery-backed PRG-RAM (64 << 7), no volatile PRG-RAM
hdr[11] = 0x09                      # 32 KB CHR-RAM (64 << 9), no CHR-NVRAM
hdr[12:16] = bytes(4)               # NTSC
open(path, "wb").write(bytes(hdr) + bytes(out))
print(f"expanded to {len(out) // 1024} KB PRG")
