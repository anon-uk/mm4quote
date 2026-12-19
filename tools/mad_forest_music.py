# Mad Forest (Castlevania III, Block 3) for MM4's sound driver, as the music of the
# Castlevania stage (stage 6, Dive Man's slot: track $05). Read note for note from
# CV3's own song data (cyneprepou4uk/NES-Games-Disassembly, "Castlevania 3": bank_8A
# channels off_ch_00/01/02/05_*_50_mad_forest, header _off010_9229 in bank_98), by
# interpreting the bytecode the way CV3's driver (bank___8001_875D.asm) does:
#   00-BF  note: pitch = high nibble (C..B), length = speed * (low nibble + 1) frames
#   C0-CF  rest, same length rule        D0-DF  speed = low nibble (+ instrument bytes)
#   E0-E5  octave (E5 lowest: period table $8723 >> (5 - octave))   E6 speed byte
#   E8/E9/EC/ED/EE one argument, EA transpose, EB vibrato (1 or 2 args)
#   F0-F7  volume step (triangle: hold the note x+1 lengths)   FB loop mark
#   FD     call / return   FE n: repeat from the mark n times (FE FF addr: jump)   FF end
#   noise channel: D0-DF speed; else high nibble = drum (C = rest), low = length.
# All four channels loop after 2688 frames (384 sixteenths of 7 frames).
# Not carried over: CV3's volume envelopes, release and vibrato (MM4's instrument
# $11 and gate stand in), and its DPCM kick (MM4 has no sample; the kick is noise).
# The disassembly is not committed: CV3_DIR=<"Castlevania 3" folder> regenerates
# hack/gen/music_mad_forest.asm, otherwise the committed file is kept.
#   CV3_DIR=... python3 -I tools/mad_forest_music.py
import os, re, sys, collections
sys.path.insert(0, os.path.dirname(__file__))
import music
from strike_the_earth import encode_channel

OUT = "hack/gen/music_mad_forest.asm"
DATA_BANK = 0x4B                      # read by the driver as $E000-$FFFF (music_ste.asm, $60B3 = 3)
SONG_ADDR = 0xE000
HEADER = 0x9FAB                       # track $05's header in bank $1E (type byte, 4 channel pointers)
FRAMES_PER_STEP = 7                   # CV3: speed 7, a sixteenth = 7 frames
STEP = 6                              # MM4 ticks per sixteenth (encode_channel's grid)
TEMPO = (0x00, 0xDB)                  # 219/256 ticks per frame = 6 ticks per 7.01 frames
LOOP_STEPS = 384                      # 2688 frames
CHANNELS = {0: 0x8FBE, 1: 0x9184, 2: 0x931C, 5: 0x94A4}

def load(cv3):
    """bank_8A as {cpu address: byte}, .byte/.word operands evaluated with bank_val.inc"""
    consts = {}
    for line in open(os.path.join(cv3, "bank_val.inc"), encoding="utf-8", errors="replace"):
        m = re.match(r"^\s*(\w+)\s*=\s*\$([0-9A-Fa-f]+)", line)
        if m: consts[m[1]] = int(m[2], 16)
    def val(x):
        t = 0
        for term in x.split("+"):
            term = term.strip()
            t += int(term[1:], 16) if term.startswith("$") else consts[term]
        return t
    src = os.path.join(cv3, "bank_8A.asm")
    mem, words, labels, pend = {}, [], {}, []
    for line in open(src, encoding="utf-8", errors="replace"):
        m = re.match(r"^(\w+):", line)
        if m: pend.append(m[1]); continue
        m = re.search(r"0x[0-9A-F]{6} [0-9A-F]{2}:([0-9A-F]{4}): [0-9A-F]{2} .*?\.(byte|word) ([^;]*)", line)
        if not m: continue
        a = int(m[1], 16)
        for l in pend: labels[l] = a
        pend = []
        ops = [o.strip() for o in m[3].split(",") if o.strip()]
        if m[2] == "word":
            for i, o in enumerate(ops): words.append((a + 2 * i, o))
        else:
            for i, o in enumerate(ops): mem[a + i] = val(o) & 0xFF
    for a, o in words:
        v = int(o[1:], 16) if o.startswith("$") else labels[o]
        mem[a], mem[a + 1] = v & 0xFF, v >> 8
    return mem

