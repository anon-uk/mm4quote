"""Share logical bank27's existing Quote helpers across medley data banks.
The engine maps bank27 for both stage data and Quote far calls; the stage
banks must therefore retain the assembled helper tail, not vanilla filler.
"""
from pathlib import Path
import sys
p=Path(sys.argv[1]);r=bytearray(p.read_bytes());start=16+0x27*8192
for bank in range(0x73,0x7D):
 dst=16+bank*8192
 r[dst+0x17C0:dst+0x2000]=r[start+0x17C0:start+0x2000]
p.write_bytes(r)
print('Doc Robot stage: shared Quote helper tail in all ten scene banks')
