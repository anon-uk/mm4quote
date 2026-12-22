bank $3E
org $DB50
  JSR $7FDB
org $DB65
  JSR $7FDB

bank $3C
org $8E9D
  RTS                          ; replace stock stationary Up+B
org $82AF
  RTS                          ; no forced vertical aiming pose

bank $3A
org $8003
  LDA $A0
  ORA $3D
  ORA {W_STATE}
  BEQ $8014
  LDA #9
  JSR Quote_FarCall
  JMP $8018

bank $46
org $8500
; Test the center first, then the four edges of the claw. Only cross a
; metatile boundary when that edge reaches a different tile.
Wire_ClawTerrain:
  LDA #0
  STA {W_TYPE}
  JSR Wire_Probe
  BNE .done
  LDA {W_X}
  AND #15
  JSR Wire_Edge
  BEQ .vertical
  STA {W_TMP}
  JSR Wire_AddX
  JSR Wire_Probe
  BNE .done
  LDA #0
  SEC
  SBC {W_TMP}
  JSR Wire_AddX
.vertical:
  LDA {W_Y}
  AND #15
  JSR Wire_Edge
  BEQ .done
  STA {W_TMP}
  CLC
  ADC {W_Y}
  STA {W_Y}
  JSR Wire_Probe
  BNE .done
  LDA {W_Y}
  SEC
  SBC {W_TMP}
  STA {W_Y}
  LDA #0
.done:
  RTS
Wire_Edge:
  CMP #4
  BCC .negative
  CMP #12
  BCS .positive
  LDA #0
  RTS
.negative:
  LDA #$FC
  RTS
.positive:
  LDA #4
  RTS

Wire_Probe:
  JSR Wire_Visible
  BCS .empty
  JSR Wire_Tile
  CMP #$20
  BEQ .ladder
  CMP #$40
  BEQ .ladder
  JMP Wire_IsSolid
.ladder:
  LDA $22
  CMP #6                       ; Forest staircase markers are not ladders
  BEQ .empty
  LDA {W_X}
  AND #$F0
  ORA #8
  STA {W_X}
  LDA {W_Y}
  AND #$F0
  ORA #8
  STA {W_Y}
  LDA #1
  STA {W_TYPE}
  RTS
.empty:
  LDA #0
  RTS

; A successful ladder shot commits to a short pull even if B is released.
; Use native wall movement and vertical collision until within snap range.
Wire_ReelLadder:
  LDA $30
  CMP #2
  BCS .stop
  LDA $14
  BMI .stop
  INC {W_TIME}
  LDA {W_TIME}
  CMP #75
  BCS .stop
  JSR Wire_Distance
  LDA {W_AX}
  CMP #6
  BCS .pull
  LDA {W_AY}
  CMP #5
  BCS .pull
  LDA {W_X}
  STA $0330
  LDA {W_PAGE}
  STA $0348
  LDA {W_Y}
  STA $0378
  LDA #3
  STA $30
  LDA #$4C
  STA $03D8
  LDA #1
  STA $03F0
  LDX #0
  LDA #$0A
  JSR Obj_SetAnim
.stop:
  JMP Wire_Reset
.pull:
  LDA #1
  STA $30
  JMP Wire_Wall
  warnpc $8800

define W_AMMO $7FCB            ; 1 for a captured hostile shot

org $8600
; Carry clear for an active, damaging shot, never a boss or map enemy.
Wire_Projectile:
  CPX $0146
  BEQ .no
  LDA $0408,x
  BPL .no
  ; Native spawns may reuse a slot's old map index.
  LDA $22
  CMP #7
  BNE .grass
  LDY #Wire_DocShotsEnd-Wire_DocShots-1
  LDA $0300,x
-
  CMP Wire_DocShots,y
  BEQ .yes
  DEY
  BPL -
  JMP .generic
.grass:
  CMP #1
  BNE .desert
  LDA {CS_SP},x
  CMP #{SP_SHOT}
  BEQ .yes
  JMP .generic
.desert:
  CMP #3
  BNE .generic
  LDA $0300,x
  CMP #{ME_PROJ_TYPE}
  BEQ .yes
.generic:
  JSR Wire_Body
  BCC .no
.yes:
  CLC
  RTS
.no:
  SEC
  RTS

Wire_DocShots:
  db {DOC_SHOT_TYPES}
Wire_DocShotsEnd:

Wire_FaceOut:
  LDX {W_SLOT}
  LDA {W_AMMO}
  BNE .done
  LDA $0528,x
  AND #$BF
  STA $0528,x
  LDA {W_X}
  SEC
  SBC $0330
  BEQ .vertical
  BMI .done
  BPL .right
.vertical:
  BIT $0528
  BVC .done
.right:
  LDA $0528,x
  ORA #$40
  STA $0528,x
.done:
  RTS

; A held attacker keeps its own attack script. Its child uses the usual
; sprite and native movement in an enemy slot, but never hostile collision.
org $9A00
Wire_Assist:
  LDA {W_AMMO}
  BNE .done
  LDA $22
  CMP #6
  BNE +
  RTS                           ; CV3's interpreter owns these objects
+
  LDA {W_CHILD}
  BEQ .attack
  JSR Wire_ChildValid
  BCS .forget
  LDA $22
  CMP #3
  BNE .test
  LDA $04E0,x                  ; the boomerang is still in the raised hand
  BNE .done
.test:
  JSR Wire_ChildHit
  BCC .done
  JMP Wire_StopChild
.forget:
  LDA #0
  STA {W_CHILD}
.attack:
  LDX {W_SLOT}
  LDA $22
  CMP #7
  BEQ .shadow
  CMP #3
  BEQ .desert
  CMP #2
  BNE +
  JMP Wire_Boneclang
+
  CMP #1
  BNE .done
  LDA {CS_SP},x
  CMP #{SP_MANNAN}
  BNE .done
  JMP Wire_Mannan
.shadow:
  LDA $0510,x
  CMP #6
  BNE .done
  JMP Wire_Joe
.desert:
  LDA $0300,x
  CMP #{ME_TYPE}
  BNE .done
  LDA $0480,x
  CMP #4
  BNE .done
  JMP Wire_Bro
.done:
  RTS

