# One quadratic registration correction across both GFRP load phases

The same static tilt and quadratic bow can reconcile the recorded DEM_03
and DEM_04 fronts in both load phases with ±25 µm of rigid axial
translation per image. The infimum of the modeled bow magnitude is bracketed
between 0.168986967870 and 0.168988805271 mm over the 50–100 mm strip.
The zero-translation case remains unresolved for the full history.

The correction applied to DEM_04 is `h*u + q*u²`, with
`u = (y − 75 mm) / 25 mm`. The quadratic contribution is zero at the
center and equals `q` at each edge. Negative `q` moves the edge
readings toward smaller axial values relative to the center. Images
retain their original profile ordinates. Each image can additionally
receive a constant translation within the stated halfwidth.

| Translation halfwidth | Necessary lower bound on abs(q), rounded down | Strict witness abs(q), rounded up | Witness tilt h |
|---|---:|---:|---:|
| Zero | 0.260856973062 mm | Unresolved | — |
| 25 µm | 0.168986967870 mm | 0.168988805271 mm | −0.776078237501 mm |
| 50 µm | 0.077116962677 mm | 0.077118800078 mm | −0.783396762821 mm |

Two decisive frame pairs give the lower bounds for arbitrary separate phase
clocks. For each of their four strict orderings, an exact positive
combination of source-knot inequalities eliminates tilt and bounds bow.
The three alternatives to the retained ordering are excluded within the
registered ±4 mm bow range at each tested translation budget. The
surviving ordering requires negative bow. Tied pair times would require a
constant corrected difference throughout the strip. A nonzero quadratic
has nonzero second derivative inside every source segment, and the raw
pair differences are nonaffine across the strip.

The witnesses at ±25 and ±50 µm use the previous shared clock with rate 1
and offset −20,108.5 cycles for DEM_04, measured from each specimen's
first frame. They satisfy every adjacent order continuously, which
implies all earlier-to-later comparisons. The audit evaluates endpoints and
interior stationary points in each source interval. Every active maximum
for these two witnesses is at a source knot. The exact widths of the two
brackets are about 1.84 nm in the model. The study retains the tighter
system's rejection at zero as unresolved. The 0.260856973062 mm lower
bound applies regardless of the choice of phase clocks.

The audit reopened 29,048 source rows, verified 12 pair-order projections
and reconstructed 28 continuous comparisons. Python 3.11 replay matched
the frozen study byte for byte, and Python 3.12 verified the certificates
independently in the Gitless source stage. These bounds describe
compatibility of selected published profiles under a registration model.
The numerical bracket width carries no camera metrology or empirical
uncertainty estimate. The two specimens and their calibration require
independent measurements to attribute the discrepancy physically or
validate a prospective growth law.

[Frozen method](../../../../successors/gfrp-autonomous-front-bow-v1/README.md) ·
[Exact first outcome](../../../../successors/gfrp-autonomous-front-bow-v1/results/study.json) ·
[Verification](gfrp-autonomous-front-bow-verification.json) ·
[Previous tilt-only study](gfrp-autonomous-front-tilt-findings.md)
