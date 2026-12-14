# Registration error and the advance of a GFRP crack front

Compare the largest axial extension between consecutive archived
snapshots using three readings from each. Reuse the donor-fit
directional slopes, tube diameter and probe positions. [Parent study](../crack-front-directional-v1/README.md) · [Source fronts](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

A reading at transverse position `x` on span `W` is the true axial
extension plus `b + a*(x/W - 1/2)` and local residual. The common
shift `b` cancels in the difference if it is shared by both images.
The tilt `a` can still alter the inferred peak because the two peaks
may lie at different transverse positions. Each frame's allowed tilt
is found from the pairwise directional lapse between de-tilted readings.
Where tilt is shared, intersect these allowed intervals.

At fixed tilt, the lower peak is the largest corrected reading minus
local tolerance. The upper peak is the maximum of the lower envelope
of directed cones, plus the tube diameter and tolerance. Within a
probe gap, rising cone lines are parallel, as are falling lines. The
gap's highest point is bounded by the rising ceiling at the right end,
the falling ceiling at the left end, and the height at their intersection.
Taking the minimum of these bounds eliminates the spatial variable.
All bounds are affinities of tilt. Subtracting the lower peak of the
earlier frame adds another minimum over linear terms. Their upper
extreme occurs at a tilt endpoint or a pairwise line crossing. Swapping
the frames produces the other side of the peak-advance interval.

Compare sharing against affine errors that can change from one frame
to the next. The independent-per-reading predecessor gives a second
comparison. The archive scores use nominal readings and processed
peaks. If both full fronts meet the donor-fit shape class, their true
advance is compatible with every allowed reading error by construction.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-freeze-sha256>
python3.12 -B audit.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-25/crack-front-registration-findings.md) · [Verification](../../docs/results/2026/11-25/crack-front-registration-verification.json)
