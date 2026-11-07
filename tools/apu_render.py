# Run MM4's own sound driver (banks $1E/$1F) on the 6502 interpreter and
# render what it writes to the APU into a WAV, so music can be checked
# without an emulator.
#   python3 tools/apu_render.py <track id hex> <seconds> out.wav [rom]
import os, sys, struct, math
sys.path.insert(0, os.path.dirname(__file__))

def run_driver(track, frames, rom_path="build/mm4quote.nes", sram=None, stage=0):
    """stage: $22 (track $11 is the MM11 theme on Robot Master stages 0-7, else Eyes of Flame)"""
    os.environ["ROM"] = rom_path
    import importlib, cpu6502
    importlib.reload(cpu6502)
    c = cpu6502.CPU(banks=(0x1E, 0x1F))
    if sram is not None:
        c.sram[:len(sram)] = sram
    c.ram[0x22] = stage
    c.a = track
    c.call(0x8003)                       # play
    per_frame = []
    for f in range(frames):
        start = len(c.apu)
        c.call(0x8000)                   # one frame of the driver
        per_frame.append(c.apu[start:])
    return per_frame

DUTY = [[0, 1, 0, 0, 0, 0, 0, 0], [0, 1, 1, 0, 0, 0, 0, 0], [0, 1, 1, 1, 1, 0, 0, 0], [1, 0, 0, 1, 1, 1, 1, 1]]
TRI = [15 - i for i in range(16)] + list(range(16))
NOISE_P = [4, 8, 16, 32, 64, 96, 128, 160, 202, 254, 380, 508, 762, 1016, 2034, 4068]
CPU_HZ = 1789773

def channel_states(per_frame):
    regs = [0] * 0x18
    out = []
    for writes in per_frame:
        for _, a, v in writes:
            regs[a - 0x4000] = v
        out.append(list(regs))
    return out

def render(per_frame, path, rate=44100):
    states = channel_states(per_frame)
    spf = rate / 60.0
    samples = []
    ph = [0.0, 0.0, 0.0, 0.0]
    lfsr = 1
    for r in states:
        n = int(round(spf))
        p1 = (r[2] | (r[3] & 7) << 8); p2 = (r[6] | (r[7] & 7) << 8)
        tri_p = (r[0xA] | (r[0xB] & 7) << 8)
        en = r[0x15] if r[0x15] else 0x0F
        for _ in range(n):
            s = 0.0
            for ch, (ctl, per, idx) in enumerate(((r[0], p1, 0), (r[4], p2, 1))):
                if per >= 8 and en & (1 << ch):
                    ph[idx] = (ph[idx] + CPU_HZ / (16.0 * (per + 1)) / rate) % 1.0
                    vol = ctl & 15
                    s += 0.00752 * vol * DUTY[ctl >> 6][int(ph[idx] * 8)] * 15 / 15
            if tri_p >= 2 and r[8] & 0x7F and en & 4:
                ph[2] = (ph[2] + CPU_HZ / (32.0 * (tri_p + 1)) / rate) % 1.0
                s += 0.00851 * TRI[int(ph[2] * 32)]
            if en & 8 and r[0xC] & 15:
                period = NOISE_P[r[0xE] & 15]
                ph[3] += CPU_HZ / period / rate
                while ph[3] >= 1:
                    ph[3] -= 1
                    bit = (lfsr ^ (lfsr >> (6 if r[0xE] & 0x80 else 1))) & 1
                    lfsr = (lfsr >> 1) | (bit << 14)
                s += 0.00494 * (r[0xC] & 15) * (0 if lfsr & 1 else 1)
            samples.append(max(-1.0, min(1.0, s * 1.6 - 0.4)))
    data = b"".join(struct.pack("<h", int(x * 30000)) for x in samples)
    with open(path, "wb") as f:
        f.write(b"RIFF" + struct.pack("<I", 36 + len(data)) + b"WAVEfmt " +
                struct.pack("<IHHIIHH", 16, 1, 1, rate, rate * 2, 2, 16) + b"data" + struct.pack("<I", len(data)) + data)

def notes(per_frame, ch=0):
    """per frame (period, volume) for a pulse channel / triangle (ch 2)"""
    out = []
    for r in channel_states(per_frame):
        if ch < 2:
            out.append(((r[2 + 4 * ch] | (r[3 + 4 * ch] & 7) << 8), r[4 * ch] & 15))
        else:
            out.append(((r[0xA] | (r[0xB] & 7) << 8), r[8] & 0x7F))
    return out

if __name__ == "__main__":
    track = int(sys.argv[1], 16)
    secs = float(sys.argv[2])
    rom = sys.argv[4] if len(sys.argv) > 4 else "build/vanilla.nes"
    pf = run_driver(track, int(secs * 60), rom)
    render(pf, sys.argv[3])
    print(f"rendered track ${track:02X}, {secs}s, {sum(len(w) for w in pf)} APU writes -> {sys.argv[3]}")
