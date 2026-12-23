"""The fifth channel: a bass line on the NES's sample channel (user, 2026-12-22: "allow the fifth channel from now on for all
tracks"), so the triangle is free for a fourth melodic voice. MM4's driver never uses the sample channel.
-> hack/gen/dmc_bass.asm: looped one-bit samples ($3F:$E840, space MM4 leaves unused) and the note tables ($1E:$9600). Six loops
are the bass; seven more, at two sizes, are a soft pad for Strike the Earth (pad()): the triangle has no volume, so a pad on it
drones over the song (user, 2026-12-22: "a loud pulsing in the background").
Player: hack/dmc_bass.asm. A song's tool writes its own stream with emit() and adds a row to Bass_Songs there.
    python3 -I tools/dmc_bass.py
Bass notes E1-E4 (MIDI 28-64; TUNED: the ones within 13.5 cents); the channel has no volume, so a line is shaped by note lengths only.
Stream: note, ticks (1-250; note 0 = rest) ... $FF lo hi jump, $FE lo hi call (one level), $FD return."""
import math, sys
from pathlib import Path
OUT = Path("hack/gen/dmc_bass.asm")
CPU = 1789773
RATES = [428, 380, 340, 320, 286, 254, 226, 214, 190, 160, 142, 128, 106, 84, 72, 54]
LOOPS = [(1, 1), (5, 8), (5, 9), (7, 6), (7, 12), (10, 15)]               # (L, m): 16L+1 bytes hold m periods
PAD_LOOPS = [(2, 7), (3, 6), (3, 7), (3, 11), (3, 12), (3, 13), (3, 14)]  # one 64-byte place each
PAD_SIZE, PAD_CENTS, PAD_RATE = (3.5, 6.5), 22, 9                           # size soft, loud (the bass: 24); slowest rate: less hiss
LOW, HIGH = 26, 64
KICK, KICK_AT, PAD = 65, 0xEF40, 66                             # a drum in the note table: an own bass drum, played once
BASE, LIMIT, TABLES, LEVEL, FUND = 0xE840, 0xEEC0, 0x9600, 52, 24     # sample space, tables, output level at rest, size of the bass
hz = lambda k: 440 * 2 ** ((k - 69) / 12)

def sample(L, m, FUND=FUND, thin=False):
    """m periods of a round, slightly bright bass (thin: the pad, with strong overtones like a narrow pulse) as 8(16L+1) one-bit
    steps of 2, back at its starting level at the end"""
    n = 8 * (16 * L + 1); P = n / m; tone = [(h, .8 / h ** .5) for h in range(2, min(6, int(P / 8)) + 1)] if thin else [(2, .42), (3, .2), (4, .1)]
    room = max(0, min(1, (1.94 * P / (2 * math.pi * FUND) - 1) / (sum(h * c for h, c in tone) if thin else 1.5))); g = 1
    for _ in range(12):                                 # the steps limit steep waves: correct the size of what comes out
        lv, bits, wave = 0, [], []
        for i in range(n):
            x = i / P * 2 * math.pi; t = g * FUND * (math.sin(x) + room * sum(c * math.sin(h * x) for h, c in tone))
            b = 1 if t > lv else 0
            if abs(lv + (2 if b else -2)) > 2 * (n - i - 1): b = 0 if lv > 0 else 1
            lv += 2 if b else -2; bits.append(b); wave.append(lv)
        a = 2 / n * math.hypot(sum(w * math.sin(2 * math.pi * i / P) for i, w in enumerate(wave)), sum(w * math.cos(2 * math.pi * i / P) for i, w in enumerate(wave)))
        g = min(1.6, g * FUND / a)
    assert lv == 0 and LEVEL + max(wave) < 126 and LEVEL + min(wave) > 1, (L, m, min(wave), max(wave))
    return bytes(sum(bits[i + j] << j for j in range(8)) for i in range(0, n, 8)), a

def notes():
    """note -> (rate index, loop, cents off)"""
    out = {}
    for k in range(LOW, HIGH + 1):
        out[k] = min(((1200 * math.log2(CPU / r / (8 * (16 * L + 1) / m) / hz(k)), i, (L, m)) for L, m in LOOPS for i, r in enumerate(RATES)),
                     key=lambda e: abs(e[0]) - (2 if e[2][0] / e[2][1] > .8 else 0))
    return out

