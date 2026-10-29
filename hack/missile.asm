; ===========================================================================
; Missile Launcher ($A0 = 6), from CSE2 Shoot.cpp ShootBullet_Missile, Bullet.cpp
; ActBullet_Missile / ActBullet_Bom, NpcHit.cpp HitNpCharBullet, NpChar.cpp
; SetDestroyNpCharUp and NpcAct000.cpp ActNpc004 (smoke), 50 -> 60 fps:
; * B fires if fewer than 1/2/4 missiles and fewer than 1/2/4 explosions are out
;   (Lv1/2/3) and there is ammo (10 at most, Head.tsc <AM+0005:0010); one missile,
;   at Lv3 three (Shoot.cpp's offsets). Empty: Cave Story's click, no shot.
; * The missile speeds up along its way 0.17 px/f^2 (Cave Story 0x80/512), at most
;   4.17 px/f (0xA00). Lv3: each one starts drifting 0.42 px/f away from Quote's
;   centre line with a random 0-0.83 px/f along its way, is pulled back to the line
;   it started on 0.04 px/f^2 (0x20), and the three accelerations take turns
;   (0x80, 0x40, 0x33: 0.17, 0.09, 0.07 px/f^2).
; * It explodes where it touches a wall ahead of it or anything shootable, and
;   vanishes after 60/84/108 frames (Cave Story 50/70/90). The missile itself does
;   no damage (gBulTbl 0).
; * The explosion: 13/19/7 frames (Cave Story 10/15/5 + 1), a 14 px half-size box
;   (Cave Story 16), 1 damage per Cave Story frame to everything it overlaps (5 of
;   every 6 frames here) and 100 hits; it can't be deflected. Every 3rd Cave Story
;   frame, 2 smoke puffs around a random point within 16/32/40 px.
; * Smoke (ActNpc004, direct 1): a random direction at 1-3 px/f (x 5/6), slowed by
;   20/21 every Cave Story frame, frames every 5 Cave Story frames from a random one
;   of the first 5; 2 of its 7 frames are drawn (tile budget), in palette 1.
; Not copied: the shoot / exhaust / explosion-flash carets and the EMPTY! text
; (tiles), and the 6-missile volley a Lv3 shot can make on top of 3 alive (4 slots).
; ===========================================================================
define QAMMO    $6008           ; missiles (battery RAM; refilled at every stage pick)
define AMMO_MAX 10
define QRNG     $05F8           ; random number state ($05F8-9)
define QMINC    $05FA           ; ActBullet_Missile's static 'inc' (Lv3 accelerations)
define QSAVX    $05FB           ; X kept over MM4's sound call
define MS_THIN  $59             ; anims (quote2chr.py): thin missile l/u/r/d (Lv1, Lv3)
define MS_FAT   $5D             ; fat missile l/u/r/d (Lv2)
define MS_SMOKE $64             ; smoke frame a/b on the Lv1/3 page, then on the Lv2 page
define MS_END   $61
define MS_BOOM  $68             ; blank: the explosion (Lv1/3 page, Lv2 page)
define MS_BOOM2 $69
define MS_BOOMEND $6A
define AMMO_OVER 11

; --- bank $3A: the shot hit something it can't hurt ---------------------------
bank $3A
org $8162                       ; was LDA #$2B / JSR Sound_Play / LDA $A0 / CMP #$08 / BEQ $81B2
  JSR Quote_PreDeflect          ; missiles explode, explosions stay (Z clear): skip MM4's
  BNE $81B2
  LDA $A0
  CMP #$08
  BEQ $81B2
  warnpc $816E                  ; (ends at $816D exactly)
org $8100
Quote_PreDeflect:
  LDA #$0B                      ; -> Quote_MissileDeflect, $0F = 1 when it took the hit
  JSR Quote_FarCall
  LDA $0F
  RTS
  warnpc $8109                  ; (ends at $8107: $8108 is MM4 code)

; Enemy_HitByWeapon: weapon 9's special case (it turned the shot into object $3B) goes,
; slot 9 is never owned (save.asm Quote_Arsenal); the space holds the ammo pickup hook
org $82BF
  JMP $82E8
; $3BBC15 (weapon energy picked up, Y = its kind): with a Cave Story weapon equipped
; it is missile ammo, else MM4 refills the equipped weapon
Quote_AmmoStub:
  STY {QARG}
  LDA #$0C                      ; -> Quote_AmmoPickup, $0F = 1 when it took it
  JSR Quote_FarCall
  LDY {QARG}
  LDX $A0
  LDA $0F
  BNE +
  JMP $BC19
+
  JMP $BC3B
  warnpc $82E2

bank $3B
org $BC15                       ; was LDX $A0 / BEQ $BC3B
  JMP Quote_AmmoStub
  NOP

; --- bank $27: far-call entries -----------------------------------------------
bank $27
org Quote_MenuEnd
Quote_MissileDeflect:
  LDA #$08
  JMP Quote_Bank46
Quote_AmmoPickup:
  LDA #$09
  JMP Quote_Bank46
Quote_MissileEnd:
  warnpc $C001                  ; (bank $27 is full up to $BFFF)

; --- bank $46 -------------------------------------------------------------------
bank $46
org Quote_Bank46End

; X = 0 (player)
Quote_MissileFire:
  LDA #$05                      ; (no limit here: counted below)
  JSR Quote_ShotSlot
  BCC +
  RTS
+
  ; missiles ($00) and explosions ($01) out
  LDA #$00
  STA $00
  STA $01
  LDY #$04
.count:
  LDA $0300,y
  BEQ .next
  LDA $0558,y
  CMP #{MS_THIN}
  BCC .next
  CMP #{MS_END}
  BCS +
  INC $00
  BNE .next
+
  CMP #{MS_BOOM}
  BCC .next
  CMP #{MS_BOOMEND}
  BCS .next
  INC $01
.next:
  DEY
  BNE .count
  LDY {QLV}
  LDA Quote_MisMax,y
  CMP $00
  BCC .rts0
  CMP $01
  BCS .ok
.rts0:
  RTS
.ok:
  LDA {QAMMO}
  BNE +
  LDA #$29                      ; empty (Cave Story: sound 37, a click)
  JMP Sound_Play
+
  DEC {QAMMO}
  ; Cave Story's direction: 0 left, 1 up, 2 right, 3 down
  LDY $02
  LDA Quote_MisAimDir,y
  BPL +
  LDA #$00
  LDY $31
  CPY #$01
  BNE +
  LDA #$02                      ; facing right
+
  STA $03
  ; Lv3: 3 missiles (table rows 1-3 of the aim), else 1 (row 0)
  LDA $02
  ASL
  ASL
  STA $04                       ; aim x 4
  LDA #$00
  STA $05                       ; missile number
.each:
  LDA $04
  CLC
  ADC $05
  LDY {QLV}
  CPY #$02
  BNE +
  CLC
  ADC #$01                      ; rows 1-3
+
  STA $06                       ; offset row
  JSR Quote_MisSpawn
  INC $05
  LDA {QLV}
  CMP #$02
  BNE .sound
  LDA $05
  CMP #$03
  BNE .each
.sound:
  LDX #$00
  LDA #$21                      ; MM4's buster sound (Cave Story: 32)
  JMP Sound_Play
.rts:
  RTS

Quote_MisMax:
  db 0, 1, 3                    ; fire while at most this many of each are out
Quote_MisAimDir:
  db $FF, 1, 3                  ; forward (the way Quote faces), up, down
; spawn offsets from Quote's centre facing right (mirrored facing left), by aim x 4 + row:
; row 0 = Lv1/2's missile, rows 1-3 = Lv3's three
Quote_MisDX:
  db 6, 6, 0, -4,   1, 1, 3, -3,   1, 1, -3, 3
Quote_MisDY:
  db 0, 1, -8, -1,  -8, -8, 0, 0,   8, 8, 0, 0

; One missile in a free shot slot: $03 = direction, $06 = offset row. X = 0.
Quote_MisSpawn:
  LDY #$04
-
  LDA $0300,y
  BEQ +
  DEY
  BNE -
  RTS                           ; no free slot
+
  LDX #$00
  LDA #{MS_THIN}
  JSR $F452                     ; at the player
  LDA #$02
  STA $0300,y
  LDA #$00
  STA $05A0,y                   ; AI pointer from the type table
  STA $0450,y                   ; (it explodes on its first hit anyway)
  STA $0468,y                   ; frames alive
  STA $0318,y
  STA $0360,y
  STA $03A8,y
  STA $03C0,y
  STA $03D8,y
  STA $03F0,y
  LDA #$80                      ; shown, not mirrored (each way has its own frame)
  STA $0528,y
  LDX {QLV}
  TXA
  STA $04E0,y
  LDA Quote_MisLife,x
  STA $0480,y
  LDA Quote_MisShape,x
  STA $0408,y
  LDA $03
  STA $0510,y
  ; position: Quote's centre (4 px below MM4's player origin) + the offset
  LDX $06
  LDA Quote_MisDX,x
  LDX $31
  CPX #$01
  BEQ +
  EOR #$FF
  CLC
  ADC #$01
