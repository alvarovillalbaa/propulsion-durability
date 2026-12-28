# Exact coordinate consistency on two delamination records

Version `ae05/coordinate-order/1.0.0`,2026-11-20. The
[protocol](../../../../successors/coordinate-order-v1/protocol.json),
[constructive proof](../../../../successors/coordinate-order-v1/reference.md),
[study](../../../../successors/coordinate-order-v1/results/study.json),
[audit](../../../../successors/coordinate-order-v1/results/audit.json) and
[verification](coordinate-order-verification.json) retain the full matrix.

The minimum uniform coordinate allowance for a nondecreasing latent path is
**0.06305mm for T11 and0.06030mm for T12**. These are exact mathematical
adjustment requirements under an extra monotonicity premise. They are not
calibrated instrument errors,confidence intervals,physical healing findings
or an identified observation-error mechanism.

## Source and complete scopes

All16,777 source rows and100,662 numeric cells remain unchanged. The two
publisher-matched files have9,424/7,353 rows and26/20 reported blocks. Source:
Jensen,Carreras,Bak,Lindgaard(2023),Mendeley Data v1,
[DOI10.17632/gj69dy4pcp.1](https://doi.org/10.17632/gj69dy4pcp.1),
[CCBY4.0](https://creativecommons.org/licenses/by/4.0/). All new paths/bounds
are derived modifications without endorsement. Original bodies and attribution
remain at the [source owner](../../../../successors/delamination-block-v1/README.md).
No new body,experiment,full paper or raw image was acquired/reviewed.

Both whole histories and every reported block are retained:48 scopes and
33,554 scoped point/rate roles. The original246 negative coordinates,5,939
adjacent decreases and87 negative supplied rates remain. The coordinate origin
is unrestricted;no absolute nonnegative crack origin is invented. Whether an
irreversible latent coordinate appropriately represents the image-derived mean
requires independent physical/source review.

## Minimum attained,with a critical-pair proof

For ordered reported coordinates a_i and a nondecreasing latent z_i within
uniform allowance e,every i<=j requires a_i−a_j<=2e. Let D be the largest
such drawdown. Then e*=D/2 is attained by the whole paths
L_i=prefix_max(a)_i−e* and U_i=suffix_min(a)_i+e*. They are also the exact
componentwise extrema over all feasible paths. Raw coordinates are not replaced.

| Record | Whole-record minimum,mm | Largest block minimum,mm | Difference,mm | Whole critical pair crosses block |
| --- | ---: | ---: | ---: | --- |
| T11 | 0.06305 | 0.05055 | 0.01250 | Yes |
| T12 | 0.06030 | 0.06030 | 0 | No |

For T11,the critical observations are source indices7266/7274,cycles88,570/
88,650,with coordinates63.7428/63.6167mm. Their0.1261mm drawdown requires
at least0.06305mm on either side. The pair crosses a reported block boundary;
independent block paths omit that constraint and can jump at the boundary.
The0.0125mm difference therefore diagnoses a change of constraints,not a
physical reset,load effect or switching-cycle identification.

For T12,the critical indices3/7,cycles15,040/15,080,have0.0164/−0.1042mm.
Their0.1206mm drawdown requires0.0603mm. The negative coordinate remains a
signed reported location;it is not clipped or interpreted as physical healing.
The worst block already supplies this bound,so whole/block minima coincide.

Thirty-three scopes have a positive minimum and15 are exactly nondecreasing.
All240 authored allowance screens remain in the [budget table](coordinate-order-budgets.csv):

| Allowance,mm | Compatible nondecreasing witness | Refuted by critical pair |
| ---: | ---: | ---: |
| 0 | 15 | 33 |
| 0.00005 | 15 | 33 |
| 0.01 | 21 | 27 |
| 0.1 | 48 | 0 |
| 1 | 48 | 0 |

The half-reported-digit value0.00005mm is a declared representation-box
sensitivity,not an authenticated printing convention or measurement accuracy.
Compatibility under0.1mm does not calibrate that allowance or validate the
nondecreasing premise. Outcomes were exposed and all minima are retrospective.

## Sharp finite-average growth bounds

At the minimum allowance,for each anchor take the first same-scope observation
at least2,000cycles later. The exact attainable increment interval is
[max(0,L_j−U_i),U_j−L_i]. Divide by the actual cycle gap for an average-rate
interval. The proof constructs a feasible FULL joint path attaining each
endpoint;the bounds do not treat pointwise boxes as independent observations.
These are finite averages,not instantaneous da/dN or online estimates.

| Scope kind | Strictly positive for all admitted paths | Zero growth attainable | Unavailable horizon |
| --- | ---: | ---: | ---: |
| Whole record | 16,333 | 44 | 400 |
| Independent reported block | 10,760 | 44 | 5,973 |

All27,181 available pairs retain sharp endpoints;none is forced exactly flat.
The nonnegative sign follows from the assumed path class and does not validate
physical irreversibility. Record/block-end unavailable targets are not physical
failures,censoring labels or zero rates. All33,554 target indices reproduce
the pinned old whole-record/within-block target policies. No old forecast is
rescored on an adjusted coordinate.

The [complete point/rate table](coordinate-order-points.csv.gz) retains every
signed raw coordinate,latent extrema,target,actual duration,rate and unavailable
state. The [scope table](coordinate-order-scopes.csv),
[whole/block comparison](coordinate-order-whole-block.csv) and
[rate groups](coordinate-order-rate-groups.csv) retain all counts. Registered
first/middle/last anchors give144 demonstration roles:39 available pairs have
78 full endpoint-attaining paths,checked at123,524 points;105 unavailable
anchors remain explicit in the [demonstrations](coordinate-order-demonstrations.csv).
The finite demonstrations supplement the general attainment proof.

## Verification and remaining evidence

Twenty authored controls pass per runtime,including exhaustive small-grid
minimum/pointwise/pair-extremum checks and an explicit future-dependence control.
Source-only intake compares both pinned parsers before freeze. The audit uses
a separate lexical parser,suffix-minimum optimum,box-intersection extrema and
two-pointer target walk. It rechecks100,662 numeric cells,33,554 point bounds
and every pair's attainment inequalities,without importing the new model/study.
Four exact phase replays pass Python3.11/3.12. Fraction,serialization,pinned
parsers and written mathematics remain shared;this is not a formal proof
assistant,independent arithmetic library or independent human/source review.

Eight full-report and four logical-proof corruptions are refused. Seven derived
FND-01 artifacts pass21 hash/producer/unit refusals plus three transitive tape
binding refusals. Seven complete CSV tables reopen34,000 rows and674,402 cells;
the compressed point CSV has7,422,246 canonical bytes. The scientific tape
has1,229,528 canonical/341,248 compressed bytes. All logical and container
bindings remain distinct and checked.

Thirteen native checks pass,including17 unit tests per runtime,pinned3.12
pilot/main and policy-v2 replay,100,467 Decimal intervals and15 FND envelopes.
The historical strict3.11 numeric replay failure remains preserved and is not
retried or waived. The [workspace receipt](../../../../../docs/results/2026/11-20/coordinate-order-verification.json)
preserves615 old owner files and13 frozen files by hash,bytes and nanosecond
timestamp,plus23 nonowner statuses and96 Git identity fields. Root18 unit
tests and all24 `git diff --check` pass.

Next:review raw images,coordinate/calibration/clock semantics,absolute origin,
physical specimen identity,loading and geometry before assigning an observation
error model or admitting a material law. Full paper,independent metrology and
prospective unit-level validation remain open. These global future-containing
paths must not become causal features or life/maintenance decisions. No new
acquisition,physical validation,installation,publication,hardware,operating
authority or recovered-laptop merge. Source export/fresh installation remain
storage-gated;all older frozen outcomes and failures remain unchanged.
