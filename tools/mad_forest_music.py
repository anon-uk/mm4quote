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
# The pulses follow CV3 frame by frame (pulse_frames): attack, one volume step a frame for 4 or 5
# frames, sustain, the low release with its echo of the note EC steps back, F0-F7 levels, vibrato
# after its delay. MM4 plays them with two instruments of our own (two empty slots of its table) whose decay is GAIN
# steps a frame, so all pulse volumes are CV3's times GAIN (+4.5 dB: CV3's 1-4 is lost under MM4's sound effects).
# The triangle keeps CV3's linear counter lengths. CV3's DPCM kick is an own sample (tools/dmc_bass.py) on the sample channel.
# Not carried over: the 12.5% duty of each note's first frame, and releases shorter than 2 ticks.
# The disassembly is not committed: CV3_DIR=<"Castlevania 3" folder> regenerates
# hack/gen/music_mad_forest.asm, otherwise the committed file is kept.
#   CV3_DIR=... python3 -I tools/mad_forest_music.py
import math, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import music, dmc_bass
import straight_ahead as SA
from strike_the_earth import encode_channel

OUT = "hack/gen/music_mad_forest.asm"
DATA_BANK, DATA_ORG = 0x74, 0xB200    # after Last Cave; the driver reads it as $C200-$CFFF (music_ste.asm Fortress_Read, $60B3 = 7)
SONG_ADDR = 0xC200
HEADER = 0x9FAB                       # track $05's header in bank $1E (type byte, 4 channel pointers)
FRAMES_PER_STEP = 7                   # CV3: speed 7, a sixteenth = 7 frames
STEP = 6                              # MM4 ticks per sixteenth (encode_channel's grid)
TEMPO = (0x00, 0xDB)                  # 219/256 ticks per frame = 6 ticks per 7.01 frames
LOOP_STEPS = 384                      # 2688 frames
CHANNELS = {0: 0x8FBE, 1: 0x9184, 2: 0x931C, 5: 0x94A4}
ROOM = 0xE00
KICKS = (0x4E, 0xA151)                          # the sample channel's stream
GAIN = 27 / 16                                  # decay rate $15 = $1B of the envelope's 256 a frame
# attack, decay rate, sustain, release rate, no vibrato: down 4 and 5 of CV3's steps. Slots 37 and 39 are empty in MM4 (attack 0)
INSTRUMENTS = {4: (37, (0x1F, 0x15, 0xF0 - 4 * 27, 0x07, 0x80, 0, 0, 0)), 5: (39, (0x1F, 0x15, 0xF0 - 5 * 27, 0x07, 0x80, 0, 0, 0))}
SEMI = [0x06AE, 0x064E, 0x05F4, 0x059E, 0x054E, 0x0501, 0x04B9, 0x0476, 0x0436, 0x03F9, 0x03C0, 0x038A]     # CV3's periods, octave E5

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

def raw(cv3, name):
    """a bank's bytes from the listing's hex column: {cpu address: byte} (three bytes of each line: enough for its tables)"""
    m = {}
    for line in open(os.path.join(cv3, name), encoding="utf-8", errors="replace"):
        x = re.search(r"0x[0-9A-F]{6} [0-9A-F]{2}:([0-9A-F]{4}): ((?:[0-9A-F]{2} )+)", line)
        if x: m.update((int(x[1], 16) + i, int(v, 16)) for i, v in enumerate(x[2].split()))
    return m

