# Compact listing: tools/lst.py 3C8130 3C82C8  -> "8130 LDA $14" lines (labels kept)
import re, sys, glob
lo, hi = int(sys.argv[1], 16), int(sys.argv[2], 16)
cur = None
for f in sorted(glob.glob("megaman4-disassembly/bank*.asm")):
    for l in open(f, encoding="latin-1"):
        m = re.search(r";\s*\$([0-9A-F]{6})", l)
        if m:
            cur = int(m.group(1), 16)
        if cur is None or not (lo <= cur < hi):
            continue
        s = l.split(";")[0].strip()
        if not s:
            continue
        if s.endswith(":"):
            print(s)
        else:
            print(f"  {cur & 0xFFFF:04X} {s}")
