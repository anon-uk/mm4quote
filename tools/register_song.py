"""Register songs: a song as the sound chip's own register values, frame by frame, for hack/register_song.asm.
Each of the five channels has a stream of events; an event sets registers and says how many frames it lasts:
  mask << 5 | frames (1-31), then the registers of the mask (bit 5 volume/note, bit 6 period, bit 7 period's high bits)
  $00 n lo hi   play the n events (or runs like this one, up to DEPTH deep) at that address, then go on here
  $00 $00 lo hi go on at that address (the loop)
The sample channel's only register is the bass note (tools/dmc_bass.py), 0 = rest."""
DEPTH = 4
NAMES = ("p1", "p2", "tri", "noise", "bass")

def events(states, loop):
    """[state per frame] -> [bytes per event], and the index of the event at frame `loop`"""
    ev, at, p, g = [], None, [None] * len(states[0]), 0; n = len(states)
    while g < n:
        s = states[g]; e = g + 1
        while e < n and states[e] == s and e != loop and e - g < 31: e += 1
        if g == loop: at = len(ev); p = [None] * len(s)                # the loop is entered from two places
        m = [i for i, (a, b) in enumerate(zip(s, p)) if a != b]
        ev.append(bytes([sum(32 << i for i in m) | e - g] + [s[i] for i in m])); p = list(s); g = e
    return ev, at

def pack(ev, loop):
    """-> tokens: event bytes, or ("run", n, index of the first of n tokens played again); runs may hold runs, DEPTH deep"""
    ids = {}; E = [ids.setdefault(e, len(ids)) for e in ev]; cost = [0]
    for e in ev: cost.append(cost[-1] + len(e))
    out, span, deep, seen, i = [], [], [], {}, 0        # span: (first event, count) of each token
    def longest(i):
        best = (0, 0, None, 0)
        for j in seen.get(tuple(E[i:i + 2]), ()):
            n = t = d = 0
            while j + t < len(out) and t < 255:
                s, c = span[j + t]
                if c == 0 or deep[j + t] >= DEPTH or i + n + c > len(ev) or i < loop < i + n + c or E[s:s + c] != E[i + n:i + n + c]: break
                n += c; t += 1; d = max(d, deep[j + t - 1])
            b = cost[i + n] - cost[i] - 4
            if b > best[0]: best = (b, n, ("run", t, j), d + 1)
        return best
    def put(tok, n, d):
        out.append(tok); span.append((i, n)); deep.append(d); seen.setdefault(tuple(E[i:i + 2]), []).append(len(out) - 1)
    while i < len(ev):
        if i == loop: out.append("LOOP"); span.append((i, 0)); deep.append(0)
        b, n, tok, d = longest(i)
        if b > 0 and i + 1 < len(ev) and i + 1 != loop and longest(i + 1)[0] > b + len(ev[i]): b = 0      # a longer run starts one later
        if b > 0: put(tok, n, d); i += n
        else: put(ev[i], 1, 0); i += 1
    return out

def layout(tok, base):
    at, a = [], base
    for x in tok: at.append(a); a += 0 if x == "LOOP" else 4 if isinstance(x, tuple) else len(x)
    b = b"".join(b"" if x == "LOOP" else bytes((0, x[1], at[x[2]] & 255, at[x[2]] >> 8)) if isinstance(x, tuple) else x for x in tok)
    l = at[tok.index("LOOP")]; return b + bytes((0, 0, l & 255, l >> 8))

def decode(b, base, frames, width, start=None):
    p, stack, r, out = (start or base) - base, [], [0] * width, []
    def done():
        nonlocal p
        while stack:
            stack[-1][0] -= 1
            if stack[-1][0]: return
            p = stack.pop()[1]
    while len(out) < frames:
        while b[p] == 0:
            t = b[p + 2] + b[p + 3] * 256 - base
            if b[p + 1]: stack.append([b[p + 1], p + 4]); assert len(stack) <= DEPTH
            else: assert not stack
            p = t
        h = b[p]; p += 1
        for i in range(3):
            if h & 32 << i: r[i] = b[p]; p += 1
        out += [tuple(r)] * (h & 31); done()
    return out[:frames]

def emit(name, header, ch, loop, places):
    """ch: {name: [state per frame]}; places: [(bank, address, room)] in the $A000 window. -> asm lines and the song's row"""
    size, blobs = {}, {}
    for n in NAMES: ev, at = events(ch[n], loop); blobs[n] = pack(ev, at); size[n] = len(layout(blobs[n], 0xA000))
    room = [list(p) for p in places]; where = {}
    for n in sorted(NAMES, key=lambda n: -size[n]):
        p = min((p for p in room if p[2] >= size[n]), key=lambda p: p[2], default=None); assert p, ("no room", n, size, room)
        where[n] = (p[0], p[1]); p[1] += size[n]; p[2] -= size[n]
    L = [f"define SONG_{name}_HL ${header & 255:02X}", f"define SONG_{name}_HH ${header >> 8:02X}"]; total = len(ch["p1"])
    for n in NAMES:
        bank, a = where[n]; b = layout(blobs[n], a); w = len(ch[n][0]); s = ch[n]
        assert decode(b, a, total * 3 - 2 * loop, w) == s + s[loop:] * 2, n
        L += [f"define SONG_{name}_{n}_BANK ${bank:02X}", f"define SONG_{name}_{n}_LO ${a & 255:02X}", f"define SONG_{name}_{n}_HI ${a >> 8:02X}", f"bank ${bank:02X}", f"org ${a:04X}"]
        L += ["  db " + ",".join(f"${v:02X}" for v in b[i:i + 16]) for i in range(0, len(b), 16)]
        print(f"{name} {n}: {len(b)} bytes at ${bank:02X}:${a:04X}")
    print(f"{name}: {sum(size.values())} bytes"); return L