+
  JSR Quote_AddX
  LDX $06
  LDA Quote_MisDY,x
  CLC
  ADC #$04
  CLC
  ADC $0378,y
  STA $0378,y
  ; the line it is pulled back to (Lv3)
  LDA $03
  AND #$01
  BNE +
  LDA $0378,y                   ; left/right: its y
  STA $0498,y
  JMP .acc
+
  LDA $0330,y                   ; up/down: its x
  STA $0498,y
  LDA $0348,y
  STA $04B0,y
.acc:
  ; acceleration: Lv1/2 0x80; Lv3 by ++inc % 3: 0x80, 0x40, 0x33
  LDA #$2C
  LDX {QLV}
  CPX #$02
  BNE .setacc
  INC {QMINC}
  LDA {QMINC}
  CMP #$03
  BCC +
  LDA #$00
  STA {QMINC}
+
  TAX
  LDA Quote_MisAcc3,x
.setacc:
  STA $04C8,y
  ; anim: thin (Lv1/3) or fat (Lv2), by direction
  LDA #{MS_THIN}
  LDX {QLV}
  CPX #$01
  BNE +
  LDA #{MS_FAT}
+
  CLC
  ADC $03
  JSR $F490                     ; anim A on slot Y
  LDX {QLV}
  CPX #$02
  BEQ +
  JMP .done
