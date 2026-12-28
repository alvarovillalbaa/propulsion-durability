# Constant-rate lateral drift leaves a positive axial requirement

For the archived **50 N·m GFRP specimen**, a lateral shift that changes at a
constant rate per fatigue cycle cannot account for the ordered reversal
with common axial bow. With up to 10 mm of total lateral travel, the least
axial drift allowing a history without reversal lies between **41.8535 and
51.8150 equivalent bow mm per 100,000 cycles**. The lower endpoint covers
both directions of lateral drift and every feasible starting shift.
[Frozen method](../../../../successors/crack-front-affine-lateral-v1/README.md) ·
[Source benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Maximum total lateral travel | Direction | Required axial drift, equivalent bow mm per 100,000 cycles | Width |
| ---: | --- | ---: | ---: |
| 2 mm | Increasing | [51.8905, 51.9307] | 0.0402 or less |
| 2 mm | Decreasing | [48.9783, 51.9083] | 2.9300 or less |
| 10 mm | Increasing | [51.8905, 51.9307] | 0.0402 or less |
| 10 mm | Decreasing | [41.8535, 51.8150] | 9.9615 or less |

Endpoints are rounded outward. Each upper bound comes from a full affine
shift and signed bow history. The two increasing arms meet the 0.05-unit
width target. The two decreasing arms reached 512 rectangle splits, so
their wider intervals are retained.
[Exact bounds and witnesses](../../../../successors/crack-front-affine-lateral-v1/results/study.json)

The eight images span 309,839 cycles. At the 10 mm cap, a constant-rate
shift can move by at most 0.00807 mm between the images at cycles 682 and
932. The lower-bound certificate for the closest remaining cell involves
the contrast change across those two images. The prior per-image residual
model admitted zero reversal with common axial bow at a radius of
0.9375 mm. The difference shows why the timing of registration uncertainty
matters in this benchmark.
[Prior per-image threshold](crack-front-registration-threshold-findings.md)

With one shared lateral shift, the earlier axial bracket was
(51.9303, 51.9310]. The decreasing 10 mm arm supplies a witness below its
lower endpoint, establishing a reduction of at least 0.1154 equivalent
bow mm per 100,000 cycles. The upper limit on the reduction remains loose.
A joint contrast bound
using the same affine trajectory across adjacent images could tighten
the decreasing arms, whose rectangle bounds currently let each image
choose its contrast independently within the projected intervals.

The scope is a registration sensitivity calculation on one archived
laminate. Actual camera motion, continuous crack kinetics and transfer to
another material system still require independent evidence.
[Verification](crack-front-affine-lateral-verification.json)
