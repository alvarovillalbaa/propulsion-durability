# Tighter scale bounds for the first GFRP growth interval

The minimum axial scale deviation needed to reconcile DEM_02 at
163 and 452 cycles with the full coupon rate range lies between
**47.100% and 70.142%**. The calculation covers independent
transverse shifts of ±5 mm and allows ±25 µm of axial reading
error per frame. Tilt and offset can vary independently between
images. The three earlier coupon and registration studies use
the same archived GFRP benchmark data. [Published data](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Previous scale analysis](gfrp-axial-scale-findings.md)

| Minimum scale deviation | Previous enclosure | Refined enclosure |
| --- | ---: | ---: |
| 163–452 cycles | 23.952–71.098% | 47.100–70.142% |
| Simultaneous fit of five pre-edge frames | 23.952–71.846% | 47.100–71.846% |

Both columns round outward. The new first-pair upper bound is
attained with shifts of −0.78125 mm at cycle 163 and −0.3125 mm at
cycle 452. The exact objective there is about 70.141144%. Since
every simultaneous fit includes the first interval, its lower
bound also applies to the five-frame problem. The joint upper
bound comes from the previously certified nominal fit.
[Rational witnesses and cover](../../../../successors/gfrp-shifted-scale-v1/results/study.json)

The 160 additional bisections reduce the first-pair interval
width from about 47.15 to 23.04 percentage points. The registered
target was 0.01 percentage points, so the minimum remains
unresolved inside the enclosure. The audit reconstructed the
320 new point certificates and all 181 covering rectangles. It
checked 393,045 primal strip knots and 13,086 weighted translation
events. The bounds apply to the stated correction model and
reused observations. Direct camera calibration and independent
demonstrator measurements remain open.
[Method and replay](../../../../successors/gfrp-shifted-scale-v1/README.md) ·
[Verification](gfrp-shifted-scale-verification.json)

## Replay

```sh
study=successors/gfrp-shifted-scale-v1
freeze=23f76a4c52db452995013879304312ad05ae4f503a65dbba8c2fee0928cfe732
capture=c644dfd13dca1579baafe980a46a421574e580b7e3a9aec9c7c651106068f6b5
python3.11 -B "$study/run_refinement.py" replay --freeze-sha256 "$freeze" --study-sha256 "$capture"
python3.12 -B "$study/audit_refinement.py" --freeze-sha256 "$freeze" --study-sha256 "$capture"
```
