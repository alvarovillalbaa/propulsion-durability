# Directional slopes narrow leading crack intervals when probes move

Allowing different rise and fall limits reduces the sharp
three-reading width from **8.649 to 7.848 mm** in the 40 to 50 N·m
transfer at modeled ±0.25 mm axial error. The interval covers all
eight reserved peaks for every allowed reading perturbation. All
eight complete profiles also fit the directional tube.
[Frozen protocol](../../../../successors/crack-front-directional-v1/protocol.json) · [Published GFRP fronts](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Donor to reserved program | Symmetric width (mm) | Directional width (mm) | Peaks covered for all offsets | Complete fronts within tube |
| --- | ---: | ---: | ---: | ---: |
| 40 to 50 N·m | 8.649 | 7.848 | 8/8 | 8/8 |
| DEM_03 to DEM_04 at 40 N·m | 8.649 | 7.646 | 4/4 | 3/4 |
| DEM_04 to DEM_03 at 40 N·m | 8.265 | 7.691 | 4/4 | 2/4 |

## Why the reading positions matter

The 40 to 50 N·m fit allows a rise of 0.199994 mm/mm and a fall of
0.260061 mm/mm, with a tube radius of 0.941775 mm. It sets the
three readings at 21.011, 69.345 and 117.678 mm across the 145 mm
span. Each shifts about 3.155 mm toward the edge with the higher
left-gap penalty. Keeping the original centers with these same
limits gives an 8.668 mm width, slightly wider than the earlier
symmetric fit. [Exact fitted limits and positions](../../../../successors/crack-front-directional-v1/results/study.json)

The reciprocal 40 N·m folds cover every peak under the specified
errors. Three of their eight complete shapes exceed their donor
tubes. The peak check therefore misses some violations of the shape
assumption. The same three whole-front violations appear with exact
readings. [All reserved profiles](../../../../successors/crack-front-directional-v1/results/study.json)

## Verification and applicability

The continuous certificate checks 566 contact points of six directed
defect functions against independently scanned constraints. The
width optimization compares 556 tube diameters across the three
folds. A separate cone-intersection calculation reconciles 256
reading-perturbation corners across both error radii.
[Derivation](../../../../successors/crack-front-directional-v1/README.md) · [Verification](crack-front-directional-verification.json)

The study reuses processed optical fronts from three demonstrators.
The slopes and tube widths describe the observed transverse coordinate
and the fitted model class. Actual reading and placement errors,
growth between checkpoints, and transfer to further specimens or
propulsion components require independent evidence.
