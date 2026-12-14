# The GFRP transition mismatch survives stable transverse shifts

Allowing **±5 mm of independent, time-stable transverse shift per specimen**, the two GFRP histories still require at least **0.60974 mm** of axial residual on the 50–100 mm strip after fitting a shared stationary distortion and instantaneous affine terms. Explaining that residual using bounded axial errors alone requires an error halfwidth of **at least 0.30487 mm per processed frame**. On the 55–95 mm strip the corresponding necessary halfwidth is **0.25106 mm**. These bounds cover continuous shift intervals. [Exact shift and history certificates](../../../../successors/gfrp-front-transverse-stability-v1/results/study.json) · [Zero-shift comparison](gfrp-front-stationary-bias-findings.md)

| Transverse shift halfwidth per specimen | Full history residual bounds, 50–100 mm | Full history residual bounds, 55–95 mm |
| ---: | ---: | ---: |
| 0 mm | 0.82955 mm, exact | 0.81354 mm, exact |
| 0.25 mm | 0.80883–0.82956 mm | 0.79117–0.79317 mm |
| 1 mm | 0.77976–0.82956 mm | 0.75897–0.77516 mm |
| 2 mm | 0.73674–0.82956 mm | 0.70047–0.77516 mm |
| 5 mm | 0.60974–0.82956 mm | 0.50212–0.77516 mm |

The table gives outward-rounded bounds where the optimum is enclosed. Each lower bound uses the paired profiles on either side of the change from 40 to 60 Nm, which every phase clock must match. Each upper bound uses a complete equal-phase witness at the specified or a smaller shift halfwidth. On the wide strip, the best available upper witness remains the zero-shift fit. On the interior strip, the upper witness at ±1 mm also applies to the wider allowances. [Stationary distortion and shift method](../../../../successors/gfrp-front-transverse-stability-v1/README.md)

For ±5 mm on the wide strip, the **transition alone** has a certified affine residual of 1.21948–1.22349 mm. One attaining upper witness uses shifts of −4.952 mm for DEM_03 and +4.921 mm for DEM_04. With those shifts the equal-phase fit of the complete histories leaves 1.27864 mm of residual, so a good transition fit cannot be treated as a good full-history fit. The ±1 mm transition cover on the wide strip reached its cell budget with a 0.00765 mm interval. The other nine transition bounds meet the 0.004 mm target. [Saved covers and witnesses](../../../../successors/gfrp-front-transverse-stability-v1/results/study.json)

The archive supplies processed fronts and test cycles. The shift and axial-error allowances are sensitivity parameters. Phase-dependent transverse motion would require constraints on the distortion profile, and the timing within the archived transition remains unobserved. [Carreras et al.](https://doi.org/10.1016/j.compositesb.2023.110529) · [Data v2](https://data.mendeley.com/datasets/vbs8kbv9wt/2) · [Verification](gfrp-front-transverse-stability-verification.json)
