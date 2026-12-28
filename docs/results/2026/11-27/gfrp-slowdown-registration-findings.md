# Combined registration margins for GFRP crack slowdown

With independent transverse shifts up to **5 mm** per frame and
zero axial shift, both 40 N·m demonstrators still slow in all four
successive-rate comparisons across their common recorded width.
The smallest margin belongs to the second transition of **DEM_03**.
There, a uniform axial offset allowance of about **0.05766 mm**
per frame can erase strict slowing at one point. With zero transverse
shift, that transition needs about **0.88581 mm** per frame.
[Carreras et al. benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Earlier spatial comparison](gfrp-spatial-growth-findings.md)

| Demonstrator and cycle checkpoints | Axial margin at 0 mm lateral (mm) | Axial margin at ±1 mm lateral (mm) | Axial margin at ±5 mm lateral (mm) | Transverse-only crossing (mm) |
| --- | ---: | ---: | ---: | ---: |
| DEM_03, 10,010–51,010–150,010 | 2.48080 | 2.27578 | 1.32578 | >10 |
| DEM_03, 51,010–150,010–475,010 | 0.88581 | 0.76397 | 0.05766 | (5.356445, 5.357056] |
| DEM_04, 10,005–50,005–150,005 | 1.77426 | 1.49931 | 0.64270 | >10 |
| DEM_04, 50,005–150,005–475,005 | 1.86356 | 1.75637 | 1.37113 | >10 |

An axial allowance strictly below its threshold preserves
strict slowdown throughout the stated domain. At the threshold,
one trajectory makes the two rate estimates equal. Thresholds in
the table are rounded. The retained values and witnesses are exact.
In the most sensitive case at ±5 mm transverse displacement, the
target sits at 50.894 mm and the three contributing coordinates
are approximately 45.894, 55.894 and 45.894 mm.

At ±5 mm the nominal strip is less sensitive than the full width
for both first transitions. Restricting the target to this strip
raises the axial threshold from 1.326 to 2.169 mm for DEM_03 and
from 0.643 to 1.655 mm for DEM_04. The two later transitions already
have their lowest margin at a target inside the strip. Shifted source
coordinates remain inside their own measured profiles.

The computation checks every event where the set of admissible
profile knots changes. An independent reader reconstructs the minima
and their witnesses from the literal CSV rows. The middle frame
is shared by the two rate estimates.

The shifts are assumptions on eight processed frames from two
demonstrators. The comparison leaves actual registration error,
nonuniform distortions, a causal role for reinforcement and physical
fatigue qualification unresolved.
[Frozen method](../../../../successors/gfrp-slowdown-registration-v1/README.md) ·
[Exact results](../../../../successors/gfrp-slowdown-registration-v1/results/study.json) ·
[Verification](gfrp-slowdown-registration-verification.json)
