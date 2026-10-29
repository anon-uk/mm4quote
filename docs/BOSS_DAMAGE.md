# Boss damage review

Prepared 2026-10-29 from the current weapon implementation (base commit
`3b1886e`). No damage or boss invulnerability settings have been changed.

## Current damage

These are HP lost **per accepted hit**, not total damage per shot or damage per
second. The eight Robot Masters have 28 HP. All seven Cave Story weapons use the
same vulnerability table, so there is no elemental weakness order. A boss can
still block a shot or be invulnerable during its normal behaviour.

| Weapon | Lv1 | Lv2 | Lv3 | Additional behaviour |
|---|---:|---:|---:|---|
| Polar Star | 1 | 2 | 4 | One hit per bullet. |
| Snake | 4 | 6 | 8 | One hit per bullet; travels through terrain. |
| Fireball | 2 | 3 | 3 | Two bullet lives do not guarantee two accepted boss hits. |
| Missile Launcher | 1 | 1 | 1 | Damage comes from the explosion; the missile itself deals 0. Multiple explosions depend on timing and invulnerability. |
| Bubbler | 1 | 2 | 2 | Lv3 released spines deal 3. |
| Blade | 15 | 6 | 1 | Lv2 has three bullet lives; Lv3 stops dealing body damage after its first hit and generates slashes dealing 1 or 2 on active frames. |

The Spur uses charge states rather than permanent weapon levels:

| Spur shot | Initial head hit | Trail hit |
|---|---:|---:|
| Uncharged press | 4 | None |
| Release at Lv2 (laser level 1) | 4 | 3 |
| Release at Lv3 (laser level 2) | 8 | 6 |
| Release at full charge (laser level 3) | 12 | 11 |

The laser head's damage decreases as its hit counter is spent. A head hit and a
trail hit cannot simply be added together: the boss's invulnerability and the
order of collision checks determine which hits are accepted. The current tail
can damage again if the boss becomes vulnerable while still overlapping it.

## Balance decision

The implementation retains Mega Man 4's boss hit invulnerability. Cave Story
allows repeated overlap damage more freely; copying its per-hit numbers does
not preserve its effective damage against these bosses.

- Missile explosions can lose much of their repeated-hit damage to that
  invulnerability. Increasing missile count alone does not guarantee proportional
  damage against a boss.
- Blade Lv1 can remove more than half a Robot Master's HP in one clean hit.
  Its lower levels being strong is part of Cave Story's weapon design, but the
  28-HP boss scale makes the effect particularly large here.
- Removing invulnerability globally could make slashes, explosions and the Spur
  kill bosses very quickly. Changing it needs separate testing and user review.

Recommendation: review the existing per-hit values first. If playtesting calls for
rebalancing, prefer explicit boss-only tuning for the affected weapons while
preserving normal enemy behaviour and boss invulnerability. This is a proposal;
no balance change is applied by this document.

## Evidence and limits

Sources: `hack/weapons.asm` (`Quote_DamageBank`, `Quote_Damage46`,
`Quote_CSDamage`), `hack/blade.asm` (`Quote_BladeDamage`), `hack/spur.asm`
(`Quote_SpurDamage`, `Quote_SpurTailDmg`), and CSE2's `src/Bullet.cpp`
(`gBulTbl`). See `docs/PHASE8.md` for implementation differences from Cave Story.

The CPU weapon suite checks all seven weapons at three levels against all eight
Robot Master types, with separate dynamic bullet checks. The static Spur entries
represent laser levels, not the uncharged/charged distinction in the table above.

Validation completed on 2026-10-29, with the ROM unchanged from onboarding:

| Check | Result |
|---|---|
| `tools/test_weapons.py` | 131 checks passed |
| `tools/verify_damage.py` | 27 checks passed, all eight Robot Masters covered |
| `tools/verify_missile.py` | 22 checks passed |
| `tools/verify_bubbler.py` | 20 checks passed |
| `tools/verify_blade.py` | 19 checks passed |
| `tools/verify_spur.py` | 25 checks passed |

Logs are under `build/handoff/`. Representative missile, Bubbler, Blade and Spur
screenshots were inspected. In particular the Blade Lv1 Bright Man fixture
recorded HP 28 -> 13; the missile fixtures recorded HP 28 -> 27 and 28 -> 26.
These are observed results of each fixture, not predictions of damage per shot.

`verify_damage.py` measures exact HP drops for Polar Star, Snake and
Fireball on all eight bosses. The four newer weapon scripts check their behaviour
and representative boss fights, but do not establish exact damage for every
weapon, level and boss combination. Fortress bosses and complete playthrough
balance are outside this validation's coverage.