def interpret(mem, ch, frames):
    """-> [(frame, frames, midi | ('drum', n) | 'hold' | None, (instrument, duty))]"""
    w = lambda a: mem[a] | mem[a + 1] << 8
    p, speed, octv, trans, mark, cnt, ret = CHANNELS[ch], 1, 0, 0, None, 0, None
    t, duty, inst, ev = 0, 2, None, []
    while t < frames:
        b = mem[p]; hi, lo = b >> 4, b & 15
        if hi == 0xF:
            if lo == 0xF: break
            if lo == 0xE:
                n = mem[p + 1]
                if n == 0xFF: p = w(p + 2); continue
                cnt += 1
                if cnt == n: cnt, p = 0, p + 2
                else: p = mark
                continue
            if lo == 0xD:
                if ret is not None: p, ret = ret, None
                else: ret, p = p + 3, w(p + 1)
                continue
            if lo == 0xB: mark = p = p + 1; continue
            if ch == 2:
                d = speed * (lo + 1); ev.append((t, d, "hold", None)); t += d
            p += 1; continue
        if ch == 5:
            if hi == 0xD: speed = lo; p += 1; continue
            d = speed * (lo + 1)
            ev.append((t, d, None if hi == 0xC else ("drum", hi), None)); t += d; p += 1; continue
        if hi < 0xC:
            d = speed * (lo + 1)
            m = 36 + 12 * (5 - octv) + hi + trans - (12 if ch == 2 else 0)   # triangle: an octave lower
            ev.append((t, d, m, (inst, duty))); t += d; p += 1; continue
        if hi == 0xC:
            d = speed * (lo + 1); ev.append((t, d, None, None)); t += d; p += 1; continue
        if hi == 0xD:
            speed = lo
            if ch == 2: inst = ("tri", mem[p + 1]); p += 2
            else: inst = mem[p + 1] & 15; duty = mem[p + 1] >> 6; p += 4
            continue
        if lo <= 5: octv = lo; p += 1; continue
        if lo == 6: speed = mem[p + 1]; p += 2; continue
        if lo == 0x9:                                   # E9 x0: duty/flags byte ($0162)
            a = mem[p + 1]
            if a and not a & 15: duty = a >> 6
            p += 2; continue
        if lo == 0xA:
            a = mem[p + 1]; trans = a if a < 0x80 else -(a & 0x7F); p += 2; continue
        if lo == 0xB: p += 2 if mem[p + 1] == 0 else 3; continue
        if lo == 0x7: raise ValueError(f"E7 at {p:04X}")
        p += 2                                          # E8, EC, ED, EE: one argument
    return ev

def melodic(ev, kind):
    """CV3 events -> MM4 events (start tick, ticks, midi, style), styles"""
    out, styles = [], {}
    for t, d, m, a in ev:
        if m == "hold":
            if out and out[-1][0] + out[-1][1] == t * STEP // FRAMES_PER_STEP:
                out[-1][1] += d * STEP // FRAMES_PER_STEP
            continue
        if m is None: continue
        s, l = t * STEP // FRAMES_PER_STEP, d * STEP // FRAMES_PER_STEP
        if kind == "tri":
            style = ("tri",); styles[style] = (0x06, 0xE0)
        else:
            vol, duty = a
            v = min(15, 2 * vol - 2) if vol else 12      # CV3 7/8/9 -> 12/14/15
            style = (kind, v, duty)
            styles[style] = (0x08, 0x11, 0x07, v, 0x18, duty << 6, 0x06, 0xE0)
        out.append([s, l, m, style])
    return [tuple(e) for e in out], styles

