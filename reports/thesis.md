# AE-05: limits of a synthetic propulsion prognostics workbench

Last updated: 2026-11-05

## Abstract and intended use

Five causal predictors were compared on frozen synthetic component histories.
On 15 eligible held-out transfer units at the early cutoff, the stress-informed
hybrid increased remaining-proxy-life absolute error by **474.82 s** relative
to the sequence baseline (unit-bootstrap 95% interval **113.89 to 851.51 s**).
The preregistered improvement criterion was an upper bound below -300 s;
H1 failed. Early nominal hybrid coverage was only **5/9**, with Wilson95
**0.267–0.811**, below the proposed 90% target. The reusable result is software
and an evidence limit: neither physical service life nor calibrated operational
intervals can be inferred from this workbench.

## Sources and methods

The ZIP supplied AE-05 intent and acceptance criteria. NASA's official PCoE
[dataset index](https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/)
was read for candidate discovery; bearing experiments and simulated turbofan
entries do not establish applicability to the selected electric subsystem.
No package license/variables/ground-truth audit was performed and no external
dataset was imported. The EASA [endurance/durability index](https://www.easa.europa.eu/en/document-library/product-certification-consultations/endurance-and-durability-demonstration)
is a future document map; individual PDFs and compliance were not assessed.

The authored low-order thermal model and dimensionless proxy are documented
in [model.md](../docs/references/model.md). Parameters have no empirical
fatigue or aging interpretation. A training-only synthetic cooling fit recovers
the authored coefficient. Fixed threshold, local trend, pooled-drift state
estimator, k=5 prefix-neighbor sequence model and stress-informed hybrid share
cutoffs and complete-unit splits. Censored units inform observed drift/stress,
but never receive fabricated failure targets. This can bias uncensored
training/calibration toward shorter lifetimes. A recent-duty persistence
assumption causes error under changed future duty.

Residual intervals use one maximum error across three cutoffs per uncensored
calibration unit. They are a nominal 90% procedure under restrictive exchangeability,
not a physical margin or catastrophic-risk probability. Calibration, test
regime shift, sensor drift, missingness and uncertain labels are separate.

## Protocol and complete evidence

The 36-unit exploratory pilot produced 840 forecasts and 216 policy simulations
in 0.883 s. Its two eligible primary pairs were too few for a stable power
estimate. The main protocol froze 24 training, 24 calibration and 48 evaluation
units, all disjoint from the pilot, before the main outcomes. Transfer regime
appeared only in evaluation. The study is a bounded synthetic sensitivity
exercise, not a powered hardware study. One primary contrast was preregistered;
all policy/robustness contrasts are descriptive.

Main execution produced **5,040** scheduled/attempted forecasts: **1,440** estimates
and **3,600** explicit abstentions, with zero failed fits. Seven fault conditions
include unflagged sensor drift; five unsupported-observation conditions cause
abstention. Known, right-censored and unknown labels remain in scheduled
denominators; point-error/coverage eligibility is explicit. Full per-unit and
arm/regime/horizon/fault metrics include widths, warning lead times, false
alarms, missed events and censor compatibility. The source is
[analysis-v2.json](main/analysis-v2.json), with [CSV](main/metrics.csv) and
[early-error figure](main/error.svg), all labeled to their producing study.
No provider calls or purchased spend occurred. Main run elapsed time was
4.591 s; host energy and human-review time were not measured.

## Results and counterexamples

H1 was not supported; the sequence comparator was better on the primary
endpoint. At the early cutoff, hybrid MAE was 9,046.95 s nominal, 2,013.03 s hot,
and 1,126.82 s transfer. The nominal subset's limited uncensored sample and
selection bias matter. Hot and transfer point coverage were 100%, but their
lower Wilson bounds were only 0.806 and 0.796; neither supports a calibrated
90% coverage claim. Mean early interval widths were approximately 13,700–14,300 s,
exposing poor decision resolution rather than hiding it behind high coverage.

The initial policy study reset health independently of the forecast history
and used a pooled latent rate. It is preserved in study.json.gz and original
analysis.json but superseded for policy inference. A versioned protocol was
frozen before corrected execution. Policy v2 continues the exact observation
cutoff state, with latent unit rate available only to the simulator. It produced
**1,296** matched policy/law/rate runs, **77,760** control intervals.

Under the baseline future proxy law, the interval policy delivered **38.35
percentage points less work** than the point policy (unit-bootstrap 95%
**32.94–43.38 points less**) while decreasing proxy accumulation by **0.1964**
(95% difference **-0.2253 to -0.1658**). Neither policy exceeded the toy heat
threshold in that contrast. H2 therefore does not demonstrate a useful thermal
improvement; lower proxy wear is accompanied by substantial unmet work.
Versus the static envelope, interval policy lost **37.71 points** of work and
reduced proxy accumulation by **0.1822**. H3 reveals a trade-off, not a universal
winner. Complete regime/law/scale tables remain in analysis-v2.json, including
contrary and zero-effect cells. No threshold retuning followed these outcomes.

## Reproducibility, deviations and reusable artifacts

Input/source hashes, split manifests, exact Python 3.12 replay, independent
Decimal checks, CLI examples and FND-01 handoffs support this computational
scope. Decimal verification covers 22,707 history intervals and 77,760 corrected
policy intervals. The initial net-energy normalization failure is recorded;
gross-flow normalization and an additional 1e-8 J absolute gate avoid interpreting
floating cancellation at equilibrium as model discrepancy. It is a post-run
audit clarification, not physical validation.

An exploratory Python 3.11 strict replay failed the 2e-12 all-field gate on
a stored-energy ledger value (normalized difference 8.14e-12). That failure is
retained and cross-interpreter reproducibility is not claimed. Reference exact
replay and gitless/network-denied source verification pin Python 3.12.14.
Replay does not increase the independent sample. Fresh installation and hosted
CI were not run; the existing optional FND-01 validator was reused read-only.
Independent human scientific review was deferred by the user.

The standalone file CLI emits health and conditional valid/invalid/indeterminate
envelopes with model, source, units, duration and domain. FND-01 payload hashes
permit optional AE-06/07 consumers without a live service or cyclic package
dependency. No neighboring spec was implemented. The [acceptance map](../docs/references/acceptance.md)
ties R1–R6 and T1–T5 to artifacts and checks.

## Conclusions and next evidence

This synthetic study gives no reason to promote the more complex predictor
or interval derating policy. Unit-level censoring, forecast resolution and
regime shift constrain usefulness. Unobserved mechanisms have no bounded
catastrophic-risk estimate. Actual motor–inverter–bearing behavior needs
independent component histories and a physically calibrated simulator before
service-life or operational envelope claims. The [measurement proposal](../docs/references/measurement-plan.md)
specifies configuration, instrumentation, independent units, campaigns and
end conditions to address those gaps; no hardware work is authorized here.
