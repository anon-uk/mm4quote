; MM4 hack (formerly MM4 -> Quote). Assembled after the vanilla disassembly (see build.sh),
; so everything here overwrites vanilla bytes. Paths are relative to megaman4-disassembly/.

; xkas resets these per input file
arch nes.cpu
header
banksize $2000

incsrc ../hack/gen/docrobot_stages_defs.asm ; Doc Robot stage chain (tools/doc_mm3_stages.py)
incsrc ../hack/gen/music.asm      ; Eyes of Flame (boss theme)

; Stock Mega Man (user, 2026-12-18): Quote's modules are gone; this keeps the shared
; far calls, HUD hooks, reset, battery save and damage guards.
incsrc ../hack/core.asm
incsrc ../hack/gen/megaman_gfx.asm ; Mega Man's sprites (tools/megaman_sheet.py)
incsrc ../hack/gen/weapon_gfx.asm ; boss weapon art (tools/weapon_gfx.py)
incsrc ../hack/weapons_mm.asm   ; the four boss weapons

incsrc ../hack/gen/shovel_gfx.asm
incsrc ../hack/shovel.asm         ; Shovel Knight AI prototype in Drill slot

incsrc ../hack/plains.asm          ; Plains of Passage replaces Drill Man's stage
incsrc ../hack/stage_select.asm     ; four-boss stage select: names, portraits, intro
incsrc ../hack/misery.asm           ; Misery in Toad Man's slot (docs/BOSSES.md)

incsrc ../hack/gen/grasstown_data.asm ; Claude's Grasstown conversion
incsrc ../hack/gen/mario_desert.asm   ; Mario's stage: Pharaoh's in SMB3 desert tiles (tools/mario_desert_reskin.py)
incsrc ../hack/grasstown.asm
incsrc ../hack/shovel_stage_enemies.asm
incsrc ../hack/grasstown_roster.asm
incsrc ../hack/boss_health.asm      ; five-bit maximum 31 HP for bosses

incsrc ../hack/gen/boss_arena_intro.asm

incsrc ../hack/gen/plains_runtime_art.asm

incsrc ../hack/plains_water.asm
incsrc ../hack/plains_split.asm    ; Plains sky/ground pattern split (32 KB CHR-RAM)
incsrc ../hack/grasstown_fx.asm    ; Grasstown background rain and moving water

incsrc ../hack/docrobot.asm
incsrc ../hack/mario.asm            ; Fire Mario in Pharaoh Man's slot (docs/BOSSES.md)
incsrc ../hack/mario_enemies.asm    ; SMB3 Desert Land enemies in Stage 3 (bank $44)
incsrc ../hack/shadow_enemies.asm
incsrc ../hack/gen/madforest_stage.asm ; Castlevania III Mad Forest stage (bank $26, BG CHR bank $40)
incsrc ../hack/madforest_engine.asm    ; its room engine: CV3 stairs and room transfers (bank $41)
incsrc ../hack/gen/madforest_gfx.asm   ; Castlevania III Mad Forest & Trevor sprites (banks $47/$48)
incsrc ../hack/madforest_enemies.asm   ; Mad Forest enemies, MM4 side: proxy types (bank $45)
incsrc ../hack/madforest_cv3.asm       ; CV3's own enemy code for it (banks $7B/$7C, bridge in $41)
incsrc ../hack/trevor.asm              ; Trevor Belmont boss (bank $45, type $83/$87)
incsrc ../hack/prompt.asm              ; PROMPT, the AI agents' weapon (slot 8, bank $78)
incsrc ../hack/vampire_killer.asm      ; Vampire Killer boss weapon (slot 7, bank $4A)
incsrc ../hack/music_ste.asm       ; expansion song reader, after song definitions
incsrc ../hack/wire_sfx.asm
incsrc ../hack/wire_runtime.asm
incsrc ../hack/balloon.asm
incsrc ../hack/shot_level.asm       ; shots at the height of Mega Man's arm
incsrc ../hack/shot_tiles.asm       ; the buster's shots: CHR-RAM copies of sprite tiles $40-$7F
incsrc ../hack/boss_pages.asm       ; Ballos and the Doctor: tile pages per pose, drawn first
incsrc ../hack/gen/doctor_stages.asm
incsrc ../hack/egg_corridor.asm
incsrc ../hack/twin_dragons.asm
incsrc ../hack/red_ogre.asm
incsrc ../hack/doctor_boss.asm
incsrc ../hack/doctor_actors.asm
incsrc ../hack/ballos.asm
incsrc ../hack/gen/datacenter_stage.asm ; the data centre, stage 4 (tools/datacenter_stage.py)
incsrc ../hack/datacenter.asm       ; its enemies (bank $25)
incsrc ../hack/agents.asm            ; the AI agents, its boss (bank $25)
incsrc ../hack/fire_flower.asm       ; Fire Flower shot (bank $8A)
incsrc ../hack/weapon_damage.asm     ; what the weapons do to our own enemies
incsrc ../hack/cossack_scene.asm     ; the scene after Dr. Cossack's fight: Wily in a bubble, the Doctor (banks $86/$87)
incsrc ../hack/doctor_flight.asm     ; the flight to his island (in place of the saucer; bank $86, $39:$910C)
incsrc ../hack/draw_fast.asm        ; the loops that draw sprites and energy bars, unrolled, in RAM
incsrc ../hack/datacenter_anim.asm   ; its moving background (bank $50)
incsrc ../hack/credits_roll.asm      ; the credits roll; its data: tools/credits_roll.py after assembly
