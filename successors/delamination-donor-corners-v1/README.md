# Refit the transfer clocks at every donor reading corner

Both transfer clocks inherit the same nonnegative two-coefficient
fit. The donor horizon is chosen afresh for every endpoint combination
of the cumulative crack readings in Figure 14a. The 200-cycle donor
has seven nonzero ordinates. The pair of 100-cycle donors has fourteen.
Use the exact reading intervals retained by the prior analysis.
[Protocol](protocol.json) · [Original clock study](../delamination-history-clock-v1/README.md)

For a fixed horizon, the two normal equations give the unconstrained
fit. If one coefficient is negative, its nonnegative optimum lies
on the corresponding coordinate plane. The optimum explains the
squared data norm by the inner product of the fitted coefficients and
the two observation moments. This ranks horizons with the same donor
without recomputing their common squared norm. Each fit checks
nonnegative optimality by complementary slackness.

Every donor corner has two marginal bounds on the difference of
target mean absolute errors. Those bounds bracket the exact joint
target interval. Searching the most threatening marginal values
first allows the study to skip a joint solve only after an attained
witness has already reached or passed that marginal bound. The
remaining target extrema use one reading per cumulative ordinate.

```sh
python3.12 -B run.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
