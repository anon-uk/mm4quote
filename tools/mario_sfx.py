"""Fire Mario's sound effects from SMB3 (user, 2026-11-07: "mario lacks his sound effects").

SMB3 plays its player/level sounds by code (PRG028 PlayerSnd_*, SndLev1_PUp) that pokes a pulse
channel's registers and lets the APU's hardware sweep and envelope do the rest. MM4's driver
has neither (and its sound-effect records only reach the registers on frames that read no new
record: two frames at least per change, measured), so Mario's sounds replay SMB3's own register
writes:
  - ids $47-$4B start a placeholder sound effect in MM4's driver (priority, then one rest record
    as long as the sound, on SMB3's pulse): it holds the channel, so the music stays off it,
    and ends the sound exactly as MM4 ends any other (channel silenced, sweep off);
  - while that placeholder is the driver's current sound ($D1:$D0 at its end byte), a hook after
    the driver's frame ($1E:$8000) writes that frame's SMB3 register writes (a stream: a mask byte
    of registers 0-3, then their values), so the real APU sweeps and decays as in SMB3;
  - a sound that another (higher or equal priority) sound replaces stops at once, as in MM4.
State: $60D1/$60D2 stream pointer, $60D3/$60D4 the placeholder's end byte, $60D5 register base
(0 pulse 1, 4 pulse 2): battery RAM, cleared at first boot (no SFX playing then: $D1 = 0).
Code, placeholders and streams sit in Dust Man's stage song's old space (track $07 at
$1F:$A78A-$AB06; stage 5 -> track $07 by $3E:$C85B; the stage is cut), mapped whenever the driver
runs. Track $07's header pointer now names track $05's song (Dive Man's, also cut): the Dust
stage test fixture (start_stage("dust")) played this code as a song and hung (Mesen, test_mesen).
The SMB3 routines are transliterated below (note -> period exactly as PRG031 Sound_Sq1_NoteOn),
with a model of the pulse channel (length, envelope, sweep and its muting, the APU's 4-step
sequence) used to trim silent frames and to check the built ROM's driver output.
    python3 -I tools/mario_sfx.py           # regenerate (needs SMB3_DIR); check with test_mario_sfx
    python3 -I tools/mario_sfx.py wav DIR   # also render each sound (SMB3 model and in-game)
Without SMB3_DIR the committed hack/gen/mario_sfx.asm/.json are kept.
Output: hack/gen/mario_sfx.asm, hack/gen/mario_sfx.json (targets for tools/test_mario_sfx.py).
"""
import json, os, re, sys
from pathlib import Path
sys.path.insert(0, os.path.dirname(__file__))

SMB3 = Path(os.environ.get("SMB3_DIR", "build/references/smb3"))
OUT = Path("hack/gen/mario_sfx.asm")
JSON = Path("hack/gen/mario_sfx.json")
FIRST_ID = 0x47
DATA_START, DATA_END = 0xA78A, 0xAB07          # track $07's old song data (Dust Man's), bank $1F
# name: (SMB3 routine, pulse (1 or 2), MM4 priority; the driver takes a sound whose priority is
# >= the current one's). MM4's buster sound is 8: Quote's shots cut Mario's jump/fire/bump. The
# power-down and power-up take MM4's highest level, $15: the boss-hit sound ($29, $15) is still
# playing when the shrink starts (Mesen: at 9 the power-down was turned down), and Quote's hurt
# sound ($24, 9) cut the power-up.
SOUNDS = {
    "jump":  ("PlayerSnd_Jump", 1, 7),     # SND_PLAYERJUMP
    "fire":  ("PlayerSnd_Fire", 1, 7),     # SND_PLAYERFIRE: throwing a fireball
    "bump":  ("PlayerSnd_Bump", 1, 7),     # SND_PLAYERBUMP: a fireball popping on a wall
    "pipe":  ("PlayerSnd_Pipe", 1, 0x15),     # SND_PLAYERPIPE: SMB3's shrink / power-down
    "power": ("SndLev1_PUp", 2, 0x15),        # SND_LEVELPOWER: growing back into Fire Mario
}

# ------------------------------------------------------------------ SMB3 side ---
def smb3_tables():
    src31 = (SMB3 / "PRG/prg031.asm").read_text()
    notes = [int(x, 16) for x in re.findall(r"\$([0-9A-F]{4})", src31.split("Square1_Table_Notes:")[1].split("\n")[1])]
    src28 = (SMB3 / "PRG/prg028.asm").read_text()
    body = src28.split("SndLev1_PUpData:")[1].split("SndLev1_PUpRiseData:")[0]
    pup = [int(x, 16) for x in re.findall(r"\$([0-9A-F]{2})", "\n".join(l.split(";")[0] for l in body.splitlines()))]
    assert len(notes) == 12 and len(pup) == 31, (len(notes), len(pup))
    return notes, pup