+
  ; Lv3: drift away from Quote's centre line, random speed along the way
  STY $07
  JSR Quote_Random              ; Random(-0x200, 0x200) = -0.83..0.83 px/f:
  STA $00
  LDA #213                      ; rnd x 213 / 128 - 213, in 1/256 px
  STA $01
  JSR Quote_Mul8
  STA $08
  LDA #$00
  STA $09
  ASL $02
  ROL $08
  ROL $09
  LDA $08
  SEC
  SBC #213
  STA $02
  LDA $09
  SBC #$00
  STA $09                       ; $02 (lo) / $09 (hi), signed 8.8
  LDY $07
  LDA $03
  AND #$01
  BNE .vert3
  ; left/right: random X speed, Y away from Quote's centre
  LDA $02
  STA $03A8,y
  LDA $09
  STA $03C0,y
  LDA $0378,y
  SEC
  SBC #$04                      ; Quote's centre
  CMP $0378
  BEQ .up3                      ; (not below: Cave Story goes up)
  BCC .up3
  LDA #$6B                      ; down 0.42 px/f
  STA $03D8,y
  LDA #$00
  STA $03F0,y
  BEQ .done
.up3:
  LDA #$95                      ; up 0.42 px/f
  STA $03D8,y
  LDA #$FF
  STA $03F0,y
  BNE .done
.vert3:
  LDA $02
  STA $03D8,y
  LDA $09
  STA $03F0,y
  LDA $0330,y
  SEC
  SBC $0330
  STA $00
  LDA $0348,y
  SBC $0348
  BMI .left3                    ; left of Quote (equal: Cave Story goes left too)
  ORA $00
  BEQ .left3
  LDA #$6B
  STA $03A8,y
  LDA #$00
  STA $03C0,y
  BEQ .done
