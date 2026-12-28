# Bounding leading crack extension from three readings

Use the published Appendix B GFRP fronts on the registered 145 mm
camera span. Fit caps on the absolute slope from the two 40 N·m programs
before scoring their transfer to the complete 50 N·m program. Also
exchange the two 40 N·m programs as repeated-test controls.
[Source dataset](https://doi.org/10.17632/vbs8kbv9wt.2) ·
[Benchmark article](https://doi.org/10.1016/j.compositesb.2023.110529)

The distance coordinate `s(y)` is the integral of the positive slope cap
from the left endpoint. An admissible crack front is one-Lipschitz in
that coordinate. For observed values `m_i` at `s_i` and axial allowance
`e`, sparse readings are consistent exactly when
`|m_i-m_j| <= |s_i-s_j|+2e` for every pair. The lower envelope
`max_i(m_i-e-|s-s_i|)` and the upper envelope
`min_i(m_i+e+|s-s_i|)` both belong to the admissible class and honor the
reading intervals. Taking the maximum of each envelope gives the sharp
interval for leading extension. The lower endpoint equals `max_i(m_i-e)`.

The interval width for any consistent readings is at most `2e+R`,
where `R` is the maximum distance to the nearest probe in the slope
coordinate. Constant readings attain that width. Three radius-`R`
neighborhoods cover at most `6R` of the coordinate span. Placing the
three probes at the centers of equal thirds attains this bound, and
inverting `s` gives their transverse positions. This is an optimal
worst-case design for the specified cap.

For archives with exact nominal sample locations, any true reading shift
in `[-e,e]` can be represented as a translated center of the corresponding
probe interval. The all-negative shift yields the lowest possible upper
bound, and the all-positive shift yields the highest lower bound. Both
preserve nominal consistency. All shifts remain consistent precisely when
the nominal reading differences obey the cap without an allowance.
Report exact held-out complete-profile compatibility independently.

The [protocol](protocol.json) fixes all folds, layouts and radii. The
source is the existing [benchmark acquisition](../benchmark-crack-front-v1/README.md).
The [verification receipt](../../docs/results/2026/11-25/crack-front-peak-bounds-verification.json)
holds the external pin.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 SHA256
```
