; Shovel Knight AI prototype: native Drill slot, HP, damage and defeat pipeline.
; Approved source art is streamed atomically through two boss-only pose buffers.
; Local state lives in this boss object's unused fields, never song battery RAM.
; $0480 state, $0468 timer, $0498 locked X, $04B0 arena ground Y,
; $04C8 remaining bounce, $04F8 intro-ready. Flat, unchanged Drill boss arena.
define SK_REQ   $60A7
define SK_DISP  $60A8
define SK_CHUNK $60A9
define SK_LOAD  $60AA
define SK_BUF   $60AB
define SK_VIEW  $60AC
define SK_CACHE $60AD
define SK_HINT  $60AE
define SK_INIT  $60AF


bank $3A
org $8631                       ; object $7E AI bank
  db $4D
org $8701                       ; initial pointer low/high tables
  db Shovel_Init
org $87D1
  db Shovel_Init>>8
org $8632
  db $4D
org $8702
  db Shovel_HitboxInit
org $87D2
  db Shovel_HitboxInit>>8
org $8492                       ; reused Drill projectile = shovel hitbox, 4 damage
  db $04

bank $4D
org $A000
Shovel_Init:
  LDA #$B8                      ; native Drill room graphics request
  STA $EF
  LDA #Shovel_Tick
  STA $0588,x
  LDA #Shovel_Tick>>8
  STA $05A0,x
  LDA $0378,x
  STA $04B0,x
  LDA #$00
  STA $0480,x
  STA $04C8,x
  STA $04F8,x
  STA $0318,x
  STA $0360,x
  LDA #60
  STA $0468,x
  JSR Shovel_Face
  LDA {SK_INIT}
  BNE .loaded
  JSR Shovel_GfxInit
.loaded:
  RTS

Shovel_GfxInit:
  LDA #1
  STA {SK_INIT}
  STA {SK_VIEW}
  LDA #$FF
  STA {SK_DISP}
  STA {SK_LOAD}
  STA {SK_CACHE}
  LDA #0
  STA {SK_REQ}
  STA {SK_HINT}
  STA {SK_CHUNK}
  RTS

Shovel_Tick:
  JSR Shovel_Shake
  JSR Shovel_SelectPose
  JSR Shovel_Gfx
  JSR Shovel_Attack
  LDA $04F8,x
  BNE .ready
  LDA $BF
  AND #$1F
  CMP #{QBOSS_MAX}
  BEQ .arm
  RTS
.arm:
  INC $04F8,x                   ; only the intro waits; damage never freezes AI
.ready:
  LDA $0480,x
  CMP #5
  BEQ .air
  LDA {SK_REQ}
  CMP {SK_DISP}
  BEQ .visible
  RTS                            ; tells count only after their pose is visible
.visible:
  LDA $0480,x
  CMP #$05
  BEQ .air
  CMP #$00
  BEQ .walk
  CMP #$08
  BEQ .dash
  JMP .timer
.air:
  JMP Shovel_Air
.walk:
  LDA $0330,x
  SEC
  SBC $0330
  BCS .distance
  EOR #$FF
  CLC
  ADC #1
.distance:
  CMP #48
  BCS .advance
  JMP Shovel_SwingTell
.advance:
  LDA #$80                      ; walk 1.5 px/f (user: faster)
  STA $03A8,x
  LDA #$01
  STA $03C0,x
  JSR Shovel_MoveX
  JMP .timer
.dash:
  LDA #$00                      ; dash 3 px/f
  STA $03A8,x
  LDA #$03
  STA $03C0,x
  JSR Shovel_MoveX
  LDA $0330,x
  CMP #24
  BEQ .wallstop
  CMP #232
  BNE .timer
.wallstop:
  JMP Shovel_DashRecover
.timer:
  DEC $0468,x
  BEQ .next
  RTS
.next:
  LDY $0480,x
  LDA Shovel_NextLo,y
  STA $00
  LDA Shovel_NextHi,y
  STA $01
  JMP ($0000)