.left3:
  LDA #$95
  STA $03A8,y
  LDA #$FF
  STA $03C0,y
.done:
  LDX #$00
  RTS

Quote_MisLife:
  db 60, 84, 108                ; frames (Cave Story 50, 70, 90)
Quote_MisShape:
  db $04, $02, $02              ; hit shapes ($3FFACE): 2x2 (Cave Story 2), 6x6 (4)
Quote_MisAcc3:
  db $2C, $16, $12              ; 0x80, 0x40, 0x33 x 25/36
Quote_MisBlock:
  db 2, 4, 0                    ; map box half-size (gBulTbl blockXL): the wall probe
Quote_BoomWait:
  db 10, 15, 5                  ; ActBullet_Bom act_wait (Cave Story frames)
Quote_BoomSpread:
  db 33, 65, 81                 ; Random(-16..16 / -32..32 / -40..40): 2n+1 values

; A = signed px -> slot Y's X position
Quote_AddX:
  STA $00
  CLC
  ADC $0330,y
  STA $0330,y
  LDA $00
  BMI +
  LDA $0348,y
  ADC #$00
  STA $0348,y
  RTS
+
  LDA $0348,y
  ADC #$FF
  STA $0348,y
  RTS

; A = random 0-255 (16-bit Galois LFSR, 8 steps). X, Y kept.
Quote_Random:
  STY $0F
  LDA {QRNG}
  ORA {QRNG}+1
  BNE +
  INC {QRNG}
+
  LDY #$08
-
  LSR {QRNG}+1
  ROR {QRNG}
  BCC +
  LDA {QRNG}+1
  EOR #$B4
  STA {QRNG}+1
+
  DEY
  BNE -
  LDY $0F
  LDA {QRNG}
  RTS

; $00 x $01 -> A (high byte), $02 (low byte). Unsigned. X kept, Y = 0.
Quote_Mul8:
  LDA #$00
  LDY #$08
-
  LSR $00
  BCC +
  CLC
  ADC $01
+
  ROR
  ROR $02
  DEY
  BNE -
  RTS

; A = 2n + 1 -> random -n..n in A (signed). X kept.
Quote_RandomRange:
  STA $01
  LSR
  STA $03                       ; n
  JSR Quote_Random
  STA $00
  JSR Quote_Mul8
  SEC
  SBC $03
  RTS

; ---------------------------------------------------------------------------
; Type 2 AI for missiles, explosions and smoke (X = slot), via Quote_ShotAI
; ---------------------------------------------------------------------------
Quote_MissileAI:
  LDA $0558,x
  CMP #{MS_SMOKE}
  BCC Quote_MisFly
  CMP #{MS_BOOM}
  BCC +
  CPX #$05
  BCS +                         ; (a blank smoke frame)
  JMP Quote_BoomAI
+
  JMP Quote_SmokeAI

; the missile
Quote_MisFly:
  INC $0468,x
  LDA $0480,x
  CMP $0468,x
  BCS +
  JMP Obj_Delete                ; out of time (count1 > life_count): gone, no explosion
+
  ; speed up along its way
  LDA $0510,x
  AND #$01
  TAY                           ; 0: along X, 1: along Y
  LDA $04C8,x
  STA $00
  LDA #$00
  STA $01
  LDA $0510,x
  CMP #$02
  BCS +                         ; right / down: +
  LDA $00                       ; left / up: -
  EOR #$FF
  CLC
  ADC #$01
  STA $00
  LDA #$FF
  STA $01
+
  JSR .addspeed
  ; Lv3: pulled back to its line, 0x20 = 0.04 px/f^2
  LDA $04E0,x
  CMP #$02
  BNE .clamp
  TYA
  EOR #$01
  TAY                           ; the other axis
  BNE .pully
  ; up/down missile: X towards the line
  LDA $0330,x
  CMP $0498,x
  LDA $0348,x
  SBC $04B0,x
  JMP .pull
.pully:
  LDA $0378,x
  CMP $0498,x
.pull:
  LDA #$0B
  STA $00
  LDA #$00
  STA $01
  BCC +                         ; before the line: +
  LDA #$F5
  STA $00
  LDA #$FF
  STA $01