# CV3 drums (bank_98 sound effects, noise volume/period per frame; $71 is a DPCM sample):
# 1 = sfx $02 (5D 49 39 19: soft low thump), 2 = sfx $03 (65 24 21 11: hi-hat),
# 4 = sfx $05 (EE 86 34 ..: snare), 11 = DPCM $71 + sfx $02 two frames later (kick).
DRUMS = {"kick": (0x0D, 0x0F, 0x60), 1: (0x09, 0x09, 0x60), 2: (0x04, 0x09, 0x20), 4: (0x06, 0x0F, 0xA0)}

def drums(ev):
    hits = {}
    for t, d, m, a in ev:
        if not m: continue
        k = m[1]
        step = round(t / FRAMES_PER_STEP)
        if k == 11: hits[step] = "kick"
        elif step not in hits: hits[step] = k
    out, styles = [], {}
    steps = sorted(hits)
    for i, s in enumerate(steps):
        k = hits[s]
        period, vol, gate = DRUMS[k]
        style = ("noise", k); styles[style] = (0x08, 0x01, 0x07, vol, 0x06, gate)
        nxt = steps[i + 1] if i + 1 < len(steps) else LOOP_STEPS
        out.append((s * STEP, (nxt - s) * STEP, 16 - period, style))
    return out, styles

def build(cv3):
    mem = load(cv3)
    total = LOOP_STEPS * FRAMES_PER_STEP
    built = []
    for ch, kind, setup in ((0, "pulse", [0x04, 0x00, 0x05, TEMPO[0], TEMPO[1], 0x0A, 0x00]),
                            (1, "pulse", [0x04, 0x00]),
                            (2, "tri", [0x04, 0x00, 0x08, 0x00]),
                            (5, "noise", [0x04, 0x00])):
        ev = interpret(mem, ch, total)
        assert sum(e[1] for e in ev) >= total, (ch, sum(e[1] for e in ev))
        e, s = drums(ev) if kind == "noise" else melodic(ev, kind)
        built.append(encode_channel(kind, setup, e, s, intro=0, loop=LOOP_STEPS))
    blob, starts, addr = [], [], SONG_ADDR
    for b, loop_off in built:
        starts.append(addr)
        out, skip = [], False
        for x in b + [0x16, ("J", loop_off), 0]:
            if skip: skip = False; continue
            if isinstance(x, tuple):
                t = addr + x[1]; out += [t >> 8, t & 0xFF]; skip = True
            else: out.append(x)
        blob += out; addr += len(out)
    return bytes(blob), starts

def emit(blob, starts):
    L = ["; generated by tools/mad_forest_music.py from the Castlevania III disassembly (not committed) - do not edit", "",
         f"; Mad Forest (Castlevania III), {len(blob)} bytes, read by the driver as ${SONG_ADDR:04X}+ (music_ste.asm, $60B3 = 3)",
         f"define MADF_BANK ${DATA_BANK:02X}",
         f"define MADF_HEADER_HI ${HEADER >> 8:02X}", f"define MADF_HEADER_LO ${HEADER & 0xFF:02X}",
         f"bank ${DATA_BANK:02X}", "org $8000", "MadForest_Song:"]
    for i in range(0, len(blob), 16):
        L.append("  db " + ", ".join(f"${b:02X}" for b in blob[i:i + 16]))
    L += ["", "; track $05 (stage 6) header in bank $1E", "bank $1E",
          f"org ${HEADER + 1:04X}", "  db " + ", ".join(f"${a >> 8:02X}, ${a & 0xFF:02X}" for a in starts)]
    open(OUT, "w").write("\r\n".join(L) + "\r\n")

if __name__ == "__main__":
    src = os.environ.get("CV3_DIR")
    if not src or not os.path.exists(os.path.join(src, "bank_8A.asm")):
        if not os.path.exists(OUT): sys.exit("Set CV3_DIR to the Castlevania 3 disassembly folder")
        print("Mad Forest music: using committed generated data"); sys.exit(0)
    blob, starts = build(src)
    assert len(blob) <= 0x2000, len(blob)
    emit(blob, starts)
    print(f"Mad Forest music: {len(blob)} bytes, channels at " + " ".join(f"${a:04X}" for a in starts))
