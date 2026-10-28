# Arrange Cave Story's "Eyes of Flame" (CSE2 FireEye.org) for MM4's sound driver
# and make it the boss theme (track $11). Writes hack/gen/music.asm.
#
# The song is stored in expanded bank $42 and copied into battery RAM at $6100
# when the title menu is used (save.asm); MM4's driver reads it from there, so
# its code is untouched. Only track $11's 9-byte header changes.
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import music

ORG = "CSE2/assets/resources/ORG/FireEye.org"
OUT = "hack/gen/music.asm"
SRAM_ADDR = 0x6100
DATA_BANK = 0x42                     # $8000 window
TRACK = 0x11                         # MM4 boss theme
HEADER = 0xBB85                      # track $11 header in bank $1F

# styles: commands sent when a part's sound changes (instrument $08, volume $07,
# duty $18, gate $06). Instruments measured through MM4's driver (pitch + volume):
# $10 sustain with gentle vibrato, $19 slow swell, $12 sharp decay, $01 decaying hit.
# ($18 / $04 / $0E / $0F have big built-in pitch swings - avoid for melody.)
STYLES = {
    "lead":    (0x08, 0x10, 0x07, 0x0C, 0x18, 0x40, 0x06, 0xE0),   # $10: sustain + gentle vibrato
    "lead!":   (0x08, 0x10, 0x07, 0x0F, 0x18, 0x40, 0x06, 0xE0),   # accented notes
    "echo":    (0x08, 0x10, 0x07, 0x08, 0x18, 0x40, 0x06, 0xE0),   # Cave Story's track 7: lead, 1 step late, quieter
    "strings": (0x08, 0x19, 0x07, 0x0A, 0x18, 0x80, 0x06, 0xF0),   # $19: slow swell, long sustain
    "stab":    (0x08, 0x12, 0x07, 0x0B, 0x18, 0xC0, 0x06, 0xD0),   # $12: sharp hit, quick decay
    "stab-":   (0x08, 0x12, 0x07, 0x08, 0x18, 0xC0, 0x06, 0xD0),   # quieter, filling gaps
    "bass":    (0x06, 0xE0,),
    "kick":    (0x08, 0x12, 0x07, 0x0F, 0x06, 0x70),
    "snare":   (0x08, 0x01, 0x07, 0x0D, 0x06, 0x90),
    "tom":     (0x08, 0x12, 0x07, 0x0B, 0x06, 0x80),
    "hat":     (0x08, 0x01, 0x07, 0x07, 0x06, 0x40),
}
STEP = 6                                            # ticks per Organya step (a 16th note)
OCT = 12                                            # the reference NES cover sits an octave above Organya key + 24

