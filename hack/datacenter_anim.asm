; The data centre's background tiles (stage 4). Four areas and the arena, each with tiles of its own; a room shows one area.
; CHR-RAM: tiles all areas share, then region A (bay, cooling plant, arena) and region B (server hall, core). Neighbouring areas
; never share a region: on the way into the next room its area's tiles go, 5 a frame, to the region that cannot be seen.
; An area's moving tiles are the first of its tiles; their other three pictures lie elsewhere in the ROM (tools/datacenter_stage.py).
; $60B0 = frames left, $60B1 = picture * 16 + place in the list (both the waterfalls' in stage 2);
; $60B2, $60DC = the area whose tiles are in region A, B ($FF: none, a menu has been over them).
define DC_HAS $60B2
define DC_VENT_ROOM 4
bank $50
org $8F3F
Dc_Anim:
  LDA $0130                     ; the energy bar is shown: no menu, no loading
  BPL .rts
  LDA $FA                       ; between two rooms, up or down: MM4 keeps half a row at $07D0 for four frames, in reach of the queue
  BNE .rts
  LDA $2B
  AND #15
  CMP #{DC_VENT_ROOM}
  BEQ .vent
  CMP #9
  BNE +
  LDA $7D00                     ; the fight is on (AG_ON)
  CMP #$A5
  BNE +
  LDA $7D23                     ; AG_TINT
  BEQ +
  LDA #5
  BNE .do
.vent:
  LDA #4
.do:
  JSR Dc_To10
+
  LDA $60B0
  BEQ .go
  DEC $60B0
.rts:
  RTS
.go:
  LDA $19                       ; the queue is in use (scrolling, the agents' prompt and lightning): next frame
  ORA $1A
  BNE .rts
  LDA #0
Dc_To10:                         ; A = routine of bank $10: 0 moving tiles, 1 on to another room, 2 stage start, 3 back from the menu, 4 the vents' air, 5 the arena's colours
  TAY
  LDA $F6
  PHA
  LDA #$10
  STA $F6
  JSR $FF37
  TYA
  JSR $BD00
  PLA
  STA $F6
  JMP $FF37
Dc_TransStart:
  LDA $22
  CMP #4
  BNE +
  LDA #1
  JSR Dc_To10
+
  JMP Shield_TransStart
Dc_InitGfx:                     ; the end of Plains_InitialGfx, A = the stage
  CMP #4
  BNE .rts
  LDA #2
  JSR Dc_To10
  LDA $46                       ; a start in one of the Guards' rooms: his patterns, which else come with the change of rooms
  CMP #{DC_VENT_ROOM}
  BEQ +
  CMP #7
  BNE .rts
+
  LDA #8                        ; their set in bank $29 (SWAP in tools/datacenter_stage.py)
  STA $50
  LDA $F6
  PHA
  LDA #$4C
  STA $F6
  JSR $FF37
  LDA $2002
  LDA #$1E
  STA $2006
  LDY #0
  STY $2006
  STY $00
  LDA #{DC_GUARD_PAGE}
  STA $01
  LDX #2
-
  LDA ($00),y
  STA $2007
  INY
  BNE -
  INC $01
  DEX
  BNE -
  PLA
  STA $F6
  JMP $FF37
.rts:
  RTS
Dc_Unlock:                      ; the end of Plains_LoadRoomCHR
  LDA $22
  CMP #4
  BNE +
  LDA #3
  JSR Dc_To10
+
  JMP Plains_SplitUnlock
  warnpc $9001

bank $10
org $B700
Dc_Tint:                        ; ---- the arena fades out and comes back in the colours of the agent whose turn it is (palettes 0 and 2)
  DEC $7D23
  LDA $7D23
  AND #3
  BNE .rts
  LDA $7D23
  LSR
  LSR
  STA $00                       ; 6-4 darker, 3-0 the new ones, so many steps down
  LDA $7D05                     ; AG_WHO
  ASL
  STA $01
  ASL
  ADC $01
  TAY
  LDX #1
.colour:
  LDA $00
  CMP #4
  LDA #1
  BCS .old
  LDA Dc_Tints,y
  STA $0620,x
  STA $01
  LDA $00
  BPL .down
.old:
  LDA $0600,x
  STA $01
  LDA #1
.down:
  STA $02
  LDA $01
-
  DEC $02
  BMI .set
  SEC
  SBC #$10
  BCS -
  LDA #$0F
.set:
  STA $0600,x
  INY
  INX
  CPX #4
  BNE +
  LDX #9
+
  CPX #12
  BNE .colour
  LDA #$FF
  STA $18
.rts:
  RTS
  warnpc $B801
org $BD00
Dc_Bank10:
  CMP #1
  BCC +
  BEQ .trans
  CMP #4
  BCC .load
  BNE .tint
  JMP Dc_Vent
.tint:
  JMP Dc_Tint
.load:
  JMP Dc_Load
.trans:
  JMP Dc_Trans
+
  JSR Dc_Area                   ; ---- moving tiles
  LDA $60B1
  AND #15
  CLC
  ADC Dc_ListAt,x
  TAY
  LDA Dc_List,y
  BPL .send
  LDA Dc_AnimWait,x             ; list is through: next picture
  STA $60B0
  LDA $60B1
  AND #$30
  CLC
  ADC #$10
  AND #$30
  STA $60B1
  RTS
.send:
  TAY
  LDA Dc_To,y                   ; tile number * 16
  JSR Dc_Times16
  STA $0780
  LDA $00
  STA $0781
  LDA Dc_Count,y
  STA $02
  LDA $60B1                     ; the part's picture, tile number * 16 bytes in
  LSR
  LSR
  LSR
  LSR
  AND #3
  ORA Dc_Part,y
  TAX
  INC $60B1
  LDA Dc_In,y
  JSR Dc_Times16
  STA $01
  LDA $00
  CLC
  ADC Dc_FromLo,x
  STA $00
  LDA $01
  ADC Dc_FromHi,x
  STA $01
  LDA $F5
  PHA
  LDA Dc_FromBank,x
  STA $F5
  JSR $FF37
  LDY #0
-
  LDA ($00),y
  STA $0783,y
  INY
  CPY $02
  BNE -
  JSR Dc_Queue
  PLA
  STA $F5
  JMP $FF37
Dc_Vent:                        ; ---- over a vent Mega Man rises, 3 pixels a frame at most, to $VentTop; he steers as in a jump
  LDX Dc_VentCount
-
  LDA $0348
  CMP Dc_VentAt,x
  BNE .next
  LDA $0330
  CMP Dc_VentX0,x
  BCC .next
  CMP Dc_VentX1,x
  BCS .next
  LDA $0378
  CMP Dc_VentTop,x
  BCS .lift
.next:
  DEX
  BPL -
  RTS
.lift:
  LDA $30
  BEQ .stands
  CMP #1
  BNE .rts
  LDA $03D8
  CLC
  ADC #$90
  STA $03D8
  LDA $03F0
  ADC #0
  STA $03F0
  BMI .air
  CMP #3
  BCC .air
  LDA #3
  BNE .set
.stands:
  LDA #1
  STA $30
.set:
  STA $03F0
  LDA #0
  STA $03D8
.air:
  LDA #1
  STA $0498                     ; letting go of A doesn't end it
.rts:
  RTS
Dc_Times16:                     ; A * 16 -> A (high), $00
  PHA
  ASL
  ASL
  ASL
  ASL
  STA $00
  PLA
  LSR
  LSR
  LSR
  LSR
  RTS
Dc_Queue:                       ; Y = bytes
  LDA #$FF
  STA $0783,y
  DEY
  STY $0782
  STA $19
  RTS
Dc_Area:                        ; X = the room's area
  LDA $2B
  AND #15
  TAX
  LDA Dc_RoomArea,x
  TAX
  RTS
Dc_Trans:                       ; ---- the picture stands still for as long as the tiles take
  JSR Dc_Area
  LDY Dc_Region,x
  TXA
  CMP {DC_HAS},y
  BNE +
  RTS
+
  JSR Dc_Blob
.wait:
  LDA $9A                       ; not 0: the interrupt leaves the PPU alone, the frame's work isn't done yet
  PHA
  LDA #0
  STA $9A
  JSR $FF1C
  PLA
  STA $9A
  LDA $19
  ORA $1A
  ORA $18                       ; colours on top of five tiles would not fit into vertical blank
  BNE .wait
  LDA $55
  BEQ .done
  LDA $59
  STA $0780
  LDA $58
  STA $0781
  LDY #0
.tile:
  LDX #16
-
  LDA ($52),y
  STA $0783,y
  INY
  DEX
  BNE -
  DEC $55
  BEQ .full
  CPY #$50                      ; no more fit into vertical blank
  BNE .tile
.full:
  TYA
  CLC
  ADC $52
  STA $52
  BCC +
  INC $53
+
  TYA
  CLC
  ADC $58
  STA $58
  BCC +
  INC $59
+
  JSR Dc_Queue
  JMP .wait
.done:
  PLA
  STA $F5
  JMP $FF37
Dc_Blob:                        ; X = area, Y = its region: where from, where to; the old $F5 is left on the stack below the return address
  PLA
  STA $56
  PLA
  STA $57
  LDA $F5
  PHA
  LDA $57
  PHA
  LDA $56
  PHA
  TXA
  STA {DC_HAS},y
  LDA #0
  STA $60B0
  STA $60B1
  LDA Dc_BlobLo,x
  STA $52
  LDA Dc_BlobHi,x
  STA $53
  LDA Dc_BlobN,x
  STA $55
  LDA Dc_BlobToLo,x
  STA $58
  LDA Dc_BlobToHi,x
  STA $59
  LDA Dc_BlobBank,x
  STA $F5
  JMP $FF37
Dc_Load:                        ; ---- the screen is off. A = 2: the stage's set has just brought the bay's and the hall's tiles; 3: only half of them
  CMP #2
  BEQ .new
  LDA #$FF
  STA {DC_HAS}
  STA {DC_HAS}+$2A
  BNE .go
.new:
  LDA #0
  STA {DC_HAS}
  STA $60B0
  STA $60B1
  LDA #1
  STA {DC_HAS}+$2A
.go:
  JSR Dc_Area
  LDY Dc_Region,x
  TXA
  CMP {DC_HAS},y
  BNE +
  RTS
+
  JSR Dc_Blob
  LDA $2002
  LDA $59
  STA $2006
  LDA $58
  STA $2006
.copy:
  LDY #0
-
  LDA ($52),y
  STA $2007
  INY
  CPY #16
  BNE -
  LDA $52
  CLC
  ADC #16
  STA $52
  BCC +
  INC $53
+
  DEC $55
  BNE .copy
  PLA
  STA $F5
  JMP $FF37
incsrc ../hack/gen/datacenter_anim.asm
Dc_AnimEnd:
  warnpc $C001
