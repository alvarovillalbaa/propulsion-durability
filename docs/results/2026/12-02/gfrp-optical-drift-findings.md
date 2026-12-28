# Bounds on higher-order optical drift in DEM_02

The five archived DEM_02 images still exclude one stationary optical
correction through **0.0017822265625 mm⁻²** of third-derivative
capacity, even with arbitrary frame-specific quadratic corrections.
The test allows independent lateral shifts of up to ±5 mm and
keeps the original coupon growth band and axial reading allowance.
All 159 four-point contrasts cancel arbitrary quadratic changes.
The first interval, between cycles 163 and 452, excludes the lower
endpoint by itself.
[Previous translated-kernel result](gfrp-optical-shift-kernel-findings.md) ·
[Four-point method](../../../../successors/gfrp-optical-drift-v1/README.md)

The temporal drift rate bounds changes in the third derivative at
the same registered transverse position. The following limits apply
to the necessary contrast test. Values are rounded outward.

| Stationary cap (mm⁻²) | Drift rate excluded through (mm⁻² per 1,000 cycles) | Rate where the necessary test passes |
|---:|---:|---:|
| 0 | 0.005249939 | 0.005251727 |
| 0.000890684, rounded | 0.004183154 | 0.004184942 |
| 0.001781368, rounded | 0.0000035738 | 0.0000053608 |

With zero temporal drift and free quadratics, the necessary test
passes at a stationary cap of 0.00179443359375 mm⁻². With zero
lateral shifts, the same contrasts exclude pure drift below
0.00731917999 mm⁻² per 1,000 cycles. A passing value means that
a shift vector satisfies the retained inequalities. An attaining
correction needs a separate continuous witness.
[Frozen endpoint and shift certificates](../../../../successors/gfrp-optical-drift-v1/results/study.json)

## A full-strip pure-drift witness

With no stationary component, the minimum drift allowance is enclosed
by **0.005249939–0.016696360 mm⁻² per 1,000 cycles**. The upper endpoint
comes from a continuous correction on the full 50–100 mm strip with
consistent readings for all five images. It reduces the previous
sufficient allowance of 0.059768233 by **72.1%**. The witness uses the
archived lateral alignment and the same 0.5 mm local cubic grid as the
preceding sample-only proposals. Each adjacent correction is
continuous in value, slope and curvature. Summing the adjacent
corrections supplies all nonadjacent pairs.

The first accumulated-basis solver produced no usable proposal at
either registered alignment. The local basis produced 12 proposals
that still exceeded the residual band between samples. The final
formulation imposes the polynomial controls on every literal
interval and one proposal passed the independent full-strip check.
All earlier outcomes remain archived.
[First spline verification](gfrp-optical-drift-spline-first-verification.json) ·
[Local sample-fit verification](gfrp-optical-drift-spline-local-verification.json) ·
[Continuous method](../../../../successors/gfrp-optical-drift-spline-v1.2/README.md) ·
[Attained certificate](../../../../successors/gfrp-optical-drift-spline-v1.2/results/study.json)

The audits checked 1,234,732 continuous shift pieces for the exclusion
and 13,260 full-strip pieces for the attained correction. Isolated
replay reproduced the records byte for byte. Pilot/main and policy
replay, Decimal accounting and 15 FND-01 envelope checks also passed.
These results constrain optical explanations in this model. Physical
drift calibration and attribution of the observed changes to material
fatigue remain open.
[Exclusion verification](gfrp-optical-drift-verification.json) ·
[Continuous witness verification](gfrp-optical-drift-spline-verification.json)

## Reproduce the verification

```sh
python3.12 -B tools/verify_optical_drift_export.py \
  --freeze-sha256 217150556a5872b65a78f65becf276b00e0888a44621e3538cab0c222ad19b1e \
  --study-sha256 0ebd8eedd9783e7a5b9d1a804127eaffa90be994a605a3789d3a4c62a02c4cc5 \
  --replay-python python3.11 --audit-python python3.12
python3.12 -B tools/verify_full_optical_drift_export.py \
  --freeze-sha256 e7a36fe91a192f1c9e43884396102646705b20c32aa3d9c1234a70da8d6f99af \
  --study-sha256 a6081ac7e24a3c4053788db77a0ac746283cd0825860d64b52f6f0c6817a976b \
  --proposal-sha256 b915e47834abaf9c8f9e6668d173d12d73a2c5abe293326c1173961b587c0404 \
  --replay-python python3.11 --audit-python python3.12
```
