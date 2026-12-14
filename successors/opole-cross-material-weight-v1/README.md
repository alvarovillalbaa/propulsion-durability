# Mean-stress weight transfer between materials

Each fold holds out one load programme in one of the two
materials in the Opole fatigue workbook. The coefficient adds
the same fraction of each mean stress to its respective cyclic
stress amplitude. The [recipient fit](../opole-mean-weight-transfer-v1/README.md)
chooses that coefficient from the remaining programmes of the
recipient material. This study adds a donor fit using the other
material after withholding the same programme label there when
it exists. Both fits use the inherited nonnegative mean-stress
cohort, axial near-zero rule and exact minimax tie rule.
[Publisher data](https://data.mendeley.com/datasets/spcvbphfdn/2)

Only the coefficient crosses materials. Both arms use recipient
training lives and right-censored stops to calibrate the minimum
discrepancy and locate the life bounds for withheld stresses.
A failure supplies a possible upper or lower anchor, and a runout
supplies a lower anchor. The controls retain the original
amplitude-only comparison and rerun the recipient fit.

On identical held-out failures with both sides available, compare
coverage and the exact upper-to-lower life ratio. If the two
directional anchors are `L` and `U` and the fitted squared
discrepancy factor is `k`, the interval is `[L/sqrt(k), U*sqrt(k)]`
and the width ratio is `k*U/L`. Reporting the fitted factor and
the shared-case widths distinguishes geometry changes from a
looser fit. Comparing all bounded cases also records gains and
losses in which stresses admit an interval.

The audit parses worksheet observations separately, sweeps closed
coefficient intervals, verifies the full optimum set and reconstructs
the two recipient life envelopes and the amplitude-only control.
The resulting comparison is retrospective. Additional specimen
lots, other multiaxial load histories and installed propulsion
components require separate validation.
