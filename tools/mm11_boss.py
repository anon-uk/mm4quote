"""Boss theme of the eight Robot Master fights (user, 2026-11-07, including Doc Robot): the
user's "MM 11 - Boss Theme [8 bit]" NSF (WeaseL; Capcom 2018) arranged for MM4's driver.
MM11_BOSS_NSF (default build/mm11/MM11_Boss_Theme.nsf, untracked) supplies the source;
without it the generated data is kept. The source is plain 2A03 (two pulses, triangle,
noise, no DPCM), so all four channels map one to one onto MM4's driver: pulse 1 lead,
pulse 2 harmony, triangle bass, noise drums. One step = the source's sixteenth (fitted to
the note onsets, about 5.5 frames), sampled where the step's notes have settled (vibrato,
slides and one-frame pitch flicks are not reproduced); MM4 tempo set to the same real time.
Output: hack/gen/music_mm11_boss.asm. The song (header + four channels) is addressed at
$E000-$FFFF in bank BOSS_BANK, read by hack/music_ste.asm's Boss_Check while $60B3 = 2
($C000-$DFFF stays MM4's bank $1D: sound effects live there). Running_Init sets that flag,
and points the driver at MM11_HEADER, when a Robot Master stage ($22 < 8) starts the shared
boss theme (track $11's header); the fortress bosses keep Eyes of Flame. Size budget 8 KB:
two pulse volumes, one duty per pulse, drums on MM4's decaying instrument $01.
    MM11_BOSS_NSF=.../MM11_-_Boss_Theme_8_bit.nsf python3 -I tools/mm11_boss.py
"""
import sys, os, math, json, hashlib
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nsf
from strike_the_earth import encode_channel
import music

OUT = Path("hack/gen/music_mm11_boss.asm")
SRC = Path(os.environ.get("MM11_BOSS_NSF", "build/mm11/MM11_Boss_Theme.nsf"))
BOSS_BANK = 0x43                   # Flower Man's former bank (zero in the ROM before him, 2026-11-05)
BASE = 0xE000

def sample(path, frames):
    n = nsf.NSF(path); assert n.expansion == 0 and n.songs == 1, (n.expansion, n.songs)
    c = nsf.NSFCPU(n); c.a = 0; c.x = 0; c.call(n.init, limit=5000000)
    writes = []
    for f in range(frames):
        i = len(c.apu); c.call(n.play, limit=2000000)
        writes.append(([(a, v) for _, a, v in c.apu[i:]], []))
    return n, nsf.channel_states(writes)

def midi(v): return round(69 + 12 * math.log2(v[0] / 440)) if v[0] > 0 and v[1] else 0

# Arrangement parameters, chosen by rendering candidates through MM4's own driver and
# scoring them against the source frame by frame (pitch, volume envelope; 2026-11-07,
# user: "refine it further"):
#   SUB      sub-steps per source sixteenth, per channel (2 = 3 driver ticks, ~2.75 frames): fast runs
#            and the triangle's kick sweep survive
#   PULSE    MM4 instrument and gate per pulse (gate $06: how long a note sounds)
#   VOLS     pulse volume levels a note's peak is rounded to
#   TRI      triangle pitch per sub-step: "first" frame (the kick's sweep) or "last" (settled)
#   NOISE    noise volume levels
PARAMS = dict(SUB={"p1": 2, "p2": 2, "tri": 2, "noise": 1},
              PULSE={"p1": (0x1A, 0xF0), "p2": (0x1A, 0xF0)}, VOLS=(15, 12, 9, 6),
              TRI="first", NOISE=(9, 6, 3, 1))
# Scores (MM4 driver render vs source, 1200 frames; pitch agreement / mean volume error):
#   first arrangement ($11, 2 volumes, whole steps): lead 0.79 / 3.8, bass 0.60
#   this one: lead 0.88 / 1.8, harmony 0.81 / 2.5, bass 0.74, drums onsets 0.74 / 2.0.
#   Instrument search over $00-$1F (minus the pitch-swing $04/$0E/$0F/$18): $1A gate $F0 best
#   ($09/$02 within 0.01); $11 among the worst (its pitch movement).

def load_states():
    import pickle
    cache = Path("build/mm11/arr_states.pkl")
    digest = hashlib.sha256(Path(SRC).read_bytes()).hexdigest()
    if cache.exists() and pickle.loads(cache.read_bytes())[0] == digest:
        _, speed, states = pickle.loads(cache.read_bytes())
    else:
        n, states = sample(SRC, 12000); speed = n.speed
        cache.parent.mkdir(parents=True, exist_ok=True); cache.write_bytes(pickle.dumps((digest, speed, states)))
    return speed, states

def analyse(states):
    """-> grid (source frames per sixteenth), phase, intro and loop end (in sixteenths)"""
    onsets = [f for f in range(1, len(states)) if midi(states[f]["p1"]) != midi(states[f - 1]["p1"])
              or states[f]["p1"][1] > states[f - 1]["p1"][1] + 2]
    def fit(g):
        best = 0
        for ph in [k * 0.25 for k in range(int(g * 4))]:
            best = max(best, sum(1 for o in onsets if abs(((o - ph) / g) - round((o - ph) / g)) * g < 0.6))
        return best
    grid = max((5.30 + 0.005 * k for k in range(81)), key=fit)
    phase = max([k * 0.25 for k in range(int(grid * 4))], key=lambda ph: sum(1 for o in onsets if abs(((o - ph) / grid) - round((o - ph) / grid)) * grid < 0.6))
    # loop: the first 600-frame window that recurs (97% of frames, pitches of the three
    # tonal channels), snapped to the step grid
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
    intro = round((match[0] - phase) / grid)
    return grid, phase, intro, intro + round((match[1] - match[0]) / grid)