; 0 walk -> 1 swing tell -> 2 swing -> 3 recover -> 4 drop tell -> 5 air
; -> 6 landing recovery -> 7 dash tell -> 8 dash -> 9 recover -> walk.
; 10 is the second-bounce tell; state 5 lands explicitly, never via this table.
Shovel_NextLo:
  db Shovel_SwingTell,Shovel_Swing,Shovel_SwingRecover,Shovel_DropTell,Shovel_Launch,Shovel_Land,Shovel_DashTell,Shovel_Dash,Shovel_DashRecover,Shovel_Walk,Shovel_Launch
Shovel_NextHi:
  db Shovel_SwingTell>>8,Shovel_Swing>>8,Shovel_SwingRecover>>8,Shovel_DropTell>>8,Shovel_Launch>>8,Shovel_Land>>8,Shovel_DashTell>>8,Shovel_Dash>>8,Shovel_DashRecover>>8,Shovel_Walk>>8,Shovel_Launch>>8
Shovel_SwingTell:
  JSR Shovel_Face
  LDA #1
  LDY #24
  JMP Shovel_State
Shovel_Swing:
  LDA #2
  LDY #12
  JMP Shovel_State
Shovel_SwingRecover:
  LDA #3
  LDY #30
  JMP Shovel_State
Shovel_DropTell:
  LDA #0
  STA $04C8,x
  LDA $0450,x
  CMP #16
  BCS .one
  INC $04C8,x
.one:
  JSR Shovel_Face
  LDA #4
  LDY #24
  JMP Shovel_State
Shovel_Launch:
  JSR Shovel_Face
  LDA $0330                     ; target is locked at takeoff, no descent homing
  CMP #32
  BCS .right
  LDA #32
.right:
  CMP #224
  BCC .target
  LDA #224
.target:
  STA $0498,x
  LDA #$00                      ; 5 px/f upward, gravity .25 px/f^2 (user: quicker jumps)
  STA $03D8,x
  LDA #5
  STA $03F0,x
  LDA #0
  STA $0360,x
  LDA #$00                      ; 2 px/f across
  STA $03A8,x
  LDA #2
  STA $03C0,x
  LDA #5
  STA $0480,x
  RTS
Shovel_Air:
  ; Stop horizontal travel on reaching the locked target; keep facing fixed.
  LDA $0420,x
  AND #1
  BEQ .left
  LDA $0330,x
  CMP $0498,x
  BCS .vertical
  JSR Shovel_MoveX
  JMP .vertical
.left:
  LDA $0330,x
  CMP $0498,x
  BCC .vertical
  BEQ .vertical
  JSR Shovel_MoveX
.vertical:
  LDA $03F0,x
  BPL .move
  LDA #$00                      ; fixed-speed downward shovel drop, 4 px/f
  STA $03D8,x
  LDA #$FC
  STA $03F0,x
.move:
  LDA $0360,x
  SEC
  SBC $03D8,x
  STA $0360,x
  LDA $0378,x
  SBC $03F0,x
  STA $0378,x
  LDA $03D8,x
  SEC
  SBC #$40
  STA $03D8,x
  LDA $03F0,x
  SBC #0
  STA $03F0,x
  BPL .rts
  LDA $0378,x
  CMP $04B0,x
  BCS Shovel_Land
.rts:
  RTS
Shovel_Land:
  LDA $04B0,x
  STA $0378,x
  JSR Shovel_Debris             ; the shovel hits the ground: dirt flies
  LDA #16                       ; and the screen shakes a little
  STA $04E0,x

  LDA #0
  STA $03D8,x
  STA $03F0,x
  STA $0360,x
  LDA $04C8,x
  BEQ .recover
  DEC $04C8,x
  LDA #10
  LDY #12
  JMP Shovel_State
.recover:
  LDA #6
  LDY #36
  JMP Shovel_State
; A subtle quake after the impact: the background's vertical scroll ($FA, 0 in the
; arena) alternates 2 px / 0 every 2 frames while $04E0 counts down (user).
Shovel_Shake:
  LDA $04E0,x
  BEQ .rts
  DEC $04E0,x
  LDA $04E0,x
  AND #$02
  STA $FA
.rts:
  RTS

; On impact only: six of Drill Man stage's own falling-dirt fragments (object $41,
; as its dirt clod $98 spawns four on landing), thrown farther, three each way (user).
Shovel_Debris:
  STX $0F
  LDA #$05
  STA $0E
