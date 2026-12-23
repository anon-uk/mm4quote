; Doctor 1. Replace the giant Met's controller, retaining its native
; fortress defeat. The two heads trade the damageable slot at each half turn.
bank $3A
org $8659
  db $56
org $8729
  db Twins_Init
org $87F9
  db Twins_Init>>8
org $84B9
  db 4
bank $49
org $9EA6
  db 4
bank $3F
org $E0A0                       ; sprite bank, also the Red Ogre's
  db $53

bank $56
org Misery_CombatTilesEnd
; Twin Dragons (CSE2 BossTwinD.cpp) at 50 Hz via OgreClock.
; Main slot X ($17):
;   $0468,x = head state (0=closed, 1=open/vuln, 2=fire, 3=stun, 4=low-HP)
;   $0480,x = head timer
;   $0498,x = partner slot ($16)
;   $04B0,x = head stun counter
;   $04C8,x = orbit angle_hi (deg = count1 >> 2)
;   $04E0,x = orbit angle_lo (count1 & 3)
;   $04F8,x = orbit state (0=CW 100, 1=CCW 110, 2=low-HP pause 400, 3=low-HP CW 401)
;   $0510,x = OgreClock divider (0..5)
; Partner slot Y ($16):
;   $0450,y = $40 HP buffer (damage forwarded to slot $17)
;   $0468,y/$0480,y/$04B0,y = partner head state / timer / stun counter
;   $04C8,y/$04E0,y = 16-bit orbit act_wait (lo/hi)
;   $04F8,y/$0510,y = 16-bit orbit count2 duration (lo/hi)
Twins_Init:
  LDA $22
  CMP #13
  BNE +
  JMP RedOgre_Init
+
  LDA #$90
  STA $0528,x
  JSR $FD9C
  CMP #9
  BNE .wait
  LDA #$8F
  STA $0132
  LDA #0
  STA $BF
  STA $0408,x
  STA $0468,x
  STA $04B0,x
  STA $04C8,x
  STA $04E0,x
  STA $04F8,x
  STA $0510,x
  LDA #110
  STA $0480,x
  LDA #Twins_Fill
  STA $0588,x
  LDA #Twins_Fill>>8
  STA $05A0,x
  LDA #$70
  JSR {Obj_SetAnim}
  LDA #$70
  STA $0C
  LDA #0
  STA $0D
  LDA #$A6
  JSR Misery_New
  BCS .wait
  TYA
  STA $0498,x
  LDA #$40
  STA $0450,y
  LDA #0
  STA $0468,y
  STA $04B0,y
  STA $04C8,y
  STA $04E0,y
  LDA #170
  STA $0480,y
  LDA #$F4                      ; initial orbit duration 500 ($01F4)
  STA $04F8,y
  LDA #$01
  STA $0510,y
  LDA #Twins_Partner
  STA $0588,y
  LDA #Twins_Partner>>8
  STA $05A0,y
  JMP Twins_Place
.wait:
  RTS

Twins_Partner:
  LDA $0317
  CMP #$A6
  BEQ +
  JMP {Obj_Kill}
+
; Drawn like a boss with tile pages (hack/boss_pages.asm), but without pages: PG_STAGE is not this stage. Two dragons,
; Mega Man and the energy bars are more than 64 sprites. Every two frames the other dragon is PG_SLOT, the one that is
; certainly drawn; the second is drawn whole or, when it does not fit, not at all.
  STA $72F9                     ; PG_TYPE
  LDA $95
  LSR
  LSR                           ; carry: every two frames
  TXA                           ; (this is slot $16, the main dragon $17)
  ADC #0
  JMP Twins_Turn

Twins_Fill:
  LDA $95
  AND #3
  BNE .done
  LDA #$29
  JSR Sound_Play
  INC $BF
  LDA $BF
  CMP #{QBOSS_MAX}
  BNE .done
  LDA #0
  STA $30
  LDA #$81
  STA $0408,x
  LDY $0498,x
  STA $0408,y
  LDA #Twins_Tick
  STA $0588,x
  LDA #Twins_Tick>>8
  STA $05A0,x
.done:
  RTS

Twins_Tick:
  JSR OgreClock
  BNE +
  RTS
+
  JSR Twins_Orbit
  JSR Twins_Place
  JSR Twins_HeadAI
  LDY $0498,x
  TYA
  TAX
  JSR Twins_HeadAI
  LDX #$17
  RTS

Twins_Place:
  LDY $04C8,x
  JSR Twins_Head
  LDY $0498,x
  LDA $04C8,x
  EOR #$80
  PHA
  TXA
  PHA
  TYA
  TAX
  PLA
  STA $0E
  PLA
  TAY
  JSR Twins_Head
  LDX $0E
  RTS

