# Leading crack bounds with local shape discrepancy

Reuse the [archived three-probe comparison](../crack-front-peak-bounds-v1/README.md)
and its held-out specimen assignments. A processed front `f` is admitted
if a continuous `L`-Lipschitz trend `g` lies within a sup distance `r`
everywhere on the 145 mm span. The donor data determine both parameters.
[Published profiles](https://doi.org/10.17632/vbs8kbv9wt.2)

The smallest `2r` equals `max (|f(x)-f(y)|-L|x-y|)` over the
span. A compatible Lipschitz trend is the upper envelope of cones
starting at `f(x)-r` with falling slope `L`. Pairwise inequalities
put the same envelope below `f+r`. Both surfaces in the two-coordinate
defect are affine on knot rectangles cut by the diagonal. Thus the
maximum occurs at knots or on the diagonal, where the defect is zero.
Scanning in coordinate order finds the active maximum without storing
all pairs. Track the shortest and longest active separations to obtain
both one-sided derivatives of the optimized width.

If each reading `m_i` varies by at most `e` around the raw front,
the trend satisfies intervals of radius `r+e` at the probes.
The leading raw value is at least `max_i(m_i-e)` and at most the
largest upper trend envelope plus `r`. The worst-case width is
`2e+2r+L*R`, where `R=145/6 mm` for the equal-third centers.
For equal readings the lower limit is attained by a constant front.
The upper limit is attained by the upper trend envelope and a
continuous discrepancy rising from `-r` at the probes to `+r`
at a farthest transverse point. This proves sharpness for the
assumed function class.

Read the [frozen protocol](protocol.json) and the
[verification receipt](../../docs/results/2026/11-25/crack-front-discrepancy-verification.json).

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 SHA256
```