; Keep Boneclang's tell, slash and recovery without its chase movement.
Wire_Boneclang:
  LDA $0300,x
  CMP #$7A
  BNE .done
  LDA $0510,x
  CMP #2
  BNE .done
  LDA #$5C
  JSR Wire_MapAI
  LDA $0480,x
  BEQ .raise
  CMP #4
  BCS .raise
  DEC $0468,x
  BNE .check
  INC $0480,x
  LDA $0480,x
  CMP #2
  BEQ .swing
  CMP #3
  BNE .raise
  JSR Plains_Bone.recover
  JMP .safe
.raise:
  JSR Plains_Bone.tell
  JMP Wire_FaceOut
.swing:
  JSR Plains_Bone.slash
.safe:
  LDA #0
  STA $0408,x
.check:
  LDA $0480,x
  CMP #2
  BNE .done
  LDA {W_X}
  PHA
  LDA {W_PAGE}
  PHA
  LDA $0528,x
  AND #$40
  BEQ .left
  LDA #16
  BNE .reach
.left:
  LDA #$F0
.reach:
  JSR Wire_AddX
  JSR Wire_Find
  BCS .restore
  STX {W_HIT}
  LDA #$3A
  JSR Wire_MapAI
  LDY {W_TYPE}
  LDA $A413,y
  STA {W_DMG}
.restore:
  PLA
  STA {W_PAGE}
  PLA
  STA {W_X}
.done:
  RTS

Wire_MapAI:
  STA $F6
  JMP $FF37

; Predict the native allocator's first free slot. Only claim it if
; this tick actually populated it, and never borrow a player slot.
Wire_Free:
  LDA $0300,y
  BEQ .ok
  DEY
  CPY #8
  BCS Wire_Free
  SEC
  RTS
.ok:
  STY {W_NEXT}
  CLC
  RTS

Wire_Joe:
  LDA #$79
  JSR Wire_MapAI
  LDY #22
  JSR Wire_Free
  BCS .done
  ; Joe normally turns toward the player. Supply an outward aim point
  ; just for his attack, restoring the player's coordinates immediately.
  LDA $0330
  PHA
  LDA $0348
  PHA
  LDY #1
  LDA $0528,x
  AND #$40
  BNE +
  INY
+
  TYA
  STA $0420,x
  LDA $0330,x
  CLC
  ADC Wire_VX,y
  STA $0330
  LDA $0348,x
  ADC Wire_PageDelta,y
  STA $0348
  JSR Shadow_hammer_joe
  PLA
  STA $0348
  PLA
  STA $0330
  JMP Wire_Claim
.done:
  RTS
Wire_PageDelta:
  db 0,0,$FF

Wire_Bro:
  LDA #$44
  JSR Wire_MapAI
  LDY #15
  JSR Wire_Free
  BCS .done
  JSR ME_BoomerangBro.throw_chk
  JMP Wire_Claim
.done:
  RTS

Wire_Mannan:
  LDA #$5C
  JSR Wire_MapAI
  LDY #23
  JSR Wire_Free
  BCC +
  RTS
+
  LDA $0528,x
  AND #$40
  BEQ +
  LDA #2
+
  STA {CS_DIR},x
  ; Mannan retaliates on shock. Use the real life scale for the
  ; statue test, then restore the shield's remaining durability.
  LDA {W_HP}
  CLC
  ADC #89
  STA $0450,x
  JSR CS_Tick
  LDA {W_HP}
  STA $0450,x
  LDY {W_NEXT}
  LDA $0300,y
  BEQ .done
  TYA
  TAX
  LDY #{SP_SHOT}
  JSR CS_Init
.done:
  JMP Wire_Claim

Wire_Claim:
  LDY {W_NEXT}
  LDA $0300,y
  BEQ .done
  STA {W_CHILD_TYPE}
  STY {W_CHILD}
  LDA #0
  STA $0408,y
  STA $05B8,y
  LDA #$FF
  STA $0438,y
.done:
  RTS

Wire_ChildValid:
  LDX {W_CHILD}
  CPX #8
  BCC .bad
  CPX #24
  BCS .bad
  LDA $0300,x
  CMP {W_CHILD_TYPE}
  BNE .bad
  LDA $0408,x
  BNE .bad
  CLC
  RTS
.bad:
  SEC
  RTS

Wire_StopChild:
  JSR Wire_ChildValid
  BCS +
  JSR $DC00
+
  LDA #0
  STA {W_CHILD}
  RTS

; Reuse the usual vulnerable-body filter and boss guards at the shot's
; world position. Restore the shield before the contact pass.
Wire_ChildHit:
  LDA {W_X}
  PHA
  LDA {W_PAGE}
  PHA
  LDA {W_Y}
  PHA
  LDA $0330,x
  STA {W_X}
  LDA $0348,x
  STA {W_PAGE}
  LDA $0378,x
  STA {W_Y}
  JSR Wire_Visible
  BCS .restore
  JSR Wire_Find
  BCS .miss
  STX {W_HIT}
  LDA #$3A
  JSR Wire_MapAI
  LDY {W_CHILD_TYPE}
  LDA $A413,y
  STA {W_DMG}
  SEC
  BCS .restore
.miss:
  CLC
.restore:
  PLA
  STA {W_Y}
  PLA
  STA {W_PAGE}
  PLA
  STA {W_X}
  RTS
  warnpc $A000

org $8A00
Wire_Tick:
  LDA #0
  STA {W_HIT}
  STA {W_BLAST}
  STA {W_HURT}
  STA {W_CRIT}
  LDA {W_STATE}
  BEQ .weapon
  LDA $2B
  CMP {W_ROOM}
  BNE .cancel
  LDA $30
  CMP #7
  BCS .cancel
  LDA {W_STATE}
  CMP #3
  BEQ .run
  CMP #4
  BEQ .run
  CMP #5
  BEQ .run
.weapon:
  LDA {W_STATE}
  CMP #8
  BCS .run
  CMP #0
  BNE .wire
  LDA $A0
  CMP #6
  BEQ .run
.wire:
  LDA $A0
  CMP #5
  BNE .cancel
.run:
  INC {W_FRAME}
  LDA $22
  ORA #$20
  STA $F6
  JSR $FF37
  LDA {W_STATE}
  CMP #8
  BCS .ball
  CMP #0
  BNE +
  LDA $A0
  CMP #6
  BEQ .ball
+
  JSR Wire_Step
  JMP .restore
.ball:
  JSR Balloon_Tick
.restore:
  LDA #$27
  STA $F6
  JMP $FF37
.cancel:
  LDA {W_STATE}
  CMP #3
  BNE +
  JSR Wire_StopChild
