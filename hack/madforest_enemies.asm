; Castlevania III: Mad Forest (stage 6) enemies, MM4 side (Claude, 2026-12-20).
; The enemies themselves are CV3's own code (hack/madforest_cv3.asm, banks $7B/$7C: spawners,
; AI scripts, movement, animation, HP, death). Each CV3 enemy that CV3 hit-tests gets an MM4
; proxy object here, placed on it every frame by CB_Proxies (bank $41): MM4 then does Mega
; Man's contact damage (knockback, invincibility) and its weapons' hits, which the bridge
; hands back to CV3 as damage (CV3's bank_96 $B4C4: its HP, stun and death flame).
; The proxy has no sprite ($0558 = 0) and no AI; its type gives the contact damage: one type
; per CV3 damage class (tools/cv3_port.py CB_DmgType: class n = n/16 of CV3's 64 HP ->
; round(n * 1.75) of MM4's 28).
; Types (Claude, 2026-12-19): stage-6-only. $38/$45/$5D/$83/$87 are live MM4 types (fortress
; map IDs $1C/$57/$6A create $45/$87/$5D, shared engine code creates $38 and $83, MM4's "poof");
; these are created only by map IDs no live stage uses ($37 <- $15, $3E <- $2E/$2F, $4E <- $36,
; $5F <- $45, $57 <- $3D/$BB, $69 <- $46/$4B) or by nothing at all ($39, $3A); only the bridge
; in bank $41 creates them now. tools/test_madforest.py checks.

incsrc ../hack/gen/cv3_bridge_defs.asm

; Map IDs (vanilla: Dive Man's stage only). Stage 6's spawn list no longer uses them (its
; enemies come from CV3's spawners); the descriptors stay valid.
define MF_M_ZOMBIE  $37
define MF_M_SPIDER  $45
define MF_T_ZOMBIE  $37         ; CV3 damage class 1 (2 HP)
define MF_T_CROW    $4E         ; class 2 (4)
define MF_T_OWL     $39         ; class 3 (5)
define MF_T_SKEL    $3A         ; class 4 (7)
define MF_T_SPIDER  $3E         ; class 5 (9)
define MF_T_BONE    $5F         ; class 6+ (11)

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
  db CB_ProxyInit
org $8753+{MF_T_ZOMBIE}
  db CB_ProxyInit>>8
org $8413+{MF_T_ZOMBIE}
  db {CB_PROXY_DMG0}            ; contact damage
org $84E3+{MF_T_ZOMBIE}
  db $00                        ; ordinary death (only if a hit outdoes the proxy's HP)
org $85B3+{MF_T_CROW}
  db $45
org $8683+{MF_T_CROW}
  db CB_ProxyInit
org $8753+{MF_T_CROW}
  db CB_ProxyInit>>8
org $8413+{MF_T_CROW}
  db {CB_PROXY_DMG1}            ; contact damage
org $84E3+{MF_T_CROW}
  db $00                        ; ordinary death (only if a hit outdoes the proxy's HP)
org $85B3+{MF_T_OWL}
  db $45
org $8683+{MF_T_OWL}
  db CB_ProxyInit
org $8753+{MF_T_OWL}
  db CB_ProxyInit>>8
org $8413+{MF_T_OWL}
  db {CB_PROXY_DMG2}            ; contact damage
org $84E3+{MF_T_OWL}
  db $00                        ; ordinary death (only if a hit outdoes the proxy's HP)
org $85B3+{MF_T_SKEL}
  db $45
org $8683+{MF_T_SKEL}
  db CB_ProxyInit
org $8753+{MF_T_SKEL}
  db CB_ProxyInit>>8
org $8413+{MF_T_SKEL}
  db {CB_PROXY_DMG3}            ; contact damage
org $84E3+{MF_T_SKEL}
  db $00                        ; ordinary death (only if a hit outdoes the proxy's HP)
org $85B3+{MF_T_SPIDER}
  db $45
org $8683+{MF_T_SPIDER}
  db CB_ProxyInit
org $8753+{MF_T_SPIDER}
  db CB_ProxyInit>>8
org $8413+{MF_T_SPIDER}
  db {CB_PROXY_DMG4}            ; contact damage
org $84E3+{MF_T_SPIDER}
  db $00                        ; ordinary death (only if a hit outdoes the proxy's HP)
org $85B3+{MF_T_BONE}
  db $45
org $8683+{MF_T_BONE}
  db CB_ProxyInit
org $8753+{MF_T_BONE}
  db CB_ProxyInit>>8
org $8413+{MF_T_BONE}
  db {CB_PROXY_DMG5}            ; contact damage
org $84E3+{MF_T_BONE}
  db $00                        ; ordinary death (only if a hit outdoes the proxy's HP)

; --- Sprite bank table (bank $3F: $DFFA + type); proxies draw nothing ---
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

; --- Weapon damage (bank $20+weapon, $B700+type), the same for every proxy type; the
;     bridge passes it to CV3 unchanged (buster 1 like CV3's leather whip) ---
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
  db 1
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
  db 2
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
  db 1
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
  db 1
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
  db 3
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
  db 1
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
  db 2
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
  db 1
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
  db 2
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
  db 1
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
  db 2

; ---------------------------------------------------------------------------------------------
bank $45
org $A000
CB_ProxyInit:                   ; (MM4's map spawn never creates a proxy; the bridge sets the
  LDA #CB_ProxyTick             ; AI pointer itself)
  STA $0588,x
  LDA #CB_ProxyTick>>8
  STA $05A0,x
CB_ProxyTick:                   ; placed by CB_Proxies (bank $41) each frame
  JMP CB_WhipContact

; --- helpers Trevor (hack/trevor.asm) uses ---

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
MF_EnemiesEnd:
