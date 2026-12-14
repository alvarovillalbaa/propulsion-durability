# How lateral registration changes the GFRP reversal certificate

For the **50 N·m** specimen, one shared lateral displacement and
common axial bow leave a minimum ordered outer-to-center
contrast rate between **1,752.410 and 1,752.660 mm² per 100,000
cycles**. An allowed lateral residual of **1.25 mm per image**
already admits a history with zero ordered reversal, with the
same common axial bow. The two **40 N·m** repeats retain positive
lower bounds throughout the registered error arms.
[Versioned GFRP benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Frozen method](../../../../successors/crack-front-shift-span-v1/README.md)

All shifts stay within ±5 mm. The residual radius limits each
image's offset from one unknown center, so the largest minus
smallest shift across the history is at most twice that radius.
The axial bow has the same ±4 mm equivalent displacement cap
as the preceding analysis. The rate measures an earlier
outer-dominant increment followed by a later center-dominant
increment, with each divided by its own elapsed cycle count.
[Axial bow predecessor](crack-front-bow-drift-findings.md)

## Minimum ordered contrast rate

Rates are in mm² per 100,000 cycles, with bounds rounded outward.
Axial drift is in equivalent bow mm per 100,000 cycles. A zero
cell has an explicit feasible history with zero ordered rate.

| Specimen | Axial drift | Shared shift | ±1.25 mm residual | ±2.5 mm residual | Independent shifts |
| --- | --- | ---: | ---: | ---: | ---: |
| DEM_02, 50 N·m | 0 | 1752.410–1752.660 | 0 | 0 | 0 |
| DEM_02, 50 N·m | 2 | 1684.910–1685.160 | 0 | 0 | 0 |
| DEM_02, 50 N·m | Independent bow | 0 | 0 | 0 | 0 |
| DEM_03, 40 N·m | 0 | 261.120–261.338 | 245.941–246.133 | 236.142–236.357 | 231.578–231.579 |
| DEM_03, 40 N·m | 2 | 193.620–193.838 | 178.441–178.633 | 168.642–168.857 | 164.078–164.079 |
| DEM_03, 40 N·m | Independent bow | 39.032–39.033 | 32.751–32.884 | 26.723–26.963 | 24.245–24.246 |
| DEM_04, 40 N·m | 0 | 161.335–161.573 | 155.125–155.270 | 151.782–151.974 | 151.518–151.519 |
| DEM_04, 40 N·m | 2 | 93.835–94.073 | 87.625–87.770 | 84.282–84.474 | 84.018–84.019 |
| DEM_04, 40 N·m | Independent bow | 23.354–23.577 | 21.905–22.055 | 20.953–21.168 | 20.911–20.912 |

All 36 registered cases meet the 0.25 mm² enclosure target
before rounding. Seventeen bounds coincide exactly. Each lower
certificate covers the full center range and all valley pivots.
Each upper certificate uses a feasible common center and a
signed bow history. The nine independent-shift controls recover
the previous results exactly. [Enclosures and witnesses](../../../../successors/crack-front-shift-span-v1/results/study.json)

The sensitivity reuses 24 projected fronts from three laboratory
histories. The critical residual for DEM_02 between the shared
and ±1.25 mm cases remains unlocalized. Actual image registration,
physical crack kinetics and transfer to propulsion hardware
remain unverified. [Verification](crack-front-shift-span-verification.json)
