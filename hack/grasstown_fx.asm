; Grasstown (stage 1) rain and moving water (user, 2026-12-18: "work on the Grasstown ...
; rain and water"; earlier: "lack of the wind/rain effect rendering correctly and moving water
; is not visible").
;
; Rain: as in MM4's Toad Man stage, the rain is in the background. tools/grasstown_reskin.py
; puts the backdrop patterns drawn only in palette 3 first (IDs 1-RAINY < $80) and writes
; four copies of patterns $00-$7F with diagonal streaks over their backdrop colours (bank
; $7A, 2 KB each). The stage load (Plains_InitialGfx, screen off) copies them into CHR-RAM
; 1 KB units 8-15 (32 KB CHR-RAM, tools/expand.py; Plains' sky set uses 8-11 on stage 2 only).
; Outdoors ($F9 < 8, where MM4's wind blows) Grass_Tick asks the NMI (plains_split.asm
; Split_Nmi) to map R0 to one copy, the next every 2 frames: the streaks fall 2 px and drift
; 2 px left per step (the wind pushes left). RAIN_LIVE lapses in three frames without
; Grass_Tick, and R0 is the stage's own set again; Screen_Off (menus, loads) restores it at
; once (plains_split.asm Split_ScreenOff).
; Water (redone 2026-12-22; user: "in certain areas ... it's just the same water stacked on top
; of itself"): 14 patterns $F2-$FF (R1, never swapped), a pair a frame through MM4's NMI queue
; ($0780). tools/grasstown_reskin.py says what each water cell shows. Pairs: 0-2 the canal
; (waves, under them, the shade), 3/4 the falls' left and right 8x16 strips, 5/6 the right and
; left flows. The canal's screens have no falls or flows and the others no canal, so each kind
; of screen runs its own pairs: the canal a step every 10 frames, the rest one every 5. The
; falls are one 16-row strip a side, read from row -3 * step on, so they move 3 px a step.

; RAIN_BANK $7FF3 / RAIN_LIVE $7FF4: defined in plains_split.asm (Split_Nmi reads them)
define WTICK     $6050           ; water: frame count (battery RAM, free since Quote)
define WSTEP     $6051           ; water: current step 0-15

bank $50
org $8900
Grass_Tick:
  LDA $0130
  BPL .rts                      ; not in play
  LDA $F9
  CMP #8
  BCS .water                    ; underground: no rain
  LDA $92
  LSR
  AND #3
  ASL
  ORA #8
  STA {RAIN_BANK}
  LDA #3                        ; lasts through two lag frames (busy screens); Screen_Off
  STA {RAIN_LIVE}               ; and menus put R0 back at once (Split_ScreenOff)
.water:
  LDA $19
  ORA $1A                       ; $0780 holds MM4's queue ($19) or a scroll column ($1A,
  BNE .rts                      ; $3E:D04B) this frame: leave it (else stale columns stay)
  LDX #0                        ; X = first pair, Y = frames a step
  LDY #10
  LDA $F9
  CMP #22                       ; (grasstown_reskin.py POOL_SCREENS)
  BCC .flows
  CMP #26
  BCC .step
.flows:
  LDX #3
  LDY #5
.step:
  STX $00
  STY $01
  LDA {WTICK}
  CLC
  ADC #1
  CMP $01
  BCC +
  LDA {WSTEP}
  CLC
  ADC #1
  AND #15
  STA {WSTEP}
  LDA #0
+
  STA {WTICK}
  LDX $00
  CMP Grass_Pairs,x             ; pairs of this kind of screen
  BCC .pair
.rts:
  RTS
.pair:                          ; 32 bytes a frame: 64 overran vblank while the screen
  CLC                           ; scrolled (Mesen, 2026-12-18)
  ADC $00
  TAX
  LDA Grass_PairLo,x
  STA $0781                     ; $0F20 + 32 * pair
  LDA #$0F
  STA $0780
  LDA #31
  STA $0782
  LDA #$FF
  STA $07A3
  CPX #3
  BCC .copy
  CPX #5
  BCC .fall
.copy:                          ; canal, flows: a picture for each of four steps
  LDA {WSTEP}
  AND #3
  CPX #3
  BCS +
  ADC #4                        ; (carry clear)
+
  TAY
  LDA Grass_StepLo,y
  CLC
  ADC Grass_PairOff,x
  STA $00
  LDA Grass_StepHi,y
  ADC #0
  STA $01
  LDY #31
-
  LDA ($00),y
  STA $0783,y
  DEY
  BPL -
  STY $19                       ; ($FF)
  RTS
.fall:                          ; plane 0 of 16 rows, 32 bytes on plane 1: rows 0-7, then 8-15
  LDA {WSTEP}
  ASL
  ADC {WSTEP}                   ; (carry clear)
  EOR #$FF
  CLC
  ADC #1
  AND #15                       ; -3 * step
  CPX #4
  BNE +
  ORA #64                       ; the right strip
+
  TAY
  LDX #0
-
  LDA Grass_FallChr,y
  STA $0783,x
  LDA Grass_FallChr+32,y
  STA $078B,x
  LDA Grass_FallChr+8,y
  STA $0793,x
  LDA Grass_FallChr+40,y
  STA $079B,x
  INY
  INX
  CPX #8
  BNE -
  DEC $19                       ; (0 -> $FF)
  RTS
Grass_Pairs:                    ; by first pair
  db 3,0,0,4
Grass_PairLo:
  db $20,$40,$60,$80,$A0,$C0,$E0
Grass_PairOff:                  ; within a step's picture
  db 0,32,64,0,0,0,32
Grass_StepLo:                   ; flows, then canal
  db Grass_FlowChr,Grass_FlowChr+64,Grass_FlowChr+128,Grass_FlowChr+192
  db Grass_PoolChr,Grass_PoolChr+96,Grass_PoolChr+192,Grass_PoolChr+288
Grass_StepHi:
  db Grass_FlowChr>>8,(Grass_FlowChr+64)>>8,(Grass_FlowChr+128)>>8,(Grass_FlowChr+192)>>8
  db Grass_PoolChr>>8,(Grass_PoolChr+96)>>8,(Grass_PoolChr+192)>>8,(Grass_PoolChr+288)>>8

; stage load, screen off (Plains_InitialGfx): the four rain copies into CHR units 8-15
Grass_LoadRain:
  LDA #1
  STA {SPLIT_LOCK}              ; the NMI leaves R0/R1 alone meanwhile
  LDA #0
  STA {RAIN_LIVE}
  STA {WSTEP}
  STA {WTICK}
  LDA $F6
  PHA
  LDA #$7A
  STA $F6
  JSR {Bank_Apply}
  LDA #0
  STA $00
  LDA #$A0
  STA $01
  LDA #8
  STA $02
.copy:
  LDY #0
  STY $8000
  LDA $02
  STA $8001                     ; R0 = rain copy
  LDA $F2
  STA $8000
  LDA $2002
  STY $2006
  STY $2006
  LDX #8
-
  LDA ($00),y
  STA $2007
  INY
  BNE -
  INC $01
  DEX
  BNE -
  INC $02
  INC $02
  LDA $02
  CMP #16
  BNE .copy
  LDY #0
  STY $8000
  STY $8001                     ; R0 = the stage's own patterns
  STY {SPLIT_CUR}
  LDA $F2
  STA $8000
  PLA
  STA $F6
  JSR {Bank_Apply}
  LDA #0
  STA {SPLIT_LOCK}
  RTS
Grass_FxEnd:
  warnpc $8A80                  ; (Balcony sky loader before Grass_WaterChr: $8C40, gen/grasstown_data.asm)

; Balcony. Reuse the rain bank selector, with eight 2 KiB R0 copies.
; Prepare them while rendering is disabled. Only sky tiles vary.
org $8A80
Balcony_Tick:
  LDA $0130
  BPL .done
  LDA $F9
  CMP #15
  BCC .done
  CMP #23
  BCS .done
  LDA $92
  LSR
  AND #7
  ASL
  CLC
  ADC #8
  STA {RAIN_BANK}
  LDA #3
  STA {RAIN_LIVE}
  ; Called from Core_Hooks during the OAM build. The arena overlay
  ; replaces these patterns as soon as its door opens.
  LDX $97
  BEQ .done
  CPX #$DD
  BCS .done
  LDA $F9
  CMP #22                       ; the last hill covers the whole sun
  BCS .done
  LDY #0
.draw:
  LDA $F9
  CMP #21
  BCC .show
  LDA $FC
  CMP Balcony_Sun+4,y           ; from this scroll position on the hill is in front of this tile
  BCS .next
.show:
  LDA Balcony_Sun,y
  STA $0200,x
  LDA Balcony_Sun+1,y
  STA $0201,x
  LDA Balcony_Sun+2,y
  STA $0202,x
  LDA Balcony_Sun+3,y
  STA $0203,x
  INX
  INX
  INX
  INX
.next:
  TYA
  CLC
  ADC #5
  TAY
  CPY #45
  BNE .draw
  STX $97
.done:
  RTS
Balcony_Sun:                    ; y, tile, attributes, x, scroll in page 21 (hill tops there: tools/doctor_fortress.py)
  db 43,$F6,3,59,222, 43,$F7,3,67,214, 43,$F8,3,75,206
  db 51,$F9,3,59,222, 51,$FA,3,67,214, 51,$FB,3,75,206
  db 59,$FC,3,59,190, 59,$FD,3,67,182, 59,$FE,3,75,174

Balcony_Load:
  LDA $1F
  BNE +
  LDA #15
  STA $2A
  STA $F9
  STA $0348
  LDA #16
  STA $45
  LDA #4
  STA $46
+
  LDA $F6
  PHA
  LDA #1
  STA {SPLIT_LOCK}
  LDA #0
  STA {RAIN_LIVE}
  STA $02
.phase:
  LDA #0
  STA $8000
  LDA $02
  ASL
  CLC
  ADC #8
  STA $8001
  LDA $F2
  STA $8000
  LDA #$75
  STA $F6
  JSR {Bank_Apply}
  LDA #$A0
  STA $01
  LDA #0
  STA $00
  BIT $2002
  STA $2006
  STA $2006
  LDX #8
  LDY #0
.page:
  LDA ($00),y
  STA $2007
  INY
  BNE .page
  INC $01
  DEX
  BNE .page
  LDX $02
  LDA Balcony_Bank,x
  STA $F6
  JSR {Bank_Apply}
  LDX $02
  LDA Balcony_Page,x
  STA $01
  LDY #0
  LDX #0
.band:
  LDA Balcony_Hi,x
  STA $2006
  LDA Balcony_Lo,x
  STA $2006
  LDA Balcony_Size,x
  STA $03
.byte:
  LDA ($00),y
  STA $2007
  INY
  BNE +
  INC $01
+
  DEC $03
  BNE .byte
  INX
  CPX #5
  BNE .band
  INC $02
  LDA $02
  CMP #8
  BEQ +
  JMP .phase
+
  LDA #0
  STA $8000
  STA $8001
  STA {SPLIT_CUR}
  LDA $F2
  STA $8000
  PLA
  STA $F6
  JSR {Bank_Apply}
  LDA #0
  STA {SPLIT_LOCK}
  RTS
Balcony_Bank:
  db $52,$52,$53,$53,$60,$60,$61,$61
Balcony_Page:
  db $B5,$B9,$A0,$A4,$B6,$BA,$AA,$AE
Balcony_Hi:
  db 0,0,1,3,4
Balcony_Lo:
  db $10,$50,$20,$80,$80
Balcony_Size:
  db 64,128,0,0,0
  warnpc $8C00

; Boss shutters ($3F:$E682 opens, $E751 closes) draw at one height a stage ($B570/$B57C).
; Sanctuary has two heights: its first shutter (camera pages 9-10) stands four rows below the
; second, so the opening was drawn on the wall above it. Called in place of their JSR Sound_Play,
; once the first row is queued in $0780. $E814-$E83F is MM4 filler, never read.
bank $3F
org $E6C6
  JSR Door_Row
org $E793
  JSR Door_Row
org $E814
Door_Row:
  JSR Sound_Play
  LDA $22
  CMP #15
  BNE .done
  LDA $F9
  CMP #12
  BCS .done
  INC $0780                     ; four rows down is +$100
  LDX $0782                     ; opening writes two tiles a row (1), closing one (0)
  INC $0784,x
  TXA
  ASL
  TAX                           ; (clears the carry)
  LDA $03
  ADC #$10                      ; and two attribute rows
  STA $03
  ORA #$C0
  STA $0789,x
.done:
  RTS
  warnpc $E841                  ; bass samples (dmc_bass.asm)
