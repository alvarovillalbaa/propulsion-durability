# Three readings of a delamination front across load schedules

How much of the leading extension can three transverse sample positions
capture when the positions are chosen on a different fatigue load schedule?
This reanalysis uses all 24 previously admitted Appendix B coordinate files
from Carreras et al. The original measurements are processed optical fronts
from three glass-fiber-reinforced polymer demonstrators in a wind-energy
benchmark. DEM_02 used one load step. DEM_03 and DEM_04 were designed as
repeat two-step tests and stay together in the split.
[Data and CC BY 4.0 license](https://doi.org/10.17632/vbs8kbv9wt.2) ·
[Article, Table 5 and Appendix B](https://vbn.aau.dk/ws/files/536328951/1_s2.0_S135983682300032X_main.pdf).

The leading extension is the maximum of the piecewise-affine front within
the established 0–145 mm camera span. For three positions, the miss is that
leading extension minus the largest of their readings. Use candidate sites
at 5 mm increments including both span endpoints, plus the quarter, center
and three-quarter locations. This gives 33 distinct locations. The fixed
three-site comparison uses those three fractional locations. The primary
fitted layout keeps the center and chooses the other two sites. The second
fitted layout may use any three distinct sites.

Exhaustively minimize the worst donor-snapshot miss. Break ties by the sum of
donor misses and then by coordinates in ascending lexicographic order. Fit
each layout to one load-schedule group and assess it on the entire other
group. Record both directions, overall and snapshot misses, and each
held-out miss above the corresponding donor maximum. The all-snapshot best
grid layouts quantify what is possible retrospectively on the same fronts.
The candidate grid includes the fixed comparator and the primary criterion
requires a strictly smaller held-out maximum in both directions.

The independent check converts the worst-miss objective to a coverage
problem. At an error threshold, a site covers each snapshot whose leading
extension is within that threshold of the reading at the site. A layout can
attain the threshold exactly when its selected sites cover every snapshot.
Check that some eligible layouts cover at the reported optimum and zero
cover at strictly smaller error. Enumerate the attaining layouts to verify
the secondary tie-breaks. Both interpolators and all scores use exact
rational arithmetic.

The camera span and coordinate geometry are inherited from the
[source study](../benchmark-crack-front-v1/README.md). The archived data
support grouped retrospective transfer and a grid-specific optimum.
Interpolation, ideal point readings, unknown optical error and two
load-schedule groups limit what can be inferred about new specimens or
physical inspection systems.

## Replay

```sh
python3.12 -B run.py replay --freeze-sha256 <digest-from-verification>
```

Results retain every observed held-out miss, along with the exact rational
training and test scores for each layout. The sibling source provides the
24 input files and hash-pinned acquisition metadata, with its frozen
readers and catalog provenance.
