# Area sensitivity of training-optimal Opole fatigue fits

The [previous study](../opole-optimal-intervals-v1/README.md) gives
every optimal pair of coefficients full standing, including isolated
points and lines. This successor retains that result and measures the
area of each set of pairs that yields the same life bounds. Exact
dominance breakpoints make each open rectangle constant. Its mass is
the product of the two interval lengths, normalized over the training
optima in that fold.

The three envelopes cover at least 100%, 99% and 95% of the optimal
area by allowing equal budgets in the two endpoint tails. Each count
refers to support for the *whole fitted interval*, with missing bounds
treated as infinite endpoints. The envelopes use training outcomes
and withheld stresses. Scoring uses withheld outcomes in a separate
step. A right-censored stop can contradict an upper life bound.

The area measure is uniform in these particular coefficient
coordinates. It has no empirical interpretation as a distribution
over parameters or over facet, specimen, or component lifetimes.

```sh
python3.12 -B successors/opole-optimal-area-v1/run_optimal_area.py replay --freeze-sha256 FREEZE_PIN --study-sha256 STUDY_PIN
python3.12 -B successors/opole-optimal-area-v1/run_optimal_area.py audit --freeze-sha256 FREEZE_PIN --study-sha256 STUDY_PIN
```
