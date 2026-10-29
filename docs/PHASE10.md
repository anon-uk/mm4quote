# Phase 10: Booster 2.0 and reachability audit

The passive Booster is implemented in `hack/booster.asm`; it replaces menu access
to Rush Coil and Jet. User reaffirmed: Cossack 2 uses native Rush Jet reskinned
as flying Balrog, retaining Jet movement, riding and energy behaviour. This
section does not need to be redesigned around Booster-only traversal. This audit
is in progress: neither a complete Cossack 2 route nor a full-game playthrough
has been established.

## Verified controls and opening route

Run `python3 -I tools/verify_booster.py` in the configured environment. It starts
Cossack 2 through the existing stage-selection fixture (stage ID 9, checkpoint
0), then uses only controller input. It never writes position, health, movement
state, fuel, ownership or checkpoints during a route. Fortress unlocking is not
part of this fixture.

The opening has a centre gap above the starting floor. An ordinary jump alone
was insufficient in the exploratory route. The verified alternative uses the
passive Booster and leaves Polar Star equipped:

| Step | Input | Frames |
|---|---|---:|
| Let the first ground update run | none | 2 |
| Jump into the centre gap | A | 14 |
| Release jump | none | 1 |
| Boost upward through the gap | Up+A | 13 |
| Release boost | none | 1 |
| Cross left over the ledge | Left+A | 18 |
| Land on the ledge and refill fuel | Left | 18 |
| Approach the left ladder | Left | 6 |
| Jump, release, then boost toward the ladder | A / none / Up+A | 10 / 1 / 45 |
| Climb and finish the vertical transition | Up | 220 |

The endpoint is the first upper room, player X `$0128`, state standing, full
base HP, full fuel and Polar Star equipped. This route establishes the opening
ascent, including normal terrain collision, a landing/refill, ladder attachment
and a vertical room transition. A separate continuation below verifies the next room and ceiling corridor;
the later Balrog section remains unverified.

Separate cases cover rightward flight onto the opposite ledge, switching from
up to down in the air, stopping on release, all sixty fuel frames, rejection of
an empty-fuel restart, and a safe landing/refill. The exhaustion case deliberately
holds upward against the opening ceiling; it tests fuel, not maximum range.

The `start_stage` helper returns at the landing transition. Booster SRAM is
initialized by the next ground-state update, so the entry-state assertion waits
two frames. An assertion sampled before that update initially failed; no ROM
change was needed. All movement after the starting fixture remains natural.

## Evidence

Mesen results: all 21 checks passed on the expanded final run. Logs are
`build/reachability/booster-final-mesen.log`; the earlier entry-sampling failure is
retained in `booster-initial-mesen.log`. Screenshots:
`build/shots/booster_cossack2_opening.png` and `booster_down.png`.
The ROM is `42722e0fe8d208b25eb1556e5f8ab95f20a1afe3`; this audit adds tests and
notes without changing the game.

Exploratory cynes scripts and screenshots under `build/reachability/` helped
find input timing and are not pass/fail evidence. The generated collision contact
sheet over-reads past Cossack 2's actual screen list, ending before index `$12`;
its later panels are unrelated data and must not be used as stage maps.

## Remaining route work

- Continue Cossack 2 from the ceiling corridor exit (player X `$02F3`, Y 69)
  into the horizontal section and remaining transitions; identify and traverse
  the intended Balrog section.
- Record a route through each fortress stage and each Robot Master stage,
  including weapon/adaptor sections, ladders and underwater passages. Existing
  stage-start checks prove only landing, not completion.
- Exercise the one-tile passages listed in `docs/slide_audit.txt` with actual
  terrain and controller input; the static inventory is not a traversal proof.
- Check required high ledges and long gaps with ordinary Booster fuel. If a
  route attempt fails, compare vanilla MM4 and try alternate timing before
  changing terrain, physics or the approved fuel budget.

Existing `tools/verify_balrog.py` verifies restricted menu availability, summon,
art, native flight, passenger transport on a flat test section, and Rush Marine
entry underwater. Those checks remain valuable, but are not a complete Balrog
stage route.


## Upper-room continuation

`python3 -I tools/verify_cossack2.py` replays a controller-only route from the
stage start through the opening, the next room's two enemies, the second ladder
and the ceiling corridor above the spike pit. All four Mesen checks passed.

This fixture sets stage 9 and cleared-boss mask `$FF` **before** stage
initialization. It represents the rewards already earned by ordinary fortress
entry; it does not prove natural unlocking. The route selects Lv1 Blade through
the menu, throws it upward from the first upper-room ledge, then jumps and throws
horizontally. Both enemies are cleared before the next upward boost. It climbs
the ladder, jumps and boosts right through the ceiling corridor.

The verified endpoint is X `$02F3`, Y 69, with 28 base HP, 16 reserve HP and all
three stars still present. No post-initialization RAM writes, enemy weakening,
health refill fixture or infinite Booster fuel are used. This establishes passage
to the corridor's right-hand exit, where the camera begins following the next
horizontal room; it does not establish a safe landing or completion of that next
room. The complete input sequence is in the test script. Evidence is in
`build/reachability/cossack2-upper-mesen.log` and
`build/shots/cossack2_upper_route.png`.

Several earlier exploratory attempts took contact knockback and fell back down
the opening. Those failures did not establish a softlock. No physics, terrain,
weapon damage or Jet/Balrog behaviour changes were needed for the verified route.
