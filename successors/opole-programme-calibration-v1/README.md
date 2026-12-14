# Calibrating fatigue intervals on complete loading programmes

The [separate axial and shear weights](../opole-separate-mean-weights-v1/README.md)
fit on all other programmes before evaluation. This successor
uses three disjoint roles inside each fold. One programme is
for evaluation, its next two neighbours in sorted cyclic
programme order are for calibration, and the rest supply
the fit and anchors. Each programme appears once in evaluation.

At the exact training optimum, denote the squared discrepancy
factor by K, and the training life anchors by l and u.
The predicted squared interval is [l²/K, K u²] wherever
both anchors exist. The smallest squared expansion containing
a calibration failure at life n is max(1, l²/(K n²), n²/(K u²)).
A programme contributes its maximum among two-sided failures.
An unsupported or censored trial never supplies a score.
With both calibration programmes represented, use the larger
programme maximum. This squared expansion is also the factor
by which the multiplicative interval width grows.

Score calibrated and uncalibrated intervals on the same
supported evaluation failures from ready folds. Count the
other failures and censored tests separately. The audit
independently reconstructs row identities and anchor
relationships, verifies the training optimum and the
minimal calibration expansion, and checks every withheld
life against the computed endpoints.

These are retrospective transfers among programmes in the
same workbook. Independent-lot coverage and installed
component life remain empirical questions.
