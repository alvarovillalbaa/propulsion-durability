# Exact fatigue intervals under coefficient ambiguity

The [weight-sensitivity study](../opole-optimal-weight-sensitivity-v1.0.1/README.md)
shows that equally good training fits can produce different held-out
outcomes. This sequel builds the actual interval family for each test
from its stress coordinates. Observed lives and runout flags enter
only after the interval family has been computed.

Let K be the squared life discrepancy factor. If the stress order
gives life anchors L and U, the fitted interval in cycles is
`[L / sqrt(K), U * sqrt(K)]`. Multiplying it by `sqrt(K)` gives
`[L, K * U]` with rational endpoints. A missing anchor leaves the
corresponding endpoint open. The result uses JSON null for an open
endpoint and exact fraction strings throughout.

The union preserves every life allowed by at least one fitted pair.
Its enclosing interval may bridge gaps. The intersection contains
only lives allowed by every pair and can be empty, even when every
pair provides two-sided support. The agreement rule requires all
pairs to provide both endpoints and their intersection to be nonempty.
The encompassing rule also requires both endpoints at every pair.

All coefficients and life anchors are bound to the same frozen
workbook cohorts. The audit uses an independent worksheet reader,
paints the optimal grid with ordered anchors, and checks the union
and intersection over the exact endpoint partition.

```sh
python3.12 -B successors/opole-optimal-intervals-v1/run_optimal_intervals.py seal
python3.12 -B successors/opole-optimal-intervals-v1/run_optimal_intervals.py capture --freeze-sha256 FREEZE_PIN
python3.12 -B successors/opole-optimal-intervals-v1/run_optimal_intervals.py audit --freeze-sha256 FREEZE_PIN --study-sha256 STUDY_PIN
```
