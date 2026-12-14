# Next-checkpoint crack forecasts from sparse observations

Use the same two GFRP demonstrators, query checkpoints and archived
donor as the [full-profile study](../crack-front-forecast-v1/README.md).
Replace the target's current full profile with its center reading or
three fixed readings at 36.25, 72.5 and 108.75 mm. Compare three ways
to reconstruct the current front across the 145 mm camera span.
[Published profiles](https://doi.org/10.17632/vbs8kbv9wt.2) ·
[Jensen et al. benchmark](https://doi.org/10.1016/j.compositesb.2023.110529)

Each reconstruction receives the archived donor's local advance or
its uniform width-mean advance. Within each pair the predicted mean
advance is the same. Score continuous width-mean absolute error and
leading extension against the next observed profile. The full
previous-profile control links the comparison to the earlier study.

The two forecast arms share the errors from their common readings.
If the input reading errors lie in ([-r,r]), the error interpolated
at every location also lies there. The local-minus-uniform absolute
error is monotone in this common error, with the direction determined
by the sign of the two predictions' difference. Integrate the
pointwise extrema over the observed span. This encloses the spatial
MAE difference for every admissible error vector. The enclosure can
be wider because it allows different error choices at each position.

Use Python 3.11 or newer and supply the independently recorded
digest of `freeze.json`.

```sh
python3.12 -B run.py replay --freeze-sha256 <sha256>
```

[Findings](../../docs/results/2026/11-25/crack-front-sparse-forecast-findings.md) ·
[Verification](../../docs/results/2026/11-25/crack-front-sparse-forecast-verification.json)
