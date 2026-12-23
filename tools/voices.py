"""Writes a source song's parts onto MM4's pulses and triangle (used by on_to_grasstown.py and eyes_of_flame.py; the bass goes to
the fifth channel, tools/dmc_bass.py). Times are driver ticks (6 per sixteenth), keys are MIDI notes as they sound.
Styles (the digit is the duty): g = level, p = struck (falls to 3/4, then holds), l = struck, with a gentle vibrato and a tail, h = the same without vibrato."""
import math
import music
import straight_ahead as SA
from straight_ahead import pulse
from mmz3_boss import per, reg

PULSE = {**{f"{n}{d}": pulse(i, 15, d) for n, i in (("g", 0x3A), ("p", 0x0D), ("l", 0x0C), ("h", 0x1C)) for d in range(4)}}
TRI = {"t": (6, 0xF0, 0x0C, 0), "ts": (6, 0xB0, 0x0C, 0)}

class Voices:
    def __init__(self): self.ev = {"p1": [], "p2": [], "tri": []}
    def put(self, ch, t, n, k, style, vol=15, heard=None, tie=False):
        """heard: a pitch reached by detuning the note written as k. High notes are tuned: the driver's own are up to 29 cents flat"""
        w = k + 12 * (ch == "tri")                      # the triangle sounds an octave below the note the driver plays
        if heard is None and w > 74 and 1200 * math.log2((reg(w) + 1) / per(w)) > 6: heard = k
        if heard is not None:
            h = heard + w - k; d = round(per(h) - 1 - reg(w)) if w > 70 else round(per(h) - per(w)); assert abs(d) < 128, (k, heard, d)
        self.ev[ch].append((t, n, k, style + (f"^{max(2, min(15, round(vol))) - 15}" if ch != "tri" else "") + (f"@{heard}@{d}" if heard is not None else "") + ("~" if tie else "")))
    def sing(self, ch, t, n, k, v, duty=(2, 1)):
        """a melody note; one of a quarter or more starts with a brighter sixteenth. Vibrato is too wide for short notes above G5"""
        i = "h" if k > 79 and n < 48 else "l"
        c = 0 if n < 24 or duty[0] == duty[1] else 6 if n % 12 or n == 24 else 12
        if c: self.put(ch, t, c, k, f"{i}{duty[0]}", v, tie=True)
        self.put(ch, t + c, n - c, k, f"{i}{duty[1]}", v)
    def turns(self, ch, t, n, keys, v=15, style="t"):
        """two notes in one channel: they take turns every 3 ticks (2-3 frames) inside one tied note"""
        p = lambda k: per(k + 12 * (ch == "tri")); far = lambda m: max(abs(p(k) - p(m)) for k in keys)
        root = min(range(min(keys), max(keys) + 1), key=lambda m: (far(m) > 120, m not in keys, far(m))); assert n % 3 == 0
        for i in range(n // 3): self.put(ch, t + 3 * i, 3, root, style, v - min(3, i), keys[i % len(keys)], i < n // 3 - 1)
    def parts(self, end):
        """-> {channel: events}: sorted, each cut where the next one starts"""
        out = {}
        for ch, e in self.ev.items():
            e = sorted(e, key=lambda x: x[0]); at = [x[0] for x in e] + [end]; assert len(set(at)) == len(at), (ch, [a for a, b in zip(at, at[1:]) if a == b][:9])
            out[ch] = [(t, min(n, at[i + 1] - t), k, st if t + n >= at[i + 1] else st.rstrip("~")) for i, (t, n, k, st) in enumerate(e)]
        return out

def drums(hits, end, step=6):
    """hits: {sixteenth: [(rank, pitch, style, volume)]}: the noise channel plays the two most important; two at once share the step in halves"""
    out = []; at = sorted(hits)
    for s, nxt in zip(at, at[1:] + [end]):
        h = sorted(hits[s])[:2]; n = (nxt - s) * step; half = step // 2
        for i, (_, k, st, v) in enumerate(h): out.append((s * step + i * half, half if i + 1 < len(h) else n - i * half, k, f"{st}^{v}"))
    return out

def pack(ev, kind, styles, a, b, setup, unit):
    """events between ticks a and b -> bytes with ('J', offset), 0 for addresses. Repeats are written once: the driver has four loop
    counters ($0E-$11) and can leave a loop part way on its last pass ($12-$15), so bars that differ only at the end share a body."""
    held = lambda t: any(e[0] < t < e[0] + e[1] or t == e[0] + e[1] and e[3].endswith("~") for e in ev)
    cuts = [a] + [t for t in range(a + unit, b, unit) if not held(t)] + [b]; U = list(zip(cuts, cuts[1:])); n = len(U)
    state = lambda c: (c.style, c.oct, dict(c.cur or {}), c.tied)
    def fresh(c): c.style = c.oct = c.cur = None
    def new(): c = SA.Channel(kind); fresh(c); return c
    def one(u): c = new(); music.encode_events(c, ev, *u, styles); return bytes(c.b)
    F = [one(u) for u in U]; run = new(); C = []
    for u in U: m = len(run.b); music.encode_events(run, ev, *u, styles); C.append(len(run.b) - m)
    same = [[0] * (n + 1) for _ in range(n + 1)]        # same[i][j]: how many units from i equal those from j
    for i in range(n - 1, -1, -1):
        for j in range(n - 1, i, -1): same[i][j] = same[i + 1][j + 1] + 1 if F[i] == F[j] else 0
    memo = {}
    def best(i, j, deep, first):
        """-> (bytes, plan) for units i..j; first: nothing is known about the channel's settings"""
        key = i, j, deep, first
        if key in memo: return memo[key]
        at = {j: (0, None)}
        for p in range(j - 1, i - 1, -1):
            f = first and p == i; c = (len(F[p]) if f else C[p]) + at[p + 1][0]; x = (c, (p, None, at[p + 1][1]))
            for g in range(1, (j - p) // 2 + 1 if deep else 1):
                m = min(same[p][p + g], j - p - g)
                if m < g: 
                    if m < 1: continue
                    ks = [(1, m)]                       # the body, then its first m units again
                else: k, r = divmod(m + g, g); ks = [(k, 0)] + ([(k, r)] if r else [])
                for k, r in ks:
                    if r: h = best(p, p + r, deep - 1, True); t = best(p + r, p + g, deep - 1, False); body = h[0] + t[0] + 8; plan = (h[1], t[1])
                    else: h = best(p, p + g, deep - 1, True); body = h[0] + 4; plan = (h[1], None)
                    q = p + g * k + r; c = body + at[q][0]
                    if c < x[0]: x = (c, (p, (plan, k - 1 + (r > 0), deep - 1), at[q][1]))
            for g in range((j - p) // 2 + 1, j - p if deep else 0):      # longer bodies whose start returns
                m = min(same[p][p + g], j - p - g)
                if m < 1: continue
                h = best(p, p + m, deep - 1, True); t = best(p + m, p + g, deep - 1, False); c = h[0] + t[0] + 8 + at[p + g + m][0]
                if c < x[0]: x = (c, (p, ((h[1], t[1]), 1, deep - 1), at[p + g + m][1]))
            at[p] = x
        memo[key] = at[i]; return at[i]
    out = new(); out.cmd(*setup)
    def write(plan):
        while plan:
            p, loop, plan = plan
            if not loop: music.encode_events(out, ev, *U[p], styles); continue
            (h, t), more, lv = loop; fresh(out); top = len(out.b); write(h)
            if t:
                hole = len(out.b) + 2; out.cmd(0x12 + lv, 0, 0, 0); keep = state(out); write(t); out.cmd(0x0E + lv, more, ("J", top), 0)
                out.b[hole] = ("J", len(out.b)); out.style, out.oct, out.cur, out.tied = keep
            else: out.cmd(0x0E + lv, more, ("J", top), 0)
    write(best(0, n, 4, True)[1]); return out.b

def encode(label, parts, noise, base, room, tempo, intro, loop, unit=48, T=6, more={}):
    """-> (song bytes, channel starts); intro and loop in sixteenths of T ticks; more: styles beside PULSE and TRI"""
    styles = {**PULSE, **TRI, **more, **noise}; blob = []; starts = []
    for st in {e[3] for ev in parts.values() for e in ev}: styles[st] = SA.style(styles, st)
    music.DIFF_STYLES = True
    for name, ev in parts.items():
        kind = name if name in ("tri", "noise") else "pulse"; start = base + len(blob); starts.append(start)
        raw = pack(ev, kind, styles, 0, intro * T, [4, 0] + ([5, tempo >> 8, tempo & 255, 10, 0] if name == "p1" else [8, 0] if kind == "tri" else []), unit) if intro else []
        at = len(raw); raw += [("J", x[1] + at) if isinstance(x, tuple) else x for x in pack(ev, kind, styles, intro * T, (intro + loop) * T, [], unit)] + [0x16, ("J", at), 0]
        it = iter(raw)
        for x in it:
            if isinstance(x, tuple): blob += [(start + x[1]) >> 8, (start + x[1]) & 255]; next(it)
            else: blob.append(x)
        print(f"{label} {name}: {len(ev)} notes, {base + len(blob) - start} bytes")
    music.DIFF_STYLES = False
    assert len(blob) <= room, f"{label}: {len(blob)} bytes of {room}"
    return blob, starts
