# Affine transfer of glass/epoxy delamination rates

Can a uniform rate offset as well as a multiplier account for the
remaining fit error between the two specimens? The study keeps the
eight nominal loads, both records, five switch margins and four rate
shapes of the previous comparison. The target can choose an affine
map of any training-optimal rate vector, with its own coordinate
alignment and switch times. [Previous multiplier-only study](../load-scale-v1/README.md) ·
[Published experiment](https://www.sciencedirect.com/science/article/pii/S0142112323000968) ·
[Source data](https://data.mendeley.com/datasets/gj69dy4pcp/1)

Write the source rates as r and the target rates as λr + β, with λ ≥ 0.
Lift the training rates and start variables by multiplying them by λ,
so every training inequality at its fixed optimal error becomes
homogeneous in the lifted variables and λ. Write u = λr. If q is the
target rate at the lowest nominal load, all target rates are then
q + uᵢ − u₀. For q ≥ 0 and ordered u, they are nonnegative. The signed
offset β = q − u₀ requires no split variables. Positive scaling and
translation preserve each registered shape.

At λ = 0 the anchored source inequalities, with a nonzero observed
duration at each rate, force u and the lifted starts to zero. The
target rates then all equal q. An existing training-optimal fit
supplies the source side of this load-independent model. Convex
combinations with a positive-factor feasible point also approach any
zero-factor optimum from positive factors.

Numerical simplex candidates supply bases. Exact rational primal and
dual checks certify the final minimum coordinate error. A separate
audit reconstructs every dual support from literal rows and checks
all observation and switch inequalities directly. The result is
retrospective and conditional on the formed model. Physical material
properties, prediction on new specimens and fatigue life remain open.
[Protocol](protocol.json)

Replay `run.py replay --freeze-sha256 HASH` with the hash in
the [verification receipt](../../docs/results/2026/11-25/load-affine-transfer-verification.json).
