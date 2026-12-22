; Doc Robot (Mega Man 3), logical Skull slot 7. Doc Shadow alone
; (hack/docrobot_stages.asm, tools/doc_mm3_stages.py); engine/AI in bank {DOC_AI},
; boss tiles/metadata51, Running Sky52. SRAM60B3 only: music bank selector.
; Doc Robot's $0408 flags: shootable + hurts Quote, hitbox $10 (24x24 half-extents in the
; $F9B4/$F9F4 tables: his 32x40 body; Mega Man's $01 was 19x16); E-tank: not shootable
define DOC_FLAGS $D0
define DOC_FLAGS_TANK $90
incsrc ../hack/docrobot_stages.asm
incsrc ../hack/gen/docrobot_gfx.asm
incsrc ../hack/gen/music_running_sky.asm
incsrc ../hack/gen/docrobot_presentation.asm


; Native Skull map/boss identity remains $71, including defeat/rewards/refights. Its AI now
; runs in bank {DOC_AI}: MM4's own Robot Master code (bank $38 $A800-$BFFF, copied by
; tools/docrobot_post.py) plus the scheduler below at $A000. docs/DOCROBOT_NATIVE_AI_PLAN.md.
incsrc ../hack/gen/docrobot_native.asm
bank $3A
org $8624
  db {DOC_AI}
org $86F4
  db Doc_Init
org $87C4
  db Doc_Init>>8
org $8484
  db 4
bank $49
org $9E71
  db 4
bank $3F
org $E06B
  db $51


