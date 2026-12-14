# Complete rate/error consistency frontiers for the retained coordinates

Last updated: 2026-11-20

All48bounded-growth consistency frontiers close exactly. They contain689finite
affine intervals and48constant high-cap tails,covering every nonnegative rate
cap. Among240allowance-budget inversions,147have an exact least cap with a
full attaining path;93are impossible at every cap because the irreversibility
allowance alone is too large. No frontier or inverse gap remains in this
registered matrix. These are retrospective mathematical requirements,not
physical growth-rate estimates or a fatigue/material law.

[Protocol](../../../../successors/rate-frontier-v1/protocol.json),
[derivation](../../../../successors/rate-frontier-v1/reference.md),
[freeze](../../../../successors/rate-frontier-v1/freeze.json),
[complete report](../../../../successors/rate-frontier-v1/results/study.json),
[full-path tape](../../../../successors/rate-frontier-v1/results/witnesses.json.gz),
[independent audit](../../../../successors/rate-frontier-v1/results/audit.json),
[analysis](rate-frontier-analysis.json) and
[verification](rate-frontier-verification.json) preserve the exact bindings.

Both full numeric files and all46reported blocks remain:16,777rows,
100,662numeric cells and33,554scope-point roles. A whole-record scope uses
all its block transitions. Independent block scopes allow distinct boundary
values;they do not establish physical resets. Source coordinates,reported
rates,labels,old forecasts and first outcomes are unchanged. Negative signed
coordinates and decreases are not clipped or attributed to healing/noise.

For a hypothetical cap v>=0,require nondecreasing latent z with
z_j-z_i<=v*(N_j-N_i) and |z_i-y_i|<=e. The exact optimum is

```
e*(v)=1/2 max(0,max_i<j(y_i-y_j),max_i<j(y_j-y_i-v*(N_j-N_i))).
```

The pair inequalities give a necessary lower bound. The full path
z_i=max_j[y_j-e-v*max(N_j-N_i,0)] proves sufficiency and attainment.
The optimum is a finite maximum of affine functions. Exact active-pair
supports,independent endpoint optima and convexity certify entire parameter
intervals. This is stronger than assuming a grid of rates describes the
whole function. Once v exceeds the greatest positive adjacent source slope,
all forward rise constraints vanish and the old drawdown floor is exact.
That tail concerns the rate parameter;it does not extend a material history
beyond its last observation.

The complete-record curves have the following exact descriptive landmarks:

| Record | e*(0) mm | High-cap floor mm | Earliest floor cap mm/cyc | Sufficient search endpoint mm/cyc |
| --- | --- | --- | --- | --- |
| ExpDataT11B05DEM01.txt | 38.51105 | 0.06305 | 0.030972 | 0.0389 |
| ExpDataT12B02DEM02.txt | 28.17555 | 0.06030 | 0.015905 | 0.02329 |

At cap0,the path must be a single constant signed coordinate,so the optimum
is half the whole-record coordinate range. The high-cap floor reproduces
the earlier monotonicity result exactly. The earliest plateau is derived
from the complete frontier;the larger search endpoint is only sufficient.
No number in this table is an instrument accuracy,physical crack speed or
permission to replace a source value.

For the two larger authored allowance budgets,the whole-record least caps are:

| Scope | Allowance mm | Exact least model cap mm/cyc | Outward decimal enclosure |
| --- | --- | --- | --- |
| ExpDataT11B05DEM01.txt:whole | 1/10 | 14747/500000 | [0.029494000000, 0.029494000000] |
| ExpDataT11B05DEM01.txt:whole | 1 | 49569/3800000 | [0.013044473684, 0.013044473685] |
| ExpDataT12B02DEM02.txt:whole | 1/10 | 10131/700000 | [0.014472857142, 0.014472857143] |
| ExpDataT12B02DEM02.txt:whole | 1 | 5537/820000 | [0.006752439024, 0.006752439025] |

For every positive least cap,a critical rise pair equals the allowance there
and exceeds it at every smaller cap. A full path at the cap and allowance
proves admission. At cap0,the nonnegative parameter domain supplies minimality.
All whole-record0/0.00005/0.01mmroles are impossible at any cap because their
budgets lie below the old0.06305/0.06030mmfloors. The budget roles overlap
within the same data and are not independent specimens or failure events.

The discovery algorithm uses1,345exact frontier oracle queries,below the
registered512per-scope cap. Four additional fixed demonstration checks per
scope are separate from discovery accounting. There are192demonstration
paths and147inverse paths,339in total,with203,712exact coordinate checks.
The canonical witness tape is3,152,770bytes and its gzip container542,181bytes.
All real-valued source boxes are retained;no integer-only latent approximation
or numerical tolerance weakens the optimum. All33,554scope rows contribute
to source hashes,queries and path constraints.

The independent audit uses the separately written lexical source parser,
suffix extrema for critical pairs,and direct endpoint checks of every affine
interval. It recovers every carried path through forward reachable boxes
followed by backward minimal-state reconstruction. It verifies all inverse
lower-pair proofs and attaining paths without importing the frontier or
inversion routine. Written convexity theory,Fraction and pinned source
adapters are shared;this is not a formal proof assistant or independent
physical review.

Twenty-four analytic controls per runtime include small exhaustive latent
grids,whole-curve controls,signed-origin/clock invariance and deliberately
truncated frontiers that must remain open. Source-only dual-parser intake,
four exact primary/audit phase replays,ten actual report-corruption refusals,
three focused witness refusals,six derived FNDartifacts and18hash/producer/unit
tamper refusals pass. FiveCSVtables retain2,661rows and are read back cell
by cell. Thirteen native checks preserve17units/runtime,the840/5,040forecast
slots,216/1,296old policy simulations,corrected policy-v2,100,467Decimal
intervals,15original FNDenvelopes,six closed-blade slots and101NISTentries.
The known strict native3.11replay failure is preserved and not retried.

All paths use future-containing complete scopes and may not become causal
features or revised forecasts. No physical serial,absolute origin,load/Gc/R,
geometry,raw-image or cycle/coordinate metrology is newly established. Error
allowances and rate caps remain assumptions. Physical fatigue,material/blade
life,RUL,healing/error attribution,native predictor admission and inspection
authority remain unqualified. Source review and prospective evidence are
still needed before those interpretations.

Storage Guard failed at5.2GiBfree against34GiBrequired. No installation,
large copy,gitless export,fresh-install proof,hardware,publication or recovered
laptop merge occurred. New evidence is bounded to16MiB. Old source/failure
records and all neighboring repositories remain preserved. The full portfolio
objective remains active.
