# Translated kernels sharpen the DEM_02 shared-distortion bound

At nominal axial scale, one stationary optical correction is
excluded across all five DEM_02 frames through a third-derivative
cap of **0.001781368 mm⁻²**, with up to ±5 mm of independent lateral
shift per frame. This raises the preceding exclusion by **1.34%**
and exceeds its first passing value. The new necessary conditions
first pass within the searched bracket at **0.001793147 mm⁻²**
with outward rounding. The first interval, between cycles 163 and
452, alone excludes the lower endpoint.
[Predecessor](gfrp-shared-optics-findings.md) ·
[Frozen result](../../../../successors/gfrp-optical-shift-kernel-v1/results/study.json)

| Necessary test | Certified excluded cap (mm⁻²) | Cap with a passing shift vector (mm⁻²) |
|---|---:|---:|
| Predecessor | 0.0017578125 | 0.001770019532 |
| Translated kernels | 0.001781368 | 0.001793147 |

The analysis keeps the coupon band, ±25 µm axial reading allowance,
independent per-frame affine corrections, and all 161 predecessor
pair supports. It selects another 66 from 1,053 equally spaced
stencils on the same 55–95 mm substrip. For each equally spaced
stencil, symmetry gives the exact integral of the absolute
difference of the two translated Peano kernels. Rational tangents
bound it above and allow exact linear clipping on all shifted source
segments. The shift seeds select stencils and the inequalities hold
between the seeds.
[Protocol and derivation](../../../../successors/gfrp-optical-shift-kernel-v1/README.md)

At the independent-image reference cap of approximately
0.010461341 mm⁻², the minimum span of the strengthened relaxation
is still **1.095340746 mm**, rounded. The original exact minimum-span
shift vector satisfies every new inequality at that cap. Exact
enumeration of 64 combinations of pairwise shift bands recovers
the same value. This supplies a necessary registration precision
target. A full-strip attaining shared correction, measured camera
calibration and transfer to an independent specimen remain open.

The independent audit rebuilt 608,259 continuous shift pieces
and verified the exclusion graphs and passing shift vectors.
The isolated replay reproduced the capture byte for byte.
Seventeen base and three successor tests passed, along with
pilot/main and policy replay, analysis, Decimal accounting and
the 15-envelope FND-01 interchange validation.
[Verification](gfrp-optical-shift-kernel-verification.json)

## Reproduce the verification

```sh
python3.12 -B tools/verify_optical_shift_kernel_export.py \
  --freeze-sha256 e57cd14f304e6e4ea3d5efeebb898b57f8c4ef0312b8835f223f083915493e41 \
  --study-sha256 9eb89da33a151d4fe5c230ac6e15e1b36a995506692dca1b1faed9bd62ddb51e \
  --replay-python python3.11 --audit-python python3.12

PYTHONPATH=tools python3.12 -B - <<'PY'
from fractions import Fraction
from pathlib import Path
from check_shared_optics_span import encode, evaluate, read

study = read(Path("successors/gfrp-optical-shift-kernel-v1/results/study.json"))
print(encode(evaluate(study["reference"], Fraction(5), 5, 4096)).decode(), end="")
PY
```
