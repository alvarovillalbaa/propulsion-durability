# The GFRP reversal is stronger when image bow drifts slowly

With independent ±5 mm transverse shifts and a ±4 mm
equivalent axial bow cap, the exact minimum ordered rate in
the two 40 N·m GFRP repeats is **231.579** and **151.519 mm²
per 100,000 cycles** when the bow stays common across images.
It falls to **24.246** and **20.912 mm² per 100,000 cycles**
when each image can have independent bow. The third
demonstrator admits no positive guaranteed reversal in this
transverse-shift arm, even with a common bow.
[Published fatigue benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Previous independent-bow study](crack-front-reversal-strength-findings.md)

| Specimen | Common-bow rate | Rate at 2 mm drift per 100,000 cycles | Independent-bow rate | Drift where the rate reaches the independent floor |
| --- | ---: | ---: | ---: | ---: |
| DEM_02, 50 N·m | 0 | 0 | 0 | 0 |
| DEM_03, 40 N·m | 231.579 | 164.079 | 24.246 | 6.143204 |
| DEM_04, 40 N·m | 151.519 | 84.019 | 20.912 | 3.869836 |

Rates are in mm² per 100,000 cycles. The last column is in
equivalent-bow mm per 100,000 cycles. The sharp rate at any
nonnegative drift is the larger of the independent-bow rate
and the common-bow rate minus 33.75 times the drift. The same
formula holds in the three zero-transverse-shift controls.
Each of the six cases has a matched pivot and feasible
endpoint histories that certify every intermediate value.
[Continuous proof](../../../../successors/crack-front-bow-drift-v1/continuous-v1/README.md) ·
[Exact continuous results](../../../../successors/crack-front-bow-drift-v1/continuous-v1/results/study.json)

The smallest allowed drift admitting a rate of 30 mm² per
100,000 cycles or less in either 40 N·m repeat is about
**3.600550 mm per 100,000 cycles**, set by DEM_04. The
corresponding limit for DEM_03 is about 5.972704. A rate of
20 or less is inadmissible for either repeat even with
independent bow. These limits use the actual cycle spacing
of each archived image pair. [Exact point and inverse results](../../../../successors/crack-front-bow-drift-v1/results/study.json)

The analysis bounds a reversal of projected outer-minus-center
extension. The drift parameter describes the change in the
equivalent axial bow contribution to that projection. Camera
stability, behavior between recorded images, physical crack
speed and transfer to propulsion structures remain unverified.
[Verification](crack-front-bow-drift-verification.json)
