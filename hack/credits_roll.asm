; The credits after the train ride: names roll up beside their characters while pictures slide in and out on the left
; (user, 2026-12-23: "exactly how cave story's credits roll"). Replaces MM4's robot master roll call and its list of names.
; Text, characters and pictures: tools/credits_roll.py, written into the finished ROM (it finds their tiles there).
; How it works, memory map: docs/CREDITS.md. Check: tools/verify_credits_roll.py.
;
; The picture and the text share the background, so the text cannot use the scroll registers: MMC3 register 1 maps one of
; eight copies of the font, each drawn a pixel higher; every eighth pixel the other nametable, built meanwhile, is shown.
; A picture slides with the horizontal scroll while the text is moved back three columns a frame; those frames start the
; writing early, at line 207 (an MMC3 interrupt).

define W_D     $7500            ; 48 writes: 16 arrays of 48 bytes, the last W_N of them used
define W_HI    $7800
define W_LO    $7830
define W_ENT   $7860
define W_SAVE  $7890            ; 3: the save RAM code's first jump
define W_READY $7893            ; 0 done, 1 for the next NMI, 2 for the interrupt
define W_OPS   $7894
define W_MASK  $7897
define W_SX    $7898            ; as shown: scroll, nametable, picture unit, font unit
define W_NT    $7899
define W_SHOW  $789A
define W_FONT  $789B
define W_NSX   $789C            ; for the next frame
define W_NNT   $789D
define W_NSHOW $789E
define W_NFONT $789F
define W_FRAC  $78A0
define W_P     $78A1            ; pixels within a row
define W_BUILT $78A2            ; the other nametable is ready
define W_ROW   $78A3            ; building: next row
define W_FLIP  $78A4            ; this frame changed the nametable
define W_HOLD  $78A5            ; 1 = do not build
define W_WAIT  $78A6            ; rows until the script goes on
define W_SCB   $78A7            ; script
define W_SCL   $78A8
define W_SCH   $78A9
define W_REQ   $78AA            ; 0, picture + 1, $80 picture out, $FF the end
define W_PIC   $78AB            ; picture shown + 1
define W_PSPR  $78AC            ; its character + 1
define W_PX    $78AD
define W_PY    $78AE
define W_END   $78AF
define W_T0    $78B0
define W_T1    $78B1
define W_T2    $78B2
define W_T3    $78B3
define W_T4    $78B4
define W_S     $78B5            ; the slide's scroll
define W_LEAD  $78B6            ; blanks in front of a moved text
define W_KIND  $78B7            ; 1 = the NMI writes, 2 = the interrupt before it
define W_BUD   $78B8            ; writes a frame
define W_ADL   $78B9            ; PPU address of the next tile
define W_ADH   $78BA
define W_RECL  $78BB            ; the picture's record
define W_RECH  $78BC
define W_RECB  $78BD
define W_BLANK $7CC0            ; 32 zeros
define W_BUF   $78C0            ; 32 bytes
define W_RAM   $7900            ; code
define W_TEXT  $0300            ; 16 lines of 32 glyphs
define W_SROW  $7C00            ; line: screen row (signed), column, length, character + 1
define W_SCOL  $7C10
define W_SLEN  $7C20
define W_SCAST $7C30
define W_SON   $7C40
define W_SWIDE $7C50            ; $40 = uses the left half too
define W_WANT  $7C60            ; 32
define W_HAVE  $7C80            ; 2 x 32: line + 1, $80 = the glyphs' upper part of the next row, $40 wide

define FONT_U  8                ; units 8-23: the font eight times
define PIC_U   24               ; 24-25: the picture
define NONE_U  28               ; 28-29: blank
define SPLIT   207

; written by tools/credits_roll.py: bank $1B, read at $8000
define META    $8C4B            ; bank $1B: MM4's roll call was here
define M_CASTL {META}           ; 32 characters
define M_CASTH {META}+32
define M_PICL  {META}+64        ; 8 pictures: their records
define M_PICH  {META}+72
define M_PICB  {META}+80
define M_SCRIPT {META}+88       ; bank, low, high
define M_TILES {META}+91        ; the characters' tiles: a list as in a picture's record; its bank
define M_PAL   {META}+94        ; 32 colours at the start
define M_GLYPH {META}+126       ; the glyphs from 1 on: tiles of $13:$9000, 0 at the end

bank $1B                        ; MM4's roll call, after its wait and fade
org $830B
  LDA $F6
  PHA
  LDA #$53
  STA $F6
  JSR $FF37
  JSR Roll
  PLA
  STA $F6
  JSR $FF37
  JMP $8483                     ; the stars
  warnpc $8483
org $84BD                       ; the stars start with PRESENTED BY (entry 33), the names before are the roll's
  db $99
org $84C1
  db $97
org $84C5
  db $22

bank $53
org $B290
Roll:
  JSR $C369                     ; screen off
  JSR $FF1C
  LDA $F5
  PHA
  LDA $F1
  PHA
  LDA $9B
  PHA
  LDA $9C
  PHA
  LDA $9D
  PHA
  LDA #4
  STA $97
  JSR $C421
  JSR $C438
  JSR Clear
  LDX #17
