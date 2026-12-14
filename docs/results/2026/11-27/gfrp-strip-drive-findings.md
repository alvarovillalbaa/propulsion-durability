# Separate coupon drive ranges for consecutive GFRP intervals

DEM_04's two pre-edge intervals are each compatible with the five-coupon
rate envelope across the full nominal reinforcement strip. Their
equivalent-drive ranges do not intersect. The first needs **251.57–285.47
J/m²** and the second needs **196.36–230.91 J/m²**. The closest endpoints
are **20.66 J/m²** apart on the interpolated coupon grid.
[Carreras et al.](https://vbn.aau.dk/ws/files/536328951/1_s2.0_S135983682300032X_main.pdf) ·
[Benchmark data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Demonstrator and archived cycles | Observed rates across strip (mm per 100,000 cycles) | Equivalent-drive intervals for full strip (J/m²) |
| --- | ---: | --- |
| DEM_03, 10,010–51,010 | 24.078–27.262 | 258.92–289.40 and 307.16–307.50 |
| DEM_04, 10,005–50,005 | 21.695–23.742 | 251.57–285.47 |
| DEM_04, 50,005–150,005 | 5.898–8.027 | 196.36–230.91 |

The joint DEM_04 comparison requires one energy coordinate across
both intervals and the complete 50–100 mm strip. To cover both
intervals even after permitting a uniform axial drift, the smallest
correction adds **17.612 mm per 100,000 cycles** to both recorded
rates. The witness is at **307.5 J/m²**, the largest admitted bin
center. The correction is defined per cycle and is shared across
positions and intervals. It is a sensitivity of the registration
model. The independently measured registration of these frames
remains open.

The rate envelope uses adjacent measured bin medians with support
from all five coupons. DEM_03 has two disjoint compatible intervals.
The separate comparison at the published 310 J/m² uses raw rows
near that value. The inverse coupon grid ends at 307.5 J/m² and
retains its gaps. Three later intervals fail the endpoint geometry
guard and remain visible without equivalent-drive results.
[Earlier coupon comparison](gfrp-coupon-demonstrator-findings.md) ·
[Exact strip results](../../../../successors/gfrp-strip-drive-v1.0.1/results/study.json)

The first audit rejected a space after the last semicolon in the
publisher's coupon files. The correction uses the previously verified
text adapter and reproduces every value from the first capture. The
independent audit checks 135 shared bin medians, 7,356 merged front
knots and 9,100 coupon-pair cells. Local energy release, fatigue life
and the causal effect of the reinforcement remain unverified.
[First audit failure](../../../../successors/gfrp-strip-drive-v1/results/audit-failure.json) ·
[Verification](gfrp-strip-drive-verification.json)
