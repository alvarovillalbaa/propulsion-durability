# AE-05: published fixed-stress lifetime tails and evidence support

Date:2026-11-18. The [NIST curated list](https://itl.nist.gov/div898/handbook/eda/section4/eda4291.htm)
contains101 reported rupture lifetimes for rectangular6061-T6 aluminum strips
under periodic loading with21000psi maximum stress. This
[separate successor](../../../../successors/nist-fatigue-tail-v1/README.md)
adds those reported values to the research workspace for descriptive marginal
analysis. It does not add physical tests,causal histories or an untouched holdout.
No stress-life curve or qualified component life is established.

## Source and admission

Local HTTP requests for the small text file and background page failedDNS.
The official web tool returned the background numeric table,retained as a
normalized factual transcription. Its local hash does not authenticate raw
remote bytes or ETag. The linked text was initially readable as normalized
text but a later direct open failed;the original1958 article was not acquired.
The separate14.3MB NASA candidate was rejected by the web tool's size limit
and is not treated as read or analyzed.

The17-row table contains101 entries,95 distinct printed values and six tied
values occurring twice. All ties remain as separate source entries,not
deduplicated specimens. Values run from370000 to2440000 printed cycles after
the exact×1000 unit conversion. Row/column locators are not physical unit IDs
or chronological observation times. Printed rounding,sampling,censoring/omission,
lot,geometry,temperature,frequency,minimum stress and R remain unverified.
The reported maximum converts conventionally to about144.790MPa;mean and
amplitude cannot be inferred. Publication difference from the earlier NASA
coupon source does not establish campaign independence.

Missing identity/history metadata explicitly blocks causal RUL training or
evaluation,qualified fatigue-curve use and blade-life use. Only descriptive
marginal reanalysis is admitted. Original native predictor,coverage,policy,
source-stress and cross-interpreter failures remain unchanged.

## Fixed-family descriptive result

All101 values were exposed before registration. Two fixed2-parameter families
fit the complete printed list as uncensored point inputs,without claiming that
this reconstructs its unknown rounding/censoring process. There is no causal
split,held-out score or empirically validated model selection.

| Failure probability | Lognormal coordinate(cycles) | Weibull coordinate(cycles) |
|---|---:|---:|
| 0.1% | 523887 | 268566 |
| 1% | 661059 | 481892 |
| 5% | 813485 | 728327 |
| 10% | 908628 | 874065 |

Coordinates are rounded displays of conditional fitted quantiles,not life
limits or confidence bounds. At0.1% the families differ by about1.95068×.
Weibull AIC is about9.0732 below lognormal AIC on this point-input list;that
descriptive likelihood preference does not validate the extrapolated tail or
select material physics. Only these two families are compared.

## Exact hypothetical sampling result

For hypothetical IID exact continuous observations,
`P[X_(k)<=q_p]=P[Binomial(n,p)>=k]`. At p=0.001 and n=101,even the sample
minimum provides only0.0961126450 coverage,about9.61%. No positive observed
order-statistic coordinate reaches90%,95% or99% in this idealized model.
At95%,the exact minimum design count is2995;2994 fails the defining inequality.
These are mathematical sampling-support results,not an approved experiment plan.

Across four probabilities and three confidence targets,six cases have no
positive-rank support and six have a hypothetical supported rank. **All12
empirical confidence claims remain inadmissible**,because IID physical units,
exact continuous observations and the sampling/rounding mechanism are not
established for this curated list. Supported printed coordinates are nominal
coordinates only. There is no recommended inspection or replacement interval.

## Verification and retained limits

The primary Decimal60 fits use closed-form lognormal estimates and a uniquely
bracketed Weibull profile-score root. The independently written binary64
Weibull solver uses safeguarded Newton steps. A separate exact-Fraction
binomial dynamic program checks the order-statistic calculations and exact
sample-size minimality. Standard-library normal inverse-CDF code is shared
and is checked against its erf CDF;no independent high-precision normal inverse
or formal interval certificate is asserted.

Eighteen T2 controls per Python3.11/3.12 runtime and four exact network-denied
phase replays pass. The independent audit checks18 fit/quantile values,
66 rational rank/support conditions and408 binomial probability masses;
101 records and the full primary result are read back. Exact analysis checks
385 grouped predicates and746 CSV fields. Ten source/use-claim forgeries and
three FND-01 envelope forgeries are refused; six new derived artifacts validate.

Native3.12 verification passes17 tests,pilot/main replay,policy-v2 check,
pilot/main and policy analysis,export checks,and15 FND-01 envelopes with the
linked bundle. Its independent Decimal accounting retains100467 intervals.
These checks preserve native evidence,including its negative predictor/coverage
results;new3.11 portability applies only to this successor,not the original
failed native cross-interpreter gate.

See the [analysis](nist-fatigue-tail-analysis.json),
[source records](nist-fatigue-source-records.csv),[model tails](nist-fatigue-model-tails.csv),
[hypothetical support](nist-fatigue-order-support.csv) and
[canonical verification](nist-fatigue-tail-verification.json).
Raw-source authentication,original specimen metadata and traceable independent
campaigns remain open. No physical calibration,material allowable,stress-life
transfer,blade damage or component-life authority follows. Storage Guard found
16.8GiB free versus34.0GiB required;no dependency installation,large download,
copied source export or fresh-install proof was attempted.
