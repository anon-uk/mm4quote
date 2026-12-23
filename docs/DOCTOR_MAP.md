# The Doctor stage map (the island between the Doctor stages)

`tools/doctor_map.py` builds it from `CSE2/game_english/data/Npc/NpcIsland.pbm`; `tools/doctor_stages.py` puts it in the ROM (stage
`$12`, page 2). It is all background: 4 palettes (`PALETTES`), darkened by colour emphasis (`$FE` = `$F8`) while it shows; `$18` again after.

- The route's places follow the user (2026-12-23): the 3rd stage is at the top of the island, the 4th at the bottom.
- Music: track `$44`, Hero's End (docs/MUSIC.md). Dr. Cossack's map keeps its own `$3C`.
- Checks: `python3 tools/test_doctor_map.py` (Mesen, all four stages) and `python3 -I tools/verify_heros_end.py`. Both start from the
  normal ROM with the debug ROM's centre portrait put in (`castle_rom()`): the debug ROM itself has its stage list where the
  castle's way in is, so its shortcuts never show the map.
