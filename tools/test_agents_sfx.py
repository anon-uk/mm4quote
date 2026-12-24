"""The AI agents' sounds through the built ROM's sound driver (CPU): each is taken, writes its stream, ends by itself, frees its channels.
    python3 -I tools/test_agents_sfx.py [OUT.wav]"""
import os, sys, wave
sys.path.insert(0, os.path.dirname(__file__))
import numpy as np
import cpu6502
from agents_sfx import CPU, FIRST, PARTS, SOUNDS, encode, image

ROM = open('build/mm4quote.nes', 'rb').read()[16:]
def ram():
    out, at = {}, 0
    for (bank, n), start in zip(PARTS, (0x7900, 0x7B00, 0x7E00)): out.update({start + i: ROM[bank * 8192 + 0xEC0 + i] for i in range(n)})
    return out
def play(sid, n):
    c = cpu6502.CPU(banks=(0x1E, 0x1F), rom=ROM)
    for a, v in ram().items(): c.wr(a, v)
    c.a = sid; c.call(0x8003); out = []
    for _ in range(n):
        s = len(c.apu); c.call(0x8000); out.append([(a, v) for _, a, v in c.apu[s:]])
    return out, c
def render(frames, rate=44100):
    """a rough picture of the sound: pulse 2, triangle, noise"""
    reg, out, ph, tph, lfsr, nph = [0] * 32, [], 0., 0., 1, 0.; NP = (4, 8, 16, 32, 64, 96, 128, 160, 202, 254, 380, 508, 762, 1016, 2034, 4068); tri_on = False
    for w in frames:
        for a, v in w:
            reg[a - 0x4000] = v
        n = rate // 60; t = (reg[7] & 7) << 8 | reg[6]; f = CPU / 16 / (t + 1); vol = reg[4] & 15; duty = (.125, .25, .5, .75)[reg[4] >> 6]
        p = (ph + f / rate * np.arange(n)) % 1; ph = (ph + f / rate * n) % 1; y = (p < duty) * vol * .0075 * 1.
        t = (reg[11] & 7) << 8 | reg[10]; f = CPU / 32 / (t + 1); p = (tph + f / rate * np.arange(n)) % 1
        if reg[8] & 0x7F: tph = (tph + f / rate * n) % 1; y = y + .0085 * np.abs(p * 30 - 15)
        nv = reg[12] & 15; per = CPU / NP[reg[14] & 15]; z = np.empty(n)
        for i in range(n):
            nph += per / rate
            while nph >= 1: nph -= 1; lfsr = lfsr >> 1 | ((lfsr ^ lfsr >> (6 if reg[14] & 0x80 else 1)) & 1) << 14
            z[i] = lfsr & 1
        out.append(y + z * nv * .005)
    return np.concatenate(out)

if __name__ == '__main__':
    bad, sound = 0, []; mem, _ = image(); at = 0
    loaded = ram(); assert bytes(loaded[0x7980 + i] for i in range(0x380)) == bytes(mem[0x80:0x400]) and bytes(loaded[0x7E00 + i] for i in range(0x100)) == bytes(mem[0x400:]), 'the sounds are not in the ROM as made'
    for i, (name, (priority, *parts)) in enumerate(SOUNDS.items()):
        chan, n, stream = encode(parts); frames, c = play(FIRST + i, n + 4); base = 0x4004 if chan & 2 else 0x4008; want, k = [], 0
        for _ in range(n):
            m = stream[k]; k += 1; w = []
            for r in range(8):
                if m >> r & 1: w.append((base + r, stream[k])); k += 1
            want.append(w)
        # the stream comes last in its frame, so its values stand
        ok = all(all(dict(f).get(a) == v for a, v in w) for f, w in zip(frames, want)) and not c.ram[0xCE] and not c.ram[0xD1]
        later = {}
        for f, w in zip(frames, want):                                             # nothing of the driver's own spoils a value that should stay
            later.update(w); ok &= all(later[a] == v for a, v in dict(f).items() if a in later)
        print('PASS' if ok else 'FAIL', f'${FIRST + i:02X}', name, n, 'frames', '' if ok else (frames[:3], want[:3], c.ram[0xCE], c.ram[0xD1])); bad += not ok
        sound += frames + [[]] * 14
    if len(sys.argv) > 1:
        y = render(sound); y = y - np.convolve(y, np.ones(1470) / 1470, 'same')
        with wave.open(sys.argv[1], 'wb') as o: o.setparams((1, 2, 44100, 0, 'NONE', '')); o.writeframes((np.clip(y * 2.2, -1, 1) * 32767).astype('<i2').tobytes())
    sys.exit(1 if bad else 0)
