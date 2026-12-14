# Whole-record targets change the delamination forecast comparison

2026-11-20 · `ae05/delamination-chronology/1.0.0` · exposed-record diagnostics.

The new [protocol](../../../../successors/delamination-chronology-v1/protocol.json)
allows the first observed coordinate at least 2,000 cycles later to cross
reported loading transitions. Persistence, the exact old block-reset slope and
a new cross-block trailing slope use current/past observations only. Future
targets and transition strata are assigned after the observation pass. This
answers a different question from the [parent](delamination-block-findings.md),
whose within-block outcomes remain unchanged.

All 16,777 rows, 100,662 numeric cells and 46 blocks from two published
repetitions remain. Of 16,377 observed horizon targets, 10,804 stay in the
anchor segment and 5,573 cross at least one of 44 reported boundaries; 400
anchors have no observed target before source end. Actual horizons reach 2,020
cycles because the first qualifying observation need not occur exactly at
2,000. Missing targets are unavailable observations, not failures or censoring.

On identical matched rows, carrying the recent history has higher overall MAE
than resetting in both records, but lower MAE among targets crossing reported
boundaries. The table uses ALL_ESTIMATED support and outward six-decimal
arithmetic bounds in mm. Different pairs elsewhere have different coverage;
their standalone MAEs must not be treated as matched comparisons.

| Record | Target relation | Matched rows | Reset MAE mm | Carry MAE mm |
| --- | --- | ---: | --- | --- |
| T11B05DEM01 | All | 9,174 | [1.436451, 1.436452] | [1.503351, 1.503352] |
| T12B02DEM02 | All | 7,115 | [1.480876, 1.480877] | [1.571432, 1.571433] |
| T11B05DEM01 | Same segment | 5,988 | [0.244549, 0.244550] | [0.642457, 0.642458] |
| T12B02DEM02 | Same segment | 4,777 | [0.295837, 0.295838] | [0.716892, 0.716893] |
| T11B05DEM01 | Crosses segment | 3,186 | [3.676599, 3.676600] | [3.121377, 3.121378] |
| T12B02DEM02 | Crosses segment | 2,338 | [3.902147, 3.902148] | [3.317429, 3.317430] |

The crossing result depends on support. Once the reset epoch has elapsed a
full 2,000 cycles, both estimators admit exactly the same trailing points;
their rates and forecasts are identical. The mature matched crossing groups
contain 1,800 and 1,406 rows, with exact zero paired MAE gaps. Among all
estimated crossing targets, reset is worse than persistence in both records;
within mature support it is better in both. This is an exposed-record
selection effect, not evidence that detecting a future switch online would
be possible. For all-target anchor-block groups, reset beats persistence in
22, loses in 22 and lacks matched targets in two. All 864 score groups,
including empty and unfavorable groups, remain in the
[score table](delamination-chronology-scores.csv).

The [study](../../../../successors/delamination-chronology-v1/results/study.json)
preserves all 16,777 old reset support/rate rows and exactly reproduces 192 old
same-segment score objects. The
[batch audit](../../../../successors/delamination-chronology-v1/results/audit.json)
reconstructs the complete tape with 66,916 normal-equation checks and all
100,662 numeric cells. The 136 registered cutoffs retain 1,088 future/unused-field
mutation invariances and 2,176 rate equalities. Hash-pinned parent numerical
APIs, the Score accumulator, Fraction arithmetic and written definitions are
shared explicitly; separate controllers are not an independent arithmetic
library or formal proof checker.

A separate authored indistinguishable-prefix control has target coordinates
11/50 and 101/50 mm. Any common point forecast has worst error at least 9/10 mm
for those invented continuations. This is not a measured material error floor,
physical loading bound or uncertainty distribution.

The [analysis](delamination-chronology-analysis.json),
[coverage](delamination-chronology-coverage.csv),
[boundaries](delamination-chronology-transitions.csv),
[negative controls](delamination-chronology-negative.json),
[FND-01 artifacts](delamination-chronology-fnd.json) and
[verification](delamination-chronology-verification.json) bind the full results.
Twenty authored controls per runtime, four exact study/audit replays, 12
whole-report/tape corruptions, 21 contract tamper refusals and all 483,613 CSV
cells pass. Thirteen native checks retain pilot/main/policy outcomes, 100,467
Decimal intervals, 15 existing envelopes and three native tamper refusals.
The historical strict native Python 3.11 failure is preserved and not retried.

Source attribution: [Jensen, Carreras, Bak and Lindgaard (2023), Mendeley Data
v1, DOI 10.17632/gj69dy4pcp.1](https://data.mendeley.com/datasets/gj69dy4pcp/1),
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Exact raw files are
reused in place; windows, targets and scores are derived modifications without
author endorsement. These overlapping image-derived glass/epoxy coordinates
are two repetitions, not independent rows/specimens, metal fatigue or component
life tests. Negative coordinates/rates and decreases remain without healing
interpretations. Minimum load, R-ratio, absolute Gc, physical switch cycles,
geometry/image/clock calibration, raw images, full paper and failure events
remain unresolved. Earlier publisher/author-portal access refusals remain;
no restricted source was retried. A contract invocation under the system
runtime lacked jsonschema; the already available Python 3.12 environment passed,
with no installation. Export/fresh installation remain storage-gated.

Next: obtain source-authoritative loading and metrology information before
proposing a load-conditioned physical model or prospective forecast study.
No native predictor admission, physical material law, operating authority,
publication, new measurement or recovered-laptop merge is established.
