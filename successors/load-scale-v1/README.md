# A common rate multiplier for cross-specimen transfer

The earlier experiment finds a transfer penalty across all 40
directions, switch margins and nominal-load rate shapes. This
successor tests whether a single positive factor common to all
eight nominal loads accounts for that penalty. Both records
are from the same published glass/epoxy delamination experiment.
[Prior transfer study](../load-transfer-v1/README.md) ·
[Source experiment](https://vbn.aau.dk/files/536328443/1_s2.0_S0142112323000968_main.pdf) ·
[Source dataset](https://doi.org/10.17632/GJ69DY4PCP.1)

The first calculation takes the archived training-optimal
vector and chooses only a scale factor and alignment for the
held-out record. Substituting the fixed rates times the factor
leaves a linear program. The second calculation may choose
any training-optimal rate vector. It is an intentionally
favorable retrospective comparison because the held-out
coordinates inform the choice of both factor and training tie.

## Exact lifting

Let the training error remain at its certified independent
optimum. In the resulting training inequalities A x ≤ b, x
contains both the load rates and the nonnegative block-start
increments. For a positive factor λ use new variables u = λ x.
The training inequalities become A u ≤ λ b, linear in u and
λ. The held-out inequalities share the lifted rates but carry
their own unscaled starts and error. Ordered, convex, concave
and affine shapes are homogeneous in the rate vector.
Dividing the training variables by the optimal λ reconstructs
a training-optimal witness.

The closed LP also includes λ = 0. At that value, the scaled
training inequalities force each of the shared rates to zero
because there are observations with positive duration at every
load. A zero-rate test trajectory is constant. Its error is
half the range of all measured test coordinates, above the
admissible unscaled transfer error in every registered role.
Thus the closed LP optimum has λ > 0 and certifies the
positive-scale problem.

Float or Decimal calculations propose bases. Exact rational
primal and dual witnesses establish the optima. The audit
reconstructs the dual supports from literal observation
rows and verifies all coordinate corridors and trimmed
transitions. The six absent blocks and DEM02 fixture-wire
censoring remain in the source ledger.

The comparison concerns one scalar explanation inside the
specified model and exposed data. Physical rate calibration,
transfer to other specimens and fatigue life remain open.
[Registered protocol](protocol.json)

Replay `run.py replay --freeze-sha256 HASH` using the
[verification receipt](../../docs/results/2026/11-25/load-scale-verification.json).
