; Doc Robot (Mega Man 3), logical Skull slot7. Stage: MM3's four Doc Robot stages (tools/doc_mm3_stage.py),
; data banks $73-$7C (room r: $73+r; screen s renders from $73+s/4), engine/AI7D,
; boss tiles/metadata51, Running Sky52. SRAM60B3 only: music bank selector.
; Doc Robot's $0408 flags: shootable + hurts Quote, hitbox $10 (24x24 half-extents in the
; $F9B4/$F9F4 tables: his 32x40 body; Mega Man's $01 was 19x16); E-tank: not shootable
define DOC_FLAGS $D0
define DOC_FLAGS_TANK $90
incsrc ../hack/gen/docrobot_stage.asm
incsrc ../hack/gen/docrobot_gfx.asm
incsrc ../hack/gen/music_running_sky.asm
incsrc ../hack/gen/docrobot_presentation.asm

; Add a stage7 case ahead of the existing Plains bank mapper. These30 bytes
; replace unreferenced vanilla inline-dispatch bytes, not live movement code.
bank $3E
org $C4B8
Doc_DataBank:
  LDA $F6
  CMP #$27
  BNE .native
  LDA $22
  CMP #7
  BNE .native
  LDA $2B
  AND #15
  CMP #10
  BCS .native
  CLC
  ADC #$73
  STA $F4
  RTS
.native:
  JMP Plains_DataBank
  warnpc $C4D7
org $C8E3                    ; checkpoints: Gemini's start, the boss corridor (tools/doc_mm3_stage.py)
  db {DOC_CP1_SCREEN},{DOC_CP1_ROOM},0,1,{DOC_CP2_SCREEN},{DOC_CP2_ROOM},0,1
; Render the requested screen's metatiles, including the first column of the
; next room which MM4 queues before advancing $2B. Collision probes retain
; the ordinary current-room mapper above.
org $D2D4
  JSR Doc_RenderBank
bank $3F
org $FF4E
  JSR Doc_DataBank
  NOP

; Unused sprite-bank entries D0-D2 and E0-FF. Ordinary AI types stop at CF;
; the existing DE/DF intro sprite entries at E0D8/E0D9 are preserved.
org $E0CA
Doc_RenderNative:
  JMP $FF37
org $E0DA
Doc_RenderBank:
  LDA $22
  CMP #7
  BNE Doc_RenderNative
  TYA                         ; four screens per data bank (tools/doc_mm3_stage.py)
  LSR
  LSR
  CLC
  ADC #$73
  STA $F4
  PHA
  LDA #7
  STA $8000
  PLA
  STA $8001
  RTS
  warnpc $E0FB

; Isolated entry from the established bank50 transition trampoline.
bank $50
org $8500
Doc_LoadFar:
  LDA $2B                     ; remember the section being loaded (Doc_Horizontal)
  AND #15
  TAY
  LDA Doc_RoomScene,y
  STA $60DA
  LDA $F6
  PHA
  LDA #$27                    ; Quote_BankY lives in the shared $A000 helper tail
  STA $F6                     ; initial graphics still has bank $30 mapped here
  JSR $FF37
  LDA #0
  LDY #$7D
  JSR Quote_BankY             ; restores bank $50 before returning
  PLA
  STA $F6
  JMP $FF37
Doc_Horizontal:
  PHA
  LDA $2B                     ; the new room's section already loaded? ($60DA = section + 1)
  AND #15
  TAY
  LDA Doc_RoomScene,y
  CMP $60DA
  BNE .load
  PLA
  JSR $FF37
  JMP {Room_Pal}              ; same tiles: a normal room change
.load:
  PLA
  JSR $FF37
  JSR $CEE1
  JSR $C369
  JSR Doc_LoadFar
  LDX #15
  LDA #15
-
  STA $0600,x
  DEX
  BPL -
  STA $0610
  LDA #$FF
  STA $18
  LDA $2002                   ; and black in the PPU now, while rendering is off: the queued
  LDA #$3F                    ; upload lands a frame late (Mesen: one frame of the old screen in
  STA $2006                   ; the new section's tiles)
  LDA #$00
  STA $2006
  LDX #16
  LDA #$0F