.far:
  LDA Far,x
  STA $0500,x
  DEX
  BPL .far
  LDA #0                        ; no interrupts, no hook
  STA $9B
  STA $A000                     ; two nametables side by side
  STA $F0                       ; the ride's split is over (MM4 did this in the code that Roll replaces)
  JSR $0500                     ; Setup
  LDX #1
  STX {W_KIND}
  LDX #6
  STX {W_BUD}
  LDX #{FONT_U}
  STX {W_FONT}
  STX {W_NFONT}
  LDA #$10
  STA {W_ADH}                   ; (W_ADL is 0)
  JSR FarTiles
  LDX #2
.hook:
  LDA $7300,x
  STA {W_SAVE},x
  LDA Hook,x
  STA $7300,x
  DEX
  BPL .hook
  LDA #$FF
  STA $F1
  LDA #Ram_Irq
  STA $9C
  LDA #$79
  STA $9D
  JSR Palette
  LDA #1
  STA $9B
.loop:
  JSR Frame
  LDX {W_REQ}
  BEQ .loop
  LDA #0
  STA {W_REQ}
  INX
  BEQ .end
  JSR FarPicture
  JMP .loop
.end:
  LDX #$1F
  LDA #$0F
.black:
  STA $0600,x
  STA $0620,x
  DEX
  BPL .black
  LDA #0
  STA $9B
  STA $2001
  STA $F2
  STA $8000                     ; background units 0-3 again
  STA $8001
  LDA #1
  STA $F2
  STA $8000
  LDA #2
  STA $8001
  LDX #2
.back:
  LDA {W_SAVE},x
  STA $7300,x
  DEX
  BPL .back
  PLA
  STA $9D
  PLA
  STA $9C
  PLA
  TAX                           ; $9B: with the screen on again
  PLA
  STA $F1
  TXA
  PHA
  JSR Clear
  LDA #4
  STA $97
  JSR $C421
  LDA #0
  STA $FC
  STA $FD
  STA $FA
  LDA #$FF
  STA $18
  JSR $C373                     ; screen on, black
  JSR $FF1C
  PLA
  STA $9B
  PLA
  STA $F5
  JMP $FF37

Hook:
  JMP {W_RAM}

Far:                            ; from save RAM: Setup is in another bank
  LDA #$46
  STA $F6
  JSR $FF37
  JSR Setup
  LDA #$53
  STA $F6
  JMP $FF37

Clear:                          ; $7500-$7CFF
  LDA #0
  STA $00
  LDA #$75
  STA $01
  LDY #0
  TYA
.byte:
  STA ($00),y
  INY
  BNE .byte
  INC $01
  LDX $01
  CPX #$7D
  BNE .byte
  RTS

; ---------------------------------------------------------------- one frame
Frame:
  LDA #0
  STA {W_FLIP}
  LDA {W_FRAC}
  CLC
  ADC #106                      ; 25 pixels a second
  STA {W_FRAC}
  BCC .same
  LDA {W_P}
  CMP #7
  BCC .pixel
  LDA {W_BUILT}
  BEQ .same                     ; not ready: wait
  LDA #$FF
  STA {W_P}
  JSR Step
.pixel:
  INC {W_P}
.same:
  LDA {W_BUILT}
  ORA {W_HOLD}
  BNE .sprites
  JSR Build
.sprites:
  LDA {W_P}
  ASL
  ADC #{FONT_U}
  STA {W_NFONT}
  JSR Sprites
  LDA {W_KIND}
  STA {W_READY}
.wait:
  JSR $FF1C
  LDA {W_READY}
  BNE .wait
  STA {W_OPS}
  RTS

; The nametable built meanwhile is shown; all lines are a row higher; the script goes on
Step:
  LDA {W_NNT}
  EOR #1
  STA {W_NNT}
  LDA #0
  STA {W_BUILT}
  STA {W_ROW}
  INC {W_FLIP}
  LDX #15
.line:
  LDA {W_SON},x
  BEQ .next
  DEC {W_SROW},x
  LDA {W_SROW},x
  CMP #$FA                      ; its character is out too
  BNE .next
  LDA #0
  STA {W_SON},x
.next:
  DEX
  BPL .line
  JSR Script
Want:                           ; -> W_WANT: what each row of the next picture shows
  LDX #31
  LDA #0
.clear:
  STA {W_WANT},x
  DEX
  BPL .clear
  LDX #15
.lines:
  LDA {W_SON},x
  BEQ .skip
  LDY {W_SROW},x
  DEY                           ; (the next picture is a row further)
  CPY #30
  BCS .upper
  TXA
  SEC
  ADC {W_SWIDE},x
  STA {W_WANT},y
.upper:
  DEY
  CPY #30
  BCS .skip
  TXA
  SEC
  ADC {W_SWIDE},x
  ORA #$80
  STA {W_WANT},y
.skip:
  DEX
  BPL .lines
  RTS

