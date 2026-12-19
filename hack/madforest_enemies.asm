; Castlevania III: Mad Forest stage enemies (bank $45 $A000+).
; Uses stage-6-only map/object types:
;   $37 = Zombie       (CV3 obj $48: spd_X = $0080, gravity $0038, turns at walls)
;   $38 = Crow / Raven (CV3 obj $52: perched until dx < $68, swoops to player Y at $0140/$0100, then dashes)
;   $39 = Mad Forest Owl (CV3 obj $52/Mad Forest tree owl: perched until dx < $70, dives $0120/$0100, levels out)
;   $3A = Skeleton     (CV3 obj $4B/$4E, ai $10/$0A: paces at $0080 keeping dx ~$38-$44, throws Bone every $3A frames)
;   $45 = Spider       (CV3 obj $5D, ai $1D: drops on silk at +$0120, pauses, zips up at -$0130 to origin Y)
;   $5D = Thrown Bone  (CV3 Skeleton Bone: spd_X = $00E0, spd_Y = -$0340, gravity +$0028)
; All enemy sprites live in bank $47 (CHR in bank $48 $A000 -> PPU $1A00-$1FFF).

; Map IDs (stage 6's spawn list, $26:$B280; vanilla used them only in Dive Man's stage)
define MF_M_ZOMBIE  $37
define MF_M_SPIDER  $45
; Object types (Claude, 2026-12-19). The first version used the map IDs' numbers as types,
; but $38/$45/$5D/$83/$87 are live MM4 types: fortress map IDs $1C/$57/$6A create $45/$87/
; $5D, shared engine code creates $38 and $83 (MM4's "poof"). These are created only by map
; IDs no live stage uses ($37 <- $15, $3E <- $2E/$2F, $4E <- $36, $5F <- $45, $57 <- $3D/$BB,
; $69 <- $46/$4B) or by nothing at all ($39, $3A); none is created by code outside bank $45.
define MF_T_ZOMBIE  $37
define MF_T_CROW    $4E
define MF_T_OWL     $39
define MF_T_SKEL    $3A
define MF_T_SPIDER  $3E
define MF_T_BONE    $5F

; --- Map-spawn descriptor tables (bank $38, indexed by map ID) ---
bank $38
org $817F+{MF_M_ZOMBIE}
  db $90,$90,$90,$90            ; map $37-$3A: ordinary world objects
org $817F+{MF_M_SPIDER}
  db $90

org $820F+{MF_M_ZOMBIE}
  db {MF_T_ZOMBIE},{MF_T_CROW},{MF_T_OWL},{MF_T_SKEL}
org $820F+{MF_M_SPIDER}
  db {MF_T_SPIDER}

org $829F+{MF_M_ZOMBIE}
  db $CD,$C1,$C1,$CD            ; Zombie/Skeleton tall ($CD), Crow/Owl small ($C1)
org $829F+{MF_M_SPIDER}
  db $C1

org $832F+{MF_M_ZOMBIE}
  db {MF_A_ZOMBIE},{MF_A_CROW_P},{MF_A_OWL_P},{MF_A_SKEL_W}
org $832F+{MF_M_SPIDER}
  db {MF_A_SPIDER}

org $83BF+{MF_M_ZOMBIE}
  db 2,2,2,4                    ; HP: Zombie 2, Crow 2, Owl 2, Skeleton 4
org $83BF+{MF_M_SPIDER}
  db 2

org $844F+{MF_M_ZOMBIE}
  db 0,0,0,0
org $844F+{MF_M_SPIDER}
  db 0

; --- Runtime object tables (bank $3A, indexed by type) ---
bank $3A
org $85B3+{MF_T_ZOMBIE}
  db $45
org $8683+{MF_T_ZOMBIE}
  db MF_ZombieInit
org $8753+{MF_T_ZOMBIE}
  db MF_ZombieInit>>8
org $8413+{MF_T_ZOMBIE}
  db 2                        ; contact damage
org $84E3+{MF_T_ZOMBIE}
  db $00                        ; ordinary death
org $85B3+{MF_T_CROW}
  db $45
org $8683+{MF_T_CROW}
  db MF_CrowInit
org $8753+{MF_T_CROW}
  db MF_CrowInit>>8
org $8413+{MF_T_CROW}
  db 2                        ; contact damage
org $84E3+{MF_T_CROW}
  db $00                        ; ordinary death
org $85B3+{MF_T_OWL}
  db $45
org $8683+{MF_T_OWL}
  db MF_OwlInit
org $8753+{MF_T_OWL}
  db MF_OwlInit>>8
org $8413+{MF_T_OWL}
  db 2                        ; contact damage
org $84E3+{MF_T_OWL}
  db $00                        ; ordinary death
org $85B3+{MF_T_SKEL}
  db $45
org $8683+{MF_T_SKEL}
  db MF_SkelInit
org $8753+{MF_T_SKEL}
  db MF_SkelInit>>8
org $8413+{MF_T_SKEL}
  db 3                        ; contact damage
org $84E3+{MF_T_SKEL}
  db $00                        ; ordinary death
org $85B3+{MF_T_SPIDER}
  db $45
org $8683+{MF_T_SPIDER}
  db MF_SpiderInit
org $8753+{MF_T_SPIDER}
  db MF_SpiderInit>>8
org $8413+{MF_T_SPIDER}
  db 2                        ; contact damage
org $84E3+{MF_T_SPIDER}
  db $00                        ; ordinary death
org $85B3+{MF_T_BONE}
  db $45
org $8683+{MF_T_BONE}
  db MF_BoneInit
org $8753+{MF_T_BONE}
  db MF_BoneInit>>8
org $8413+{MF_T_BONE}
  db 2                        ; contact damage
org $84E3+{MF_T_BONE}
  db $00                        ; ordinary death

; --- Sprite bank table (bank $3F: $DFFA + type) ---
bank $3F
org $DFFA+{MF_T_ZOMBIE}
  db {MF_SPR_BANK}
org $DFFA+{MF_T_CROW}
  db {MF_SPR_BANK}
org $DFFA+{MF_T_OWL}
  db {MF_SPR_BANK}
org $DFFA+{MF_T_SKEL}
  db {MF_SPR_BANK}
org $DFFA+{MF_T_SPIDER}
  db {MF_SPR_BANK}
org $DFFA+{MF_T_BONE}
  db {MF_SPR_BANK}

; --- Weapon damage: one table per weapon ($A0), bank $20+$A0 at $B700+type.
;     Buster 1, Vampire Killer 3, the other live weapons 2, Rush 0, cut weapons 1.
bank $20
org $B700+{MF_T_ZOMBIE}
  db 1
org $B700+{MF_T_CROW}
  db 1
org $B700+{MF_T_OWL}
  db 1
org $B700+{MF_T_SKEL}
  db 1
org $B700+{MF_T_SPIDER}
  db 1
org $B700+{MF_T_BONE}
  db 0
bank $21
org $B700+{MF_T_ZOMBIE}
  db 0
org $B700+{MF_T_CROW}
  db 0
org $B700+{MF_T_OWL}
  db 0
org $B700+{MF_T_SKEL}
  db 0
org $B700+{MF_T_SPIDER}
  db 0
org $B700+{MF_T_BONE}
  db 0
bank $22
org $B700+{MF_T_ZOMBIE}
  db 0
org $B700+{MF_T_CROW}
  db 0
org $B700+{MF_T_OWL}
  db 0
org $B700+{MF_T_SKEL}
  db 0
org $B700+{MF_T_SPIDER}
  db 0
org $B700+{MF_T_BONE}
  db 0
bank $23
org $B700+{MF_T_ZOMBIE}
  db 0
org $B700+{MF_T_CROW}
  db 0
org $B700+{MF_T_OWL}
  db 0
org $B700+{MF_T_SKEL}
  db 0
org $B700+{MF_T_SPIDER}
  db 0
org $B700+{MF_T_BONE}
  db 0
bank $24
org $B700+{MF_T_ZOMBIE}
  db 2
org $B700+{MF_T_CROW}
  db 2
org $B700+{MF_T_OWL}
  db 2
org $B700+{MF_T_SKEL}
  db 2
org $B700+{MF_T_SPIDER}
  db 2
org $B700+{MF_T_BONE}
  db 0
bank $25
org $B700+{MF_T_ZOMBIE}
  db 1
org $B700+{MF_T_CROW}
  db 1
org $B700+{MF_T_OWL}
  db 1
org $B700+{MF_T_SKEL}
  db 1
org $B700+{MF_T_SPIDER}
  db 1
org $B700+{MF_T_BONE}
  db 0
bank $26
org $B700+{MF_T_ZOMBIE}
  db 1
org $B700+{MF_T_CROW}
  db 1
org $B700+{MF_T_OWL}
  db 1
org $B700+{MF_T_SKEL}
  db 1
org $B700+{MF_T_SPIDER}
  db 1
org $B700+{MF_T_BONE}
  db 0
bank $27
org $B700+{MF_T_ZOMBIE}
  db 3
org $B700+{MF_T_CROW}
  db 3
org $B700+{MF_T_OWL}
  db 3
org $B700+{MF_T_SKEL}
  db 3
org $B700+{MF_T_SPIDER}
  db 3
org $B700+{MF_T_BONE}
  db 0
bank $28
org $B700+{MF_T_ZOMBIE}
  db 1
org $B700+{MF_T_CROW}
  db 1
org $B700+{MF_T_OWL}
  db 1
org $B700+{MF_T_SKEL}
  db 1
org $B700+{MF_T_SPIDER}
  db 1
org $B700+{MF_T_BONE}
  db 0
bank $29
org $B700+{MF_T_ZOMBIE}
  db 2
org $B700+{MF_T_CROW}
  db 2
org $B700+{MF_T_OWL}
  db 2
org $B700+{MF_T_SKEL}
  db 2
org $B700+{MF_T_SPIDER}
  db 2
org $B700+{MF_T_BONE}
  db 0
bank $2A
org $B700+{MF_T_ZOMBIE}
  db 1
org $B700+{MF_T_CROW}
  db 1
org $B700+{MF_T_OWL}
  db 1
org $B700+{MF_T_SKEL}
  db 1
org $B700+{MF_T_SPIDER}
  db 1
org $B700+{MF_T_BONE}
  db 0
bank $2B
org $B700+{MF_T_ZOMBIE}
  db 2
org $B700+{MF_T_CROW}
  db 2
org $B700+{MF_T_OWL}
  db 2
org $B700+{MF_T_SKEL}
  db 2
org $B700+{MF_T_SPIDER}
  db 2
org $B700+{MF_T_BONE}
  db 0
bank $2C
org $B700+{MF_T_ZOMBIE}
  db 1
org $B700+{MF_T_CROW}
  db 1
org $B700+{MF_T_OWL}
  db 1
org $B700+{MF_T_SKEL}
  db 1
org $B700+{MF_T_SPIDER}
  db 1
org $B700+{MF_T_BONE}
  db 0
bank $2D
org $B700+{MF_T_ZOMBIE}
  db 2
org $B700+{MF_T_CROW}
  db 2
org $B700+{MF_T_OWL}
  db 2
org $B700+{MF_T_SKEL}
  db 2
org $B700+{MF_T_SPIDER}
  db 2
org $B700+{MF_T_BONE}
  db 0
; ============================================================================
; Bank $45: Exact Castlevania III Mad Forest Enemy AI (60 Hz NTSC)
; ============================================================================
bank $45
org $A000

; --- Shared helpers ---
; Set animation A if changed (resets frame/timer)
MF_SetAnim:
  CMP $0558,x
  BEQ .same
  STA $0558,x
  LDA #0
  STA $0570,x
  STA $0540,x
.same:
  RTS

; Face player: sets $0528 bit 6 ($40 = facing right), MM4's facing bit (was $0390 = Y screen)
MF_FacePlayer:
  LDA $0348,x                   ; compare screen page first
  CMP $0348
  BCC .right
  BNE .left
  LDA $0330,x
  CMP $0330
  BCC .right
.left:
  LDA $0528,x
  AND #$BF
  STA $0528,x
  RTS
.right:
  LDA $0528,x
  ORA #$40
  STA $0528,x
  RTS

; Horizontal distance to player -> A ($FF if different screen / > 255)
MF_DistX:
  LDA $0330,x
  SEC
  SBC $0330
  TAY
  LDA $0348,x
  SBC $0348
  BEQ .pos
  CMP #$FF
  BEQ .neg
  LDA #$FF
  RTS
.neg:
  TYA
  EOR #$FF
  CLC
  ADC #1
  RTS
.pos:
  TYA
  RTS

; Move X by signed 16-bit speed ($03C0,x = hi, $03A8,x = lo) using $0318,x sub-pixel
; (used by flying enemies Crow/Owl and Bone projectile)
MF_MoveX:
  LDA $0318,x
  CLC
  ADC $03A8,x
  STA $0318,x
  LDA $03C0,x
  BPL .pos
  LDA $0330,x
  ADC $03C0,x
  STA $0330,x
  BCS +
  DEC $0348,x
+
  RTS
.pos:
  LDA $0330,x
  ADC $03C0,x
  STA $0330,x
  BCC +
  INC $0348,x
+
  RTS

; Move Y by signed 16-bit speed ($04B0,x = vy_lo, $04C8,x = vy_hi, $0360,x = y_sub)
MF_MoveY:
  LDA $0360,x
  CLC
  ADC $04B0,x
  STA $0360,x
  LDA $0378,x
  ADC $04C8,x
  STA $0378,x
  RTS

; Native MM4 floor+wall step for ground enemies ($03A8=vx_lo, $03C0=vx_hi, $03D8=vy_lo, $03F0=vy_hi)
; Outputs: $04F8,x = on_floor (1/0), $04E0,x = hit_wall (1/0)
MF_GroundMove:
  LDA $99
  PHA
  LDA #0
  STA $99
  LDY #$0A                      ; tall 32px body box (Zombie / Skeleton)
  JSR $F0F8                     ; gravity + Y move + floor snap -> Carry=on floor
  LDA #0
  ADC #0
  STA $04F8,x
  LDY #$22
  JSR $F3ED                     ; X move + wall check -> Carry=hit wall
  LDA #0
  ADC #0
  STA $04E0,x
  PLA
  STA $99
  RTS

; ============================================================================
; 1. ZOMBIE ($37) - Exact CV3 AI: spd_X = $0080 (0.5 px/f), gravity, turns at walls
; ============================================================================
MF_ZombieInit:
  LDA #MF_ZombieTick
  STA $0588,x
  LDA #MF_ZombieTick>>8
  STA $05A0,x
  LDA #0
  STA $0480,x
  STA $03C0,x
  STA $03D8,x
  STA $03F0,x
  STA $0318,x
  STA $0360,x
  LDA #$80                      ; CV3 Zombie speed: 0.5 px/frame ($03A8 = $80, $03C0 = 0)
  STA $03A8,x
  JSR $F4DC                     ; face player
  JSR $F4F6
  LDA #{MF_A_ZOMBIE}
  JMP $F446

MF_ZombieTick:
  LDA #$80                      ; 0.5 px/frame
  STA $03A8,x
  LDA #0
  STA $03C0,x
  JSR MF_GroundMove
  ; Turn around if hitting a solid wall
  LDA $04E0,x
  BEQ +
  JSR $F6AB                     ; flip facing
+
  RTS

; ============================================================================
; 2. CROW / RAVEN ($38) - Exact CV3 AI: perched until dx < $68, swoops $0140/$0100
; ============================================================================
MF_CrowInit:
  LDA #MF_CrowTick
  STA $0588,x
  LDA #MF_CrowTick>>8
  STA $05A0,x
  LDA #0
  STA $0480,x                   ; state: 0=perch, 1=swoop to player Y, 2=dash level
  STA $04B0,x
  STA $04C8,x
  STA $0318,x
  STA $0360,x
  STA $03A8,x
  STA $03C0,x
  JSR MF_FacePlayer
  LDA #{MF_A_CROW_P}
  JMP $F446

MF_CrowTick:
  LDA $0480,x
  BEQ .perch
  CMP #1
  BEQ .swoop
  ; State 2: level dash across at $0140
  JSR MF_MoveX
  RTS
.perch:
  JSR MF_FacePlayer
  JSR MF_DistX
  CMP #$68
  BCS .pret
  ; Launch!
  INC $0480,x
  LDA #{MF_A_CROW_F}
  JSR MF_SetAnim
  ; Set horizontal speed +/- $0140 ($03A8=lo, $03C0=hi)
  LDA $0528,x
  AND #$40
  BNE .cr
  LDA #$C0
  STA $03A8,x
  LDA #$FE
  STA $03C0,x
  JMP .cy
.cr:
  LDA #$40
  STA $03A8,x
  LDA #$01
  STA $03C0,x
.cy:
  ; Swoop vertically toward player Y at +/- $0100
  LDA $0378,x
  CMP $0378
  BCC .cdown
  LDA #$00
  STA $04B0,x
  LDA #$FF
  STA $04C8,x
  RTS
.cdown:
  LDA #$00
  STA $04B0,x
  LDA #$01
  STA $04C8,x
.pret:
  RTS
.swoop:
  JSR MF_MoveX
  JSR MF_MoveY
  ; Level out once within 8 px of player Y
  LDA $0378,x
  SEC
  SBC $0378
  BPL +
  EOR #$FF
  CLC
  ADC #1
+
  CMP #8
  BCS .sret
  INC $0480,x
  LDA #0
  STA $04B0,x
  STA $04C8,x
.sret:
  RTS

; ============================================================================
; 3. MAD FOREST OWL ($39) - Exact CV3 Mad Forest Owl: perch -> swoop $0120/$0100 -> dash
; ============================================================================
MF_OwlInit:
  LDA #MF_OwlTick
  STA $0588,x
  LDA #MF_OwlTick>>8
  STA $05A0,x
  LDA #0
  STA $0480,x                   ; 0=perch, 1=swoop, 2=level dash
  STA $04B0,x
  STA $04C8,x
  STA $0318,x
  STA $0360,x
  STA $03A8,x
  STA $03C0,x
  JSR MF_FacePlayer
  LDA #{MF_A_OWL_P}
  JMP $F446

MF_OwlTick:
  LDA $0480,x
  BEQ .perch
  CMP #1
  BEQ .swoop
  JSR MF_MoveX
  RTS
.perch:
  JSR MF_FacePlayer
  JSR MF_DistX
  CMP #$70
  BCS .oret
  INC $0480,x
  LDA #{MF_A_OWL_S}
  JSR MF_SetAnim
  ; Horizontal speed +/- $0120 ($03A8=lo, $03C0=hi)
  LDA $0528,x
  AND #$40
  BNE .or
  LDA #$E0
  STA $03A8,x
  LDA #$FE
  STA $03C0,x
  JMP .oy
.or:
  LDA #$20
  STA $03A8,x
  LDA #$01
  STA $03C0,x
.oy:
  ; Swoop down at +$0100 (or up if below player)
  LDA $0378,x
  CMP $0378
  BCC .odown
  LDA #$00
  STA $04B0,x
  LDA #$FF
  STA $04C8,x
  RTS
.odown:
  LDA #$00
  STA $04B0,x
  LDA #$01
  STA $04C8,x
.oret:
  RTS
.swoop:
  JSR MF_MoveX
  JSR MF_MoveY
  LDA $0378,x
  SEC
  SBC $0378
  BPL +
  EOR #$FF
  CLC
  ADC #1
+
  CMP #10
  BCS .osret
  INC $0480,x
  LDA #0
  STA $04B0,x
  STA $04C8,x
.osret:
  RTS

; ============================================================================
; 4. SKELETON ($3A) - Exact CV3 Bone-Thrower AI (con_ai_script_10 / 0A)
;    Maintains spacing ($34..$48) at spd_X = $0080, throws Bone ($5D) every $3A frames
; ============================================================================
MF_SkelInit:
  LDA #MF_SkelTick
  STA $0588,x
  LDA #MF_SkelTick>>8
  STA $05A0,x
  LDA #0
  STA $0480,x                   ; 0=pace, 1=throw windup
  STA $03C0,x
  STA $03D8,x
  STA $03F0,x
  STA $0318,x
  STA $0360,x
  LDA #$3A                      ; exact CV3 bone-throw timer ($3A = 58 frames)
  STA $0468,x
  LDA #$80                      ; 0.5 px/frame
  STA $03A8,x
  JSR $F4DC
  JSR $F4F6
  LDA #{MF_A_SKEL_W}
  JMP $F446

MF_SkelTick:
  LDA $0480,x
  BNE .throwing

  ; State 0: pace to maintain CV3 spacing ($34..$48) at spd_X = $0080
  JSR $F4DC                     ; face player
  JSR $F4F6
  JSR MF_DistX
  CMP #$48
  BCS .approach
  CMP #$34
  BCC .retreat
  ; Inside sweet spot: stand still
  LDA #0
  STA $03A8,x
  STA $03C0,x
  JMP .domove
.retreat:
  JSR $F6AB                     ; step away from player
.approach:
  LDA #$80                      ; exact CV3 0.5 px/f
  STA $03A8,x
  LDA #0
  STA $03C0,x
.domove:
  JSR MF_GroundMove
  ; Re-face player visually after moving
  JSR $F4DC
  JSR $F4F6

  DEC $0468,x
  BNE .sret
  ; Enter throw state!
  LDA #1
  STA $0480,x
  LDA #14
  STA $0468,x
  LDA #{MF_A_SKEL_T}
  JSR MF_SetAnim
  JSR MF_SpawnBone
.sret:
  RTS

.throwing:
  LDA #0
  STA $03A8,x
  STA $03C0,x
  JSR MF_GroundMove
  DEC $0468,x
  BNE .sret
  LDA #0
  STA $0480,x
  LDA #$3A                      ; reset CV3 throw cooldown
  STA $0468,x
  LDA #{MF_A_SKEL_W}
  JSR MF_SetAnim
  RTS

; Spawn spinning Bone ($5D) at skeleton's hand
MF_SpawnBone:
  JSR $FB6C                     ; MM4 native free slot -> Y (Carry=1 if none)
  BCC +
  RTS
+
  LDA #{MF_T_BONE}
  STA $0300,y
  LDA #{MF_A_BONE}
  JSR $F452                     ; copy position & facing from X to Y, set anim
  LDA $0378,y
  SEC
  SBC #8
  STA $0378,y
  LDA #$8F                      ; hurts player, not shootable, small box
  STA $0408,y
  LDA #0
  STA $0318,y
  STA $0360,y
  ; Init bone AI directly so it moves on next frame
  LDA #MF_BoneTick
  STA $0588,y
  LDA #MF_BoneTick>>8
  STA $05A0,y
  ; Exact CV3 Bone velocity: spd_X = +/- $00E0 ($03A8=lo, $03C0=hi), spd_Y = -$0340
  LDA $0528,x
  AND #$40
  BNE .br
  LDA #$20
  STA $03A8,y
  LDA #$FF
  STA $03C0,y
  JMP .by
.br:
  LDA #$E0
  STA $03A8,y
  LDA #$00
  STA $03C0,y
.by:
  LDA #$C0
  STA $04B0,y
  LDA #$FC                      ; -$0340 = $FCC0
  STA $04C8,y
  RTS

; ============================================================================
; 5. SPIDER ($45) - Exact CV3 AI (con_ai_script_1D: subscr 50/51)
;    Drops on silk at +$0120 for $44 frames, pauses, zips up at -$0130 ($FED0) to origin Y
; ============================================================================
MF_SpiderInit:
  LDA #MF_SpiderTick
  STA $0588,x
  LDA #MF_SpiderTick>>8
  STA $05A0,x
  LDA #0
  STA $0480,x                   ; 0=wait at top, 1=drop, 2=pause bottom, 3=rise
  STA $0318,x
  STA $0360,x
  STA $03A8,x
  STA $03C0,x
  LDA $0378,x
  STA $0498,x                   ; remember ceiling/origin Y
  LDA #20
  STA $0468,x
  LDA #{MF_A_SPIDER}
  JMP $F446

MF_SpiderTick:
  LDA $0480,x
  BEQ .wait_top
  CMP #1
  BEQ .drop
  CMP #2
  BEQ .wait_bot
  ; State 3: rise at exact CV3 -$0130 ($FED0) until origin Y
  LDA #$D0
  STA $04B0,x
  LDA #$FE
  STA $04C8,x
  JSR MF_MoveY
  LDA $0378,x
  CMP $0498,x
  BEQ .at_top
  BCS .spret
.at_top:
  LDA $0498,x
  STA $0378,x
  LDA #0
  STA $0480,x
  LDA #28
  STA $0468,x
.spret:
  RTS

.wait_top:
  DEC $0468,x
  BNE .spret
  LDA #1
  STA $0480,x
  LDA #$44                      ; CV3 drop timer (~$44 frames = ~76px drop)
  STA $0468,x
  RTS

.drop:
  ; Exact CV3 drop speed: +$0120
  LDA #$20
  STA $04B0,x
  LDA #$01
  STA $04C8,x
  JSR MF_MoveY
  LDA $0378,x
  CMP #$AC                      ; stop above floor
  BCS .hit_bot
  DEC $0468,x
  BNE .spret
.hit_bot:
  LDA #2
  STA $0480,x
  LDA #18
  STA $0468,x
  RTS

.wait_bot:
  DEC $0468,x
  BNE .spret
  LDA #3
  STA $0480,x
  RTS

; ============================================================================
; 6. SKELETON THROWN BONE ($5D) - Exact CV3 parabolic arc (+$0028 gravity)
; ============================================================================
MF_BoneInit:
  LDA #MF_BoneTick
  STA $0588,x
  LDA #MF_BoneTick>>8
  STA $05A0,x
  RTS

MF_BoneTick:
  JSR MF_MoveX
  JSR MF_MoveY
  ; Gravity +$0028/frame
  LDA $04B0,x
  CLC
  ADC #$28
  STA $04B0,x
  LDA $04C8,x
  ADC #$00
  STA $04C8,x
  ; Despawn if off bottom
  LDA $0378,x
  CMP #$EC
  BCC +
  LDA #0
  STA $0300,x
+
  RTS

MF_EnemiesEnd:
