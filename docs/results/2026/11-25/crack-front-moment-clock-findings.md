# Moment scaling improves a GFRP forecast across test programs

For nine DEM_02 issue/query pairs supported by both 40 N·m donors, scaling
the clock reduced width-mean absolute error from **8.060 to 2.684 mm**.
The reduction holds in each of the 18 donor/query roles on that common
support. Each forecast used the target's three issue measurements and
the requested cycle horizon. The archived target query profile entered
only the score.
[Protocol](../../../../successors/crack-front-moment-clock-v1/protocol.json) ·
[Optical data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Donor and paired support | Roles | Persistence (mm) | Raw cycles, spatial (mm) | Scaled cycles, spatial (mm) | Scaled cycles, uniform (mm) |
|---|---:|---:|---:|---:|---:|
| DEM_03 | 9 | 13.126 | 7.463 | 2.179 | 2.523 |
| DEM_04 | 9 | 13.063 | 8.656 | 3.189 | 3.273 |
| Pooled | 18 | 13.094 | 8.060 | 2.684 | 2.898 |

The candidate maps each target cycle to about 5.338344 donor cycles
from a common initial state indexed by the center reading. It uses the
published coupon fatigue exponent of 3.753, the 50/40 moment ratio, and
the fixed-compliance approximation that energy release scales with the
square of bending moment. Each clock gives its spatial and uniform arms
the same width-mean advance. Under the scaled clock, spatial transfer
reduced mean error by a further 0.214 mm and had lower error in 13 of 18
roles. The other five comparisons did not resolve a difference.
[Benchmark paper, Table 5 and Eq. 7](https://doi.org/10.1016/j.compositesb.2023.110529) ·
[Exact forecast and support ledger](../../../../successors/crack-front-moment-clock-v1.0.1/results/study.json)

The support check admitted 23 of 56 donor roles, including five additional
roles available for DEM_04 alone. Across both donors, 26 roles started
outside the donor center range and seven reached beyond the donor clock
range. The latest recorded target checkpoint, at 310,002 cycles, fell
outside the comparison support. The clock-factor rounding contributes
less than 0.000000001 mm to each width-MAE enclosure. That enclosure
addresses computation on the fixed optical archive.

The initial capture was terminated after isolating a repeated profile-key
lookup. Its freeze and first attempt remain in the original version. The
successor resolves array keys once per weighted sum and checks equality with
the original exact kernel. The scientific evaluation uses the same inputs
and scoring specification.
[Deviation](../../../../successors/crack-front-moment-clock-v1.0.1/deviation.json) ·
[Verification](crack-front-moment-clock-verification.json)

The benchmark covers a single target from the same experimental campaign.
Moment and local compliance both affect crack-driving energy release.
Transfer across the reinforcement, instrument uncertainty, life prediction
and use on a propulsion component remain unverified.
