# Transverse calibration and paired projected area

Each frame's installed sites move together by an unknown transverse
translation. The integration region stays fixed at the observed
145 mm span. This study compares exact sites, nominal sites, freely
translated sites, bounded drift between frames, and a translation
shared by both frames. It keeps the earlier donor tubes and the
independent axial reading radius of 0.25 mm.
[Area study](../crack-front-area-v1/README.md) ·
[GFRP archive](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

For a fixed report and shift x, station separations stay constant,
so reading feasibility is invariant. To translate the directional
cone integral, integrate the same envelope between −x and W−x
and account for the common change to the de-trended readings.
The right and left edges remain outside every shifted site. The
cones at the two edges have opposite slopes of magnitude k, the
half-sum of the directional rates. The upper area is quadratic
with coefficient +k. The lower area has coefficient −k.

The upper paired change and the negative lower change are therefore
convex quadratics in the translations. Maximizing over the allowed
square, strip or diagonal only requires vertices. For a shared
translation of radius r the upper endpoint can increase by at
least 2kr² and the lower endpoint can decrease by at least 2kr²
at the same fixed reports. The width thus grows by at least 4kr²
relative to exact nominal positions, even when the displacement
is exactly common. The area difference remains sensitive to edge
coverage and to differences in the linear edge terms.

Each radius samples translated archived fronts and adds two
prescribed axial error patterns. Coupled arms are compared with
the independent arm on their respective admissible injections.
The independent audit builds the feasible polygon by half-plane
intersections and integrates cones directly at shifted sites.
Every scenario is reproducible from its hashed interval tape.

The actual calibration errors and their correlations remain
unmeasured. The model assumes a common translation of sites within
each image and supports the fixed observed span. Defects in the
donor tube, hidden edges, independent placement of individual sites,
and transfer to a component remain separate.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_placement.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit_placement.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/crack-front-area-placement-findings.md) · [Verification](../../docs/results/2026/11-26/crack-front-area-placement-verification.json)
