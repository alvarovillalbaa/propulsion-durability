# Quadratic axial registration still excludes unit scale on DEM_02

The minimum common axial scale deviation for the first DEM_02 interval
is **67.158–71.239%** when both images can have independent quadratic
axial corrections. The decisive 163–452 cycle interval also gives the
lower bound for the simultaneous five-frame fit. All cases retain the
50–100 mm comparison strip, ±5 mm transverse shifts per image, the
inherited coupon rate band and ±25 µm reading error per image.
[Frozen method](../../../../successors/gfrp-quadratic-registration-v1/README.md) ·
[Affine-only comparison](gfrp-relative-strip-findings.md)

| Comparison | Minimum deviation with quadratic corrections | Previous exact affine-only deviation |
| --- | ---: | ---: |
| First interval | 67.158–71.239% | 73.2471569% |
| Five-frame history | 67.158–73.248% | 73.2471569% |

Quadratic interval endpoints round outward. On the fixed 55–95 mm
substrip, four-point contrasts cancel every quadratic. The minimum
of the 17-position grid's contrast envelope is 0.692209 mm, rounded,
at a relative shift of −1.25 mm. The certificate covers all
continuous shifts within ±10 mm. At unit scale the lower bound exceeds the
allowed 0.2273334 mm growth width by at least 0.464875 mm.
[Exact shift certificate](../../../../successors/gfrp-quadratic-registration-v1/results/study.json)

The best of three full-strip pair witnesses uses shifts of −1.640625
and −1.171875 mm. Its unscaled residual range is 0.790405 mm,
rounded, after a fitted linear term and a quadratic coefficient
of about −0.00038854 mm⁻¹ centered at 75 mm. A common scale of
about 0.287617 brings that width within the inherited allowance.
The five-frame upper bound comes from the earlier feasible
affine witness, which is also admissible with quadratic terms.
[Five-frame witness](../../../../successors/gfrp-common-scale-shifts-v1.0.1/results/study.json)

The independent audit verified 1,555 contrast pieces across nine
relative-shift intervals. It checked the three full-strip witnesses
at 3,684 knots and one interior stationary point. Python 3.11
replayed the capture byte for byte in a read-only Gitless tree.
Python 3.12 passed the independent audit. The 17 native unit tests,
pilot and main replays, analytical checks and 15 FND-01 envelopes
also passed.
[Verification](gfrp-quadratic-registration-verification.json)

The calculation bounds compatibility in the stated observation model
on the archived 50 N·m specimen. The coupon span and reading allowance
are fixed inputs. Measured optical calibration, local fracture energy
and transfer to independent specimens remain open.

## Reproduce the verification

```sh
python3.12 -B tools/verify_quadratic_registration_export.py \
  --freeze-sha256 8de88c44e452c6fad06ad8279d39f4a9744530d2118c22740050c9055a6ab8c5 \
  --study-sha256 ee8b2e298e3f25937c44fd5b39444ffc9f13cdcde49a1eef10f41ad26d2f3b33 \
  --replay-python python3.11 --audit-python python3.12
```
