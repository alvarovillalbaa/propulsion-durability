# The 50 N·m GFRP fronts exceed the coupon rate band

With 5 mm of axial correction allowed per frame, the four
pre-edge intervals of the 50 N·m demonstrator DEM_02 need at least
**201.396 mm per 100,000 cycles** of symmetric widening on each
side of the coupon rate envelope at nominal transverse registration.
Independent transverse shifts of up to ±5 mm per frame increase
that widening to **342.811 mm per 100,000 cycles**. A common
shift of up to ±5 mm leaves the joint minimum at 201.396.
The interval rates are observed endpoint secants in rescaled units.
[Source data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Axial correction per frame (mm) | Nominal transverse registration | Common transverse shift ±5 mm | Independent transverse shifts ±5 mm |
|---:|---:|---:|---:|
| 0 | 1,507.165 | 1,507.165 | 1,648.252 |
| 1 | 815.124 | 815.124 | 956.210 |
| 2 | 506.035 | 506.035 | 622.684 |
| 5 | 201.396 | 201.396 | 342.811 |
| 10 | 201.396 | 201.396 | 342.811 |

Each table entry is a minimum widening per side in mm per
100,000 cycles. The five-coupon envelope has a maximum
spatial rate width of 19.820 in the same units across its
supported energy grid. At 5 mm of axial allowance, the
50 N·m chain already reaches its width-only lower bound.
An axial shift changes every rate on a strip by the same
amount and cannot reduce its width. The controlling interval
is 682–932 cycles at nominal registration and 163–452
cycles with independent transverse shifts.

The fourth interval, 932–5,902 cycles, fits the five-coupon
band on its own at nominal registration and 5 mm of axial
allowance. It needs widenings of 2.398 and 12.243 with common
and independent ±5 mm transverse shifts, respectively. Removing
one coupon changes the nominal joint minimum to as much as
203.526 and the independent-shift minimum to as much as 344.941.

Scaling the fixed 40 N·m fit of **227.5 J/m²** by the
unreinforced squared moment proxy gives **355.46875 J/m²**
at 50 N·m. The published 310 J/m² control maps to 484.375 J/m².
Both exceed the shared coupon-median support ending at
307.5 J/m². With a refit constrained to the supported
intersection, the joint 40 and 50 N·m model at 5 mm uses
196.8 and 307.5 J/m² with the same minimum widening as the
direct 50 N·m calculation. This is a diagnostic fit with
symmetrically relaxed rates. [Paper and elastic reference](https://doi.org/10.1016/j.compositesb.2023.110529)

The result retains edge status for all eight DEM_02 snapshots
and rates for all seven consecutive intervals. Coupon fits use
the four pre-edge intervals.
The widened envelope quantifies discrepancy in the supported
constant-coordinate model. Actual local energy release,
registration uncertainty and fatigue-life transfer to rotating
parts remain open. [Method](../../../../successors/gfrp-load-transfer-v1/README.md) ·
[Exact results](../../../../successors/gfrp-load-transfer-v1/results/study.json) ·
[Verification](gfrp-load-transfer-verification.json)
