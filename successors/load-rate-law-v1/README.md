# Conditional nominal-load rate laws v1

What exact coordinate allowance is needed to fit constant nonnegative rates in
each labelled block, and how much more is needed to share rates at equal nominal
load or order them by load? The complete cohort has 16,777 rows, 46 observed
blocks, 52 planned slots and six absent blocks. All 57 block/record/pooled cases
and all nine nested comparisons are retained, including null results.

Read [protocol](protocol.json), [mathematical argument](reference.md) and
[source review](source-review.md). Capture preserves the first attempt. Exact
source-point primal/dual certificates cover all continuous nonnegative rates;
there is no finite slope grid or floating optimizer. Both least and greatest
feasible rate vectors attain every reported sharp conditional marginal bound.

The independent auditor uses a separate lexical parser and checks carried hull
facets, every original source point, source-pair dual bounds, complete rate and
intercept witnesses, groups and orders. It imports neither the primary parser nor
the hull/envelope optimizer. The exact Fraction library and serialization are
shared; this is not a formal proof checker or a second physical experiment.

Each block has a free intercept. Continuity and actual switch times are not
imposed. Gamma is the reported nominal target; constant actual loading is not
verified. Thus incompatibility concerns the declared relaxed blockwise family at
the specified allowance. It does not identify a physical load-history effect.
Compatibility does not construct a continuous material trajectory, reproduce the
author's model or establish calibrated coordinate/rate uncertainty or fatigue life.

No source values, clocks, prior protocols or outcomes change. There is no new
acquisition, measurement, hardware, operating authority or native predictor
admission. Only small standard-library work in existing Python environments is
performed; fresh installation/source export remains storage-gated.
