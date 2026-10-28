# tools/romread.py <bank> <addr> [len]  -> hex bytes from the built ROM
import sys
rom = open("build/vanilla.nes", "rb").read()[16:]
b, a = int(sys.argv[1], 16), int(sys.argv[2], 16)
n = int(sys.argv[3]) if len(sys.argv) > 3 else 1
off = b * 0x2000 + (a & 0x1FFF)
print(" ".join(f"{x:02X}" for x in rom[off:off + n]))
