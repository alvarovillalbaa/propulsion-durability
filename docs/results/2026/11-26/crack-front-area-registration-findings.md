# Shared axial registration narrows projected area-change intervals

Across all seven adjacent 50 N·m pairs, sharing the axial
registration shift reduces the interval width by **58.00 mm²**
relative to independent affine registration. Sharing the tilt
as well gives identical intervals. The free affine model already
allows the same extremal tilt in both frames for every one of these
pairs. Allowing between-image axial drift up to 0.05 mm and tilt
drift up to 0.10 mm reduces each width by **43.50 mm²** instead.
[GFRP benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Error model | Mean adjacent width (mm²) | Archived changes covered | Strict positive lower ends |
|:---|---:|---:|---:|
| Independent pointwise readings | 2,547.14 | 7/7 | 1 |
| Free affine registration | 2,489.62 | 7/7 | 1 |
| Bounded shift and tilt drift | 2,446.12 | 7/7 | 1 |
| Shared axial shift | 2,431.62 | 7/7 | 1 |
| Shared shift and tilt | 2,431.62 | 7/7 | 1 |

The only adjacent increase certified at 50 N·m is from checkpoint
932 to 5,902. With shared shift and tilt, its lower bound is about
205.73 mm². The first-to-last observed change is 4,900.62 mm².
The corresponding interval under shared registration is approximately
3,732.25 to 6,052.01 mm². All five models certify the same single
adjacent increase at 50 N·m.

All six low-moment adjacent area changes are nominally included.
Four pairs contain at least one full front outside its donor tube.
The conditional coverage guarantee applies to the two pairs whose
fronts both lie within their tube. The independent spatial integration
checked 128 extremal values and 516 feasible tilt directions across
the 13 adjacent and three first-to-last roles.

The compared error ranges and drift caps are modeled. The results
use projected area across the observed span. Camera calibration,
uncertainty in transverse placement, and transfer to an inspected
component remain open.

[Protocol](../../../../successors/crack-front-area-registration-v1/protocol.json) ·
[Exact intervals](../../../../successors/crack-front-area-registration-v1/results/study.json) ·
[Verification](crack-front-area-registration-verification.json)
