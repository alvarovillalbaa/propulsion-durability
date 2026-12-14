# The target policy changes the forecast question

The [parent source review](../delamination-block-v1/source-review.json) owns the
physical boundary. [Jensen, Carreras, Bak and Lindgaard (2023)](https://data.mendeley.com/datasets/gj69dy4pcp/1)
report two glass/epoxy mode-I delamination repetitions with block loading and
image-derived mean coordinates. Their supplied centred derivatives are
retrospective. The source is CC BY 4.0;raw bytes are unchanged and all new
operators/targets/scores are derived changes,without author endorsement.

## A causal window,then an evaluation-only target

At row i,both slope estimators use only the current and earlier N,a and reported
block ID. The reset version is the exact hash-pinned parent streaming observer.
The carry version runs the same observer under a constant internal regression
epoch,retaining points in [Ni−2000,Ni] even across reported switches. This does
not alter source block labels or reset physical coordinates. At least three
distinct cycle observations are required. Missing estimates and negative slopes
remain;elapsed-window maturity is a support description,not physical validity.

Both slopes anchor a_hat_j=a_i+r_i(Nj−Ni);persistence uses r_i=0. After the
entire causal observation pass,choose the first same-file row j with
Nj≥Ni+2000. It can lie in another reported block or cross multiple boundaries.
No interpolation or additional future input is invented. If no such row exists,
the outcome is SOURCE_END_BEFORE_HORIZON,without a physical failure/censoring label.
Actual horizons remain explicit,including observation gaps. Current block and
future transition relation are distinct data roles;the future relation is never
an online feature.

The old within-block target exists exactly when this global first target lies
before the end of the anchor's reported segment. Restricting the new matrix to
SAME_SEGMENT therefore must recover every old reset/persistence score. Every old
reset support/rate is also checked. These equalities distinguish a new estimand
from an accidental implementation change.

## Matched scores and computational enclosure

For each record and anchor block,retain all three pair comparisons under
ALL_TARGETS,SAME_SEGMENT,CROSSES_SEGMENT and ALL_ESTIMATED,RATE_WINDOWS_MATURE.
Each pair uses identical available anchor/target rows. Mature requires every
non-persistence member to have a full elapsed window in its own regression
epoch. Empty groups retain NO_MATCHED_TARGETS. Different pairs can have different
coverage;their estimates must not be compared as if their populations were equal.

Errors are exact rational differences of reported coordinates and extrapolations.
The inherited accumulator bounds each row's signed,absolute and squared error
on a 10^-12 grid before integer summation. It also directly accumulates
|e_left|−|e_right| for the paired mean absolute-error gap. This respects shared
errors rather than treating two arm intervals as independent uncertainties.
A negative upper gap favors the left arm,a positive lower gap favors the right,
and overlapping bounds remain unresolved unless the gap is exactly zero.
Arithmetic gaps are not sensor uncertainty,confidence intervals or population
error coverage.

## Separate reconstruction and explicit shared dependencies

The primary reuses hash-pinned parent streaming/parsing APIs. The audit reuses
the separately written parent lexical parser,prefix moments and centred Cramer
normal equations. It independently bisects reset/carry support and global
targets,rebuilds every tape entry and scores,and checks both observer states
under all registered prefix mutations. Future coordinates,blocks,source rates,
normalized ratios and unused G cannot influence a prefix prediction.

Parsers,numerical APIs,Score/Fraction primitives and the written definitions are
explicit inherited dependencies;there are no source-tree copies or claims of an
independent arithmetic library or formal proof checker. The new question lies
in the target/window controller and its eligibility/coverage consequences.

## Unannounced continuation is not identified by a prefix

As a separate authored control,two continuous positive-slope continuations start
from the same observed prefix and cutoff coordinate. At horizon H their targets
are y1=a+r1 H and y2=a+r2 H. Any identical-prefix point prediction z satisfies
max(|z−y1|,|z−y2|)≥|y1−y2|/2 by the triangle inequality. The registered rates
are invented illustrations,not possible-load bounds calibrated from the source.
This establishes no actual-material lower error floor or uncertainty distribution.
It states why arbitrary unannounced future loading cannot be recovered merely
by changing the past-only regression.

Gmax/Gc does not supply minimum load,R-ratio,absolute Gc,complete control traces,
authenticated switching cycles or a physical load-history law. Source-file
identity is not an authenticated specimen serial. Decreases and signed/noisy
coordinates remain,without healing or life claims. The comparisons are exposed,
overlapping reported-coordinate diagnostics from two repetitions;physical
calibration,prospective validation and metal/blade/motor transfer remain open.
