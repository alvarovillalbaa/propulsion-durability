# Lower fatigue-life calibration with right-censored tests

Hold the original fit, lower anchors and loading-programme roles fixed.
For a supported row with lower anchor `l`, squared training discrepancy
`K` and eventual life `n`, the smallest squared expansion needed at the
lower endpoint is `max(1,l²/(K*n²))`. The two assigned calibration
programmes must each contain a lower anchor. The applied factor is the
maximum across their supported rows.

A recorded failure fixes its score. A right-censored stop at `c` admits
every score from one to `max(1,l²/(K*c²))` under the closed constraint
`n >= c`. The first extreme is attained by choosing a sufficiently
large finite lifetime; the second uses the boundary for the survival
inequality. These are possible completions of an unknown life. Neither
extreme supplies an observed failure. Independently varying the runout
completions yields the entire expansion bracket between the maxima of
row minima and row maxima. This is a sharp bracket in the declared
completion model.

On each supported evaluation row, the expansion range `[d_min,d_max]`
produces the lower-endpoint range `[l²/(K*d_max), l²/(K*d_min)]` in
squared cycles. A failure at or above the highest possible endpoint
satisfies every completion. A failure below the lowest endpoint
violates every completion. In between, its verdict depends on the
calibration runout lives. For a held-out runout, observed survival can
establish that it reached every possible lower endpoint. A shorter
stop leaves the verdict unresolved because the life is right-censored.

The audit checks the range endpoints by exact inequalities and verifies
active rows, every held-out classification, the unmodified failure-only
baseline and aggregate counts. Folds share archived specimens in
different roles. Counts describe this campaign and the lower endpoint
of this model. Population coverage and transfer to new lots require
independent evidence.
[Directional baseline](../opole-directional-calibration-v1.0.1/README.md)
