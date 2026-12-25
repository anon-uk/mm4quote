"""Compiled stage contracts: camera-safe exits, shaft joins, enemies and pickups."""
import sys
import unittest
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_plains_art import decode_screen
import plains_build as B

ROM = Path('build/mm4quote.nes').read_bytes()
PRG = ROM[16:]
DATA = PRG[0x22*8192:0x23*8192]
ROOMS = [r for r, (_, _, wins) in enumerate(B.ROUTE) for _ in wins]
SETS = [s for _, s, wins in B.ROUTE for _ in wins]
BANKS = {'out':0x22, 'cave':0x51, 'chr':0x52}
COLL = [decode_screen(ROM,i,r,SETS[i],BANKS)[1] for i,r in enumerate(ROOMS)]


class StageTests(unittest.TestCase):
    def test_room_lengths_include_arrival_screens(self):
        for i,(flags,_,wins) in enumerate(B.ROUTE):
            self.assertEqual(DATA[0x1530+i], flags | (len(wins)-1))

    def test_middle_checkpoint_uses_natural_room_origin(self):
        fixed=PRG[0xFE*8192:0xFF*8192]
        self.assertEqual(fixed[0x88F:0x891], bytes([23,36]))
        self.assertEqual(fixed[0x8BB:0x8BF], bytes([23,5,0x43,0]))

    def test_drop_opens_after_arrival_camera_anchor(self):
        # B entered at X216. Moving past that anchor must happen before falling.
        self.assertTrue(all(COLL[12][13,c] == 0 for c in (14,15)))
        self.assertTrue(all(COLL[12][13,c] == 0x10 for c in range(14)))
        self.assertEqual(COLL[13][0,14], 0)
        self.assertEqual(COLL[13][0,15], 0)

    def test_ladders_align_between_shaft_screens(self):
        for lower,upper,col in ((20,21,10),(21,22,2),(22,23,2),(28,29,12),(29,30,12)):
            self.assertIn(int(COLL[lower][0,col]),(0x20,0x40))
            self.assertIn(int(COLL[upper][14,col]),(0x20,0x40))

    def test_crossing_platform_has_no_waterfall_hole(self):
        self.assertTrue(all(COLL[21][7,c] in (0x10,0x20,0x40) for c in range(2,11)))

    def test_population_is_sorted_and_keeps_critical_areas_safe(self):
        records=[]
        for i in range(128):
            if DATA[0x1100+i]==255:break
            records.append(tuple(DATA[base+i] for base in (0x1100,0x1180,0x1200,0x1280)))
        self.assertEqual(records,sorted(records))
        counts=Counter(e[3] for e in records)
        self.assertGreaterEqual(counts[0],12)
        self.assertGreaterEqual(counts[0x30],2)
        self.assertEqual(counts[0x88],3)
        self.assertEqual(counts[0x79],1)
        safe={0,8,9,12,13,14,20,21,22,23,28,29,30,35,36}
        self.assertFalse(any(e[0] in safe and e[3] in (0,0x30) for e in records))
        self.assertEqual(records[-1],(37,216,0,0x79))

    def test_health_spawn_uses_native_large_health(self):
        bank=PRG[0x38*8192:0x39*8192]
        self.assertEqual(bank[0x297],0xC1)
        self.assertEqual(bank[0x3B7],0x1A)
        vanilla=Path('build/vanilla.nes').read_bytes()[16:]
        for stage in range(16):
            b=vanilla[(0x20+stage)*8192:(0x21+stage)*8192]
            for i in range(128):
                if b[0x1100+i]==255:break
                self.assertNotEqual(b[0x1280+i],0x88)


if __name__=='__main__':
    unittest.main()
