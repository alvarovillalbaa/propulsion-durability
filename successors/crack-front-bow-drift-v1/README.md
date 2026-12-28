# How much camera bow drift weakens the GFRP reversal?

The three [archived GFRP fatigue histories](https://data.mendeley.com/datasets/vbs8kbv9wt/2)
each supply eight attainable contrast intervals. The
[parent study](../crack-front-reversal-strength-v1/README.md)
varied the projected contrast error of each image independently.
Here the same ±4 mm equivalent-bow cap applies, but the signed
error can change by at most a registered number of equivalent-bow
millimetres per 100,000 elapsed cycles. Zero drift represents
one common error. The transverse shift arms stay independent
of the bow and keep their inherited contrast intervals.

At each checkpoint, the corrected contrast is the sum of an
attainable pre-bow contrast and a signed bow contribution.
The conversion is 33.75 mm² per equivalent-bow millimetre
under the inherited projection. Drift bounds consecutive
bow contributions using the actual interval lengths.

For any proposed rate limit, avoiding an earlier increase
and a later decrease both larger than the limit is equivalent
to one of eight pivot assignments. To the left of a pivot,
bound each forward increase from above. To the right, bound
each forward decrease from above. Each pivot is a graph of
exact inequalities of the form `value[v] >= value[u] + a - b*x`.
Here `x` is either the rate limit or the allowed drift. A
feasible potential shows that the proposed value is attainable.
A positive cycle rules it out. Each such cycle with positive
parameter coefficient sets a necessary lower bound. A cycle
independent of the parameter can establish infeasibility at
every value. Retain a sharp certificate for every pivot and
take the minimum over pivots.

This gives sharp rates at the registered drift values and sharp
inverse drift thresholds for the named rates over the entire
nonnegative drift domain. The independent audit rebuilds the
inequality graph by role and checks the saved cycles and all
primal inequalities. It also evaluates the actual ordered rate
directly on each attaining history.

The comparison concerns projected growth contrast from the same
recorded GFRP fronts. Time coherence and the amplitude of actual
camera error remain unmeasured. The result leaves physical
crack speeds, fracture mechanisms and transfer to propulsion
components unresolved.

```sh
python3.12 -B -m unittest discover -s tests
python3.11 -B run_drift.py replay --freeze-sha256 <pin> --study-sha256 <pin>
python3.12 -B audit_drift.py --freeze-sha256 <pin> --study-sha256 <pin>
```
