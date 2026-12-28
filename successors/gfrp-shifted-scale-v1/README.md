# Axial scale with continuous transverse registration

This successor refines the continuous independent transverse-translation
bound for the first interval of the 50 N·m demonstrator. The two frames
at 163 and 452 cycles can each shift by ±5 mm. Each has its own axial
scale, tilt, offset and ±25 µm axial reading allowance. The local growth
rate can take any value in the inherited connected coupon projection.
[Parent result](../../docs/results/2026/11-28/gfrp-axial-scale-findings.md) ·
[Archived measurements](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

For a certified point optimum `p`, weight the same profile constraints
at the same comparison ordinates throughout a shift rectangle. The
weights still cancel or give nonnegative coefficients on the affine
variables. They give a coefficient of `-1` on the scale radius `r`.
The right-hand side stays `-p`. Let `m_i` be the minimum of the
resulting scale coefficient in frame `i` over its translation interval.
The weighted rows force

```text
-r + sum(m_i s_i) <= -p
1-r <= s_i <= 1+r
r >= (p + sum(m_i)) / (1 + sum(abs(m_i)))
```

Each weighted coefficient is continuous and piecewise affine in its
own shift. Check the translated source knots and the interval endpoints
using rational numbers. The equation bounds the radius directly
throughout the rectangle. A rectangle may inherit an ancestor's dual
constraint weights. The full partition gives a global lower bound and
a certified feasible probe supplies the upper bound. The first pair is
necessary for any simultaneous five-frame fit with the same allowances.

The protocol limits the refinement to 160 additional bisections. The
audit checks the final partition, the exact weighted inequalities on its
leaves, and the primal and dual at every new point. It computes weighted
minima directly from the source ordinates and reuses the parent's
independently checked reader for each point certificate.

```sh
python3.12 -B run_refinement.py seal
python3.12 -B run_refinement.py capture --freeze-sha256 FREEZE
python3.12 -B run_refinement.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B audit_refinement.py --freeze-sha256 FREEZE --study-sha256 STUDY
```
