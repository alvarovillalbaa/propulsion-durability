# Can spatially varying coupon energy explain the early GFRP fronts?

Use the same pre-edge front pairs and axial affine registration as
the [previous study](../gfrp-affine-registration-v1/README.md).
Allow each position to select its own supported coupon energy. Each
affine coupon cell projects to one connected rate interval whose
extrema are endpoints of its lower and upper rate bounds. Keep all
such intervals, their connected union and the energy support gaps.
[Published profiles and coupons](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

For the measured union, let $B$ be its total rate width and $n$ the
cycles in one front pair. A nominal pair has sharp affine-free
displacement width $w$. Axial reading error of magnitude $e$ in
each image changes a three-point inter-frame contrast by at most
$4e$. Therefore the smallest allowance compatible with the rate
support is at least $\max(0,w-nB)/4$. It is attained at nominal
transverse registration. Apply the optimal affine tilt, center the
result in the allowed displacement interval, then clip ordinates to
its endpoints. Sharing each correction between the two images needs
at most $\max(0,w-nB)/4$ per image. Any value of the clipped rate
has a supported coupon coordinate in the connected rate projection.
The energy coordinate may jump between supported components.

For the early target intervals, repeat the independent ±5 mm
transverse cover with threshold $nB+4e$ and $e=0.025$ mm.
Failure to close a leaf remains an open case. The attained nominal
allowance also bounds the minimum allowance over all allowed shifts
from above. The test permits independent affine terms for adjacent
front pairs. A fit supplies a mathematical compatibility witness
under these freedoms.

Run `python3.12 -B run_span.py seal`, then
`capture --freeze-sha256 PIN` once. Verify with
`replay --freeze-sha256 PIN --study-sha256 HASH` and
`audit_span.py --freeze-sha256 PIN --study-sha256 HASH`.