def arrangement(org):
    T = org["tracks"]
    N = lambda i: music.org_notes(T[i])
    ls = org["loop"][0]
    def ev(ns, style, tr=0):
        return [(s * STEP, l * STEP, k + 24 + OCT + tr, style) for s, l, k, v in ns]
    def cover(ns):
        c = set()
        for s, l, *_ in ns: c.update(range(s, s + l))
        return c
    def arp(steps_ok, style, tr=0):
        """the power chord (tracks 3+4) as a fast top/bottom arpeggio, only on allowed steps"""
        out = []
        for (s, l, k, v), (s2, l2, k2, v2) in zip(N(3), N(4)):
            for i in range(0, l * STEP, 3):
                step = s + i // STEP
                if step in steps_ok:
                    out.append((s * STEP + i, 3, (k if (i // 3) % 2 == 0 else k2) + 24 + OCT + tr, style))
        return out
    lead = [(s * STEP, l * STEP, k + 24 + OCT, "lead!" if v >= 160 else "lead") for s, l, k, v in N(6)]
    echo = ev(N(7), "echo")
    strings = ev(N(5), "strings", 12)
    lead_c, echo_c, str_c = cover(N(6)), cover(N(7)), cover(N(5))
    all_steps = set(range(0, org["loop"][1]))
    intro = set(range(0, ls))
    # square 1: intro = chord top note; main = lead, chord arpeggio quietly in the lead's rests
    sq1 = ev([n for n in N(3) if n[0] < ls], "stab") + lead + arp((all_steps - intro) - lead_c, "stab-")
    # square 2: intro = chord bottom note; main = echo, else strings, else chord arpeggio
    echo_main = [e for e in echo if e[0] >= ls * STEP]
    str_main = [e for e in strings if not (set(range(e[0] // STEP, (e[0] + e[1]) // STEP)) & echo_c)]
    # strings notes overlapping the echo are cut to the parts where the echo rests
    str_cut = []
    for s, t, m, st in strings:
        run = None
        for step in range(s // STEP, (s + t) // STEP):
            if step not in echo_c:
                run = [step, 1] if run is None else [run[0], run[1] + 1]
            elif run:
                str_cut.append((run[0] * STEP, run[1] * STEP, m, st)); run = None
        if run: str_cut.append((run[0] * STEP, run[1] * STEP, m, st))
    sq2 = ev([n for n in N(4) if n[0] < ls], "stab") + echo_main + str_cut + \
          arp((all_steps - intro) - echo_c - str_c, "stab-")
    bass = ev(N(1), "bass")
    drum_style = {8: ("kick", 2), 9: ("snare", 9), 11: ("tom", 11), 10: ("hat", 15)}
    prio = {8: 0, 9: 1, 11: 2, 10: 3}
    hits = {}
    for t, (style, pitch) in drum_style.items():
        for s, l, k, v in N(t):
            if s not in hits or prio[hits[s][0]] > prio[t]:
                hits[s] = (t, pitch, style)
    order = sorted(hits)
    drums = [(s * STEP, ((order[i + 1] if i + 1 < len(order) else s + 2) - s) * STEP, hits[s][1], hits[s][2])
             for i, s in enumerate(order)]
    return [
        dict(kind="pulse", setup=[0x04, 0x00, 0x05, 0x01, 0x40, 0x0A, 0x00], events=sq1),
        dict(kind="pulse", setup=[0x04, 0x00], events=sq2),
        dict(kind="tri", setup=[0x04, 0x00, 0x08, 0x00], events=bass),
        dict(kind="noise", setup=[0x04, 0x00], events=drums),
    ]

def build():
    org = music.read_org(ORG)
    blob, starts = music.encode_arranged(org, SRAM_ADDR, arrangement(org), STYLES, STEP)
    assert SRAM_ADDR + len(blob) < 0x8000
    return org, blob, starts

if __name__ == "__main__":
    org, blob, starts = build()
    L = ["; generated by tools/eyes_of_flame.py - do not edit", "",
         f"; Eyes of Flame (Cave Story), {len(blob)} bytes, copied to ${SRAM_ADDR:04X} at the title (save.asm)",
         f"define MUSIC_PAGES {(len(blob) + 255) // 256}", f"define MUSIC_BANK ${DATA_BANK:02X}",
         f"define MUSIC_SRAM_LO ${SRAM_ADDR & 0xFF:02X}", f"define MUSIC_SRAM_HI ${SRAM_ADDR >> 8:02X}",
         f"bank ${DATA_BANK:02X}", "org $8000", "Quote_MusicData:"]
    for i in range(0, len(blob), 16):
        L.append("  db " + ", ".join(f"${b:02X}" for b in blob[i:i + 16]))
    L += ["", f"; track ${TRACK:02X} (boss theme) header: music, then the 4 channel pointers (big-endian)",
          "bank $1F", f"org ${HEADER:04X}", "  db $00, " + ", ".join(f"${a >> 8:02X}, ${a & 0xFF:02X}" for a in starts)]
    open(OUT, "w").write("\r\n".join(L) + "\r\n")
    print(f"Eyes of Flame: {len(blob)} bytes, channels at " + " ".join(f"${a:04X}" for a in starts))