-
  STA $2007
  DEX
  BNE -
  LDA #$3F
  STA $2006
  LDA #$00
  STA $2006
  STA $2006
  STA $2006
  LDA $F9                     ; the pan's target screen + 1: the palette stays black until
  CLC                         ; the camera has left the previous excerpt (its screen would
  ADC #2                      ; show in the new excerpt's CHR); FC = 0 alone held at the start
  STA $60B2
  JSR $C373
  JMP Medley_ParkCycles       ; (hack/plains_water.asm) after the room's palette setup
Doc_RoomScene:                ; room -> section + 1 (needle, gemini, spark, shadow, arena)
  db {DOC_ROOM_SCENES}
  warnpc $8800

bank $7D
org $8000
Doc_LoadScene:
  TXA
  PHA                         ; Quote_BankY's caller keeps its object index
  LDA $F6
  PHA
  LDA $FF
  AND #$FE                    ; sequential PPU writes, like native DA05
  STA $2000
  LDA $2B
  AND #15
  CMP #10
  BCC +
  LDA #0
+
  TAX
  LDA Doc_SceneLo,x
  STA $02
  LDA Doc_SceneHi,x
  STA $03
  LDY #0
.pal:
  LDA ($02),y
  STA $0618,y
  STA $0638,y
  INY
  CPY #8
  BNE .pal
.next:
  LDA ($02),y
  CMP #$FF
  BEQ .done
  STA $F6
  INY
  LDA ($02),y
  STA $04
  INY
  LDA ($02),y
  PHA
  AND #$20                    ; native descriptors address a 16 KB bank pair
  BEQ +
  INC $F6                     ; $A000 source belongs to the second 8 KB bank
+
  PLA
  AND #$1F
  ORA #$A0
  STA $01
  INY
  LDA $2002
  LDA ($02),y
  STA $2006
  LDA #0
  STA $2006
  STA $00
  INY
  STY $07
  JSR $FF37
  LDY #0
.copy:
  LDA ($00),y
  STA $2007
  INY
  CPY #16
  BNE .copy
  LDA $00
  CLC
  ADC #16
  STA $00
  BCC +
  INC $01
+
  DEC $04
  BEQ .copied
  LDA $01
  CMP #$C0
  BNE .tile
  LDA #$A0
  STA $01
  INC $F6
  JSR $FF37
.tile:
  LDY #0
  JMP .copy
.copied:
  LDY $07
  JMP .next
.done:
  LDA #$FF
  STA $18
  STA {QTILES}                ; room reload overwrote the streamed weapon page
  STA {QTWANT}
  LDA #0
  STA {QTPOS}
  PLA
  STA $F6
  JSR $FF37
  PLA
  TAX
  RTS
  warnpc $8580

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

bank $7D
org $8800
  JMP Doc_LoadScene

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
define DOC_SHOTS $60C4           ; the pattern's projectiles before its code ran this frame
define DOC_COOL  $60C5           ; frames until a partner projectile may fire again
define DOC_PREVA $60C6           ; animation before the frame (Toad: his Rain Flush starting)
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
  LDA #0
  STA $60B5                    ; armour's carried half point (Doc_HealGuard)
  STA {DOC_PAIR}
  STA {DOC_COOL}
  STA {DOC_STATE}
  STA {DOC_TANK}
  STA {DOC_HID}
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
  JSR Doc_CountShots
  STA {DOC_SHOTS}
  LDA $0558,x
  STA {DOC_PREVA}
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
  JSR Doc_Pair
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
  CMP #{DOC_CYCLES}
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
  LDA #4
  STA {DOC_STATE}
  LDA #0
  STA {DOC_TIME}
  STA {DOC_TIMEHI}
  LDY #9
  JMP Doc_Far
.newpat:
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

; Paired weapons (user, option a; 2026-11-06: the partner is a Mega Man 3 Robot Master's
; weapon): below half HP, when the pattern's own code has just fired (one more of its
; projectiles than before the frame; Toad Man: his Rain Flush animation starting), the
; pattern's MM3 weapon (Doc_PartKind, tools/docrobot_mm3weapons.py) is fired too
; (MM3_Fire). At most one every 20 frames.
Doc_Pair:
  LDA {DOC_COOL}
  BEQ +
  DEC {DOC_COOL}
  RTS
+
  LDA {DOC_PAIR}
  BEQ .rts
  LDA {DOC_PAT}
  CMP #1
  BNE .shots
  LDA $0558,x                  ; Toad Man fires nothing: a hop ($42) or his Rain Flush dance
  CMP {DOC_PREVA}              ; ($43 / $6E) starting stands in for his shot
  BEQ .rts
  CMP #$42
  BEQ .fire
  CMP #$43
  BEQ .fire
  CMP #$6E
  BEQ .fire
  RTS
.shots:
  JSR Doc_CountShots
  CMP {DOC_SHOTS}
  BEQ .rts
  BCC .rts
.fire:
  JSR $FB6C                    ; a free slot? (some spawners branch into their boss's code without one)
  BCS .rts
  LDA #20
  STA {DOC_COOL}
  LDY #0                       ; MM3_Fire, a single shot (bank $50)
  JSR Doc_Far
  LDX $EB
.rts:
  RTS

; Native projectiles (and Doc Robot's copies of reused types) in slots 8-22 -> A.
Doc_CountShots:
  LDA #0
  STA $02
  LDY #22
-
  LDA $0300,y
  BEQ +
  STX $00
  LDX #Doc_ProjTypesEnd-Doc_ProjTypes-1
.type:
  CMP Doc_ProjTypes,x
  BNE .other
  INC $02
.other:
  DEX
  BPL .type
  LDX $00
+
  DEY
  CPY #8
  BCS -
  LDA $02
  RTS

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
Doc_ProjTypes:
  db $72,$81,$82,$CC,$86,$A0,$17,$47,$55,$6F,$79,$8F,{MM3_TYPE}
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
; Y = entry: 0 Doc_Pair's single shot, 3 a weapon's frame, 6 a move turn's frame (C = 1:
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
Doc_CodeEnd:
  warnpc $A780

; Every weapon passes through this bank46 damage calculation. Preserve X/Y;
; cap only the first lethal hit, so the AI gets a turn to consume its E-tank.
bank $46
org Quote_BladeEnd
Doc_HealGuard:
  LDA $22
  CMP #7
  BNE Mario_Guard              ; (other stages: Fire Mario's shrink, hack/mario.asm)
  LDA $0300,x
  CMP #$71
  BNE .done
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