def pulse_frames(mem, env, ch, frames):
    """a pulse channel as CV3's driver plays it (bank___8001_875D, bank_98 $8A5E-$8DC0): per frame (duty, volume, period, state:
    2 falling, 4 held, 0 table, 6 release), and its notes [(frame, frames, midi)]"""
    w = lambda m, a: m[a] | m[a + 1] << 8
    p,ret,mark,cnt=CHANNELS[ch],None,None,0; out=[]; notes=[]
    speed=octv=1; duty=0x30; v0=e=att=cf=d2=d8=det=0; hist=[0]*4; hi_=0; echo=None; fill=False; dbl=False
    vib=None; vdelay=vmul=0; st=0; vol=0; reg=(0,0,0); R=1; rest=True; base=0
    c3=c0=c6=c9=b2=d5=cc=de=v6=v9=vA=0; alt=False
    def setvol(a):
        nonlocal reg
        x=a if a==0 else max(1,a-att); dd=(d8&0xF0 if alt else duty)
        reg=(dd>>6,x,reg[2])
    def setper(q,detune=True):
        nonlocal reg
        if detune and det: q=q+(det&127) if det&128 else q-det
        reg=(reg[0],reg[1],q)
    def push():
        nonlocal hi_,fill
        hist[hi_]=base
        if fill: hist[:]=[base]*4; fill=False
        hi_=(hi_+1)&3
    def vibstep():
        nonlocal v6,v9,vA,de
        t=w(env,0x9E7B+2*vib)
        while True:
            b=env[t+v6]
            if b<0xFB:
                if b>=16: de=b>>4
                v6+=1; n=b&15; setper(base+(n if n<8 else n-16)*vmul); return
            if b==0xFF: de=255; return
            if b==0xFE:
                v9+=1
                if env[t+v6+1]==v9: v9=vA=0; v6+=2
                else: v6=vA
                continue
            v6+=1; vA=v6
    def envstep():
        nonlocal c3,c0,c6,c9,vol,st
        t=w(env,0x9E25+2*e)
        while True:
            b=env[t+(c3&127)]
            if b<0xFB:
                if b>=16: c0=b>>4
                c3+=1; n=b&15; vol=max(1,n-b2) if n else 0; setvol(vol); return
            if b==0xFF: st=4; c3|=128; return
            if b==0xFE:
                c6+=1
                if env[t+c3+1]==c6: c6=c9=0; c3+=2
                else: c3=c9
                continue
            c3+=1; c9=c3
    for f in range(frames):
        R-=1
        if R==0:
            while True:
                b=mem[p]; hi,lo=b>>4,b&15
                if hi<0xC:
                    R=speed*(lo+1); rest=False
                    if vib is not None: de=vdelay+1; v6=v9=vA=0
                    cc=cf*R>>4; d5=1; alt=bool(d8&1)
                    if e&128: c0=1; vol=v0; setvol(vol); c3=e&15; st=2
                    else: b2=c3=c9=c6=0; c0=1; st=0; envstep()
                    alt=False; base=SEMI[hi]>>(5-octv)
                    m=36+12*(5-octv)+hi; notes.append((f,R,m))
                    if echo is not None: push()
                    if vib is not None and vdelay==0: vibstep()
                    else: setper(base)
                    p+=1; break
                if hi==0xC: R=speed*(lo+1); rest=True; reg=(0,0,reg[2]); p+=1; break
                if hi==0xD:
                    speed=lo; duty=mem[p+1]&0xF0; v0=mem[p+1]&15; e=mem[p+2]; att=0 if e&128 else v0; cf=mem[p+3]&15; d2=mem[p+3]>>4; p+=4; continue
                if hi==0xE:
                    if lo<6: octv=lo; p+=1; continue
                    a=mem[p+1]
                    if lo==6: speed=a
                    elif lo==8: cf,d2=a&15,a>>4
                    elif lo==9:
                        if a and not a&15: duty=a
                        else: d8=a
                    elif lo==0xB:
                        if a==0: vib=None
                        else: vib=a-0x50; x=mem[p+2]; vdelay=(x>>4)*speed; vmul=x&15; p+=1
                    elif lo==0xC: echo=None if a==0 else a&3; assert a<4; fill=a>0; hi_=0
                    elif lo==0xD: det=a
                    else: raise ValueError(hex(b))
                    p+=2; continue
                if lo==0xE:
                    if mem[p+1]==0xFF: p=w(mem,p+2); continue
                    cnt+=1
                    if cnt==mem[p+1]: cnt,p=0,p+2
                    else: p=mark
                    continue
                if lo==0xD:
                    if ret is not None: p,ret=ret,None
                    else: ret,p=p+3,w(mem,p+1)
                    continue
                if lo==0xB: mark=p=p+1; continue
                att=lo; p+=1
        elif not rest:
            if echo is not None and R%speed==0: push()
            if vib is not None and (st!=6 or echo is None):
                de-=1
                if de==0: de=1; vibstep()
            c0-=1
            if c0==0:
                c0=1
                if st!=6 and R<cc:
                    st=6
                    if d8&2: alt=True
                    if d8&0xC: vol=(d8&0xC)>>2; setvol(vol)
                    elif alt: setvol(vol)
                if st==0: envstep()
                elif st==2:
                    c3-=1
                    if c3<0: st=4; c3|=128
                    elif vol>0: vol-=1; setvol(vol)
                elif st==6:
                    if echo is not None: setper(hist[(hi_-1-echo)&3],False)
                    if not d8&0xC:
                        if e&128 or c3&128:
                            d5-=1
                            if d5==0:
                                d5=d2; 
                                if vol>1: vol-=1; setvol(vol)
                        else:
                            d5-=1
                            if d5==0: b2=min(15,b2+1); d5=d2
                            envstep()
        out.append(reg+(st,))
    return out,notes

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

midi_of = lambda per: 69 + 12 * math.log2(1789773 / (16 * (per + 1)) / 440)
tick = lambda f: round(f * STEP / FRAMES_PER_STEP)

