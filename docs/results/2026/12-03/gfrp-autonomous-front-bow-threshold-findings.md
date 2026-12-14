# Exact translation threshold for static quadratic GFRP registration

Under a common static tilt and quadratic bow within the registered
±4 mm bow range, the open infimum of the per-image axial translation
halfwidth is about **24.166406817 µm**. Every admissible fit exceeds the
exact threshold. The lower certificate allows different specimen clocks
in each phase. A single shared clock suffices to approach the bound
from above.

The correction applied to DEM_04 is `h*u + q*u²`, where
`u = (y − 75 mm) / 25 mm` on the 50–100 mm strip. At the limiting
registration, `h ≈ −0.775834357` mm and `q ≈ −0.172050256` mm.
The exact rational translation and correction coefficients are in the
frozen outcome. The admissible bow magnitude has the same affine
open infimum on the newly closed interval immediately above the
threshold through ±25 µm as on the previous ±25–50 µm interval.
The limiting bow magnitude at the threshold is about 172.050256 µm.

Two decisive pairs fix their directions throughout the lower translation
range. The higher-load pair DEM_03 at cycle 600,366 and DEM_04 at cycle
670,578 then determines the necessary translation. For each of its two
directions, each earlier projection certificate gives two affine
bounds on bow as translation varies. A source comparison can absorb at
most twice the per-image halfwidth, so each source inequality gains the
term `−2e`. A fixed bow-domain bound stays constant. The forward
direction first permits a nonempty interval in closure at the new
threshold. The reverse remains excluded throughout zero to ±25 µm.
The raw profile differences exclude tied times for all three pairs.

At the threshold, the largest continuous chain demand in each phase
equals twice the translation halfwidth. This gives a full-history fit
in closure. Convex interpolation toward the previous strict ±25 µm
fit produces admissible fits arbitrarily close above the threshold.
A concrete strict fit uses ±24.583203408 µm. The binding pair
inequalities remain strict, so the infimum itself is excluded.

The independent audit verified four lifted inequalities and 28
continuous adjacent comparisons across the boundary and the strict
witness. It reopened 29,048 source rows. The frozen result replayed
byte for byte in the Gitless source stage. Camera uncertainty and
prospective growth behavior still require independent measurements.

[Frozen method](../../../../successors/gfrp-autonomous-front-bow-threshold-v1/README.md) ·
[Exact first outcome](../../../../successors/gfrp-autonomous-front-bow-threshold-v1/results/study.json) ·
[Verification](gfrp-autonomous-front-bow-threshold-verification.json) ·
[Previous frontier](gfrp-autonomous-front-bow-exact-findings.md)
