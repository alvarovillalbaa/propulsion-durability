# Crack-front forecasts with older observations

Forecast a fixed archived query after retaining the target's
three readings from one, two or three checkpoints before it.
Carry that spatial correction forward on the archived donor front.
The uniform comparator starts from the same estimate and uses the
same mean advance. Both forecasts use only the designated issue
readings from the target. Keep the archive's actual elapsed cycles
and load-phase changes alongside the checkpoint ages.
[Processed optical data](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Earlier one-step study](../crack-front-sparse-forecast-v1/README.md)

Compare the ages on the five query indices supported at all three
horizons in each direction. Report the full horizon cohorts
separately. For each query, score width-mean absolute error and
leading extension. An additional enclosure uses ±0.25 mm modeled
axial error in the issue readings. Shared observation errors admit
the prior pointwise bound on spatial versus uniform error. In an
age comparison, each forecast can change by at most one reading
radius in width-MAE because the correction is a convex interpolation
and the absolute value is 1-Lipschitz.

These are the published checkpoints on two wind-energy GFRP
demonstrators. The intervals between checkpoints differ in length.
Physical probe accuracy, other specimens and prospectively chosen
inspection times require separate evidence.

```sh
python3.12 -B run.py replay --freeze-sha256 <digest-from-verification>
```

[Findings](../../docs/results/2026/11-25/crack-front-cadence-findings.md) ·
[Verification](../../docs/results/2026/11-25/crack-front-cadence-verification.json)
