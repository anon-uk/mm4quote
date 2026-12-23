"""Which notes of a source song can be heard in the ROM's own output, all five channels, note by note.
heard(rom, track, stage, parts, step, start=1, sections=None, shift=None) prints per part and section
exact / any octave / all, and returns the missing ones. A note counts when a channel plays its pitch (within 45 cents) for
60% of its length (at most 5 frames are asked for) at volume 5 or more; two notes alternating faster than that both count
only if each gets its own frames.
parts: {name: [(start, length, midi, ...)]} in steps; step: frames per step; start: frame of step 0."""
import collections, math, os
CPU = 1789773
RATES = [428, 380, 340, 320, 286, 254, 226, 214, 190, 160, 142, 128, 106, 84, 72, 54]

def frames(rom, track, count, stage=0, sram=None):
    """sram: bytes for $6000 on (a song the driver reads from battery RAM). Per frame: [pulse 1, pulse 2, triangle, samples] as MIDI pitches (None = silent or under volume 5); and the raw registers"""
    os.environ["ROM"] = rom
    import importlib, cpu6502
    importlib.reload(cpu6502)
    c = cpu6502.CPU(banks=(0x1E, 0x1F)); c.ram[0x22] = stage
    if sram: c.sram[:len(sram)] = sram
    c.a = track; c.call(0x8003, limit=5000000)
    r = [0] * 24; out = []; regs = []; bass = None; m = lambda f: 69 + 12 * math.log2(f / 440); known = {}
    for _ in range(count):
        n = len(c.apu); c.call(0x8000, limit=2000000)
        for _, a, v in c.apu[n:]:
            r[a - 0x4000] = v
            if a == 0x4015:
                bass = None
                if v & 16:
                    at, L = 0xC000 + r[0x12] * 64, r[0x13]
                    if (at, L) not in known:            # periods in the loop: rising crossings of its middle
                        b = [c.rd(at + i) for i in range(16 * L + 1)]; w = []; lv = 0
                        for i in range(8 * len(b)): lv += 1 if b[i >> 3] >> (i & 7) & 1 else -1; w.append(lv)
                        hi = False; k = 0
                        for x in w * 2:
                            if x >= 4 and not hi: hi = True; k += 1
                            elif x <= -4: hi = False
                        known[at, L] = 8 * len(b) / (k / 2)
                    bass = m(CPU / RATES[r[0x10] & 15] / known[at, L])
        f = []
        for q in (0, 4):
            p = r[q + 2] | (r[q + 3] & 7) << 8; f.append(m(CPU / (16 * (p + 1))) if r[q] & 15 >= 5 and p > 7 else None)
        p = r[10] | (r[11] & 7) << 8; f.append(m(CPU / (32 * (p + 1))) if r[8] & 127 and p > 2 else None)
        out.append(f + [bass]); regs.append(list(r))
    return out, regs

def heard(rom, track, stage, parts, step, start=1, sections=None, shift=None, show=6, sram=None, out=None, join=False):
    """join: a note may pass from one channel to another while it sounds; shift: {name: semitones the arrangement moves that part}; out: frames() already taken"""
    end = max(n[0] + n[1] for p in parts.values() for n in p); out = out or frames(rom, track, math.ceil(end * step) + start + 8, stage, sram)[0]
    sections = sections or (("all", 0, end),); lost = []; tab = collections.defaultdict(lambda: [0, 0, 0])
    for name, p in parts.items():
        for s, l, k, *_ in p:
            k += (shift or {}).get(name, 0); a = round(s * step) + start; n = max(2, round(l * step)); need = min(5, max(1, .6 * n)); w = out[max(0, a):a + n]
            near = lambda f, o: f is not None and (min((f - k) % 12, (k - f) % 12) if o else abs(f - k)) < .45
            e, o = ((sum(1 for f in w if any(near(v, x) for v in f)) if join else max(sum(1 for f in w if near(f[q], x)) for q in range(4))) >= need for x in (0, 1))
            for z, x, y in sections:
                if x <= s < y:
                    c = tab[name, z]; c[0] += e; c[1] += o or e; c[2] += 1
                    if not (o or e): lost.append((z, name, round(s, 2), k, round(l, 2)))
    for name in parts:
        t = [sum(tab[name, z][i] for z, *_ in sections) for i in range(3)]
        print(f"{name:8} {100 * t[0] // max(1, t[2]):3}/{100 * t[1] // max(1, t[2]):3}%  " + "  ".join(f"{z} {'/'.join(map(str, tab[name, z]))}" for z, *_ in sections if tab[name, z][2]))
    for z, *_ in sections:
        for name in parts:
            x = [l[2:] for l in lost if l[:2] == (z, name)]
            if x and show: print(f"  lost in {z}: {name} {len(x)}: {x[:show]}")
    return lost
