# The early 50 N·m GFRP width mismatch survives affine registration

The first three pre-edge intervals of the 50 N·m DEM_02 test exceed
the widest supported coupon rate band even after arbitrary axial
offset and linear tilt and independent transverse shifts of ±5 mm.
The fourth pre-edge interval has an exact nominal corrected width
below the widest coupon band. The comparison uses the same
50–100 mm strip as the five-coupon study.
[Published fronts and coupons](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Previous load-transfer study](gfrp-load-transfer-findings.md)

| DEM_02 cycles | Observed nominal width | Sharp width after nominal affine correction | Original lower bound with independent ±5 mm shifts | Refined lower bound with shifts and ±25 µm reading error |
| --- | ---: | ---: | ---: | ---: |
| 163–452 | 395.048 | 317.057 | 19.908 | 103.719 |
| 452–682 | 283.652 | 238.238 | 66.918 | 23.439 |
| 682–932 | 422.613 | 295.970 | 38.881 | 44.289 |
| 932–5,902 | 18.052 | 14.947 | 6.206 | — |

Rates and rate widths are in mm per 100,000 cycles. The largest
supported coupon width is **19.820** in those units. The independent
shift values are conservative lower bounds over the complete shift
box. The sharp values fix the transverse alignment and optimize
the axial affine correction. The three 40 N·m control intervals
have nominal corrected widths of 1.192, 0.784 and 1.973.

## Why registration is insufficient in the first three intervals

The optimal nominal correction has an attaining slope and a matching
three-position witness. The witness compares the center reading
with the chord between the other two. Any affine correction cancels
from the comparison. When each image shifts transversely, evaluating
this contrast at every source-knot crossing bounds the witness over
the entire shift rectangle. The audit checked all 252 rectangles,
including 241 unresolved leaves in the fourth interval. The first
three shift domains close in two, three and one rectangles, respectively.

The follow-up was selected after the first capture. It refines the
three strict exclusions while allowing independent ±25 µm axial
reading error at every point in each frame. Each three-position
contrast has a total absolute weight of two, so the inter-frame
contrast loses at most 0.100 mm under this allowance. The refined
certificates leave all three early intervals above the coupon width.
The smallest guaranteed excess is 3.619 mm per 100,000 cycles,
equivalent to at least 1.809 per side of a symmetric coupon band.
[Reading-error sensitivity](../../../../successors/gfrp-affine-registration-v1/reading-noise/result.json)

The ±25 µm allowance describes an authored sensitivity. Actual camera
calibration, local fracture driving force and transfer to rotating
components remain open.
[Experimental benchmark paper](https://vbn.aau.dk/en/publications/benchmark-test-for-mode-i-fatigue-driven-delamination-in-gfrp-com/)

[Method and reproduction](../../../../successors/gfrp-affine-registration-v1/README.md) ·
[Exact shift covers](../../../../successors/gfrp-affine-registration-v1/results/study.json) ·
[Verification](gfrp-affine-registration-verification.json)