+
  JSR .addspeed
.clamp:
  LDY #$00
  JSR .clamp1
  LDY #$30                      ; ($03A8 + $30 = $03D8)
  JSR .clamp1
  ; move
  LDA $0318,x
  CLC
  ADC $03A8,x
  STA $0318,x
  LDA $0330,x
  ADC $03C0,x
  STA $0330,x
  LDA $03C0,x
  BMI +
  LDA $0348,x
  ADC #$00
  JMP .xset
+
  LDA $0348,x
  ADC #$FF
.xset:
  STA $0348,x
  LDA $0360,x
  CLC
  ADC $03D8,x
  STA $0360,x
  LDA $0378,x
  ADC $03F0,x
  STA $0378,x
  LDA $03F0,x                   ; off the top or bottom of the screen: gone
  BMI +
  BCS .gone
  BCC .wall
+
  BCS .wall
.gone:
  JMP Obj_Delete
.wall:
  JSR Quote_OnScreen
  BCS .gone                     ; off the side of the screen (MM4's objects don't wrap)
  ; a wall ahead (Cave Story: the map flag on its leading side)
  LDY $04E0,x
  LDA Quote_MisBlock,y
  STA $07
  LDA $0510,x
  AND #$01
  BNE .wallv
  ; left/right: MM4's +/-4 px probe, the missile moved by (box - 4) px for it
  LDA $0330,x
  STA {QYS}
  LDA $0348,x
  STA {QYS}+1
  LDA $07
  SEC
  SBC #$04
  LDY $0510,x
  BNE +                         ; right: + (box - 4)
  EOR #$FF
  CLC
  ADC #$01
+
  PHA
  TXA
  TAY
  PLA
  JSR Quote_AddX
  LDY #$1E
  LDA $0510,x
  BNE +
  INY                           ; left: probe set $1F
+
  JSR Terrain_ProbeHorizontal   ; (keeps X)
  LDA {QYS}
  STA $0330,x
  LDA {QYS}+1
  STA $0348,x
  JMP .hit
.wallv:
  LDA #$00
  STA {QVSET}
  STA {QVSET}+2
  STA {QVSET}+3
  STA {QVSET}+5
  LDA $07
  STA {QVSET}+1
  EOR #$FF
  CLC
  ADC #$01
  STA {QVSET}+4
  LDY #$3E                      ; down
  LDA $0510,x
  CMP #$03
  BEQ +
  INY                           ; up
+
  JSR Terrain_ProbeVertical     ; (keeps X)
.hit:
  LDA $10
  AND #$10
  BEQ +
  TXA
  TAY
  JMP Quote_MisBoom
+
  RTS
; signed $00/$01 added to the speed on axis Y (0 = X: $03A8/$03C0, 1 = Y: $03D8/$03F0)
.addspeed:
  CPY #$00
  BNE +
  LDA $03A8,x
  CLC
  ADC $00
  STA $03A8,x
  LDA $03C0,x
  ADC $01
  STA $03C0,x
  RTS
+
  LDA $03D8,x
  CLC
  ADC $00
  STA $03D8,x
  LDA $03F0,x
  ADC $01
  STA $03F0,x
  RTS
; speed at $03A8,x+Y ($03C0 high) kept within +/-4.17 px/f (0xA00)
.clamp1:
  STX $00
  STY $01
  TXA
  CLC
  ADC $01                       ; (Y = 0 or $30)
  TAX
  LDA $03C0,x
  BMI .cneg
  CMP #$04
  BCC .cok
  BNE +
  LDA $03A8,x
  CMP #$2B
  BCC .cok
+
  LDA #$2B
  STA $03A8,x
  LDA #$04
  STA $03C0,x
  BNE .cok
.cneg:
  CMP #$FB
  BCC +
  BNE .cok
  LDA $03A8,x
  CMP #$D5
  BCS .cok
+
  LDA #$D5
  STA $03A8,x
  LDA #$FB
  STA $03C0,x
.cok:
  LDX $00
  RTS

; slot Y: the missile becomes its explosion (where it is)
Quote_MisBoom:
  STX {QSAVX}
  TYA
  TAX
  LDA #{MS_BOOM}
  LDY $04E0,x
  CPY #$01
  BNE +
  LDA #{MS_BOOM2}              ; on the Lv2 page