+
  JSR Wire_Valid
  BCS Wire_Reset
  JSR $DC00
Wire_Reset:
  LDA #0
  STA {W_STATE}
  LDA #$FF
  STA {W_SLOT}
  RTS

Wire_Valid:
  LDX {W_SLOT}
  CPX #8
  BCC .bad
  CPX #24
  BCS .bad
  LDA $0300,x
  CMP {W_TYPE}
  BNE .bad
  LDA $05A0,x
  CMP #$DC
  BNE .bad
  LDA $0588,x
  CMP #$13
  BNE .bad
  CLC
  RTS
.bad:
  SEC
  RTS

Wire_Step:
  LDA {W_STATE}
  BEQ Wire_Start
  CMP #1
  BEQ Wire_Cast
  CMP #2
  BNE +
  JMP Wire_Swing
+
  CMP #3
  BNE +
  JMP Wire_Shield
+
  CMP #4
  BNE +
  JMP Wire_Throw
+
  CMP #5
  BNE +
  DEC {W_TIME}
  BEQ Wire_Reset
  RTS
+
  CMP #6
  BNE +
  JMP Wire_Coast
+
  JMP Wire_Fetch

Wire_Start:
  LDA $30
  CMP #4
  BCS .done
  LDA $14
  AND #$40
  BEQ .done
  LDA $B5
  AND #31
  BEQ .done
  LDA $16
  AND #15
  BNE +
  LDA $0528
  AND #$40
  BEQ .left
  LDA #1
  BNE +
.left:
  LDA #2
+
  STA {W_DIR}
  LDA $2B
  STA {W_ROOM}
  LDA #1
  STA {W_STATE}
  LDA #$FF
  STA {W_SLOT}
  LDA $0330
  STA {W_X}
  LDA $0348
  STA {W_PAGE}
  LDA $0378
  STA {W_Y}
  LDA #15
  STA {W_TIME}
  LDA #{W_CAST_SFX}
  JMP Sound_Play
.done:
  RTS

Wire_Cast:
  LDY {W_DIR}
  LDA Wire_VX,y
  JSR Wire_AddX
  LDY {W_DIR}
  LDA {W_Y}
  CLC
  ADC Wire_VY,y
  STA {W_Y}
  JSR Wire_Visible
  BCS .miss
  ; Signed tether deltas must fit even when running away from the tip.
  JSR Wire_Distance
  CMP #124
  BCS .miss
  JSR Wire_Find
  BCC .target
  JSR Wire_ClawTerrain
  BNE .attach
  DEC {W_TIME}
  BEQ .miss
  RTS
.miss:
  JMP Wire_Reset
.attach:
  JSR Wire_Distance            ; edge probes can shift the anchor
  CMP #128
  BCS .miss
  JSR Wire_Radius
  STA {W_LEN}
  LDA #0
  STA {W_BOUNCE}                ; fractional horizontal velocity while attached
  STA {W_TIME}                  ; fractional horizontal displacement
  STA {W_DX}
  LDA #2
  STA {W_STATE}
  JMP Wire_Spend
.target:
  JSR Wire_Item
  BCS .enemy
  STX {W_SLOT}
  LDA $0300,x
  STA {W_TYPE}
  LDA #7
  STA {W_STATE}
  JMP Wire_Spend
.enemy:
  LDA #0
  STA {W_AMMO}
  STA {W_CHILD}
  JSR Wire_Projectile
  BCS +
  INC {W_AMMO}
  LDA #3
  STA $0450,x
  JMP .grab
+
  CPX $0146
  BNE +
  JMP .heavy
+
  JSR Wire_ForestSlot
  BCS .native
  LDA $0300,x
  CMP #{MF_T_BONE}
  BNE +
  INC {W_AMMO}
  LDA #3
  JMP .forest
+
  ; A Forest proxy has dummy HP. One point of MM4 damage is four
  ; CV3 health points. Round up so a live target always has a shield.
  LDA {C_HP},y
  BEQ .oneForest
  SEC
  SBC #1
  LSR
  LSR
  CLC
  ADC #1
  JMP .forest
.oneForest:
  LDA #1
.forest:
  STY {CB_HELD}
  STA $0450,x
  JMP .grab
.native:
  LDA $22
  CMP #1
  BNE .map
  LDA {CS_SP},x
  CMP #{SP_KULALA}
  BEQ .large
  CMP #{SP_MANNAN}
  BNE .map
  ; The statue becomes inert below 90, so only the last 11 points are live.
  LDA $0450,x
  CMP #90
  BCC .ordinary
  SBC #89
  STA $0450,x
  LDA #19                      ; capture triggers the normal retaliation
  STA {CS_SHK},x
  JMP .grab
.large:
  JMP .heavy
.map:
  ; Sentinel HP is a hit response, not the creature's size.
  LDY $0438,x
  CPY #$FF
  BEQ .ordinary
  LDA $B280,y
  LDY $22
  CPY #2
  BNE .shadow
  CMP #$8A                     ; Beeto flips on any hit (sentinel 16)
  BEQ .one
  BNE .ordinary
.shadow:
  CPY #7
  BNE .ordinary
  CMP #6                       ; Walking Bomb (sentinel $7F)
  BEQ .one
  LDA $0300,x
  CMP #$42                     ; Bikky
  BEQ .heavy
.ordinary:
  JMP .grab
.one:
  LDA #1
  STA $0450,x
.grab:
  LDA $0300,x
  STX {W_SLOT}
  STA {W_TYPE}
  LDA $0450,x
  STA {W_MAX}
  STA {W_HP}
  LDA #0
  STA $0408,x
  STA $05B8,x
  LDA #$13                     ; fixed RTS: retain original type and art, skip AI
  STA $0588,x
  LDA #$DC
  STA $05A0,x
  LDA #3
  STA {W_STATE}
  ; Freeze the original object immediately. Reel it in before accepting
  ; a throw or contact damage, so a grab cannot become an instant burst.
  LDA #4
  STA {W_TIME}
  LDA $0330,x
  STA {W_X}
  LDA $0348,x
  STA {W_PAGE}
  LDA $0378,x
  STA {W_Y}
  JMP Wire_Spend
.heavy:
  STX {W_HIT}
  LDA #3
  STA {W_DMG}
  JSR Wire_Reset
Wire_Spend:
  LDA {W_USES}
  CLC
  ADC #1
  AND #3
  STA {W_USES}
  BNE +
  DEC $B5
