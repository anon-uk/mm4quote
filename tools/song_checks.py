"""Checks shared by the tests of the arranged songs (test_music.py, test_grasstown_music.py), on the built ROM's own output.
M is the song's generator: ORG, TRACK, HEADER, parts(org), bass(org), arrangement(org)."""
import contextlib, io, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import cpu6502, heard, music

def run(check, M, rom, stage, step, sections, floors, sram=None):
    """step: frames per sixteenth; sections: ((name, first step, end),); floors: {(section, part) or None: least share of its notes heard}"""
    org = music.read_org(M.ORG); ls, le = org["loop"]; n = le - ls; N = {i: p for i, p in M.parts(org).items() if i < 8 and p}
    os.environ["ROM"] = rom; c = cpu6502.CPU(banks=(0x1E, 0x1F)); c.ram[0x22] = stage
    if sram: c.sram[:len(sram)] = sram
    c.a = M.TRACK; c.call(0x8003, limit=5000000)
    check("the sound engine finds the song's bass (header at $60EA)", c.sram[0xEA] | c.sram[0xEB] << 8 == M.HEADER, hex(c.sram[0xEA] | c.sram[0xEB] << 8))
    # every note of the source, on the first pass and on the second pass of the loop
    P = {f"t{i}": [(s, l, k) for s, l, k, v in p] + [(s + n, l, k) for s, l, k, v in p if s >= ls] for i, p in N.items()}
    P["bass"] = [(t / 6, d / 6, k) for t, d, k in M.bass(org)]
    P["bass"] += [(s + n, l, k) for s, l, k in P["bass"] if s >= ls]
    Z = tuple(sections) + tuple((f"{z} again", a + n, b + n) for z, a, b in sections if a >= ls)
    frames, regs = heard.frames(rom, M.TRACK, int((le + n) * step) + 8, stage, sram); buf = io.StringIO()
    with contextlib.redirect_stdout(buf): lost = heard.heard(rom, M.TRACK, stage, P, step, 1, Z, None, 0, sram, frames)
    print(buf.getvalue(), end=""); worst = []
    for z, a, b in Z:
        for name, p in P.items():
            have = sum(a <= x[0] < b for x in p); gone = sum(l[0] == z and l[1] == name for l in lost)
            if have: worst.append(((have - gone) / have - floors.get((z.replace(" again", ""), name), floors[None]), f"{z}: {name} {have - gone}/{have}"))
    check(f"every part is heard in every section, both passes ({sum(map(len, P.values()))} notes, {len(lost)} not heard)", min(worst)[0] >= 0, sorted(worst)[:3])
    ok = sum(any(frames[x][3] is not None and abs(frames[x][3] - k) < .45 for x in range(round(s * step) + 1, round((s + l) * step) + 1)) for s, l, k in P["bass"])
    check("the fifth channel plays every bass note", ok == len(P["bass"]), (ok, len(P["bass"])))
    # nothing that the source does not have: a pitch may only outlast its note by its release (12 frames)
    on = [set() for _ in frames]
    for p in P.values():
        for s, l, k in p:
            for x in range(max(0, round(s * step)), min(len(on), round((s + l) * step) + 12)): on[x].add(k % 12)
    odd = [(round(x / step, 1), q, round(m)) for x, f in enumerate(frames[:int((le + n) * step)]) for q, m in enumerate(f) if m is not None and round(m) % 12 not in on[x]]
    check("no note that the source does not have", not odd, (len(odd), odd[:5]))
    off = max((abs(m - round(m)), round(x / step, 1), q) for x, f in enumerate(frames) for q, m in enumerate(f) if m is not None)
    check("in tune (vibrato included) within 40 cents", off[0] < .4, off)
    hits = sum(a[14] != b[14] or a[12] & 15 > b[12] & 15 for a, b in zip(regs[1:], regs)); check("drums play on the noise channel", hits > 300, hits)
    A = M.arrangement(org); short = [(ch, e) for ch, ev in A.items() if ch != "noise" for e, x in zip(ev, [None] + ev) if e[1] < 6 and not (e[3].endswith("~") or x and x[3].endswith("~"))]
    check("no melodic note shorter than a sixteenth", not short, short[:3])
    # loop counters left behind by a song that is cut off must not change the next one
    def play(first):
        c = cpu6502.CPU(banks=(0x1E, 0x1F)); c.ram[0x22] = stage
        if sram: c.sram[:len(sram)] = sram
        for k in first + [0]:
            c.a = M.TRACK; c.call(0x8003, limit=5000000); del c.apu[:]
            for _ in range(k): c.call(0x8000, limit=2000000)
        out = []
        for _ in range(900): c.call(0x8000, limit=2000000); out.append([x[1:] for x in c.apu]); del c.apu[:]
        return out
    a, b = play([]), play([int((ls + n * .37) * step)]); same = sum(x == y for x, y in zip(a[2:], b[2:]))
    check("started again half way through, it plays from the start as before", same >= len(a) - 4, (same, len(a)))
