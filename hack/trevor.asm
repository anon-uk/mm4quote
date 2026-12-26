; =============================================================================
; Trevor Belmont (Castlevania III: Dracula's Curse) — Stage 6 Boss (Mad Forest)
; =============================================================================
; Replaces Dive Man's unused boss slot (stage 6) with type $57 (Claude, 2026-12-19: was $83,
; which is MM4's shared "poof" object; $57 and $69 are created only by map IDs no live stage
; uses; $7C stays Misery's lightning bolt).
; Native MM4 boss pipeline: 31 HP bar, hurt immunity, boss explosion ($77),
; victory fanfare, $A9 bit 6 ($40), and VAMPIRE KILLER weapon-get (slot 7, $B7).
;
; Sub-objects (type $69, sprite bank $47):
;   subkind 0 = Vampire Killer extended chain whip hitbox (stationary, 12f)
;   subkind 1 = Axe (exact CV3 arc: vx=+/-$0140, vy=-$0440, grav=+$002C)
;   subkind 2 = Cross / Boomerang (exact CV3: vx=+/-$0240, decel $000C -> reverses!)
;   subkind 3 = Holy Water bottle (vx=+/-$0140, vy=-$0200, grav=+$0030 -> flame on floor)
;   subkind 4 = Holy Water Flame (lingers on arena floor for 60 frames)
;
; AI (Claude, 2026-12-19): a spacing duel, not pursuit (Trevor_Decide): stands guard 30
; frames (16 in phase 2, HP < 16) between moves; < 32 px: leap back / back off / whip;
; 32-63: whip (axe if Mega Man is above), sometimes back off; 64-119: cross / axe / holy
; water (axe at a jumper) or a short approach; 120+: cross or approach. If Mega Man
; is near a wall and Trevor is crowding that side, Trevor hops back toward mid-arena.
; Phase 2 walks faster and can throw at the apex of a combat jump.

define TR_TYPE      $57
define TR_SUB_TYPE  $69
define TR_HALF      16
define TR_FLOOR_Y   $B0         ; arena floor top ($C0) - 16px feet offset
define TR_LEFT_EDGE $38         ; Mega Man's wall zones
define TR_RIGHT_EDGE $C8
define TR_LEFT_LANE $78         ; Trevor yields before entering whip range of the wall zones
define TR_RIGHT_LANE $88
define TR_HOP_LEFT  2
define TR_HOP_RIGHT 3

; --- Stage 6 boss spawn type & initial anim (bank $35: $A8BC+6=$A8C2, $A8C4+6=$A8CA) ---
bank $35
org $A8C2
  db {TR_TYPE}
org $A8CA
  db {TR_A_STAND}

; --- Runtime object tables (bank $3A) ---
bank $3A
org $85B3+{TR_TYPE}
  db $45
org $8683+{TR_TYPE}
  db Trevor_Init
org $8753+{TR_TYPE}
  db Trevor_Init>>8
org $84E3+{TR_TYPE}
  db $77                        ; native boss death -> victory + $A9 |= $40 + Vampire Killer!
org $8413+{TR_TYPE}
  db $04                        ; body contact damage

org $85B3+{TR_SUB_TYPE}
  db $45
org $8683+{TR_SUB_TYPE}
  db TrevorSub_Init
org $8753+{TR_SUB_TYPE}
  db TrevorSub_Init>>8
org $84E3+{TR_SUB_TYPE}
  db $00                        ; ordinary despawn
org $8413+{TR_SUB_TYPE}
  db $03                        ; whip / sub-weapon contact damage


; --- Weapon damage to Trevor (bank $20+$A0, $B700+type): Buster 1, Fire Flower 4 (Holy
;     Water's fire: weakness, proposal), Black Wind / Shovel Drop / D.Spin 2,
;     Vampire Killer 3 (charged buster damage, bank $44), Rush 0, cut weapons 1.
;     Sub-weapons can't be shot.
bank $20
org $B700+{TR_TYPE}
  db 1
org $B700+{TR_SUB_TYPE}
  db 0
bank $21
org $B700+{TR_TYPE}
  db 0
org $B700+{TR_SUB_TYPE}
  db 0
bank $22
org $B700+{TR_TYPE}
  db 0
org $B700+{TR_SUB_TYPE}
  db 0
bank $23
org $B700+{TR_TYPE}
  db 0
org $B700+{TR_SUB_TYPE}
  db 0
bank $24
org $B700+{TR_TYPE}
  db 2
org $B700+{TR_SUB_TYPE}
  db 0
bank $25
org $B700+{TR_TYPE}
  db 1
org $B700+{TR_SUB_TYPE}
  db 0
bank $26
org $B700+{TR_TYPE}
  db 1
org $B700+{TR_SUB_TYPE}
  db 0
bank $27
org $B700+{TR_TYPE}
  db 2
org $B700+{TR_SUB_TYPE}
  db 0
bank $28
org $B700+{TR_TYPE}
  db 1
org $B700+{TR_SUB_TYPE}
  db 0
bank $29
org $B700+{TR_TYPE}
  db 2
org $B700+{TR_SUB_TYPE}
  db 0
bank $2A
org $B700+{TR_TYPE}
  db 1
org $B700+{TR_SUB_TYPE}
  db 0
bank $2B
org $B700+{TR_TYPE}
  db 4
org $B700+{TR_SUB_TYPE}
  db 0
bank $2C
org $B700+{TR_TYPE}
  db 1
org $B700+{TR_SUB_TYPE}
  db 0
bank $2D
org $B700+{TR_TYPE}
  db 2
org $B700+{TR_SUB_TYPE}
  db 0

; --- Sprite bank table (bank $3F: $DFFA + type) ---
bank $3F
org $DFFA+{TR_TYPE}
  db {MF_SPR_BANK}
org $DFFA+{TR_SUB_TYPE}
  db {MF_SPR_BANK}
org $DFFA+$DB                   ; stage-select boss intro type $DB
  db {MF_SPR_BANK}

; --- Stage-select & Boss Intro presentation (bank $39) ---
bank $39
org $945D                       ; Guest_IntroTypes + 6 -> $DB
  db $DB
org $964E                       ; stage 6 intro sprite palettes 2/3
  db {TREVOR_PAL2}, {TREVOR_PAL3}
org $8C45                       ; suppress vanilla Dive stage-select overlay (idx 5 -> $94B6=$FF)
  db $B6
org $8C4D
  db $94
org $94EA                       ; intro text entry 17 lo -> $8B90 ("TREVOR BELMONT")
  db $90
org $9502                       ; intro text entry 17 hi
  db $8B
org $8B90                       ; MM4's portrait overlay of Toad Man (nothing points at it: Misery's is at $94A2), 41 bytes
  ; MM4 boss intro text: [PPU hi, lo, letters..., $FF] (A=$80..Z=$99, space=$9A)
  db $22, $49, $93,$91,$84,$95,$8E,$91,$9A,$81,$84,$8B,$8C,$8E,$8D,$93,$FF
  warnpc $8BB9
; Until 2026-12-26 his name was at $93CC. That is the end of the line that wipes the weapon's name, and "YOU GOT": the weapon-get screen
; showed "RUSH JETTREVOR", and the letters of the lost record went into the background's tiles while Rush came in
org $93CC
  db $9B,$9B,$9B,$9B,$9B,$9B,$9B,$9B,$FF
  db $21,$4F,$98,$8E,$94,$9A,$86,$8E,$93,$FF       ; YOU GOT
  warnpc $93E0

; --- Credits entry (bank $1B:$8D41, 38 bytes before $8D67) ---
bank $1B
org $8D41
  db $21, $D0, $0D, $93,$91,$84,$95,$8E,$91,$9A,$81,$84,$8B,$8C,$8E,$8D,$93
  db $22, $10, $05, $8A,$8E,$8D,$80,$8C,$88
  db $FF
  warnpc $8D67

; =============================================================================
; Bank $45 (after MF_EnemiesEnd): Trevor Belmont Boss AI & Sub-Weapons
; =============================================================================
bank $45
org MF_EnemiesEnd

; Per-object fields for Trevor ($83):
;   $0480,x = state (0=stand guard/decide, 1=whip windup, 2=whip strike, 3=throw sub,
;             4=jump, 5=short walk toward/away)
;   $0468,x = state timer
;   $0498,x = sub-weapon cycle counter (0=Axe, 1=Cross, 2=Holy Water)
;   $04B0,x = vy_lo
;   $04C8,x = vy_hi
;   $04E0,x = airborne throw state (0 available, 1 thrown, 2 retreat)
;   $04F8,x = intro done flag (waits for HP bar refill)

Trevor_Init:
  LDA #Trevor_Tick
  STA $0588,x
  LDA #Trevor_Tick>>8
  STA $05A0,x
  LDA #0
  STA $0480,x
  STA $0498,x
  STA $04B0,x
  STA $04C8,x
  STA $04E0,x
  STA $04F8,x
  STA $0318,x
  STA $0360,x
  LDA #24
  STA $0468,x
  LDA #{TR_FLOOR_Y}
  STA $0378,x
  JSR MF_FacePlayer
  LDA #{TR_A_STAND}
  JMP $F446

Trevor_Tick:
  ; Wait for MM4's boss HP bar fill ($BF & $1F == QBOSS_MAX)
  LDA $04F8,x
  BNE .active
  LDA $BF
  AND #$1F
  CMP #{QBOSS_MAX}
  BEQ +
  RTS
+
  INC $04F8,x
  LDA #$CB                      ; shootable ($40) + hurts player ($80) + 18x24 hitbox ($0B)
  STA $0408,x
  LDA #18
  STA $0468,x
  LDA #{TR_A_STAND}
  JSR MF_SetAnim
  RTS

.active:
  LDA $0480,x
  CMP #2                        ; let an extended whip finish
  BEQ .resume
  CMP #4                        ; finish the current jump
  BEQ .resume
  LDA $0330
  CMP #{TR_LEFT_EDGE}
  BCS .right_edge
  LDA $0330,x
  CMP #{TR_LEFT_LANE}
  BCS .resume
  LDA #{TR_HOP_RIGHT}
  JMP Trevor_Jump
.right_edge:
  CMP #{TR_RIGHT_EDGE}
  BCC .resume
  LDA $0330,x
  CMP #{TR_RIGHT_LANE}
  BCC .resume
  LDA #{TR_HOP_LEFT}
  JMP Trevor_Jump
.resume:
  LDA $0480,x
  BEQ .st_walk
  CMP #1
  BNE +
  JMP .st_windup
+
  CMP #2
  BNE +
  JMP .st_whip
+
  CMP #3
  BNE +
  JMP .st_throw
+
  CMP #5
  BNE +
  JMP .st_stride
+
  JMP .st_jump

; --- State 0: stand guard facing Mega Man; when the timer runs out, pick a move ---
; (Claude, 2026-12-19, user: "he just keeps pursuing the player". CV3 has no Trevor fight,
; so this is a duel built from his CV3 moves: he keeps his distance, whips at chain range,
; answers jumps with the axe, zones with cross/holy water, backs off or leaps away when
; crowded, leaps over Mega Man when cornered, and only closes in in short bursts.)
.st_walk:
  JSR MF_FacePlayer
  LDA #{TR_A_STAND}
  JSR MF_SetAnim
  DEC $0468,x
  BNE .wret
  JMP Trevor_Decide
.wret:
  RTS

; --- State 5: a short walk (velocity set by Trevor_Walk), still facing Mega Man ---
.st_stride:
  JSR MF_FacePlayer
  JSR MF_MoveX
  JSR Trevor_ClampX
  LDA #{TR_A_WALK}
  JSR MF_SetAnim
  DEC $0468,x
  BNE +
  JMP Trevor_ToWalk
+
  JSR MF_DistX                  ; Mega Man within chain range: whip at once
  CMP #48
  BCS +
  JMP Trevor_Whip
+
  RTS

; --- State 1: Vampire Killer Whip Windup ---
.st_windup:
  DEC $0468,x
  BNE .wret
  LDA #2
  STA $0480,x
  LDA #9                        ; CV3: the whip is out 9 frames (after 5 + 7 of wind-up)
  STA $0468,x
  LDA #{TR_A_WHIP}
  JSR MF_SetAnim
  JSR Trevor_SpawnWhip
  RTS

; --- State 2: Vampire Killer Whip Strike ---
.st_whip:
  DEC $0468,x
  BNE .wret
  JMP Trevor_ToWalk

; --- State 3: Sub-weapon Throw recovery ---
.st_throw:
  DEC $0468,x
  BNE +
  JMP Trevor_ToWalk
+
  LDA $0468,x                   ; CV3's throw is the whip's body motion (5/7/9 frames):
  CMP #9                        ; the sub-weapon leaves as the arm comes forward
  BNE .wret
  JMP Trevor_ThrowSub

; --- State 4: Acrobatic Jump (Phase 2 throws sub-weapon at apex!) ---
.st_jump:
  JSR MF_MoveX
  JSR Trevor_ClampX
  LDA $04E0,x
  CMP #2                        ; corner retreat: stop horizontal travel at center
  BNE .jump_y
  LDA $0330,x
  CMP #$80
  LDA $03C0,x
  BEQ .jump_y
  BPL .rightbound
  BCS .jump_y
  BCC .centered
.rightbound:
  BCC .jump_y
.centered:
  LDA #$80
  STA $0330,x
  LDA #0
  STA $03A8,x
  STA $03C0,x
.jump_y:
  JSR MF_MoveY
  ; Gravity +$0028/frame
  LDA $04B0,x
  CLC
  ADC #$28
  STA $04B0,x
  LDA $04C8,x
  ADC #$00
  STA $04C8,x
  ; Phase 2: throw sub-weapon once near apex (vy crosses >= 0)
  BMI .chk_land
  LDA $0450,x
  CMP #{TR_HALF}
  BCS .chk_land
  LDA $04E0,x
  BNE .chk_land
  INC $04E0,x
  JSR MF_FacePlayer
  JSR Trevor_ThrowSub
.chk_land:
  LDA $0378,x
  CMP #{TR_FLOOR_Y}
  BCC .jret
  LDA #{TR_FLOOR_Y}
  STA $0378,x
  LDA #0
  STA $04B0,x
  STA $04C8,x
  JMP Trevor_ToWalk
.jret:
  RTS

Trevor_Decide:
  JSR MF_DistX
  STA $00
  ; cornered (within 48 px of a wall) with Mega Man close: leap over him
  CMP #48
  BCS .not_cornered
  LDA $0330,x
  CMP #$38
  BCC .over
  CMP #$C8
  BCC .not_cornered
.over:
  LDA #0
  JMP Trevor_Jump
.not_cornered:
  JSR Trevor_Rand
  STA $01
  LDA $00
  CMP #32
  BCS .d_mid
  ; too close: leap back / back off / whip
  LDA $01
  AND #$03
  CMP #2
  BCC .leap_back
  BEQ .whip
  LDA #1
  LDY #24
  JMP Trevor_Walk
.leap_back:
  LDA #1
  JMP Trevor_Jump
.d_mid:
  CMP #64
  BCS .d_far
  ; chain range: whip, or axe if Mega Man is above; sometimes back off
  LDA $01
  AND #$03
  CMP #3
  BNE +
  LDA #1
  LDY #20
  JMP Trevor_Walk
+
  JSR Trevor_MegaAbove
  BCC .whip
  LDA #0
  JMP Trevor_Throw
.whip:
  JMP Trevor_Whip
.d_far:
  CMP #120
  BCS .d_long
  ; mid range: cross / axe / holy water, or close in a little
  LDA $01
  AND #$03
  BNE +
  LDA #0
  LDY #24
  JMP Trevor_Walk
+
  CMP #1
  BEQ .cross
  CMP #2
  BEQ +
  LDA #0                        ; axe
  JMP Trevor_Throw
+
  JSR Trevor_MegaAbove
  LDA #2                        ; holy water on the ground, axe at a jumper
  BCC +
  LDA #0
+
  JMP Trevor_Throw
.cross:
  LDA #1
  JMP Trevor_Throw
.d_long:
  ; long range: the cross (it comes back), or walk in
  LDA $01
  AND #$01
  BEQ .cross
  LDA #0
  LDY #32
  JMP Trevor_Walk

; A = 0 toward / 1 away from Mega Man, Y = frames
Trevor_Walk:
  STA $02
  TYA
  STA $0468,x
  LDA #5
  STA $0480,x
  JSR MF_FacePlayer
  LDA $0528,x
  AND #$40                      ; facing right
  LDY $02
  BEQ +
  EOR #$40                      ; away: the other way
+
  TAY                           ; Y = $40: right
  LDA $02
  BNE .slow
  LDA $0450,x                   ; toward: 1.0 px/f, 1.5 in phase 2
  CMP #{TR_HALF}
  BCC .fast
  LDA #$00
  STA $03A8,x
  LDA #$01
  BNE .dir
.fast:
  LDA #$80
  STA $03A8,x
  LDA #$01
  BNE .dir
.slow:
  LDA #$C0                      ; away: 0.75 px/f
  STA $03A8,x
  LDA #$00
.dir:
  STA $03C0,x
  CPY #$40
  BEQ +
  LDA #0                        ; left: negate the 16-bit speed
  SEC
  SBC $03A8,x
  STA $03A8,x
  LDA #0
  SBC $03C0,x
  STA $03C0,x
+
  LDA #{TR_A_WALK}
  JMP MF_SetAnim

Trevor_Whip:
  JSR MF_FacePlayer
  LDA #1
  STA $0480,x
  LDA #12
  STA $0468,x
  LDA #{TR_A_WIND}
  JMP MF_SetAnim

; A = 0 axe / 1 cross / 2 holy water
Trevor_Throw:
  STA $0498,x
  JSR MF_FacePlayer
  LDA #3
  STA $0480,x
  LDA #21                       ; ThrowSub at 9 frames left (.st_throw)
  STA $0468,x
  LDA #{TR_A_THROW}
  JMP MF_SetAnim

; A = 0: leap toward Mega Man, 1: leap away, 2/3: retreat toward mid-arena
Trevor_Jump:
  STA $02
  JSR MF_FacePlayer
  LDA #4
  STA $0480,x
  LDA #0
  STA $04E0,x                   ; air-throw not yet used
  STA $04B0,x
  LDA #$FC                      ; vy = -$0400
  STA $04C8,x
  LDY $02
  CPY #{TR_HOP_LEFT}
  BCC .aim
  LDA #0
  STA $03A8,x
  LDA #2                        ; retreat marker also suppresses the apex throw
  STA $04E0,x
  LDA #$FE
  CPY #{TR_HOP_RIGHT}
  BCC +
  LDA #$02
+
  STA $03C0,x
  JMP .ja
.aim:
  LDA $0528,x                   ; facing right?
  AND #$40
  LDY $02
  BEQ +
  EOR #$40
+
  BNE .jr
  LDA #$C0                      ; -$0140 (over him: -$0200 to clear Mega Man)
  LDY $02
  BNE +
  LDA #$00
+
  STA $03A8,x
  LDA #$FE
  STA $03C0,x
  JMP .ja
.jr:
  LDA #$40
  LDY $02
  BNE +
  LDA #$00
+
  STA $03A8,x
  LDA #$01
  LDY $02
  BNE +
  LDA #$02
+
  STA $03C0,x
.ja:
  LDA #{TR_A_JUMP}
  JMP MF_SetAnim

; C set: Mega Man is more than 24 px above Trevor (jumping at him)
Trevor_MegaAbove:
  LDA $0378,x
  SEC
  SBC #24
  BCC +
  CMP $0378
  RTS
+
  CLC
  RTS

Trevor_Rand:
  LDA $E6
  ASL
  ASL
  CLC
  ADC $E6
  CLC
  ADC #$1B
  EOR $E4
  STA $E6
  RTS

Trevor_ToWalk:
  LDA #0
  STA $0480,x
  LDA #30                       ; Phase 1: stands guard 30 frames between moves
  LDY $0450,x
  CPY #{TR_HALF}
  BCS +
  LDA #16                       ; Phase 2: 16
+
  STA $0468,x
  LDA #{TR_A_STAND}
  JSR MF_SetAnim
  RTS

; Keep Trevor inside arena walls ($22..$DE)
Trevor_ClampX:
  LDA $0330,x
  CMP #$22
  BCS +
  LDA #$22
  STA $0330,x
  RTS
+
  CMP #$DE
  BCC +
  LDA #$DE
  STA $0330,x
+
  RTS

; --- Spawn Vampire Killer extended Morning Star hitbox ($87, subkind 0) ---
Trevor_SpawnWhip:
  JSR $FB6C
  BCC +
  RTS
+
  LDA #{TR_SUB_TYPE}
  STA $0300,y
  LDA #{TR_A_WHIPEX}             ; a transparent tile: Trevor's own frame draws the whip
  JSR $F452
  ; the morning star ($32: 40 px, 16-56 px in front, y - 8..y) has its middle 36 px out
  LDA $0378,y
  SEC
  SBC #4
  STA $0378,y
  LDA $0528,x
  AND #$40
  BNE .whr
  LDA $0330,y
  SEC
  SBC #36
  STA $0330,y
  JMP .whset
.whr:
  LDA $0330,y
  CLC
  ADC #36
  STA $0330,y
.whset:
  LDA #$90                      ; hurts Mega Man; box $10: 24 px either way of the middle
  STA $0408,y
  LDA #0
  STA $0480,y                   ; subkind 0 = whip hitbox
  LDA #9                        ; out 9 frames, as the whip
  STA $0468,y
  LDA #TrevorSub_Tick
  STA $0588,y
  LDA #TrevorSub_Tick>>8
  STA $05A0,y
  RTS

; --- Throw CV3 Sub-Weapon (cycles Axe -> Cross -> Holy Water) ---
Trevor_ThrowSub:
  JSR $FB6C
  BCC +
  RTS
+
  LDA #{TR_SUB_TYPE}
  STA $0300,y
  LDA $0498,x
  INC $0498,x
  CMP #2
  BCC +
  LDA #0
  STA $0498,x
  LDA #2
+
  ; A = 0 (Axe), 1 (Cross), 2 (Holy Water)
  PHA
  BEQ .sp_axe
  CMP #1
  BEQ .sp_cross
  ; Holy Water
  LDA #{TR_A_HW}
  JMP .sp_common
.sp_axe:
  LDA #{TR_A_AXE}
  JMP .sp_common
.sp_cross:
  LDA #{TR_A_CROSS}
.sp_common:
  JSR $F452
  LDA $0378,y
  SEC
  SBC #8
  STA $0378,y
  LDA #$8F                      ; hurts player, not shootable, small box
  STA $0408,y
  LDA #0
  STA $0318,y
  STA $0360,y
  LDA #TrevorSub_Tick
  STA $0588,y
  LDA #TrevorSub_Tick>>8
  STA $05A0,y
  PLA
  CLC
  ADC #1                        ; subkind: 1=Axe, 2=Cross, 3=Holy Water
  STA $0480,y
  CMP #1
  BEQ .init_axe
  CMP #2
  BEQ .init_cross
  ; --- Init Holy Water (exact CV3 toss: vx=+/-$0140, vy=-$0200) ---
  LDA $0528,x
  AND #$40
  BNE .hwr
  LDA #$C0
  STA $03A8,y
  LDA #$FE
  STA $03C0,y
  JMP .hwy
.hwr:
  LDA #$40
  STA $03A8,y
  LDA #$01
  STA $03C0,y
.hwy:
  LDA #$00
  STA $04B0,y
  LDA #$FE                      ; -$0200
  STA $04C8,y
  RTS

.init_axe:
  ; --- Init Axe (exact CV3 high arc: vx=+/-$0140, vy=-$0440) ---
  LDA $0528,x
  AND #$40
  BNE .axr
  LDA #$C0
  STA $03A8,y
  LDA #$FE
  STA $03C0,y
  JMP .axy
.axr:
  LDA #$40
  STA $03A8,y
  LDA #$01
  STA $03C0,y
.axy:
  LDA #$C0
  STA $04B0,y
  LDA #$FB                      ; -$0440 = $FBC0
  STA $04C8,y
  RTS

.init_cross:
  ; --- Init Cross / Boomerang (exact CV3: vx=+/-$0240, decel $000C -> reverses!) ---
  LDA #90                       ; lifetime safety cap
  STA $0468,y
  LDA $0528,x
  AND #$40
  BNE .crr
  LDA #$C0
  STA $03A8,y
  LDA #$FD                      ; -$0240 = $FDC0
  STA $03C0,y
  LDA #0                        ; dir=0 (started left -> accel right +$000C)
  STA $0498,y
  RTS
.crr:
  LDA #$40
  STA $03A8,y
  LDA #$02                      ; +$0240
  STA $03C0,y
  LDA #1                        ; dir=1 (started right -> accel left -$000C)
  STA $0498,y
  RTS

; =============================================================================
; Sub-weapon / Whip tick ($87)
; =============================================================================
TrevorSub_Init:
  LDA #$8F                      ; hurts player ($80), unshootable, small hitbox
  STA $0408,x
  LDA #TrevorSub_Tick
  STA $0588,x
  LDA #TrevorSub_Tick>>8
  STA $05A0,x
  RTS

TrevorSub_Tick:
  LDA $0480,x
  BEQ .whip
  CMP #1
  BEQ .axe
  CMP #2
  BEQ .cross
  CMP #3
  BEQ .hw
  ; Subkind 4: Holy Water Flame pillar (lingers 60 frames)
  DEC $0468,x
  BNE .ret
.kill:
  JMP Obj_Delete                ; clear the AI pointer before a death particle reuses the slot
.ret:
  RTS

.whip:
  DEC $0468,x
  BEQ .kill
  RTS

.axe:
  JSR MF_MoveX
  JSR MF_MoveY
  ; Gravity +$002C/frame
  LDA $04B0,x
  CLC
  ADC #$2C
  STA $04B0,x
  LDA $04C8,x
  ADC #$00
  STA $04C8,x
  LDA $0378,x
  CMP #$E4
  BCS .kill
  RTS

.cross:
  JSR MF_MoveX
  ; Decelerate & reverse!
  LDA $0498,x
  BNE .cr_left
  ; Started left -> add +$000C
  LDA $03A8,x
  CLC
  ADC #$0C
  STA $03A8,x
  LDA $03C0,x
  ADC #$00
  STA $03C0,x
  JMP .cr_age
.cr_left:
  ; Started right -> subtract $000C
  LDA $03A8,x
  SEC
  SBC #$0C
  STA $03A8,x
  LDA $03C0,x
  SBC #$00
  STA $03C0,x
.cr_age:
  DEC $0468,x
  BEQ .kill
  LDA $0330,x
  CMP #$0C
  BCC .kill
  CMP #$F4
  BCS .kill
  RTS

.hw:
  JSR MF_MoveX
  JSR MF_MoveY
  ; Gravity +$0030/frame
  LDA $04B0,x
  CLC
  ADC #$30
  STA $04B0,x
  LDA $04C8,x
  ADC #$00
  STA $04C8,x
  ; Ignite on arena floor ($B8)!
  LDA $0378,x
  CMP #$B8
  BCS +
  RTS
+
  LDA #$B8
  STA $0378,x
  LDA #4                        ; become Holy Water Flame!
  STA $0480,x
  LDA #60
  STA $0468,x
  LDA #{TR_A_FLAME}
  JMP MF_SetAnim

Trevor_CodeEnd:
  warnpc $A800                  ; bank $45 offset $0800 on: CB_Draw's $8000 view (madforest_cv3.asm)
