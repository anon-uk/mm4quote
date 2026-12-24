"""The AI agents' sounds (hack/agents.asm, "sounds"): register streams for pulse 2, the triangle and the noise.

hack/gen/mario_sfx.asm plays such a stream while a silent placeholder holds the channels in MM4's driver. The driver's banks
are full, so the fight copies its player and these streams to RAM ($7900-$7CFF, $7E00-$7EFF, only used by other stages) when it begins.
    python3 -I tools/agents_sfx.py        writes hack/gen/agents_sfx.asm
Stream: per frame a mask byte (bit n: register n from $4004, or from $4008), then the values.
Data of a sound: priority, channels (2 pulse 2, 4 triangle, 8 noise), frames - 1, stream. Test: tools/test_agents_sfx.py
"""
import sys
from pathlib import Path

FIRST, RAM, CODE = 0x57, 0x7900, 0x80
PARTS = (0x6C, 0x200), (0x6B, 0x200), (0x6D, 0x100)        # bank ($8EC0, map screens that no Plains room uses), bytes; to $7900, $7B00, $7E00
CPU = 1789773
def slide(a, b, n): return [a * (b / a) ** (i / max(n - 1, 1)) for i in range(n)]
def fade(v, n, to=0): return [round(v + (to - v) * i / max(n - 1, 1)) for i in range(n)]
def P(freqs, vols, duty=2): return ('P', list(freqs), list(vols), duty)          # pulse 2: pitch and volume per frame (0 Hz: as before)
def T(freqs): return ('T', list(freqs))                                         # triangle: pitch, 0 = silent
def N(periods, vols, metal=0): return ('N', list(periods), list(vols), metal)    # noise: 0 (hiss) - 15 (rumble)
def each(n, *v): return [x for x in v for _ in range(n)]
C = 523.25                                                                       # C5
def st(*n): return [C * 2 ** (k / 12) for k in n]

