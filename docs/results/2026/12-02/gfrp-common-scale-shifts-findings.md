# Common axial scale across five published GFRP fronts

The minimum common axial scale deviation is enclosed in
**72.725–73.248%** for both the first DEM_02 interval and the
simultaneous comparison of all five pre-edge images. This
covers independent transverse shifts of up to 5 mm and axial
reading error of up to 25 µm per frame. The calculation uses
the 50–100 mm transverse strip of the published 50 N·m record
and retains a separate offset and tilt for every image.
[Published data](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Method](../../../../successors/gfrp-common-scale-shifts-v1.0.1/README.md)

| Minimum scale deviation | Separate scale per image | One scale across images |
| --- | ---: | ---: |
| 163–452 cycles | 47.100–70.142% | 72.725–73.248% |
| Five images at 163, 452, 682, 932 and 5,902 cycles | 47.100–71.846% | 72.725–73.248% |

Endpoints round outward. For the first interval, the common
scale raises the minimum by at least 2.583 percentage points.
At nominal shifts, the common minimum was about 75.190%
for both fits. [Earlier independent-shift bounds](../11-28/gfrp-shifted-scale-findings.md) ·
[Nominal comparison](../11-28/gfrp-axial-scale-findings.md)

Every five-frame fit includes the first interval, so its
lower bound applies to both problems. The same attainable
radius of 73.2471569% provides both upper bounds. It uses
a common multiplier of about 0.267528, with shifts of
−1.640625 mm and −1.171875 mm in the first two frames.
Both joint fits achieve that radius, with the three later
shifts either all zero or all −1.171875 mm.
[Exact certificates](../../../../successors/gfrp-common-scale-shifts-v1.0.1/results/study.json)

The pair enclosure uses an exact three-point contrast to
bound the smallest strip between parallel lines after tilt
and offset are removed. A cover of 821 shift rectangles
keeps that exclusion valid over the full continuous box.
The 640 registered splits leave an enclosure about 0.522
percentage points wide. The 0.1-point precision target remains
open, as do the exact minima and recorded-camera calibration.
The first capture stopped before yielding a numerical result.
Version 1.0.1 reads the fractional coordinates from their
structured array and retains the original experimental design.
[First failure](../../../../successors/gfrp-common-scale-shifts-v1/results/failure.json) ·
[Verification](gfrp-common-scale-shifts-verification.json)

The independent audit verified all 1,462 tested shift pairs and
1,795,700 pair strip knots. It checked 15,038 translation events
across the covering rectangles and reconstructed both joint fits
at 6,134 additional strip knots.

The scale radius quantifies the correction the model would
require to fit the coupon-derived rate band. The archived
comparison leaves local fracture energy, transfer to other
specimens and use on rotating components open.

## Replay from the owner repository

```sh
study=successors/gfrp-common-scale-shifts-v1.0.1
freeze=5a31dad05875f4c1f6406b01ff91967a7672e639ed634fdfa76a1b967f03d980
capture=51ca5c49659dcea8ba20a4252f4644ef848eed889838f5cf8699fd481e7e4b51
python3.11 -B "$study/run_common.py" replay --freeze-sha256 "$freeze" --study-sha256 "$capture"
python3.12 -B "$study/run_common.py" audit --freeze-sha256 "$freeze" --study-sha256 "$capture"
python3.12 -B tools/verify_common_scale_export.py --freeze-sha256 "$freeze" --study-sha256 "$capture" \
  --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
```