+
  JSR Obj_SetAnim
  LDA #100
  STA $0450,x                   ; hits (gBulTbl life)
  LDA #$03
  STA $0408,x                   ; 14 x 14 half-size box
  LDA Quote_BoomWait,y
  STA $0480,x                   ; act_wait
  LDA #$01
  STA $0498,x                   ; Cave Story frame clock (ticks this frame)
  LDA #$80
  STA $0528,x
  LDA #$26                      ; (Cave Story: sound 44)
  JSR Sound_Play
  LDX {QSAVX}
  RTS

; the explosion: Cave Story frames are 5 of every 6 (it can only hurt in those)
Quote_BoomAI:
  JSR Quote_CSTick
  BCS +
  LDA #$00                      ; no Cave Story frame: no hit test
  STA $0528,x
  RTS
+
  LDA #$80
  STA $0528,x
  ; every 3rd act_wait: 2 smoke puffs around a random point
  LDA $0480,x
  LDY #$00
-
  CMP #$03
  BCC +
  SBC #$03
  BCS -
+
  CMP #$00
  BNE .wait
  LDY $04E0,x
  LDA Quote_BoomSpread,y
  JSR Quote_RandomRange
  STA $0A                       ; point dx
  LDY $04E0,x
  LDA Quote_BoomSpread,y
  JSR Quote_RandomRange
  STA $0B                       ; point dy
  JSR .puff
  JSR .puff
.wait:
  DEC $0480,x
  BPL +
  JMP Obj_Delete
+
  RTS
.puff:
  STX $06
  JSR $FB6C                     ; a free object slot 8-23 (C clear, Y)
  BCC +
  JMP .nopuff
+
  LDA #{MS_SMOKE}
  JSR $F452                     ; at the explosion
  LDA #$02
  STA $0300,y
  LDA #$00
  STA $05A0,y
  STA $0408,y
  STA $0450,y
  STA $0318,y
  STA $0360,y
  LDA #$80
  STA $0528,y
  LDA $04E0,x
  CMP #$01
  BEQ +
  LDA #$00
+
  STA $04E0,y                   ; page: 0 Lv1/3, 1 Lv2
  STY $07
  LDA #33                       ; SetDestroyNpCharUp: Random(-16..16) each way
  JSR Quote_RandomRange         ; (Y = 0 after)
  CLC
  ADC $0A
  LDY $07
  JSR Quote_AddX
  LDA #33
  JSR Quote_RandomRange
  CLC
  ADC $0B
  LDY $07
  CLC
  ADC $0378,y
  STA $0378,y
  ; ActNpc004 act 0: a random direction and speed, frame Random(0,4), wait Random(0,3)
  JSR Quote_Random
  LSR
  LSR
  STA $08                       ; direction 0-63
  JSR Quote_Random
  STA $09                       ; speed 1 + rnd/128 px/f (Cave Story 0x200-0x5FF)
  LDA $08
  JSR .vel
  LDY $07
  LDA $02
  STA $03A8,y
  LDA $0C
  STA $03C0,y
  LDA $08
  SEC
  SBC #16                       ; sin = cos(a - 90 degrees)
  AND #$3F
  JSR .vel
  LDY $07
  LDA $02
  STA $03D8,y
  LDA $0C
  STA $03F0,y
  LDA #5
  JSR Quote_RandomRange         ; -2..2
  CLC
  ADC #$02
  LDY $07
  STA $0468,y                   ; ani_no 0-4
  JSR Quote_Random
  AND #$03
  STA $0480,y                   ; ani_wait 0-3
  LDA #$01
  STA $0498,y                   ; Cave Story frame clock
  LDA #$80
  STA $04B0,y                   ; first frame: Cave Story only sets the speeds
  TYA
  TAX
  JSR Quote_SmokeLook
.nopuff:
  LDX $06
  RTS