def pulses(frames, notes):
    """CV3's frames -> MM4 events (tick, ticks, midi, style name) and styles; name "~" = tied into the next piece"""
    out, styles = [], {}
    def style(inst, vol, duty, gate=0xF0):
        n = f"i{inst}v{vol}d{duty}g{gate:02X}"; styles[n] = (0x08, inst, 0x07, vol, 0x18, duty << 6, 0x06, gate, 0x0C, 0); return n
    loud = lambda v: max(2, min(15, round(v * GAIN + .5)))
    for t, d, m in notes:
        F = frames[t:t + d]; base = F[0][2]; v0 = F[0][1]; duty = F[-1][0] if d < 3 else F[2][0]
        cuts = {0}
        rel = next((i for i, f in enumerate(F) if f[3] == 6), d)
        fixed = rel < d and len({f[1] for f in F[rel:]}) == 1 and F[rel][1] < F[rel - 1][1]     # E9: one low level; else a fade
        if tick(d) - tick(rel) < 2 or not fixed and F[-1][2] == F[rel - 1][2]: end = d
        else: end = rel
        cuts.add(end)
        table = F[1][3] == 0                            # a volume table instead of the falling steps
        if table: cuts |= {i for i in range(1, end) if F[i][1] != F[i - 1][1]}
        cuts |= {i for i in range(1, end) if F[i][2] != F[i - 1][2]}        # vibrato
        at = []
        for c in sorted(cuts):                          # pieces of two ticks and more
            if c < d and (not at or tick(c) - tick(at[-1]) >= 2 or c == end) and tick(d) - tick(c) >= 2: at.append(c)
        while end in at and at.index(end) and tick(end) - tick(at[at.index(end) - 1]) < 2: at.pop(at.index(end) - 1)
        for i, c in enumerate(at):
            e = at[i + 1] if i + 1 < len(at) else d
            v, per = F[c][1], F[c][2]; echo = c == end and end < d and abs(midi_of(per) - m) > .5
            if table: n = style(0, loud(v), duty)
            elif c == end and end < d: n = style(0, max(2, round(v * GAIN)), duty) if echo else None
            else:
                steps = 5 if min(f[1] for f in F[:7]) <= v0 - 5 or notes_steps(F) == 5 else 4
                gate = 0xF0 if end < d or not rel < d or e < d else max(0x40, min(0xF0, round(256 * (tick(rel) - tick(c)) / (tick(d) - tick(c)))))
                n = style(INSTRUMENTS[steps][0], loud(v0), duty, gate); last = n, steps
            if n is None:                               # the same pitch lower: the held level lowered by the volume command
                inst, steps = INSTRUMENTS[last[1]][0], last[1]; low = 15 - (0xF0 - steps * 27) // 16
                n = style(inst, max(2, min(15, round(v * GAIN) + low)), duty)
            tie = i + 1 < len(at) and not (at[i + 1] == end and end < d and abs(midi_of(F[end][2]) - m) > .5)
            k = round(midi_of(per)) if echo else m; off = 0 if echo else per - base
            out.append((tick(t) + tick(c), tick(t + e) - tick(t) - tick(c), k, n + (f"@{k}@{off}" if off else "") + ("~" if tie else "")))
    return out, styles

def notes_steps(F):
    """how many frames the volume falls (state 2)"""
    return sum(1 for a, b in zip(F, F[1:]) if b[3] == 2)

def triangle(ev):
    """the triangle's notes, held as long as CV3's linear counter: (value + 1) x (length nibble + 1) quarter frames"""
    out, styles = [], {}
    for t, d, m, a in ev:
        if m == "hold":
            if out and out[-1][0] + out[-1][1] == tick(t): out[-1][1] += tick(d)
            continue
        if m is None: continue
        n = d // FRAMES_PER_STEP * (a[0][1] + 1)
        if d == 35 and n < 112: d = 28                  # tied (24 + 6 ticks): the gate would only cut the last piece
        g = 0xF0 if n >= 0x80 else max(0x40, min(0xF0, round(256 * (n / 4 + .4) / d)))
        st = f"tri{g:02X}"; styles[st] = (0x06, g); out.append([tick(t), tick(d), m, st])
    return [tuple(e) for e in out], styles

# CV3 drums (bank_98 sound effects, noise volume/period per frame; $71 is a DPCM sample):
# 1 = sfx $02 (5D 49 39 19: soft low thump), 2 = sfx $03 (65 24 21 11: hi-hat),
# 4 = sfx $05 (EE 86 34 ..: snare), 11 = DPCM $71 (the sample channel here) + sfx $02 two frames later (kick).
DRUMS = {1: (0x09, 0x09, 0x60), 2: (0x04, 0x09, 0x20), 4: (0x06, 0x0F, 0xA0)}

