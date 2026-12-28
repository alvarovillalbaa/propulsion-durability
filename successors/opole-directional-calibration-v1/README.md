# Calibrating fatigue-life bounds in separate directions

The [symmetric programme calibration](../opole-programme-calibration-v1/README.md)
widens both ends of a life interval by the same factor in
opposite directions. This successor holds the three programme
roles, original minimax fit and training anchors fixed.

Let `K` denote the squared training factor, `l` and `u`
the lower and upper life anchors, and `n` an observed failure
life. The least squared lower expansion is
`max(1,l²/(K*n²))`. The least squared upper expansion
is `max(1,n²/(K*u²))`. Take each maximum over that
endpoint's supported failures within each of the two assigned
calibration programmes. Use the larger of the two per-programme
maxima as the applied factor. A programme without a supported
failure cannot calibrate that endpoint. The squared calibrated
life interval is `[l²/(K*D_lower), K*u²*D_upper]`.

The primary comparison uses the same two-sided calibration
failures as the symmetric method. With that support, the
asymmetric interval is contained in the symmetric one. Its
multiplicative width expands by `sqrt(D_lower*D_upper)`
from the raw fit, compared with `max(D_lower,D_upper)`
for the symmetric interval. The paired evaluation measures
how many contained lives remain and how much width decreases.

A second arm admits one-sided calibration failures for the
endpoint they support. It may add coverage, change width
or retain only one calibrated bound. Censored tests remain
separate. Their stop time can contradict an upper bound or
be compatible with it. Their eventual failure life stays unknown.

The frozen predecessor has already been audited against the
workbook. This study independently verifies the new factors
on its pinned calibration and evaluation records. The
reported intervals are descriptive tests on one campaign.
