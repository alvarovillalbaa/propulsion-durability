# Older crack-front readings increase error on matched queries

For the same five query checkpoints in each direction, using
three-checkpoint-old readings gives **1.694 mm** width-MAE with
transferred local advance. Using the most recent readings gives
**0.859 mm**. The nominal difference is **0.835 mm**, and the
conservative enclosure with independent modeled ±0.25 mm issue
reading errors is **[0.335, 1.336] mm**, rounded outward.
[Frozen study](../../../../successors/crack-front-cadence-v1/README.md) ·
[Published optical archive](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Checkpoint age at query | Spatial width-MAE | Uniform width-MAE, DEM_03 → DEM_04 | Uniform width-MAE, DEM_04 → DEM_03 |
| ---: | ---: | ---: | ---: |
| 1 | 0.859 mm | 1.556 mm | 1.352 mm |
| 2 | 1.618 mm | 2.824 mm | 2.490 mm |
| 3 | 1.694 mm | 3.333 mm | 3.243 mm |

Spatial advance beats uniform advance at three steps on both
directional means with ±0.25 mm reading uncertainty. It has a
certified advantage in nine of the ten direction-query comparisons.
Comparing the three-step and one-step spatial forecasts, three-step
error is higher in eight of ten nominal comparisons and lower in
two. With modeled reading error it is certifiably higher in six,
with four indeterminate. At each indeterminate query, evaluating
different allowed reading-error corners gives both signs of the
age effect. The two directions share the same specimen histories
and reciprocal spatial errors.

Across the matched queries, the largest observed shortfall in
predicted leading extension rises from 1.284 mm at one step to
2.942 mm at three steps. The actual intervals span 15,356–325,000
cycles at one step and 125,356–465,000 cycles at three steps.
Keeping the same query set isolates what changes when older
measurements are used on the archive. The intervals and load
changes vary by query.
[Full matched and unmatched horizon outcomes](../../../../successors/crack-front-cadence-v1/results/study.json)

The result retains 36 forecast cases, 72 profile scores and all
14 reconstructed one-step cases from the earlier study. It
conditions on archived correspondence and processed optical
profiles of two GFRP specimens. Physical readout accuracy,
prospective timing and transfer to other specimens remain open.
[Benchmark article](https://doi.org/10.1016/j.compositesb.2023.110529) ·
[Verification](crack-front-cadence-verification.json)