; Writes for the nametable that is not shown
Build:
.row:
  LDA {W_OPS}
  CMP {W_BUD}
  BCS .rts
  LDY {W_ROW}
  CPY #30
  BCS .done
  INC {W_ROW}
  LDA {W_NNT}
  EOR #1
  JSR HaveX
  LDA {W_HAVE},x
  CMP {W_WANT},y
  BEQ .row
  STA {W_T0}
  LDA {W_WANT},y
  STA {W_HAVE},x
  STA {W_T1}
  STY {W_T2}
  LDA {W_NNT}
  EOR #1
  STA {W_T3}
  LDA {W_T0}
  ORA {W_T1}
  AND #$40
  BEQ .right
  LDA #0
  JSR HalfRow
.right:
  LDA #16
  JSR HalfRow
  JMP .row
.done:
  LDA #1
  STA {W_BUILT}
.rts:
  RTS

HaveX:                          ; A = nametable, Y = row -> X in W_HAVE
  STY $00
  ASL
  ASL
  ASL
  ASL
  ASL
  ORA $00
  TAX
  RTS

; T1 = a row's code, T2 = row, T3 = nametable, A = first column: 16 glyphs or blanks
HalfRow:
  STA {W_T4}
  JSR LineText
  LDY {W_T4}
  LDX #0
.copy:
  LDA ($00),y
  ORA $06
  STA {W_BUF},x
  INY
  INX
  CPX #16
  BNE .copy
  LDA {W_T4}
  LDY #16
  JMP Put

; ---------------------------------------------------------------- the script
Script:
  LDA {W_WAIT}
  BEQ .read
  DEC {W_WAIT}
  BEQ .read
  RTS
.read:
  LDA {W_SCB}
  JSR Map
  LDA {W_SCL}
  STA $00
  LDA {W_SCH}
  STA $01
  LDY #0
  LDA ($00),y
  BMI .command
  LDX #15                       ; a line: length, column, character + 1, rows to wait, glyphs
.slot:
  LDA {W_SON},x
  BEQ .free
  DEX
  BPL .slot
.free:
  LDA #1
  STA {W_SON},x
  LDA #31
  STA {W_SROW},x
  LDA ($00),y
  STA {W_SLEN},x
  STA $02
  INY
  LDA ($00),y
  STA {W_SCOL},x
  CMP #16
  LDA #0
  BCS .right
  LDA #$40
.right:
  STA {W_SWIDE},x
  INY
  LDA ($00),y
  STA {W_SCAST},x
  INY
  LDA ($00),y
  STA {W_WAIT}
  LDA $00
  PHA
  LDA $01
  PHA
  LDA {W_SCOL},x
  STA $04
  TXA                           ; the line's text
  JSR TextAt
  LDA $00
  STA $06
  LDA $01
  STA $07
  PLA
  STA $01
  PLA
  STA $00
  LDY #31
  LDA #0
.blank:
  STA ($06),y
  DEY
  BPL .blank
  LDA $06
  ORA $04
  STA $06
  LDY #4
  JSR Skip
  LDY #0
.glyph:
  LDA ($00),y
  STA ($06),y
  INY
  DEC $02
  BNE .glyph
  JSR Skip
  JMP .next
.command:
  AND #$7F
  BEQ .end
  LSR
  BCS .picture                  ; $81
  LSR
  BCS .colours                  ; $82
  LSR
  BCC .jump                     ; $88
  LDA #$80                      ; $84: picture out
  BNE .ask
.picture:
  INY
  LDA ($00),y
.ask:
  STA {W_REQ}
  INY
  LDA ($00),y                   ; rows to wait
  STA {W_WAIT}
  INY
  JSR Skip
.next:
  LDA $00
  STA {W_SCL}
  LDA $01
  STA {W_SCH}
  LDA {W_WAIT}
  BNE .cast
  JMP .read
.cast:
  RTS
.jump:                          ; bank, address
  INY
  LDA ($00),y
  STA {W_SCB}
  INY
  LDA ($00),y
  TAX
  INY
  LDA ($00),y
  STA $01
  STX $00
  JMP .next
