# Can one rate multiplier explain cross-specimen delamination?

The earlier glass/epoxy study found a positive transfer penalty
in all 40 comparisons between the two published specimens.
This successor gives the target specimen one positive rate
multiplier common to the eight nominal load levels. Each
comparison keeps its rate shape, switch margin and target
record. The target-only optimum remains the reference.
[Earlier transfer findings](../11-24/load-transfer-findings.md) ·
[Published glass/epoxy experiment](https://vbn.aau.dk/files/536328443/1_s2.0_S0142112323000968_main.pdf)

The fixed-vector comparison scales the archived training-rate
vector. The favorable comparison also selects the most helpful
rate vector from the entire training-optimal set. In both cases
the second specimen's observations select its multiplier and
alignment, so the results describe retrospective fit. A positive
penalty in the favorable comparison rules out a single common
multiplier as the full explanation within that model.
[Formulation and exact lifting](../../../../successors/load-scale-v1/README.md)

## Results

The common multiplier improves both transfer comparisons in
all 40 roles. In the favorable comparison, the reduction in
maximum coordinate error is **1.345–1.933 mm** from DEM01 to
DEM02 and **0.020–0.798 mm** in the reverse direction.
The penalty after scaling stays positive in all 40 cases.
It spans **0.121–2.387 mm** relative to the target-only
optimum. Scaling just the fixed training vector leaves a
penalty of 0.121–2.578 mm.

| Direction | Switch margin | Target-only optimum (mm) | Best training tie, unscaled (mm) | Best training tie and multiplier (mm) |
| --- | ---: | ---: | ---: | ---: |
| DEM01 → DEM02 | 0% | 0.766 | 2.913 | 1.484 |
| DEM02 → DEM01 | 0% | 1.666 | 4.139 | 4.053 |
| DEM01 → DEM02 | 50% | 0.844 | 3.203 | 1.320 |
| DEM02 → DEM01 | 50% | 1.736 | 4.402 | 3.983 |

The table uses the ordered shape. Across all four shapes
and all five switch margins, the selected attaining factors
in the favorable comparison range from 0.876 to 0.938 for
DEM01 → DEM02 and from 0.991 to 1.068 in reverse.
Each factor comes from one exact optimal witness.

The audit verifies 1,006,620 coordinate predictions, 2,640
transitions and 2,494 dual supporting rows. Twelve numerical
basis proposals were singular. Their receipts remain with
the subsequently accepted rational certificates for all
80 fits. The study and audit replay byte for byte on Python
3.11 and 3.12.
[Basis receipts](../../../../successors/load-scale-v1/results/bases/)

The source ledger retains both exposed specimens' 16,777
observations, 46 observed blocks, six absent slots and the
DEM02 fixture-wire stop. The model addresses reported crack
position and nominal loads. Physical switch timing, metrology,
transfer to additional specimens and fatigue life remain open.

[Exact study](../../../../successors/load-scale-v1/results/study.json) ·
[Independent audit](../../../../successors/load-scale-v1/results/audit.json) ·
[Verification](load-scale-verification.json)
