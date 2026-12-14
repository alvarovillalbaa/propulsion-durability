# Exact axial drift thresholds for affine lateral motion

For the eight archived images of the **50 N·m GFRP specimen**, the smallest
axial drift permitting a corrected history without the ordered reversal is
**51.81123 equivalent bow mm per 100,000 cycles** when lateral travel can
reach 10 mm. The minimum with one shared lateral shift is **51.93064**.
Thus even the most favorable constant-rate lateral path in the full
modeled support lowers the requirement by only **0.11941** in the same
units, about 0.23%. Each value is rounded here from a rational minimum
with an attaining history.
[Frozen method](../../../../successors/crack-front-joint-affine-v1/README.md) ·
[Published benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Total lateral travel allowed | Direction | Minimum axial drift, equivalent bow mm per 100,000 cycles | Attaining endpoint shifts |
| ---: | --- | ---: | --- |
| 0 mm | Shared | 51.93064 | +5 to +5 mm |
| 2 mm | Increasing | 51.93064 | +5 to +5 mm |
| 2 mm | Decreasing | 51.90676 | +5 to +3 mm |
| 10 mm | Increasing | 51.93064 | +5 to +5 mm |
| 10 mm | Decreasing | 51.81123 | +5 to −5 mm |

The earlier 10 mm decreasing bracket spanned 41.8535 to 51.8150.
It allowed the two images in each cell of the path parameter search to
choose their contrasts independently. The new bound extremizes the
change itself, along one affine path. For the attaining pivot at cycle
452, the pair at cycles **682 and 932** supplies the binding requirement.
Its most favorable measured change is still a drop of about **4.37157
mm²** under the 10 mm cap. The axial correction has to offset that drop
over 250 cycles. Each other pivot has a higher required minimum.
[Exact pair extrema, pivot bounds and witnesses](../../../../successors/crack-front-joint-affine-v1/results/study.json) ·
[Previous bounded search](crack-front-affine-lateral-findings.md)

The source geometry and modeled bow limits define this threshold for one
specimen. Actual camera motion and fatigue service limits require separate
measurements.
[Verification](crack-front-joint-affine-verification.json)
