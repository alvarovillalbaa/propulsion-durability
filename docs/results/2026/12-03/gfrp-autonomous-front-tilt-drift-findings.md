# Minimum tilt change between GFRP load phases

With zero axial translation per image, the relative axial tilt must
change by **more than 0.385445 mm** at the right edge of the 50–100 mm
strip, measured relative to its center. Allowing **±25 µm** of per-image
translation lowers that open infimum to **0.249697 mm**. A fixed tilt
across both phases becomes feasible when the translation allowance exceeds
the exact static threshold of about **0.071083 mm**.

| Axial translation halfwidth per image (mm) | Infimum of phase-to-phase edge tilt change (mm) |
| ---: | ---: |
| 0 | 0.385445206 |
| 0.025 | 0.249697050 |
| 0.050 | 0.113948894 |
| 0.069343773 | 0.008913633 |
| 0.071082927 | 0 |

The continuous frontier has two affine segments. They meet at an allowance
of about 0.069343773 mm. The first segment reduces required edge tilt change
by about 5.430 mm per additional millimetre of translation allowance. The
second reduces it by about 5.125 mm per millimetre. The table rounds the
exact, open infima. At the final exact endpoint, zero is the infimum of
the tilt change and a strictly positive change is still required.

Two pairs of measured fronts establish the lower bound regardless of the
relative cycle clocks. One shared clock attains changes arbitrarily close
to the frontier. The same clock supplies a zero-drift fit just above the
static threshold. The audit reconstructed both affine segments from the
source data and verified ten phase-witness readbacks. The reported tilt
change describes an axial correction at the edge, with the center held
fixed. The change across the full strip is twice that amount.

These are geometric compatibility bounds for the same two archived
demonstrators. The study leaves camera drift and the physical cause of
the between-specimen differences unmeasured.

[Method](../../../../successors/gfrp-autonomous-front-tilt-drift-v1/README.md) ·
[Frozen results](../../../../successors/gfrp-autonomous-front-tilt-drift-v1/results/study.json) ·
[Verification](gfrp-autonomous-front-tilt-drift-verification.json) ·
[Static tilt predecessor](gfrp-autonomous-front-tilt-findings.md)
