"""Exercise the assembled terrain decoder against the supplied corridor map."""
from pathlib import Path

from cpu6502 import CPU
from egg_corridor import EGG_WALL


def pointer(cpu, address):
    return cpu.ram[address] + 256 * cpu.ram[address + 1]


def test_corridor():
    stage = Path('CSE2/game_english/data/Stage')
    source = (stage / 'Eggs2.pxm').read_bytes()[8:]
    attrs = (stage / 'Eggs.pxa').read_bytes()
    collision = {0: 0, 1: 0, 0x40: 0, 0x41: 1, 0x42: 3}
    cpu = CPU(banks=(0x3C, 0x2C))
    cpu.ram[0x22] = 12
    terrain = {}
    edits = set()
    # Only the named traversal obstacles and the shutter approach may differ.
    spans = [(36,39),(111,112),(127,130),(170,175),(182,183),(189,189),
             (201,204),(216,220),(239,242),(270,272),(292,298)]
    for page in range(22):
        cpu.y = page
        cpu.call(0xD2D7)
        assert pointer(cpu, 0x20) == 0xA900 + page * 64
        for block in range(64):
            cpu.ram[0x29] = block
            cpu.x = 11
            cpu.call(0xD2A2)
            assert (cpu.x, cpu.y) == (11, block)
            for quadrant in range(4):
                x = page * 16 + block % 8 * 2 + quadrant % 2
                y = block // 8 * 2 + quadrant // 2
                if y >= 15:
                    continue
                tile = cpu.rd(pointer(cpu, 0) + quadrant)
                terrain[x,y] = cpu.rd(0xA400 + tile) >> 4
                if 1 <= x <= 298:
                    if tile in EGG_WALL:
                        row,col = divmod(EGG_WALL.index(tile),4)
                        assert (row%2,col%2) == (y%2,x%2)
                        assert terrain[x,y] == 0
                        tile = 0  # background occupies the empty source cell
                    if tile != source[300 * (y + 1) + x]:
                        assert any(lo <= x <= hi for lo,hi in spans), (x,y)
                        edits.add((x,y))
                    assert terrain[x,y] == collision[attrs[tile]], (x,y)
    assert len(edits) == 199
    for x in range(298,336):
        assert terrain[x,12] == 1, x
        for y in range(8,12):
            assert terrain[x,y] == (5 if x in (303,319) else 0), (x,y)
    assert reachable(terrain, (8,6), (302,12))
    assert reachable(terrain, (136,6), (302,12))


def reachable(terrain, start, goal):
    """Coarse route check with two cells of headroom and a three-cell jump."""
    def clear(x,y):
        return terrain.get((x,y-1)) == terrain.get((x,y-2)) == 0

    assert clear(*start) and terrain[start] == 1, start
    seen = {start}
    queue = [start]
    for x,y in queue:
        for direction in (-1,1):
            for height in range(4):
                if not clear(x,y-height):
                    break
                for distance in range(1,5):
                    u = x + distance*direction
                    v = y-height + max(0,distance-2)
                    if not clear(u,v) or (distance>2 and not clear(u,v-1)):
                        break
                    while clear(u,v+1):
                        v += 1
                    if terrain.get((u,v)) == 1 and (u,v) not in seen:
                        queue.append((u,v))
                        seen.add((u,v))
    return goal in seen


def test_other_stages():
    for stage in range(16):
        if stage == 12:
            continue
        cpu = CPU(banks=(0x3C, 0x20 + stage))
        cpu.ram[0x22] = stage
        for page in range(32):
            cpu.y = page
            cpu.call(0xD2D7)
            address = 0xA900 + 64 * cpu.rd(0xB500 + page)
            assert pointer(cpu, 0x20) == address
            for block in (0, 17, 32, 63):
                cpu.ram[0x29] = block
                cpu.call(0xD2A2)
                assert pointer(cpu, 0) == 0xA500 + 4 * cpu.rd(address + block)


if __name__ == '__main__':
    test_corridor()
    test_other_stages()
    print('Passed corridor terrain, routes, shutters and shared map checks for 15 other stages.')
