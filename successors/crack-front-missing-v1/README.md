# Crack-front peak intervals with missing readings

Reopen the three frozen directional fits to the processed GFRP crack fronts.
Let (p) and (m) be their rise and fall limits. For fixed surviving positions,
the largest distance to a reading in the directed metric is the maximum of
the left edge distance times (m), the right edge distance times (p), and
the widest interior gap times (h = pm/(p+m)). The peak interval has sharp
worst width equal to this radius plus the fitted tube diameter and twice
the modeled axial error. Flat reported readings attain the width.
[Published data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

For (k-1) known missing readings and (n) installed positions, the worst
left and right surviving positions are (x_k) and (x_{n-k+1}). The widest
possible adjacent-survivor gap is a distance (x_{i+k}-x_i). A proposed radius
therefore gives linear difference constraints on the original ordered sites.
Summing the constraints around any directed cycle requires its total cost
to be nonnegative. Each cost is affine in radius with nonnegative slope.
The strongest cycle bound gives a minimum, and feasible potentials at that
radius supply attaining positions. The proof preserves the 5 mm installed
spacing even when readings are removed.

An independent audit derives a lower bound by chaining edge and interior gap
constraints. It enumerates the survivor sets directly and checks the reported
worst widths and archived intervals using intersections of all cone pairs.
Whole-front incompatibilities in the low-moment folds remain visible.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-25/crack-front-missing-findings.md) · [Verification](../../docs/results/2026/11-25/crack-front-missing-verification.json)