def drums(ev):
    hits = {}
    for t, d, m, a in ev:
        if not m: continue
        k = m[1]
        step = round(t / FRAMES_PER_STEP)
        if k == 11 or step not in hits: hits[step] = k
    out, styles, kicks = [], {}, []
    steps = sorted(hits)
    for i, s in enumerate(steps):
        k = hits[s]; late = 2 * (k == 11); k = 1 if k == 11 else k; kicks += [s * STEP] * (late > 0)
        period, vol, gate = DRUMS[k]
        style = f"noise{k}"; styles[style] = (0x08, 0x01, 0x07, vol, 0x06, gate)
        nxt = steps[i + 1] if i + 1 < len(steps) else LOOP_STEPS
        out.append((s * STEP + late, (nxt - s) * STEP - late, 16 - period, style))
    return out, styles, kicks

def build(cv3):
    """-> song bytes, channel starts, kick ticks"""
    mem = load(cv3); env = raw(cv3, "bank_98.asm")
    total = LOOP_STEPS * FRAMES_PER_STEP
    blob, starts = b"", {}
    old = music.Channel, music.DIFF_STYLES; music.Channel, music.DIFF_STYLES = SA.Channel, True
    for ch, kind, setup in ((0, "pulse", [0x04, 0x00, 0x05, TEMPO[0], TEMPO[1], 0x0A, 0x00]),
                            (1, "pulse", [0x04, 0x00]),
                            (5, "noise", [0x04, 0x00]),
                            (2, "tri", [0x04, 0x00, 0x08, 0x00])):
        ev = interpret(mem, ch, total)
        assert sum(e[1] for e in ev) >= total, (ch, sum(e[1] for e in ev))
        if kind == "pulse":
            fr, n = pulse_frames(mem, env, ch, total); assert n == [e[:3] for e in ev if isinstance(e[2], int)]
            e, s = pulses(fr, n)
        elif kind == "noise": e, s, kicks = drums(ev)
        else: e, s = triangle(ev)
        assert all(a[0] + a[1] <= b[0] for a, b in zip(e, e[1:])), ch
        for st in {x[3] for x in e}: s[st] = SA.style(s, st) if kind == "pulse" else s[st]
        b, loop_off = encode_channel(kind, setup, e, s, intro=0, loop=LOOP_STEPS)
        b = b + [0x16, ("J", loop_off), 0]; n = sum(2 if isinstance(x, tuple) else 1 for x in b) - sum(isinstance(x, tuple) for x in b)
        addr = starts[ch] = SONG_ADDR + len(blob)
        out, skip = [], False
        for x in b:
            if skip: skip = False; continue
            if isinstance(x, tuple):
                t = addr + x[1]; out += [t >> 8, t & 0xFF]; skip = True
            else: out.append(x)
        assert len(out) == n; blob += bytes(out); print(f"Mad Forest channel {ch}: {len(e)} pieces, {n} bytes at ${addr:04X}")
    music.Channel, music.DIFF_STYLES = old
    assert len(blob) <= ROOM, len(blob)
    return blob, [starts[c] for c in (0, 1, 2, 5)], kicks

def emit(blob, starts, kicks):
    L = ["; generated by tools/mad_forest_music.py from the Castlevania III disassembly (not committed) - do not edit", "",
         f"; Mad Forest (Castlevania III), {len(blob)} bytes, read by the driver as ${SONG_ADDR:04X}+ (music_ste.asm, $60B3 = 7)",
         f"define MADF_BANK ${DATA_BANK:02X}",
         f"define MADF_HEADER_HI ${HEADER >> 8:02X}", f"define MADF_HEADER_LO ${HEADER & 0xFF:02X}", f"bank ${DATA_BANK:02X}", f"org ${DATA_ORG:04X}", "MadForest_Song:"]
    for i in range(0, len(blob), 16): L.append("  db " + ", ".join(f"${b:02X}" for b in blob[i:i + 16]))
    L += dmc_bass.emit("MADF", HEADER, *KICKS, [(t, 4, dmc_bass.KICK) for t in kicks], LOOP_STEPS * STEP, 0)
    L += ["", "; track $05 (stage 6) header in bank $1E, and the song's two instruments in empty slots of MM4's table", "bank $1E",
          f"org ${HEADER + 1:04X}", "  db " + ", ".join(f"${a >> 8:02X}, ${a & 0xFF:02X}" for a in starts)]
    for i, v in INSTRUMENTS.values(): L += [f"org ${0x8AD1 + 8 * i:04X}", "  db " + ", ".join(f"${x:02X}" for x in v)]
    open(OUT, "w").write("\r\n".join(L) + "\r\n")

if __name__ == "__main__":
    src = os.environ.get("CV3_DIR")
    if not src or not os.path.exists(os.path.join(src, "bank_8A.asm")):
        if not os.path.exists(OUT): sys.exit("Set CV3_DIR to the Castlevania 3 disassembly folder")
        print("Mad Forest music: using committed generated data"); sys.exit(0)
    emit(*build(src))
