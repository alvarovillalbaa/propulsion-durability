# One stationary correction fails three DEM_02 alignment trials

All nine registered combinations of lateral shifts and distortion
caps fail with a shared cubic spline on a 2.5 mm knot grid. Two
additional trials on a 1.25 mm grid fail at the expanded alignment.
Exact certificates establish positive residual excess in all
eleven cases. The finer trial at 0.25 mm⁻² also certifies a
**1.63280 mm⁻² lower bound** on the third-derivative cap of any
admissible shared smooth correction at that alignment. The result
leaves other alignments open.
[Study](../../../../successors/gfrp-stationary-warp-v1/README.md) ·
[Frozen outcome](../../../../successors/gfrp-stationary-warp-v1/results/study.json) ·
[Verification](gfrp-stationary-warp-verification.json)

## Registered alignment and growth band

The comparison uses archived DEM_02 cycles 163, 452, 682, 932 and
5902 at nominal axial scale. Each individual shift is bounded by
5 mm in magnitude. One function of the transverse image coordinate
plus two affine coefficients per frame must fit all ten pair
constraints on the continuous 50–100 mm strip. The allowed growth
width is 0.0004406 mm per elapsed cycle, with 25 µm of axial
reading allowance per frame. The first two templates take the
previous necessary minimum-span alignment and its threefold
expansion. The third follows the minimum-span alignment near the
previous global exclusion threshold. All shifts were rounded to
0.001 mm before the spline trials.
[Shared-optics alignment bounds](gfrp-shared-optics-findings.md) ·
[Independent-image fit](gfrp-joint-smooth-registration-findings.md)

| Template | Lateral shifts by cycle, mm | 2.5 mm grid at inherited cap | 2.5 mm grid at 0.025 mm⁻² | 2.5 mm grid at 0.1 mm⁻² |
|---|---|---:|---:|---:|
| Reference minimum span | −0.548, 0.548, −0.151, 0.538, 0.548 | 0.107709 | 0.094167 | 0.078547 |
| Expanded reference span | −1.643, 1.643, −0.453, 1.615, 1.643 | 0.032598 | 0.011187 | 0.002185 |
| Near-threshold minimum span | −4.466, 4.466, −2.698, 2.445, 4.466 | 0.108876 | 0.074734 | 0.108717 |

Each reported value is a certified lower excess, in millimetres,
that must be added to each side of the growth band for a solution
within that spline family. The inherited cap is approximately
0.010461341 mm⁻². The finite point sets in the certificates may
differ between trials. They need only contain enough constraints
to rule out a continuous fit.

## Exclusion without a knot grid

The observation weights in each exact dual are nonnegative and sum
to one after omitting the rows that bound the spline coefficients.
They cancel the per-frame affine terms. The remaining contributions
from one shared correction are weighted point evaluations with
coefficients βᵢ and locations xᵢ. Their moments of orders zero,
one and two vanish. The contribution therefore equals the integral
of the third derivative against the kernel
$P(t)=\tfrac12\sum_i\beta_i(x_i-t)_+^2$.
The script bounds the integral of |P| from above using exact
Bernstein coefficients on each interval and dyadic subdivision
where the sign is uncertain. If M is the measured contrast above
the permitted growth width and K is the trial cap, the remaining
excess is at least $M-K\int|P(t)|\,dt$. This applies to any
twice continuously differentiable shared correction with a
Lipschitz second derivative and |third derivative| ≤ K almost
everywhere. A second bound controls independent shift perturbations
using measured piecewise-linear slopes and the total variation of
each frame's kernel.

At the inherited cap, the lower excesses are 0.107042, 0.030906 and
0.105992 mm in template order. The corresponding certificates
remain positive under independent shift perturbations of at least
17.34, 4.87 and 14.70 µm per frame within the admitted domain.

## Finer grid at the expanded alignment

| Trial cap, mm⁻² | Lower excess on 1.25 mm grid, mm | Lower excess for any shared smooth correction, mm | Necessary cap for any shared smooth correction, mm⁻² |
|---|---:|---:|---:|
| 0.1 | 0.0005474 | 0.0001685 | ≥ 0.10487 |
| 0.25 | 0.0230595 | 0.0220457 | ≥ 1.63280 |

The stronger arbitrary-warp certificate remains positive at
0.25 mm⁻² with up to 0.258 µm of independent shift perturbation
per frame. These are bounds from the archived optical traces and
coupon comparison. Camera calibration, the full admissible shift
domain at these higher caps, and transfer to an independent
specimen still need evidence. The first nine-trial capture stays
frozen. The kernel analysis and grid refinement are recorded as
follow-ups.

## Reproduce the verification

```sh
freeze=52858c5be3bfdf409c8bdc0db15dcab4f007b483da2bbf5fabc5b2f5c25cb59d
study=581f445128930a152b35268b5048063decac6fa55f27eeefcadab6052088f2b3
python3.12 -B tools/verify_stationary_warp_export.py --freeze-sha256 "$freeze" --study-sha256 "$study" \
  --replay-python "$(command -v python3.11)" --audit-python "$(command -v python3.12)"
python3.12 -B tools/check_stationary_warp_kernel.py --study-sha256 "$study"
python3.12 -B tools/check_stationary_warp_refinement.py --study-sha256 "$study"
```

The gitless replay covered 328 hashed source files. Its independent
audit checked 224 dual terms, and the two finer-grid certificates
added another 70. All eleven trials were exclusions. The focused
tests exercised the continuous witness checker on fixtures.
