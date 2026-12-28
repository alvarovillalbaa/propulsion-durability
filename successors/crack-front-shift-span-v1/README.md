# How a shared transverse offset changes the GFRP reversal bounds

Keep the original eight images per specimen, their cycle counts,
the outer-minus-center contrast within 5–140 mm, and the
[archived model of axial bow](../crack-front-bow-drift-v1/README.md).
The source comprises three laboratory GFRP demonstrators.
[Published data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

Let every transverse shift stay within ±5 mm. Give the image
sequence one unknown center in that range, and let each image
depart independently from it by at most the registered residual
radius. This is equivalent to capping the largest minus the
smallest shift at twice the residual radius. A zero residual
gives one shared shift. A 5 mm residual recovers independently
shifted images. The axial bow bounds act separately.

For a cell of possible centers, each uncorrected contrast has
an independently attainable interval over the union of its
permitted shifts. Solve the inherited bow-drift graph on these
widened intervals. Removing the same-center requirement within
the cell can only lower the objective. At a fixed center,
the interpolation intervals are attainable simultaneously. Keep
a witness with that center, one bracketing shift pair per
image, and the signed bow and corrected contrast histories.

Bisect the cell with the smallest lower bound until the gap
to a feasible history is at most 0.25 mm² per 100,000 cycles
or the registered split limit is reached. Combine the covering
cell proof with the independent-shift lower bound from the
parent. The audit independently integrates the raw profiles
and checks a positive-cycle certificate for every pivot in
each cell with a positive lower bound. It also verifies the
upper witness by directly scoring all ordered rate pairs.

```sh
python3.12 -B -m unittest discover -s tests
python3.11 -B run_span.py replay --freeze-sha256 <pin> --study-sha256 <pin>
python3.12 -B audit_span.py --freeze-sha256 <pin> --study-sha256 <pin>
```
