; Mad Forest (stage 6) room engine: Castlevania III's Forest of Madness, all ten rooms, linked
; the way CV3 links them (user, 2026-12-19: "Change MM4's camera/room engine", "Real CV3 stairs").
; Data: tools/madforest_stage.py -> hack/gen/madforest_stage.asm (stage bank $26, tables here).
;
; * Stairs (bank_8E _off051): a player state. Mega Man's state 3 (ladder) runs MF_Stair first
;   (state table entry -> Plains_Far -> MF_Stair50, no fixed-bank code); on stairs he walks the
;   diagonal 1 px a frame each way (Up or the
;   rising direction climbs, Down or the other way descends), can fire, cannot jump, and steps
;   off at a stair end. Mount: hold Up at a bottom end / Down at a top end, within CV3's window
;   (feet within 6 px, X within 13 px); CV3 walks to the stair first, here he snaps to it.
;   Floors a staircase passes through are ladder tops ($40) in the map (tools/madforest_stage.py),
;   so MM4's in-a-wall death check ($3A808A) lets him through, as CV3 does.
; * Room transfers (bank_90 _off044 stair bytes; sub-level starts bank_88 _off048): leaving the
;   top or bottom of the room on stairs goes to the room above/below, camera screen + n, the
;   same screen X, Y -/+ 192, still on the same stairs; the sub-level doors/edges go to the next
;   sub-level's start. A transfer redraws the screen with rendering off (CV3 scrolls vertically;
;   approximation). The last room's boss door into the arena is MM4's own.
; * $2E (MM4's screen within the room) follows the camera, so rooms entered mid-way scroll back.
;
; Entry: MF_Tick (bank $41 at $8800, from Plains_WaterTick -> MF_Tick50, stage 6, every frame);
; MF_Stair (bank $41 at $A000: player state 3, entry -> Plains_Far -> MF_Stair50).

define MF_SEG   $6040           ; current stair segment
define MF_ON    $6041           ; 1 = Mega Man is on stairs (state 3)
define MF_T     $6042           ; transfer being made
define MF_UP    $6043           ; 1 = the transfer goes up
define MF_C     $6044           ; ($6044-$6045) column being drawn
define MF_N     $6046           ; columns left
define MF_ROOM  $6047
define MF_PX    $6048           ; ($6048-$6049) Mega Man's X at the end of the last frame
define MF_PY    $604A           ; his Y then (MM4's ladder grab moves both: see MF_Body)

define MF_Bank_Apply  $FF37
define MF_ScreenOff   $C369
define MF_ScreenOn    $C373
define MF_RoomPal     $CEE1
define MF_DrawCol     $CFB1     ; column $24 of screen $2A -> $0780 list
define MF_Flush       $C330     ; $0780 list -> PPU (rendering off)
define MF_ClearObjs   $C43B     ; Obj_ClearKeepShield: slots 1-$17, Misery's shield kept
define MF_SetAnim     $F446
define MF_GroundY     $F324     ; Obj_SetGroundYSpeed
define MF_FIRE        $8CBD     ; Player_FireWeapon (bank $3C)
define MF_LADDER      $8420     ; Player_State03_Ladder (bank $3C)

; --- Mega Man's state 3 -> Plains_Far directly (no fixed-bank space left). Player_Update jumps
; there with A = >Plains_Far, which the bank $50 dispatcher sends to MF_Stair50; MF_Stair50
; then slips the bank $3C routine to go on to under Plains_Far's return, so Plains_Far's last
; RTS (Bank_Apply's, bank $3C back at $8000) enters it and its RTS returns from Player_Update.
bank $3C                        ; Player_Update's state table, entry 3
org $80FD
  db Plains_Far
org $8111
  db Plains_Far>>8

; --- bank $50 (free after the Plains transitions) ---
bank $50
org Plains50End
MF_Tick50:                      ; stage 6's frame tick (Plains_WaterTick): bank $41 routine 0
  LDA #0
  LDY #$41
  JMP Quote_BankY
MF_Stair50:                     ; Plains_Far routine >Plains_Far: MF_Stair, bank $41 mapped at $A000
  LDA $F6
  PHA
  LDA #$41
  STA $F6
  JSR {MF_Bank_Apply}
  JSR MF_Stair                  ; $00/$01 = target - 1 (an RTS address)
  PLA
  STA $F6
  JSR {MF_Bank_Apply}
  PLA                           ; stack: ret into Plains_Far (2), saved $F5, ret of Player_Update
  STA {MF_C}
  PLA
  STA {MF_C}+1
  PLA
  TAX
  LDA $01
  PHA
  LDA $00
  PHA
  TXA
  PHA
  LDA {MF_C}+1
  PHA
  LDA {MF_C}
  PHA
  LDX #0                        ; restore Mega Man's object slot (clobbered by saved $F5 in TAX)
  RTS
MF_Chr50:                       ; stage start (Plains_InitialGfx, rendering off): the room's
  LDA $F6                       ; CV3 enemy patterns/palettes
  PHA
  LDA #$45
  STA $F6
  JSR {MF_Bank_Apply}
  LDA $FF
  AND #$FE
  TAY
  LDA $46                       ; the checkpoint's room ($3EC583; $2B is set after this)
  AND #$0F
  CMP #10
  BCS +
  JSR CB_Upload
+
  PLA
  STA $F6
  JMP {MF_Bank_Apply}
  warnpc $8500

; --- bank $41 ---
bank $41
org $8800
  JMP MF_Tick

org $B000                       ; (bank $41 offset $1000, run at $A000-$BFFF)
; ---------------------------------------------------------------------------------------
; MF_Stair: state 3. $A000 = bank $27 here. Out: $00/$01 = the bank $3C routine to go on to
; (MM4's ladder when not on stairs, else Player_FireWeapon so the weapon works on stairs).
MF_Stair:
  LDA $22                       ; (MF_ON is battery RAM: anything at power-on)
  CMP #$06
  BNE .ladder
  LDA {MF_ON}
  BNE .on
.ladder:
  LDA #$1F                      ; MF_LADDER - 1
  STA $00
  LDA #$84
  STA $01
  RTS
.on:
  LDX #0
  LDY {MF_SEG}
  LDA $33                       ; firing: CV3 stands still on the stairs while attacking
  BNE .still
  LDA $16
  AND #$08
  BNE .up
  LDA $16
  AND #$04
  BNE .down
  LDA $16
  AND #$03                      ; Right = 1, Left = 2
  BEQ .still
  LSR                           ; C = Right
  LDA MF_SegDirA,y               ; dir 0 rises to the right
  BCS +
  EOR #$01
+
  CMP #$00
  BEQ .up
  BNE .down
.still:
  LDA #$01                      ; standing
  JMP .anim
.up:
  DEC $0378
  LDA MF_SegDirA,y
  JSR .stepx                    ; dir 0: x+1, facing right
  LDA MF_SegTopA,y
  BEQ .walk                     ; leaves through the top (MF_Tick)
  CMP $0378
  BCC .walk
  STA $0378
  JMP .off
.down:
  INC $0378
  LDA MF_SegDirA,y
  EOR #$01
  JSR .stepx
  LDA MF_SegBotA,y
  CMP #$FF
  BEQ .walk
  STA $02
  LDA $0378
  CMP $02
  BCC .walk
  LDA $02
  STA $0378
.off:                           ; at the end: on the ground again
  LDA #0
  STA $30
  STA {MF_ON}
  JSR {MF_GroundY}
  LDA #$01
  BNE .anim
.walk:
  LDA #$04
.anim:
  CLC
  ADC $33                       ; MM4: the firing pose is the next animation
  CMP $0558
  BEQ +
  JSR {MF_SetAnim}
+
  LDA #$BC                      ; MF_FIRE - 1
  STA $00
  LDA #$8C
  STA $01
  RTS
; A = 0: one pixel right, facing right; else one pixel left, facing left
.stepx:
  BNE .left
  INC $0330
  BNE +
  INC $0348
+
  LDA $0528
  ORA #$40
  STA $0528
  RTS
.left:
  LDA $0330
  BNE +
  DEC $0348
+
  DEC $0330
  LDA $0528
  AND #$BF
  STA $0528
  RTS

  warnpc $B400

org $8810
; ---------------------------------------------------------------------------------------
; MF_Tick: every frame of stage 6 (Core_Hooks, $A000 = bank $27 on entry and exit).
MF_Tick:
  LDA $F6
  PHA
  LDA #$26
  STA $F6
  JSR {MF_Bank_Apply}
  JSR MF_Body
  LDA $0300                     ; keep this frame's position for the next one
  CMP #$01
  BNE +
  LDA $0330
  STA {MF_PX}
  LDA $0348
  STA {MF_PX}+1
  LDA $0378
  STA {MF_PY}
+
  JSR CB_Frame                  ; CV3's enemies (hack/madforest_cv3.asm)
MF_CBFrameRet:                  ; (tools/profile_madforest.py)
  PLA
  STA $F6
  JMP {MF_Bank_Apply}

MF_Body:
  LDA $0300                     ; gameplay only (the hook also runs on the stage select and
  CMP #$01                      ; boss intro screens, $22 = 6 there too): Mega Man's object
  BNE .rts
  LDA $2B                       ; rooms 1-9 have no $20 in $B530, so that MM4's scrolling never
  ORA #$20                      ; walks on into room + 1 at a room's right end ($3ECB11; only the
  STA $2B                       ; arena keeps it, for the boss door); $2B keeps it (horizontal
  AND #$0F                      ; room: the menu's redraw, $3C96BD)
  TAX
  STX {MF_ROOM}
  LDA $F9                       ; the camera's screen within the room
  SEC
  SBC MF_RoomStart,x
  STA $2E
  LDA $30
  CMP #$03
  BEQ .stairs
  LDY #0
  STY {MF_ON}
  CMP #$00
  BNE +
  JSR MF_Mount
  JMP MF_Edges
+
  CMP #$01
  BEQ MF_Edges
.rts:
  RTS
.stairs:
  LDA {MF_ON}
  BNE +
  STA $30                       ; MM4's ladder on a stair-cut ladder top ($40): no ladders here
  LDA {MF_PX}                   ; MM4's grab moved him onto the 'ladder' (x centred, y +12):
  STA $0330                     ; back to where he stood, or the stair check below misses
  LDA {MF_PX}+1                 ; and he drops into the stair shaft (a pit)
  STA $0348
  LDA {MF_PY}
  STA $0378
  JSR MF_Mount                  ; (the stairs instead, when at an end)
  LDA {MF_ON}
  BNE .mounted
  LDX #0                        ; not at an end: standing, as before the grab (no bob)
  JSR {MF_GroundY}
  LDX {MF_ROOM}
.mounted:
  JMP MF_Edges
+
  LDA $0378
  CMP #$14
  BCS +
  LDY MF_TUp,x
  CPY #$FF
  BEQ +
  LDA #1
  STA {MF_UP}
  JMP MF_Transfer
+
  CMP #$D4
  BCC MF_Edges
  LDY MF_TDown,x
  CPY #$FF
  BEQ MF_Edges
  LDA #0
  STA {MF_UP}
  JMP MF_Transfer

MF_Edges:                       ; X = room
  LDA $FC
  BNE .rts
  LDA $2E
  CMP $2D
  BNE .left
  LDA $0330
  CMP #$F0
  BCC .left
  LDY MF_TRight,x
  CPY #$FF
  BEQ .left
  JMP MF_Transfer
.left:
  LDA $2E
  BNE .rts
  LDA $0330
  CMP #$11
  BCS .rts
  LDY MF_TLeft,x
  CPY #$FF
  BEQ .rts
  JMP MF_Transfer
.rts:
  RTS

; Up at a bottom end / Down at a top end, feet within 6 px, X within 13 px: onto the stairs
MF_Mount:
  LDA $16
  AND #$0C
  BEQ .rts
  STA $00
  LDY MF_EndFirst,x
.next:
  TYA
  CMP MF_EndFirst+1,x
  BCS .rts
  LDA MF_EndFlag,y
  AND #$80
  BEQ .bottom
  LDA #$04                      ; a top end: Down
  BNE .key
.bottom:
  LDA #$08                      ; a bottom end: Up
.key:
  AND $00
  BEQ .skip
  LDA $0378
  SEC
  SBC MF_EndY,y
  CLC
  ADC #5
  CMP #11
  BCS .skip
  LDA MF_RoomStart,x            ; the end's X across the stage
  CLC
  ADC MF_EndXHi,y
  STA $02
  LDA $0330
  SEC
  SBC MF_EndX,y
  STA $01
  LDA $0348
  SBC $02
  STA $03                       ; $03:$01 = player X - stair X
  LDA $01
  CLC
  ADC #12
  STA $01
  LDA $03
  ADC #0
  BNE .skip
  LDA $01
  CMP #25
  BCS .skip
  LDA MF_EndX,y                 ; on: at the end exactly
  STA $0330
  LDA $02
  STA $0348
  LDA MF_EndY,y
  STA $0378
  LDA MF_EndSeg,y
  STA {MF_SEG}
  LDA #1
  STA {MF_ON}
  LDA #$03
  STA $30
  LDX #0
  JSR {MF_GroundY}
  LDX {MF_ROOM}
.rts:
  RTS
.skip:
  INY
  BNE .next

; ---------------------------------------------------------------------------------------
; Y = transfer: draw the new room with rendering off, then go on there.
MF_Transfer:
  STY {MF_T}
  JSR {MF_ScreenOff}
  LDA $FF                       ; no NMI while the PPU is written, +32 (columns)
  AND #$7F
  ORA #$04
  STA $2000
  LDY {MF_T}
  LDX MF_TrDest,y
  STX {MF_ROOM}
  LDA $B530,x
  AND #$10
  ORA #$20                      ; a horizontal room (flag $20 is off in $B530: see MF_Body)
  ORA {MF_ROOM}
  STA $2B
  LDA $B530,x
  AND #$0F
  STA $2D
  LDA MF_TrMode,y
  BNE .start
  ; stairs: camera screen in the room + n, same screen X, Y -/+ 192, the stairs go on
  LDA $0348
  SEC
  SBC $F9
  STA $00                       ; the player's screen relative to the camera
  LDA $2E
  CLC
  ADC MF_TrCam,y
  CLC
  ADC MF_RoomStart,x
  STA $F9
  CLC
  ADC $00
  STA $0348
  LDY {MF_SEG}
  LDA {MF_UP}
  BEQ +
  LDA $0378
  CLC
  ADC #$C0
  STA $0378
  LDA MF_SegUp,y
  JMP .seg
+
  LDA $0378
  SEC
  SBC #$C0
  STA $0378
  LDA MF_SegDown,y
.seg:
  STA {MF_SEG}
  JMP .common
.start:                         ; a sub-level start: standing, camera on a screen
  LDA MF_TrCam,y
  CLC
  ADC MF_RoomStart,x
  STA $F9
  STA $0348
  LDA #0
  STA $FC
  LDA MF_TrX,y
  STA $0330
  LDA MF_TrY,y
  STA $0378
  LDA $0528
  AND #$BF
  ORA MF_TrFace,y
  STA $0528
  LDA #0
  STA $30
  STA {MF_ON}
  LDX #0
  JSR {MF_GroundY}
  LDA #$01
  JSR {MF_SetAnim}
.common:
  LDX {MF_ROOM}
  LDA $F9
  SEC
  SBC MF_RoomStart,x
  STA $2E
  LDA #0
  STA $0390
  LDA $FC
  STA $25
  LDA $0330
  STA $27
  LDA $0348
  STA $28
  JSR {MF_ClearObjs}
  JSR {MF_RoomPal}
  JSR MF_Chr41                  ; CV3 enemies' patterns/palettes for the room
  ; columns: the camera's to 32 on (MM4 hides the leftmost 8 px; the 33rd is the scroll cursor)
  LDA $F9
  STA {MF_C}+1
  LDA $FC
  LSR
  LSR
  LSR
  STA {MF_C}
  LDA {MF_C}+1                  ; MF_C = F9 * 32 + FC / 8
  LSR
  LSR
  LSR
  STA $00
  LDA {MF_C}+1
  ASL
  ASL
  ASL
  ASL
  ASL
  ORA {MF_C}
  STA {MF_C}
  LDA $00
  STA {MF_C}+1
  LDA #33
  STA {MF_N}
.col:
  LDA {MF_C}
  AND #$1F
  STA $24
  LDA {MF_C}+1
  STA $00
  LDA {MF_C}
  LSR $00
  ROR
  LSR $00
  ROR
  LSR $00
  ROR
  LSR $00
  ROR
  LSR $00
  ROR
  STA $2A
  JSR {MF_DrawCol}
  JSR {MF_Flush}
  INC {MF_C}
  BNE +
  INC {MF_C}+1
+
  DEC {MF_N}
  BNE .col
  LDA #$FF
  STA $0780
  LDA #0
  STA $1A
  STA $19
  LDA #1
  STA $23
  STA $2F
  LDY $F9
  LDA $B300,y
  STA $9E
  STA $9F
  LDA $FF
  STA $2000
  JMP {MF_ScreenOn}

MF_Chr41:                       ; rendering off, NMI off, +32 before and after
  LDA $F6
  PHA
  LDA #$45
  STA $F6
  JSR {MF_Bank_Apply}
  LDA $FF
  AND #$7F
  ORA #$04
  TAY
  LDA {MF_ROOM}
  CMP #10
  BCS +
  JSR CB_Upload
+
  PLA
  STA $F6
  JMP {MF_Bank_Apply}

  warnpc $9800
