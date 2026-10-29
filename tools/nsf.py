# NSF reader / player on the 6502 interpreter (tools/cpu6502.py): runs a track's INIT and
# PLAY routines with NSF bank switching ($5FF8-$5FFF, 4 KB pages) and logs, per frame, the
# writes to the 2A03 APU ($4000-$4017) and the VRC6 expansion ($9000-$9003, $A000-$A002,
# $B000-$B002). render() mixes a rough WAV of both, for checking which track is which and
# what the arrangement must cover.
#   python3 -I tools/nsf.py <file.nsf> <track 1..n> <seconds> out.wav
import os, struct, sys, math
sys.path.insert(0, os.path.dirname(__file__))
from cpu6502 import CPU

class NSF:
    def __init__(self, path):
        d = open(path, "rb").read()
        assert d[:5] == b"NESM\x1a", "not an NSF"
        self.songs, self.start = d[6], d[7]
        self.load, self.init, self.play = struct.unpack_from("<HHH", d, 8)
        self.title = d[0x0E:0x2E].split(b"\0")[0].decode("latin1")
        self.artist = d[0x2E:0x4E].split(b"\0")[0].decode("latin1")
        self.speed = struct.unpack_from("<H", d, 0x6E)[0]
        self.banks = list(d[0x70:0x78])
        self.expansion = d[0x7B]
        pad = self.load & 0xFFF
        self.data = bytes(pad) + d[0x80:]
        self.banked = any(self.banks)

class NSFCPU(CPU):
    def __init__(self, nsf):
        super().__init__(banks=(0, 0), rom=b"\0")
        self.nsf = nsf
        self.page = list(nsf.banks) if nsf.banked else [None] * 8
        self.wram = bytearray(0x2000)
        self.flat = bytearray(0x8000)
        if not nsf.banked:
            n = min(len(nsf.data) - (nsf.load & 0xFFF), 0x10000 - nsf.load)
            self.flat[nsf.load - 0x8000: nsf.load - 0x8000 + n] = nsf.data[nsf.load & 0xFFF: (nsf.load & 0xFFF) + n]
        self.vrc6 = []
    def rd(self, a):
        a &= 0xFFFF
        if a < 0x2000: return self.ram[a & 0x7FF]
        if 0x6000 <= a < 0x8000: return self.wram[a - 0x6000]
        if a < 0x8000: return 0
        if self.nsf.banked:
            p = self.page[(a - 0x8000) >> 12]
            o = p * 0x1000 + (a & 0xFFF)
            return self.nsf.data[o] if o < len(self.nsf.data) else 0
        return self.flat[a - 0x8000]
    def wr(self, a, v):
        a &= 0xFFFF; v &= 0xFF
        if a < 0x2000: self.ram[a & 0x7FF] = v
        elif 0x4000 <= a < 0x4018: self.apu.append((self.steps, a, v))
        elif 0x5FF8 <= a <= 0x5FFF: self.page[a - 0x5FF8] = v
        elif 0x6000 <= a < 0x8000: self.wram[a - 0x6000] = v
        elif a & 0xF003 in (0x9000, 0x9001, 0x9002, 0x9003, 0xA000, 0xA001, 0xA002, 0xB000, 0xB001, 0xB002):
            self.vrc6.append((self.steps, a & 0xF003, v))

def run(nsf, track, frames):
    """per frame: (apu writes, vrc6 writes)"""
    c = NSFCPU(nsf)
    for a in range(0x4000, 0x4014):
        c.wr(a, 0)
    c.wr(0x4015, 0x0F)
    c.a, c.x = track - 1, 0
    c.call(nsf.init, limit=5_000_000)
    out = []
    for _ in range(frames):
        a0, v0 = len(c.apu), len(c.vrc6)
        c.call(nsf.play, limit=2_000_000)
        out.append(([(a, v) for _, a, v in c.apu[a0:]], [(a, v) for _, a, v in c.vrc6[v0:]]))
    return out

