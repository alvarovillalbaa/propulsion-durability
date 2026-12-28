# Processed DEM_02 axes and local texture displacement

The drawn red lines and the tabulated contours agree when **both
axes are reversed**. From top to bottom the raster rows correspond
to descending transverse coordinates. Rightward movement in the
raster decreases tabulated crack extension. With each frame's
own row pitch and one median axial intercept, the largest arithmetic
discrepancy is **0.00000539 mm** across all 14,592 rows. This is
agreement between the two digital exports under rounding.
[Publisher archive](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

Across cycles 682 to 932 and the reverse comparison, **37 of 80**
texture searches meet the registered correlation criterion. The
retained shifts span at most **four raster rows** in either
direction. After applying the two pitches and the verified
bottom-origin coordinate mapping, the largest absolute shift is
**0.332 mm** rounded outward.

| Comparison | Supported searches | Table-coordinate transverse range |
| --- | ---: | ---: |
| 682 to 932 | 20 of 40 | −0.332 to −0.00096 mm |
| 932 to 682 | 17 of 40 | +0.00096 to +0.332 mm |

The 80 searches cover 20 locations, two sample lattices and
both directions. The 43 searches that fall short of the
correlation criterion remain unresolved. The earlier 1.874 mm
sensitivity threshold corresponds to approximately 22.98 rows
at either image's pitch. The accepted local texture shifts are
smaller than that threshold. A full-front error bound still
requires evidence for the unresolved windows, deformation and the
publisher's feature extraction.
[Earlier sensitivity bound](crack-front-lateral-speed-findings.md)

The audit checked 98,000 integer translation scores, all 32
frame-orientation alternatives and the 80 coordinate-converted
supports. An independent system decoder reproduced the RGB
bytes of all eight publisher PNGs.

The original capture stopped on its shared-scale requirement and
the first axis capture stopped on list order. Both are retained
with the versioned corrections. The two-axis investigation followed
inspection of the positive-axis residuals on these same records.
[Per-frame scale revision](../../../../successors/crack-front-processed-registration-v1.0.1/README.md) ·
[Final axis revision](../../../../successors/crack-front-processed-registration-v1.0.3/README.md) ·
[Exact results](../../../../successors/crack-front-processed-registration-v1.0.3/results/study.json)
