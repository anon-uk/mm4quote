#!/bin/sh
# Assemble Mega Man 3 (U) from the user's reference disassembly with this repo's own xkas
# (never the repository's xkas.exe) into the ignored build/mm3/mm3.nes. Reference data only:
# never commit it. Source: https://github.com/refreshing-lemonade/megaman3-disassembly
set -e
cd "$(dirname "$0")/.."
SRC=build/references/megaman3-disassembly
[ -d "$SRC" ] || git clone -q --depth 1 https://github.com/refreshing-lemonade/megaman3-disassembly "$SRC"
mkdir -p build/mm3
cp "$SRC/mm3.nes" build/mm3/mm3.nes            # the repository's 16-byte iNES header
(cd "$SRC" && "$OLDPWD/tools/bin/xkas" -o "$OLDPWD/build/mm3/mm3.nes" assemble.asm)
sha1sum build/mm3/mm3.nes