def build(speed, states, ana, P=PARAMS):
    """-> (song bytes at BASE: header + 4 channels, per-channel (events, bytes))"""
    grid, phase, intro, end = ana
    def subs(name): return P["SUB"][name] if isinstance(P["SUB"], dict) else P["SUB"]
    tempo = round(6 * 256 / (grid * speed / 1e6 * 60))
    near = lambda v, levels: min(levels, key=lambda L: abs(L - v))
    styles = {}; blob = []; starts = []; report = {}
    music.DIFF_STYLES = True
    for name, kind in [("p1", "pulse"), ("p2", "pulse"), ("tri", "tri"), ("noise", "noise")]:
        events = []; last = None
        sub = subs(name); tps = 6 // sub                 # driver ticks per sub-step
        at = lambda k: int(round(phase + k * grid / sub))
        for k in range(end * sub):
            f0, f1 = at(k), max(at(k) + 1, at(k + 1))
            win = [states[f] for f in range(f0, min(f1, len(states)))] or [states[f0]]
            if kind == "tri":
                v = (win[0] if P["TRI"] == "first" else win[-1])[name]
            else:      # the sub-step's settled value: loudest of its frames, later wins ties
                v = win[max(range(len(win)), key=lambda q: (win[q][name][1], q))][name]
            pitch = (16 - v[0]) if name == "noise" else midi(v)
            if not v[1] or not pitch: last = None; continue
            if kind == "pulse":
                inst, gate = P["PULSE"][name]
                style = (name, near(v[1], P["VOLS"]), v[2])
                styles[style] = (8, inst, 7, style[1], 0x18, v[2] << 6, 6, gate)
            elif kind == "tri":
                style = ("bass",); styles[style] = (6, 0xF0)
            else:
                style = ("noise", near(v[1] * 10 // 13 + 1, P["NOISE"])); styles[style] = (7, style[1])
            current = (pitch, style)
            prev = states[f0 - 1][name] if f0 else (0, 0, 0)
            restrike = k > 0 and v[1] > prev[1] + 2
            t0 = k * tps
            if events and last == current and not restrike and events[-1][0] + events[-1][1] == t0: events[-1][1] += tps
            else: events.append([t0, tps, pitch, style])
            last = current
        # noise: instrument $01 (MM4's decaying hit) ends each hit by itself
        setup = ([8, 0x01, 6, 0x40] if kind == "noise" else []) + [4, 0] + \
                ([5, tempo >> 8, tempo & 255, 10, 0] if name == "p1" else [8, 0] if name == "tri" else [])
        raw, loop = encode_channel(kind, setup, events, styles, intro=intro, loop=end - intro)
        start = BASE + 9 + len(blob); starts.append(start); encoded = []; skip = False
        for item in raw + [0x16, ("J", loop), 0]:
            if skip: skip = False; continue
            if isinstance(item, tuple):
                target = start + item[1]; encoded.extend([target >> 8, target & 255]); skip = True
            else: encoded.append(item)
        blob += encoded; report[name] = (len(events), len(encoded))
    music.DIFF_STYLES = False
    song = bytes([0] + [b for a in starts for b in (a >> 8, a & 255)]) + bytes(blob)
    return song, report, tempo

def main():
    if not SRC.exists():
        if not OUT.exists(): raise SystemExit("Set MM11_BOSS_NSF to the supplied MM11 boss theme NSF")
        print("MM11 boss theme: retaining generated arrangement"); return
    speed, states = load_states()
    ana = analyse(states)
    grid, phase, intro, end = ana
    print(f"MM11 boss theme: grid {grid:.3f} source frames, phase {phase}, loop steps {intro}..{end}", flush=True)
    song, report, tempo = build(speed, states, ana)
    assert len(song) <= 0x2000, (len(song), report)
    rom = Path("build/vanilla.nes").read_bytes()[16:]
    boss = rom[0x1E * 8192 + 0xA43 + 0x11 * 2] << 8 | rom[0x1E * 8192 + 0xA44 + 0x11 * 2]   # track $11's header
    L = ["; generated from the untracked MM11 boss theme NSF by tools/mm11_boss.py - do not edit",
         f"define BOSS_BANK ${BOSS_BANK:02X}",
         f"define MM11_HEADER_HI ${BASE >> 8:02X}", f"define MM11_HEADER_LO ${BASE & 255:02X}",
         f"define BOSS_HEADER_HI ${boss >> 8:02X}", f"define BOSS_HEADER_LO ${boss & 255:02X}"]
    def db(raw):
        for i in range(0, len(raw), 16): L.append("  db " + ",".join(f"${v:02X}" for v in raw[i:i + 16]))
    L += [f"bank ${BOSS_BANK:02X}", "org $A000"]; db(song)
    OUT.write_text("\n".join(L) + "\n")
    Path("build/mm11").mkdir(parents=True, exist_ok=True)
    Path("build/mm11/arrangement.json").write_text(json.dumps(dict(
        source_sha256=hashlib.sha256(SRC.read_bytes()).hexdigest(), grid=grid, phase=phase,
        intro_steps=intro, loop_end_steps=end, tempo=tempo, bytes=len(song), events=report,
        params=repr(PARAMS)), indent=2))
    print("MM11 boss theme:", len(song), "bytes, tempo", hex(tempo), "events", report)

if __name__ == "__main__":
    main()
