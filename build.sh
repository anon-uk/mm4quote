#!/bin/sh
# Assemble the hack and (optionally) make a BPS patch against a clean ROM.
# Usage: ./build.sh [path/to/clean_mm4.nes]
#   VANILLA=1 ./build.sh   builds the untouched disassembly to build/vanilla.nes
set -e
cd "$(dirname "$0")"
XKAS=tools/bin/xkas
DIS=megaman4-disassembly

mkdir -p build
if [ -n "$VANILLA" ]; then
  OUT=build/vanilla.nes
  SRC="assemble.asm"
else
  OUT=build/mm4quote.nes
  python3 -I tools/eyes_of_flame.py >/dev/null   # regenerates hack/gen/music.asm
  python3 -I tools/on_to_grasstown.py >/dev/null
  python3 -I tools/strike_nsf.py        # Strike the Earth! (STRIKE_NSF optional; committed data otherwise)
  python3 -I tools/shovel2chr.py >/dev/null   # SHOVEL_SHEET optional; committed data otherwise
  python3 -I tools/stage_select.py >/dev/null   # SHOVEL_PORTRAIT/SMB3_DIR/METROID_SRC optional; committed data otherwise
  python3 -I tools/shovel_intro.py >/dev/null   # SHOVEL_POSE optional; committed data otherwise
  python3 -I tools/misery_intro.py >/dev/null
  python3 -I tools/misery2chr.py >/dev/null   # Misery sprites (CSE2, in the repo)
  python3 -I tools/weapon_gfx.py   # boss weapons: Misery rings/bats (hand-drawn), Doc (MM4 tiles)
  python3 -I tools/menu_icons.py >/dev/null   # pause-menu icons of the four new weapons
  python3 -I tools/drill_reskin.py emit   # regenerates hack/gen/plains_data.asm (Drill Man reskin)
  python3 -I tools/grasstown_enemies.py
  python3 -I tools/grasstown_reskin.py emit
  python3 -I tools/agents_sfx.py         # the agents' sounds
  python3 -I tools/datacenter_stage.py   # the data centre, its enemies and the AI agents (before doctor_stages.py: their pages)
  python3 -I tools/cossack_scene.py      # the scene after Dr. Cossack: Wily in a bubble, the Doctor
  python3 -I tools/agents_select.py      # the agents' portrait, name and introduction
  python3 -I tools/doctor_stages.py
  python3 -I tools/mario_desert_reskin.py emit   # SMB3_DIR (build/references/smb3) optional; committed data otherwise
  python3 -I tools/shovel_stage_enemies.py
  python3 -I tools/plains_art_preview.py > /dev/null
  python3 -I tools/plains_waterfalls.py > /dev/null
  python3 -I tools/plains_runtime_art.py
  python3 -I tools/doc_mm3_stages.py   # Doc Shadow plus inactive legacy stage data (needs build/mm3/mm3.nes; else committed)
  python3 -I tools/shadow_enemies.py
  python3 -I tools/docrobot_mm3weapons.py   # paired MM3 weapon art (needs build/mm3 recordings; else committed)
  python3 -I tools/docrobot2chr.py   # needs build/mm3/mm3.nes (tools/mm3_rom.sh); else committed data
  python3 -I tools/mario2chr.py   # Fire Mario (SMB3_DIR optional; committed data otherwise)
  python3 -I tools/mario_enemies.py # SMB3 Desert Land enemies (SMB3_DIR optional; committed data otherwise)
  python3 -I tools/mario_sfx.py   # Fire Mario's SMB3 sound effects (SMB3_DIR optional; committed data otherwise)
  python3 -I tools/madforest_gfx.py   # Castlevania III Mad Forest enemy & Trevor sprites (CV3_DIR optional)
  python3 -I tools/boss_arena_intro.py   # after docrobot2chr & madforest_gfx: arena entrances ($4A/$4B)
  python3 -I tools/docrobot_presentation.py
  python3 -I tools/docrobot_native.py   # native pattern tables + tiles (needs build/vanilla.nes)
  python3 -I tools/dmc_bass.py        # the fifth channel: bass samples and note tables
  python3 -I tools/megaman_sheet.py  # Mega Man's sprites (MEGAMAN_SHEET optional; committed data otherwise)
  python3 -I tools/running_sky.py
  python3 -I tools/mmz3_boss.py       # stage bosses' theme (MMZ3_BOSS_MID optional; committed data otherwise)
  python3 -I tools/straight_ahead.py  # stages 8-11 (STRAIGHT_AHEAD_MID optional; committed data otherwise)
  python3 -I tools/last_cave.py       # stages 12-15 (LAST_CAVE_MID optional; committed data otherwise)
  python3 -I tools/way_back_home.py >/dev/null   # the credits' song (CSE2 Ending.org)
  python3 -I tools/mad_forest_music.py   # Mad Forest music (CV3_DIR optional; committed data otherwise)
  python3 -I tools/heros_end.py       # the Doctor map's jingle (CSE2's Requiem.org, in the repo)
  python3 -I tools/mmu_music.py       # the data centre, stage select and boss introduction (the scores are in the tools)
  python3 -I tools/last_battle.py     # Ballos's theme (CSE2's LastBtl3.org, in the repo)
  python3 -I tools/madforest_stage.py # Castlevania III Mad Forest stage (CV3_DIR optional; committed data otherwise)
  python3 -I tools/cv3_port.py       # Castlevania III enemy code for Mad Forest (CV3_DIR optional; committed data otherwise)
  python3 -I tools/cv3_sprites.py    # their sprites: CV3 frames as MM4 8x8 sprites (CV3_DIR optional)
  SRC="assemble.asm ../hack/main.asm"
fi
# xkas patches into the output file, which must start as the 16-byte iNES header
cp "$DIS/mm4.nes" "$OUT"
(cd "$DIS" && "../$XKAS" -o "../$OUT" -e "../${OUT%.nes}.sym" $SRC)

[ -z "$VANILLA" ] && python3 -I tools/plains_post.py "$OUT"
[ -z "$VANILLA" ] && python3 -I tools/docrobot_post.py "$OUT"
[ -z "$VANILLA" ] && python3 -I tools/expand.py "$OUT"
[ -z "$VANILLA" ] && python3 -I tools/vk_damage_post.py "$OUT"   # after expand: bank $44
[ -z "$VANILLA" ] && python3 -I tools/sanctuary_music.py "$OUT"
[ -z "$VANILLA" ] && python3 -I tools/credits_roll.py "$OUT"   # finds its art in the ROM; the credits' text, characters and pictures
[ -z "$VANILLA" ] && python3 -I tools/ai_thanks.py "$OUT"      # last, in room nothing else has taken: the three AIs under PRESENTED BY CAPCOM
echo "built $OUT"
shasum -a 1 "$OUT"

if [ -n "$1" ] && command -v flips >/dev/null 2>&1; then
  flips --create --bps "$1" "$OUT" build/mm4quote.bps
  echo "patch: build/mm4quote.bps"
fi