def pad():
    """the pad's notes: MIDI note -> (rate index, loop, cents off); note k soft / loud is PAD + 2i, + 1 for the i-th of them"""
    out = {}
    for k in range(57, 89):
        e = min(((1200 * math.log2(CPU / r / (8 * (16 * L + 1) / m) / hz(k)), i, (L, m)) for L, m in PAD_LOOPS for i, r in enumerate(RATES) if i >= PAD_RATE), key=lambda e: abs(e[0]))
        if abs(e[0]) <= PAD_CENTS: out[k] = (e[1], e[2], e[0])
    return out

TUNED = {k for k, e in notes().items() if abs(e[0]) <= 13.5}

def pack(tokens, loop):
    """[(note, ticks)] -> main list and subroutines: repeated runs are written once and called"""
    main = tokens[:loop] + ["LOOP"] + tokens[loop:]; subs = []
    while True:
        best = (0,); seen = {}
        for i in range(len(main)):
            for n in range(1, 65):
                if i + n > len(main) or not isinstance(main[i + n - 1], tuple) or main[i + n - 1][0] == "call": break
                if n < 3: continue
                key = tuple(main[i:i + n]); s = seen.setdefault(key, [])
                if not s or i >= s[-1] + n: s.append(i)
        for key, s in seen.items():
            save = len(s) * 2 * len(key) - (2 * len(key) + 1 + 3 * len(s))
            if save > best[0]: best = (save, key, s)
        if not best[0]: return main, subs
        _, key, s = best; subs.append(key)
        for i in reversed(s): main[i:i + len(key)] = [("call", len(subs) - 1)]

def stream(line, end, loop, base, gap=2):
    """line: [(tick, ticks, midi)], sorted; loop: the tick the song returns to at `end`. A note is cut `gap` ticks short when
    the same one follows at once, so both are heard. -> bytes for address `base` ($A000-$BFFF)"""
    tokens, t, at = [], 0, None
    def add(k, n):
        while n > 250: tokens.append((k, 240)); n -= 240
        if n: tokens.append((k, n))
    line = [x for x in line if x[0] < end]
    for i, (s, n, k) in enumerate(line):
        assert LOW <= k <= KICK and s >= t and (k == KICK or k in TUNED), (s, n, k, t)
        nxt = line[i + 1] if i + 1 < len(line) else (end, 0, None); n = min(n, nxt[0] - s)
        if s < loop < s + n: line[i:i + 1] = [(s, loop - s, k), (loop, s + n - loop, k)]; nxt = line[i + 1]; n = loop - s
        if nxt[2] == k and s + n == nxt[0] and n > gap + 2: n -= gap
        if t < loop <= s: add(0, loop - t); t = loop; at = len(tokens)
        if s - t == 1 and tokens and t != at: tokens[-1] = (tokens[-1][0], tokens[-1][1] + 1); t = s      # no rests of one tick
        if s > t: add(0, s - t)
        if s == loop and at is None: at = len(tokens)
        add(k, n); t = s + n
    if t < loop: add(0, loop - t); t = loop; at = len(tokens)
    if t < end: add(0, end - t)
    if loop == 0: at = 0
    assert at is not None and sum(n for _, n in tokens) == end and sum(n for _, n in tokens[:at]) == loop
    assert min(n for _, n in tokens) >= 2, "a note or rest of one tick"
    main, subs = pack(tokens, at); size = sum(0 if x == "LOOP" else 3 if x[0] == "call" else 2 for x in main) + 3; where = []; a = base + size
    for s in subs: where.append(a); a += 2 * len(s) + 1
    out = b""; back = base
    for x in main:
        if x == "LOOP": back = base + len(out)
        elif x[0] == "call": out += bytes((0xFE, where[x[1]] & 255, where[x[1]] >> 8))
        else: out += bytes(x)
    out += bytes((0xFF, back & 255, back >> 8))
    for s in subs: out += b"".join(bytes(x) for x in s) + b"\xFD"
    assert a == base + len(out) and a <= 0xC000 and list(decode(out, base, 2 * len(tokens))) == (tokens + tokens[at:] * 9)[:2 * len(tokens)]
    return out

