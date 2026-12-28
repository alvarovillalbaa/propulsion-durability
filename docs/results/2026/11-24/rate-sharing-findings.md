# How much fitted rate variation removes the sharing penalty

The same two glass/epoxy delamination records support a continuous
trade-off between sharing rates and fitting recorded coordinates.
The cap (D) bounds the absolute difference between fitted rates at
each of the eight shared nominal load levels. The ordinate (E) is the
smallest common positional allowance on the full set of observations.

## Exact breakpoints and thresholds

The table rounds the thresholds to six decimals. The coordinate
allowances are in mm. The two rate-gap caps are in mm per 1,000
reported cycles. Half relief is the smallest cap that removes half of
the extra allowance due to sharing. Full relief first reaches the
separate-rate minimum.

| Switch margin | Shared allowance | Separate allowance | Half-relief cap | Full-relief cap | Decreasing segments |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0% | 1.949725 | 1.665740 | 0.034459 | 0.079948 | 20 |
| 1% | 1.951565 | 1.667511 | 0.034451 | 0.079929 | 21 |
| 10% | 1.979250 | 1.683342 | 0.032852 | 0.079760 | 25 |
| 25% | 2.055829 | 1.707114 | 0.026540 | 0.086761 | 37 |
| 50% | 2.238666 | 1.735975 | 0.014799 | 0.085432 | 42 |

At any fixed rate-gap cap, increasing the switch margin increases the
minimum coordinate allowance. The exact comparison checks 217 union
breakpoints across the four adjacent pairs and the constant tails.
The half-relief cap decreases across the five margins. The full-relief
cap reaches its largest value at 25%. Each retained full-relief
witness attains the cap at all eight nominal loads.
[Exact rational comparison](rate-sharing-analysis.json)

## Proof boundary

The study retains all 16,777 raw rows, 100,662 lexical numeric slots,
46 observed blocks, 52 planned slots and six absences. The rates stay
nonnegative and ordered within each specimen. The coordinate is continuous at one
switch per gap, with the chosen margin measured on the reported cycle
axis. At zero gap between rates, the two specimens
share one rate per load. For larger gap caps the fit approaches the
minimum with independent rates and then stays there.

The proofs use exact weighted sums. Each decreasing segment has a
dual bound and two feasible profiles whose convex combinations attain
it. The tail starts at the smallest cap at which the exact independent
error is feasible. The prior source reductions only propose bases.
The independent audit reconstructs the source constraint in each dual
and verifies every frontier vertex against all original observations.
Across 145 segments and five constant tails, it checks 150 profiles,
2,516,550 source coordinate predictions, 6,600 bridges and 12,207
dual support rows.
[Proof and definitions](../../../../successors/rate-sharing-v1.0.1/reference.md)

The first frozen run used up its 63 supporting queries for the 25% margin
before closing that curve. Version 1.0.1 reconstructed the 196 original
selections, raised the limit and completed all five margins. Its report
exceeded the inherited 4 MiB limit at serialization. Version 1.0.2
reconstructs the exact certificates from all 290 persisted basis
selections and verifies the compressed report on readback.
[First refusal](rate-sharing-first.json) ·
[Serialization refusal](rate-sharing-v101-first.json) ·
[Packaging deviation](../../../../successors/rate-sharing-v1.0.2/deviation.md)

The frozen 1.0.1 README gives the first-command link a split date
directory. The serialization refusal above links to the canonical receipt.

These thresholds describe a constrained fit to previously exposed
records. Physical crack-growth rates, actuation times, fatigue
mechanisms, measurement error, lifetime and operating decisions require
separate evidence. The fixture-wire stop in DEM02 remains a censored
source outcome. The historical strict Python 3.11 native refusal
remains recorded. Fresh source export and installation are deferred
under the storage reserve.

[Study manifest](../../../../successors/rate-sharing-v1.0.2/results/study.json)
· [Complete certificates](../../../../successors/rate-sharing-v1.0.2/results/full-study.json.gz)
· [Independent audit](../../../../successors/rate-sharing-v1.0.2/results/audit.json)
· [Exact frontier coordinates](rate-sharing-analysis.json)
· [FND-01 artifact checks](rate-sharing-portable.json)
· [Verification](rate-sharing-verification.json)
