# Sensitivity to the calibration programme assignment

This retrospective census uses the archived Opole 7075-T651 and S355
tests. For each evaluation programme, assign every possible pair of
other programmes to calibration. The remainder defines the training
fit and anchors. All assignments retain full programmes and the three
roles are disjoint. One fit per omitted triple is shared by the three
choices of evaluation programme in that triple.

The fit retains the [separate axial and shear coefficients](../opole-separate-mean-weights-v1/README.md),
minimum squared discrepancy and original tie rule. The search uses
bitsets covering the exact intersection coordinates and intervening
intervals in the coefficient square. A fine partition for feasibility
leaves the union of closed forbidden rectangles unchanged. The final
tie rule still uses only the active rectangle edges at the optimum.

The two calibration programmes independently contribute the largest
lower- or upper-expansion score among failures with the respective
anchor. Each endpoint requires support in both programmes. The applied
expansion is the larger of those two scores. This uses the
[endpoint-inclusive directional method](../opole-directional-calibration-v1.0.1/README.md).
Training runouts can supply lower anchors. Calibration runouts supply
no failure score. An evaluation runout certifies observed survival to
a lower endpoint it reaches. A witnessed stop above the upper endpoint
excludes that endpoint. A stop before an endpoint gives only partial
information about the eventual life.

The study records every training fit and role assignment, the hash of
each full set of evaluated rows, and per-specimen counts and endpoint
ranges across assignments. It independently reconstructs literal source
rows, checks the exact fit and coefficient tie rule, and recovers the
original cyclic assignment for every evaluation programme. Assignment
counts reuse the same tests and describe sensitivity to the holdout
design within this campaign. Population coverage and transfer to new
lots or installed parts require separate evidence.

Version 1 stopped before producing outcomes when the inherited encoder
encountered a rational endpoint. This successor writes exact rationals as
strings before constructing hashes or opening a result file. The assignment,
fit, calibration and scoring rules are identical to the first freeze.
[Retained failure](../opole-calibration-assignment-v1/results/capture-failure.json)
