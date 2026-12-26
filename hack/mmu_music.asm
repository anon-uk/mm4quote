; The data centre's theme (stage 4, track $02), the stage select's (track $10) and the boss introduction's jingle (track $0F):
; the user's Mega Man Unlimited recordings (2026-12-24), tools/datacenter_music.py and tools/mmu_music.py.
; The three songs share one line of addresses from $C000, cut into pieces that lie in free places of several banks ($A000
; window): Mmu_EndLo/Hi (where each piece ends), Mmu_Bank, Mmu_AddLo/Hi (what to add to an address of the line),
; Mmu_Page (the first piece to try, by page).
; Included by hack/gen/mmu_music.asm after the headers and those tables: bank $1E, old data of track $02 ($93D9-$95FF).
; $60B3 = {MMU_SONG}.

; from Final_Try (hack/dmc_bass.asm): the byte at the song's address, hi on the stack, lo in $C1. Keeps X; Y = 0; flags = A.
; Read a dozen times a frame, each by a direct look-up (Mmu_Page: the piece at the start of each page of the line): a search
; through all pieces took 23000 cycles in the worst frame, the next interrupt came inside this one, and the game hung
Mmu_Read:
  PLA
  STA $C2
  TAY
  TXA
  PHA
  LDX Mmu_Page-$C0,y
.find:
  LDA $C1
  CMP Mmu_EndLo,x
  LDA $C2
  SBC Mmu_EndHi,x
  BCC .here
  INX
  BNE .find
.here:
  LDA $C1                       ; (carry clear)
  ADC Mmu_AddLo,x
  STA $C1
  LDA $C2
  ADC Mmu_AddHi,x
  STA $C2
  LDA #7
  STA $8000
  LDA Mmu_Bank,x
  STA $8001
  LDY #0
  LDA ($C1),y
  TAY
  LDA #7
  STA $8000
  LDA #$1F
  STA $8001
  PLA
  TAX
  TYA
  LDY #0
  ORA #0
  RTS

; a song's start ($816F): Running_Init, then the songs it does not know, by their header ($C1/$C2)
Hero_Init:
  JSR Running_Init
  LDA $C2                       ; two pages: $93, $94
  CMP #Mmu_Headers>>8
  BEQ .mine
  CMP #Mmu_HeadersEnd-1>>8
  BNE +
.mine:
  LDA #{MMU_SONG}               ; (no other song's header is in this page)
  BNE .store
+
  CMP #{HERO_HEADER_HI}         ; Hero's End (tools/heros_end.py) is in Mad Forest's table row
  BNE .rts
  LDA $C1
  CMP #{HERO_HEADER_LO}
  BNE .rts
  LDA #7
.store:
  STA $60B3
.rts:
  LDA #0
  RTS