+
  LDY {W_STATE}
  BEQ .done                    ; native damage supplies the heavy hit
  LDA #{W_LATCH_SFX}
  CPY #2
  BEQ .play
  LDA #{W_GRAB_SFX}
  CPY #3
  BEQ .play
  LDA #{W_FETCH_SFX}
.play:
  JMP Sound_Play
.done:
  RTS

; D-pad bit mask: right, left, down, up.
Wire_VX:
  db 0,8,-8,0,0,6,-6,0,0,6,-6,0,0,0,0,0
Wire_VY:
  db 0,0,0,0,8,6,6,8,-8,-6,-6,-8,0,0,0,0
Wire_AddX:
  LDY #0
  CMP #$80
  BCC +
  DEY
+
  CLC
  ADC {W_X}
  STA {W_X}
  TYA
  ADC {W_PAGE}
  STA {W_PAGE}
  RTS
Wire_Visible:
  LDA {W_X}
  SEC
  SBC $FC
  LDA {W_PAGE}
  SBC $F9
  BNE .out
  LDA {W_Y}
  CMP #240
  RTS
.out:
  SEC
  RTS

Wire_Solid:
  JSR Wire_Tile
  JMP Wire_IsSolid
Wire_Tile:
  LDY {W_PAGE}
  JSR $D2D7
  LDA {W_Y}
  LSR
  LSR
  AND #$38
  STA $29
  LDA {W_X}
  LSR
  LSR
  LSR
  LSR
  LSR
  ORA $29
  STA $29
  JSR $D2A2
  LDA {W_Y}
  LSR
  LSR
  LSR
  AND #2
  STA $03
  LDA {W_X}
  LSR
  LSR
  LSR
  LSR
  AND #1
  ORA $03
  TAY
  LDA ($00),y
  TAY
  LDA $A400,y
  AND #$F0
  RTS
Wire_IsSolid:
  CMP #$10
  BEQ .solid
  CMP #$50
  BEQ .solid
  CMP #$30                     ; spikes block a held body, never an anchor
  BNE +
  LDA {W_STATE}
  CMP #3
  BEQ .solid
+
  LDA #0
  RTS
.solid:
  LDA #1
  RTS

Wire_Item:
  LDA $0558,x
  CMP #$1A
  BCC .no
  CMP #$20
  BCS .no
  LDA $05A0,x
  CMP #$BB
  BEQ .yes
  CMP #$BC
  BNE .no
.yes:
  CLC
  RTS
.no:
  SEC
  RTS

Wire_Find:
  LDX #23
.loop:
  LDA $0300,x
  BEQ .next
  CPX {W_SLOT}
  BEQ .next
  LDA $0528,x
  BPL .next
  JSR Wire_FindClose
  BCS .next
  LDA {W_STATE}
  CMP #1
  BNE .enemy
  JSR Wire_Item
  BCC .ok
  JSR Wire_Projectile
  BCC .ok
  ; Armour can close the Buster hitbox while the actor is still solid.
  ; Only a cast may catch these bodies, never a thrown or friendly shot.
  CPX $0146
  BEQ .enemy
  LDA $0408,x
  BPL .enemy
  LDA $0450,x
  BEQ .next
  LDA $22
  CMP #7
  BNE .ok
  LDA $0510,x
  CMP #$39                     ; Walking Bomb already detonating
  BEQ .next
  BNE .ok
.enemy:
  LDA $0408,x
  AND #$40
  BEQ .next
  LDA $05B8,x
  BNE .next
  LDA $0450,x
  BEQ .next
  CPX $0146
  BEQ .ok
  JSR Wire_Body
  BCS .next
.ok:
  CLC
  RTS
.next:
  DEX
  CPX #8
  BCS .loop
  SEC
  RTS

; Carry clear for a real enemy. Dynamic actors and hostile shots both
; use map index $FF, so inspect the stage's child types before rejecting.
Wire_Body:
  JSR Wire_ForestSlot
  BCC .yes
  LDA $0438,x
  CMP #$FF
  BNE .yes
  LDA $22
  CMP #7
  BNE .plains
  LDA $0300,x
  CMP #$40
  BNE .no
  LDA $0510,x
  CMP #$75                     ; Chibee, not the Hammer Joe hammer
  BEQ .yes
  BNE .no
.plains:
  CMP #2
  BEQ .stageBody
  CMP #1
  BNE .desert
  LDA {CS_SP},x
  CMP #{SP_SHOT}
  BEQ .no
.stageBody:
  LDA $0300,x
  CMP #$7A
  BEQ .yes
  CMP #$7B
  BEQ .yes
  BNE .no
.desert:
  CMP #3
  BNE .no
  LDA $0300,x
  CMP #{ME_TYPE}
  BNE .no
.yes:
  CLC
  RTS
.no:
  SEC
  RTS

; Verify both directions of the live proxy mapping before using CV3 RAM.
Wire_ForestSlot:
  LDA $22
  CMP #6
  BNE .no
  LDA $0480,x
  EOR #$80
  BEQ .no
  CMP #$13
  BCS .no
  TAY
  TXA
  CMP {CB_PROXY},y
  BNE .no
  LDA $0300,x
  CMP {CB_PTYPE},y
  BNE .no
  CLC
  RTS
.no:
  SEC
  RTS

; Only the open claw reaches farther. Keep impact and shield bounds intact.
Wire_FindClose:
  LDA {W_STATE}
  CMP #1
  BNE Wire_Close
  LDA $0378,x
  SEC
  SBC {W_Y}
  CLC
  ADC #18
  CMP #37
  BCS Wire_Far
  LDA #17
  BNE Wire_Bounds
Wire_Close:
  LDA $0378,x
  SEC
  SBC {W_Y}
  CLC
  ADC #13
  CMP #27
  BCS Wire_Far
  LDA #12
Wire_Bounds:
  STA $01
  ASL
  ORA #1
  STA $02
  LDA $0330,x
  SEC
  SBC {W_X}
  TAY
  LDA $0348,x
  SBC {W_PAGE}
  STA $00
  TYA
  CLC
  ADC $01
  TAY
  LDA $00
  ADC #0
  BNE Wire_Far
  CPY $02
  RTS
Wire_Far:
  SEC
  RTS

Wire_Fetch:
  LDX {W_SLOT}
  LDA $0300,x
  CMP {W_TYPE}
  BNE .done
  JSR Wire_Item
  BCS .done
  JSR Wire_Distance
  LDA {W_DIST}
  CMP #9
  BCC .arrive
  LDA {W_AX}
  CMP #5
  BCC .y
  LDA #$FB
  BIT {W_SX}
  BPL +
  LDA #5