.next:
  JSR $FB6C                     ; free object slot -> Y (carry: none left)
  BCS .done
  LDA #$41
  STA $0300,y
  LDA #$CF
  STA $0408,y
  LDA #$01
  STA $0450,y
  LDX $0E
  LDA Shovel_DebrisVYLo,x
  STA $03D8,y
  LDA Shovel_DebrisVYHi,x
  STA $03F0,y
  LDA Shovel_DebrisVXLo,x
  STA $03A8,y
  LDA Shovel_DebrisVXHi,x
  STA $03C0,y
  LDA Shovel_DebrisDir,x
  STA $0420,y
  LDA Shovel_DebrisAnim,x
  LDX $0F
  JSR $F452                     ; at the boss, with that animation
  DEC $0E
  BPL .next
.done:
  LDX $0F
  RTS
Shovel_DebrisVYLo:
  db $00, $00, $40, $00, $00, $40
Shovel_DebrisVYHi:
  db $04, $03, $02, $04, $03, $02
Shovel_DebrisVXLo:
  db $00, $00, $00, $00, $00, $00
Shovel_DebrisVXHi:
  db $01, $02, $03, $01, $02, $03
Shovel_DebrisDir:
  db $01, $01, $01, $02, $02, $02
Shovel_DebrisAnim:
  db $68, $6A, $6B, $69, $68, $6A
Shovel_DashTell:
  JSR Shovel_Face
  LDA #7
  LDY #24
  JMP Shovel_State
Shovel_Dash:
  LDA #8
  LDY #52
  JMP Shovel_State
Shovel_DashRecover:
  LDA #9
  LDY #36
  JMP Shovel_State
Shovel_Walk:
  JSR Shovel_Face
  LDA #0
  LDY #60
Shovel_State:
  STA $0480,x
  TYA
  STA $0468,x
  RTS
Shovel_Face:
  JSR $F4DC
  JMP $F4F6
Shovel_MoveX:
  LDA $0420,x
  AND #1
  BEQ .left
  LDA $0318,x
  CLC
  ADC $03A8,x
  STA $0318,x
  LDA $0330,x
  ADC $03C0,x
  BCS .rightwall
  CMP #232
  BCC .store
.rightwall:
  LDA #232
  BNE .store
.left:
  LDA $0318,x
  SEC
  SBC $03A8,x
  STA $0318,x
  LDA $0330,x
  SBC $03C0,x
  BCC .leftwall
  CMP #24
  BCS .store
.leftwall:
  LDA #24
.store:
  STA $0330,x
  RTS
; Two pose buffers: never overwrite tiles referenced by the displayed frame.
; Prefetch during tells/recoveries; all scratch stays outside protected music RAM.

Shovel_SelectPose:
  LDY $0480,x
  LDA Shovel_StatePose,y
  STA {SK_REQ}
  LDA Shovel_StateHint,y
  STA {SK_HINT}
  CPY #0
  BNE .swing
  LDA $0468,x
  AND #$10
  BEQ .walkA
  LDA #{SK_WALK_B}
  LDY #{SK_WALK_A}
  BNE .walkset
.walkA:
  LDA #{SK_WALK_A}
  LDY #{SK_WALK_B}
.walkset:
  STA {SK_REQ}
  STY {SK_HINT}
  LDA $0468,x
  CMP #9
  BCS .rts
  LDA #{SK_RAISE}
  STA {SK_HINT}
  RTS
.swing:
  CPY #2
  BNE .air
  LDA $0468,x
  CMP #9
  BCS .high
  CMP #5
  BCS .middle
  LDA #{SK_SWING_LOW}
  LDY #{SK_STAND}
  JMP .walkset2
.middle:
  LDA #{SK_SWING}
  LDY #{SK_SWING_LOW}
  JMP .walkset2
.high:
  LDA #{SK_SWING_HIGH}
  LDY #{SK_SWING}
.walkset2:
  STA {SK_REQ}
  STY {SK_HINT}
  RTS
.air:
  CPY #5
  BNE .dash
  LDA $03F0,x
  BMI .drop
  BEQ .fall
  LDA #{SK_JUMP}
  LDY #{SK_FALL}
  JMP .walkset2
