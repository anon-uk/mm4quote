; Big bosses with more tiles than fit (Ballos, the Doctor, the Red Ogre): docs/SPRITE_WORKFLOW.md.
; Sprite tiles $A0-$BF are always there (effects and what several poses share); $C0-$FF (CHR bank register R5,
; 1 KB unit 7) show the page of the boss's animation, from CHR-RAM units 8-23. Data: tools/boss_pages.py.
; The boss and Mega Man are also drawn first in every frame, so what flickers when there are more than 64
; sprites is the energy bars and the small objects, which take turns.
define PG_SLOT  $72F8           ; the boss's object slot
define PG_TYPE  $72F9           ; and type; $FF = no paged boss
define PG_STAGE $72FA           ; $22 (the pause menu changes it)
define PG_CUR   $72FB           ; R5's unit now
define PG_I     $72FC           ; place in Page_Data; the object being drawn
define PG_NEW   $72FD
define PG_TABLE $72FE           ; the boss's part of Page_Units
define PG_NEXT  $72FF           ; the small object to draw first

bank $4B
org $BB20
; --- copied to $7100 by Shot_Reset; runs from there ---
Page_Ram:
  JMP $7100+Page_Nmi-Page_Ram
  JMP $7100+Page_Order-Page_Ram
; $7106: X = the boss, A = Page_Data offset. Turns the screen off and on; X is kept
Page_Load:
  STA {PG_I}
  STX {PG_SLOT}
  TXA
  PHA
  LDA #$FF
  STA {PG_TYPE}
  LDA $22
  STA {PG_STAGE}
  LDA #23
  STA {PG_NEXT}
  JSR $C369                     ; Screen_Off (R5 = 7: Shot_Off)
  LDA $F5
  PHA
  JSR $7100+.data-Page_Ram
  LDA Page_Data-$2000,y
  STA {PG_NEW}
  LDA Page_Data-$1FFF,y
  STA {PG_TABLE}
  INC {PG_I}
  INC {PG_I}
  LDA #$1A
  LDX #2
  JSR $7100+.copy-Page_Ram
.next:
  JSR $7100+.data-Page_Ram
  LDA Page_Data-$2000,y
  BEQ .end
  INC {PG_I}
  LDX #5
  STX $F2                       ; (the NMI puts $8000 back from $F2)
  STX $8000
  STA $8001
  LDA #$1C
  LDX #4
  JSR $7100+.copy-Page_Ram
  JMP $7100+.next-Page_Ram
.end:
  LDA #5
  STA $F2
  STA $8000
  LDA #7
  STA $8001
  STA {PG_CUR}
  LDA {PG_NEW}
  STA {PG_TYPE}
  PLA
  STA $F5
  JSR $FF37                     ; Bank_Apply
  LDX #0
  LDA #$F8                      ; no sprites until the next are ready: the old ones have lost their tiles
-
  STA $0200,x
  INX
  BNE -
  STX $2003                     ; (to the PPU now: the next NMI does not if the main loop is still busy)
  LDA #2
  STA $4014
  DEC $EA                       ; Screen_On, but by the next NMI, together with the new sprites and the scroll
  LDA #$18                      ; (MM4's writes $2001 at once: the rest of that picture has the old ones)
  STA $FE
  PLA
  TAX
  RTS
; A = PPU page, X = how many 256 bytes, from the bank and address in Page_Data
.copy:
  STX $02
  BIT $2002
  STA $2006
  LDA #0
  STA $2006
  JSR $7100+.data-Page_Ram
  LDA Page_Data-$1FFF,y
  STA $00
  LDA Page_Data-$1FFE,y
  STA $01
  LDA Page_Data-$2000,y
  STA $F5
  INY
  INY
  INY
  STY {PG_I}
  JSR $FF37
  LDX $02
  LDY #0
-
  LDA ($00),y
  STA $2007
  INY
  BNE -
  INC $01
  DEX
  BNE -
  RTS
.data:                          ; Page_Data at $8000-$9FFF, Y = where we are in it
  LDA #$4B
  STA $F5
  JSR $FF37
  LDY {PG_I}
  RTS

; Shot_Nmi, once the frame's sprites are done
Page_Nmi:
  LDY #7
  LDA $22
  CMP {PG_STAGE}
  BNE .map
  LDX {PG_SLOT}
  LDA $0300,x
  BEQ .map
  CMP {PG_TYPE}
  BNE .rts                      ; (the object is changing into the next one: its sprites still use this page)
  LDA $0558,x
  AND #$1F
  CLC
  ADC {PG_TABLE}
  TAX
  LDY $7100+Page_Units-Page_Ram,x
.map:
  CPY {PG_CUR}
  BEQ .rts
  STY {PG_CUR}
  LDA #5
  STA $8000
  STY $8001
  LDA $F2
  STA $8000
.rts:
  RTS

; $3E:DB41, A = $95: which way round the objects are drawn this frame
Page_Order:
  LDX {PG_SLOT}
  LDY $0300,x
  CPY {PG_TYPE}
  BEQ .boss
  LSR
  BCS .reverse
  RTS                           ; MM4: the energy bars, then slots 0-23
.reverse:
  PLA
  PLA
  JMP $DB5C                     ; slots 23-0, then the bars
; Mega Man and the boss take turns at being first (8 sprites a line), so do the bars and the small objects (64 in all)
.boss:
  PLA
  PLA
  CPY #$43                      ; the twin Orchestrators (datacenter.asm) take turns at being the big one themselves
  BEQ .odd
  LDA $95
  LSR
  BCS .odd
  LDX #0
  JSR $7100+.draw-Page_Ram
  JSR $7100+.big-Page_Ram
  JSR $7100+.others-Page_Ram
  JMP $DEF2                     ; the energy bars
.odd:
  JSR $7100+.big-Page_Ram
  LDX #0
  JSR $7100+.draw-Page_Ram
  JSR $DEE2                     ; the energy bars
; The other objects, starting with the one that did not fit last time. One that does not fit is not shown in part.
.others:
  LDA #24
  STA {PG_NEW}
  LDA {PG_NEXT}
  STA {PG_I}
.object:
  LDX {PG_I}
  BEQ .skip
  LDA $0300,x
  BEQ .skip
  CPX {PG_SLOT}
  BEQ .skip
  LDA $97                       ; the next free sprite * 4, 0 = all 64 are used
  PHA
  JSR $7100+.draw-Page_Ram
  PLA
  TAY
  BEQ .skip
  LDA $97
  BNE .skip
  LDA {PG_I}
  STA {PG_NEXT}
  LDA {PG_TYPE}
  CMP #$43                      ; (better half a twin than none)
  BEQ .skip
  LDA #$F8
-
  STA $0200,y
  INY
  INY
  INY
  INY
  BNE -
.skip:
  DEC {PG_I}
  BPL +
  LDA #23
  STA {PG_I}
+
  DEC {PG_NEW}
  BNE .object
  RTS
.big:
  LDA #0
  STA $F6                       ; (0: so that its sprite bank and the one before it are both mapped)
  LDX {PG_SLOT}
.draw:
  STX $96
  LDA $0300,x
  BEQ +
  JMP $7FDB                     ; Wire_Render: MM4's $DB72 (it also runs the animations: every object gets here)
+
  RTS
incsrc ../hack/gen/boss_pages.asm ; (Page_RamEnd - Page_Ram: $1F8 at most, then come the variables) Page_Units; Page_Data at $BE00 (tools/boss_pages.py)

bank $3E
org $DB41
  JSR $7103                     ; (was LSR A / BCS $DB5C)