+
  JSR Wire_AddX
.y:
  LDA {W_AY}
  CMP #5
  BCC Wire_Place
  LDA #$FB
  BIT {W_SY}
  BPL +
  LDA #5
+
  CLC
  ADC {W_Y}
  STA {W_Y}
  JMP Wire_Place
.arrive:
  JSR Wire_Player
  JSR Wire_Place
.done:
  JMP Wire_Reset

Wire_Player:
  LDA $0330
  STA {W_X}
  LDA $0348
  STA {W_PAGE}
  LDA $0378
  STA {W_Y}
  RTS
Wire_Place:
  LDA {W_X}
  STA $0330,x
  LDA {W_PAGE}
  STA $0348,x
  LDA {W_Y}
  STA $0378,x
  LDA #0
  STA $0390,x
  RTS
Wire_Position:
  JSR Wire_Player
  LDY {W_DIR}
  LDA Wire_VX,y
  ASL
  CLC
  ADC Wire_VX,y
  JSR Wire_AddX
  LDY {W_DIR}
  LDA Wire_VY,y
  ASL
  CLC
  ADC Wire_VY,y
  CLC
  ADC {W_Y}
  STA {W_Y}
  ; Clip the carried sprite at the viewport, keeping it on the aimed side.
  LDA {W_X}
  SEC
  SBC $FC
  TAY
  LDA {W_PAGE}
  SBC $F9
  BMI .left
  BNE .right
  CPY #8
  BCC .left
  CPY #248
  BCC .height
.right:
  LDA #247
  BNE .clip
.left:
  LDA #8
.clip:
  CLC
  ADC $FC
  STA {W_X}
  LDA $F9
  ADC #0
  STA {W_PAGE}
.height:
  LDA {W_Y}
  CMP #8
  BCC .top
  CMP #232
  BCC .place
  LDA $0378
  BMI .bottom
.top:
  LDA #8
  BNE .save
.bottom:
  LDA #231
.save:
  STA {W_Y}
.place:
  ; Do not bury the shield when aiming down from a platform.
  LDA {W_DIR}
  AND #4
  BEQ .reel
  LDA {W_Y}
  PHA
  CLC
  ADC #7
  STA {W_Y}
  JSR Wire_Solid
  TAY
  PLA
  STA {W_Y}
  CPY #0
  BEQ .reel
  LDA $0378
  STA {W_Y}
  LDA {W_DIR}
  AND #3
  BNE .reel
  LDA #20
  BIT $0528
  BVS +
  LDA #$EC
+
  JSR Wire_AddX
  JSR Wire_Visible
  BCC .reel
  JSR Wire_Player
.reel:
  LDX {W_SLOT}
  LDA {W_TIME}
  BEQ .placeNow
  DEC {W_TIME}
  BEQ .placeNow
  ; Halve the distance to the moving hold point on each pull frame.
  LDA $0330,x
  SEC
  SBC {W_X}
  CMP #$80
  ROR
  JSR Wire_AddX
  LDA $0378,x
  SEC
  SBC {W_Y}
  CMP #$80
  ROR
  CLC
  ADC {W_Y}
  STA {W_Y}
.placeNow:
  JMP Wire_Place

Wire_Shield:
  JSR Wire_Valid
  BCC +
  JSR Wire_StopChild
  JMP Wire_Reset
+
  LDA $16
  AND #15
  BEQ +
  STA {W_DIR}
+
  JSR Wire_Position
  JSR Wire_FaceOut
  LDA {W_TIME}
  BEQ +
  RTS
+
  LDA $A0
  CMP #5
  BNE .throw                   ; switching weapons cannot erase a held enemy
  LDA $14
  AND #$40
  BEQ .protect
.throw:
  JSR Wire_StopChild
  LDY {W_DIR}
  LDA Wire_VX,y
  STA {W_DX}
  LDA Wire_VY,y
  STA {W_DY}
  LDA #0
  STA {W_BOUNCE}
  LDA #44
  STA {W_TIME}
  INC {W_STATE}
  LDA #{W_THROW_SFX}
  JSR Sound_Play
  JMP Wire_Throw
.protect:
  JSR Wire_Assist
  LDA {W_HP}
  ASL
  ASL
  CMP {W_MAX}
  BCC .warn
  BEQ .warn
  LDA {W_HP}
  CMP #1
  BNE .scan
.warn:
  INC {W_CRIT}
.scan:
  LDX #23
.loop:
  LDA $0300,x
  BEQ .next
  LDA $0408,x
  BPL .next
  JSR Wire_Close
  BCS .next
  LDY $0300,x
  ; The contact table is in $3A. Read it via the $A000 window.
  LDA #$3A
  STA $F6
  JSR $FF37
  LDA $A413,y
  BEQ .next
  STA {W_TMP}
  CPX $0146
  BEQ .body
  JSR Wire_Body
  BCC .body
  JSR $DC00
  JMP .hit
.body:
  LDA $05B8,x
  BNE .next
  LDA #16
  STA $05B8,x
.hit:
  LDA {W_HP}
  SEC
  SBC {W_TMP}
  BCC .break
  BEQ .break
  STA {W_HP}
  LDX {W_SLOT}
  STA $0450,x
  LDA #{W_BLOCK_SFX}
  JMP Sound_Play
.next:
  DEX
  CPX #8
  BCS .loop
  RTS
.break:
  JSR Wire_StopChild
  INC {W_HURT}
  LDA #1
  STA {W_HP}
  JMP Wire_Burst

Wire_Throw:
  JSR Wire_Valid
  BCC +
  JMP Wire_Reset
+
  DEC {W_TIME}
  BNE +
  JMP Wire_Burst
+
  LDA {W_FRAME}
  AND #3
  BNE +
  LDA $0528,x
  EOR #$40
  STA $0528,x
+
  LDA {W_DX}
  JSR Wire_AddX
  LDA {W_Y}
  CLC
  ADC {W_DY}
  STA {W_Y}
  JSR Wire_Visible
  BCS Wire_Burst
  JSR Wire_Place
  JSR Wire_Find
  BCS .terrain
  STX {W_HIT}
  LDA {W_HP}
  STA {W_DMG}
  JMP Wire_Burst