.colours:                       ; sprite palette (its first colour's place), three colours
  INY
  LDA ($00),y
  TAX
.colour:
  INY
  LDA ($00),y
  STA $0600,x
  INX
  CPY #4
  BNE .colour
  INY
  JSR Skip
  JSR Palette
  JMP .next
.end:
  LDA #$FF
  STA {W_REQ}
  STA {W_WAIT}
  BNE .cast

; ---------------------------------------------------------------- the characters
Sprites:
  LDA #$1B
  JSR Map
  LDX #0
  STX $05
  LDY {W_PSPR}
  BEQ .lines
  LDA {W_PX}
  SEC
  SBC {W_NSX}
  STA $02
  LDA #0                        ; the picture's slides out on the left
  SBC #0
  STA $03
  LDA {W_PY}
  STA $04
  LDA #0
  STA $0A
  JSR Cast
.lines:
  LDX #15
.line:
  LDA {W_SON},x
  BEQ .next
  LDY {W_SCAST},x
  BEQ .next
  STX $06
  LDA {W_SCOL},x
  ASL
  ASL
  ASL
  STA $02
  LDA #0
  STA $03
  STA $0A
  LDA {W_SROW},x
  CMP #$F0                      ; carry: a row above the screen
  BCC .in
  DEC $0A
.in:
  ASL
  ASL
  ASL
  SEC
  SBC {W_P}
  STA $04
  BCS .same
  DEC $0A
.same:
  JSR Cast
  LDX $06
.next:
  DEX
  BPL .line
  LDX $05
  LDA #$F8
.rest:
  STA $0200,x
  INX
  INX
  INX
  INX
  BNE .rest
.rts:
  RTS

Cast:                           ; character Y - 1 at $02/$03, $04/$0A (tables: count, then dy, dx, tile, attributes)
  LDA {M_CASTL}-1,y
  STA $00
  LDA {M_CASTH}-1,y
  STA $01
  LDY #0
  LDA ($00),y
  STA $07
  INY
  LDX $05
.part:
  LDA ($00),y
  INY
  STA $08
  CLC
  ADC $04
  STA $0200,x
  LDA #0                        ; (keeps the carry)
  BIT $08
  BPL .down
  LDA #$FF
.down:
  ADC $0A
  BNE .skip                     ; above or below the screen
  LDA $0200,x
  CMP #$F0
  BCS .skip
  LDA ($00),y                   ; dx, signed
  STA $08
  ASL
  LDA #0
  BCC .plus
  LDA #$FF
.plus:
  STA $09
  LDA $08
  CLC
  ADC $02
  STA $0203,x
  LDA $09
  ADC $03
  BNE .hide
  INY
  LDA ($00),y
  STA $0201,x
  INY
  LDA ($00),y
  STA $0202,x
  INY
  INX
  INX
  INX
  INX
  BNE .more
  LDX #$FC                      ; full
.more:
  DEC $07
  BNE .part
  STX $05
  RTS
.hide:
  LDA #$F8
  STA $0200,x
.skip:
  INY
  INY
  INY
  BNE .more

  warnpc $B801

bank $5D
org $B355
; ---------------------------------------------------------------- pictures
; X = picture + 2, or $81 for none
Picture:
  DEX
  TXA
  PHA
  LDA {W_PIC}
  BEQ .out
  JSR SlideOut
.out:
  PLA
  BPL .new
  RTS
.new:
  STA {W_PIC}
; its record: 16 colours, 32 bytes of attributes, map (bank, address), character + 1, x, y, tiles
  TAX
  LDA #$1B
  JSR Map
  LDA {M_PICL}-1,x
  STA {W_RECL}
  LDA {M_PICH}-1,x
  STA {W_RECH}
  LDA {M_PICB}-1,x
  STA {W_RECB}
  JSR Record
  LDY #15
.colour:
  LDA ($00),y
  STA $0600,y
  DEY
  BPL .colour
  JSR Palette
  JSR FarFrame
  LDY #0
  STY {W_ADL}
  STY {W_ADH}
  JSR Record
  LDY #54
  JSR Skip
  JSR Tiles
  LDA #1
  LDX #0
  JSR Attributes
  LDA #0
  JSR Map0                      ; into nametable 0
.wait:                          ; until that is shown
  JSR FarFrame
  LDA {W_FLIP}
  BEQ .wait
  LDA {W_NNT}
  BNE .wait
; the slide: the text goes to the other nametable's left half, 128 pixels on, and comes back with the picture
  JSR Early
  LDA #0
  STA {W_LEAD}
  LDA #128
  STA {W_S}
  JSR Lines
  JSR FarFrame
  LDA {W_NNT}
  LDX #16
  JSR Blanks
  JSR Record
  LDY #51
  LDA ($00),y
  STA {W_PSPR}
  INY
  LDA ($00),y
  STA {W_PX}
  INY
  LDA ($00),y
  STA {W_PY}
  LDA #{PIC_U}
  STA {W_NSHOW}
  LDA #128
.slide:
  STA {W_NSX}
  JSR FarFrame
  LDA {W_S}
  BEQ .there
  SEC
  SBC #24
  BCS .step
  LDA #0
.step:
  STA {W_S}
  JSR Lines
  LDA {W_S}
  JMP .slide
.there:
  JSR Late
  LDA #1
  LDX #4                        ; (its left half had text until now)
  JSR Attributes
  LDA #1
  JMP Map0

SlideOut:
  JSR FarFrame
  LDA {W_FLIP}
  BEQ SlideOut
  JSR Early
  LDA {W_NNT}
  EOR #1
  JSR NoAttributes
  LDA #0
  JSR LeftBlank
  JSR FarFrame
  LDA #0
  STA {W_S}
  LDA #3
.slide:
  STA {W_LEAD}
  ASL
  ASL
  ASL
  ADC {W_S}
  STA {W_S}
  JSR Lines
  LDA {W_S}
  STA {W_NSX}
  JSR FarFrame
  LDA {W_S}
  BMI .there
  CMP #120
  LDA #3
  BCC .slide
  LDA #1
  BNE .slide
.there:                         ; back to scroll 0, without the picture
  LDX #0
  STX {W_LEAD}
  STX {W_S}
  STX {W_PSPR}
  STX {W_NSX}
  STX {W_PIC}
  JSR Lines
  LDA #{NONE_U}
  STA {W_NSHOW}
  JSR FarFrame
  LDA {W_NNT}
  EOR #1
  LDX #0
  JSR Blanks
  JSR FarFrame
  JSR Late
.build:
  JSR FarFrame
  LDA {W_BUILT}
  BEQ .build
  LDA {W_NNT}
  STA {W_LEAD}
  LDA #1
  JSR LeftBlank
  LDA {W_LEAD}
NoAttributes:                   ; nametable A
  ASL
  ASL
  TAX
  LDA #0
Attributes:                     ; A = 0: none, 1: the picture's, nametable X / 4
  STA {W_T1}
.write:
  STX {W_T0}
  JSR Record
  LDA {W_T0}
  AND #3
  ASL
  ASL
  ASL
  ADC #16
  TAY                           ; 8 of the record's bytes: two rows of 4
  LDX #0
.byte:
  LDA {W_T1}
  BEQ .none
  LDA ($00),y
.none:
  INY
  STA {W_BUF},x
  LDA #0
  STA {W_BUF}+4,x
  INX
  CPX #4
  BNE .same
  LDX #8
.same:
  CPX #12
  BNE .byte
  LDA {W_T0}
  AND #4
  ORA #$23
  STA $05
  LDA {W_T0}
  ASL
  ASL
  ASL
  ASL
  ORA #$C0
  LDY #16
  JSR Queue
  JSR Full
  LDX {W_T0}
  INX
  TXA
  AND #3
  BNE .write
  RTS

Record:
  LDA {W_RECB}
  JSR Map
  LDA {W_RECL}
  STA $00
  LDA {W_RECH}
  STA $01
  RTS

Early:                          ; frames whose writing starts at line 207; no building
  LDA #{SPLIT}
  STA $F1
  LDA #2
  LDX #16
  BNE Late.set
Late:
  LDA #$FF
  STA $F1
  LDA #1
  LDX #6
.set:
  STA {W_KIND}
  STX {W_BUD}
  AND #2
  STA {W_HOLD}
  RTS

LeftBlank:                      ; the left half of nametable (shown ^ 1 ^ A)
  EOR {W_NNT}
  EOR #1
  STA {W_T3}
  LDX #0
.row:
  STX {W_T2}
  JSR BlankRow
  LDX {W_T2}
  INX
  CPX #30
  BNE .row
  RTS

Blanks:                         ; nametable A, columns X on: blank where the picture shown has text
  STA {W_T3}
  STX {W_T4}
  LDX #0
.row:
  STX {W_T2}
  JSR Shown
  BEQ .next
  LDA {W_T4}
  JSR BlankAt
.next:
  LDX {W_T2}
  INX
  CPX #30
  BNE .row
  RTS
BlankRow:
  LDA #0
BlankAt:
  PHA
  LDX #15
  LDA #$80
.byte:
  STA {W_BUF},x
  DEX
  BPL .byte
  PLA
  LDY #16
  JSR Put
  JMP Full
Shown:                          ; row X of the nametable shown -> A
  TXA
  TAY
  LDA {W_NNT}
  JSR HaveX2
  LDA {W_HAVE},x
  RTS

HaveX2:                         ; A = nametable, Y = row -> X in W_HAVE
  STY $00
  ASL
  ASL
  ASL
  ASL
  ASL
  ORA $00
  TAX
  RTS

Map0:                           ; the picture's tile numbers into the left half of nametable A
  STA {W_T3}
  LDX #0
.row:
  STX {W_T2}
  JSR Record
  LDY #48
  LDA ($00),y
  PHA
  INY
  LDA ($00),y
  TAX
  INY
  LDA ($00),y
  STA $01
  STX $00
  PLA
  JSR Map
  LDA {W_T2}                    ; 8 blocks a double row, then the blocks' tiles
  AND #$FE
  ASL
  ASL
  STA $02
  LDX #0
.byte:
  LDY $02
  LDA ($00),y
  INC $02
  STA $03
  LDA #0
  STA $04
  LDA $03
  ASL
  ROL $04
  ASL
  ROL $04
  CLC
  ADC #120
  BCC .low
  INC $04
  CLC
.low:
  ADC $00
  STA $06
  LDA $04
  ADC $01
  STA $07
  LDA {W_T2}
  AND #1
  ASL
  TAY
  LDA ($06),y
  STA {W_BUF},x
  INX
  INY
  LDA ($06),y
  STA {W_BUF},x
  INX
  CPX #16
  BNE .byte
  LDA #0
  LDY #16
  JSR Put
  JSR Full
  LDX {W_T2}
  INX
  CPX #30
  BNE .row
  RTS

; The text of the nametable shown, moved right by W_S pixels, with 3 blanks after it (W_LEAD of them before it)
Lines:
  LDX #0
.row:
  STX {W_T2}
  JSR Shown
  BNE .text
.next:
  LDX {W_T2}
  INX
  CPX #30
  BNE .row
  RTS
.text:
  STA {W_T1}
  JSR LineText
  LDA {W_T1}
  AND #$1F
  TAX
  LDA {W_SCOL}-1,x
  SEC
  SBC {W_LEAD}
  STA $02                       ; the next glyph's column
  LDA {W_SLEN}-1,x
  CLC
  ADC #3
  STA {W_T0}                    ; left to write
  LDA {W_NNT}
  LSR
  LDA {W_S}
  ROR                           ; (nametable * 32 + scroll / 8, times 4)
  LSR
  LSR
  CLC
  ADC $02
  AND #63
.part:
  STA {W_T4}                    ; column 0-63
  LSR
  LSR
  LSR
  LSR
  LSR
  STA {W_T3}
  LDA {W_T4}
  AND #31
  STA {W_T4}
  LDA #32
  SEC
  SBC {W_T4}                    ; to the nametable's end
  CMP {W_T0}
  BCC .count
  LDA {W_T0}
.count:
  STA $03
  LDA #16
  SEC
  SBC $03
  TAX
.glyph:
  LDA $02
  AND #31
  TAY
  INC $02
  LDA ($00),y
  ORA $06
  STA {W_BUF},x
  INX
  CPX #16
  BNE .glyph
  LDA {W_T0}
  SEC
  SBC $03
  STA {W_T0}
  LDY $03
  LDA {W_T4}
  JSR Put
  LDA {W_T0}
  BNE .more
  JMP .next
.more:
  LDA {W_T3}                    ; on in the other nametable
  EOR #1
  ASL
  ASL
  ASL
  ASL
  ASL
  JMP .part

; A list of tiles ($00): bank, address (at $8000), count, colours; $FF ends it. To PPU $05:$04 on
Tiles:
  LDY #4
.head:
  LDA ($00),y
  STA {W_T0},y
  DEY
  BPL .head
  LDA {W_T0}
  BPL .some
  RTS
.some:
  LDY #5
  JSR Skip
.tile:
  LDA $00
  PHA
  LDA $01
  PHA
  LDA {W_T0}
  JSR Map
  LDA {W_T1}
  STA $02
  LDA {W_T2}
  STA $03
  LDX #7
.line:
  TXA
  TAY
  LDA ($02),y
  STA $06
  TYA
  ORA #8
  TAY
  LDA ($02),y
  STA $07
  LDA #0
  STA {W_BUF},x
  STA {W_BUF}+8,x
  LDA {W_T4}                    ; the new colour of 3, 2, 1, 0 in two bits each
  STA $08
  LDY #3
.colour:
  LDA $06
  CPY #1
  BEQ .p0
  CPY #3
  BEQ .p0
  EOR #$FF
.p0:
  STA $09
  LDA $07
  CPY #2
  BCS .p1
  EOR #$FF
.p1:
  AND $09
  STA $09                       ; the pixels of colour Y
  ASL $08
  BCC .low
  ORA {W_BUF}+8,x
  STA {W_BUF}+8,x
.low:
  ASL $08
  BCC .none
  LDA $09
  ORA {W_BUF},x
  STA {W_BUF},x
.none:
  DEY
  BPL .colour
  DEX
  BPL .line
  LDA {W_T1}
  CLC
  ADC #16
  STA {W_T1}
  BCC .same
  INC {W_T2}
.same:
  JSR PutTile
  LDA {W_RECB}
  JSR Map
  PLA
  STA $01
  PLA
  STA $00
  DEC {W_T3}
  BEQ .list
  JMP .tile
.list:
  JMP Tiles

PutTile:                        ; W_BUF to PPU W_ADH:W_ADL, then on by 16: at once before the roll, else as a write
  LDA {W_ADH}
  STA $05
  LDA $9B
  BNE .queue
  LDA $05
  STA $2006
  LDA {W_ADL}
  STA $2006
  LDX #0
.byte:
  LDA {W_BUF},x
  STA $2007
  INX
  CPX #16
  BNE .byte
  BEQ .on
.queue:
  LDA {W_ADL}
  LDY #16
  JSR Queue
  JSR Full
.on:
  LDA {W_ADL}
  CLC
  ADC #16
  STA {W_ADL}
  BCC .rts
  INC {W_ADH}
.rts:
  RTS
Full:                           ; enough writes for a frame: send them
  LDA {W_OPS}                   ; (two are left for the text)
  CLC
  ADC #2
  CMP {W_BUD}
  BCC .rts
  LDA {W_T0}
  PHA
  LDA {W_T1}
  PHA
  LDA {W_T2}
  PHA
  LDA {W_T3}
  PHA
  LDA {W_T4}
  PHA
  JSR FarFrame
  PLA
  STA {W_T4}
  PLA
  STA {W_T3}
  PLA
  STA {W_T2}
  PLA
  STA {W_T1}
  PLA
  STA {W_T0}
.rts:
  RTS
  warnpc $B801

bank $46
org $BE9A
Setup:                          ; called from save RAM (Far), screen off
  LDA #$41
  STA $F5
  JSR $FF37
  LDX #0
.ram:
  LDA $9653,x
  STA {W_RAM},x
  LDA $9753,x
  STA $7A00,x
  INX
  BNE .ram
  LDA #$5A
  STA $F5
  JSR $FF37
.shared:
  LDA $96B0,x
  STA $7A20,x
  LDA $9700,x
  STA $7A70,x
  INX
  BNE .shared
  LDX #5                        ; sprite units 4-7
.unit:
  STX $F2
  STX $8000
  TXA
  CLC
  ADC #2
  STA $8001
  DEX
  CPX #1
  BNE .unit
  LDA #$1B
  STA $F5
  JSR $FF37
  LDX #39
.list:
  LDA {M_GLYPH},x
  STA {W_WANT},x
  DEX
  BPL .list
  LDX #31
.colour:
  LDA {M_PAL},x
  STA $0600,x
  DEX
  BPL .colour
  LDX #2
.script:
  LDA {M_SCRIPT},x
  STA {W_SCB},x
  DEX
  BPL .script
  LDA #$13
  STA $F5
  JSR $FF37
; the font: copy P: 64 tiles with the glyphs P pixels higher, 64 with what comes in from the row below
  LDA #0
  STA $04                       ; P
.copy:
  LDX #1
  STX $F2
  STX $8000
  LDA $04
  ASL
  ADC #{FONT_U}
  STA $8001
  LDA #$08
  STA $2006
  LDA #0
  STA $2006
  STA $05                       ; tile
.tile:
  LDX #15
  LDA #0
.clear:
  STA {W_BUF},x                 ; rows 0-7 the glyph, or 8-15 when from below
  DEX
  BPL .clear
  LDA $05
  AND #$3F
  TAY
  BEQ .send
  CPY #41
  BCS .send
  LDA {W_WANT}-1,y
  BEQ .send
  STA $00
  LDA #9
  STA $01                       ; $9000 + 16 * tile
  LDY #4
.shift:
  ASL $00
  ROL $01
  DEY
  BNE .shift
  LDX #0
  BIT $05
  BVC .read
  LDX #8
.read:
  TYA
  ORA #8
  TAY
  LDA ($00),y                   ; colour 1 only: plane 0 without plane 1
  EOR #$FF
  STA $02
  TYA
  AND #7
  TAY
  LDA ($00),y
  AND $02
  STA {W_BUF},x
  INX
  INY
  CPY #8
  BNE .read
.send:
  LDX $04
  LDY #8
.row:
  LDA {W_BUF},x
  STA $2007
  INX
  DEY
  BNE .row
  TYA
  LDY #8
.plane:
  STA $2007
  DEY
  BNE .plane
  INC $05
  BPL .tile
  INC $04
  LDA $04
  CMP #8
  BEQ .ready
  JMP .copy
.ready:
; empty picture tiles, the nametables, the variables
  LDX #0
  STX $F2
  STX $8000
  LDA #{NONE_U}
  STA $8001
  STA {W_NSHOW}
  STA {W_SHOW}
  LDY #8
  LDA #0
  JSR Fill
  LDX #$20
  LDY #8
  LDA #$80
  JSR Fill
  TYA
  LDX #$23
  JSR .attributes
  LDX #$27
  JSR .attributes
  LDX #39
.free:
  STA {W_WANT},x
  DEX
  BPL .free
  RTS
.attributes:
  STX $2006
  LDX #$C0
  STX $2006
  LDX #64
.zero:
  STA $2007
  DEX
  BNE .zero
  RTS
Fill:                           ; Y pages at X
  STX $2006
  LDX #0
  STX $2006
.byte:
  STA $2007
  INX
  BNE .byte
  DEY
  BNE .byte
  RTS

  warnpc $C001

bank $41
org $B653
; At $7900, called by the NMI instead of MM4's own work on the picture
Ram:
base $7900
  LDA {W_READY}
  CMP #1
  BNE .show
  LDA #0
  STA $2003
  LDA #2
  STA $4014
  JSR Ram_Ops
  STX {W_READY}
  LDX #3
.next:
  LDA {W_NSX},x
  STA {W_SX},x
  DEX
  BPL .next
.show:
  LDX #0
  STX $8000
  LDA {W_SHOW}
  STA $8001
  INX
  STX $8000
  LDA {W_FONT}
  STA $8001
  LDA $F2
  STA $8000
  LDA {W_SX}
  STA $2005
  LDA #0
  STA $2005
  LDA $FF
  AND #$FC
  ORA {W_NT}
  STA $2000
  LDA #$1E
  STA $2001
  RTS
Ram_Ops:                        ; the writes; -> X = 0
  LDX #0
  STX $8000
  LDA #{PIC_U}
  STA $8001
  LDA {W_OPS}
  BNE Ram_Op
  RTS
Ram_Op:
  LDA {W_HI},x
  STA $2006
  LDA {W_LO},x
  STA $2006
  LDA {W_ENT},x
  STA Ram_Jump+1
Ram_Jump:
  JMP Ram_Data
Ram_Data:
  LDA {W_D}+0,x
  STA $2007
  LDA {W_D}+48,x
  STA $2007
  LDA {W_D}+96,x
  STA $2007
  LDA {W_D}+144,x
  STA $2007
  LDA {W_D}+192,x
  STA $2007
  LDA {W_D}+240,x
  STA $2007
  LDA {W_D}+288,x
  STA $2007
  LDA {W_D}+336,x
  STA $2007
  LDA {W_D}+384,x
  STA $2007
  LDA {W_D}+432,x
  STA $2007
  LDA {W_D}+480,x
  STA $2007
  LDA {W_D}+528,x
  STA $2007
  LDA {W_D}+576,x
  STA $2007
  LDA {W_D}+624,x
  STA $2007
  LDA {W_D}+672,x
  STA $2007
  LDA {W_D}+720,x
  STA $2007
  INX
  CPX {W_OPS}
  BNE Ram_Ops_Next
  LDX #0
  RTS
Ram_Ops_Next:
  JMP Ram_Op
Ram_Irq:                        ; line 207, $C149 has saved the registers
  STA $E000
  LDA {W_READY}
  CMP #2
  BNE .exit
  LDA $FF
  AND #$7F
  STA $2000                     ; no NMI meanwhile
  LDA #0
  STA $2001
  JSR Ram_Ops
  STX {W_OPS}
  LDX $F2
  STX $8000
  LDA #1                        ; the NMI does the rest
  STA {W_READY}
  LDA $FF
  STA $2000                     ; in vblank already: the NMI comes now
.exit:
  JMP $C311
Ram_End:
base off
  warnpc $B801

bank $5A
org $B6B0
; At $7A20: what both halves of the code need
Shared:
base $7A20
; A = bank for $8000
Map:
  STA $F5
  JMP $FF37

; A = column in nametable T3, row T2, Y = length: W_BUF is written
Put:
  STA $04
  LDA {W_T2}
  LSR
  LSR
  LSR
  ORA #$20
  STA $05
  LDA {W_T3}
  ASL
  ASL
  ORA $05
  STA $05
  LDA {W_T2}
  ASL
  ASL
  ASL
  ASL
  ASL
  ORA $04
; PPU address $05:A, Y = length: the last Y bytes of W_BUF as the next write
Queue:
  LDX {W_OPS}
  INC {W_OPS}
  STA {W_LO},x
  LDA $05
  STA {W_HI},x
  STY $04
  LDA #16
  SEC
  SBC $04                       ; the first array used
  STA $04
  ASL
  ADC $04
  ASL
  ADC #Ram_Data
  STA {W_ENT},x
  LDA {W_BUF}+0
  STA {W_D}+0,x
  LDA {W_BUF}+1
  STA {W_D}+48,x
  LDA {W_BUF}+2
  STA {W_D}+96,x
  LDA {W_BUF}+3
  STA {W_D}+144,x
  LDA {W_BUF}+4
  STA {W_D}+192,x
  LDA {W_BUF}+5
  STA {W_D}+240,x
  LDA {W_BUF}+6
  STA {W_D}+288,x
  LDA {W_BUF}+7
  STA {W_D}+336,x
  LDA {W_BUF}+8
  STA {W_D}+384,x
  LDA {W_BUF}+9
  STA {W_D}+432,x
  LDA {W_BUF}+10
  STA {W_D}+480,x
  LDA {W_BUF}+11
  STA {W_D}+528,x
  LDA {W_BUF}+12
  STA {W_D}+576,x
  LDA {W_BUF}+13
  STA {W_D}+624,x
  LDA {W_BUF}+14
  STA {W_D}+672,x
  LDA {W_BUF}+15
  STA {W_D}+720,x
  RTS

Palette:                        ; all 32 colours ($00/$01 are kept)
  LDX #15
.first:
  LDA $0600,x
  STA {W_BUF},x
  DEX
  BPL .first
  LDA #$3F
  STA $05
  LDA #0
  LDY #16
  JSR Queue
  LDX #15
.second:
  LDA $0610,x
  STA {W_BUF},x
  DEX
  BPL .second
  LDA #$10
  LDY #16
  JMP Queue

LineText:                       ; T1 = code -> $00 its text, $06 the glyph set
  LDA #$80
  STA $06
  LDA {W_T1}
  BNE .some
  LDA #$C0
  STA $00
  LDA #$7C
  STA $01
  RTS
.some:
  BPL .lower
  LDY #$C0
  STY $06
.lower:
  AND #$1F
  SEC
  SBC #1
TextAt:                         ; A = line -> $00 its text
  PHA
  ASL
  ASL
  ASL
  ASL
  ASL
  STA $00
  PLA
  LSR
  LSR
  LSR
  CLC
  ADC #$03
  STA $01
  RTS

Skip:                           ; $00 += Y
  TYA
  CLC
  ADC $00
  STA $00
  BCC .rts
  INC $01
.rts:
  RTS

; picture code -> the other half, once a frame
FarFrame:
  LDA #$53
  STA $F6
  JSR $FF37
  JSR Frame
FarBack:
  LDA #$5D
  STA $F6
  JMP $FF37
FarTiles:
  LDA #$1B
  STA $F5
  JSR FarBack
  LDA {M_TILES}
  STA $00
  LDA {M_TILES}+1
  STA $01
  LDA {M_TILES}+2
  STA {W_RECB}
  JSR Map
  JSR Tiles
  JMP FarMain
FarPicture:                     ; X = picture
  TXA
  PHA
  JSR FarBack
  PLA
  TAX
  JSR Picture
FarMain:
  LDA #$53
  STA $F6
  JMP $FF37
base off
  warnpc $B801
