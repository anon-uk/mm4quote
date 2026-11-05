"""Doc Robot's boss theme: the user's Flower Man NSF (Daku, 2026) arranged for MM4's driver.
FLOWER_MAN_NSF supplies the untracked source; the generated data is kept otherwise.
The source plays at 64 Hz on 2A03 + MMC5 + N163 (+ DPCM drum samples). MM4's driver has
four channels: the two 2A03 pulses (lead / counter-line), the 2A03 triangle (bass) and the
noise (drums) are kept; the quiet MMC5 pulse pads, the N163 bass double and the DPCM drum
samples are omitted. One step = 1/4 of the source's 23.5-frame beat (5.875 source frames),
sampled where the step's notes have settled; MM4 tempo set to the same real time.
Output: hack/gen/music_flower_man.asm. The song (header + four channels) is addressed at
$E000-$FFFF in bank FLOWER_BANK, read by hack/music_ste.asm's Flower_Check while $60B3 = 2
($C000-$DFFF stays MM4's bank $1D: sound effects live there). Running_Init sets that flag,
and points the driver at FLOWER_HEADER, when stage 7 starts the shared boss theme
(track $11's header). Size budget 8 KB: two pulse volumes, one duty per pulse, drums on
MM4's decaying instrument $01.
    FLOWER_MAN_NSF=.../Flower_Man.nsf python3 -I tools/flower_man.py
"""
import sys, os, math, json, hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nsf, running_sky
from strike_the_earth import encode_channel

OUT = Path("hack/gen/music_flower_man.asm")
FLOWER_BANK = 0x43                 # all zero in the ROM, no references (checked 2026-11-05)
BASE = 0xE000

class Player(running_sky.Player):
    """running_sky's N163 player plus MMC5: pulses $5000-$5007 (ignored for the
    arrangement), the $5205/$5206 multiplier and ExRAM $5C00-$5FF5 (the driver keeps data there)"""
    def __init__(s, n):
        super().__init__(n); s.mul = [0, 0]; s.ex = bytearray(0x400)
    def wr(s, a, v):
        a &= 0xFFFF
        if 0x5000 <= a <= 0x5017: return
        if a in (0x5205, 0x5206): s.mul[a - 0x5205] = v; return
        if 0x5C00 <= a < 0x5FF8: s.ex[a - 0x5C00] = v; return
        super().wr(a, v)
    def rd(s, a):
        a &= 0xFFFF
        if a == 0x5205: return (s.mul[0] * s.mul[1]) & 255
        if a == 0x5206: return (s.mul[0] * s.mul[1]) >> 8
        if 0x5C00 <= a < 0x5FF8: return s.ex[a - 0x5C00]
        return super().rd(a)

def sample(path, frames):
    n = nsf.NSF(path); assert n.expansion == 0x18 and n.songs == 1, (n.expansion, n.songs)
    c = Player(n); c.a = 0; c.x = 0; c.call(n.init, limit=5000000)
    writes = []
    for f in range(frames):
        i = len(c.apu); c.call(n.play, limit=2000000)
        writes.append(([(a, v) for _, a, v in c.apu[i:]], []))
    return n, nsf.channel_states(writes)

def midi(v): return round(69 + 12 * math.log2(v[0] / 440)) if v[0] > 0 and v[1] else 0

