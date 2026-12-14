# Calibration assignments change Opole fatigue-life verdicts

Changing the two calibration programmes changes containment in a
two-sided life interval for **126 of 286 recorded failures**. For 63
failures in each material, one assignment produces an interval that
contains the observed life and another produces a two-sided interval
that excludes it. Only **18 aluminum failures** and **zero steel
failures** have a two-sided interval containing the recorded life in
every assignment. [Exact fit, assignment and specimen records](../../../../successors/opole-calibration-assignment-v1.0.1/results/study.json)

| Outcome across the specimen's assignments | 7075-T651 | S355 |
|---|---:|---:|
| Recorded failures | 146 | 140 |
| Two-sided interval in all assignments | 18 | 0 |
| Two-sided interval in some assignments | 110 | 115 |
| Two-sided interval in no assignment | 18 | 25 |
| Contained in all assignments | 18 | 0 |
| Both a containing and an excluding two-sided interval | 63 | 63 |
| Falls below a calibrated lower endpoint at least once | 45 | 69 |
| Exceeds a calibrated upper endpoint at least once | 36 | 26 |

For example, S355 workbook row 122 failed at 2,599,907 cycles. Its
combined half-ratio programme at R = −1/2 gives 21 two-sided intervals
that contain the life and 20 with an upper endpoint below the observed
life. The other four of its 45 assignments lack a two-sided interval.
The runouts remain recorded test stops. Eight aluminum runouts and one
steel runout survive beyond a calibrated upper endpoint under at least
one assignment.

The census assigns every pair of available calibration programmes
while holding one whole programme out for evaluation. This gives
55 assignments per aluminum specimen and 45 per steel specimen.
A single refit is reused for each omitted triple across its three
evaluation choices. The two endpoints retain their separate
failure-based expansion scores. A training runout can contribute a
lower anchor. [Method and equations](../../../../successors/opole-calibration-assignment-v1.0.1/README.md)

The independent audit verifies all 385 exact training fits, 1,155 role
assignments and 15,050 specimen evaluations. It recovers the original
cyclic assignment in all 23 programme holdouts. The first implementation
stopped at rational serialization before producing study results. Version
1.0.1 preserves that attempt and records exact rational endpoints and
coefficients as strings. [Replay and audit](opole-calibration-assignment-verification.json) ·
[Retained first attempt](../../../../successors/opole-calibration-assignment-v1/results/capture-failure.json)

The assignments share specimens and loading programmes from one archive.
These counts describe sensitivity to the allocation of that evidence.
Calibration on independent campaigns or lots remains open.
