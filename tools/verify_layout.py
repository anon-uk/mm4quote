# Check every `db` line lands at the ROM offset its "; $BBAAAA |" comment claims.
import re, sys, glob
rom = open(sys.argv[1], "rb").read()[16:]
bad = total = 0
for f in sorted(glob.glob(sys.argv[2] + "/bank*.asm")):
    for n, l in enumerate(open(f, encoding="latin-1"), 1):
        m = re.match(r"\s*db (.*?);\s*\$([0-9A-F]{2})([0-9A-F]{4})", l)
        if not m:
            continue
        bank, addr = int(m.group(2), 16), int(m.group(3), 16)
        off = bank * 0x2000 + (addr & 0x1FFF)
        want = bytes(int(x, 16) for x in re.findall(r"\$([0-9A-F]{2})", m.group(1)))
        total += 1
        if rom[off:off + len(want)] != want:
            bad += 1
            if bad <= 5:
                print("mismatch", f, n)
print(f"{total} db lines checked, {bad} mismatches")
v = rom[-6:]
print("vectors NMI=%04X RESET=%04X IRQ=%04X" % (v[0] | v[1] << 8, v[2] | v[3] << 8, v[4] | v[5] << 8))
