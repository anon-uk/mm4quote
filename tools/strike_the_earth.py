# HISTORY: the stage's music is tools/strike_nsf.py since 2026-12-22; build.sh no longer runs this file, but its
# encode_channel is shared by the other arrangers. Running it would overwrite hack/gen/music_ste.asm.
# Strike the Earth! (Shovel Knight, Plains of Passage) for MM4's sound driver, as the
# music of Drill Man's stage (track $03). Transcribed from the user's Shovel Knight NSF
# (track 4, VRC6): its 2A03 parts map one-to-one onto MM4's channels (pulse 1 lead,
# pulse 2 harmony, triangle bass, noise drums); pulse 2's rests carry the VRC6 voices
# (fold_vrc6, user 2026-11-08).
# The NSF is not committed: SHOVEL_NSF=<file.nsf> regenerates hack/gen/music_ste.asm,
# otherwise the committed file is kept (like tools/shovel2chr.py).
# Storage: expansion bank $53, read by the driver at song addresses $E000-$FFFF
# (hack/music_ste.asm extends the driver's banked read, which maps bank $1D for $C000+).
#   SHOVEL_NSF=... python3 -I tools/strike_the_earth.py [out.wav]
import os, sys, math
sys.path.insert(0, os.path.dirname(__file__))
import music

OUT = "hack/gen/music_ste.asm"
TRACK_NSF = 4
SONG_ADDR = 0xE000                    # driver address of bank $53
DATA_BANK = 0x53                      # expansion bank, $8000 window
TRACK = 0x03                          # Drill Man's stage
FRAMES_PER_STEP = 5                   # a 16th note: 20 frames per beat = 180 BPM
STEP = 6                              # driver ticks per 16th (quarter = 24)
TEMPO = (0x01, 0x33)                  # 1.2 ticks per frame = 6 ticks per 5 frames
INTRO, LOOP = 128, 1024               # steps: 8-bar intro, 64-bar loop (measured from the NSF)

def midi(f): return round(69 + 12 * math.log2(f / 440)) if f else 0

def transcribe(states, ch):
    """-> [(start_step, steps, midi or noise index, volume, duty)] on the 16th grid.
    Melodic channels are read per frame: a note's pitch is a pitch the channel settles
    on (the same semitone, in tune, for 3+ frames); the NSF's slides and vibrato
    between settled pitches do not make notes (user: the per-step reading warbled).
    A new note starts at a settled pitch change, after silence, or on a re-strike
    (volume up again); the start is the frame the pitch began to move, on the grid."""
    total = (INTRO + LOOP) * FRAMES_PER_STEP
    if ch == "noise":
        notes = []
        for k in range(INTRO + LOOP):
            fr = [states[k * FRAMES_PER_STEP + i][ch] for i in range(FRAMES_PER_STEP)]
            hit = next((x for x in fr if x[1]), None)
            if hit: notes.append([k, 1, hit[0], hit[1], 0])
        return notes
    pf = []
    for f in range(total + 1):
        fq, v, d = states[f][ch]
        pf.append((69 + 12 * math.log2(fq / 440), v, d) if fq and v else None)
    notes, cur, moved = [], None, None        # cur = [start frame, midi, volume, duty, settled]
    def close(f):
        # a note that never settles is a sweep (the NSF's triangle kicks): not a note
        if cur and cur[4]: notes.append((cur[0], f, cur[1], cur[2], cur[3]))
    for f in range(total):
        x = pf[f]
        if x is None:
            close(f); cur = None; moved = None; continue
        m, v, d = x
        settled = all(pf[g] and abs(pf[g][0] - round(m)) < 0.2 for g in range(f, min(f + 3, total)))
        prev = pf[f - 1] if f else None
        restrike = prev is not None and v > prev[1] + 2
        if cur is None or restrike:
            close(f); cur = [f, round(m), v, d, settled]; moved = None; continue
        if abs(m - cur[1]) >= 0.2 and moved is None: moved = f
        if settled and round(m) != cur[1]:
            start = moved if moved is not None else f
            close(start); cur = [start, round(m), v, d, True]; moved = None
        elif settled:
            moved = None; cur[4] = True
    close(total)
    out = []
    for a, b, m, v, d in notes:
        s0, s1 = round(a / FRAMES_PER_STEP), round(b / FRAMES_PER_STEP)
        if s1 <= s0: continue
        if out and out[-1][0] + out[-1][1] > s0: out[-1][1] = s0 - out[-1][0]
        if out and out[-1][1] <= 0: out.pop()
        out.append([s0, s1 - s0, m, v, d])
    return out

def vol_level(v): return 15 if v >= 10 else 9

