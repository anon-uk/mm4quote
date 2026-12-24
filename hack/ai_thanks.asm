; The last screen: under PRESENTED BY CAPCOM a pen writes "Created with help from these three AI's", then Clawd, the Codex
; pet and the Gemini star quarrel, stare, laugh, notice the player and wave (user, 2026-12-23). MM4's part is untouched.
; Not part of main.asm: tools/ai_thanks.py assembles it after everything else, with its art and script, and puts the
; pieces into free room of the finished ROM. How it works: docs/CREDITS.md. Check: tools/verify_ai_thanks.py.

define RAM   $7500              ; runs here; the roll has finished with it ($7500-$7CCF)
define V     $7CB0
define PAGE  {V}+0              ; tile page to show from the next frame on, 0 = no change
define MODE  {V}+1              ; 0 waiting, 1 writing, 2 the play
define T     {V}+2
define PEN   {V}+3
define PHASE {V}+4              ; the star: which of its four pictures
define SPT   {V}+5
define SPEED {V}+6              ; frames a picture, 0 = not there yet
define DIRTY {V}+7              ; the star has to be drawn
define ATTR  {V}+8              ; its two attribute bytes
define DREW  {V}+10             ; this frame has a picture already
define VOICE {V}+11             ; what the star says at each quarter turn
define QUIET {V}+12             ; the waving goes on without a sound
define PTR   $04                ; and $05: script
define P     $06                ; and $07
define Q     $08
define N     $09
define HI    $0A
define LO    $0B