.terrain:
  JSR Wire_Solid
  BEQ .fall
  LDA {W_BOUNCE}
  BNE Wire_Burst
  INC {W_BOUNCE}
  LDA #0
  SEC
  SBC {W_DX}
  JSR Wire_AddX
  LDA {W_Y}
  SEC
  SBC {W_DY}
  STA {W_Y}
  LDX {W_SLOT}
  JSR Wire_Place
  LDA {W_DX}
  EOR #$FF
  SEC
  ADC #0
  CMP #$80
  ROR
  STA {W_DX}
  LDA #$FD
  STA {W_DY}
  LDA #10
  STA {W_TIME}
  LDA #{W_BOUNCE_SFX}
  JMP Sound_Play
.fall:
  LDA {W_FRAME}
  AND #1
  BNE +
  INC {W_DY}
+
  RTS
Wire_Burst:
  LDX {W_SLOT}
  JSR $DC00
  LDA {W_HP}
  LSR
  ADC #0
  STA {W_BLAST}
  LDA #5
  STA {W_STATE}
  LDA #14
  STA {W_TIME}
  LDA #$27                     ; MM4 enemy explosion
  JMP Sound_Play

Wire_Abs:
  BPL +
  EOR #$FF
  CLC
  ADC #1
+
  RTS
; Approximate radial distance with max + min/2, within an on-screen cast.
Wire_Distance:
  LDA {W_X}
  SEC
  SBC $0330
  STA {W_SX}
  JSR Wire_Abs
  STA {W_AX}
  LDA {W_Y}
  SEC
  SBC $0378
  STA {W_SY}
  JSR Wire_Abs
  STA {W_AY}
  CMP {W_AX}
  BCS +
  LSR
  CLC
  ADC {W_AX}
  JMP .save
+
  LDA {W_AX}
  LSR
  CLC
  ADC {W_AY}
.save:
  STA {W_DIST}
  RTS

; Measure the tether at attachment. The cast range bounds both axes
; and the sum of squares fits in 14 bits.
Wire_Radius:
  LDX {W_AX}
  LDY {W_AY}
  CLC
  LDA Wire_SquareLo,x
  ADC Wire_SquareLo,y
  STA $00
  LDA Wire_SquareHi,x
  ADC Wire_SquareHi,y
  STA $01
; Floor square root of $01:$00 by trying bits from high to low.
Wire_Root:
  LDA #0
  STA $02
  LDA #64
  STA $03
.bit:
  ORA $02
  TAX
  LDA $00
  CMP Wire_SquareLo,x
  LDA $01
  SBC Wire_SquareHi,x
  BCC +
  STX $02
+
  LSR $03
  LDA $03
  BNE .bit
  LDA $02
  RTS

; The native engine integrates Y and checks collision. Use the next
; frame's vertical speed to follow the arc after horizontal movement.
Wire_Swing:
  LDA {W_TYPE}
  BEQ +
  JMP Wire_ReelLadder
+
  LDA $30
  CMP #2
  BCC +
  JMP .release
+
  LDA $14                     ; a fresh A press wins over releasing B
  BPL +
  JMP .jump
+
  LDA $16
  AND #$40
  BNE +
  JMP .release
+
  JSR Wire_Distance
  LDA {W_AX}
  CMP #125
  BCS .far
  LDA {W_AY}
  CMP #125
  BCC +
.far:
  JMP .release
+
  LDA {W_DIR}
  CMP #3
  BCS +
  ; A horizontal shot reels straight to a wall. Down pays out into
  ; the regular swing, so the player can also hang below the anchor.
  LDA $16
  AND #4
  BNE .pay
  JMP Wire_Wall
.pay:
  LDA #4
  STA {W_DIR}
  JSR Wire_Radius
  STA {W_LEN}
+
  LDA $16
  AND #8
  BEQ .extend
  LDA {W_LEN}
  CMP #19
  BCC .force
  DEC {W_LEN}
  DEC {W_LEN}
  JMP .force
.extend:
  LDA $16
  AND #4
  BEQ .force
  LDA {W_LEN}
  CMP #110
  BCS .force
  INC {W_LEN}
.force:
  LDA #1
  STA $0498
  ; Acceleration towards the anchor is proportional to horizontal
  ; displacement. Keep subpixels through the reversal at each apex.
  LDA {W_SX}
  ASL
  LDY #0
  BCC +
  DEY
+
  CLC
  ADC {W_BOUNCE}
  STA {W_BOUNCE}
  TYA
  ADC {W_DX}
  BMI .west
  CMP #5
  BCC .step
  LDA #0
  STA {W_BOUNCE}
  LDA #5
  BNE .step
.west:
  CMP #$FB
  BCS .step
  LDA #$FB
.step:
  STA {W_DX}
  LDA {W_TIME}
  CLC
  ADC {W_BOUNCE}
  STA {W_TIME}
  LDA {W_DX}
  PHA
  ADC #0
  STA {W_DX}
  JSR Wire_Momentum
  PLA
  STA {W_DX}
  JSR Wire_Distance
  LDX {W_LEN}
  LDY {W_AX}
  ; At horizontal extension start pulling back without snapping Y to
  ; the pivot. A floor anchor pulls down instead of lifting the player.
  LDA Wire_SquareLo,x
  SEC
  SBC Wire_SquareLo,y
  STA $00
  LDA Wire_SquareHi,x
  SBC Wire_SquareHi,y
  STA $01
  BCS .arc
  LDA {W_SX}
  EOR {W_DX}
  BPL .outside
  LDA #0
  STA {W_DX}
  STA {W_BOUNCE}
.outside:
  LDA #0
  BEQ .height
.arc:
  JSR Wire_Root
.height:
  STA $00
  LDA {W_AY}
  SEC
  SBC $00
  BIT {W_SY}
  BMI .limit
  ; Above a low anchor let gravity take over until the rope is taut.
  CMP #1
  BMI .done
  EOR #$FF
  CLC
  ADC #1
.limit:
  CMP #0
  BMI .fall
  CMP #6
  BCC .velocity
  LDA #5
  BNE .velocity
.fall:
  CMP #$FB
  BCS .velocity
  LDA #$FB
.velocity:
  STA $03F0
  LDA #0
  STA $03D8
  LDA $03F0
  BEQ .done
  BMI .done
  LDA #1
  STA $30
.done:
  RTS
.jump:
  LDA {W_DIR}
  CMP #3
  BCS .launch                 ; preserve the swing's horizontal velocity
  CMP #1
  BEQ .rightWall
  LDA #3
  BNE .kick
