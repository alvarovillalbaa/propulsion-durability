# A whole GFRP front history retains a growth reversal under axial bow

Both 40 N·m demonstrators still require an outer-dominant growth
interval followed by a center-dominant interval when every image
can have independent transverse shifts of ±5 mm and up to **4 mm
of equivalent axial bow** across the 135 mm analysis span. At that
bow every one of their fourteen consecutive comparisons has an
interval containing zero. The cumulative comparisons constrain
the chronology even when individual intervals are unresolved.
[Frozen derivation](../../../../successors/crack-front-curvature-v1/README.md) ·
[GFRP test archive](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

The threshold is the smallest bow at which some corrected history
avoids any outer-dominant interval followed by a center-dominant
interval. The table encloses the exact thresholds and retains
the 50 N·m comparator.

| Demonstrator | Zero transverse shift (mm) | Independent ±5 mm shifts (mm) |
| --- | ---: | ---: |
| DEM_02, 50 N·m | 0.112991–0.112992 | 0 |
| DEM_03, 40 N·m | 6.324228–6.324229 | 5.670254–5.670255 |
| DEM_04, 40 N·m | 5.865199–5.865200 | 5.440576–5.440577 |

For the 40 N·m specimens, the net change from the first image to
checkpoint four is outer-dominant, and the net change from
checkpoint four to the end is center-dominant. Each segment must
contain an adjacent change with the sign of its net change.

| Demonstrator | First → fourth cycles | Outer minus center growth at 4 mm bow (mm²) | Fourth → final cycles | Outer minus center growth at 4 mm bow (mm²) |
| --- | --- | ---: | --- | ---: |
| DEM_03 | 10,010 → 475,010 | +112.74 to +724.10 | 475,010 → 670,366 | −1,023.89 to −437.72 |
| DEM_04 | 10,005 → 475,005 | +97.23 to +680.51 | 475,005 → 670,578 | −819.77 to −242.98 |

One mm of modeled bow permits a 33.75 mm² contrast error per image.
The bound follows from an integral kernel that cancels affine
registration error. A quadratic axial error attains the bound.
The study keeps a conflicting checkpoint order below each positive
threshold and a feasible corrected history at the threshold.
Independent reconstruction checks 1,008 pair and budget intervals,
60 history branches and 144 per-image witnesses.
[Kernel method](https://www.math.auckland.ac.nz/~waldron/Preprints/Peano/peano.html) ·
[Frozen result](../../../../successors/crack-front-curvature-v1/results/study.json)

The bow is a sensitivity parameter for bounded axial curvature on
the registered camera span. Actual optical curvature, mechanical
cause, physical edge behavior and transfer to propulsion components
remain open.
[Verification](crack-front-curvature-verification.json)
