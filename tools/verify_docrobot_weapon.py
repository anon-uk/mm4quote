"""Doc Robot's weapon (slot 13, hack/weapons_mm.asm) in Mesen 2: a random MM4 weapon a
shot (all six kinds appear, 1 energy each), a charged release fires two different ones,
each does its MM4 weapon's own damage, Dust Crusher splits, and Skull Barrier survives 9
hits and breaks on the 10th (user).

Planned in cynes (tools/emu.py: shots are retried from a save state until the random pick
is the kind a check needs; enemy slots and positions are found there), then replayed in
Mesen with the same inputs and RAM writes; Mesen's readings decide pass/fail (the pick
depends only on MM4's frame counter, so the replay draws the same kinds).
Fixtures (RAM writes, not play): every weapon full; a shot or an enemy is moved onto the
other; a test enemy's HP is set; Mega Man's height is pinned (Pharaoh's quicksand) and his
HP kept full while the barrier is held on an enemy; the barrier's hit count starts at 6.
Both runs wait for the same frame-counter value first (Mesen's boot can run a frame apart).
    python3 -I tools/verify_docrobot_weapon.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from emu import Game
from mesen import Run

ROM = open("build/mm4quote.nes", "rb").read()[16:]
KIND_W = [11, 8, 7, 9, 10, 13, 10]          # kind -> MM4 weapon index (DocW_WBank - $20)
NAMES = ["Pharaoh Shot", "Ring Boomerang", "Dive Missile", "Drill Bomb", "Dust Crusher", "Skull Barrier", "piece"]


def table(w, t):
    return ROM[(0x20 + w) * 0x2000 + 0x1700 + t]


ops, cyn = [], {}
g = Game().start_stage("pharaoh")


PIN_Y = None                    # fixture: Mega Man's height pinned (Pharaoh's quicksand)


def hold(n, *b):
    if PIN_Y is None:
        ops.append(("hold", n, b)); g.hold(n, *b); return
    for _ in range(n):
        ops.append(("write", 0x378, PIN_Y)); g.ram[0x378] = PIN_Y
        ops.append(("hold", 1, b)); g.hold(1, *b)


def write(a, v):
    ops.append(("write", a, v)); g.ram[a] = v


def read(label, *addrs):
    ops.append(("read", label, addrs)); cyn[label] = [g.ram[a] for a in addrs]


def shots():
    return [s for s in (1, 2, 3) if g.ram[0x300 + s] == 0x0E]


def fire(kind=None, limit=120):
    """tap B (after waiting for shots to clear); retried a frame later until `kind` comes out"""
    n = 0
    while shots():
        hold(1); n += 1
        assert n < 400
    for delay in range(limit):
        st = g.nes.save()                     # (cynes states leave out battery RAM, where
        sram = [g.ram[a] for a in range(0x6030, 0x6040)]   # the picker's seed lives)
        g.hold(2, "b"); g.hold(1)
        new = shots()
        got = g.ram[0x510 + new[0]] if new else None
        g.nes.load(st)
        for i, v in enumerate(sram):
            g.ram[0x6030 + i] = v
        if kind is None or got == kind:
            read(f"press{kind}a", 0x6035, 0x92, 0x6034)
            hold(1, "b")
            read(f"press{kind}b", 0x6035, 0x92, 0x6034)
            hold(1, "b"); hold(1)
            return shots()[0]
        hold(1)
    raise AssertionError(f"no {NAMES[kind]} in {limit} tries: energy {g.ram[0xBD]}, state {g.ram[0x30]}, HP {g.ram[0xB0]}, A0 {g.ram[0xA0]}")


shootable = lambda: [s for s in range(8, 23) if g.ram[0x300 + s] and g.ram[0x408 + s] & 0x40 and g.ram[0x528 + s] & 0x80]


def wait_open(E, limit=300):
    """hold until enemy E is there, shootable (this one shuts its shell when hit) and not flashing"""
    n = 0
    while not (g.ram[0x300 + E] and g.ram[0x408 + E] & 0x40 and not g.ram[0x5B8 + E]):
        hold(1); n += 1
        assert n < limit, "enemy never opened"


def enemy():
    n = 0
    while not shootable():
        hold(1, "right"); n += 1
        assert n < 900, "no enemy"
    return shootable()[0]


for a in range(0xB1, 0xBE):
    write(a, 0x9C)                                  # fixture: every weapon
hold(6, "start"); hold(40); hold(6, "right"); hold(8); hold(6, "down"); hold(8); hold(6, "start"); hold(60)
read("weapon", 0xA0)
T92 = (g.ram[0x92] + 4) & 0xFF                      # sync on MM4's frame counter, which seeds the
ops.append(("until", 0x92, T92))                    # pick: Mesen's boot can run a frame apart
while g.ram[0x92] != T92:                           # from cynes's (power-on RAM)
    g.hold(1)
read("rng0", 0x6035, 0x6034, 0x6030, 0x92)

for k in range(6):                                  # each kind once, 1 energy each
    read(f"e_before{k}", 0xBD)
    s = fire(k)
    read(f"kind{k}", 0x300 + s, 0x510 + s, 0x558 + s, 0xBD)
    ops.append(("snap", NAMES[k].replace(" ", "_")))
    hold(24)

n = 0                                               # charged: hold 50 frames, release
while shots():
    hold(1); n += 1
read("e_charge", 0xBD)
hold(100, "b"); hold(2)                    # (past the buster's full charge, $5C frames)
read("charged", 0x301, 0x302, 0x303, 0x511, 0x512, 0x513, 0xBD, 0x481, 0x482, 0x483)
ops.append(("snap", "charged"))
hold(60)

PIN_Y = g.ram[0x378]                                # (standing on the ground here, before the sand)
E = enemy()                                         # damage: Pharaoh Shot onto a 20-HP enemy
while shots():                                      # (the charged release's shots, homing
    hold(1)                                         # Dive Missile included, gone first)
wait_open(E)
write(0x450 + E, 20)
s = fire(0)
etype = g.ram[0x300 + E]
for f in (0x330, 0x348, 0x378):
    write(f + s, g.ram[f + E])
hold(1)
read("phar_hit", 0x450 + E, 0x300 + s)

# Skull Barrier survives 10 hits (user), one per enemy hit flash (the Pharaoh Shot test
# enemy, held on Mega Man; walking further, an enemy spawner differs between cynes and Mesen).
# This enemy shuts its shell (unshootable) after 4-5 hits, so the barrier's count starts at
# SK_START: the 10th hit then lands while it is still open
SK_START = 6
write(0xB0, 0x9C)                                   # (fixture: Mega Man full; the enemy touches him)
s = fire(5)
wait_open(E)
write(0x450 + E, 99)
write(0x4F8 + s, SK_START)
SKULL_FRAMES = 160
for i in range(SKULL_FRAMES):
    write(0xB0, 0x9C)                               # (fixture: Mega Man kept alive)
    for f in (0x330, 0x348, 0x378):
        write(f + E, g.ram[f + 0])
    hold(1)
    read(f"sk{i}", 0x450 + E, 0x300 + s, 0x510 + s, 0x4F8 + s, 0x300 + E, 0x30, 0x5B8 + E, 0xB0, 0x408 + E, 0x588 + E, 0x5A0 + E)
hold(100)                                           # (gone, or wears off)


E = enemy()                                         # Dust Crusher splits, bursts
write(0x450 + E, 20)
s = fire(4)
wait_open(E)
write(0x450 + E, 20)
pos = [(f, g.ram[f + s]) for f in (0x330, 0x348, 0x378)]
for _ in range(2):                                  # enemy and shot both onto the shot's spot
    for f, v in pos:                                # (the enemy wanders differently in cynes
        write(f + E, v); write(f + s, v)            # and Mesen; a write can land a frame apart)
    hold(1)
read("dust_hit", 0x450 + E, 0x301, 0x302, 0x303, 0x511, 0x512, 0x513, 0x304)
ops.append(("snap", "dust_split"))
hold(10)
ops.append(("snap", "dust_pieces"))
r = Run(fresh_save=True)
r.start_stage("pharaoh")
for op in ops:
    if op[0] == "hold": r.hold(op[1], *op[2])
    elif op[0] == "write": r.write(op[1], op[2])
    elif op[0] == "read": r.read(op[1], *op[2])
    elif op[0] == "until": r.until(op[1], op[2], 20, "frame counter sync")
    else: r.snap(op[1])
res = r.go(timeout=900)
if res.timeout or res.code:
    sys.exit(f"FAIL: Mesen run ended early ({res.timeout or res.code})")
res.save_grid("build/shots/verify_docrobot_weapon.png", cols=4)
m, fails = res.reads, []


def check(name, ok, detail):
    print(("PASS " if ok else "FAIL ") + name + ": " + detail)
    if not ok: fails.append(name)


SKN = sum(1 for k in cyn if k.startswith("sk"))
def states(src):                                    # the barrier trace's states (enemy HP, barrier
    out = []                                        # type/kind/hits, enemy type) in order; their
    for i in range(SKN):                            # timing follows the per-frame position writes,
        v = tuple(src[f"sk{i}"][:5])                # which can land a frame apart
        if not out or out[-1] != v: out.append(v)
    return out
sk_same = states(cyn) == states(m)
diff = [k for k in cyn if cyn[k] != m.get(k) and not k.startswith("sk")]
if not sk_same: print("   barrier states", states(cyn), states(m))
for k in diff[:30]:
    print("  ", k, "cynes", cyn[k], "mesen", m.get(k))
check("cynes/Mesen agree", not diff and sk_same, f"{len(cyn)} readings (barrier: same states)")
check("Doc Robot's weapon selected", m["weapon"] == [13], f"$A0 {m['weapon']}")
for k in range(6):
    t, kind, anim, en = m[f"kind{k}"]
    check(f"{NAMES[k]} fires", t == 0x0E and kind == k and (m[f"e_before{k}"][0] - en) == 1,
          f"type ${t:02X} kind {kind} anim ${anim:02X}, energy {m[f'e_before{k}'][0] & 0x7F} -> {en & 0x7F}")
c = m["charged"]                                    # fresh shots: life within 4 of DocW_Life
LIFE = [64, 96, 120, 90, 80, 240, 40]
kinds = [c[3 + i] for i in range(3) if c[i] == 0x0E and c[3 + i] < 7 and LIFE[c[3 + i]] - c[7 + i] <= 4]
check("charged release: two different weapons (the press fired one too: 3 energy)",
      len(kinds) == 2 and kinds[0] != kinds[1] and m["e_charge"][0] - c[6] == 3,
      f"release kinds {[NAMES[k] for k in kinds]}, energy {m['e_charge'][0] & 0x7F} -> {c[6] & 0x7F}")
want = table(11, etype) & 0x7F or table(0, etype)
hp, st = m["phar_hit"]
check("Pharaoh Shot does Pharaoh Shot's damage", hp == 20 - want and st == 0,
      f"enemy type ${etype:02X}: HP 20 -> {hp} (MM4 table {want}), shot gone {st == 0}")
d = m["dust_hit"]
pieces = sum(1 for i in range(3) if d[1 + i] == 0x0E and d[4 + i] == 6)
check("Dust Crusher hits, splits, bursts", d[0] < 20 and pieces >= 2 and d[7] == 0x0E,
      f"HP 20 -> {d[0]}, pieces {pieces}, burst slot 4 ${d[7]:02X}")
sk = [m[f"sk{i}"] for i in range(SKULL_FRAMES)]
if os.environ.get("TRACE"): print([tuple(v) for v in sk[:80]])
dmg = table(13, etype) & 0x7F or table(0, etype)
alive = [i for i, v in enumerate(sk) if v[1] == 0x0E and v[2] == 5]
gone = next((i for i, v in enumerate(sk) if v[1] != 0x0E or v[2] != 5), None)
hp_at_gone = sk[gone][0] if gone is not None else sk[-1][0]
hits_before = max(v[3] for v in sk[:gone]) if gone else sk[-1][3]
steady = all(v[3] - SK_START == (99 - v[0]) // dmg for v in sk[:gone])
check("Skull Barrier survives 9 hits and breaks on the 10th (user)",   # (removed the frame after)
      gone is not None and hits_before == 10 and sk[gone - 1][3] == 10
      and sum(1 for v in sk[:gone] if v[3] == 10) <= 2 and steady
      and hp_at_gone == 99 - (10 - SK_START) * dmg,
      f"gone at frame {gone}, hits counted {hits_before} (from {SK_START}), one per "
      f"enemy hit {steady}, enemy HP 99 -> {hp_at_gone} ({dmg} a hit)")
print("screenshots: build/shots/verify_docrobot_weapon.png")
sys.exit(1 if fails else 0)
