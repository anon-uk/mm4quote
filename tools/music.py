# Music tools: Cave Story Organya (.org) reader, MM4 (Capcom) music decoder/encoder.
import struct, sys

# ---------------------------------------------------------------- Organya ---
def read_org(path):
    d = open(path, "rb").read()
    assert d[:6] in (b"Org-02", b"Org-03"), d[:6]
    wait, bpm_beats, bpm_steps, loop_start, loop_end = struct.unpack_from("<HBBii", d, 6)
    tracks, off = [], 18
    for i in range(16):
        freq, wave, pipi, n = struct.unpack_from("<HBBH", d, off)
        tracks.append(dict(freq=freq, wave=wave, pipi=pipi, n=n, drum=i >= 8))
        off += 6
    for t in tracks:
        n = t["n"]
        pos = struct.unpack_from("<%dI" % n, d, off); off += 4 * n
        key = d[off:off + n]; off += n
        ln = d[off:off + n]; off += n
        vol = d[off:off + n]; off += n
        pan = d[off:off + n]; off += n
        t["events"] = [dict(pos=pos[i], key=key[i], len=ln[i], vol=vol[i], pan=pan[i]) for i in range(n)]
    return dict(wait=wait, beats=bpm_beats, steps=bpm_steps, loop=(loop_start, loop_end), tracks=tracks)

def org_notes(track):
    """Organya events -> [(start, length, key, vol)]; key/vol 255 = 'unchanged'."""
    notes, cur_vol = [], 200
    for e in track["events"]:
        if e["vol"] != 255:
            cur_vol = e["vol"]
        if e["key"] != 255:
            notes.append([e["pos"], e["len"], e["key"], cur_vol])
        elif notes and e["vol"] != 255 and e["pos"] < notes[-1][0] + notes[-1][1]:
            pass                                    # volume change mid-note: ignored
    return notes

# ---------------------------------------------------------- MM4 decoder ---
ROM = None
def _rd(cpu):
    if cpu < 0xA000: return ROM[0x1E * 0x2000 + cpu - 0x8000]
    if cpu < 0xC000: return ROM[0x1F * 0x2000 + cpu - 0xA000]
    return ROM[0x1D * 0x2000 + cpu - 0xC000]
PARAMS = {i: 1 for i in range(0x04, 0x19)}
PARAMS.update({0x05: 2, 0x0E: 3, 0x0F: 3, 0x10: 3, 0x11: 3, 0x12: 3, 0x13: 3, 0x14: 3, 0x15: 3, 0x16: 2, 0x17: 0})
NAMES = {0: "triplet", 1: "tie", 2: "dot", 3: "oct+", 4: "flags", 5: "tempo", 6: "gate", 7: "vol", 8: "inst", 9: "octave",
         0xA: "gtrans", 0xB: "trans", 0xC: "detune", 0xD: "vibrato", 0x16: "jump", 0x17: "end", 0x18: "duty?"}
def decode_channel(addr, limit=400):
    out, seen = [], set()
    for _ in range(limit):
        if addr in seen: break
        seen.add(addr)
        b = _rd(addr)
        if b >= 0x20:
            out.append((addr, f"note len{b >> 5} p{b & 0x1F}"))
            addr += 1
            continue
        n = PARAMS.get(b, 0)
        args = [_rd(addr + 1 + i) for i in range(n)]
        name = NAMES.get(b, f"loop{b - 0xE}" if 0x0E <= b <= 0x11 else f"break{b - 0x12}" if 0x12 <= b <= 0x15 else f"cmd{b:02X}")
        out.append((addr, f"{name} " + " ".join(f"{a:02X}" for a in args)))
        addr += 1 + n
        if b in (0x16, 0x17):
            break
    return out

