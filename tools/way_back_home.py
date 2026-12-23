"""CSE2 Ending.org (The Way Back Home, the song Credit.tsc starts with !0033) as the ending theme: the train ride with the
staff's names (MM4's track $0B; the scene now asks for $13) and on through the credits after it without a break, in the manner
of track $13 -> hack/gen/way_back_home.asm. Traits taken over from track $13 (docs/MUSIC.md has the list): plucked instrument $0D
on the lead with $03 for held notes, a $0C second pulse (parallel harmony, then a detuned echo), lead duty 75% then 50%, gates
under full length, a triangle bass with tom drops (instrument $04) in its rests, and noise drum rolls into new sections.

Sections, in Organya steps (6 driver ticks each; 96 of intro, then a loop of 1152, as the source):
    0- 96 intro     pulses: the two chord voices in parallel
   96-480 A         pulse 1 melody (75%); pulse 2 the chord, one tone per strike in turn
  480-672 A again   pulse 1 melody (50%); pulse 2 a chord tone under each melody note
  672-864           pulse 1 melody; pulse 2 its echo, detuned and softer
  864-1056 bridge   pulses: the two chord voices in parallel
 1056-1248 outro    pulse 1 long melody notes (75%); pulse 2 the chord in turn
    python3 -I tools/way_back_home.py
"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from pathlib import Path
import music, straight_ahead as SA, voices

ORG = 'CSE2/assets/resources/ORG/Ending.org'
OUT = Path('hack/gen/way_back_home.asm')
TRACK = 0x13
HEADER_BANK, HEADER = 0x1D, 0xC059              # the stock credits song's own header place: Running_Init knows the song by it
T = 6                                           # driver ticks per Organya step
TEMPO = round(T * 256 / 4.2)                    # the source's 70 ms a step
FPS = 256 * T / TEMPO                           # frames per step
INTRO, END = 96, 1248
# Fortress_Read song 7's $Dxxx and $Exxx pages (Mad Forest only uses its $Cxxx page): (bank, address, song address, bytes)
BINS = ((0x4D, 0xB721, 0xD721, 2271), (0x4E, 0xBD08, 0xED08, 760))
UNIT = 48 * T


def style(gate, vol, inst, duty, detune=0):
    return (6, gate, 7, vol, 8, inst, 0x18, duty, 0x0C, detune)


STYLES = {
    'lead75': style(0xC8, 12, 0x0D, 0xC0), 'held75': style(0xC8, 12, 0x03, 0xC0),
    'lead50': style(0xC8, 12, 0x0D, 0x80), 'held50': style(0xC8, 12, 0x03, 0x80),
    'riff': style(0xC8, 11, 0x0D, 0xC0), 'riff2': style(0xC8, 10, 0x0C, 0x40),
    'comp': style(0xB4, 10, 0x0C, 0x40), 'under': style(0xC8, 10, 0x0C, 0x40),
    'echo': style(0xC8, 9, 0x0D, 0x80, 0xFF),
    'bass': (6, 0xC8, 8, 0x00), 'tom': (6, 0xFF, 8, 0x04),
    'kick': (6, 0xF0, 7, 10, 8, 0x01), 'snare': (6, 0xF0, 7, 10, 8, 0x01), 'hat': (6, 0x8C, 7, 6, 8, 0x01),
    'open': (6, 0xFA, 7, 7, 8, 0x01), 'perc': (6, 0xC8, 7, 7, 8, 0x01), 'roll': (6, 0xF0, 7, 9, 8, 0x01),
}
# drum track -> (rank, noise pitch p = 16 - period index, style)
DRUMS = {9: (0, 7, 'snare'), 8: (1, 5, 'kick'), 11: (2, 13, 'open'), 13: (3, 10, 'perc'), 10: (4, 13, 'hat')}
ROLL = (10, 10, 10, 8, 8, 8, 7, 7, 5, 7, 5, 5)  # the tom roll that opens MM4's song, one hit a step
ROLLS = (96, 480, 864, 1056, 1248)              # sections it leads into


def parts(org):
    """the source's parts as [(step, length, midi)]: 3 melody, 4 upper and 1 lower chord voice, 2 bass (raised to MM4's range)"""
    up = {1: 24, 2: 36, 3: 24, 4: 24}
    return {i: sorted((s, min(l, END - s), k + up[i]) for s, l, k, v in music.org_notes(org['tracks'][i]) if s < END) for i in up}


def mono(ev):
    """sorted, each event cut where the next one starts"""
    ev = sorted(ev, key=lambda e: e[0])
    return [(t, min(n, (ev[i + 1][0] if i + 1 < len(ev) else END * T) - t), k, st) for i, (t, n, k, st) in enumerate(ev)]


def arrangement(org):
    """-> {channel: [(tick, ticks, midi or noise pitch, style)]}"""
    N = parts(org)
    melody, high, low = N[3], N[4], N[1]
    ev = {'p1': [], 'p2': [], 'tri': [], 'noise': []}

    def put(ch, s, l, k, st): ev[ch].append((s * T, l * T, k, st))

    for s, l, k in melody:
        duty = 50 if 480 <= s < 864 else 75
        put('p1', s, l, k, f"{'held' if l >= 12 else 'lead'}{duty}")

    def rest_of_melody(s, l):
        """the part of a chord strike before the next melody note"""
        return min([l] + [m - s for m, _, _ in melody if s <= m < s + l])

    for a, b in ((0, INTRO), (864, 1056)):
        for s, l, k in high:
            if a <= s < b and (n := rest_of_melody(s, l)): put('p1', s, n, k, 'riff')
        for s, l, k in low:
            if a <= s < b: put('p2', s, l, k, 'riff2')
    lower = {s: k for s, l, k in low}
    for a, b in ((96, 480), (1056, END)):       # the chord, its two tones on alternate strikes
        for i, (s, l, k) in enumerate(n for n in high if a <= n[0] < b):
            put('p2', s, l, lower.get(s, k) if i % 2 else k, 'comp')

    def chord(s):
        """pitch classes of the chord sounding at step s"""
        return {k % 12 for part in (high, low) for t, l, k in part if t <= s < t + l} or \
               {max(n for n in part if n[0] <= s)[2] % 12 for part in (high, low)}

    for s, l, k in melody:
        if 480 <= s < 672:                      # a chord tone 3 to 9 semitones below
            tones = chord(s)
            put('p2', s, l, next(m for m in (k - d for d in (4, 3, 5, 7, 8, 9, 6, 2, 10)) if m % 12 in tones or m == k - 10), 'under')
        elif 672 <= s < 864:
            put('p2', s + 3, l, k, 'echo')

    bass = N[2]
    for s, l, k in bass: put('tri', s, l, k, 'bass')
    busy = {x for s, l, k in bass for x in range(s, s + l)}
    for s in sorted({s for t in (8, 9) for s, *_ in music.org_notes(org['tracks'][t]) if s < END}):
        if s not in busy and s + 1 not in busy: put('tri', s, 2, 67, 'tom')     # a drop from G4 where the bass rests

    hits = {}
    for t, (rank, p, st) in DRUMS.items():
        for s, *_ in music.org_notes(org['tracks'][t]):
            if s < END and (s not in hits or rank < hits[s][0]): hits[s] = (rank, p, st)
    for b in ROLLS:
        for i, p in enumerate(ROLL): hits[b - len(ROLL) + i] = (0, p, 'roll')
    at = sorted(hits) + [END]
    for s, nxt in zip(at, at[1:]): put('noise', s, min(nxt - s, 6), hits[s][1], hits[s][2])
    return {ch: mono(e) for ch, e in ev.items()}


def pack_song(org):
    """-> ([(bin index, offset, bytes)] per channel, [song address of each channel])"""
    A = arrangement(org)
    music.DIFF_STYLES = True
    raws = []
    for name, ev in A.items():
        kind = name if name in ('tri', 'noise') else 'pulse'
        head = [4, 0] + ([5, TEMPO >> 8, TEMPO & 255, 10, 0] if name == 'p1' else [])
        intro = voices.pack(ev, kind, STYLES, 0, INTRO * T, head, UNIT)
        loop = [('J', x[1] + len(intro)) if isinstance(x, tuple) else x
                for x in voices.pack(ev, kind, STYLES, INTRO * T, END * T, [], UNIT)]
        raws.append((name, intro + loop + [0x16, ('J', len(intro)), 0]))
    music.DIFF_STYLES = False
    # the longest channels first, each whole into the first place with room
    used = [0] * len(BINS)
    place = {}
    for name, raw in sorted(raws, key=lambda r: -len(r[1])):
        i = next((i for i, b in enumerate(BINS) if used[i] + len(raw) <= b[3]), None)
        assert i is not None, ('no room', name, len(raw), used)
        place[name] = (i, used[i]); used[i] += len(raw)
    out, starts = [], []
    for name, raw in raws:
        i, off = place[name]
        start = BINS[i][2] + off
        it, blob = iter(raw), []
        for x in it:
            if isinstance(x, tuple): blob += [(start + x[1]) >> 8, (start + x[1]) & 255]; next(it)
            else: blob.append(x)
        out.append((i, off, blob)); starts.append(start)
        print(f'Way Back Home {name}: {len(A[name])} notes, {len(blob)} bytes at ${BINS[i][0]:02X}:${BINS[i][1] + off:04X}')
    print('Way Back Home: ' + ', '.join(f'{used[i]} of {b[3]} bytes in bank ${b[0]:02X}' for i, b in enumerate(BINS)))
    return out, starts


def main():
    blobs, starts = pack_song(music.read_org(ORG))
    L = ['; generated by tools/way_back_home.py from CSE2 Ending.org - do not edit',
         f'define CREDITS_HEADER_HI ${HEADER >> 8:02X}']

    def db(raw): L.extend('  db ' + ','.join(f'${v:02X}' for v in raw[i:i + 16]) for i in range(0, len(raw), 16))

    L += [f'bank ${HEADER_BANK:02X}', f'org ${HEADER - 0x2000:04X}']
    db([0] + [b for a in starts for b in (a >> 8, a & 255)])
    for i, off, blob in blobs:
        L += [f'bank ${BINS[i][0]:02X}', f'org ${BINS[i][1] + off:04X}']; db(blob)
        if off + len(blob) == max(o + len(b) for j, o, b in blobs if j == i):
            L.append(f'  warnpc ${BINS[i][1] + BINS[i][3] + 1:04X}' if BINS[i][1] + BINS[i][3] < 0xC000 else '  ; ends the bank')
    # one song from the train ride to the fade at the end of the credits ($1B:$84E4): no fade and no new start between them
    L += ['bank $1B', 'org $81D1                       ; the train ride: LDA #$0B, its own song before', f'  db ${TRACK:02X}',
          'org $82FE                       ; its end: LDA #$F6 (fade) / JSR Play_Music', '  NOP', '  NOP', '  NOP', '  NOP', '  NOP',
          'org $8364                       ; the roll call: LDA #$13 / JSR Play_Music', '  NOP', '  NOP', '  NOP', '  NOP', '  NOP']
    OUT.write_text('\n'.join(L) + '\n')
    print(OUT, sum(len(b) for _, _, b in blobs), 'bytes')


if __name__ == '__main__': main()