.rightWall:
  LDA #$FD
.kick:
  STA {W_DX}
.launch:
  JSR Wire_JumpOff
  LDA #6
  STA {W_STATE}
  JMP .round
.release:
  LDA #6
  STA {W_STATE}
  LDA #{W_RELEASE_SFX}
  JSR Sound_Play
  LDA $30
  CMP #1
  BNE .done
.round:
  ; Round the accumulated velocity once on release.
  LDA {W_BOUNCE}
  BPL +
  INC {W_DX}
+
  JMP Wire_Momentum

; Shared upward launch for terrain jumps and Balloon dismounts.
Wire_JumpOff:
  LDA #1
  STA $30
  STA $0498
  LDA #5
  STA $03F0
  LDA #0
  STA $03D8
  LDA #{W_RELEASE_SFX}
  JMP Sound_Play

; Use MM4's own collision moves for both the pull and the stop. Correct
; vertical drift on the next physics tick instead of writing player Y.
Wire_Wall:
  LDA #1
  STA $0498
  LDA {W_AX}
  CMP #6
  BCC .height
  LDA #4
  BIT {W_SX}
  BPL +
  LDA #$FC
+
  STA {W_DX}
  JSR Wire_Momentum
.height:
  LDA {W_AY}
  CMP #2
  BCC .level
  LDA #2
  BIT {W_SY}
  BMI .set
  LDA #$FE
  BNE .set
.level:
  LDA #0
.set:
  STA $03F0
  LDA #0
  STA $03D8
  RTS

Wire_Coast:
  LDA $14
  AND #$40
  BEQ +
  JSR Wire_Reset
  JMP Wire_Start
+
  LDA $30
  CMP #1
  BEQ +
  JMP Wire_Reset
+
  LDA #1
  STA $0498
  LDA {W_FRAME}
  AND #7
  BNE Wire_Momentum
  LDA {W_DX}
  BEQ Wire_Momentum
  BMI +
  DEC {W_DX}
  JMP Wire_Momentum
+
  INC {W_DX}
Wire_Momentum:
  LDA {W_DX}
  BEQ .done
  LDA $03A8
  PHA
  LDA $03C0
  PHA
  LDA #0
  STA $03A8
  TAX
  LDA {W_DX}
  JSR Wire_Abs
  STA $03C0
  BIT {W_DX}
  BMI .left
  LDY #0
  JSR $F000
  JMP .restore
.left:
  LDY #1
  JSR $F049
.restore:
  BCC +
  LDA #0
  STA {W_DX}
+
  PLA
  STA $03C0
  PLA
  STA $03A8
.done:
  RTS

; Add cable links to the normal OAM build in either draw order.
Wire_Draw:
  LDA {W_STATE}
  CMP #8
  BCC +
  JMP Balloon_Draw
+
  LDX $97
  BNE +
  RTS
+
  LDA {W_STATE}
  CMP #6
  BNE +
  RTS
+
  LDA {W_X}
  SEC
  SBC $FC
  STA $00
  LDA {W_Y}
  STA $01
  LDA {W_STATE}
  CMP #5
  BNE +
  JMP Wire_Explosion
+
  CMP #4
  BEQ .done
  CMP #3
  BNE .cable
  LDA {W_CRIT}
  BEQ .cable
  LDA {W_FRAME}
  AND #15
  STA $02
  LDA $01
  PHA
  SEC
  SBC $02
  SBC #9
  STA $01
  LDA #$7B
  JSR Wire_Dot
  PLA
  STA $01
  CPX #0
  BEQ .done
.done:
  RTS
.cable:
  LDA $A0
  CMP #5
  BNE .done
  ; Screen-space vector to the hand. Choose the claw from the live
  ; angle, since the player can swing past the point of attachment.
  LDA $0330
  SEC
  SBC {W_X}
  STA $02
  JSR Wire_Abs
  STA $04
  LDA $0378
  SEC
  SBC {W_Y}
  STA $03
  JSR Wire_Abs
  STA $05
  LDA #0
  BIT $02
  BMI +
  ORA #$40
+
  BIT $03
  BPL +
  ORA #$80
+
  STA $06
  LDY #0                       ; right
  LDA $04
  LSR
  CMP $05
  BCS .head
  LDY #4                       ; up
  LDA $05
  LSR
  CMP $04
  BCS .head
  LDY #8                       ; up-right
.head:
  STY $07
  LDA {W_STATE}
  CMP #3
  BNE .claw
  ; The enemy itself is the endpoint. Keep its face unobscured.
  JMP .links
.claw:
  ; Draw four claw quadrants, mirroring their placement and art.
  LDA #0
  STA $08
.jaw:
  LDA $08
  EOR $06
  AND #$40
  BEQ .left
  LDA $00
  JMP .x
.left:
  LDA $00
  SEC
  SBC #8
.x:
  CMP #249
  BCS .next
  STA $0203,x
  LDA $08
  EOR $06
  BMI .bottom
  LDA $01
  SEC
  SBC #8
  JMP .y
.bottom:
  LDA $01
.y:
  SEC
  SBC #1
  CMP #239
  BCS .next
  STA $0200,x
  LDA $06
  STA $0202,x
  TYA
  CLC
  ADC #$90
  STA $0201,x
  INX
  INX
  INX
  INX
  STX $97
  BNE .next
  RTS
.next:
  INY
  LDA $08
  CLC
  ADC #$40
  STA $08
  BNE .jaw
.links:
  ; Subdivide by a power of two, retaining fractional pixels so long
  ; diagonal chains meet both endpoints. One link every 4-8 pixels.
  LDA $04
  CMP $05
  BCS +
  LDA $05
+
  CMP #13
  BCS +
  RTS
+
  LDY #1
  CMP #17
  BCC .steps
  INY
  CMP #33
  BCC .steps
  INY
  CMP #65
  BCC .steps
  INY
.steps:
  LDA #1
  STA $08
  LDA #0
  STA $09
  STA $0A
.divide:
  ASL $08
  LDA $02
  CMP #$80
  ROR $02
  ROR $09
  LDA $03
  CMP #$80
  ROR $03
  ROR $0A
  DEY
  BNE .divide
  LDA #$80
  STA $0B
  STA $0C
  LDY $07
  LDA Wire_Link,y
  STA $0D
