# Axial scale required to reconcile the GFRP crack fronts

At nominal transverse alignment, a simultaneous fit of all five
pre-edge 50 N·m DEM_02 images requires an axial scale deviation of
**71.845%** in at least one image, with 25 µm axial reading allowance
per frame. A single scale shared by all images requires **75.190%**.
The independent-scale witness applies factors between 0.28155 and
0.38627. The fit permits one affine correction and one shared
reading-error field per image across all cycle intervals.
[Published demonstrator benchmark](https://vbn.aau.dk/en/publications/benchmark-test-for-mode-i-fatigue-driven-delamination-in-gfrp-com/) ·
[Source coupon projection](gfrp-spatial-drive-span-findings.md)

| 50 N·m cycle pair | Nominal minimum with independent scales (%) | Nominal minimum with common scale (%) | Minimum with independent ±5 mm shifts enclosed in (%) |
|---|---:|---:|---:|
| 163–452 | 71.845 | 75.190 | 23.952–71.098 |
| 452–682 | 63.256 | 63.256 | 0.177–56.055 |
| 682–932 | 70.695 | 71.598 | 18.857–67.997 |
| 932–5902 | 0 | 0 | — |

Nominal minima are rounded to three decimals and shifted intervals
are rounded outward. The interval lower endpoints
cover the entire translation box. Their upper endpoints come from
attaining fits at particular translations. Each shifted interval
is wider than the registered target of 0.01 percentage points.
For a simultaneous five-frame fit with independent translations,
the first interval's lower bound and the nominal joint witness give
a conservative **23.952–71.846%** enclosure. The three registered
40 N·m control pairs fit at zero scale deviation with nominal shifts.
[Exact scale witnesses and shifts](../../../../successors/gfrp-axial-scale-v1.0.2/results/study.json)

The calculation admits the whole connected coupon-rate projection
at each transverse position. The independent audit checked 141
exact primal and dual probes, 176,825 strip knots, and all 63
rectangles in the three shift covers. It reconstructed the shared
reading corrections at the joint nominal witness.
[Numerical method](../../../../successors/gfrp-axial-scale-v1.0.2/README.md) ·
[Independent audit](../../../../successors/gfrp-axial-scale-v1.0.3/results/audit.json)

Two first attempts stopped on a variable-shadowing error and a
full-tableau pivot budget. The completed successor uses restricted
basis proposals with exact verification on every original row.
A separate audit reader fixes the fractional coordinate decoding
on the preserved numerical capture.
[First failure](../../../../successors/gfrp-axial-scale-v1/results/failure.json) ·
[Pivot refusal](../../../../successors/gfrp-axial-scale-v1.0.1/results/failure.json) ·
[Audit correction](../../../../successors/gfrp-axial-scale-v1.0.3/README.md) ·
[Verification](gfrp-axial-scale-verification.json)

These deviations are required under the authored calibration model.
The recorded fronts provide no direct measurement of such a camera
error. Corrected edge clearance, local fracture energy, and rotation
remain outside this comparison.

## Replay from the owner repository

```sh
python3.11 -B successors/gfrp-axial-scale-v1.0.2/run_scale.py replay \
  --freeze-sha256 8041ed0b96eebd0e430a0b6234ad7c0b32f9047215112236b304561caf4e73ff \
  --study-sha256 945ed6a2b2547309a4b50531295cdf1d4b1da37d5fcf7af5bbe781a3a428a34e
python3.12 -B successors/gfrp-axial-scale-v1.0.3/run_audit.py replay \
  --freeze-sha256 7168b99796386a77682b8d730d5ae9b0b8f7c90e9715b4a95849bf7d71d2e4a2 \
  --audit-sha256 6365b50f5802364c32c0b8fe97a6e10666d4a5bd6d91cb8aa67b978bd0d7c949
```