if __name__ == "__main__":
    ROM = open("build/vanilla.nes", "rb").read()[16:]
    if sys.argv[1] == "mm4":
        tid = int(sys.argv[2], 16)
        hi, lo = _rd(0x8A43 + 2 * tid), _rd(0x8A44 + 2 * tid)
        p = hi << 8 | lo
        print(f"track {tid:02X} @ {p:04X} type {_rd(p)}")
        for ch in range(4):
            cp = _rd(p + 1 + 2 * ch) << 8 | _rd(p + 2 + 2 * ch)
            ev = decode_channel(cp)
            print(f"  ch{ch} @{cp:04X}: " + " | ".join(e for _, e in ev[:40]))
    elif sys.argv[1] == "org":
        o = read_org(sys.argv[2])
        print(f"wait {o['wait']} ms/step, {o['beats']}/{o['steps']}, loop {o['loop']}")
        for i, t in enumerate(o["tracks"]):
            if t["n"]:
                ns = org_notes(t)
                keys = [k for _, _, k, _ in ns]
                print(f"  track {i} {'drum' if t['drum'] else 'mel '} wave {t['wave']:3d} events {t['n']:4d} notes {len(ns):4d} "
                      f"keys {min(keys) if keys else '-'}-{max(keys) if keys else '-'} span {ns[0][0] if ns else 0}-{ns[-1][0] + ns[-1][1] if ns else 0}")