def events(notes, kind):
    """-> [(start_tick, ticks, pitch, style)], styles; few styles, so bars repeat exactly"""
    ev, styles = [], {}
    for s, l, m, v, d in notes:
        if kind == "noise":
            style = ("noise", m)                   # one sound per drum (noise period)
            styles[style] = (0x08, 0x01, 0x07, 0x0F if m >= 10 else 0x0C, 0x06, 0x60)
            ev.append((s * STEP, l * STEP, 16 - m, style))
        elif kind == "tri":
            style = ("tri",)
            styles[style] = (0x06, 0xE0)
            ev.append((s * STEP, l * STEP, m, style))
        else:
            style = (kind, vol_level(v), d & 3)
            styles[style] = (0x08, 0x11, 0x07, style[1], 0x18, (d & 3) << 6, 0x06, 0xE0)   # $11: no vibrato, gentle decay
            ev.append((s * STEP, l * STEP, m, style))
    return ev, styles

BAR = 16 * STEP

def encode_channel(kind, setup, ev, styles, intro=INTRO, loop=LOOP, bar=BAR, span=8):
    """-> (bytes, loop offset) with relative loop targets marked as ('J', offset).
    Bars between which no note continues are units; a run of identical consecutive unit
    groups is written once with the driver's loop0 command ($0E n target: n more times).
    Never cut after a tied event (style name ending in ~). bar: ticks per unit, span: units per group."""
    end = (intro + loop) * STEP
    ends = {e[0] + e[1] for e in ev}
    starts_ = {e[0] for e in ev}
    crossing = lambda t: any(e[0] < t < e[0] + e[1] or t == e[0] + e[1] and str(e[3]).endswith("~") for e in ev)
    cuts = sorted(set([0, intro * STEP, end] + [t for t in range(0, end + 1, bar) if not crossing(t)]))
    units = list(zip(cuts, cuts[1:]))
    def enc(a, b, ch):
        music.encode_events(ch, ev, a, b, styles)
    def fresh(a, b):
        ch = music.Channel(kind); ch.style = None
        enc(a, b, ch); return bytes(ch.b)
    F = [fresh(a, b) for a, b in units]
    out = music.Channel(kind); out.style = None
    out.cmd(*setup)
    items = []                                  # ('b', bytes) | ('loop', n, target offset)
    loop_off = None
    i = 0
    while i < len(units):
        if units[i][0] == intro * STEP:
            out.style = None; out.oct = None; out.cur = None
            loop_off = len(out.b)
        best = None
        for g in range(1, span + 1):
            if i + 2 * g > len(units): break
            k = 1
            while i + g * (k + 1) <= len(units) and F[i + g * k:i + g * (k + 1)] == F[i:i + g] \
                    and not any(units[j][0] == intro * STEP for j in range(i + 1, i + g * (k + 1))):
                k += 1
            if k >= 2 and not any(units[j][0] == intro * STEP for j in range(i + 1, i + g)):
                save = sum(len(x) for x in F[i:i + g]) * (k - 1) - 4
                if save > 0 and (best is None or save > best[0]): best = (save, g, k)
        if best:
            _, g, k = best
            out.style = None; out.oct = None; out.cur = None
            body = len(out.b)
            for j in range(i, i + g): enc(*units[j], out)
            out.cmd(0x0E, k - 1, ("J", body), 0)
            i += g * k
        else:
            enc(*units[i], out); i += 1
    return out.b, loop_off

