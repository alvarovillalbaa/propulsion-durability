# Pointwise growth remains detectable with independent image shifts

At 50 N·m, with each transverse shift bounded by ±5 mm and axial
reading error of ±0.25 mm, pointwise front order raises the mean
lower bound on projected growth by **53.58 mm²** in the independent
shift model. It certifies positive growth in **153 of 350** cases,
up from **50 of 350** with a nonnegative total-change constraint.
All 350 intervals cover the archived area change.
[Published GFRP profiles](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Earlier ordered analysis](crack-front-area-order-findings.md)

| Relative shift allowed | Coverage | Positive lower with total constraint | Positive lower with pointwise constraint | Mean lower-bound lift |
|:---|---:|---:|---:|---:|
| Independent, up to 10 mm | 350/350 | 50/350 | 153/350 | 53.58 mm² |
| Bounded drift, up to 2.5 mm | 182/182 | 26/182 | 108/182 | 71.55 mm² |
| Shared shift, 0 mm | 70/70 | 10/70 | 53/70 | 75.13 mm² |

On the **same 70 equal-shift injections**, the independent, bounded-
drift and shared models certify growth in **30, 42 and 53** cases,
respectively. Relaxing the shared assumption to independent shifts
lowers the guaranteed growth by **26.39 mm² on average** on this
matched cohort. For the nominal DEM_02 readings from 163 to 452 cycles,
the lower bound falls from 17.86 mm² with shared shift to 13.65 mm²
under bounded drift and to zero under independent shifts.

All 2,432 independent, 1,280 bounded-drift and 512 shared cases retain
coverage across the four radii. The order constraint raises lower
ends without reducing an upper end in these cases. The optimizer
checks continuous relative motion, keeps exact probe coincidences
separate from nearby limits, and tests every quadratic cell for a
stationary minimum. No minimizing result in the archive required a
stationary point or an excluded shift. A synthetic case verifies that
checking only the box corners can still overstate the lower bound.

The study reuses processed optical data, the inherited donor shape
tubes and the measured checkpoint order. The translation errors
are modeled over a fixed observed span. Metrology calibration,
site-specific displacement, between-checkpoint behavior and physical
inspection use remain open.

[Protocol](../../../../successors/crack-front-area-drift-v1/protocol.json) ·
[Exact results](../../../../successors/crack-front-area-drift-v1/results/study.json) ·
[Verification](crack-front-area-drift-verification.json)
