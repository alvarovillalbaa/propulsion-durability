# Spatial crack extension in three GFRP demonstrators

The benchmark reads the 24 processed Appendix B coordinate files
from Carreras, Bak, Jensen, Lequesne, Xiong and Lindgaard, Mendeley
Data v2, DOI 10.17632/vbs8kbv9wt.2. The source is attributed under
CC BY 4.0. Retained coordinate files match the original publisher
bytes. The derived study adds a separate spatial comparison.
[Versioned dataset](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) ·
[Benchmark article](https://www.sciencedirect.com/science/article/pii/S135983682300032X).

## A common spatial comparison

Every processed front is piecewise affine within the registered
0–145 mm transverse camera span. For each snapshot, compare minimum,
leading extension, width-mean extension and three fixed readings at
one-quarter, one-half and three-quarters of the span. The best constant
under maximum absolute error is the midpoint of the smallest and
largest extensions. Its error is half their difference. Both extreme
positions attain that bound for the chosen constant. The same lower
bound applies to any other constant, by the triangle inequality.

For each pair, align either a flat front or an older full profile
using the target's detected midpoint. Both comparisons have the same
one-point information at the target. The older shape is translated in
the extension direction so it passes through that reading. Compare
consecutive snapshots within each demonstrator, then transfer profiles
between the two nominal repeat schedules DEM_03 and DEM_04 at
corresponding source checkpoints. The source cycle numbers stay with
each snapshot. The archival repeat comparison allows small differences
in actual cycle count.

Use the union of the two sets of transverse knots to calculate every
linear error segment. The leading and maximum errors occur at knots.
Integrate absolute error over the span, splitting at any sign change.
Round each exact area outward to one billion ticks per mm² before
pooling it. The independent calculation uses the direct zero-crossing
position and verifies every retained bound. Interval overlap preserves
an unresolved ranking.

The results concern the detected fronts on this common span and
the ability to reconstruct a current shape given its midpoint.
Between-checkpoint evolution, optical detection error, structural
service limits and prediction from a previously unobserved center
remain separate research questions.

## Replay

Use the frozen protocol digest in the
[owner receipt](../../docs/results/2026/11-25/benchmark-crack-front-verification.json).

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-freeze-sha256>
```