Twins_AddAng:
  CLC
  ADC $04E0,x
  TAY
  AND #3
  STA $04E0,x
  TYA
  LSR
  LSR
  CLC
  ADC $04C8,x
  STA $04C8,x
  RTS

Twins_SubAng:
  STA $0F
  LDA $04E0,x
  SEC
  SBC $0F
  BCS .ok
  ADC #4
  STA $04E0,x
  DEC $04C8,x
  RTS
.ok:
  STA $04E0,x
  RTS
; Forward any damage taken by partner slot X ($16) to main boss slot $17.
Twins_PartnerDmg:
  LDA #$40
  SEC
  SBC $0450,x
  BEQ .ret
  STA $0F
  LDA #$40
  STA $0450,x
  LDA $05CF                     ; respect main boss i-frames ($05B8+$17)
  AND #$7F
  BNE .ret
  LDA $05B8,x
  ORA #$10                      ; 16-frame shock for stun detection
  STA $05B8,x
  LDA $05CF
  AND #$80
  ORA #$30
  STA $05CF
  LDA $0467
  SEC
  SBC $0F
  BEQ .die
  BCC .die
  STA $0467
  STA $BF
.ret:
  RTS
.die:
  LDA #0
  STA $0467
  STA $BF
  STA $05CF
  TXA
  PHA
  LDX $0146
  JSR $DC00                     ; Obj_Delete on main boss slot
  LDA $0528,x
  AND #$FD
  STA $0528,x
  LDA #$29                      ; native fortress boss defeat
  STA $0300,x
  LDA #0
  STA $0408,x
  STA $0468,x
  STA $0480,x
  STA $0498,x
  STA $04B0,x
  STA $04C8,x
  STA $04E0,x
  STA $04F8,x
  STA $0510,x
  PLA
  TAX
  JMP {Obj_Kill}

Twins_Fire:
  LDA #$24
  JSR Sound_Play
  LDA #$74
  STA $0C
  LDA #$8F
  STA $0D
  LDA #$A6
  JSR Misery_New
  BCS .fret
  LDA #Orb_Tick
  STA $0588,y
  LDA #Orb_Tick>>8
  STA $05A0,y
  LDA $0420,x
  CMP #1
  BEQ +
  LDA $0330,x
  SEC
  SBC #14
  STA $0330,y
  LDA $0348,x
  SBC #0
  JMP .page
+
  LDA $0330,x
  CLC
  ADC #14
  STA $0330,y
  LDA $0348,x
  ADC #0
.page:
  STA $0348,y
  LDA #0
  STA $0D
  LDA #3
  STA $0E
  JMP Misery_Aim
.fret:
  RTS
  warnpc $A961                  ; RedOgre_Init starts at $A960

; The orbit tables occupy $AC00-$ADFF. Do not fall through into the
; next boss after updating a head.
org $AE00
Twins_Head:
  LDA $AC00,y
  STA $0330,x
  LDA $AD00,y
  STA $0378,x
  JSR $F4DC
  JMP $F4F6

; Master orbit controller (CSE2 ActBossChar_Twin cases 100, 110, 400, 401).
Twins_Orbit:
  LDY $0498,x
  LDA $04C8,y                   ; 16-bit act_wait++
  CLC
  ADC #1
  STA $04C8,y
  BNE +
  LDA $04E0,y
  CLC
  ADC #1
  STA $04E0,y
+
  LDA $04F8,x
  CMP #2
  BNE .move
  ; State 2 (low-HP pause, case 400): wait 100 ticks, then case 401
  LDA $04C8,y
  CMP #101
  BCC .oret
  LDA #3
  STA $04F8,x
  LDA #0
  STA $04C8,y
  STA $04E0,y
  LDA #$F4                      ; fixed duration 500 ($01F4)
  STA $04F8,y
  LDA #$01
  STA $0510,y
.oret:
  RTS

.move:
  ; Unified speed ramp:
  ;   CW (states 0, 3): <100:+1, <120:+2, <dur:+4, <dur+40:+2, <dur+60:+1
  ;   CCW (state 1):    <20:-1,  <60:-2,  <dur:-4, <dur+40:-2, <dur+60:-1
  JSR Twins_CmpDur
  BCS .decel
  LDA $04E0,y
  BNE .spd4
  LDA $04F8,x
  CMP #1
  BEQ .ccw_ramp
  LDA $04C8,y
  CMP #100
  BCC .spd1
  CMP #120
  BCC .spd2
  BCS .spd4
.ccw_ramp:
  LDA $04C8,y
  CMP #20
  BCC .spd1
  CMP #60
  BCC .spd2
.spd4:
  LDA #4
  BNE .apply
