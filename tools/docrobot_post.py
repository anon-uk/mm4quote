"""Post-assembly steps for Doc Robot (stage 7, hack/docrobot.asm):
(The medley's data banks $73-$7C, which needed bank $27's helper tail, are gone: the stage
is now MM3's Doc Robot stages in MM4 stage slots, tools/doc_mm3_stages.py.)
Doc Robot's native patterns: copy MM4's own Robot Master code (bank $38 $A800-$BFFF, as
   assembled, so the hack's fixes there come along) into bank DOC_AI at the same addresses,
   then point the projectile spawns whose types are reused elsewhere in this hack (Misery,
   Grasstown, Shovel Knight) at Doc Robot's own copies of those types (TYPE_MAP; their table
   entries are set in hack/docrobot_native.asm). Bank DOC_AI $A000-$A7FF holds the scheduler.
"""
from pathlib import Path
import sys
DOC_AI = 0x5F
TYPE_MAP = {0x76: 0x17, 0x7A: 0x47, 0x7B: 0x55, 0x7D: 0x6F, 0x7F: 0x79, 0x8C: 0x8F}
# every immediate of those types in the copied range (LDA #type before STA $0300,y or the
# same-type count at $ABEC), from the disassembly; checked byte by byte below
PATCHES = [0xAA94, 0xAACB, 0xABB5, 0xAC2C, 0xAD75, 0xAE81, 0xAEE7, 0xAF70, 0xB0DA, 0xB643]

def main(path):
    p = Path(path); r = bytearray(p.read_bytes()); H = 16; B = 8192
    src, dst = H + 0x38 * B, H + DOC_AI * B
    r[dst + 0x0800:dst + 0x2000] = r[src + 0x0800:src + 0x2000]
    for a in PATCHES:
        o = dst + (a & 0x1FFF)
        assert r[o] == 0xA9 and r[o + 1] in TYPE_MAP, (hex(a), r[o:o + 2].hex())
        r[o + 1] = TYPE_MAP[r[o + 1]]
    # The copied bosses have different leg lengths. Use Doc_Fall's 12-pixel
    # ground probe for all body landings, including Drill Man's re-emergence.
    for addr in (0xAAEB, 0xAB3D, 0xADA6, 0xB137, 0xB18B, 0xB266, 0xB3FB, 0xB5BE, 0xB7BA):
        o = dst + (addr & 0x1FFF)
        assert r[o] == 0xA0 and r[o+2:o+5] == bytes([0x20, 0xF8, 0xF0]), hex(addr)
        r[o+1] = 8
    # Skull volley in both Doc encounters. Use MM4's mirrored muzzle offsets
    # $3D/$3E (±20, -8) instead of Skull Man's $2F/$30 (±16, -4).
    assert r[dst+0x9AB:dst+0x9AD] == bytes([0x69, 0x2F])
    r[dst+0x9AC] = 0x3D
    p.write_bytes(r)
    print(f"Doc Robot: native boss code in bank ${DOC_AI:02X} "
          f"({len(PATCHES)} projectile types remapped)")

if __name__ == "__main__":
    main(sys.argv[1])