; A = direction 0-63 -> $02 (lo) / $0C (hi): cos x speed, 8.8 px/f at 60 fps
.vel:
  STA $04
  TAY
  LDA Quote_Cos213,y            ; |cos| x 1 px/f (Cave Story) x 5/6, 1/256 px
  STA $0D
  STA $01
  LDA $09
  STA $00
  JSR Quote_Mul8                ; |c| x rnd ...
  STA $0E
  LDA #$00
  STA $0C
  ASL $02
  ROL $0E
  ROL $0C                       ; ... / 128
  LDA $0E
  CLC
  ADC $0D
  STA $02
  LDA $0C
  ADC #$00
  STA $0C                       ; |c| (1 + rnd/128)
  LDA $04                       ; directions 17-47 (90-270 degrees): negative
  SEC
  SBC #17
  CMP #31
  BCS +
  LDA $02
  EOR #$FF
  CLC
  ADC #$01
  STA $02
  LDA $0C
  EOR #$FF
  ADC #$00
  STA $0C
+
  RTS

; ActNpc004: ++ani_wait > 4: next frame; past frame 7: gone
Quote_SmokeAI:
  JSR Quote_CSTick
  PHP
  ; move (not on the first frame), slowed by 20/21 every Cave Story frame
  LDA $04B0,x
  BEQ +
  LDA #$00
  STA $04B0,x
  PLP
  RTS
+
  LDY #$00
  JSR .moveaxis
  LDY #$30
  JSR .moveaxis
  JSR Quote_OnScreen
  BCC +
  PLP
  JMP Obj_Delete
+
  PLP
  BCC .rts
  LDY #$00
  JSR .drag
  LDY #$30
  JSR .drag
  INC $0480,x
  LDA $0480,x
  CMP #$05
  BCC .rts
  LDA #$00
  STA $0480,x
  INC $0468,x
  LDA $0468,x
  CMP #$08
  BCS +
  JMP Quote_SmokeLook
+
  JMP Obj_Delete
.rts:
  RTS
; position += speed (Y = 0: X, $30: Y)
.moveaxis:
  STX $00
  STY $01
  TXA
  CLC
  ADC $01
  TAY
  LDA $03A8,y
  STA $01
  LDA $03C0,y
  STA $02
  LDX $00
  CPY $00
  BNE .my
  LDA $0318,x
  CLC
  ADC $01
  STA $0318,x
  LDA $0330,x
  ADC $02
  STA $0330,x
  LDA $02
  BMI +
  LDA $0348,x
  ADC #$00
  STA $0348,x
  RTS
+
  LDA $0348,x
  ADC #$FF
  STA $0348,x
  RTS
.my:
  LDA $0360,x
  CLC
  ADC $01
  STA $0360,x
  LDA $0378,x
  ADC $02
  STA $0378,x
  RTS
; speed -= speed/32 + speed/64 (x 0.953, Cave Story x 20/21)
.drag:
  STX $00
  STY $01
  TXA
  CLC
  ADC $01
  TAY
  LDA $03C0,y
  STA $02
  LDA $03A8,y
  STA $01
  LDX #$05
-
  LDA $02
  CMP #$80
  ROR $02
  ROR $01
  DEX
  BNE -                         ; speed / 32
  LDA $03A8,y
  SEC
  SBC $01
  STA $03A8,y
  LDA $03C0,y
  SBC $02
  STA $03C0,y
  LDA $02
  CMP #$80
  ROR $02
  ROR $01                       ; speed / 64
  LDA $03A8,y
  SEC
  SBC $01
  STA $03A8,y
  LDA $03C0,y
  SBC $02
  STA $03C0,y
  LDX $00
  RTS

; slot X's smoke frame for its ani_no: 0 empty, 1-3 the white puff, 4-7 breaking up
Quote_SmokeLook:
  LDA $04E0,x
  ASL
  STA $00                       ; + 2 on the Lv2 page
  LDY $0468,x
  LDA Quote_SmokeFrame,y
  BMI .blank
  CLC
  ADC $00
  ADC #{MS_SMOKE}
  BNE .set
.blank:
  LDA #{MS_BOOM}
  CLC
  ADC $04E0,x
.set:
  CMP $0558,x
  BEQ +
  JMP Obj_SetAnim
+
  RTS
