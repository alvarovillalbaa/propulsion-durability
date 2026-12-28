# One static camera tilt leaves a residual in the two GFRP load phases

Allowing a static relative tilt between DEM_03 and DEM_04 lowers the
infimum of the axial translation halfwidth from **0.420343 mm** to
**0.071083 mm** across both load phases. The simultaneous optimum uses a
relative axial tilt of about **−0.789819 mm at the right edge** of the
50–100 mm strip, relative to its center. That corresponds to about
**1.579639 mm edge to edge**. The infimum is open under strict advance.

Each phase separately admits a fit with zero per-image translation
using a phase-specific tilt within ±1 mm. A single tilt across
both phases requires a positive translation allowance. The same
simultaneous limit holds even if the two phases can use independent
clocks. Two pairs of crossing profiles give this stronger lower bound.
Their four possible strict time orders all fail at the exact infimum.
The paired shapes also exclude equal-time fits under affine correction.
With zero translation, the lower-load pair permits an edge tilt between
about −0.58643 and −0.53422 mm, with both endpoints open. The higher-load
pair requires an edge tilt between about −1.60626 and −0.97187 mm.
The two permitted intervals are disjoint.

| Allowed absolute edge tilt (mm) | Lower-load translation infimum (mm) | Higher-load translation infimum (mm) | Shared translation infimum (mm) |
| ---: | ---: | ---: | ---: |
| 0 | 0.130044 | 0.420343 | 0.420343 |
| 0.25 | 0.064233 | 0.309526 | 0.309526 |
| 0.50 | 0.007735 | 0.199099 | 0.199099 |
| 1.00 | 0 | 0 | 0.071083 |
| Unbounded | 0 | 0 | 0.071083 |

Positive table entries round the exact open infima for display. A zero
entry has an attaining witness at zero. The same rows apply with the
registered equal-rate and bounded relative-rate clocks. The lower-load
and higher-load pairs are at 150,010 and 150,005 cycles, and at 490,366
and 490,578 cycles, respectively. The corrected audit enumerated the
clock orders again with exact arithmetic and checked 36 cases and 48
attaining witnesses.

The original capture is preserved. Its first audit split fractional
tilt labels as separate fields and stopped. The successor corrects the
reader, reproduces the original numerical capture byte for byte, and
records the two-pair certificate. The model tests an axial correction
of archived images. Independent camera calibration and whether specimen
mechanics account for the remainder remain open.

[Original capture](../../../../successors/gfrp-autonomous-front-tilt-v1/results/study.json) ·
[Corrected audit](../../../../successors/gfrp-autonomous-front-tilt-v1.0.1/results/study.json) ·
[First audit failure](../../../../successors/gfrp-autonomous-front-tilt-v1/results/audit-failure.json) ·
[Verification](gfrp-autonomous-front-tilt-verification.json)