; Scheduler state (battery RAM $60B4-$60C0, free: docs/SAVE.md map ends at $60B3; $60B5 = armour)
define DOC_STATE $60B4           ; 0 intro wait, 1 change pattern, 2 native pattern, 3 E-tank, 4 MM3 move turn
define DOC_PAT   $60B6           ; current pattern 0-7 (Doc_HubLo...)
define DOC_NPLO  $60B7           ; the pattern's own state pointer ($0588/$05A0 while it runs)
define DOC_NPHI  $60B8
define DOC_HUBS  $60B9           ; arrivals at the pattern's hub state
define DOC_TIME  $60BA           ; frames in the pattern (16 bits, with $60C0)
define DOC_TIMEHI $60C0
define DOC_HID   $60C1           ; Doc Robot drawn blank this frame (Drill Man's burrow)
define DOC_ANIM  $60C2           ; the native animation id to give back before its code runs
define DOC_PAIR  $60C3           ; paired weapons: set below half HP, kept after the E-tank
define DOC_REST $60C5            ; grounded recovery before the MM3 move turn
define DOC_STEP  $60BB           ; sub-step of states 1 and 3
define DOC_UP    $60BC           ; tiles streamed so far (state 1)
define DOC_TANK  $60BD           ; the E-tank is spent
define DOC_ATHUB $60BE           ; the pattern was at its hub last frame
define DOC_F5    $60CE           ; Doc_Far: the caller's $8000 bank
define DOC_FARVL $60CF          ; Doc_Far: the entry in bank $50
define DOC_FARVH $60D0
define DOC_WAIT  $60BF           ; frames waited for the old pattern's projectiles
define DOC_CYCLES 3              ; hub arrivals per pattern (entry + two full cycles)
define DOC_MAXTIMEHI 4           ; or 1024 frames
define DOC_NTILES 27             ; tiles per pattern: $85-$8F, then $F0-$FF

bank {DOC_AI}
org $A000
Doc_Init:
  LDA $F9
  CMP #15
  BNE +
  LDA $22
  CMP #7
  BNE +
  JMP Mid_Init
+
  LDA #0
  STA $60B5                    ; armour's carried half point (Doc_HealGuard)
  STA {DOC_PAIR}
  STA {DOC_STATE}
  STA {DOC_TANK}
  STA {DOC_HID}
  LDA #{DOC_CYCLES}
  STA $60E0
  LDA #$FF                     ; (none yet: any of the eight may come first)
  STA {DOC_PAT}
  JSR Doc_Random
  LDA #Doc_Main
  STA $0588,x
  LDA #Doc_Main>>8
  STA $05A0,x
  LDA #{DOC_FLAGS}
  STA $0408,x
  LDA #$70
  JMP $F446
Doc_Main:
  LDA $22
  CMP #7
  BNE .normal
  LDA $F9
  CMP #15
  BNE .normal
  LDA $60DE
  CMP #2
  BCC .active
  JMP Mid_Break
.active:
  LDA $60DF
  BEQ .act
  DEC $60DF
  JMP Doc_Fall
.act:
  JMP .solo
.normal:
  LDA {DOC_STATE}
  BNE +
  LDA $BF                      ; 0: the native intro fills the bar
  AND #31
  CMP #31
  BNE .rts
  LDA #1
  STA {DOC_STATE}
  LDA #0
  STA {DOC_STEP}
.rts:
  RTS
+
  CMP #3
  BNE +
  JMP Doc_Heal
+
  LDA $0450,x                  ; paired weapons from half of the 31-HP bar
  CMP #16
  BCS +
  LDA #1
  STA {DOC_PAIR}
+
  LDA {DOC_TANK}               ; one E-tank, near defeat (Doc_HealGuard keeps him alive)
  BNE +
  LDA $0450,x
  CMP #5
  BCS +
  LDA #3
  STA {DOC_STATE}
  LDA #0
  STA {DOC_STEP}
  JMP Doc_Heal
+
.solo:
  LDA {DOC_STATE}
  CMP #4
  BNE +
  JMP Doc_MM3Turn
+
  CMP #1
  BNE Doc_Native
  JMP Doc_Change

; 2: one frame of the pattern's own code, with its own state pointer
Doc_Native:
  LDA {DOC_HID}                ; give the native animation back before its code runs
  BEQ +
  LDA {DOC_ANIM}
  STA $0558,x
  LDA #0
  STA {DOC_HID}
+
  LDA {DOC_NPLO}
  STA $0588,x
  STA $00
  LDA {DOC_NPHI}
  STA $05A0,x
  STA $01
  JSR .call
  LDX $EB                      ; (the object loop's slot)
  LDA $0588,x
  STA {DOC_NPLO}
  LDA $05A0,x
  STA {DOC_NPHI}
  LDA #Doc_Main
  STA $0588,x
  LDA #Doc_Main>>8
  STA $05A0,x
  LDA {DOC_PAT}                ; Drill Man's burrow: below the floor line, drawn blank (the
  CMP #2                       ; vanilla boss is not seen underground); only $0558 changes,
  BNE .shown                   ; and only until his code runs again
  LDA $0378,x
  CMP #190
  BCC .shown
  LDA $0558,x
  STA {DOC_ANIM}
  LDA #$75
  STA $0558,x
  LDA #1
  STA {DOC_HID}
.shown:
  LDY {DOC_PAT}
  LDA {DOC_NPLO}
  CMP Doc_HubLo,y
  BNE .away
  LDA {DOC_NPHI}
  CMP Doc_HubHi,y
  BNE .away
  LDA {DOC_ATHUB}
  BNE .time
  LDA #1
  STA {DOC_ATHUB}
  INC {DOC_HUBS}
  LDA {DOC_HUBS}
  CMP $60E0
  BCS .next
.time:
  INC {DOC_TIME}
  BNE +
  INC {DOC_TIMEHI}
+
  LDA {DOC_TIMEHI}
  CMP #{DOC_MAXTIMEHI}
  BCC .rts
.next:                         ; at the hub: below half HP, the paired MM3 Robot Master's
  LDA $0378,x                  ; move turn (state 4); then on to a random other Robot Master
  CMP #181                     ; (a turn that timed out in Drill Man's burrow: back up to
  BCC +                        ; the floor, y 180)
  LDA #180
  STA $0378,x
+
  LDA {DOC_PAIR}
  BEQ .newpat
  LDA {DOC_HID}                ; (Drill Man's burrow: give the native animation back)
  BEQ +
  LDA {DOC_ANIM}
  STA $0558,x
  LDA #0
  STA {DOC_HID}
+
  ; Finish the native attack before the partner gets a turn. Never
  ; combine a lingering barrier or volley with a new charge.
  JSR Doc_KillProjectiles
  LDA #36
  STA {DOC_REST}
  LDA #4
  STA {DOC_STATE}
  LDA #0
  STA {DOC_TIME}
  STA {DOC_TIMEHI}
  LDY #9
  JMP Doc_Far
.newpat:
  JSR Mid_Rest
  JSR Doc_Random
  LDA #1
  STA {DOC_STATE}
  LDA #0
  STA {DOC_STEP}
  RTS
.away:
  LDA #0
  STA {DOC_ATHUB}
  BEQ .time
.rts:
  RTS
.call:
  JMP ($0000)

; A random Robot Master other than the current one -> DOC_PAT (MM4's own random source, as
; Skull Man's code uses it: $E6 += $E4).
Doc_Random:
  LDA $E4
  ADC $E6
  STA $E6
  AND #7
  CMP {DOC_PAT}
  BNE +
  CLC
  ADC #1
  AND #7
+
  STA {DOC_PAT}
  RTS

; Doc Robot stands on the floor (gravity, MM4's own vertical move and terrain probe).
; C = 1 once landed.
Doc_Fall:
  LDY #$08
  JMP $F0F8                    ; Obj_MoveVertical

; Native projectiles (and Doc Robot's copies of reused types) still alive -> C = 1.
Doc_Projectiles:
  LDY #22
-
  LDA $0300,y
  BEQ +
  STX $00
  LDX #Doc_ProjTypesEnd-Doc_ProjTypes-1
.type:
  CMP Doc_ProjTypes,x
  BEQ .found
  DEX
  BPL .type
  LDX $00
+
  DEY
  CPY #8
  BCS -
  CLC
  RTS
.found:
  LDX $00
  SEC
  RTS
define DOC_SHOT_TYPES $72,$81,$82,$CC,$86,$A0,$17,$47,$55,$6F,$79,$8F,{MM3_TYPE}
Doc_ProjTypes:
  db {DOC_SHOT_TYPES}
Doc_ProjTypesEnd:
Doc_KillProjectiles:
  LDY #22
-
  LDA $0300,y
  BEQ +
  STX $00
  LDX #Doc_ProjTypesEnd-Doc_ProjTypes-1
.type:
  CMP Doc_ProjTypes,x
  BNE .other
  LDA #0                       ; as Obj_Delete ($DC00): $05A0 too, or the next object
  STA $0300,y                  ; spawned in the slot skips its type's init and runs this
  STA $05A0,y                  ; one's AI pointer in its own bank (Mesen: a Skull Man shot
  STA $05B8,y                  ; ran an MM3 weapon's pointer in bank $38 and hung the game)
  STA $0450,y
.other:
  DEX
  BPL .type
  LDX $00
+
  DEY
  CPY #8
  BCS -
  RTS

; 1: change pattern. Land; let the old pattern's projectiles finish (two seconds at most);
; stream the next pattern's sprite tiles; start its own code at its hub state.
Doc_Change:
  JSR Doc_Fall
  BCS +
  RTS
+
  LDA {DOC_STEP}
  BNE .stream
  JSR $F4DC                    ; face Quote
  JSR $F4F6
  LDA #$70
  JSR Doc_Anim
  JSR Doc_Projectiles
  BCC .clear
  INC {DOC_WAIT}
  LDA {DOC_WAIT}
  CMP #120
  BCS +
  RTS
+
  JSR Doc_KillProjectiles
.clear:
  LDA #0
  STA {DOC_WAIT}
  STA {DOC_UP}
  INC {DOC_STEP}
  RTS
.stream:
  LDA {DOC_UP}
  CMP #{DOC_NTILES}
  BCS .start
  LDA $19
  BNE .rts                     ; MM4's PPU queue is in use this frame
  LDA {DOC_UP}                 ; PPU address of tile n: $1850 + 16n, then $1F00 + 16(n - 11)
  CMP #11
  BCC .low
  SBC #11
  ADC #$EF                     ; (C = 1: + $F0)
  BNE .id
.low:
  ADC #$85
.id:
  ASL                          ; tile id x 16 -> PPU $1000 + id x 16
  ASL
  ASL
  ASL
  STA $0781
  LDA {DOC_UP}
  CMP #11
  LDA #$18
  BCC +
  LDA #$1F
+
  STA $0780
  LDA #15
  STA $0782
  LDY {DOC_PAT}                ; source: Doc_PatTiles + pattern x 432 + 16n (bank {DOC_TILEBANK} at $8000)
  LDA {DOC_UP}
  ASL
  ASL
  ASL
  ASL
  CLC
  ADC Doc_TilesLo,y
  STA $02
  LDA #0
  ADC Doc_TilesHi,y
  STA $03
  LDA {DOC_UP}
  CMP #16
  BCC +
  INC $03                      ; (16 x 16 = 256)
+
  LDA $F5
  PHA
  LDA #{DOC_TILEBANK}
  STA $F5
  JSR $FF37                    ; Bank_Apply
  LDY #15
-
  LDA ($02),y
  STA $0783,y
  DEY
  BPL -
  PLA
  STA $F5
  JSR $FF37
  LDX $EB
  LDA #$FF
  STA $0793
  STA $19
  INC {DOC_UP}
.rts:
  RTS
.start:                        ; the pattern's own fresh start at its hub
  LDA #0
  STA $0468,x
  STA $0480,x
  STA $0498,x
  STA $04B0,x
  STA $04C8,x
  STA $04E0,x
  STA $04F8,x
  STA $0510,x
  STA $03D8,x
  STA {DOC_HUBS}
  STA {DOC_TIME}
  STA {DOC_TIMEHI}
  STA {DOC_ATHUB}
  STA {DOC_HID}
  LDY {DOC_PAT}                ; entry values as the vanilla boss has them (docrobot_native.py)
  LDA Doc_Entry468,y
  STA $0468,x
  LDA Doc_Entry3A8,y
  STA $03A8,x
  LDA Doc_Entry3C0,y
  STA $03C0,x
  LDA #$FF
  STA $03F0,x
  LDA Doc_EntryLo,y
  STA {DOC_NPLO}
  LDA Doc_EntryHi,y
  STA {DOC_NPHI}
  LDA Doc_EntryAnim,y
  JSR $F446                    ; Obj_SetAnim: $0558, frame and timer from 0
  LDA #2
  STA {DOC_STATE}
  RTS

; 3: the E-tank. Land, drink (not shootable), refill to 31, then start the pattern again.
Doc_Heal:
  LDA #{DOC_FLAGS_TANK}
  STA $0408,x
  JSR Doc_Fall
  BCS +
  RTS
+
  LDA {DOC_STEP}
  BNE .drink
  LDA #$74
  JSR $F446
  LDA #1
  STA {DOC_TANK}
  LDA #60
  STA {DOC_STEP}
.drink:
  LDA {DOC_STEP}
  AND #1
  BNE .timer
  LDA $0450,x
  CMP #31
  BCS .timer
  INC $0450,x
  LDA $0450,x
  STA $BF
  AND #3
  BNE .timer
  LDA #$29                     ; native energy refill
  JSR Sound_Play
.timer:
  DEC {DOC_STEP}
  BNE .done
  LDA #31
  STA $0450,x
  STA $BF
  LDA #{DOC_FLAGS}
  STA $0408,x
  LDA #1
  STA {DOC_STATE}
  LDA #0
  STA {DOC_STEP}
.done:
  RTS

; Keep native animation timers running when the requested pose is unchanged.
Doc_Anim:
  CMP $0558,x
  BEQ +
  JMP $F446
+
  RTS
; --- MM3 half (hack/docrobot_mm3.asm, bank $50 $9200, mapped at $8000 for the call) -------
; Y = entry: 0 single shot, 3 a weapon's frame, 6 a move turn's frame (C = 1:
; over), 9 start a move turn. The object loop's $8000 bank (its own, $3A) comes back after.
Doc_Far:
  LDA $F5
  STA {DOC_F5}
  LDA #$50
  STA $F5
  TYA
  STA {DOC_FARVL}
  LDA #$92
  STA {DOC_FARVH}
  JSR $FF37
  JSR .go
  PHP
  LDA {DOC_F5}
  STA $F5
  JSR $FF37
  PLP
  RTS
.go:
  JMP ({DOC_FARVL})
MM3_Init:                        ; type {MM3_TYPE}'s AI: its frame in bank $50
  LDA #MM3_TickStub
  STA $0588,x
  LDA #MM3_TickStub>>8
  STA $05A0,x
  RTS
MM3_TickStub:
  LDY #3
  JMP Doc_Far

; 4: a move turn of the pattern's paired MM3 Robot Master (below half HP, after each MM4
; turn; user, 2026-11-07), at most 768 frames; then on to a random other pattern.
Doc_MM3Turn:
  LDA {DOC_REST}
  BEQ .move
  JSR Doc_Fall
  BCC .rts
  LDA #$70
  JSR Doc_Anim
  DEC {DOC_REST}
  RTS
.move:
  INC {DOC_TIME}
  BNE +
  INC {DOC_TIMEHI}
+
  LDA {DOC_TIMEHI}
  CMP #3
  BCS .end
  LDY #6
  JSR Doc_Far
  BCC .rts
.end:
  LDA #0
  STA $03A8,x
  STA $03C0,x
  JSR Doc_Random
  LDA #1
  STA {DOC_STATE}
  LDA #0
  STA {DOC_STEP}
.rts:
  RTS
; The mid-room uses an ordinary map spawn. No boss victory, music change or
; stage reward path. $60DE = 1 fighting, 2 lethal hit, 3 debris, 4 collected.
Mid_Init:
  STX $0146
  LDA #$8F
  STA $0132
  LDA #31
  STA $BF
  STA $0450,x
  LDA #1
  STA $60DE
  STA {DOC_TANK}
  STA {DOC_STATE}
  LDA #0
  STA {DOC_STEP}
  STA {DOC_PAIR}
  STA {DOC_WAIT}
  STA {DOC_HID}
  STA $60B5
  LDA #$FF
  STA {DOC_PAT}
  JSR Doc_Random
  JSR Mid_Rest
  LDA #Doc_Main
  STA $0588,x
  LDA #Doc_Main>>8
  STA $05A0,x
  LDA #$70
  JMP $F446
Mid_Rest:
  LDA $22
  CMP #7
  BNE .done
  LDA $F9
  CMP #15
  BNE .done
  LDA $E4
  AND #1
  CLC
  ADC #2
  STA $60E0
  LDA $E5
  AND #15
  CLC
  ADC #18
  STA $60DF
  LDA #$70
  JSR $F446
.done:
  RTS

Mid_Break:
  CMP #2
  BNE .fall
  JSR Doc_KillProjectiles
  LDA #0
  STA $0408,x
  STA $05B8,x
  STA $0132
  STA $0146
  STA $BF
  STA $03D8,x
  STA $03F0,x
  STA $0390,x
  STA $60DF
  STA {DOC_UP}
  LDA #$90
  STA $0528,x
  LDA $0378,x
  CMP #180
  BCC +
  LDA #180
  STA $0378,x
+
  LDA $0330,x
  CMP #40
  BCS +
  LDA #40
+
  CMP #188
  BCC +
  LDA #188
+
  STA $0330,x
  INC $60DE
  LDA #$2B
  JSR $F6BE
.fall:
  JSR Doc_Fall
  JSR Mid_WireTiles
  LDA $60DF
  CMP #24
  BCS .loot
  INC $60DF
  LSR
  LSR
  LSR
  CLC
  ADC #$81
  JMP Doc_Anim
.loot:
  LDA $60DE
  CMP #4
  BEQ .scrap
  LDA {DOC_UP}
  CMP #8
  BCC .wait
  LDA $0378,x
  CMP #180
  BCC .wait
  LDA $0330
  SEC
  SBC $0330,x
  CLC
  ADC #$F0                     ; player X - (wreck X + 28) + 12
  CMP #25
  BCS .drop
  LDA $0378
  SEC
  SBC $0378,x
  CLC
  ADC #12
  CMP #25
  BCS .drop
  LDA #$9C
  STA $B5
  LDA {SAVE_OK}
  AND #1
  BEQ +
  LDA #$9C
  STA {SAVE}+9
+
  INC $60DE
  LDA #$29
  JSR $F6BE
.scrap:
  LDA #$86
  JMP Doc_Anim
.drop:
  LDA #$84
  JMP Doc_Anim
.wait:
  LDA #$83
  JMP Doc_Anim

; Reuse the projectile tiles after clearing the attack. Original MM4 overlay
; $49 reads $03:9900, four tiles per row with an eight-tile stride.
Mid_WireTiles:
  LDA {DOC_UP}
  CMP #8
  BCS .done
  LDA $19
  ORA $1A
  BNE .done
  LDA #$1F
  STA $0780
  LDA #15
  STA $0782
  LDA {DOC_UP}
  ASL
  ASL
  ASL
  ASL
  STA $0781
  CMP #$40
  BCC +
  ADC #$3F
+
  TAY
  LDA $F5
  PHA
  LDA #3
  STA $F5
  JSR $FF37
  LDX #0
.copy:
  LDA $9900,y
  STA $0783,x
  INY
  INX
  CPX #16
  BNE .copy
  PLA
  STA $F5
  JSR $FF37
  LDX $EB
  LDA #$FF
  STA $0793
  STA $19
  INC {DOC_UP}
.done:
  RTS
Doc_CodeEnd:
  warnpc $A780

; Every weapon hit passes through here (core.asm Core_DamageHook, bank $46 entry 0). Preserve X;
; cap only the first lethal hit, so the AI gets a turn to consume its E-tank.
bank $46
org Wpn46End
; The native dance polls weapon slots only until animation frame 8.
; Accept actual impacts through the last harmless frame, before armour
; rounding. Both encounters run Toad's $B7DA routine via the scheduler.
Doc_StopRain:
  LDA $12
  BEQ .done
  LDA {DOC_STATE}
  CMP #2
  BNE .done
  LDA {DOC_PAT}
  CMP #1
  BNE .done
  LDA {DOC_NPHI}
  CMP #$B7
  BNE .done
  LDA {DOC_NPLO}
  CMP #$DA
  BNE .done
  LDA $0480,x
  BEQ .cancel
  CMP #$78
  BCC .done                    ; damage has already happened
  CPX $0145
  BNE .done
  LDA #0
  STA $013A
  STA $013B
  STA $0480,x
.cancel:
  LDA #$47                     ; native interrupt at $B81E resumes $B747
  STA {DOC_NPLO}
  LDA #$41
  JMP Obj_SetAnim
.done:
  RTS

Doc_HealGuard:
  LDA $22
  CMP #7
  BNE Mario_Guard              ; (other stages: Fire Mario's shrink, hack/mario.asm)
  LDA $0300,x
  CMP #$71
  BNE .done
  JSR Doc_StopRain
  LDA $F9
  CMP #15
  BNE .final
  ; Charged shots triple $12 later at $82FE. Resolve midpoint death at $8373.
  LDA $60DE
  CMP #1
  BEQ .done
  JMP .immune
.final:
  ; Armour (user: "he should have a lot of HP"; MM4's bar holds 31): every hit does half,
  ; the odd half point carried to the next hit ($60B5), so Doc Robot takes twice the
  ; damage of a normal boss, before his E-tank refill.
  LDA $12
  CLC
  ADC $60B5
  ROR                           ; (damage + carry) / 2, 9-bit
  STA $12
  LDA #0
  ROL
  STA $60B5
  LDA {DOC_STATE}
  CMP #3                        ; drinking the E-tank
  BEQ .immune
  LDA {DOC_TANK}
  BNE .done
  LDA $0450,x
  CMP $12
  BCC .cap
  BEQ .cap
.done:
  RTS
.cap:
  LDA $0450,x
  BEQ .immune
  SEC
  SBC #1
  STA $12
  RTS
.immune:
  LDA #0
  STA $12
  RTS
Doc_HealGuardEnd:
  warnpc $A000

incsrc ../hack/docrobot_mm3.asm
