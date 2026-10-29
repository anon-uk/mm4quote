#!/bin/sh
# One-time setup for a fresh checkout (macOS or Linux, including cloud sessions):
#   1. builds the xkas-plus assembler into tools/bin/xkas
#   2. installs the cynes NES emulator, patched for our 1 MB MMC3 ROM, for tools/emu.py
# Safe to re-run: each step is skipped when it's already done.
set -e
cd "$(dirname "$0")/.."

if [ ! -x tools/bin/xkas ]; then
  mkdir -p tools/bin
  CXX=$(command -v clang++ || command -v g++)
  "$CXX" -std=gnu++11 -O2 -w -Itools/src/xkas-plus -o tools/bin/xkas \
    tools/src/xkas-plus/xkas.cpp tools/src/xkas-plus/libxkas/libxkas.cpp
  echo "built tools/bin/xkas"
fi

# Upstream cynes masks MMC3 PRG banks to 6 bits (512 KB); the hack needs 7.
# tools/emu.py refuses to run on an unpatched build, so this check is the same one.
if ! python3 -I tools/emu.py --check-emulator >/dev/null 2>&1; then
  CYNES_SHA=6f8d3a427484bc36684a512672f16487cfb86170
  SRC=$(mktemp -d)
  git -C "$SRC" init -q
  git -C "$SRC" fetch -q --depth 1 https://github.com/Youlixx/cynes "$CYNES_SHA"
  git -C "$SRC" checkout -q FETCH_HEAD
  git -C "$SRC" apply "$PWD/tools/patches/cynes-mmc3-1mb.patch"
  python3 -m pip install -q "$SRC" pillow
  rm -rf "$SRC"
  python3 -I tools/emu.py --check-emulator
fi
echo "setup done"