def decode(b, base, count):
    p, ret = 0, 0
    while count:
        if b[p] >= 0xFD:
            t = b[p + 1] + b[p + 2] * 256 - base if b[p] > 0xFD else ret
            if b[p] == 0xFE: ret = p + 3
            p = t; continue
        yield b[p], b[p + 1]; p += 2; count -= 1

def kick():
    """177 bytes at the fastest rate (43 ms): a sine falling from 190 to 48 Hz that fades out, ending where it starts"""
    n = 8 * 177; x = lv = 0; bits = []
    for i in range(n):
        q = i / n; x += 2 * math.pi * (48 + 142 * math.exp(-6 * q)) / (CPU / RATES[15]); t = 48 * (1 - q) ** 1.3 * math.sin(x)
        b = 1 if t > lv else 0
        if abs(lv + (2 if b else -2)) > 2 * (n - i - 1): b = 0 if lv > 0 else 1
        lv += 2 if b else -2; bits.append(b); assert 1 < LEVEL + lv < 126
    assert lv == 0
    return bytes(sum(bits[i + j] << j for j in range(8)) for i in range(0, n, 8))

def emit(name, header, bank, base, line, end, loop, gap=2):
    """-> asm lines: the stream, and defines BASS_<NAME>_{HL,HH,BANK,LO,HI} for its row in Bass_Songs (hack/dmc_bass.asm).
    header: the song's header address (what Running_Init sees in $C1/$C2)."""
    b = stream(line, end, loop, base, gap); print(f"bass {name}: {len(line)} notes, {len(b)} bytes at ${bank:02X}:${base:04X}-${base + len(b) - 1:04X}")
    L = [f"define BASS_{name}_{k} ${v:02X}" for k, v in (("HL", header & 255), ("HH", header >> 8), ("BANK", bank), ("LO", base & 255), ("HI", base >> 8))]
    L += [f"bank ${bank:02X}", f"org ${base:04X}"]
    return L + ["  db " + ",".join(f"${v:02X}" for v in b[i:i + 16]) for i in range(0, len(b), 16)]

def main():
    assert f"define BASS_LEVEL ${LEVEL:02X} " in open("hack/dmc_bass.asm").read(), "hack/dmc_bass.asm: BASS_LEVEL"
    N = notes(); P = pad(); at = {}; a = BASE; L = ["; generated by tools/dmc_bass.py - do not edit", "bank $3F", f"org ${BASE:04X}"]
    db = lambda raw: L.extend("  db " + ",".join(f"${v:02X}" for v in raw[i:i + 16]) for i in range(0, len(raw), 16))
    size = []
    for c in [(*q, FUND) for q in LOOPS] + [(*q, z) for z in PAD_SIZE for q in PAD_LOOPS]:
        w, f = sample(*c, c[2] != FUND); size.append(round(f, 1)); at[c] = a; w += bytes(-len(w) % 64); db(w); a += len(w)
    assert a <= LIMIT, hex(a)
    L.append(f"org ${KICK_AT:04X}"); db(kick())
    row = [(0x40 | N[k][1], at[(*N[k][2], FUND)], N[k][2][0]) for k in N] + [(15, KICK_AT, 11)] + [(0x40 | i, at[(*q, z)], q[0]) for k, (i, q, _) in P.items() for z in PAD_SIZE]
    L += ["bank $1E", f"org ${TABLES:04X}"]
    for name, v in (("Rate", [x[0] for x in row]), ("Addr", [(x[1] - 0xC000) // 64 for x in row]), ("Len", [x[2] for x in row])): L.append(f"Bass_{name}:"); db(v)
    L += ["  warnpc $9778", "bank $3F", f"org ${LIMIT:04X}"]
    OUT.write_text("\n".join(L) + "\n")
    print(f"{OUT}: samples ${BASE:04X}-${a - 1:04X}, sizes {size}, worst bass note {max(abs(N[k][0]) for k in TUNED):.1f} cents, untuned {sorted(set(N) - TUNED)}, pad notes {list(P)} within {max(abs(e[2]) for e in P.values()):.0f}")

if __name__ == "__main__": main()
