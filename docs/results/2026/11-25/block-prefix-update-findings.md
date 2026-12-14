# Early crack coordinates improve the forecast anchor

At 100 elapsed cycles, using the latest measured crack coordinate
with the rates from the other specimen lowers pooled equal-block
mean absolute error from **0.470 to 0.375 mm** on 43 blocks.
Estimating a rate multiplier from the same early readings raises
the error to **0.818 mm**. Both patterns hold within each specimen.
The full gain beats reanchoring on eight blocks, ties on three, and
raises the error on 32.
[Measured double-cantilever beam specimens](https://data.mendeley.com/datasets/gj69dy4pcp/1) ·
[Frozen protocol](../../../../successors/block-prefix-update-v1/protocol.json)

| Target at 100 cycles | Blocks | Original two-rate forecast (mm) | New coordinate, same rates (mm) | Local linear rate (mm) | Full gain (mm) | Half gain (mm) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| DEM02 | 19 | 0.389 | 0.311 | 0.616 | 0.889 | 0.505 |
| DEM01 | 24 | 0.534 | 0.425 | 0.647 | 0.762 | 0.523 |
| Pooled | 43 | 0.470 | 0.375 | 0.633 | 0.818 | 0.515 |

Keeping the latest early coordinate fixed throughout the forecast
gives 1.414 mm pooled error. At 100 cycles, updating the coordinate
with the inherited rates reduces the maximum error from 3.101 to
2.401 mm. The full gain raises it to 5.278 mm. When each observation
has equal weight, updating the coordinate reduces the pooled error
from 0.429 to 0.419 mm.
[Complete errors and signed endpoint residuals](../../../../successors/block-prefix-update-v1/results/study.json)

## Timing and coverage

All arms score the same observations strictly after the cutoff.
The original two-rate forecast begins at the first recorded row.
Every update uses only observations through the cutoff and starts
at the latest available coordinate. The transferred rates retain
the original block clock, so the 200-cycle rate change remains
at 200 elapsed cycles. The full gain is a fitted nonnegative
multiplier on that response, and half gain shrinks it halfway to one.
At 100 cycles, three roles use gain one because the transferred
response predicts zero growth across the prefix.

At 50 cycles, updating the coordinate lowers equal-block error from
0.445 to 0.394 mm. The fitted gain yields 0.820 mm. At 200 cycles the
coordinate update lowers equal-block error from 0.517 to 0.433 mm.
The fitted gain yields 0.854 mm. The 200-cycle coordinate update
increases the pooled row-weighted error from 0.428 to 0.455 mm.

Of 46 observed blocks, two have no coordinates after the 100-cycle
cutoff and one has no reading after its origin through that
cutoff. Across all three cutoffs, the study retains 128 scored and
ten unscored block roles plus the six originally absent slots.
The cohort contains the two archival glass/epoxy specimens. Transfer
to new specimens, physical load-history mechanisms and component life
remain open.

The independent reader reconstructs 286,992 signed prediction errors
and certifies 256 prefix fits using exact rational arithmetic. Python
3.11 and 3.12 and a gitless, network-denied study export reproduce the
same result files byte for byte.
[Independent numerical audit](../../../../successors/block-prefix-update-v1/results/audit.json) ·
[Verification](block-prefix-update-verification.json)
