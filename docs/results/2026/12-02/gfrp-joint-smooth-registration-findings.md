# Five DEM_02 images admit one coherent nominal-scale fit

The archived DEM_02 sequence admits one smooth correction and one
consistent reading function per image at nominal axial scale. The
minimum common per-image cap on the magnitude of the third derivative
is bounded by **0.0005954346–0.010461342 mm⁻²**. The first interval
still gives the strongest lower certificate among all ten frame pairs.
[Frozen calculations](../../../../successors/gfrp-joint-smooth-registration-v1/results/study.json)

The calculation uses the full 50–100 mm strip, cycles 163, 452,
682, 932 and 5902, independent transverse shifts of up to 5 mm,
and 25 µm of reading allowance per image. The rate width is
0.0004406 mm per cycle. The exact offset inequalities apply to
all ten pairs, including nonadjacent images. They certify one
reading at a given transverse position in each image rather than
separate readings for the intervals that share that image.
[Method](../../../../successors/gfrp-joint-smooth-registration-v1/README.md)

## Attaining joint corrections

| Construction | Transverse shifts | Box half-width, mm | Certified cap, mm⁻² |
|---|---|---:|---:|
| Independent smooth forms, same box width | −1.640625 mm for the first image, −1.171875 mm for the others | 1.75 | ≤ 0.039866775 |
| Independent smooth forms, zero shifts | 0 mm for all images | 0.25 | ≤ 1.999834 |
| Reused penultimate correction shape on the last image | −1.640625 mm for the first image, −1.171875 mm for the others | 1.75 | ≤ 0.010461342 |

With zero shifts, the six wider registered boxes fail on sampled
points in the 682–932 cycle interval. Even the closest failure, at
0.5 mm half-width, spans 0.243488 mm against the 0.210150 mm allowance.
The passing zero-shift candidate is a feasible upper bound for
that alignment, with the tested correction family and constants.
The continuous shape certificates cover both passing candidates
across the full strip.

The post-capture refinement kept the first four correction shapes
and tested how much of the original last-image smoothing was
needed. Copying the penultimate shape was already feasible. A
continuous envelope for the last raw front difference, together
with the earlier quartic envelopes, verifies all ten offset
inequalities. The exact graph check covered 84 simple cycles.
The refinement reduced the previous joint upper cap by 73.76%.
The constant term for the last image differs from the preceding
one by about −7.827 mm in the coordinates with the lower coupon
rate removed. The fitted offset is part of the mathematical witness.
[Verification and retained refinement](gfrp-joint-smooth-registration-verification.json)

The upper witness allows independent axial correction functions and
fitted axial constants. The archive leaves the magnitude of real
image registration errors and transfer to other specimens unmeasured.
The first-pair report contains a separate feasible pair-only cap.
[First-pair study](gfrp-smooth-registration-findings.md)

## Reproduce the verification

```sh
freeze=9119dc0c9c595f912ab26d4503b98c5833708aaf2471a009aeef92373f3a1b3f
study=1e4133a389eef79a85bf70d717ba04c55c0cfa5e020fd919b21caf039d8464ad
python3.12 -B tools/verify_joint_smooth_registration_export.py --freeze-sha256 "$freeze" --study-sha256 "$study" \
  --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
python3.12 -B tools/check_joint_smooth_blend.py --study-sha256 "$study"
```
