"""Pack Running Hell v2 as native driver data, preserving the other fortress tracks."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import running_hell as hell

# Virtual $C000-$FFFF, split into half-KiB chunks to fit free PRG tails.
slots = [(b,p) for b,pages in (
    (0x41,[0xAC,0xAE]),(0x42,[0xAC,0xAE]),(0x53,[0xA8,0xAA]),
    (0x44,[0xAE]),(0x45,[0xAA,0xAC]),(0x48,[0xA4,0xBC,0xBE]),
    (0x49,[0xA0,0xA2,0xA4,0xA6]),(0x4A,[0xA4,0xA6]),
    (0x4E,[0xA2,0xA4,0xA6]),(0x4F,[0xB2,0xB4]),(0x61,[0xB2,0xB4])
) for p in pages]
bass_slot = (0x61,0xB6)


def install(path):
    org,data,starts = hell.build()
    bass = hell.dmc_bass.stream(hell.bass(org),hell.END*hell.STEP,org['loop'][0]*hell.STEP,0xB600)
    assert hell.ADDRESS == 0xC000 and len(data)<=512*len(slots) and len(bass)<=512
    rom = bytearray(path.read_bytes())
    def put(bank,addr,block):
        pos = 16+8192*bank+(addr&8191)
        assert not any(rom[pos:pos+len(block)]), (bank,hex(addr))
        rom[pos:pos+len(block)] = block
    for i,(bank,page) in enumerate(slots):
        put(bank,page*256,data[i*512:i*512+512])
    put(bass_slot[0],bass_slot[1]*256,bass)
    tables = bytes(b for b,p in slots)+bytes(p for b,p in slots)
    header = bytes([0]+[v for a in starts for v in (a>>8,a&255)])
    assert len(tables)==50 and len(header)==9
    put(30,0x9A01,tables+header)
    path.write_bytes(rom)


if __name__=='__main__':
    install(Path(sys.argv[1]))
