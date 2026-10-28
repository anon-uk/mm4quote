#!/bin/sh
# Rebuild and confirm the ROM is still byte-identical to the original MM4 (U).
cd "$(dirname "$0")/.."
VANILLA=1 ./build.sh >/dev/null || exit 1
sum=$(shasum -a 1 build/vanilla.nes | cut -d' ' -f1)
if [ "$sum" = "2ae9a049dafc8c7577584b4b9256f7ef8932b29c" ]; then echo "OK: identical to MM4 (U)"; else echo "CHANGED: $sum"; exit 1; fi
