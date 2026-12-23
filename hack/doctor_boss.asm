; Replace the machine, its leg and second form. Keep native $BC -> $C0.
; RAM ($60E7-$60F4 are the Wire's use count, its saved copy and the bass channel; both bosses once wrote over them):
define DR_QUAKE $60F5           ; screen shake, shared with Ballos
define DR_TX    $60F6           ; the Red Crystal's target: the Doctor, or where he will reappear
define DR_TY    $60F7
define BALLOS_PHASE $60F8
bank $3A
org $866E                       ; AI banks ($BB/$BC, $C0)
  db $4F,$4F
org $8673
  db $4F
org $873E
  db DoctorShot,DoctorStart
org $880E
  db DoctorShot>>8,DoctorStart>>8
org $8743
  db DoctorStart
org $8813
  db DoctorStart>>8
org $84CE                       ; Contact damage
  db 3,3
org $84D3
  db 5
org $85A3                       ; Final form -> fortress clear
  db $29
bank $49
org $9EBB
  db 3,3
org $9EC0
  db 5
bank $3F
org $E0B5                       ; Sprite banks
  db $57,$57
org $E0BA
  db $57

bank $4F
org $AA20
DoctorStart:
  JSR $FD9C
  CMP #9
  BEQ +
  RTS
+
  LDA #$90
  STA $0528,x
  LDA #$8F
  STA $0132
  LDA #0
  STA $BF
  STA $FA
  STA {DR_QUAKE}
  STA $0408,x
  STA $0468,x
  STA $0480,x
  STA $0498,x
  LDA #{QBOSS_MAX}
  STA $0450,x
  STA $0510,x
  LDA #DoctorFill
  STA $0588,x
  LDA #DoctorFill>>8
  STA $05A0,x
  LDA $0300,x
  CMP #$C0
  BEQ .transform
  LDA #176
  STA $0378,x
  STA {DR_TY}
  LDA $0330,x
  STA {DR_TX}
  LDA #{PAGES_DOCTOR1}
  JSR $7106                     ; Page_Load
  JSR DoctorSpawnCrystal
  LDA #$50
  JMP {Obj_SetAnim}
.transform:
  LDA $0300,x
  STA $72F9                     ; PG_TYPE (boss_pages.asm): the first form's pages go on, until DoctorFill loads the second's
  LDY #22
.clear:
  LDA $0300,y
  CMP #$BB
  BNE +
  LDA $0468,y                   ; preserve Red Crystal ($0468 == 3)
  CMP #3
  BEQ +
  LDA #0
  STA $0300,y
  STA $05A0,y                   ; or the slot's next object (his explosion) runs this one's code
+
  DEY
  CPY #7
  BNE .clear
  LDA #$6E
  JMP {Obj_SetAnim}

DoctorFill:
  LDA $0300,x
  CMP #$C0
  BNE .fill
  LDA $BF
  CMP #14
  BNE .fill
  LDA $95
  AND #3
  BNE .done
  LDA #{PAGES_DOCTOR2}
  JSR $7106                     ; Page_Load
  JSR DoctorCrystalP2
  LDA #$2B                      ; transformation roar/thud SFX
  JSR Sound_Play
  LDA #168
  STA $0378,x
  JSR MuscleRest
  LDA #0
  STA $0408,x
  INC $BF
  RTS
.fill:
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
  LDA $0300,x
  CMP #$C0
  LDA #$C1
  BCC +
  LDA #$DB
+
  STA $0408,x
  LDA #DoctorTick
  STA $0588,x
  LDA #DoctorTick>>8
  STA $05A0,x
.done:
  RTS
; $468 state, $480 clock, $498 attack index. Timings rescaled 50 -> 60 Hz.
DoctorTick:
  JSR DoctorQuake
  INC $0480,x
  LDA $0468,x
  CMP #100
  BNE +
  JMP DoctorWarp
+
  LDA $0330,x                   ; gSuperXpos / gSuperYpos for Red Crystal
  STA {DR_TX}
  LDA $0378,x
  STA {DR_TY}
  LDA $0300,x
  CMP #$C0
  BNE +
  JMP MuscleTick
+
  LDA $0468,x
  CMP #10
  BNE +
  JMP DoctorFall
+
  CMP #30
  BEQ .burst
  ; Taking several hits shortens the vulnerable wait before casting (or warping).
  LDA $0480,x
  CMP #60
  BCS .windup
  LDA $0510,x
  SEC
  SBC $0450,x
  CMP #3
  BCC .wait
  LDA #60
  STA $0480,x
.windup:
  CMP #60
  BNE +
  JSR DoctorFace
  LDA #$53
  JMP {Obj_SetAnim}
+
  CMP #96
  BNE +
  LDA #$54
  JSR {Obj_SetAnim}
  LDA #0
  JSR DoctorWave
  LDA #128
  JSR DoctorWave
  LDA #$24
  JMP Sound_Play
+
  CMP #144
  BNE +
  LDA #$50
  JMP {Obj_SetAnim}
+
  CMP #156                      ; ActNpc263: >130 ticks & -50 HP -> early vanish
  BCC .wait
  LDA $0510,x
  SEC
  SBC $0450,x
  CMP #6
  BCS .vanish
  LDA $0480,x
  CMP #192
  BCC .wait
.vanish:
  JMP DoctorVanish
.wait:
  RTS
.burst:
  LDA $0480,x
  CMP #60
  BCS .release
  AND #2
  LSR
  CLC
  ADC $04F8,x
  STA $0330,x
  RTS
.release:
  BNE .end
  LDA $04F8,x
  STA $0330,x
  LDA #$56
  JSR {Obj_SetAnim}
  ; One of the sixteen enemy slots belongs to the boss.
  LDA #0
  STA $04B0,x
.loop:
  LDA #$59
  JSR DoctorSpawn
  BCS .sound
  LDA #1
  STA $0468,y
  LDA $04B0,x
  STA $0498,y
  INC $04B0,x
  LDA $04B0,x
  CMP #15
  BCC .loop
.sound:
  LDA #$2B
  JMP Sound_Play
.end:
  CMP #120
  BCS DoctorVanish
  RTS

; ActNpc263 case 10: accelerating fall after teleport (ym += 0x80 at 50 Hz -> +$2C/f at 60 Hz, max 3 px/f).
DoctorFall:
  LDA $04C8,x
  CLC
  ADC #$2C
  STA $04C8,x
  BCC +
  INC $04B0,x
+
  LDA $04B0,x
  CMP #3
  BCC +
  LDA #3
  STA $04B0,x
  LDA #0
  STA $04C8,x
+
  LDA $04E0,x
  CLC
  ADC $04C8,x
  STA $04E0,x
  LDA $0378,x
  ADC $04B0,x
  CMP #176
  BCS .land
  STA $0378,x
  RTS
.land:
  LDA #176
  STA $0378,x
  LDA #$2E                      ; landing thud SFX
  JSR Sound_Play
  JSR DoctorFace
  LDA #$C1
  STA $0408,x
  LDA #0
  STA $0480,x
  STA $0468,x
  LDA $0450,x
  STA $0510,x
  LDA #$50
  JMP {Obj_SetAnim}

DoctorFace:
  JSR $F4DC
  JMP $F4F6

DoctorVanish:
  LDA #100
  STA $0468,x
  LDA #0
  STA $0480,x
  STA $0408,x
  LDA #$1D
  JMP Sound_Play

DoctorWarp:
  LDA $0480,x
  CMP #5
  BNE .next
  LDY $0300,x
  CPY #$C0
  LDA #$67
  BCC .pose
  LDA #$69
.pose:
  JMP {Obj_SetAnim}
.next:
  CMP #10
  BNE .hide
  LDA $0300,x
  CMP #$C0
  BNE .blank
  LDA #$6A
  BNE .pose
.hide:
  CMP #17
  BNE .wait
  LDA $0300,x
  CMP #$C0
  BNE .wait                     ; Form 1 already picked target & vanished at tick 10
.blank:
  JSR DoctorPickTarget          ; set ({DR_TX}, {DR_TY}) now so Red Crystal telegraphs teleport
  LDA #$6F
  BNE .pose
.wait:
  CMP #58
  BCS .show
  RTS
.show:
  BNE .appear
  LDA #$90
  STA $0528,x
  LDA {DR_TX}
  STA $0330,x
  LDA {DR_TY}
  STA $0378,x
  JSR DoctorFace
  LDA $0300,x
  CMP #$C0
  BEQ .over
  LDA #$67                      ; reverse vertical-strip appear
  JMP {Obj_SetAnim}
.over:
  LDA #$6A                      ; reverse vertical-strip appear (thin)
  JMP {Obj_SetAnim}
.appear:
  LDA $0300,x
  CMP #$C0
  BNE .normal
  ; Act 103: expand strip ($6A -> $69 -> $5E), then reappear with upward impulse.
  LDA $0480,x
  CMP #63
  BNE +
  LDA #$69
  JMP {Obj_SetAnim}
+
  CMP #68
  BNE +
  LDA #$5E
  JMP {Obj_SetAnim}
+
  CMP #75
  BCC .done
  LDA #$DB
  STA $0408,x
  LDA #16
  STA $0468,x
  LDA #$FF
  STA $04B0,x
  STA $04F8,x
  LDA #43
  STA $04C8,x
  LDA #0
  STA $04E0,x
  RTS
.normal:
  LDA $0480,x
  CMP #63
  BNE +
  LDA #$52                      ; full hover/fall pose
  JMP {Obj_SetAnim}
+
  CMP #68
  BCC .done
  LDA #$C1
  STA $0408,x
  LDA $0498,x
  CMP #3                        ; ActNpc263: count1 < 3 -> fall; else mid-air burst!
  BCC .start_fall
  LDA #0
  STA $0498,x
  STA $0480,x
  LDA $0330,x
  STA $04F8,x
  LDA #30
  STA $0468,x
  LDA #$55
  JMP {Obj_SetAnim}
.start_fall:
  INC $0498,x
  LDA #10
  STA $0468,x
  LDA #0
  STA $04B0,x
  STA $04C8,x
  STA $04E0,x
.done:
  RTS

; ActNpc267. Alternate regular leaps, high slams, teleports, rushes and bats.
MuscleMoves:
  db 15,40,100,30,15,15,30,100,20,40,15
MuscleTick:
  LDA $0468,x
  BEQ .rest
  CMP #18
  BNE +
  JSR MuscleSlide
  LDA $0480,x
  CMP #13
  BCC .mret
  JMP MuscleRest
+
  CMP #20
  BNE +
  JMP MuscleBats
+
  CMP #32
  BNE +
  JMP MuscleDash
+
  CMP #16
  BNE +
  JMP MuscleJump
+
  LDA $0480,x
  CMP #24
  BCC .mret
  LDA #0
  STA $0480,x
  LDA $0468,x
  CMP #30
  BNE .leap
  LDA #32
  STA $0468,x
  LDA #$24                      ; ActNpc267 case 31 -> 32 dash whoosh SFX
  JSR Sound_Play
  LDA #$61
  JMP {Obj_SetAnim}
.leap:
  JMP MuscleLaunch
.mret:
  RTS
.rest:
  JSR DoctorFace
  LDA $0480,x
  CMP #36
  BCS .choose
  LDA $0510,x
  SEC
  SBC $0450,x
  CMP #3
  BCC .done
  JSR MuscleShock
.choose:
  INC $0498,x
  LDA $0498,x
  CMP #11
  BCC +
  LDA #0
  STA $0498,x
+
  TAY
  LDA #0
  STA $0480,x
  LDA MuscleMoves,y
  STA $0468,x
  CMP #100
  BNE +
  JMP DoctorVanish
+
  CMP #20
  BNE +
  LDA #$60
  JMP {Obj_SetAnim}
+
  CMP #30                       ; ActNpc267 case 30: invulnerable during dash windup/rush
  BNE +
  LDA #$81
  STA $0408,x
+
  LDA #$5D
  JMP {Obj_SetAnim}
.done:
  RTS

MuscleDash:
  LDA $0480,x
  CMP #37
  BCC .rush
  LDA #$DB                      ; restore shootable after dash
  STA $0408,x
  LDA #$28                      ; 2.5 px/f initial slide speed (4.4 fixed point)
  STA $04F8,x
  JMP MuscleRecover
.rush:
  AND #1
  CLC
  ADC #2
  JSR DoctorMove
  LDA $0330,x
  CMP #36
  BEQ .wall
  CMP #220
  BEQ .wall
  RTS
.wall:
  ; A blocked dash restores shootable, plays wall thud, and crouches to jump.
  LDA #$DB
  STA $0408,x
  LDA #$2E
  JSR Sound_Play
  LDA #15
  STA $0468,x
  LDA #0
  STA $0480,x
  JSR DoctorFace
  LDA #$5D
  JMP {Obj_SetAnim}

MuscleLaunch:
  ; -$600 and -$800 at 50 Hz become -2.5 and -3.333 px/frame.
  LDA #$FD
  LDY #128
  STA $04B0,x
  LDA $0468,x
  CMP #40
  BNE +
  LDA #$FC
  STA $04B0,x
  LDY #171
+
  TYA
  STA $04C8,x
  LDA #0
  STA $04E0,x
  STA $04F8,x
  STA $0318,x
  LDA #16
  STA $0468,x
  LDA #$5E
  JMP {Obj_SetAnim}

MuscleJump:
  ; High jumps (moves 1, 9) keep facing and turn into vertical slams over the player.
  ; Regular leaps face the player mid-air (ActNpc267 case 16 vs case 41).
  LDA $04F8,x
  BNE .vertical
  LDA $0498,x
  CMP #1
  BEQ .check
  CMP #9
  BEQ .check
  JSR DoctorFace
  JMP .move
.check:
  LDA $0378,x
  CMP $0378
  BCS .move
  LDA $0330,x
  SEC
  SBC $0330
  CLC
  ADC #8
  CMP #16
  BCS .move
  LDA #3                        ; ActNpc267 case 41 slam: ym = +0x5FF (~3.0 px/f), xm = 0
  STA $04B0,x
  STA $04F8,x
  LDA #0
  STA $04C8,x
  LDA #$24
  JSR Sound_Play
  JMP .vertical
.move:
  LDA $0318,x
  CLC
  ADC #171
  STA $0318,x
  LDA #1
  ADC #0
  JSR DoctorMove
.vertical:
  LDA $04C8,x
  CLC
  ADC #22
  STA $04C8,x
  BCC +
  INC $04B0,x
+
  LDA $04E0,x
  CLC
  ADC $04C8,x
  STA $04E0,x
  LDA $0378,x
  ADC $04B0,x
  STA $0378,x
  CMP #168
  BCC MuscleReturn
MuscleLand:
  LDA #12                       ; SetQuake(10) -> 12 NTSC frames
  STA {DR_QUAKE}
  LDA #$2B
  JSR Sound_Play
  LDA #168
  STA $0378,x
  LDA #0
  STA $04F8,x
MuscleRecover:
  LDA #18
  STA $0468,x
  LDA #0
  STA $0480,x
  LDA #$5D
  JMP {Obj_SetAnim}
MuscleRest:
  LDA $0450,x
  STA $0510,x
  LDA #0
  STA $0468,x
  STA $0480,x
  LDA #$DB
  STA $0408,x
  LDA #$5B
  JMP {Obj_SetAnim}
MuscleReturn:
  RTS

DoctorMove:
  LDY $0420,x
  CPY #1
  BEQ +
  EOR #$FF
  CLC
  ADC #1
+
  CLC
  ADC $0330,x
DoctorBound:
  CMP #36
  BCS +
  LDA #36
+
  CMP #221
  BCC +
  LDA #220
+
  STA $0330,x
  RTS

MuscleBats:
  LDA $0480,x
  CMP #108
  BCS MuscleRest
  CMP #24
  BCC MuscleReturn
  AND #3
  BNE MuscleReturn
  LDA #$63
  JSR DoctorSpawn
  BCS MuscleReturn
  LDA #2
  STA $0468,y
  LDA $0480,x
  LSR
  LSR
  EOR $95
  AND #$0F
  STA $0498,y
  ; Spawn bats at mouth offset (x +/- 16, y - 8) with chirp SFX (ActNpc267 case 21).
  LDA $0420,x
  LSR
  LDA #16
  BCS +
  LDA #$F0
+
  CLC
  ADC $0330,x
  STA $0330,y
  LDA $0378,x
  SEC
  SBC #8
  STA $0378,y
  LDA #$22
  JMP Sound_Play

DoctorWave:
  PHA
  LDA #$58
  JSR DoctorSpawn
  PLA
  BCS .done
  STA $0498,y
  LDA $0420,x
  LSR
  LDA #16
  BCS +
  LDA #$F0
+
  CLC
  ADC $0330,x
  STA $0330,y
.done:
  RTS

DoctorSpawn:
  PHA
  JSR {Obj_Free}
  PLA
  BCS .done
  JSR {Obj_AtMe}
  LDA #$BB
  STA $0300,y
  LDA #$8F
  STA $0408,y
  LDA #1
  STA $0450,y
  LDA $0420,x
  STA $0420,y
  LDA #DoctorShot
  STA $0588,y
  LDA #DoctorShot>>8
  STA $05A0,y
  CLC
.done:
  RTS

DoctorShot:
  ; No lingering bats during the fortress victory or transformation.
  LDY $0146
  LDA $0468,x
  CMP #3
  BNE .chk_boss
  LDA $0300,y
  BEQ .delete
  CMP #$29
  BEQ .delete
  JMP DoctorCrystal
.chk_boss:
  LDA $0300,y
  CMP #$BC
  BEQ +
  CMP #$C0
  BNE .delete
+
  INC $0480,x
  LDA $0468,x
  BNE .bounce_life
  LDA $0480,x
  CMP #180
  BCS .delete
  BCC .wave
.bounce_life:
  LDA $0480,x
  CMP #250
  BCS .delete
  JMP .bounce
.wave:
  ; ActNpc264, opposite sine phases, growing amplitude, accelerating X.
  LDY $0480,x
  LDA DoctorCurve,y
  LDY $0498,x
  BEQ +
  EOR #$FF
  CLC
  ADC #1
+
  CLC
  ADC #176
  STA $0378,x
  LDA $04B0,x
  CLC
  ADC #7
  STA $04B0,x
  BCC +
  INC $04C8,x
+
  LDA $04E0,x
  CLC
  ADC $04B0,x
  STA $04E0,x
  LDA $04C8,x
  ADC #0
  LDY $0420,x
  CPY #1
  BEQ +
  EOR #$FF
  CLC
  ADC #1
+
  CLC
  ADC $0330,x
  STA $0330,x
  CMP #24
  BCC .delete
  CMP #232
  BCC .done
.delete:
  JMP $DC00
.done:
  RTS
.bounce:
  LDY $0498,x
  LDA $0468,x
  CMP #2
  BEQ .bat
  LDA DoctorDX,y
  CLC
  ADC $04B0,x
  STA $04B0,x
  BCC .vertical
  JMP .orb
.bat:
  LDA #2
  LDY $0420,x
  CPY #1
  BEQ .step
  LDA #$FE
  BNE .step
.orb:
  LDA #1
  CPY #4
  BCC .step
  CPY #12
  BCS .step
  LDA #$FF
.step:
  CLC
  ADC $0330,x
  STA $0330,x
  CMP #25
  BCC .wall
  CMP #231
  BCC .vertical
.wall:
  LDA $0468,x
  CMP #2
  BNE +
  LDA $0420,x
  EOR #3
  STA $0420,x
  JSR $F4F6
  JMP .vertical
+
  LDA $0498,x
  EOR #7
  STA $0498,x
.vertical:
  LDY $0498,x
  LDA DoctorDY,y
  CLC
  ADC $04C8,x
  STA $04C8,x
  BCC .done
  LDA #1
  CPY #8
  BCC +
  LDA #$FF
+
  CLC
  ADC $0378,x
  STA $0378,x
  CMP #16
  BCC .flip
  CMP #184
  BCS .flip
  RTS
.flip:
  LDA $0498,x
  EOR #15
  STA $0498,x
  RTS

DoctorDX:
  db 209,177,118,42,42,118,177,209,209,177,118,42,42,118,177,209
DoctorDY:
  db 42,118,177,209,209,177,118,42,42,118,177,209,209,177,118,42
DoctorCurve:
  db 0,0,0,0,0,1,1,1,1,2,2,2
  db 2,3,3,3,3,3,3,3,3,2,2,2
  db 1,0,0,255,254,254,253,252,251,251,250,249
  db 249,248,248,248,248,248,248,248,249,250,250,251
  db 252,253,254,0,1,2,4,5,6,8,9,10
  db 11,12,13,13,13,13,13,13,12,12,11,10
  db 8,7,5,3,2,0,254,252,250,248,246,244
  db 242,241,240,239,238,238,237,237,238,238,239,240
  db 242,244,246,248,250,252,255,2,4,7,9,12
  db 14,16,18,20,22,23,23,24,24,24,23,22
  db 21,19,17,15,12,9,6,3,0,253,249,246
  db 243,240,237,235,232,231,229,228,227,227,227,227
  db 228,230,232,234,236,239,243,246,250,254,2,5
  db 9,13,16,20,23,25,27,29,31,32,32,32
  db 31,30,29,27,25,22,19,16,12,9,5,1
  warnpc $B200                  ; Running Hell v2 occupies $4F:$B200-$B5FF

org $B700
; Screen-shake driver ({DR_QUAKE} timer -> MM4 vertical scroll jitter $FA).
DoctorQuake:
  LDA {DR_QUAKE}
  BEQ .done
  DEC {DR_QUAKE}
  LDA {DR_QUAKE}
  AND #2
  STA $FA
.done:
  RTS

; ActNpc267 case 18: exponential dash slide deceleration (v = v * 7/8).
MuscleSlide:
  LDA $04F8,x
  BEQ .sret
  LSR
  LSR
  LSR
  SEC
  ADC #0
  STA $0F
  LDA $04F8,x
  SEC
  SBC $0F
  BCS +
  LDA #0
+
  STA $04F8,x
  LSR
  LSR
  LSR
  LSR
  BEQ .sret
  JMP DoctorMove
.sret:
  RTS

; ActNpc267 case 11: close-range (+/-48 px, grounded) shockwave roar deals 5 HP & knockback.
MuscleShock:
  LDA $0330,x
  SEC
  SBC $0330
  CLC
  ADC #48
  CMP #96
  BCS .ret
  LDA #12
  STA {DR_QUAKE}
  LDA #$2B
  JSR Sound_Play
  LDA $3C                       ; respect player invincibility
  BNE .ret
  LDA $30                       ; grounded states only (0=stand/run, 5=slide)
  BEQ .grounded
  CMP #5
  BNE .ret
.grounded:
  ; Face Mega Man toward Muscle Doctor so state 6 knocks him away.
  LDA $0330
  CMP $0330,x
  LDA $0528
  AND #$BF
  BCS +
  ORA #$40
+
  STA $0528
  LDA $B0
  AND #$1F
  SEC
  SBC #5
  BEQ .kill
  BCC .kill
  ORA #$80
  STA $B0
  LDA #60
  STA $3C
  LDA #6
  STA $30
  LDA #0
  STA $AD
  STA $32
  STA $33
  STA $0480
  TXA
  PHA
  LDX #0
  LDA #$11
  JSR {Obj_SetAnim}
  PLA
  TAX
  LDA #$24
  JMP Sound_Play
.kill:
  LDA #0
  STA $B0
  STA $AD
  LDA #7
  STA $30
  LDA #$2C
  STA $0133
  LDA #$25
  JMP Sound_Play
.ret:
  RTS
  warnpc $B800

org $B900
DoctorSpawnCrystal:
  LDA #$5A
  JSR DoctorSpawn
  BCS .ret
  LDA #0
  STA $0408,y                   ; visual/telegraph only, non-damaging
  STA $0498,y                   ; Y subpixel
  STA $04B0,y                   ; vx_lo
  STA $04C8,y                   ; vx_hi
  STA $04E0,y                   ; vy_lo
  STA $04F8,y                   ; vy_hi
  STA $0510,y                   ; X subpixel
  LDA #3
  STA $0468,y
  LDA $0330,x
  SEC
  SBC #8
  STA $0330,y
  LDA $0378,x
  SEC
  SBC #12
  STA $0378,y
.ret:
  RTS

DoctorCrystalP2:
  TXA
  PHA
  LDY #7                        ; the beast's own sprite palettes 2 and 3
-
  LDA $B9F8,y                   ; tools/doctor_boss.py DOCTOR[1]
  STA $0618,y
  STA $0638,y
  DEY
  BPL -
  LDA #$FF
  STA $18
  LDX #22
.lp:
  LDA $0300,x
  CMP #$BB
  BNE .nx
  LDA $0468,x
  CMP #3
  BNE .nx
  LDA #$68
  JSR {Obj_SetAnim}
  JMP .done
.nx:
  DEX
  CPX #7
  BNE .lp
.done:
  PLA
  TAX
  RTS

DoctorPickTarget:
  LDA $0300,x
  CMP #$C0
  BEQ .p2
  LDA $95
  EOR $0330
  AND #$7F
  CLC
  ADC #56
  STA {DR_TX}
  LDA $95
  AND #$1F
  CLC
  ADC #80                       ; Random(5,7)*16 -> Y in 80..111
  STA {DR_TY}
  RTS
.p2:
  LDA $0330
  CMP #36
  BCS +
  LDA #36
+
  CMP #221
  BCC +
  LDA #220
+
  STA {DR_TX}
  LDA $0378
  SEC
  SBC #32
  BCC +
  CMP #64
  BCS .sy
+
  LDA #64
.sy:
  STA {DR_TY}
  RTS
  warnpc $B9F9

org $BB00
; 1-to-1 CSE2 ActNpc257 Red Crystal: accelerates +/-$24/f (clamped +/-$01B0) toward ({DR_TX}, {DR_TY}).
DoctorCrystal:
  ; X axis acceleration toward {DR_TX} (strict < / > like ActNpc257)
  LDA $0330,x
  CMP {DR_TX}
  BEQ .xmove
  BCS .xdec
  LDA $04B0,x
  CLC
  ADC #$24
  STA $04B0,x
  LDA $04C8,x
  ADC #0
  STA $04C8,x
  BMI .xmove
  CMP #2
  BCS .xhi
  CMP #1
  BNE .xmove
  LDA $04B0,x
  CMP #$B0
  BCC .xmove
.xhi:
  LDA #1
  STA $04C8,x
  LDA #$B0
  STA $04B0,x
  BNE .xmove
.xdec:
  LDA $04B0,x
  SEC
  SBC #$24
  STA $04B0,x
  LDA $04C8,x
  SBC #0
  STA $04C8,x
  BPL .xmove
  CMP #$FE
  BCC .xlo
  BNE .xmove
  LDA $04B0,x
  CMP #$50
  BCS .xmove
.xlo:
  LDA #$FE
  STA $04C8,x
  LDA #$50
  STA $04B0,x
.xmove:
  LDA $0510,x
  CLC
  ADC $04B0,x
  STA $0510,x
  LDA $0330,x
  ADC $04C8,x
  STA $0330,x
  ; Y axis acceleration toward {DR_TY} (strict < / > like ActNpc257)
  LDA $0378,x
  CMP {DR_TY}
  BEQ .ymove
  BCS .ydec
  LDA $04E0,x
  CLC
  ADC #$24
  STA $04E0,x
  LDA $04F8,x
  ADC #0
  STA $04F8,x
  BMI .ymove
  CMP #2
  BCS .yhi
  CMP #1
  BNE .ymove
  LDA $04E0,x
  CMP #$B0
  BCC .ymove
.yhi:
  LDA #1
  STA $04F8,x
  LDA #$B0
  STA $04E0,x
  BNE .ymove
.ydec:
  LDA $04E0,x
  SEC
  SBC #$24
  STA $04E0,x
  LDA $04F8,x
  SBC #0
  STA $04F8,x
  BPL .ymove
  CMP #$FE
  BCC .ylo
  BNE .ymove
  LDA $04E0,x
  CMP #$50
  BCS .ymove
.ylo:
  LDA #$FE
  STA $04F8,x
  LDA #$50
  STA $04E0,x
.ymove:
  LDA $0498,x
  CLC
  ADC $04E0,x
  STA $0498,x
  LDA $0378,x
  ADC $04F8,x
  STA $0378,x
  RTS
  warnpc $BC00
