# One stationary distortion requires different DEM_02 registrations

At nominal axial scale, a shared distortion of all five DEM_02
images is incompatible with a third-derivative cap at or below
**0.0017578125 mm⁻²**, even with independent lateral shifts of up
to ±5 mm and free axial affine terms per image. The first pair
supplies the exclusion at that cap. At **0.00177001953125 mm⁻²**,
one set of shifts passes the selected necessary contrast checks.
The passing value concerns an outer relaxation. A common distortion
attaining unit scale remains unverified.
[Frozen calculations](../../../../successors/gfrp-shared-optics-v1/results/study.json)

The test uses the same archived pre-edge frames and growth and
reading widths as the independent-distortion study. The selected
three-point and four-point contrasts use the fixed 55–95 mm
substrip. Their exact shift domains include all source knots
and crossings. Difference constraints check whether the ten
relative-shift domains can come from the same five absolute shifts.
[Method](../../../../successors/gfrp-shared-optics-v1/README.md) ·
[Independent-distortion study](gfrp-joint-smooth-registration-findings.md)

## Necessary transverse displacement

The total shift span is the highest minus the lowest of the five
absolute translations. The post-capture analysis enumerates all
assignments of permitted relative-shift intervals. It finds these
exact minima of the contrast relaxation, rounded for display.

| Third-derivative cap, mm⁻² | Minimum total shift span, mm | Minimum centered half-span, mm |
|---|---:|---:|
| 0.00177001953125 | 8.931012 | 4.465506 |
| Approximately 0.010461341, the independent-distortion witness cap | 1.095341 | 0.547670 |

This gives a calibration target for ruling out the shared
model. For example, at the higher cap, a measured total span
below the certified minimum would exclude the shared-distortion
explanation in the registered model. The projected constraints
alone establish no feasible shared correction.

## Equal-shift controls

At equal lateral shifts, the shared function cancels from the
pair difference at any derivative cap. Three equal-shift pairs
in the earlier attaining independent-distortion alignment exceed
their allowed widths even after the best affine difference is
removed on the full 50–100 mm strip.

| Cycle pair | Optimal affine residual width, mm | Allowed width, mm |
|---|---:|---:|
| 452–682 | 0.547005 | 0.201338 |
| 452–932 | 0.383481 | 0.311488 |
| 682–932 | 0.739924 | 0.210150 |

The analysis reuses the archived images and authors the shared
distortion assumption. Physical validity still requires measured
camera distortion and frame-to-frame registration.
[Verification and exact span analysis](gfrp-shared-optics-verification.json)

## Reproduce the verification

```sh
freeze=b81d0fe6f007a9e4f5ccf28cc3bca74286d7eadbfd0451b27eb9eb60e3f2a8f1
study=078422716c798a4ae7d8d995c857b1668c72d3f6f350c3d1052d375d2bb90406
python3.12 -B tools/verify_shared_optics_export.py --freeze-sha256 "$freeze" --study-sha256 "$study" \
  --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
python3.12 -B tools/check_shared_optics_span.py --study-sha256 "$study"
```
