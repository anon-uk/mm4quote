# Apply symbol names from docs/labels.txt to the disassembly.
# Line format:  code_3C8130  Player_State00_Stand   ; optional comment
# '@3C8130 Name' inserts a new label at that address instead.
# Renames whole-word occurrences in every bank*.asm. A comment, if given, is
# added once above the label's definition. Safe to rerun.
import re, glob, sys

root = sys.argv[1] if len(sys.argv) > 1 else "megaman4-disassembly"
pairs = []
for raw in open("docs/labels.txt", encoding="utf-8"):
    line = raw.strip()
    if not line or line.startswith("#"):
        continue
    body, _, comment = line.partition(";")
    old, new = body.split()
    pairs.append((old, new, comment.strip()))

files = sorted(glob.glob(root + "/bank*.asm"))
texts = {f: open(f, encoding="latin-1", newline="").read() for f in files}
def insert_at(addr, new, comment):
    tag = "; $" + addr
    for f in files:
        t = texts[f]
        if new + ":" in t:
            return
        i = t.find(tag)
        if i < 0:
            continue
        start = t.rfind("\n", 0, i) + 1
        head = ("; " + comment + "\r\n" if comment else "") + new + ":\r\n"
        texts[f] = t[:start] + head + t[start:]
        return
    sys.exit("address not found: " + addr)

for old, new, comment in pairs:
    if old.startswith("@"):
        insert_at(old[1:], new, comment)
        continue
    pat = re.compile(r"(?<![A-Za-z0-9_])" + re.escape(old) + r"(?![A-Za-z0-9_])")
    for f in files:
        t = pat.sub(new, texts[f])
        if comment:
            note = "; " + comment + "\r\n"
            t = re.sub(r"(?m)^(?!; )(" + re.escape(new) + r":)", lambda m: note + m.group(1), t) if note + new + ":" not in t else t
        texts[f] = t
for f in files:
    open(f, "w", encoding="latin-1", newline="").write(texts[f])
print(f"applied {len(pairs)} labels")
