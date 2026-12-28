# GFRP coupon rates and early growth in the reinforced demonstrator

The five coupon medians around the published unreinforced reference of
310 J/m² bound the first recorded center growth of both 40 N·m demonstrators.
The next interval in DEM_04 gives 5.89821 mm of growth, below the coupon
range of 22.73–43.45 mm over the same 100,000 cycles. The last recorded
front in that interval comes within 0.08143 mm of the nominal reinforcement
edge in the central strip.
[Carreras et al., Figure 5, Table 5, and Section 5.3](https://doi.org/10.1016/j.compositesb.2023.110529) ·
[Published PDF](../../../../successors/gfrp-coupon-demonstrator-v1/source/carreras-et-al-2023.pdf) ·
[Benchmark data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

## Recorded growth and coupon comparison

Both observed endpoints must remain strictly before the nominal 25 mm
reinforcement edge across the 50–100 mm strip. Growth is the change in
extension at the plate center, at 75 mm. The constant-drive comparison
uses the range of five specimen medians in a ±5 J/m² window around
310 J/m², or 0.0002273–0.0004345 mm per cycle.

| Demonstrator | Archived cycles | Center growth (mm) | Coupon growth at 310 J/m² (mm) | Within the range |
| --- | ---: | ---: | ---: | --- |
| DEM_03 | 10,010–51,010 | 10.60620 | 9.3193–17.8145 | Yes |
| DEM_04 | 10,005–50,005 | 9.16915 | 9.0920–17.3800 | Yes |
| DEM_04 | 50,005–150,005 | 5.89821 | 22.7300–43.4500 | No |

For the third row, independently adjusting each observed center position
by a symmetric allowance would require at least 8.41590 mm per endpoint
to overlap the coupon range. This calculation imposes a coordinate
allowance and supplies no estimate of measurement error. The 0.08143 mm
margin uses the maximum extension anywhere in the observed central strip.
Any larger allowance on the edge location can invalidate this endpoint
screen. Figure 5 supplies nominal geometry and the sampling leaves
between-checkpoint crack positions unresolved.

## Driven-rate sensitivity and late growth

Equation 2 gives 316.48822 J/m² when evaluated at the printed dimensions
and modulus with a Poisson product of 0.308² as a sensitivity assumption.
E 04's measured energy tops out at 312.535503 J/m², and F 17 has
only three rows inside the ±5 J/m² window. The rule requires the energy
to lie within each specimen's range and five nearby rows per specimen.
The five-coupon comparison therefore has no score at 316.48822 J/m².
[Carreras et al., Section 3.1.1](https://doi.org/10.1016/j.compositesb.2023.110529)

The separate inverse check interpolates positive coupon medians between
the 27 shared 5 J/m² bin centers from the earlier study. In the last
325,000-cycle interval of each test, the center averaged 2.78010 × 10⁻⁶
mm per cycle in DEM_03 and 3.78725 × 10⁻⁶ in DEM_04. Both are below
the smallest interpolated coupon rate, 7.7 × 10⁻⁶ mm per cycle, so
neither rate has an equivalent drive on that grid. The inverse grid
ends at 307.5 J/m² and uses a separate reduction of the coupon data.

The result bounds transfer within this archived benchmark. The
comparisons leave local energy release, sources of the slowdown, and
independent-lot transfer unresolved. The source data were available
before the analysis was frozen.
[Method](../../../../successors/gfrp-coupon-demonstrator-v1/README.md) ·
[Canonical results](../../../../successors/gfrp-coupon-demonstrator-v1/results/study.json) ·
[Independent audit](../../../../successors/gfrp-coupon-demonstrator-v1/results/audit.json) ·
[Verification](gfrp-coupon-demonstrator-verification.json)