CPU_HZ = 1789773
DUTY = [[0, 1, 0, 0, 0, 0, 0, 0], [0, 1, 1, 0, 0, 0, 0, 0], [0, 1, 1, 1, 1, 0, 0, 0], [1, 0, 0, 1, 1, 1, 1, 1]]
TRI = [15 - i for i in range(16)] + list(range(16))
NOISE_P = [4, 8, 16, 32, 64, 96, 128, 160, 202, 254, 380, 508, 762, 1016, 2034, 4068]

def channel_states(frames):
    """per frame: dict of (freq Hz or 0, volume 0-15) for p1 p2 tri noise v1 v2 saw"""
    r = [0] * 0x18; v6 = {}
    out = []
    for apu, vrc in frames:
        for a, v in apu: r[a - 0x4000] = v
        for a, v in vrc: v6[a] = v
        st = {}
        for name, base in (("p1", 0), ("p2", 4)):
            per = r[base + 2] | (r[base + 3] & 7) << 8
            st[name] = (CPU_HZ / (16 * (per + 1)) if per >= 8 else 0, r[base] & 15, r[base] >> 6)
        tp = r[0xA] | (r[0xB] & 7) << 8
        st["tri"] = (CPU_HZ / (32 * (tp + 1)) if tp >= 2 and r[8] & 0x7F else 0, 15 if r[8] & 0x7F else 0, 0)
        st["noise"] = (r[0xE] & 15, r[0xC] & 15, 0)
        for name, base in (("v1", 0x9000), ("v2", 0xA000)):
            per = v6.get(base + 1, 0) | (v6.get(base + 2, 0) & 15) << 8
            on = v6.get(base + 2, 0) & 0x80
            st[name] = (CPU_HZ / (16 * (per + 1)) if on and per else 0, v6.get(base, 0) & 15, (v6.get(base, 0) >> 4) & 7)
        per = v6.get(0xB001, 0) | (v6.get(0xB002, 0) & 15) << 8
        on = v6.get(0xB002, 0) & 0x80
        st["saw"] = (CPU_HZ / (14 * (per + 1)) if on and per else 0, (v6.get(0xB000, 0) & 63) >> 2, 0)
        out.append(st)
    return out

def render(frames, path, rate=44100):
    import wave
    import numpy as np
    sts = channel_states(frames)
    spf = rate / 60.0
    ph = {k: 0.0 for k in ("p1", "p2", "tri", "v1", "v2", "saw")}
    lfsr = 1
    buf = []
    for st in sts:
        n = int(round(spf))
        t = np.arange(n)
        s = np.zeros(n)
        for k in ("p1", "p2", "v1", "v2"):
            f, vol, duty = st[k]
            if f and vol:
                p = (ph[k] + f * t / rate) % 1.0
                if k in ("p1", "p2"):
                    w = np.array(DUTY[duty & 3])[(p * 8).astype(int)]
                else:
                    w = ((p * 16).astype(int) <= duty).astype(float)
                s += 0.0075 * vol * w
                ph[k] = (ph[k] + f * n / rate) % 1.0
        f, vol, _ = st["tri"]
        if f and vol:
            p = (ph["tri"] + f * t / rate) % 1.0
            s += 0.0085 * np.array(TRI)[(p * 32).astype(int)]
            ph["tri"] = (ph["tri"] + f * n / rate) % 1.0
        f, vol, _ = st["saw"]
        if f and vol:
            p = (ph["saw"] + f * t / rate) % 1.0
            s += 0.007 * vol * p
            ph["saw"] = (ph["saw"] + f * n / rate) % 1.0
        per, vol, _ = st["noise"]
        if vol:
            s += 0.004 * vol * (np.random.rand(n) > 0.5)
        buf.append(s)
    a = np.concatenate(buf)
    a = a - a.mean()
    a = np.clip(a / (np.abs(a).max() + 1e-9) * 0.8, -1, 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
        w.writeframes((a * 32767).astype("<i2").tobytes())

if __name__ == "__main__":
    nsf = NSF(sys.argv[1])
    print(f"{nsf.title} / {nsf.artist}: {nsf.songs} tracks, expansion {nsf.expansion:#x}")
    if len(sys.argv) > 4:
        fr = run(nsf, int(sys.argv[2]), int(float(sys.argv[3]) * 60))
        render(fr, sys.argv[4])
        print("wrote", sys.argv[4])