# ------------------------------------------------------------ MM4 encoder ---
TICKS = [3, 6, 12, 24, 48, 96, 192]                   # note length codes 1..7
# the driver's per-channel timer is one byte: no single piece may exceed 255 ticks
SHAPES = sorted([(t, i + 1, False) for i, t in enumerate(TICKS)] +
                [(t * 3 // 2, i + 1, True) for i, t in enumerate(TICKS) if 6 <= t and t * 3 // 2 <= 255], reverse=True)

def split_ticks(n):
    """ticks -> [(code, dotted)] largest first"""
    out = []
    while n > 0:
        for t, code, dot in SHAPES:
            if t <= n:
                out.append((code, dot)); n -= t; break
        else:
            raise ValueError(n)
    return out

class Channel:
    def __init__(self, kind):
        self.kind, self.b, self.oct = kind, [], None
    def cmd(self, *bs): self.b += list(bs)
    def note(self, pitch, ticks):
        """pitch = driver p (1-31) or 0 = rest; ties pieces of one note together"""
        parts = split_ticks(ticks)
        tie = pitch and len(parts) > 1
        if tie: self.cmd(0x01)                           # tie on
        for i, (code, dot) in enumerate(parts):
            if tie and i == len(parts) - 1: self.cmd(0x01)  # tie off before the last piece
            if dot: self.cmd(0x02)
            self.cmd(code << 5 | pitch)
    def midi(self, m, ticks):
        base = 23 if self.kind == "pulse" else 11
        if self.oct is not None and 1 <= m - base - 12 * self.oct <= 31:
            o = self.oct
        else:
            o = max(0, min(7, (m - base - 6) // 12))
            if self.oct != o: self.cmd(0x09, o); self.oct = o
        p = m - base - 12 * o
        assert 1 <= p <= 31, (m, o, p)
        self.note(p, ticks)

def events_in(notes, a, b):
    """clip [(start,len,key,..)] to [a,b) as (start,len,key)"""
    out = []
    for s, l, k, *_ in notes:
        e = s + l
        if e <= a or s >= b: continue
        out.append((max(s, a), min(e, b) - max(s, a), k))
    return out

def encode_part(ch, notes, a, b, to_pitch, step_ticks):
    """write notes between steps a and b, rests in gaps (monophonic: later note cuts earlier)"""
    pos = a
    evs = sorted(events_in(notes, a, b))
    for i, (s, l, k) in enumerate(evs):
        if i + 1 < len(evs): l = min(l, evs[i + 1][0] - s)
        if l <= 0: continue
        if s > pos: ch.note(0, (s - pos) * step_ticks)
        to_pitch(ch, k, l * step_ticks)
        pos = s + l
    if pos < b: ch.note(0, (b - pos) * step_ticks)

def encode_song(org, base_addr, arrangement):
    """-> (bytes, [channel start addresses]) laid out from base_addr; each channel:
    setup, intro (steps 0..loop_start), loop body, jump to loop body."""
    ls, le = org["loop"]
    step_ticks = 6
    chans, starts, blob = [], [], []
    for spec in arrangement:
        ch = Channel(spec["kind"])
        ch.cmd(*spec["setup"])
        def put(c, k, t, spec=spec):
            if spec["kind"] == "noise": c.note(spec["drum"](k), t)
            else: c.midi(k + 24 + spec.get("transpose", 0), t)
        intro_notes, loop_notes = spec["notes"], spec["notes"]
        if ls > 0: encode_part(ch, intro_notes, 0, ls, put, step_ticks)
        loop_at = len(ch.b)
        ch.oct_at_loop = ch.oct
        ch.cmd(0x09, ch.oct) if ch.oct is not None else None   # re-state octave at the loop point
        loop_at_cmd = loop_at
        encode_part(ch, loop_notes, ls, le, put, step_ticks)
        chans.append((ch, loop_at_cmd))
    addr = base_addr
    for ch, loop_at in chans:
        starts.append(addr)
        target = addr + loop_at
        data = ch.b + [0x16, target >> 8, target & 0xFF]
        blob += data
        addr += len(data)
    return bytes(blob), starts

def drums_merge(org, mapping):
    """merge drum tracks into one monophonic list; mapping: track -> (priority, driver pitch)"""
    hits = {}
    for t, (prio, p) in mapping.items():
        for s, l, k, v in org_notes(org["tracks"][t]):
            if s not in hits or hits[s][0] > prio:
                hits[s] = (prio, p)
    starts = sorted(hits)
    return [(s, (starts[i + 1] if i + 1 < len(starts) else s + 4) - s, hits[s][1], 0) for i, s in enumerate(starts)]

# ------------------------------------------------- tick-level arrangement ---
# An arranged channel is a list of events (start_tick, ticks, midi or None, style).
# A style is a tuple of setup commands (instrument, volume, duty, gate, ...) that is
# emitted whenever it differs from the previous note's.
DIFF_STYLES = False      # tools/mm11_boss.py: emit only changed style commands
def encode_events(ch, events, a_tick, b_tick, styles):
    pos = a_tick
    evs = sorted(e for e in events if a_tick <= e[0] < b_tick)
    for i, (s, t, m, style) in enumerate(evs):
        if i + 1 < len(evs): t = min(t, evs[i + 1][0] - s)
        t = min(t, b_tick - s)
        if t <= 0: continue
        if s > pos: ch.note(0, s - pos)
        if style != ch.style:
            if DIFF_STYLES:          # only the commands whose value changes (op, value pairs)
                cur = getattr(ch, "cur", None)
                if cur is None: cur = ch.cur = {}
                cs = styles[style]
                for i in range(0, len(cs), 2):
                    if cur.get(cs[i]) != cs[i + 1]:
                        ch.cmd(cs[i], cs[i + 1]); cur[cs[i]] = cs[i + 1]
            else:
                ch.cmd(*styles[style])
            ch.style = style
        if m is None: ch.note(0, t)
        elif ch.kind == "noise": ch.note(m, t)
        else: ch.midi(m, t)
        pos = s + t
    if pos < b_tick: ch.note(0, b_tick - pos)

def encode_arranged(org, base_addr, chans, styles, step_ticks=6):
    """chans: [dict(kind, setup, events)] -> (bytes, starts); intro then loop with jump back"""
    ls, le = org["loop"]
    built = []
    for spec in chans:
        ch = Channel(spec["kind"]); ch.style = None
        ch.cmd(*spec["setup"])
        encode_events(ch, spec["events"], 0, ls * step_ticks, styles)
        loop_at = len(ch.b)
        if ch.oct is not None: ch.cmd(0x09, ch.oct)
        ch.style = None                     # the loop's first note re-sends its style (2nd pass arrives from the loop end)
        encode_events(ch, spec["events"], ls * step_ticks, le * step_ticks, styles)
        built.append((ch, loop_at))
    blob, starts, addr = [], [], base_addr
    for ch, loop_at in built:
        starts.append(addr)
        data = ch.b + [0x16, (addr + loop_at) >> 8, (addr + loop_at) & 0xFF]
        blob += data
        addr += len(data)
    return bytes(blob), starts
