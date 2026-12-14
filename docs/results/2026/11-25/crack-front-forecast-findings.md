# Archived spatial advances improve the next crack-front forecast

Across seven forecasts in each transfer direction, adding the
donor's local advance to the previous target profile reduced
width-mean absolute error from **1.541 to 1.096 mm** for DEM_03 to
DEM_04 and from **1.558 to 1.096 mm** in the reverse direction.
The uniform and spatial forecasts predict the same width-mean
advance. The local advance has the lower error in five checkpoint
pairs per direction, with one loss and one overlapping score interval.
[Frozen protocol](../../../../successors/crack-front-forecast-v1/protocol.json) ·
[Published GFRP profiles](https://doi.org/10.17632/vbs8kbv9wt.2)

| Forecast on seven transitions | DEM_03 → DEM_04 width-MAE (mm) | DEM_04 → DEM_03 width-MAE (mm) |
|---|---:|---:|
| Hold the previous profile | 5.542 | 5.849 |
| Transfer donor's mean advance | 1.541 | 1.558 |
| Transfer donor's spatial advance | 1.096 | 1.096 |
| Scale donor mean by earlier phase progress | 1.597 | 1.721 |
| Scale donor spatial advance by earlier phase progress | 1.151 | 1.247 |

The unscaled spatial residual is the donor increment minus the
target increment. Reversing roles changes its sign and gives
the same absolute spatial error. Treat the two directions as
matched comparisons of the same two specimens.

Using the past-only scale lowers spatial MAE in the three
higher-load forecasts per direction, from 0.859 to 0.599 mm
and from 0.859 to 0.641 mm. The lower-load forecasts worsen,
raising the all-stage average in both directions. At the load
transition, the uniform arm scores 0.591 mm in DEM_03 to DEM_04
against 0.697 mm for the spatial arm. In the reverse direction
the uniform arm scores 1.040 mm. Over all seven transitions,
the largest local underprediction with raw spatial transfer
is 2.881 and 3.246 mm in the two directions.

On the six matched cases per direction where two target profiles
are available, projecting the last observed pointwise rate gives
9.355 and 9.669 mm of mean spatial error. On those same cases,
the unscaled spatial donor gives 0.969 mm in both directions.
The published checkpoint intervals are uneven. The forecast uses
the designated target query cycle, the target prefix and an
archived donor profile at the corresponding endpoint.
[Per-checkpoint scores and feature cycles](../../../../successors/crack-front-forecast-v1/results/study.json)

The source is a wind-energy GFRP benchmark. The analysis conditions
on its processed profiles, fixed transverse registration and
retrospective checkpoint labels. It verifies 709,430 affine
error segments across 82 evaluated forecasts. An independent
laminate, prospective measurement schedule and calibrated optical
error are needed for transfer beyond this archive.
[Benchmark paper](https://doi.org/10.1016/j.compositesb.2023.110529) ·
[Verification](crack-front-forecast-verification.json)