Quote_SmokeFrame:
  db $FF, 0, 0, 0, 1, 1, 1, 1

; C clear if slot X is within the screen's width (camera $F9/$FC, as MM4's block check)
Quote_OnScreen:
  LDA $0330,x
  SEC
  SBC $FC
  LDA $0348,x
  SBC $F9
  CMP #$01
  RTS

; Cave Story's 50 fps clock in a 60 fps game: C set on 5 of every 6 frames ($0498,x)
Quote_CSTick:
  LDA $0498,x
  CLC
  ADC #$05
  CMP #$06
  BCC +
  SBC #$06
  STA $0498,x
  SEC
  RTS
+
  STA $0498,x
  CLC
  RTS

; |cos| for 64 directions x 213 (1 px/f at 50 fps = 5/6 px/f at 60, in 1/256 px)
Quote_Cos213:
  db 213, 212, 209, 204, 197, 189, 178, 166, 151, 135, 118, 100, 82, 62, 42, 21
  db 0, 21, 42, 62, 82, 100, 118, 135, 151, 166, 178, 189, 197, 204, 209, 212
  db 213, 212, 209, 204, 197, 189, 178, 166, 151, 135, 118, 100, 82, 62, 42, 21
  db 0, 21, 42, 62, 82, 100, 118, 135, 151, 166, 178, 189, 197, 204, 209, 212

; Bank $46 table #8: the shot in slot $10 hit something it can't hurt
Quote_MisDeflect:
  LDA #$00
  STA $0F
  LDA $A0
  CMP #$0A
  BNE .notblade
  LDY $10                       ; the Blade (blade.asm): the stopped King's blade does no
  LDA $0558,y                   ; damage, a slash only hurts on Cave Story frames: both stay
  CMP #$A5
  BCC .ping
  BNE +
  LDA $04E0,y
  BEQ .ping                     ; (flying into something it can't hurt: gone, as Cave Story)
  INC $0F
  RTS
+
  LDA {QGATE}
  BEQ .ping
  LDA #$00
  STA {QGATE}
  INC $0F
  RTS
.notblade:
  CMP #$06
  BNE .ping
  LDY $10
  LDA $0558,y
  CMP #{MS_THIN}
  BCC .ping
  CMP #{MS_BOOMEND}
  BCS .ping
  INC $0F
  CMP #{MS_BOOM}
  BCS +                         ; an explosion: stays (Cave Story only counts the hit)
  JMP Quote_MisBoom             ; a missile explodes, without MM4's 'ping'
+
  RTS
.ping:
  LDA #$2B                      ; MM4's
  JMP Sound_Play

; Bank $46 table #9: weapon energy picked up, its kind in {QARG} ($1C large, $1D small).
; $0F = 1 when it is missile ammo (a Cave Story weapon is equipped): Cave Story's
; missile drops give 3 (from enemies worth more than 6 EXP) or 1.
Quote_MisPickup:
  LDA #$00
  STA $0F
  LDA $A0
  JSR Quote_IsCS
  BCC .rts                      ; Rush / Wire / Balloon: MM4 refills it
  INC $0F
  LDA $B6
  BPL .rts                      ; no launcher (Cave Story then gives EXP)
  LDA #$01
  LDY {QARG}
  CPY #$1C
  BNE +
  LDA #$03
+
  CLC
  ADC {QAMMO}
  CMP #{AMMO_OVER}
  BCC +
  LDA #{AMMO_MAX}
+
  STA {QAMMO}
  LDA #$29                      ; (Cave Story: sound 42)
  JMP Sound_Play
.rts:
  RTS

; Bank $46 table #10, from the HUD after the level digit (X = OAM index, $0B = next x):
; the Missile Launcher's ammo, as Cave Story's number by the weapon icon
Quote_AmmoHUD:
  LDA $A0
  CMP #$07
  BNE +
  JMP Quote_BubAmmoHUD          ; (bubbler.asm)
+
  CMP #$06
  BNE +
  LDA $0B
  CLC
  ADC #$04
  STA $0B
  LDA {QAMMO}
  JMP Quote_Num2
+
  RTS
Quote_MissileCodeEnd:
  warnpc $A000
