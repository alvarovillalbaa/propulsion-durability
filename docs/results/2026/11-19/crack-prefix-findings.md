# AE05: remaining-time error can be hidden by total-cycle normalization

The fixed log-surface timing baseline is within the authored 10% remaining-time
diagnostic in 59 of 119 scorable source targets; the constant-surface-rate
baseline is within it in two. Each model has 49 cases that pass a total-cycle
10% diagnostic while failing the remaining-time version. Better descriptive
error for the logarithmic baseline still leaves 60 of 119 outside that
remaining-time diagnostic. No physical prognostic model is validated.

This is explicitly conditional on the [earlier source intake](../../../../successors/reported-crack-growth-v1/README.md).
Its one-assessor transcription, specimen mapping, metrology and physical
acquisition chronology remain unverified. The comparison does not satisfy or
waive those gates. All source rows were already exposed. The
[protocol](../../../../successors/crack-prefix-v1/protocol.json) and
[derivation](../../../../successors/crack-prefix-v1/reference.md) freeze two
mathematical baselines, the cutoff, targets and diagnostics before the first
complete comparison. This is descriptive reuse, without an untouched holdout.

## Known events only at the prediction boundary

Each anonymous predictor input contains only the reported surface-coordinate
events c=0.1 mm at N1 and c=0.2 mm at N2, with N2>N1, units and schema. The
cutoff is N2. No record identity, stress, R, mechanism, source B, linear extent,
penetration, final failure life or later reach enters either baseline.
The strict input contract rejects extra fields. See the
[feature table](crack-prefix-features.csv).

For a target c, constant surface rate gives
`Nhat=N2+(c-0.2)/0.1*(N2-N1)`. Constant log-surface rate gives
`Nhat=N2+ln(c/0.2)/ln(2)*(N2-N1)`. Targets are fixed at 0.5, 1 and 2.5 mm.
These are extrapolations of a reported surface coordinate, without crack-depth,
stress-intensity, material Paris coefficient, failure-time or installed-blade
interpretation. The source's posthoc mechanism labels never choose a model
or remove a case before prediction.

All 43 rows receive both models and all three targets: 258 scheduled slots.
The 42 available prefixes produce 252 numerical predictions. Six slots abstain
because the life-lower-bound row lacks both prefix events. Of the numerical
predictions, 238 have observed later reach times to score; eight correspond to
fracture before a target and six to lost measurements. Every slot remains in
the [prediction and score table](crack-prefix-cases.csv).

## The two error denominators answer different questions

For an observed target cycle Nobs, signed error is Nhat-Nobs. The remaining-time
relative absolute error divides its magnitude by Nobs-N2. The total-cycle
version divides by Nobs. Their ratio is Nobs/(Nobs-N2); a long interval before
the cutoff can therefore make total-cycle error small while propagation timing
is poor. Final failure life Nf enters neither denominator.

| Baseline | Scorable targets | Remaining-time error ≤10% | Total-cycle error ≤10% | Total pass, remaining fail | Mean remaining-time absolute error %, outward | Mean total-cycle absolute error %, outward |
|---|---|---|---|---|---|---|
| constant_log_surface_rate | 119 | 59 | 108 | 49 | [28.126281, 28.126282] | [3.971552, 3.971553] |
| constant_surface_rate | 119 | 2 | 51 | 49 | [292.642247, 292.642248] | [49.885712, 49.885713] |

The diagnostic is an authored arithmetic comparison, not a physical acceptance
tolerance, uncertainty interval or prediction-coverage guarantee. These means
weight the 119 observed target slots; repeated targets share source rows and
are not independent specimens. There is no IID population confidence interval
or confirmatory model-selection claim. The [metric table](crack-prefix-metrics.csv)
retains exact fractions and outward displays.

Forty-one source rows per model have at least one scorable future target.
For the logarithmic baseline, ten have all their scorable targets within 10%;
for the linear baseline, zero do. Restricting the descriptive count to the 38
rows with all three targets observed gives eight versus zero. Partial rows
are not promoted to three-target successes. All 86 model/row slots remain in
the [row summaries](crack-prefix-units.csv).

The [posthoc strata](crack-prefix-strata.csv) retain corner, interacting-corner,
surface-first and unknown categories after prediction. They describe this
reused table, without establishing a prospective mechanism filter, controlled
material effect or a deployable model choice.

## Fracture, loss and arithmetic evidence

For each model, four targets were not reached before reported fracture. No
point error or target time is imputed. All eight corresponding hypothetical
predictions lie after the reported failure cycle and remain unscored
counterfactual continuation; this does not establish correct prediction or
crack survival beyond fracture. Six equipment-loss slots retain predictions
but no observed target score. Missing-prefix abstentions remain separate.

The primary uses exact rational linear timing and outward logarithmic bounds
from a positive 48-term series, binary reduction and a certified tail. Stored
factor rounding is outward on a 96-bit grid; every prediction width is below
the frozen 1e-20-cycle arithmetic gate. A separate audit reconstructs anonymous
prefixes from the bound CSV and checks 126 linear predictions exactly and 126
logarithmic predictions with Decimal 120. It independently rebuilds all 238
observed scores, full counts and summaries without importing primary model or
study code. The written model remains shared; arithmetic verification does not
authenticate physical observations or replace source review.

Primary runtime controls change eight kinds of future/evaluation metadata in
each of 43 rows. All 344 mutations preserve the anonymous prefix and six output
slots: 2,016 numerical-prediction comparisons plus 48 abstention comparisons.
The audit checks this execution inventory; it does not independently execute
those primary mutations. These checks establish software input isolation,
without proving that the source events were available to a real online system.

Twenty exposed algebra, chronology and isolation controls pass per runtime;
study and audit replay byte-for-byte in Python 3.11 and 3.12, four phase replays.
Twelve complete-report corruptions are refused. Five FND artifacts and 15
structured tamper refusals bind this derived evidence to the earlier source
artifacts, without claiming a new dataset or independent source review.

All thirteen native checks pass, retaining 17 native unit tests per runtime,
pinned Python 3.12 pilot/main replay, 15 native FND envelopes and 100,467 Decimal
intervals. Historical strict native Python 3.11 replay failure and all earlier
predictor, coverage, coupon, crack-sequence and source-intake findings remain
unchanged. The [verification receipt](crack-prefix-verification.json) records
the exact tables and portfolio preservation.

Next evidence remains independent source/transcription review, matched physical
specimens, observable acquisition histories and metrology, followed by separated
prospective evaluation and uncertainty-aware model development. No native
predictor admission, material law, component life, inspection limit, hardware
or operating authority follows. Storage Guard still prevents source-tree copies
and fresh installation. No source refetch, publication or recovered-laptop merge
occurred. The full research goal remains active.
