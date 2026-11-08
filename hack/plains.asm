; Plains of Passage: Shovel Knight's first stage as Drill Man's stage (docs/PLAINS_STAGE.md).
; tools/plains_runtime_art.py packs each native room into data banks $64-$6D
; and CHR $6E-$72. tools/plains_post.py preserves native shared routing/spawn tables.
; Map logical stage bank $22 to the current room. Upload 4 KB with rendering off;
; keep the background dark during room pans, then restore the target palette.

incsrc ../hack/gen/plains_data.asm

define Bank_Apply  $FF37         ; code_3FFF37: map $F5 at $8000, $F6 at $A000
define Room_Pal    $CEE1         ; code_3ECEE1: a room's palette and transition setup
define Next_Frame  $FF1C         ; code_3FFF1C
define Screen_Off  $C369         ; code_3EC369 (NMI leaves the PPU alone while $EA != 0)
define Screen_On   $C373
define Stage_Init2 $C457         ; code_3EC457

; --- fixed bank $3F: 83 bytes of unreferenced code at $E20E (after code_3FE20C's RTS) ----
bank $3F
org $E20E
; Bank_Apply, instead of LDA $F6 / STA $F4: stage 2's current room-data bank.
; Out: A = the bank (written to the MMC3 next), $F4 = its shadow.
Plains_DataBank:
  LDA $F6
  CMP #$22
  BNE .set
  LDA $22
  CMP #$02
  BNE .d22
  LDA $2B
  AND #$0F
  CMP #10
  BCS .d22
  CLC
  ADC #$64
  BNE .set
.d22:
  LDA #$22
.set:
  STA $F4
  RTS

; call routine A of bank $50 (mapped at $8000), the caller's $8000 bank back after
Plains_Far:
  TAY
  LDA $F5
  PHA
  LDA #$50
  STA $F5
  JSR {Bank_Apply}
  TYA
  JSR $8000
  PLA
  STA $F5
  JMP {Bank_Apply}

Plains_TransStub:               ; vertical transition start (was JSR code_3ECEE1)
  LDA #$00
  JMP Plains_Far
Plains_EndStub:                 ; vertical transition end (was LDA $2B / AND #$20)
  LDA #$01
  JSR Plains_Far
  LDA $2B
  AND #$20
  RTS
Plains_StartStub:
  LDA #2
  JMP Plains_Far
Plains_HorizStub:
  LDA #5
  BNE Plains_Far
Plains_FixedEnd:
  warnpc $E262                  ; (code_3FE261's RTS stays)

org $FF4E                       ; Bank_Apply: LDA $F6 / STA $F4
  JSR Plains_DataBank
  NOP
bank $3F
org $E642
  JSR Plains_HorizStub
bank $3E
org $CB68
  JSR Plains_HorizStub
org $CDE3                       ; vertical transition: JSR code_3ECEE1
  JSR Plains_TransStub
org $CE7B                       ; transition done: LDA $2B / AND #$20
  JSR Plains_EndStub
  NOP
org $C597
  LDA #3
  JSR Plains_Far
org $C541                       ; stage start / restart: JSR code_3EC457
  JSR Plains_StartStub

; --- bank $50: the transitions ----------------------------------------------------------
bank $50
org $8000
  CMP #0
  BNE +
  JMP Plains_Trans
+
  CMP #1
  BNE +
  JMP Plains_End
+
  CMP #2
  BNE +
  JMP Plains_Start
+
  CMP #3
  BNE +
  JMP Plains_InitialGfx
+
  CMP #5
  BEQ Plains_Horizontal
  JMP Plains_LoadRoomCHR
Plains_Horizontal:
  JSR {Room_Pal}
  LDA $22
  CMP #2
  BNE .done
  LDA $2B                       ; the new room's patterns already loaded (rooms 8/9 share
  AND #15                       ; one set): an ordinary pan, no blackout
  TAX
  LDA Plains_ChrGroup,x
  CMP $60DC
  BEQ .done
  LDX #15
  LDA #$0F
-
  STA $0600,x
  DEX
  BPL -
  STA $0610
  LDA #$FF
  STA $18
  LDA #1
  STA $60B2                   ; restore after the horizontal pan reaches FC=0
  LDA $EA
  PHA
  JSR {Screen_Off}
  JSR Plains_LoadRoomCHR
  PLA
  BNE .done
  JSR {Screen_On}
.done:
  RTS
Plains_Start:
  ; Doc Robot (stage 7) is a chain of MM3's four Doc Robot stages (hack/docrobot_stages.asm):
  ; choosing him starts Doc Needle's stage (0). Stage 7 itself (Doc Shadow's) starts when the
  ; chain arrives ($60DB), at a checkpoint, or, for tests, with Select held (the boss corridor).
  LDA $22
  CMP #7
  BNE .rooms
  LDA $1F
  ORA $60DB
  BNE .rooms
  LDA $16
  AND #$20
  BEQ .chainStart
  LDA #2
  STA $1F
  BNE .rooms
.chainStart:
  STA $22                       ; (A = 0)
.rooms:
  ; stages whose room layout is the hack's own: the checkpoint's room from its table row
  LDX $22
  CPX #8
  BCS .native
  LDA Plains_OwnRooms,x
  BEQ .native
  LDA $1F
  BEQ .set
  TXA
  ASL
  ADC $1F
  ASL
  ASL
  TAY
  LDA $C8A8,y                   ; $C8A7 + stage * 8 + checkpoint * 4 + 1
.set:
  STA $2B
  LDA #0
  STA $60B2
.native:
  JMP {Stage_Init2}
Plains_ChrGroup:                ; Plains room -> pattern set (tools/plains_runtime_art.py SHARED)
  db 0,1,2,3,4,5,6,7,8,8,10,11,12,13,14,15
Plains_OwnRooms:                ; Plains (2), the Doc Robot chain (0, 4, 5, 7)
  db 1,0,1,0,1,1,0,1
Plains_InitialGfx:
  LDX $22
  JSR $DA05
  LDA $22
  CMP #2
  BNE .rts
  JMP Plains_LoadRoomCHR
.rts:
  RTS
Plains_Trans:
  JSR {Room_Pal}
  LDA $22
  CMP #2
  BNE .rts
  LDX #15
  LDA #$0F
-
  STA $0600,x
  DEX
  BPL -
  STA $0610
  LDA #$FF
  STA $18
  JSR {Next_Frame}
  JSR {Screen_Off}
  JSR Plains_LoadRoomCHR
  JSR {Screen_On}
.rts:
  RTS
Plains_LoadRoomCHR:
  LDA #0
  STA $60B0
  STA $60B1
  LDA $22
  CMP #2
  BNE .done
  TXA
  PHA
  LDA $2B
  AND #15
  TAX
  LDA Plains_ChrGroup,x
  STA $60DC                     ; the pattern set now loaded
  PLA
  TAX
  TXA
  PHA
  LDA $F6
  PHA
  LDA $2B
  AND #15
  TAX
  LSR
  CLC
  ADC #$6E
  STA $F6
  JSR {Bank_Apply}
  LDA $2002
  LDA #0
  STA $2006
  STA $2006
  STA $00
  TXA
  AND #1
  ASL
  ASL
  ASL
  ASL
  CLC
  ADC #$A0
  STA $01
  LDX #16
  LDY #0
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
  JSR {Bank_Apply}
  PLA
  TAX
.done:
  RTS

; the transition is over: the new room's palette back
Plains_End:
  LDA $22
  CMP #$02
  BNE .rts
  LDA $0601
  CMP #$0F
  BNE .rts
  LDA $0621
  CMP #$0F
  BEQ .rts
  LDX #$0F
-
  LDA $0620,x
  STA $0600,x
  DEX
  BPL -
  LDA $0600
  STA $0610
  LDA #$FF
  STA $18
.rts:
  RTS
  warnpc $9000

; Restore the complete current room after the menu's borrowed patterns.
; Rendering is still off; leave all sprite patterns alone.
bank $47
org Quote_MenuCodeEnd
Plains_MenuRestore:
  LDA #4
  JMP Plains_Far
  warnpc $9000