.fall:
  LDA #{SK_FALL}
  LDY #{SK_SHOVEL_DROP}
  JMP .walkset2
.drop:
  LDA #{SK_SHOVEL_DROP}
  LDY #{SK_STAND}
  JMP .walkset2
.dash:
  CPY #7
  BNE .rts
  LDA $0468,x
  CMP #13
  BCS .rts
  LDA #{SK_DASH_READY}
  LDY #{SK_DASH}
  JMP .walkset2
.rts:
  RTS
Shovel_StatePose:
  db {SK_WALK_A},{SK_RAISE},{SK_SWING_HIGH},{SK_STAND},{SK_DROP_READY},{SK_JUMP},{SK_STAND},{SK_DASH_STANCE},{SK_DASH},{SK_STAND},{SK_DROP_READY}
Shovel_StateHint:
  db {SK_WALK_B},{SK_SWING_HIGH},{SK_SWING},{SK_DROP_READY},{SK_JUMP},{SK_FALL},{SK_DASH_STANCE},{SK_DASH_READY},{SK_STAND},{SK_WALK_B},{SK_JUMP}

Shovel_Gfx:
  LDA $F5
  PHA
  LDA #$4E
  STA $F5
  JSR Bank_Apply
  JSR $8000
  PLA
  STA $F5
  JMP Bank_Apply
; Reuse Drill's projectile type $7F as an attached, invisible shovel-tip box.
; Body stays native 8 damage. Tip uses 4 and cannot outlive the attack/owner.
Shovel_Attack:
  JSR Shovel_AttackActive
  BCC .none
  LDY #22
.find:
  LDA $0300,y
  CMP #$7F
  BEQ .none
  DEY
  CPY #7
  BNE .find
  JSR $FB6C
  BCS .none
  LDA #$7F
  STA $0300,y
  TXA
  STA $0480,y
  LDA #Shovel_HitboxTick
  STA $0588,y
  LDA #Shovel_HitboxTick>>8
  STA $05A0,y
  LDA #$90
  STA $0528,y
  LDA #$C0
  STA $0408,y
  LDA #1
  STA $0450,y
  LDA #0
  STA $0558,y
  STA $0390,y
  STA $03A8,y
  STA $03C0,y
  STA $03D8,y
  STA $03F0,y
  LDA $0330,x
  STA $0330,y
  LDA $0348,x
  STA $0348,y
  LDA $0378,x
  STA $0378,y
.none:
  RTS
Shovel_AttackActive:
  LDA $0480,x
  CMP #2
  BEQ .swing
  CMP #8
  BEQ .dash
  CMP #5
  BNE .no
  LDA $03F0,x
  BPL .no
  LDA {SK_DISP}
  CMP #{SK_SHOVEL_DROP}
  BNE .no
  SEC
  RTS
.dash:
  LDA {SK_DISP}
  CMP #{SK_DASH}
  BNE .no
  SEC
  RTS
.swing:
  LDA {SK_DISP}
  CMP #{SK_SWING_HIGH}
  BCC .no
  CMP #11
  BCS .no
  SEC
  RTS
.no:
  CLC
  RTS
Shovel_HitboxInit:
  LDA $0146
  STA $0480,x
  LDA #Shovel_HitboxTick
  STA $0588,x
  LDA #Shovel_HitboxTick>>8
  STA $05A0,x
  LDA #0
  STA $0558,x
Shovel_HitboxTick:
  TXA
  PHA
  LDA $0480,x
  TAX
  LDA $0300,x
  CMP #$7E
  BNE .gone
  JSR Shovel_AttackActive
  BCC .gone
  STX $00
  PLA
  TAX
  LDY $00
  LDA $0348,y
  STA $0348,x
  LDA $0390,y
  STA $0390,x
  LDA $0480,y
  CMP #5
  BEQ .down
  LDA $0420,y
  AND #1
  BEQ .left
  LDA $0330,y
  CLC
  ADC #20
  BCC .x
  INC $0348,x
  BNE .x
.left:
  LDA $0330,y
  SEC
  SBC #20
  BCS .x
  DEC $0348,x
.x:
  STA $0330,x
  LDA $0378,y
  CLC
  ADC #4
  STA $0378,x
  RTS
