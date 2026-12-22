; Mad Forest (stage 6) enemies: Castlevania III's own enemy code, run as CV3 runs it (Claude,
; 2026-12-20; user: enemies, placement, AI and sprites "exactly like CV3").
;
; hack/gen/cv3_ai.asm (tools/cv3_port.py) is CV3's bank_96 (AI scripts, movement) plus the
; parts of bank_94 (spawners), bank_88 (camera shift, off-screen removal), bank_8C and bank_FF
; (animation, slot helpers) the Forest needs, relocated into banks $7B ($8000) / $7C ($A000),
; with CV3's object RAM $0400-$07FF moved to $7900-$7CFF.
;
; Every frame of rooms 0-9 (MF_Tick, bank $41):
;   CB_Frame (bank $41): room change -> CV3R_Init (clear CV3's RAM, blk ids, spawner columns
;     for the camera: bank_94 $8047, as CV3's room start); camera ($56/$57 = camera X within
;     the room, $6E = this frame's camera move); Mega Man -> CV3 slot 0 (screen X, Y - 4,
;     facing); CV3R_Frame; then the proxies and sprites (see below).
;   CV3R_Frame (bank $7C, both CV3 halves mapped): CV3's gameplay frame for the objects,
;     bank_FF $F51F..$F559 / $FDE3: spawner columns ($808A), per slot 1-$12 camera shift
;     ($B906), AI script ($BCF9), movement ($8001), animation ($EF75), off-screen handling
;     ($B730/$B857), then the spawners ($84EA).
;   Zero page: CV3's 44 bytes (CV3_ZP_List) are swapped in and out around the run, with NMI
;   off (MM4's NMI uses the same bytes); IRQs masked.
; Left to MM4 (CV3's own versions are not run): Mega Man's contact damage and weapon hits
; (MM4 proxy objects, CB_Proxies), sound (CV3S_Sound), score/hearts/drops.

incsrc ../hack/gen/cv3_ai.asm

define MF_ROOM   $6047
define C_ANIM    $7900          ; CV3 $0400 ram_obj_anim_id (+$7500)
define C_Y       $791C          ; $041C pos_Y_lo
define C_X       $7938          ; $0438 pos_X_lo
define C_SPRA    $7954          ; $0454 spr_A (palette / attributes)
define C_FLAGS   $7970          ; $0470 flags
define C_TYPE    $798C          ; $048C obj_type (sprite set)
define C_FACE    $79A8          ; $04A8 facing: 0 right, 1 left
define C_ID      $7A4E          ; $054E obj_id
define C_HP      $7B7B          ; $067B hp
define C_VY      $7A20          ; $0520 vertical speed (integer)
define C_VY_FR   $7A37          ; $0537 vertical speed (fraction)
define C_Y_FR    $79DB          ; $04DB vertical position (fraction)
define CV3_WAVE_BAT $4B
define CV3_HOPPER   $52

define CB_ZPMM   $7D00          ; ($7D00-$7D2F) MM4's zero page while CV3's is in
define CB_ZPCV   $7D30          ; ($7D30-$7D5F) CV3's zero page between runs
define CB_ROOM   $7D60          ; room CV3 was set up for ($FF = none)
define CB_CAML   $7D61          ; camera X within the room (CV3 $56/$57)
define CB_CAMH   $7D62
define CB_DCAM   $7D63          ; this frame's camera move (CV3 $6E, signed)
define CB_CMD    $7D64
define CB_BPR    $7D65          ; collision bitmap bytes a row
define CB_SAVF5  $7D66
define CB_T0     $7D67
define CB_T1     $7D68
define CB_PROXY  $7D70          ; ($7D70-$7D82) MM4 slot of CV3 slot n's proxy, 0 = none
define CB_HELD   $7D83          ; CV3 slot controlled by Wire (zero if none)
define CB_STRUCK $7D84
define CB_BEFORE $7DC3          ; projectiles spawn in CV3 slots 1-12
define CB_FRIEND $7DD0
define CB_DMG    $7D90          ; ($7D90-$7DA2) damage MM4 dealt to CV3 slot n's proxy, for CV3
define CB_PTYPE  $7DB0          ; ($7DB0-$7DC2) MM4 type of CV3 slot n's proxy
define CB_HPROXY $40            ; a proxy's HP: no MM4 hit takes it to 0
define C_DMGT    $7B57          ; $0657 damage type (class in the high nibble)
define C_PEND    $7B69          ; $0669 pending damage (high nibble), bank_96 $B4C4
define CB_COLL   $7E00          ; ($7E00-$7E8F) the room's CV3 collision bitmap, 12 rows

define Bank_Apply $FF37

; ---------------------------------------------------------------------------------------------
; bank $7C ($A000 half of the CV3 image): runner and the shims the image's JMP table calls
bank $7C
org {CV3_ASM_ORG}+{CV3_ZP_COUNT}
CV3R_Entry:                     ; CB_CMD = 0 frame, 1 room set-up. $8000 = the caller's bank $41
  PHP
  SEI
  LDA $FF                       ; NMI off: MM4's NMI shares these zero-page bytes
  AND #$7F
  STA $2000
  LDA $F5
  STA {CB_SAVF5}
  LDA #$7B
  STA $F5
  JSR {Bank_Apply}
  JSR CV3_ZPIn
  LDA {CB_CMD}
  BEQ +
  CMP #2
  BNE .init
  LDX {CB_HELD}
  STX $6C
  JSR {CV3_P_BCF9}
  LDX $6C
  JSR {CV3_P_EF75}
  JMP .out
.init:
  JSR CV3R_Init
  JMP .out
+
  JSR CV3R_Frame
.out:
  JSR CV3_ZPOut
  LDA {CB_SAVF5}
  STA $F5
  JSR {Bank_Apply}
  LDA $FF
  STA $2000
  PLP
  RTS

; CV3's room start for the objects: everything cleared, blk ids, spawner columns
CV3R_Init:
  LDX #{CV3_ZP_COUNT}-1
  LDA #0
-
  LDY CV3_ZP_List,x
  STA $0000,y
  DEX
  BPL -
  LDA #2                        ; blk_id_hi: Forest of Madness
  STA $32
  LDX {MF_ROOM}
  LDA CB_LoFr,x
  LSR
  LSR
  LSR
  LSR
  STA $33
  LDA CB_LoFr,x
  AND #$0F
  STA $34
  LDA CB_C48,x                  ; sprite CHR banks ($5122/$5123): scripts 07/04 look at them
  STA $48
  LDA CB_C49,x
  STA $49
  LDA {CB_CAML}
  STA $56
  LDA {CB_CAMH}
  STA $57
  LDA #1
  STA $65                       ; camera moving right
  JSR {CV3_P_8047}              ; bank_94: spawners for the 6 columns around the camera
  RTS

; CV3's objects for one gameplay frame (bank_FF $F546.., $FDE3)
CV3R_Frame:
  INC $1A                       ; frame counter
  INC $1F                       ; random (CV3 adds the frame counter in its idle loop)
  LDA $1F
  CLC
  ADC $1A
  STA $1F
  LDA {CB_CAML}
  STA $56
  LDA {CB_CAMH}
  STA $57
  LDA {CB_DCAM}
  STA $6E
  BEQ +
  LDX #0
  ASL
  BCS .left
  INX
.left:
  STX $65                       ; 0 = left, 1 = right
+
  JSR {CV3_P_808A}              ; spawner columns entering the screen
  LDX #1
.loop:
  STX $6C
  LDA {C_ID},x
  BEQ .next
  CPX {CB_HELD}                 ; Wire moves it, skip native AI and collision
  BEQ .next
  LDA {CB_DMG},x                ; MM4 hit its proxy last frame: CV3's own damage
  BEQ .nodmg                    ; (bank_96 $B4C4: HP, stun, death flame), as CV3's
  JSR CV3R_Damage               ; $B1FB does after a whip hit
  LDX $6C
  LDA {C_ID},x
  BEQ .next
.nodmg:
  JSR {CV3_P_B906}              ; camera shift ($78 = 0); CV3's $B1FB contact check: MM4's
  LDX $6C
  LDA {C_ID},x
  BEQ .next
  CMP #$40
  BCC .move                     ; items/effects: CV3's bank_92 (none in the port)
  LDA {C_FLAGS},x
  AND #$02
  BNE .post                     ; (bank_82 handler, not used by the Forest)
  LDA {C_ID},x
  CMP #$90
  BCS .ai
  CMP #$79
  BCS .move
  JSR {CV3_P_FF0C}              ; stunned: no AI, movement, animation
  BCS .post
.ai:
  JSR {CV3_P_BCF9}
.move:
  LDX $6C
  LDA {C_ID},x
  CMP #$68
  BCS +
  CMP #$40
  BCC +
  LDA $AB
  BNE .post
+
  LDA {C_FLAGS},x
  AND #$40
  BEQ +
  JSR {CV3_P_8001}
+
  LDA {C_ID},x
  BEQ .next
  JSR CV3R_CheckFloor
  LDA {C_FLAGS},x
  AND #$20
  BNE .post
  JSR {CV3_P_EF75}
.post:
  LDX $6C
  JSR {CV3_P_B730}
  JSR {CV3_P_B857}
.next:
  LDX $6C
  INX
  CPX #$13
  BCC .loop
  JMP {CV3_P_84EA}              ; spawners

; Both sprites extend seven pixels below their origin. The wave bat's flight
; has no floor probe, so check under both wings. The hopper's own landing test
; runs before movement. Catch overshoot here and let its next AI tick land it.
CV3R_CheckFloor:
  CMP #{CV3_WAVE_BAT}
  BEQ .bat
  CMP #{CV3_HOPPER}
  BNE .done
  LDA #0
  BEQ .probe
.bat:
  LDA #$F8
  JSR .probe
  LDA #7
.probe:
  LDY #7
  JSR CV3S_Tile1E
  BEQ .done
  LDA {C_Y},x
  CLC
  ADC #7
  AND #$F0
  SEC
  SBC #8
  STA {C_Y},x
  LDA #0
  STA {C_Y_FR},x
  LDA {C_ID},x
  CMP #{CV3_WAVE_BAT}
  BNE .done
  LDY {C_VY},x
  BMI .done
  LDA #0
  STA {C_VY},x
  STA {C_VY_FR},x
.done:
  RTS

; X = slot: CB_DMG * 4 (capped at CV3's 15) as CV3's pending damage, then bank_96 $B4C4:
; MM4's buster (1) hits like CV3's leather whip (4, bank_9C $BEA5). Only ids $40-$67 without
; flag 2 (CB_Proxies makes only those shootable; the port leaves out $B4C4's other branches)
CV3R_Damage:
  CMP #4
  BCC +
  LDA #$F0                      ; 4+ -> 15 (high nibble)
  BNE .set
+
  ASL                           ; 1-3 -> 4/8/12 in the high nibble
  ASL
  ASL
  ASL
  ASL
  ASL
.set:
  STA $10
  LDA #0
  STA {CB_DMG},x
  STA $9E                       ; killed by the whip, not a sub-weapon (no item rules)
  LDA {C_ID},x
  CMP #$40
  BCC .no
  CMP #$68
  BCS .no
  LDA {C_FLAGS},x
  AND #$02
  BNE .no
  LDA {C_PEND},x
  AND #$0F
  ORA $10
  STA {C_PEND},x
  JMP {CV3_P_B4C4}
.no:
  RTS

; --- shims (JMP table in cv3_ai.asm) ---
CV3S_Rts:
CV3S_Bank:
CV3S_Sound:                     ; CV3 sound ids are not MM4's
  RTS
CV3S_Clc:
  CLC
  RTS
CV3S_Tile16:
CV3S_TileDD:
CV3S_TileED:
  LDA #0
  RTS
; check_for_reaching_position (bank_FF $FC1E), horizontal rooms: A = X offset, Y = Y offset
; from object X. Out: A = the cell's CV3 collision type (0 or 6 in the Forest), Z from it.
CV3S_Tile1E:
  STX {CB_T0}
  STA $10
  TYA
  CLC
  ADC {C_Y},x
  SEC
  SBC #$20
  BCC .zf
  CMP #$C0
  BCC .row
.zf:
  JMP .zero
.row:
  LSR
  LSR
  LSR
  LSR
  STA $11                       ; row 0-11
  LDA #0
  LDY $10
  BPL +
  LDA #$FF
+
  STA $13                       ; high byte of the offset
  LDA {C_FLAGS},x               ; flag 1: the object is a screen off (left or right)
  AND #$01
  BEQ +
  LDA {C_X},x
  CMP #$21
  LDA #$01
  BCC .pg
  LDA #$FF
.pg:
  CLC
  ADC $13
  STA $13
+
  LDA $10
  CLC
  ADC {C_X},x
  STA $10
  LDA $13
  ADC #0
  STA $13
  LDA $10                       ; + camera
  CLC
  ADC $56
  STA $10
  LDA $13
  ADC $57
  BMI .zf
  STA $13
  LDA $10                       ; column = X / 16
  LSR $13
  ROR
  LSR $13
  ROR
  LSR $13
  ROR
  LSR $13
  ROR
  STA $10
  LSR
  LSR
  LSR
  CMP {CB_BPR}
  BCS .zero
  STA $13
  LDY $11                       ; byte = row * BPR + column / 8
  LDA #0
  CPY #0
  BEQ +
-
  CLC
  ADC {CB_BPR}
  DEY
  BNE -
+
  CLC
  ADC $13
  TAY
  LDA $10
  AND #$07
  TAX
  LDA CB_Bit,x
  LDX {CB_T0}
  AND {CB_COLL},y
  BEQ .zero
  LDA #6
  RTS
.zero:
  LDX {CB_T0}
  LDA #0
  RTS
CB_Bit:
  db $80,$40,$20,$10,$08,$04,$02,$01
CB_LoFr:                        ; per MM4 room: CV3 blk_id_lo * 16 + blk_id_fr
  db $00,$01,$10,$20,$21,$32,$31,$30,$41,$40
CB_C48:
  db $08,$0C,$0C,$0A,$0A,$08,$0C,$0A,$0C,$1C
CB_C49:
  db $0F,$13,$0D,$13,$7B,$19,$0D,$13,$13,$13
  warnpc {CV3_ASM_END}+1

; ---------------------------------------------------------------------------------------------
; bank $41 ($8000, with the room engine): MM4's side
bank $41
org $8000
CB_Frame:                       ; MF_Tick, after MF_Body ($F5 = $41, $F6 = $26)
  LDA $0300
  CMP #$01
  BNE CB_Reset                  ; stage select / boss intro screens also run the hook
  LDA $30
  CMP #$07
  BEQ CB_Reset                  ; dying: CV3 starts the room again after the restart
  LDX {MF_ROOM}
  CPX #10
  BCS CB_Reset                  ; the arena (Trevor)
  LDA $FC                       ; camera X within the room
  STA {CB_T0}
  LDA $F9
  SEC
  SBC MF_RoomStart,x
  STA {CB_T1}
  CPX {CB_ROOM}
  BEQ +
  STX {CB_ROOM}
  JSR CB_Setup
  LDA {CB_T0}
  STA {CB_CAML}
  LDA {CB_T1}
  STA {CB_CAMH}
  JSR CB_Player
  LDA #1
  JSR CB_Run
+
  LDA {CB_T0}
  SEC
  SBC {CB_CAML}
  STA {CB_DCAM}
  LDA {CB_T0}
  STA {CB_CAML}
  LDA {CB_T1}
  STA {CB_CAMH}
  JSR CB_Player
  LDA #0
  JSR CB_Run
  JSR CB_Assist
  JSR CB_AlliedHits
  JMP CB_Proxies

CB_Reset:
  LDA {CB_ROOM}
  CMP #$FF
  BEQ +
  LDA #$FF
  STA {CB_ROOM}
  JMP CB_KillProxies
+
  RTS

CB_Run:                         ; A -> CV3R_Entry (bank $7C at $A000 for the call)
  STA {CB_CMD}
  LDA $F6
  PHA
  LDA #$7C
  STA $F6
  JSR {Bank_Apply}
  JSR CV3R_Entry
  PLA
  STA $F6
  JMP {Bank_Apply}

CB_Player:                      ; Mega Man -> CV3 slot 0 (screen X, Y - 4, facing)
  LDA $0330
  SEC
  SBC $FC
  STA {C_X}
  LDA $0378
  SEC
  SBC #4
  STA {C_Y}
  LDA $0528
  AND #$40
  BEQ .fl
  LDA #0
  BEQ .fs
.fl:
  LDA #1
.fs:
  STA {C_FACE}
  RTS

CB_Setup:                       ; X = room: CV3's RAM cleared, the room's collision bitmap
  LDA #0
  TAY
-
  STA $7900,y
  STA $7A00,y
  STA $7B00,y
  STA $7C00,y
  INY
  BNE -
  JSR CB_KillProxies
  LDX {MF_ROOM}
  LDA CB_RoomBPR,x
  STA {CB_BPR}
  TXA
  ASL
  TAY
  LDA CB_RoomBmp,y
  STA $00
  LDA CB_RoomBmp+1,y
  STA $01
  LDY #0
  LDX #12
.row:
  STX $02
  LDX {CB_BPR}
-
  LDA ($00),y
  STA {CB_COLL},y
  INY
  DEX
  BNE -
  LDX $02
  DEX
  BNE .row
  RTS

CB_HitFor:                      ; X = CV3 slot -> CB_T1 = proxy $0408 (Z: none), A/Y = class
  LDA {C_ID},x
  SEC
  SBC #$40
  CMP #$50
  BCS .none
  TAY
  LDA CB_HitTab,y
  BEQ .none
  STA {CB_T1}
  LDA {C_FLAGS},x               ; flags 1 (a screen off), $10, $80 (hidden): no check
  AND #$91
  BNE .none
  LDA {C_ANIM},x
  BEQ .none
  LDA {C_FLAGS},x
  AND #$02
  BEQ +
  LDA {CB_T1}                   ; flag 2: CV3's $B1D6, not shootable here
  AND #$BF
  STA {CB_T1}
+
  LDA {C_DMGT},x                ; damage class 0: CV3 deals no contact damage
  LSR
  LSR
  LSR
  LSR
  BNE +
  PHA
  LDA {CB_T1}
  AND #$7F
  STA {CB_T1}
  PLA
+
  TAY
  LDA #1                        ; Z clear
  RTS
.none:
  LDA #0
  RTS

; every proxy object gone (by type: CB_PROXY may hold another stage's bytes), tables cleared
CB_KillProxies:
  LDX #12
  LDA #0
-
  STA {CB_FRIEND},x
  DEX
  BNE -
  LDA #0
  STA {CB_HELD}
  STA {CB_STRUCK}
  LDY #$17
.slot:
  LDA $0300,y
  LDX #5
-
  CMP CB_Types,x
  BEQ .del
  DEX
  BPL -
  BMI .nx
.del:
  TYA
  TAX
  JSR $DC00                     ; Obj_Delete
  TXA
  TAY
.nx:
  DEY
  CPY #$08
  BCS .slot
  LDX #$12
  LDA #0
-
  STA {CB_PROXY},x
  STA {CB_DMG},x
  DEX
  BPL -
  RTS
CB_Types:
  db {MF_T_ZOMBIE},{MF_T_CROW},{MF_T_OWL},{MF_T_SKEL},{MF_T_SPIDER},{MF_T_BONE}

; After CV3's frame: one MM4 proxy per CV3 object that CV3 hit-tests this frame (bank_96
; $B1FB: on screen, visible, animated; CB_HitTab by id), placed on it. Damage MM4 dealt to a
; proxy since last frame goes to CB_DMG for CV3.
CB_Proxies:
  LDX #1
.loop:
  STX {CB_T0}
  LDY {CB_PROXY},x
  BEQ .want
  CPX {CB_HELD}
  BNE +
  JSR CB_Wire
  JMP .next
+
  LDA $0300,y                   ; still this slot's proxy?
  CMP {CB_PTYPE},x
  BNE .gone
  LDA $0528,y
  BPL .gone
  TXA
  ORA #$80
  CMP $0480,y
  BNE .gone
  LDA #{CB_HPROXY}
  SEC
  SBC $0450,y
  BEQ .want
  BCC .want
  CLC
  ADC {CB_DMG},x
  STA {CB_DMG},x
  LDA #{CB_HPROXY}
  STA $0450,y
  JMP .want
.gone:
  LDA #0
  STA {CB_PROXY},x
.want:
  CPX #13
  BCS +
  LDA {CB_FRIEND},x
  BEQ +
  JMP .no
+
  JSR CB_HitFor
  BNE +
  JMP .no
+
  LDA CB_DmgType,y
  STA {CB_PTYPE},x
  LDY {CB_PROXY},x
  BNE .have
  JSR $FB6C                     ; free slot -> Y
  LDX {CB_T0}
  BCC +
  JMP .next
+
  TYA
  STA {CB_PROXY},x
  LDA #{CB_HPROXY}
  STA $0450,y
  TXA
  ORA #$80
  STA $0480,y
  LDA #CB_ProxyTick
  STA $0588,y
  LDA #CB_ProxyTick>>8
  STA $05A0,y
  LDA #0
  STA $0558,y
  STA $0570,y
  STA $0540,y
  STA $0390,y
  STA $03A8,y
  STA $03C0,y
  STA $03D8,y
  STA $03F0,y
  STA $05B8,y
.have:
  LDA {CB_PTYPE},x
  STA $0300,y
  LDA {CB_T1}
  STA $0408,y
  LDA {C_X},x
  CLC
  ADC $FC
  STA $0330,y
  LDA $F9
  ADC #0
  STA $0348,y
  LDA {C_Y},x
  STA $0378,y
  LDA {C_FACE},x                ; $0528: active, $10, facing right = bit 6
  BNE +
  LDA #$D0
  BNE .fc
+
  LDA #$90
.fc:
  STA $0528,y
  JMP .next
.no:
  LDY {CB_PROXY},x
  BEQ .next
  LDA #0
  STA {CB_PROXY},x
  LDA $0300,y
  CMP {CB_PTYPE},x
  BNE .next
  TYA
  TAX
  JSR $DC00                     ; Obj_Delete
.next:
  LDX {CB_T0}
  INX
  CPX #$13
  BCS +
  JMP .loop
+
  RTS

; A held proxy is the source of position, not a fresh damage report.
; Keep the native object allocated until Wire deletes its MM4 counterpart.
CB_Wire:
  CPY {W_SLOT}
  BNE .gone
  LDA $05A0,y
  CMP #$DC
  BNE .gone
  LDA $0330,y
  SEC
  SBC $FC
  STA {C_X},x
  LDA $0378,y
  STA {C_Y},x
  LDA $0528,y
  AND #$40
  EOR #$40
  BEQ +
  LDA #1
+
  STA {C_FACE},x
  RTS
.gone:
  LDA #0
  STA {CB_HELD}
  STA {CB_PROXY},x
  STA {CB_DMG},x
  STA {C_ANIM},x
  STA {C_ID},x
  RTS

incsrc ../hack/gen/cv3_rooms.asm
incsrc ../hack/gen/cv3_bridge.asm
; Tick only the attack and animation of a held CV3 enemy. Its real script
; sees a target ahead instead of turning back toward the carrier.
CB_Assist:
  LDX {CB_HELD}
  BEQ .done
  LDA {W_STATE}
  CMP #3
  BNE .done
  LDA {W_TIME}
  BNE .done
  LDA {C_ID},x
  CMP #$4D                      ; bone thrower
  BEQ .aim
  CMP #$4E                      ; chain whip
  BEQ .aim
  CMP #$57                      ; rising whip skeleton
  BEQ .aim
  CMP #$56                      ; Bone Pillar
  BEQ .aim
  CMP #$5D                      ; spider
  BNE .done
.aim:
  LDA {C_Y},x
  STA {C_Y}
  LDA {C_X},x
  LDY {C_FACE},x
  BNE .left
  CLC
  ADC #40
  BCC .target
  LDA #255
  BNE .target
.left:
  SEC
  SBC #40
  BCS .target
  LDA #0
.target:
  STA {C_X}
  LDY #12
.snapshot:
  LDA {C_ID},y
  STA {CB_BEFORE},y
  DEY
  BNE .snapshot
  LDA #2
  JSR CB_Run
  JSR CB_Player
  LDY #12
.mark:
  LDA {CB_BEFORE},y
  BNE +
  LDA {C_ID},y
  STA {CB_FRIEND},y
+
  DEY
  BNE .mark
.done:
  RTS

; CV3's $EE whip extends 24 pixels from the skeleton's center with
; half-extents 26 x 3 (bank_96 $BB72/$BB7B/$BB84). Hit only once per swing.
CB_AlliedHits:
  LDX {CB_HELD}
  BEQ .shots
  LDA {W_STATE}
  CMP #3
  BNE .shots
  LDA {C_ANIM},x
  CMP #$EE
  BNE .reset
  LDA {CB_STRUCK}
  BNE .shots
  LDA #32
  STA $02
  LDA {C_X},x
  LDY {C_FACE},x
  BNE .left
  CLC
  ADC #24
  JMP .strike
.left:
  SEC
  SBC #24
  ; Carry set here means no wrap. Convert to signed page.
  BCS .same
  LDY #$FF
  BNE .page
.strike:
  LDY #1
  BCS .page
.same:
  LDY #0
.page:
  STY $03
  JSR CB_Strike
  BCC .shots
  INC {CB_STRUCK}
  JMP .shots
.reset:
  LDA #0
  STA {CB_STRUCK}
.shots:
  LDX #12
.loop:
  LDA {CB_FRIEND},x
  BEQ .next
  CMP {C_ID},x
  BNE .clear
  LDA #0
  STA $03
  LDA #12
  STA $02
  LDA {C_X},x
  JSR CB_Strike
  BCC .next
  LDA #0
  STA {C_ID},x
  STA {C_ANIM},x
.clear:
  LDA #0
  STA {CB_FRIEND},x
.next:
  DEX
  BNE .loop
  RTS

CB_Strike:
  STA $00
  LDY #$12
.loop:
  CPY {CB_HELD}
  BEQ .next
  LDA {CB_PROXY},y
  BEQ .next
  LDA {C_ID},y
  CMP #$40
  BCC .next
  CMP #$68
  BCS .next
  LDA {C_Y},y
  SEC
  SBC {C_Y},x
  CLC
  ADC #15
  CMP #30
  BCS .next
  LDA {C_X},y
  SEC
  SBC $00
  STA $01
  LDA #0
  SBC $03
  STA $04
  LDA $01
  CLC
  ADC $02
  STA $01
  LDA $04
  ADC #0
  BNE .next
  LDA $02
  ASL
  CMP $01
  BCC .next
  BEQ .next
  LDA #1
  STA {CB_DMG},y
  SEC
  RTS
.next:
  DEY
  BNE .loop
  CLC
  RTS

  warnpc $8800

; ---------------------------------------------------------------------------------------------
; Sprites (Claude, 2026-12-20): CV3's frames as MM4 8x8 sprites (tools/cv3_sprites.py).
; CB_Upload ($A000 view of bank $45, rendering off): a room's patterns into sprite tiles
; $A0-$FF and its two enemy palettes; MF_Transfer and the stage start call it.
; CB_Draw ($8000 view, Quote_BankY routine 0 from Core_Rain): bank_9A $8079's placement for
; CV3 slots 1-$12, after MM4's objects (Mega Man stays in front), start slot rotating.
define CB_CHR    $7D69          ; room whose patterns are in CHR-RAM ($FF = none)
define CB_ROT    $7D6A          ; CB_Draw's first slot - 1
define CB_P2000  $7D6B          ; CB_Upload: $2000 afterwards
define CB_NOBJ   $7D6C          ; CB_Draw: slots left
define CB_PROW   $7D6D          ; CB_Draw: the room's CBS_PalMap row
define CB_LIM    $7D6E          ; CB_Draw: OAM index to stop at (CB_MAXSPR sprites)
define CB_MAXSPR 32             ; CV3 sprites a frame at most: CPU time (tools/profile_madforest.py)

incsrc ../hack/gen/cv3_sprites.asm

bank $45
org $AE00
CB_Upload:                      ; A = room, Y = $2000 afterwards; bank $45 at $A000
  STY {CB_P2000}
  STA {CB_CHR}
  TAX
  LDA $F5
  PHA
  LDA #$4B
  STA $F5
  JSR {Bank_Apply}
  LDA $FF
  AND #$7B                      ; NMI off, +1
  STA $2000
  LDA CBS_UpLo,x
  STA $00
  LDA CBS_UpHi,x
  STA $01
  LDY #0
  LDA ($00),y
  STA $02                       ; patterns
  BEQ .pal
  INC $00
  BNE .tile
  INC $01
.tile:
  LDA $2002
  LDY #1
  LDA ($00),y
  STA $2006
  DEY
  LDA ($00),y
  STA $2006
  LDY #2
  LDA ($00),y
  STA $04
  INY
  LDA ($00),y
  STA $05
  LDY #0
-
  LDA ($04),y
  STA $2007
  INY
  CPY #16
  BNE -
  LDA $00
  CLC
  ADC #4
  STA $00
  BCC +
  INC $01
+
  DEC $02
  BNE .tile
.pal:
  TXA
  ASL
  ASL
  ASL
  TAX
  LDY #0
-
  LDA CBS_Pal+$2000,x           ; (tables at $9000 of the $8000 view)
  STA $0618,y
  STA $0638,y
  INX
  INY
  CPY #8
  BNE -
  LDA #$FF
  STA $18
  PLA
  STA $F5
  JSR {Bank_Apply}
  LDA {CB_P2000}
  STA $2000
  RTS
  warnpc $B000

org $8800
  JMP CB_Draw                   ; Quote_BankY routine 0 (Core_Rain): X = OAM index -> X
CB_DTypes:
  db $08,$0A,$0E,$12            ; obj_type order of CBS_R* (tools/cv3_sprites.py TYPES)
CB_Draw:
  STX $00                       ; OAM index
  TXA
  CLC
  ADC #{CB_MAXSPR}*4
  BCC +
  LDA #0                        ; to the end of OAM
+
  STA {CB_LIM}
  LDA $22
  CMP #6
  BNE .out
  LDA $0300
  CMP #1
  BNE .out
  LDY {CB_ROOM}
  CPY #10
  BCS .out
  CPY {CB_CHR}
  BNE .out
  LDA CBS_RoomLo,y
  STA $02
  LDA CBS_RoomHi,y
  STA $03
  TYA
  ASL
  ASL
  STA {CB_PROW}                 ; CBS_PalMap row
  LDX {CB_ROT}
  INX
  CPX #$12
  BCC +
  LDX #0
+
  STX {CB_ROT}
  STX $01                       ; slot - 1, from this frame's start
  LDA #$12
  STA {CB_NOBJ}
.obj:
  LDX $01
  INX
  JSR CB_DrawObj
  LDA $00
  CMP {CB_LIM}
  BEQ .full
  INC $01
  LDA $01
  CMP #$12
  BCC +
  LDA #0
  STA $01
+
  DEC {CB_NOBJ}
  BNE .obj
.out:
  LDX $00
  RTS
.full:
  LDX $00                       ; (0: OAM full; else CB_MAXSPR reached)
  RTS

CB_DrawObj:                     ; X = CV3 slot
  LDA {C_ANIM},x
  BNE +
.no:
  RTS
+
  LDA {C_FLAGS},x
  BMI .no
  LDA {C_Y},x
  BEQ .no
  CMP #$FC
  BCS .no
  SEC
  SBC #1                        ; OAM displays its first row one scanline later
  STA $0C
  LDA {C_TYPE},x
  LDY #3
-
  CMP CB_DTypes,y
  BEQ +
  DEY
  BPL -
  RTS
+
  TYA
  ASL
  ASL
  TAY
  LDA {C_ANIM},x
  SEC
  SBC ($02),y                   ; first sprite id
  BCC .no
  LSR
  INY
  CMP ($02),y                   ; ids
  BCS .no
  ASL
  STA $04
  INY
  LDA ($02),y
  STA $06
  INY
  LDA ($02),y
  STA $07
  LDY $04
  LDA ($06),y
  STA $08
  INY
  LDA ($06),y
  STA $09
  ORA $08
  BEQ .no
  LDA {C_X},x
  STA $0D
  LDY #0
  LDA {C_FACE},x
  BNE +
  LDY #$40                      ; facing right: H-flip, X = posX + ($F8 - dx)
+
  STY $0E
  LDA {C_SPRA},x                ; per CV3 palette: MM4 palette (spr_A overrides the frame's)
  BEQ .pm
  STA $0F
  AND #3
  ORA {CB_PROW}
  TAY
  LDA $0F
  AND #$FC
  ORA CBS_PalMap,y
  STA $04
  STA $05
  STA $06
  STA $07
  JMP .go
.pm:
  LDY {CB_PROW}
  LDA CBS_PalMap,y
  STA $04
  LDA CBS_PalMap+1,y
  STA $05
  LDA CBS_PalMap+2,y
  STA $06
  LDA CBS_PalMap+3,y
  STA $07
.go:
  LDY #0
  LDA ($08),y
  STA $0A                       ; sprites
  INY
  LDX $00
.spr:
  LDA ($08),y                   ; dy (bank_9A $8079's carry rule: on screen 0-$EF)
  BMI .yn
  CLC
  ADC $0C
  BCS .s4
  BCC .yc
.yn:
  CLC
  ADC $0C
  BCC .s4
.yc:
  CMP #$F0
  BCS .s4
  STA $0200,x
  INY
  LDA ($08),y                   ; tile
  STA $0201,x
  INY
  LDA ($08),y                   ; attributes
  STY $0B
  PHA
  AND #3
  TAY
  PLA
  AND #$FC
  EOR $0E
  ORA $0004,y
  STA $0202,x
  LDY $0B
  INY
  BIT $0E
  BVS .xr
  LDA ($08),y                   ; dx
  JMP .xs
.xr:
  LDA ($08),y
  EOR #$FF
  SEC
  ADC #$F8
.xs:
  BMI .xn
  CLC
  ADC $0D
  BCS .xh
  BCC .xo
.xn:
  CLC
  ADC $0D
  BCC .xh
.xo:
  STA $0203,x
  INY
  INX
  INX
  INX
  INX
  CPX {CB_LIM}
  BEQ .full
  DEC $0A
  BNE .spr
  STX $00
  RTS
.xh:
  LDA #$F8                      ; off the sides: not drawn
  STA $0200,x
  INY
  DEC $0A
  BNE .spr
  STX $00
  RTS
.s4:
  INY
  INY
  INY
  INY
  DEC $0A
  BNE .spr
  STX $00
  RTS
.full:
  STX $00
  RTS
  warnpc $9000

; CV3 checks whip contact separately from body overlap. Keep the proxy
; at the body so a Buster striking empty space cannot hurt the skeleton.
bank $45
org $A680
CB_WhipContact:
  LDA $0408,x
  BPL .done
  LDA $3C
  BNE .done
  LDA $30
  CMP #6
  BCS .done
  LDA $0480,x
  AND #$7F
  TAY
  LDA {C_ANIM},y
  CMP #$EE
  BNE .done
  LDA {C_Y},y
  SEC
  SBC {C_Y}
  CLC
  ADC #14
  CMP #29
  BCS .done
  LDA {C_X}
  SEC
  SBC {C_X},y
  PHA
  LDA {C_FACE},y
  BNE .left
  PLA
  BCC .done
  CMP #56
  BCS .done
  JMP Balloon_Contact
.left:
  PLA
  BCS .done
  CMP #$C9
  BCC .done
  JMP Balloon_Contact
.done:
  RTS
  warnpc $A800
