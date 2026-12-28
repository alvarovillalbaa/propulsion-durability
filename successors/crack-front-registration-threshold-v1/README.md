# Registration error needed to remove the archived GFRP reversal

Invert the [shared-center transverse study](../crack-front-shift-span-v1/README.md)
on its 50 N·m specimen. The same eight archived fronts and recorded
cycles enter the balanced outer-minus-center contrast. Lateral shifts
remain within ±5 mm and equivalent axial bow remains within ±4 mm.
[Published GFRP profiles](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

At a fixed lateral residual radius and axial drift, test whether any
corrected history has zero ordered reversal. This means there is a
valley pivot with no strict increase before it and no strict decrease
after it. For each cell of shared center values, enlarge the allowable
lateral shift interval of each image to the union across the whole cell.
An exact positive cycle for every pivot proves that this cell cannot
contain a zero-reversal history. A feasible fixed center gives a witness
through the continuous measured-contrast brackets and its signed bow.

The feasible set grows when either error allowance grows. Bisect the
selected error allowance with the other held fixed, keeping a cover at
the last excluded endpoint and a witness at the first feasible endpoint
found above it. The true minimum is strictly above an excluded
endpoint and at most the feasible one. Resolve exact zero by a witness
there. Report widths within 0.001 mm for residuals, or 0.001 equivalent
mm per 100,000 cycles for axial drift, subject to the frozen limits.

A prior feasible independent-bow witness at zero lateral residual
gives a finite upper drift bound through its largest adjacent bow
change per observed cycle interval. The two 40 N·m controls already
exclude zero at maximum lateral and axial support, which suffices
for every narrower allowance here.

The audit independently integrates the measured fronts, covers all
possible shared centers at each excluded endpoint, and scores the
witnesses using the original cycle spacings. The thresholds describe
sensitivity to hypothetical registration errors in this benchmark.

```sh
python3.12 -B -m unittest discover -s tests
python3.11 -B run_threshold.py replay --freeze-sha256 <pin> --study-sha256 <pin>
python3.12 -B audit_threshold.py --freeze-sha256 <pin> --study-sha256 <pin>
```
