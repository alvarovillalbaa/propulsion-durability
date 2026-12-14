# How much ordered GFRP growth reversal survives image error?

At 4 mm of equivalent axial bow and independent transverse shifts of
±5 mm, the two 40 N·m GFRP demonstrators retain a sharp ordered growth
margin of about 37 mm². Both still have a positive margin when each
adjacent change is divided by its own elapsed cycle count. The 50 N·m
history has an admissible trajectory with no ordered reversal under the
same error model.

| Specimen | Nominal torque | Amount (mm²) | Rate (mm² per 100,000 cycles) | Bow where the margin reaches zero (mm) |
|---|---:|---:|---:|---:|
| DEM_02 | 50 N·m | 0 | 0 | 0 |
| DEM_03 | 40 N·m | 37.581 | 24.246 | 5.670254 |
| DEM_04 | 40 N·m | 36.922 | 20.912 | 5.440576 |

The table rounds the exact rationals. Amount and rate use a 4 mm bow.
The zero crossing varies bow continuously over 0–8 mm. The 50 N·m
comparator already admits a zero margin at zero bow when independent
transverse shifts are allowed. This comparison does not isolate torque.

Let contrast be projected extension area in the outer quarters
minus extension area in the center half, over the same 135 mm
interior span. For each admissible history, pair an adjacent contrast
increase with a later adjacent decrease. Take the smaller magnitude
in each pair and keep the largest, including zero. The reported margin
is the minimum of that quantity over admissible histories. In DEM_03,
each admissible history has an ordered pair whose two directions
reach at least the exact margin shown rounded above. The pair can
depend on the admissible history. Rate
uses each interval's actual elapsed cycles and can select a different
pair. The previous curvature analysis found that all 14 individual
adjacent sign intervals from the two 40 N·m histories include zero at
this bow. [Curvature findings](crack-front-curvature-findings.md)

The study uses the 24 archived fronts from the three demonstrators.
For each checkpoint it inherits the parent's attainable contrast
interval and enlarges it by ±33.75 mm² per mm of equivalent bow.
The calculation lets each image vary independently inside that
interval. At the five recorded bow values it saves an attaining
contrast history for each metric and camera-shift arm. It also
retains each exact affine piece. The independent audit tested
feasibility and ruled out any infinitesimal reduction of positive
margins at all 5,603 candidate knots across the 12 envelopes. It
checked 60 attaining histories, 480 pivot bounds and equality with
the 12 parent zero crossings.
[Method](../../../../successors/crack-front-reversal-strength-v1/README.md) ·
[Exact results](../../../../successors/crack-front-reversal-strength-v1/results/study.json) ·
[Independent audit](../../../../successors/crack-front-reversal-strength-v1/results/audit.json)

Rate is a change in **projected spatial growth contrast** divided
by elapsed cycles between archived images. The data leave absolute
local crack speed, behavior between checkpoints, camera calibration,
fracture-energy laws and transfer to other structures unresolved.
[Carreras et al. benchmark, CC BY 4.0](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Verification](crack-front-reversal-strength-verification.json)