def note_period(note, table):
    """PRG031 Sound_Sq1_NoteOn: -> (FT, CT) register values"""
    octave, a = 1, note
    while True:
        octave += 1; a -= 24
        if a < 0: break
    f = table[(a + 24) // 2]
    f >>= octave
    lo, hi = f & 0xFF, f >> 8
    if note >= 56: lo = (lo - 1) & 0xFF           # DEC Sound_Sqr_FreqL (no borrow)
    return lo, hi | 0x08

LENGTHS = [10, 254, 20, 2, 40, 4, 80, 6, 160, 8, 60, 10, 14, 12, 26, 14,
           12, 16, 24, 18, 48, 20, 96, 22, 192, 24, 72, 26, 16, 28, 32, 30]

class Pulse:
    """one 2A03 pulse channel: registers, length counter, envelope, sweep (and its muting)"""
    def __init__(self, ones_complement):
        self.oc = ones_complement                  # pulse 1 negates with ones' complement
        self.ctl = 0x30; self.period = 0; self.length = 0
        self.start = False; self.decay = 0; self.div = 0
        self.sw_en = self.sw_neg = False; self.sw_p = self.sw_s = 0; self.sw_div = 0; self.sw_reload = False
    def write(self, reg, v):
        if reg == 0: self.ctl = v
        elif reg == 1:
            self.sw_en, self.sw_p, self.sw_neg, self.sw_s = bool(v & 0x80), (v >> 4) & 7, bool(v & 8), v & 7
            self.sw_reload = True
        elif reg == 2: self.period = (self.period & 0x700) | v
        elif reg == 3:
            self.period = (self.period & 0xFF) | (v & 7) << 8
            self.length = LENGTHS[v >> 3]; self.start = True
    def target(self):
        d = self.period >> self.sw_s
        if self.sw_neg: return self.period - d - (1 if self.oc else 0)
        return self.period + d
    def muted(self): return self.period < 8 or (not self.sw_neg and self.target() > 0x7FF)
    def quarter(self):
        v = self.ctl & 15
        if self.start: self.start = False; self.decay = 15; self.div = v
        elif self.div == 0:
            self.div = v
            if self.decay: self.decay -= 1
            elif self.ctl & 0x20: self.decay = 15
        else: self.div -= 1
    def half(self):
        if self.length and not self.ctl & 0x20: self.length -= 1
        if self.sw_div == 0 and self.sw_en and self.sw_s and not self.muted():
            self.period = max(0, self.target())
        if self.sw_div == 0 or self.sw_reload: self.sw_div = self.sw_p; self.sw_reload = False
        else: self.sw_div -= 1
    def output(self):
        """(period, volume, duty) as heard now"""
        vol = self.ctl & 15 if self.ctl & 0x10 else self.decay
        if self.length == 0 or self.muted(): vol = 0
        return self.period, vol, self.ctl & 0xC0
    def disable(self): self.length = 0          # $4015 bit clear


def smb3_writes(name):
    """run the SMB3 routine; -> [[(register 0-3, value)] per frame] until it stops"""
    table, pup = smb3_tables()
    frames, st = [], {"c": 0}
    def note_on(w, note, ctl, ramp):
        w += [(0, ctl), (1, ramp)]
        lo, hi = note_period(note, table)
        w += [(2, lo), (3, hi)]
    first = True
    while True:
        w, c = [], st["c"]
        if name == "jump":
            if first: note_on(w, 52, 0x82, 0xA7); c = 0x28
            if c == 0x25: w += [(1, 0xF6), (0, 0x5F)]           # Sound1_XCTL_YRAMP: RAMP, then CTL
            elif c == 0x20: w += [(1, 0xBC), (0, 0x48)]
        elif name in ("fire", "bump"):
            if first:
                c = 5 if name == "fire" else 10
                note_on(w, 38, 0x9E, 0x99 if name == "fire" else 0x93)
            if c == 6: w.append((1, 0xBB))
        elif name == "pipe":
            if first: c = 0x2F
            if not c & 1 and not c & 2 and c & 8: note_on(w, 104, 0x9A, 0x91)
        elif name == "power":
            if first: c = 0x36
            if not c & 1: note_on(w, pup[c // 2 - 1], 0x5D, 0x7F)
        first = False
        c -= 1; st["c"] = c
        frames.append(w)
        if c == 0: return frames                 # PlayerSnd_Stop / PRG028_A42D: channel off

def hear(frames_writes, pulse, ch=None):
    """apply per-frame writes to a pulse model; -> [(period, volume, duty)] per frame"""
    ch = ch or Pulse(ones_complement=(pulse == 1))
    out = []
    for w in frames_writes:
        for r, v in w: ch.write(r, v)
        # the APU's 4-step sequence: quarter, quarter + half, quarter, quarter + half per frame;
        # sampled between the two half clocks
        ch.quarter(); ch.quarter(); ch.half()
        out.append(ch.output())
        ch.quarter(); ch.quarter(); ch.half()
    return out

def smb3_sound(name):
    """-> (stream: per-frame writes, target: what the channel plays per frame), without SMB3's
    silent lead-in and tail (the music gets its channel back sooner)"""
    w = smb3_writes(name)
    heard = hear(w, SOUNDS[name][1])
    a = next(i for i, h in enumerate(heard) if h[1])
    b = max(i for i, h in enumerate(heard) if h[1]) + 1
    assert all(not x for x in w[:a]), name        # nothing written before the first sound
    return w[a:b], heard[a:b]

# ------------------------------------------------------------------- MM4 side ---
def encode_stream(writes):
    out = []
    for w in writes:
        regs = {}
        for r, v in w: regs[r] = v                 # within a frame only the last write counts
        out.append(sum(1 << r for r in regs))
        out += [regs[r] for r in sorted(regs)]
    return out

def placeholder(n, pulse, priority):
    """MM4 sound effect: priority, one rest record of n frames on the pulse, end"""
    return [priority, 0x02, 0xFF, n - 1, 0x01 if pulse == 1 else 0x02, 0x05, 0x00, 0x00, 0x00, 0x80]

def driver_frames(sid, n, rom_path="build/mm4quote.nes"):
    """play sound id sid through the built ROM's driver (and the frame hook); -> per frame
    [(register, value)] written to each pulse (0: $4000-$4003, 1: $4004-$4007)"""
    import cpu6502
    rom = open(rom_path, "rb").read()[16:]
    c = cpu6502.CPU(banks=(0x1E, 0x1F), rom=rom)
    c.a = sid; c.call(0x8003)
    out = []
    for _ in range(n):
        s = len(c.apu); c.call(0x8000)
        out.append([[(a - 0x4000 - 4 * k, v) for _, a, v in c.apu[s:] if 0x4000 + 4 * k <= a < 0x4004 + 4 * k] for k in (0, 1)])
    return out, c

def emit(sounds):
    L = ["; generated by tools/mario_sfx.py from SMB3 (PRG028 player/level sounds) - do not edit",
         "bank $1E",
         "org $8000                       ; the driver's frame entry (was JMP $806C)",
         "  JMP Mario_SfxFrame",
         "org $8106                       ; the driver's play entry (CMP #$F0 / BCC / JMP $81AE)",
         "  JMP Mario_SfxPlay", "  NOP", "  NOP", "  NOP", "  NOP",
         "org $8A51                       ; track $07 (Dust Man's stage song, its data reused below)",
         "  db $9F,$AB                     ; -> track $05's header (Dive Man's song, also cut)",
         "bank $1F", f"org ${DATA_START:04X}                       ; track $07's old song data (Dust Man's stage, cut)",
         "Mario_SfxPlay:",
         "  CMP #$F0", "  BCC +", "  JMP $81AE                      ; driver commands, as before", "+",
         f"  CMP #${FIRST_ID:02X}", "  BCC .native", f"  CMP #${FIRST_ID + len(sounds):02X}", "  BCS .native",
         f"  SBC #${FIRST_ID - 1:02X}                      ; C = 0 here: A - ${FIRST_ID:02X}",
         "  TAX",
         "  LDA Mario_SfxPrio,x            ; the driver takes it (priority >= the current one's)?",
         "  CMP $CE",
         "  BCC .start                     ; no: the driver turns it down itself",
         "  LDA Mario_SfxBase,x",
         "  STA $60D5",
         "  LDA Mario_SfxStreamLo,x",
         "  STA $60D1",
         "  LDA Mario_SfxStreamHi,x",
         "  STA $60D2",
         "  LDA Mario_SfxHoldLo,x",
         "  CLC",
         "  ADC #9                         ; the placeholder's end byte",
         "  STA $60D3",
         "  LDA Mario_SfxHoldHi,x",
         "  ADC #0",
         "  STA $60D4",
         ".start:",
         "  LDY Mario_SfxHoldLo,x",
         "  LDA Mario_SfxHoldHi,x",
         "  JSR $803A                      ; header address -> $C1/$C2, A = its first byte (priority)",
         "  JMP $8129                      ; the driver's own sound-effect start",
         ".native:", "  JMP $810D",
         "",
         "Mario_SfxFrame:",
         "  JSR $806C                      ; the driver's frame",
         "  LDA $D1                        ; still our placeholder? (0: no sound effect)",
         "  BEQ .rts",
         "  CMP $60D4",
         "  BNE .rts",
         "  LDA $D0",
         "  CMP $60D3",
         "  BNE .rts",
         "  LDA $60D1                      ; this frame's SMB3 writes",
         "  STA $C1",
         "  LDA $60D2",
         "  STA $C2",
         "  LDY #0",
         "  LDA ($C1),y                    ; mask: registers 0-3",
         "  STA $C3",
         "  INY",
         "  LDX $60D5",
         "-",
         "  LSR $C3",
         "  BCC +",
         "  LDA ($C1),y",
         "  STA $4000,x",
         "  INY",
         "+",
         "  INX",
         "  LDA $C3",
         "  BNE -",
         "  TYA",
         "  CLC",
         "  ADC $60D1",
         "  STA $60D1",
         "  BCC .rts",
         "  INC $60D2",
         ".rts:",
         "  RTS",
         ""]
    names = list(sounds)
    def tab(label, vals): L.extend([f"{label}:", "  db " + ",".join(vals)])        # xkas: no db after a label
    tab("Mario_SfxPrio", [f"${SOUNDS[n][2]:02X}" for n in names])
    tab("Mario_SfxBase", [f"${4 * (SOUNDS[n][1] - 1):02X}" for n in names])
    tab("Mario_SfxStreamLo", [f"MarioSfx_{n}_stream" for n in names])
    tab("Mario_SfxStreamHi", [f"MarioSfx_{n}_stream>>8" for n in names])
    tab("Mario_SfxHoldLo", [f"MarioSfx_{n}" for n in names])
    tab("Mario_SfxHoldHi", [f"MarioSfx_{n}>>8" for n in names])
    for i, n in enumerate(names):
        hold, stream = sounds[n]
        L.append(f"MarioSfx_{n}:                  ; id ${FIRST_ID + i:02X} ({SOUNDS[n][0]}): placeholder, {hold[3] + 1} frames")
        L.append("  db " + ",".join(f"${v:02X}" for v in hold))
        L.append(f"MarioSfx_{n}_stream:")
        for k in range(0, len(stream), 16): L.append("  db " + ",".join(f"${v:02X}" for v in stream[k:k + 16]))
    L.append(f"  warnpc ${DATA_END:04X}")
    L += [""] + [f"define SFX_MARIO_{n.upper()} ${FIRST_ID + i:02X}" for i, n in enumerate(names)]
    OUT.write_text("\n".join(L) + "\n")

def check(targets, rom_path="build/mm4quote.nes"):
    """the built ROM's driver (+ hook) plays each sound as the SMB3 model hears it, and lets the
    channel go when it ends; -> list of failures"""
    bad = []
    for i, (name, tgt) in enumerate(targets.items()):
        pulse = SOUNDS[name][1]
        got, _ = driver_frames(FIRST_ID + i, len(tgt) + 3, rom_path)
        heard = hear([g[pulse - 1] for g in got], pulse)
        for f, want in enumerate(tgt):
            p, v, d = heard[f]
            if v != want[1] or (want[1] and (p, d) != (want[0], want[2])):
                bad.append(f"{name} frame {f}: in game {(p, v, d)} SMB3 {tuple(want)}"); break
        if heard[len(tgt)][1] or heard[len(tgt) + 1][1]:
            bad.append(f"{name}: still sounding after its end {heard[len(tgt):]}")
    return bad

def wav(frames_list, path):
    import apu_render
    regs = [[(0, 0x4000, d | 0x30 | v), (0, 0x4002, p & 255), (0, 0x4003, p >> 8 | 8), (0, 0x4015, 1)] for p, v, d in frames_list]
    regs += [[(0, 0x4000, 0x30)]] * 10
    apu_render.render(regs, path)

if __name__ == "__main__":
    if SMB3.is_dir():
        sounds, targets = {}, {}
        for n, (_, pulse, prio) in SOUNDS.items():
            w, t = smb3_sound(n)
            sounds[n] = (placeholder(len(w), pulse, prio), encode_stream(w))
            targets[n] = [list(x) for x in t]
        emit(sounds)
        JSON.write_text(json.dumps(targets) + "\n")
        print("Mario SFX:", ", ".join(f"{n} {len(targets[n])} frames" for n in sounds),
              f"({sum(len(a) + len(b) for a, b in sounds.values())} bytes)")
    else:
        print("Mario SFX: SMB3_DIR absent; keeping committed", OUT)
    if len(sys.argv) > 2 and sys.argv[1] == "wav":
        targets = json.loads(JSON.read_text())
        d = Path(sys.argv[2]); d.mkdir(parents=True, exist_ok=True)
        for i, (n, t) in enumerate(targets.items()):
            wav([tuple(f) for f in t], str(d / f"{n}_smb3_model.wav"))
            got, _ = driver_frames(FIRST_ID + i, len(t) + 2)
            wav(hear([g[SOUNDS[n][1] - 1] for g in got], SOUNDS[n][1]), str(d / f"{n}_ingame.wav"))
        print("WAVs in", d)