def fold_vrc6(st):
    """User, 2026-11-08: fold the VRC6 parts in. Pulse 2 rests 46% of the song while the VRC6
    voices (two pulses, the saw: countermelodies and chord lines, medians MIDI 64-69) keep
    playing; in each rest of 2+ sixteenths pulse 2 takes the VRC6 voice with the most notes
    there that don't double the lead (one voice per rest, so the line stays continuous)."""
    F, steps = FRAMES_PER_STEP, INTRO + LOOP
    def sounding(ch, k):
        fq, v, d = st[k * F + 2][ch]
        return fq and v
    def midi_at(ch, k):
        fq, v, d = st[k * F + 2][ch]
        return round(69 + 12 * math.log2(fq / 440)) if fq and v else None
    k = 0
    folded = 0
    while k < steps:
        if sounding("p2", k): k += 1; continue
        e = k
        while e < steps and not sounding("p2", e): e += 1
        if e - k >= 8:
            best, score = None, 0
            for v in ("v2", "saw", "v1"):
                n = 0
                for j in range(k, e):
                    a, b = midi_at(v, j), midi_at("p1", j)
                    if a and a >= 45 and not (b and (a - b) % 12 == 0): n += 1
                if n > score: best, score = v, n
            if best and score >= (e - k) // 2:
                for f in range(k * F, e * F):
                    # pitches held for 8ths (the 4 KB budget): each pair of 16ths takes the first's
                    src = k * F + ((f - k * F) // (2 * F)) * 2 * F + (f - k * F) % F
                    fq, vol, d = st[src][best]
                    # one quiet volume and the pulse-2 harmony's usual duty: an accompaniment,
                    # and few style changes (the song has 4 KB, $E000-$EFFF)
                    st[f]["p2"] = (fq, 9 if vol else 0, 2)
                folded += e - k
        k = e
    print(f"VRC6 folded into pulse 2: {folded} of {steps} sixteenths")

def build(nsf_path):
    import nsf as N
    n = N.NSF(nsf_path)
    frames = N.run(n, TRACK_NSF, (INTRO + LOOP) * FRAMES_PER_STEP + 10)
    st = N.channel_states(frames)
    fold_vrc6(st)
    built = []
    for ch, kind, setup in (("p1", "pulse", [0x04, 0x00, 0x05, TEMPO[0], TEMPO[1], 0x0A, 0x00]),
                            ("p2", "pulse", [0x04, 0x00]),
                            ("tri", "tri", [0x04, 0x00, 0x08, 0x00]),
                            ("noise", "noise", [0x04, 0x00])):
        ev, sty = events(transcribe(st, ch), ch)
        built.append(encode_channel(kind, setup, ev, sty))
    blob, starts, addr = [], [], SONG_ADDR
    extra = []                                 # the triangle at EXTRA_ADDR (bank $59's free tail)
    for n, (b, loop_off) in enumerate(built):
        if n == 2:
            main_blob, main_addr, blob, addr = blob, addr, [], EXTRA_ADDR
        if n == 3:
            extra, blob, addr = blob, main_blob, main_addr
        starts.append(addr)
        # the ("J", off), 0 pairs became hi, lo, 0: drop the placeholder 0 after each
        out, skip = [], False
        for k, x in enumerate(b + [0x16, ("J", loop_off), 0]):
            if skip: skip = False; continue
            if isinstance(x, tuple):
                t = addr + x[1]; out += [t >> 8, t & 0xFF]; skip = True
            else: out.append(x)
        blob += out; addr += len(out)
    return bytes(blob), starts, bytes(extra)

EXTRA_ADDR, EXTRA_BANK = 0xFD90, 0x59      # read through the $F000+ window (On to Grasstown's bank,
                                           # whose song ends at $FD87: tools/on_to_grasstown.py)
def emit(blob, starts, extra=b""):
    L = ["; generated by tools/strike_the_earth.py from the user's NSF (not committed) - do not edit", "",
         f"; Strike the Earth! (Shovel Knight), {len(blob)} bytes, read by the driver as ${SONG_ADDR:04X}+ (music_ste.asm)",
         f"define STE_BANK ${DATA_BANK:02X}",
         f"bank ${DATA_BANK:02X}", "org $8000", "Quote_SteData:"]
    for i in range(0, len(blob), 16):
        L.append("  db " + ", ".join(f"${b:02X}" for b in blob[i:i + 16]))
    L += ["", f"; the triangle channel, read as ${EXTRA_ADDR:04X}+ (bank ${EXTRA_BANK:02X}'s free tail after On to Grasstown)",
          f"bank ${EXTRA_BANK:02X}", f"org ${0x8000 + (EXTRA_ADDR & 0x0FFF):04X}"]
    for i in range(0, len(extra), 16):
        L.append("  db " + ", ".join(f"${b:02X}" for b in extra[i:i + 16]))
    L += ["", f"; track ${TRACK:02X} (Drill Man's stage) header in bank $1E", "bank $1E",
          f"org $977D", "  db $00, " + ", ".join(f"${a >> 8:02X}, ${a & 0xFF:02X}" for a in starts)]
    open(OUT, "w").write("\r\n".join(L) + "\r\n")

if __name__ == "__main__":
    src = os.environ.get("SHOVEL_NSF")
    if not src:
        if not os.path.exists(OUT): sys.exit("Set SHOVEL_NSF to the user's Shovel Knight NSF")
        print("Strike the Earth: using committed generated data"); sys.exit(0)
    blob, starts, extra = build(src)
    assert len(blob) <= 0x1000, len(blob)  # $F000+ is On to Grasstown's
    assert EXTRA_ADDR + len(extra) <= 0x10000, len(extra)  # free after it
    emit(blob, starts, extra)
    print(f"Strike the Earth: {len(blob)} + {len(extra)} bytes, channels at " + " ".join(f"${a:04X}" for a in starts))