SOUNDS = {                                                                       # name: (priority, parts)
 # voices: Clawd growls low, Codex chirps, Gemini rings on the triangle
 'CLAWD': (8, P(slide(150, 330, 5) + slide(330, 240, 4), [9, 11, 12, 12, 11, 9, 7, 5, 2], 2)),
 'CODEX': (8, P(each(3, *st(12, 19)) + [0] + each(3, *st(24)), [9, 7, 5, 9, 7, 5, 0, 9, 6, 3], 1)),
 'STAR': (8, T(each(2, *st(12, 16, 19, 24, 28, 31)))),
 'CLAWD_OUT': (9, P(slide(330, 70, 24), [12, 12, 8, 8] * 4 + fade(9, 8), 2)),
 'CODEX_OUT': (9, P(each(4, *st(24, 19, 15, 12, 7, 3)), [10, 10, 6, 6] * 6, 1)),
 'STAR_OUT': (9, T(each(3, *st(31, 28, 24, 19, 16, 12, 7, 0)))),
 # the prompt
 'KEY': (1, N([3, 5], [5, 2])),
 'ENTER': (8, P(slide(300, 1500, 10), fade(9, 10, 3), 0), ),
 'LEAVE': (8, P(slide(1500, 260, 12), fade(9, 12, 3), 0), ),
 'DONE': (8, P(each(4, *st(12, 19)) + [0] * 6, [9, 7, 6, 4, 10, 8, 6, 5, 4, 3, 2, 2, 1, 1], 2)),
 'FAST': (9, P(each(4, *st(0, 7, 12, 4, 12, 16, 12, 24)), [11, 11, 7, 7] * 8, 1)),
 'QUOTA': (9, P((each(8, 116.5) + [0] * 4) * 3, ([12] * 8 + [0] * 4) * 3, 0)),
 'LAND': (7, T([130, 90, 60, 0, 0]), N([9, 11, 13, 13, 13], [9, 6, 4, 2, 0])),
 # the commands
 'MARK': (8, P(each(3, *st(24)) + [0] + each(3, *st(24)), [9, 7, 4, 0, 9, 7, 4], 1)),
 'CLOSE': (8, T([70, 56] * 4 + [48, 40, 0]), N([13, 11, 13, 11, 13, 11, 13, 11, 14, 14, 14], [6, 8, 6, 8, 7, 9, 7, 9, 12, 7, 3])),
 'WARN': (8, N([4, 7, 3, 8, 4, 6, 3, 8, 4, 7, 3, 6, 3, 5, 2, 4], [2, 5, 3, 6, 3, 7, 4, 7, 4, 8, 5, 8, 5, 9, 6, 9])),
 'FIRE': (9, T(slide(110, 45, 12) + [0] * 14), N([10, 8, 11, 9, 12, 9, 11, 10, 12, 10] * 3, fade(14, 26, 1))),
 'DROP': (8, P(slide(1900, 420, 16), fade(8, 16, 3), 2)),
 'HIT': (7, T([190, 110, 60, 0]), N([6, 9, 12, 12], [9, 6, 3, 0])),
 'CHARGE': (8, P([x for f in slide(180, 900, 5) for x in (f, f, f * 1.5, f * 1.5)], fade(4, 20, 9), 0)),
 'THUNDER': (9, T([240, 120, 180, 90, 130, 65, 90, 45, 60, 40] + [0] * 16), N([0, 5, 1, 8, 3, 10, 6, 12, 9, 13] + [11, 14, 12, 13, 14, 12] * 2 + [14] * 4, [15, 13, 15, 12, 14, 12, 13, 11, 12, 11] + fade(11, 16, 0))),
 'PUSH': (8, T([80, 62, 80, 62, 80, 62, 50, 45, 0]), N([13, 12, 13, 12, 13, 13, 14, 14, 14], [10, 8, 9, 7, 7, 5, 4, 2, 0])),
 'GREP': (8, P(slide(700, 2100, 4) + slide(2100, 1200, 5), fade(9, 9, 2), 0)),
 'MERGE': (8, T(each(3, 98, 147) + [196] * 8 + [0]), N([10] * 2 + [8] * 2 + [12] * 11, [9, 5, 8, 4] + fade(3, 11, 0))),
 'TWINKLE': (7, P(each(2, *st(36, 31, 28, 24)), [7, 5, 7, 5, 6, 4, 4, 2], 1)),
 'ORBIT': (8, T([f * (1 + .06 * (-1) ** (i // 2)) for i, f in enumerate(slide(260, 1040, 24))])),
 'PING': (8, P([1175] * 20, [11, 9, 9, 7, 5, 4, 3, 2, 1, 0, 0, 5, 5, 3, 3, 2, 2, 1, 1, 0], 2)),
 'SINE': (7, T([440 * 2 ** (__import__('math').sin(i * .7) * 5 / 12) for i in range(14)])),
}

def encode(parts):
    """-> channels, frames - 1, stream bytes; only what changes is written"""
    kinds = {p[0]: p for p in parts}; n = max(len(p[1]) for p in parts); chan = sum({'P': 2, 'T': 4, 'N': 8}[k] for k in kinds)
    assert chan in (2, 4, 8, 12); last, frames, sounding = {}, [], {}
    for i in range(n + 1):                                                       # one more frame: silence
        w = {}
        if n > 11 and i % 2 and i < n: frames.append(w); continue                # long ones change every other frame: half the bytes
        def put(r, v, always=False):
            if always or last.get(r) != v: w[r] = v; last[r] = v
        if 'P' in kinds:
            _, f, v, duty = kinds['P']; vol = v[i] if i < n else 0; put(0, duty << 6 | 0x30 | vol)
            if i == 0: put(1, 8)
            if i < n and f[i]:
                t = round(CPU / 16 / f[i]) - 1; assert 8 <= t < 2048, f[i]; put(2, t & 255); put(3, 8 | t >> 8)
        if 'T' in kinds:
            f = kinds['T'][1]; q = f[i] if i < len(f) else 0; put(0, 0xFF if q else 0x80)
            if q: t = round(CPU / 32 / q) - 1; assert 2 <= t < 2048; put(2, t & 255); put(3, 8 | t >> 8)
        if 'N' in kinds:
            _, p, v, metal = kinds['N']; vol = v[i] if i < len(v) else 0; put(4, 0x30 | vol)
            if i < len(p): put(6, metal << 7 | p[i])
            if i == 0: put(7, 8)
        frames.append(w)
    return chan, n + 1, [b for w in frames for b in (sum(1 << r for r in w), *(w[r] for r in sorted(w)))]

def image():
    """-> the RAM: pointers (low, high) behind the player, then the sounds; none lies across the fight's own variables"""
    ram = bytearray(sum(n for _, n in PARTS)); at = CODE + 2 * len(SOUNDS); count = len(SOUNDS)
    for i, (name, (priority, *parts)) in enumerate(SOUNDS.items()):
        chan, n, stream = encode(parts); d = [priority, chan, n - 1, *stream]
        if at < 0x400 < at + len(d): at = 0x400
        address = RAM + at if at < 0x400 else 0x7E00 + at - 0x400
        assert at + len(d) <= len(ram), (name, at + len(d)); ram[at:at + len(d)] = d; ram[CODE + i], ram[CODE + count + i] = address & 255, address >> 8; at += len(d)
    return ram, at

def main():
    assert FIRST + len(SOUNDS) == 0x73                                            # hack/wire_sfx.asm
    ram, used = image(); out = ['; generated by tools/agents_sfx.py']; at = 0
    Path('hack/gen/agents_sfx_defs.asm').write_text('\n'.join([*out, *(f'define SFX_{k} ${FIRST + i:02X}' for i, k in enumerate(SOUNDS)), f'define AGS_COUNT ${len(SOUNDS):02X}']) + '\n')
    for bank, n in PARTS:
        skip = CODE if at == 0 else 0; d = ram[at + skip:at + n]; at += n
        out += [f'bank ${bank:02X}', f'org ${0x8EC0 + skip:04X}', *('  db ' + ','.join(f'${b:02X}' for b in d[i:i + 24]) for i in range(0, len(d), 24))]
    Path('hack/gen/agents_sfx.asm').write_text('\n'.join(out) + '\n')
    print(f"agents' sounds: {len(SOUNDS)}, {used} of {len(ram)} bytes")

if __name__ == '__main__': main()