.loop:
  DEC $08
  BEQ .stop
  CLC
  LDA $0B
  ADC $09
  STA $0B
  LDA $00
  ADC $02
  STA $00
  CLC
  LDA $0C
  ADC $0A
  STA $0C
  LDA $01
  ADC $03
  STA $01
  ; Alternate long flat links across frames (8 sprites per line).
  LDA $07
  BNE .emit
  ; Skip links already inside Mega Man. Spread the others between
  ; the two OAM orders to leave room for his body and the claw.
  LDA $08
  CMP #2
  BCC .stop
  LDA $04
  CMP #41
  BCC .emit
  LDA $08
  EOR {W_FRAME}
  AND #1
  BNE .loop
.emit:
  LDA $0D
  JSR Wire_Dot
  LDA $06
  ORA #1
  DEX
  DEX
  STA $0200,x
  INX
  INX
  CPX #0
  BNE .loop
.stop:
  RTS
Wire_Link:
  db $9C,0,0,0,$9D,0,0,0,$9E

Wire_Explosion:
  LDY #7
.loop:
  LDA {W_X}
  SEC
  SBC $FC
  CLC
  ADC Wire_BurstX,y
  STA $00
  LDA {W_Y}
  CLC
  ADC Wire_BurstY,y
  STA $01
  LDA {W_TIME}
  CMP #16
  BCC +
  LDA #15
+
  LSR
  LSR
  CLC
  ADC #$63
  JSR Wire_Dot
  CPX #0
  BEQ .end
  DEY
  BPL .loop
.end:
  RTS
Wire_BurstX:
  db -4,4,-4,4,0,0,12,-12
Wire_BurstY:
  db -4,-4,4,4,-12,12,0,0
Wire_Dot:
  STA $0201,x
  CMP #$92
  LDA #1
  BCC +
  LDA #0
+
  STA $0202,x
  LDA $00
  SEC
  SBC #4
  STA $0203,x
  LDA $01
  SEC
  SBC #5
  STA $0200,x
  INX
  INX
  INX
  INX
  STX $97
  RTS
  warnpc $9700
org $9700
Wire_SquareLo:
  db $00,$01,$04,$09,$10,$19,$24,$31,$40,$51,$64,$79,$90,$A9,$C4,$E1
  db $00,$21,$44,$69,$90,$B9,$E4,$11,$40,$71,$A4,$D9,$10,$49,$84,$C1
  db $00,$41,$84,$C9,$10,$59,$A4,$F1,$40,$91,$E4,$39,$90,$E9,$44,$A1
  db $00,$61,$C4,$29,$90,$F9,$64,$D1,$40,$B1,$24,$99,$10,$89,$04,$81
  db $00,$81,$04,$89,$10,$99,$24,$B1,$40,$D1,$64,$F9,$90,$29,$C4,$61
  db $00,$A1,$44,$E9,$90,$39,$E4,$91,$40,$F1,$A4,$59,$10,$C9,$84,$41
  db $00,$C1,$84,$49,$10,$D9,$A4,$71,$40,$11,$E4,$B9,$90,$69,$44,$21
  db $00,$E1,$C4,$A9,$90,$79,$64,$51,$40,$31,$24,$19,$10,$09,$04,$01
Wire_SquareHi:
  db $00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00
  db $01,$01,$01,$01,$01,$01,$01,$02,$02,$02,$02,$02,$03,$03,$03,$03
  db $04,$04,$04,$04,$05,$05,$05,$05,$06,$06,$06,$07,$07,$07,$08,$08
  db $09,$09,$09,$0A,$0A,$0A,$0B,$0B,$0C,$0C,$0D,$0D,$0E,$0E,$0F,$0F
  db $10,$10,$11,$11,$12,$12,$13,$13,$14,$14,$15,$15,$16,$17,$17,$18
  db $19,$19,$1A,$1A,$1B,$1C,$1C,$1D,$1E,$1E,$1F,$20,$21,$21,$22,$23
  db $24,$24,$25,$26,$27,$27,$28,$29,$2A,$2B,$2B,$2C,$2D,$2E,$2F,$30
  db $31,$31,$32,$33,$34,$35,$36,$37,$38,$39,$3A,$3B,$3C,$3D,$3E,$3F


; Slot 5 alone loads this CHR page. Keep stock bank 3 intact.
bank $28
org $BBE9
  db $46,$01,$98,$19,$FF
bank $46
org $9800

; Claw, right
  db $00,$01,$06,$09,$17,$7C,$84,$B4,$00,$00,$01,$07,$0C,$08,$78,$78
  db $00,$F8,$04,$FA,$FA,$0E,$04,$00,$00,$00,$F8,$FC,$0C,$04,$00,$00
  db $F4,$FC,$7C,$17,$09,$06,$01,$00,$78,$78,$08,$0C,$07,$01,$00,$00
  db $00,$04,$0E,$FA,$FA,$04,$F8,$00,$00,$00,$04,$0C,$FC,$F8,$00,$00
; Claw, up
  db $00,$1C,$26,$5C,$58,$58,$58,$58,$00,$00,$1C,$38,$30,$30,$30,$30
  db $00,$38,$64,$3A,$1A,$1A,$1A,$1A,$00,$00,$38,$1C,$0C,$0C,$0C,$0C
  db $58,$28,$2F,$14,$0D,$05,$04,$03,$30,$10,$18,$0F,$03,$03,$03,$00
  db $1A,$14,$F4,$68,$F0,$E0,$E0,$C0,$0C,$08,$18,$F0,$C0,$C0,$C0,$00
; Claw, up-right
  db $00,$07,$08,$17,$2C,$2C,$2C,$2C,$00,$00,$07,$0C,$18,$18,$18,$18
  db $00,$E0,$10,$E0,$00,$0C,$0A,$0A,$00,$00,$E0,$00,$00,$00,$04,$04
  db $2C,$16,$13,$29,$5E,$3D,$18,$00,$18,$0C,$0E,$1F,$39,$18,$00,$00
  db $0A,$0A,$FA,$E4,$08,$F0,$00,$00,$04,$04,$0C,$F8,$F0,$00,$00,$00
; Horizontal, vertical and diagonal chain links
  db $00,$00,$7E,$87,$FF,$7E,$00,$00,$00,$00,$00,$7E,$42,$00,$00,$00
  db $18,$2C,$2C,$2C,$2C,$3C,$3C,$18,$00,$18,$10,$10,$10,$10,$18,$00
  db $06,$09,$16,$2C,$58,$B0,$E0,$40,$00,$06,$0C,$18,$30,$60,$40,$00
  db $00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00,$00
  warnpc $9901