def main():
    src = os.environ.get("FLOWER_MAN_NSF")
    if not src:
        if not OUT.exists(): raise SystemExit("Set FLOWER_MAN_NSF to the supplied Flower_Man.nsf")
        print("Flower Man: retaining generated arrangement"); return
    import pickle
    cache = Path("build/flower-man/states.pkl")
    digest = hashlib.sha256(Path(src).read_bytes()).hexdigest()
    if cache.exists() and pickle.loads(cache.read_bytes())[0] == digest:
        _, speed, states = pickle.loads(cache.read_bytes())
    else:
        n, states = sample(src, 12000); speed = n.speed
        cache.parent.mkdir(parents=True, exist_ok=True); cache.write_bytes(pickle.dumps((digest, speed, states)))
    # step length: the source beat alternates 23/24 frames; refine around 5.875 by onset fit
    onsets = [f for f in range(1, len(states)) if midi(states[f]["p1"]) != midi(states[f - 1]["p1"])
              or states[f]["p1"][1] > states[f - 1]["p1"][1] + 2]
    def fit(g):
        best = 0
        for ph in [k * 0.25 for k in range(int(g * 4))]:
            best = max(best, sum(1 for o in onsets if abs(((o - ph) / g) - round((o - ph) / g)) * g < 0.6))
        return best
    grid = max((5.80 + 0.005 * k for k in range(31)), key=fit)
    phase = max([k * 0.25 for k in range(int(grid * 4))], key=lambda ph: sum(1 for o in onsets if abs(((o - ph) / grid) - round((o - ph) / grid)) * grid < 0.6))
    at = lambda k: int(round(phase + k * grid))
    # loop: the first 600-frame window that recurs (97% of frames, pitches of the three
    # tonal channels; volumes and drums vary per pass), then snapped to the step grid
    keys = [tuple(midi(st[c]) for c in ("p1", "p2", "tri")) for st in states]
    span = 600; seen = {}; match = None
    for i in range(len(keys) - span):
        k = tuple(keys[i:i + 24])
        for old in seen.get(k, []):
            if i - old > 800 and sum(x == y for x, y in zip(keys[old:old + span], keys[i:i + span])) >= span * 0.97:
                match = (old, i); break
        if match: break
        seen.setdefault(k, []).append(i)
    assert match, "no repeating section found"
    match = (round((match[0] - phase) / grid), round((match[0] - phase) / grid) + round((match[1] - match[0]) / grid))
    intro, end = match
    print(f"Flower Man: grid {grid:.3f} source frames, phase {phase}, loop steps {intro}..{end}", flush=True)
    tempo = round(6 * 256 / (grid * speed / 1e6 * 60))
    from collections import Counter
    DUTY = {c: Counter(st[c][2] for st in states if st[c][1]).most_common(1)[0][0] for c in ("p1", "p2")}
    styles = {}; blob = []; starts = []; report = {}
    for name, kind in [("p1", "pulse"), ("p2", "pulse"), ("tri", "tri"), ("noise", "noise")]:
        events = []; last = None
        for k in range(end):
            f0 = at(k)
            # the step's settled value: loudest of its frames, later wins ties (not a transient)
            win = [states[f] for f in range(f0, min(at(k + 1), len(states)))] or [states[f0]]
            j = max(range(len(win)), key=lambda q: (win[q][name][1], q)); v = win[j][name]
            pitch = (16 - v[0]) if name == "noise" else midi(v)
            if not v[1] or not pitch: last = None; continue
            if kind == "pulse":
                volume = 12 if v[1] >= 8 else 6         # foreground / echo: two levels (8 KB budget)
                duty = DUTY[name]                       # one duty per pulse (8 KB budget)
                style = (name, volume); styles[style] = (7, volume, 0x18, duty << 6)
            elif kind == "tri":
                style = ("bass",); styles[style] = (6, 0xF0)
            else:
                # one instrument and level per drum pitch (low = kick/snare loud, high = hats soft)
                volume = 9 if pitch <= 8 else 5; style = ("noise", volume); styles[style] = (7, volume)
            current = (pitch, style)
            prev = states[at(k) - 1][name] if k else (0, 0, 0)
            restrike = k > 0 and v[1] > prev[1] + 2
            if events and last == current and not restrike and events[-1][0] + events[-1][1] == k * 6: events[-1][1] += 6
            else: events.append([k * 6, 6, pitch, style])
            last = current
        # noise: instrument $01 (MM4's decaying hit, as Eyes of Flame's snare/hats) ends
        # each hit by itself, so no note-off events are needed
        setup = ([8, 0x11, 6, 0xE0] if kind == "pulse" else [8, 0x01, 6, 0x40] if kind == "noise" else []) + [4, 0] + \
                ([5, tempo >> 8, tempo & 255, 10, 0] if name == "p1" else [8, 0] if name == "tri" else [])
        raw, loop = encode_channel(kind, setup, events, styles, intro=intro, loop=end - intro)
        start = BASE + 9 + len(blob); starts.append(start); encoded = []; skip = False
        for item in raw + [0x16, ("J", loop), 0]:
            if skip: skip = False; continue
            if isinstance(item, tuple):
                target = start + item[1]; encoded.extend([target >> 8, target & 255]); skip = True
            else: encoded.append(item)
        blob += encoded; report[name] = (len(events), len(encoded))
    song = bytes([0] + [b for a in starts for b in (a >> 8, a & 255)]) + bytes(blob)
    assert len(song) <= 0x2000, (len(song), report)
    rom = Path("build/vanilla.nes").read_bytes()[16:]
    boss = rom[0x1E * 8192 + 0xA43 + 0x11 * 2] << 8 | rom[0x1E * 8192 + 0xA44 + 0x11 * 2]   # track $11's header
    L = ["; generated from the untracked Flower Man NSF by tools/flower_man.py - do not edit",
         f"define FLOWER_BANK ${FLOWER_BANK:02X}",
         f"define FLOWER_HEADER_HI ${BASE >> 8:02X}", f"define FLOWER_HEADER_LO ${BASE & 255:02X}",
         f"define BOSS_HEADER_HI ${boss >> 8:02X}", f"define BOSS_HEADER_LO ${boss & 255:02X}"]
    def db(raw):
        for i in range(0, len(raw), 16): L.append("  db " + ",".join(f"${v:02X}" for v in raw[i:i + 16]))
    L += [f"bank ${FLOWER_BANK:02X}", "org $A000"]; db(song)
    OUT.write_text("\n".join(L) + "\n")
    Path("build/flower-man").mkdir(parents=True, exist_ok=True)
    Path("build/flower-man/arrangement.json").write_text(json.dumps(dict(
        source_sha256=hashlib.sha256(Path(src).read_bytes()).hexdigest(), grid=grid, phase=phase,
        intro_steps=intro, loop_end_steps=end, tempo=tempo, bytes=len(song), events=report), indent=2))
    print("Flower Man:", len(song), "bytes, tempo", hex(tempo), "events", report)

if __name__ == "__main__":
    main()
