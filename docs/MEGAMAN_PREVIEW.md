# Mega Man mixed-pattern preview - 2026-11-04

Selecting Skull's slot starts Quote in the boss hallway. Hold Select throughout
stage loading for the full medley. Normal damage is enabled.

Mega Man keeps a firing distance instead of constant pursuit, with committed
attacks and recovery windows. His eight weapon phases mix hops, reactive jumps,
stationary shooting, interrupted rushes and aim-once charges inspired by MM4's
Robot Masters. These are adaptations rather than native AI transplants.

At half health, volleys pair two distinct weapons permanently. Near defeat he
uses one visible E-tank, refills to31HP and resumes. A lethal hit cannot bypass
the first tank; after it is spent he can be defeated normally.

The build includes native normal/charged buster art, native weapon/landing/refill
sound cues, correct Mega Man select/entrance sprites and MEGA MAN labels, aligned
section joins and the polished four-channel Running Sky arrangement.

Verified:30 CPU checks, weapon/music checks, Mesen select/entrance captures,
one-time refill, full real-shot defeat/save/reward and paired weapons. Fight
automation protects Quote's health; natural difficulty remains unverified.

Other weapon effects remain adaptations. Full-game completion unverified.
ROM SHA1: `56dcd6161579ca7b238f38c981741d459d4737c3`

Build generators: megaman_stage.py, megaman_presentation.py, running_sky.py, then
assembly and plains_post.py / megaman_post.py / expand.py. build.sh includes this
order; full script requires the complete repository and existing dependencies.
Runtime fixtures: tools/verify_megaman.py hallway|startup|presentation|heal|sfx|boss|phase.