.decel:
  CMP #40
  BCC .spd2
  CMP #60
  BCC .spd1
  ; Phase complete
  LDA $04F8,x
  BEQ .to110
  CMP #3
  BEQ .end401
  ; End of 110 (CCW): check low-HP (< 19/31 = < 300/500)
  LDA $0450,x
  CMP #19
  BCS .to100
  LDA #2
  STA $04F8,x
  LDA #0
  STA $04C8,y
  STA $04E0,y
  LDA #4
  JMP Twins_SetBothHeads
.to110:
  LDA #1
  STA $04F8,x
  JMP Twins_NewDur
.end401:
  LDA #0
  STA $04F8,x
  JSR Twins_NewDur
  LDA #0
  JMP Twins_SetBothHeads
.to100:
  LDA #0
  STA $04F8,x
  JMP Twins_NewDur
.spd2:
  LDA #2
  BNE .apply
.spd1:
  LDA #1
.apply:
  LDY $04F8,x
  CPY #1
  BEQ .go_sub
  JMP Twins_AddAng
.go_sub:
  JMP Twins_SubAng

Twins_CmpDur:
  LDA $04C8,y
  SEC
  SBC $04F8,y
  STA $0F
  LDA $04E0,y
  SBC $0510,y
  BCC .lt
  BEQ .eq
  LDA #$FF
  RTS
.eq:
  LDA $0F
.lt:
  RTS

Twins_NewDur:
  LDA #0
  STA $04C8,y
  STA $04E0,y
  LDA $95
  EOR $04C8,x
  CLC
  ADC #144                      ; 400 + (0..255) = 400..655
  STA $04F8,y
  LDA #1
  ADC #0
  STA $0510,y
  RTS

; Set both heads to state A (0 = close & resume independent, 4 = low-HP barrage).
Twins_SetBothHeads:
  PHA
  JSR Twins_InitHead
  LDY $0498,x
  TXA
  PHA
  TYA
  TAX
  PLA
  STA $0E
  PLA
  JSR Twins_InitHead
  LDX $0E
  RTS

Twins_InitHead:
  STA $0468,x
  LDA #$81
  STA $0408,x
  LDA #0
  STA $04B0,x
  LDA $0468,x
  BNE .lowhp
  LDA $95
  EOR $0330,x
  AND #$7F
  CLC
  ADC #100
  STA $0480,x
  LDA #$70
  JMP {Obj_SetAnim}
.lowhp:
  LDA #0
  STA $0480,x
  LDA #$70
  JMP {Obj_SetAnim}

; Independent per-head AI (CSE2 ActBossCharT_DragonHead) for slot X.
Twins_HeadAI:
  LDY $0468,x
  BNE .active
  DEC $0480,x
  BNE .hret
  LDA #1
  STA $0468,x
  LDA #0
  STA $0480,x
  STA $04B0,x
.hret:
  RTS
.active:
  INC $0480,x
  LDA $0480,x
  CPY #2
  BEQ .s2
  CPY #3
  BEQ .s3
  ; States 1 (open/vuln) and 4 (low-HP barrage) share mouth-open ticks 3 and 6.
  CMP #3
  BNE +
  LDA #$73
  JMP {Obj_SetAnim}
+
  CMP #6
  BNE +
  LDA #$C1
  STA $0408,x
  LDA #0
  STA $04B0,x
  LDA #$71
  JMP {Obj_SetAnim}
+
  BCC .hret
  CPY #4
  BEQ .s4
  ; State 1: check stun (11 shock ticks) or fire at tick 151.
  LDA $05B8,x
  AND #$7F
  BEQ .chk150
  INC $04B0,x
  LDA $04B0,x
  CMP #11
  BCC .chk150
  LDA #$2B
  JSR Sound_Play
  LDA #3
  STA $0468,x
  LDA #0
  STA $0480,x
  LDA #$72
  JMP {Obj_SetAnim}
.chk150:
  LDA $0480,x
  CMP #151
  BCC .hret
  LDA #2
  STA $0468,x
  LDA #0
  STA $0480,x
  RTS
.s2:
  CMP #51
  BCS .close
  AND #$0F
  CMP #1
  BNE .hret
  JMP Twins_Fire
.s3:
  CMP #101
  BCC .hret
.close:
  LDA #0
  JMP Twins_InitHead
.s4:
  CMP #21
  BCC .hret2
  CMP #53
  BCC +
  LDA #21
  STA $0480,x
+
  AND #$1F
  CMP #1
  BNE .hret2
  JMP Twins_Fire
.hret2:
  RTS
Twins_Turn:
  STA $72F8                     ; PG_SLOT
  JMP Twins_PartnerDmg
  warnpc $B001                  ; Straight Ahead page 0
