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
; Water: MM4's current cells ($3C:9314: $80 right, $A0 left, $C0 waterfall) are drawn with
; six patterns $FA-$FF (R1, never swapped); every 4 frames the next of four 2-pixel steps
; goes through MM4's NMI queue ($0780), two patterns a frame: fall, right flow, left flow.

; RAIN_BANK $7FF3 / RAIN_LIVE $7FF4: defined in plains_split.asm (Split_Nmi reads them)
define WTICK     $6050           ; water: frame count (battery RAM, free since Quote)
define WSTEP     $6051           ; water: current step 0-3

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
  INC {WTICK}
  LDA {WTICK}
  AND #3
  CMP #3
  BEQ .rts
  TAX                           ; pair 0-2 of this step (32 bytes a frame: 64 overran vblank
  BNE +                         ; while the screen scrolled, Mesen 2026-12-18)
  LDA {WSTEP}
  CLC
  ADC #1
  AND #3
  STA {WSTEP}
+
  LDY {WSTEP}
  LDA Grass_WaterLo,y
  CLC
  ADC Grass_PairOff,x
  STA $00
  LDA Grass_WaterHi,y
  ADC #0
  STA $01
  LDA Grass_PairOff,x
  CLC
  ADC #$A0
  STA $0781                     ; $0FA0, $0FC0, $0FE0
  LDA #$0F
  STA $0780
  LDA #31
  STA $0782
  LDY #31
-
  LDA ($00),y
  STA $0783,y
  DEY
  BPL -
  LDA #$FF
  STA $07A3
  STA $19
.rts:
  RTS
Grass_PairOff:
  db 0,32,64
Grass_WaterLo:
  db Grass_WaterChr, Grass_WaterChr+96, Grass_WaterChr+192, Grass_WaterChr+288
Grass_WaterHi:
  db Grass_WaterChr>>8, (Grass_WaterChr+96)>>8, (Grass_WaterChr+192)>>8, (Grass_WaterChr+288)>>8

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
  warnpc $8A00                  ; (Balcony sky loader before Grass_WaterChr: $8C40, gen/grasstown_data.asm)

; Balcony. Reuse the rain bank selector, with eight 2 KiB R0 copies.
; Prepare them while rendering is disabled. Only sky tiles vary.
org $8A00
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
  LSR
  AND #7
  ASL
  CLC
  ADC #8
  STA {RAIN_BANK}
  LDA #3
  STA {RAIN_LIVE}
.done:
  RTS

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
  db $52,$52,$54,$54,$60,$60,$61,$61
Balcony_Page:
  db $B5,$B9,$B4,$B8,$B6,$BA,$AA,$AE
Balcony_Hi:
  db 0,0,1,3,4
Balcony_Lo:
  db $10,$50,$20,$80,$80
Balcony_Size:
  db 64,128,0,0,0
  warnpc $8C00
