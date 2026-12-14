# Cross-specimen transfer on the nominal-load grid

Use the same two exposed glass/epoxy variable-amplitude delamination
records as the [curvature study](../load-curvature-v1/reference.md).
Each record has its own crack-coordinate offset and gap switch times.
The model gives each nominal load a nonnegative rate and makes the
coordinate continuous across switches. The prescribed common margin
trims both ends of each observed transition gap. The four shape
classes are ordered, convex, concave and affine, all with the same
nondecreasing load order. The underlying tests use double-cantilever
beam specimens under block loading. [Jensen et al., source article](https://doi.org/10.1016/j.ijfatigue.2023.107595) ·
[Source records](https://doi.org/10.17632/GJ69DY4PCP.1)

Hold out one whole specimen while learning the nominal-load rates.
Run both directions, four shape classes and the five parent margins.
The **frozen-rate transfer** takes the accepted single-training-record
optimal witness unchanged. For the held-out record, minimize maximum
absolute coordinate residual by choosing its initial coordinate and
the gap switches. Thus held-out data select only nuisance alignment
in this comparison. The source loads are in the same observed grid.
Both records were exposed in earlier studies, so this is a
cross-specimen transfer diagnostic within the existing dataset.

## The entire training-optimal face

To test whether a different training tie could avoid the transfer
penalty, allow one shared rate vector across the two records. Fix the
training error at its previously certified optimum. Minimize the
held-out error over this whole feasible face. This is a deliberately
favorable retrospective bound on what a training-optimal fit could
achieve. It uses held-out observations for tie breaking. Both the
frozen-rate result and this bound keep the rates themselves
unchanged between records.

Write each first coordinate as
`beta_i = y_i(first) + z_i - E_record`, with `z_i >= 0`.
The first observation requires that nonnegativity. In the hull-reduced
linear inequalities, the coefficient of the error variable appears
only in observation upper rows for the corresponding record.
Substitute the exact training optimum in those rows, keeping the
held-out error as the objective variable. The bridge inequalities
stay unchanged because they stay within one record and its error
offset cancels. The rates, order, curvature, continuity and sample
corridors are otherwise the parent model. The exact primal and
nonnegative dual, with equal objectives, certify the best-tie
held-out optimum. Numerical proposals only select a candidate
basis. Refusals are preserved and rational arithmetic determines
acceptance.

For a fixed rate vector, the two endpoints of every permissible
switch give an interval of coordinate increments between the first
observation of one block and that of the next. Each block's
observations yield an interval of feasible first coordinates at a
given residual. Propagating and intersecting these intervals gives
a feasibility test, and backward selection gives an explicit
alignment. A binding pair of measured observations and the maximum
or minimum intervening increment gives the matching lower bound,
as in the [fixed-rate parent calculation](../load-curvature-v1/reference.md).

The audit rebuilds the supporting rows directly from the literal
cycle clock and measured crack coordinates.
It checks the predictions and trimmed transitions for both transfer
arms. It also compares the held-out-only optimum, the best-tie
transfer and the frozen witness. A positive best-tie penalty
excludes every training-optimal rate vector attaining the
held-out-only error under these assumptions. The six absent blocks
and DEM02's fixture-wire censoring remain as recorded. Neither arm
identifies a material law, a physical transition clock or life in service.