.down:
  LDA $0330,y
  STA $0330,x
  LDA $0378,y
  CLC
  ADC #14
  STA $0378,x
  RTS
.gone:
  PLA
  TAX
  JMP Obj_Delete

Shovel_CodeEnd:
  warnpc $B000

bank $4E
org $8000
Shovel_Stream:
  LDA #$0F
  STA $0619
  STA $0639
  STA $061D
  STA $063D
  LDA #$1C
  STA $061A
  STA $063A
  LDA #$2C
  STA $061B
  STA $063B
  LDA #$30
  STA $061E
  STA $063E
  LDA #$27
  STA $061F
  STA $063F
  LDA #$FF
  STA $18
  LDA {SK_REQ}
  CMP {SK_DISP}
  BEQ .hint
  CMP {SK_CACHE}
  BNE .urgent
  JMP Shovel_Swap
.urgent:
  CMP {SK_LOAD}
  BEQ .stream
  JMP .start
.hint:
  LDA {SK_LOAD}
  CMP #$FF
  BNE .stream
  LDA {SK_HINT}
  CMP {SK_DISP}
  BEQ .rts
  CMP {SK_CACHE}
  BEQ .rts
.start:
  STA {SK_LOAD}
  LDA #0
  STA {SK_CHUNK}
  LDA #$FF
  STA {SK_CACHE}
  LDA {SK_VIEW}
  EOR #1
  STA {SK_BUF}
.stream:
  LDA $19
  BEQ .send
.rts:
  RTS
.send:
  LDY {SK_LOAD}
  LDA {SK_CHUNK}
  AND #3
  ASL
  ASL
  ASL
  ASL
  ASL
  ASL
  STA $02
  LDA {SK_CHUNK}
  LSR
  LSR
  STA $03
  LDA $02
  CLC
  ADC Shovel_TileLo,y
  STA $02
  LDA $03
  ADC Shovel_TileHi,y
  STA $03
  ; PPU destination: $1A00 / $1D00 + chunk*64.
  LDA {SK_CHUNK}
  AND #3
  ASL
  ASL
  ASL
  ASL
  ASL
  ASL
  STA $0781
  LDA {SK_CHUNK}
  LSR
  LSR
  CLC
  LDY {SK_BUF}
  ADC Shovel_PPUBase,y
  STA $0780
  LDA #63
  STA $0782
  LDY #0
.copy:
  LDA ($02),y
  STA $0783,y
  INY
  CPY #64
  BNE .copy
  LDA #$FF
  STA $07C3
  STA $19
  INC {SK_CHUNK}
  LDY {SK_LOAD}
  LDA {SK_CHUNK}
  CMP Shovel_Chunks,y
  BCS .complete
  RTS
.complete:
  STY {SK_CACHE}
  LDA #$FF
  STA {SK_LOAD}
  CPY {SK_REQ}
  BEQ Shovel_Swap
  RTS
Shovel_Swap:
  LDA {SK_DISP}
  PHA
  LDA {SK_REQ}
  STA {SK_DISP}
  LDA {SK_VIEW}
  EOR #1
  STA {SK_VIEW}
  LDA {SK_DISP}
  ASL
  CLC
  ADC {SK_VIEW}
  CLC
  ADC #1
  JSR Obj_SetAnim
  PLA
  STA {SK_CACHE}
  RTS
Shovel_PPUBase:
  db $1A,$1D


Shovel_HUDFrame:
  LDX #23
.find:
  LDA $0300,x
  CMP #$7E
  BEQ .here
  DEX
  CPX #7
  BNE .find
  LDA #0
  STA {SK_INIT}
  RTS
.here:
  LDA {SK_INIT}
  BNE .run
  LDA #1
  STA {SK_INIT}
  STA {SK_VIEW}
  LDA #$FF
  STA {SK_DISP}
  STA {SK_LOAD}
  STA {SK_CACHE}
  LDA #0
  STA {SK_REQ}
  STA {SK_HINT}
  STA {SK_CHUNK}
.run:
  JMP Shovel_Stream
Shovel_LoaderEnd:
  warnpc $8800
org $8800
  JMP Shovel_HUDFrame

; dirt fragments for the shovel-drop impact (Shovel_Debris)
incsrc ../hack/gen/shovel_debris.asm