bank $1B
org $84A8                       ; (was JSR $8866, the scene's palette)
  JSR Stub
org $864E                       ; (was JSR $86B8, the stars move)
  JSR Step
org $9656
Stub:
  JSR $8866
  LDA $F6
  PHA
  LDX #0
  JSR Copy                      ; first the part that loads the art, then over it the one that plays
  JSR Load
  LDX #{AI_SECOND}
  JSR Copy
  PLA
  STA $F6
  JMP $FF37

Copy:                           ; chunks of 128 bytes from entry X on
  LDA #$00                      ; (RAM)
  STA {P}
  LDA #$75
  STA {P}+1
.chunk:
  LDA Chunks,x
  BEQ .rts
  STA $F6
  LDA Chunks+1,x
  STA {PTR}
  LDA Chunks+2,x
  STA {PTR}+1
  INX
  INX
  INX
  TXA
  PHA
  JSR $FF37
  PLA
  TAX
  LDY #$7F
.byte:
  LDA ({PTR}),y
  STA ({P}),y
  DEY
  BPL .byte
  LDA {P}
  EOR #$80
  STA {P}
  BMI .chunk
  INC {P}+1
  BNE .chunk
.rts:
  RTS
Sound:                          ; A: number, 0 = none; keeps X. MM4 has stopped its music, and its driver leaves the APU alone then
  STA {N}
  LDY {QUIET}
  BNE .rts
  ASL
  ASL
  ADC {N}                       ; (carry is clear)
  BEQ .rts
  TAY
  TXA
  PHA
  LDA Sounds-5,y                ; channel's first register, bit 7: a voice, never twice the same pitch
  AND #$0C
  TAX
  LDA Sounds-4,y
  STA $4000,x
  LDA Sounds-3,y
  STA $4001,x
  LDA Sounds-5,y
  ASL
  LDA Sounds-2,y
  BCC .pitch
  STA {N}
  LDA $92
  ASL
  AND #$3F
  EOR {N}
.pitch:
  STA $4002,x
  LDA Sounds-1,y
  STA $4003,x                   ; length and envelope do the rest
  PLA
  TAX
.rts:
  RTS
incsrc ../hack/gen/ai_thanks_sounds.asm
Chunks:                         ; bank, address; tools/ai_thanks.py
  fill 60,$00
  warnpc $9799

bank $00
org $8000
base {RAM}
Step:
  JSR $86B8
  LDA $0480                     ; letters of CAPCOM still to come
  BNE .rts
  LDY {PAGE}
  BEQ .same
  LDA #1                        ; the frame has only begun: the figures are far below
  STA $F2
  STA $8000
  STY $8001
  LDA #0
  STA {PAGE}
.same:
  LDX #0                        ; into the queue
  STX {DREW}
  LDA {MODE}
  BEQ .wait
  LSR
  BCS .write
  JSR Play
  JMP .send
.wait:
  DEC {T}
  BNE .rts
  INC {MODE}
  LDA #1
  STA {T}
.rts:
  RTS
.write:
  DEC {T}
  BNE .rts
  LDA #{AI_SLOW}
  STA {T}
  LDA {PEN}
  CMP #{AI_COLUMNS}
  BNE .column
  INC {MODE}
  LDA #1
  STA {T}
  RTS
.column:                        ; two tiles, one below the other
  LDY #$20
  CMP #{AI_LINE2}
  BCC .first
  INY
.first:
  STY {HI}
  STA {N}
  ASL
  ADC {N}
  TAY
  LDA Lines,y
  STA {LO}
  LDA #2
  STA {N}
.tile:
  LDA #0
  JSR Head
  INY
  LDA Lines,y
  STA $0780,x
  INX
  JSR Down
  DEC {N}
  BNE .tile
  INC {PEN}
.send:
  CPX #0
  BEQ .rts
  LDA #$FF
  STA $0780,x
  STA $19
  RTS

Head:                           ; a run of A + 1 tiles at HI/LO
  PHA
  LDA {HI}
  STA $0780,x
  LDA {LO}
  STA $0781,x
  PLA
  STA $0782,x
  INX
  INX
  INX
  RTS

Down:                           ; the next row
  LDA {LO}
  CLC
  ADC #32
  STA {LO}
  BCC .same
  INC {HI}
.same:
  RTS

Play:
  LDA {SPEED}                   ; the star turns all the time
  BEQ .script
  DEC {SPT}
  BNE .script
  STA {SPT}
  LDY {PHASE}
  INY
  TYA
  AND #3
  STA {PHASE}
  INC {DIRTY}
  CMP #0
  BNE .script
  LDA {VOICE}
  JSR Sound
.script:
  DEC {T}
  BNE .star
.next:
  JSR Get                       ; what
  CMP #$FD
  BCS .order
  JSR Picture
  JMP .then
.order:
  BNE .notloop
  INC {QUIET}
  LDA #Again
  STA Get+1
  LDA #Again>>8
  STA Get+2
  BNE .next
.notloop:
  CMP #$FE
  BEQ .mood
  JSR Get
  STA {PAGE}
  JMP .then
.mood:                          ; frames a picture, two colours, two attribute bytes, voice
  JSR Get
  STA {SPEED}
  STA {SPT}
  JSR Get
  STA $0602
  JSR Get
  STA $0603
  INC $18
  JSR Get
  STA {ATTR}
  JSR Get
  STA {ATTR}+1
  INC {DIRTY}
  JSR Get
  STA {VOICE}
  JSR Sound
.then:
  JSR Get                       ; frames until the next
  STA {T}
  TAY
  BEQ .next
.star:
  LDA {DIRTY}
  BEQ .rts
  LDA {DREW}                    ; one picture a frame: vertical blanking is short
  BNE .rts
  STA {DIRTY}
  LDA #$23
  STA {HI}
  LDA #$DD
  STA {LO}
  LDA #1
  JSR Head
  LDA {ATTR}
  STA $0780,x
  LDA {ATTR}+1
  STA $0781,x
  INX
  INX
  LDA {PHASE}
  ASL
  ASL
  ASL
  ASL
  CLC
  ADC #Star
  STA {P}
  LDA #Star>>8
  ADC #0
  STA {P}+1
  LDA #{AI_AT}+16
  STA {LO}
  LDY #4
  BNE Tiles
.rts:
  RTS

Get:                            ; the next byte of the script
  LDA Script
  INC Get+1
  BNE .rts
  INC Get+2
.rts:
  RTS

Picture:                        ; A: 0-(MARKS-1) four by four, then two by two
  INC {DREW}
  PHA
  TAY
  LDA SoundOf,y
  JSR Sound
  PLA
  CMP #{AI_MARKS}
  BCS .mark
  LDY #{AI_AT}
  CMP #{AI_PETS}
  BCC .left
  LDY #{AI_AT}+8
.left:
  STY {LO}
  LDY #0                        ; x 16
  STY {P}+1
  ASL
  ASL
  ASL
  ROL {P}+1
  ASL
  ROL {P}+1
  ADC #Figures                  ; (carry is clear)
  STA {P}
  LDA {P}+1
  ADC #Figures>>8
  STA {P}+1
  LDY #4
  BNE Tiles
.mark:
  LDY #{AI_AT}+5
  CMP #{AI_RIGHT}
  BCC .gap
  LDY #{AI_AT}+13
.gap:
  STY {LO}
  SEC
  SBC #{AI_MARKS}
  ASL
  ASL
  CLC
  ADC #Marks
  STA {P}
  LDA #Marks>>8
  ADC #0
  STA {P}+1
  LDY #2

Tiles:                          ; the picture at P, Y by Y tiles, at $2100 + LO
  STY {Q}
  STY {N}
  LDA #$21
  STA {HI}
  LDY #0
.row:
  LDA {Q}
  SEC
  SBC #1
  JSR Head
  LDA {Q}
  PHA
.tile:
  LDA ({P}),y
  STA $0780,x
  INX
  INY
  DEC {Q}
  BNE .tile
  PLA
  STA {Q}
  JSR Down
  DEC {N}
  BNE .row
  RTS

incsrc ../hack/gen/ai_thanks.asm
PlayEnd:
  warnpc $8781
base off

bank $01
org $8000
base {RAM}
Load:                           ; once, behind the fade
  JSR $C369                     ; screen off
  LDA $2002
  LDA #$23
  STA $2006
  LDA #$D8
  STA $2006
  LDX #0
.attribute:
  LDA Attributes,x
  STA $2007
  INX
  CPX #8
  BNE .attribute
  LDX #15
.colour:
  LDA Colours,x
  STA $0620,x
  DEX
  BPL .colour
.piece:                         ; bank, address, tiles, page, first tile
  JSR List
  BEQ .done
  STA $F6
  JSR List
  STA {P}
  JSR List
  STA {P}+1
  JSR List
  STA {N}
  JSR $FF37
  LDA #1
  STA $F2
  STA $8000
  JSR List
  STA $8001
  JSR List
  LDX #0
  STX {LO}
  LSR
  ROR {LO}
  LSR
  ROR {LO}
  LSR
  ROR {LO}
  LSR
  ROR {LO}
  STA $2006
  LDA {LO}
  STA $2006
.plane:                         ; two planes a tile: a bit for each row that differs from the one above, then those rows
  LDX #2
.half:
  JSR Data
  STA {Q}
  LDA #8
  STA {HI}
  LDA #0
.row:
  ASL {Q}
  BCC .same
  JSR Data
.same:
  STA $2007
  DEC {HI}
  BNE .row
  DEX
  BNE .half
  DEC {N}
  BNE .plane
  BEQ .piece
.done:
  LDX #12
  LDA #0
.clear:
  STA {V},x
  DEX
  BPL .clear
  LDA #{AI_WAIT}
  STA {T}
  LDA #1
  STA $F2
  STA $8000
  LDA #{AI_PAGE}
  STA $8001
  JMP $C373

List:
  LDA Pieces
  INC List+1
  BNE .rts
  INC List+2
.rts:
  CMP #0
  RTS
Data:                           ; (keeps X)
  LDY #0
  LDA ({P}),y
  INC {P}
  BNE .rts
  INC {P}+1
.rts:
  RTS
incsrc ../hack/gen/ai_thanks_load.asm
LoadEnd:
  warnpc $8781
base off
