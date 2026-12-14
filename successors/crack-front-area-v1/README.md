# Bounds on projected delamination area from three readings

Integrate the front's axial extension over the common observed 145 mm in the
published glass-fibre reinforced polymer demonstrators. Compare the existing
peak design with an area design on the same three whole-specimen folds.
[Published profiles](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Directional parent](../crack-front-directional-v1/README.md)

## Sharp width and optimal layout

For a directional trend with rise cap `p` and fall cap `m`, subtract
the linear tilt `s*x` with `s=(p-m)/2`. The new trend has symmetric
slope cap `k=(p+m)/2`. Subtract the same tilt from the raw front and
its readings. This adds the same known integral correction at both
ends of the area interval.

With tube diameter `d` and reading error `e`, the transformed raw
front lies between the minimum of the upper cones and the maximum
of the lower cones. The cones around each reported value have vertical
offset `d+e` and slopes `±k`. The interval exists when the tilted
readings' pairwise slope defects are at most `d+2e`. The cone extrema
are simultaneously attainable for the trend. A continuous raw front
can approach each integral bound by adjusting its discrepancy in
arbitrarily small neighborhoods of the finite probe sites. Thus the
reported bounds are the infimum and supremum, with a closed interval
used for coverage.

The pointwise width is at most `2*(d+e+k*distance_to_nearest_probe)`
by using the same nearest reading for both bounds. Constant tilted
readings attain this width everywhere in the envelopes. Integrating,
each edge gap of length `l` adds `k*l^2`, and each interior gap adds
`k*l^2/2`. At fixed span `W`, minimizing that quadratic gives the
equal-bin centers and sharp width `2*(d+e)*W + k*W^2/(2*n)` for
`n` probes. Between successive donor frontier breakpoints, the
minimum `p` and `m` vary affinely in `d`. The minimized area width is
therefore affine on each piece, so testing endpoints suffices.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) ·
[Findings](../../docs/results/2026/11-26/crack-front-area-findings.md) ·
[Verification](../../docs/results/2026/11-26/crack-front-area-verification.json)
