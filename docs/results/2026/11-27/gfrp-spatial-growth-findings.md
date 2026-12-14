# Slowing crack growth across the GFRP demonstrators

Both 40 N·m demonstrators slow at every coordinate in their common
recorded width from the first to the second interval and again from
the second to the third. The minimum rate drops over the first
transition are **17.11 mm per 100,000 cycles** in DEM_03 and
**12.42 mm per 100,000 cycles** in DEM_04. The processed profiles
share 146.775 mm and 149.801 mm of transverse support respectively.
[Carreras et al.](https://doi.org/10.1016/j.compositesb.2023.110529) ·
[Benchmark profiles and coupons](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

## Where the coupons cover the measured growth

| Demonstrator and cycles | Growth across the 50 mm strip (mm) | Coupon growth at 310 J/m² (mm) | Strip width within coupon range (mm) |
| --- | ---: | ---: | ---: |
| DEM_03, 10,010–51,010 | 9.872–11.177 | 9.319–17.815 | 50.000 |
| DEM_04, 10,005–50,005 | 8.678–9.497 | 9.092–17.380 | 25.254 |
| DEM_04, 50,005–150,005 | 5.898–8.027 | 22.730–43.450 | 0 |

The center of DEM_04 falls within the coupon range in the first
interval, while **24.746 mm** of the strip falls below it. In the
second interval even the greatest strip growth, **8.027 mm**, is
well below the smaller coupon estimate. The final profile in that
interval is still only 0.081 mm short of the nominal reinforcement
edge at the closest measured point. These three comparisons use
the parent's endpoint geometry screen. Later intervals still
contribute to the slowdown analysis.
[Earlier center comparison](gfrp-coupon-demonstrator-findings.md)

## How much the axial positions matter

| Demonstrator | Minimum per-image offset to erase slowing somewhere, first transition (mm) | Second transition (mm) |
| --- | ---: | ---: |
| DEM_03 | 2.481 | 0.886 |
| DEM_04 | 1.774 | 1.864 |

These are symmetric allowances for spatially uniform offsets to the
three recorded fronts in each comparison. The shared middle frame
contributes to both rates. The offsets measure sensitivity under that
assumption. Actual registration error remains uncalibrated here.

The width-weighted mean growth in the nominal reinforcement strip
is lower than in the pooled outer regions in all six intervals.
For the second interval the gaps are 4.313 mm in DEM_03 and
3.018 mm in DEM_04. These spatial contrasts cancel any uniform axial
offset applied separately to each frame. Transverse registration,
nonuniform distortion and causal attribution to reinforcement
remain open.
[Frozen method](../../../../successors/gfrp-spatial-growth-v1/README.md) ·
[Exact results](../../../../successors/gfrp-spatial-growth-v1/results/study.json) ·
[Audit](../../../../successors/gfrp-spatial-growth-v1/results/audit.json) ·
[Verification](gfrp-spatial-growth-verification.json)
