# AE-05 — Propulsion durability and evidence-bounded operating envelopes

**Proposed repository:** `propulsion-durability`  
**Status:** Proposed research specification, 2026-10-28; no validated life model or operational limit is supplied.  
**Intent source:** [eng-research, Aerospace table → Engine durability and reliable operating envelope](https://app.notion.com/p/402a1ee8bd068049accae3dcf68095ae). The source does not identify an engine family, failure mechanism, or platform. Its unlabeled numeric scores are not used as priority evidence.

## 1. Research boundary and independent value

Study how load history, thermal conditions, and degradation indicators affect the reliability of a selected electric aircraft propulsion subsystem. The proposed first boundary is motor–inverter–bearing–cooling behavior, with batteries represented through an external envelope. A separate combustion-engine dataset can benchmark prognostics methods, but cannot validate an electric propulsion unit. A reusable-launch-engine interpretation remains an unresolved source alternative and is outside the first aircraft-focused study.

The independent deliverable is a condition-monitoring and prognostics workbench that accepts labeled or censored component histories, produces uncertainty-aware health estimates, and evaluates whether a proposed derating policy improves modeled task completion and degradation trade-offs. It is suitable for laboratory research and maintenance analytics; it does not set an aircraft's certified operating limits or authorize maintenance release.

The thesis asks whether physics-informed degradation models and calibrated uncertainty improve decision usefulness compared with fixed thresholds and purely statistical predictors, especially under changed duty cycles. The useful result may be a quantified limit: the available data cannot support a remaining-life claim beyond a particular environment or load range.

## 2. Questions and hypotheses

RQ1: which observed variables distinguish temporary thermal stress from cumulative degradation? RQ2: how much does a health estimator degrade when transferred to a new operating regime or component unit? RQ3: do uncertainty-aware derating rules reduce severe limit exceedances without excessive loss of mission capability?

H1: a physics-informed or hybrid model reduces out-of-regime remaining-life error relative to a tuned data-only baseline at the same information cutoff. H2: calibrated prediction intervals yield more useful maintenance/derating decisions than point estimates. H3: a static envelope either overrestricts healthy units or underrepresents degraded-unit risk compared with a state-dependent envelope. All hypotheses must be tested against plausible contrary results.

Do not equate model confidence with physical margin. Separate aleatoric variation, sensor uncertainty, parameter uncertainty, and uncertainty from unobserved failure modes. An unobserved catastrophic failure mode cannot become “low risk” because a model did not predict it.

## 3. Data and model specification

Start with a measurement and failure taxonomy. Each record needs a stable unit identifier, component configuration, load regime, sensor calibration/version, maintenance events, and a defined end condition. “End of life” may mean a measured performance threshold, a physical failure, or a test stop; those are distinct labels. Record right-censoring and reasons for removal. A sequence stopped for convenience must not be labeled as a failure at its last sample.

| Contract | Required fields |
|---|---|
| Operating history | Time in s, speed in rad/s, torque in N·m, electrical power in W, component/ambient temperature in K, vibration units and bandwidth, sampling/synchronization metadata |
| Event record | Unit ID, event type, label provenance, event time or interval, censoring type, intervention, assessor confidence |
| Health output | Health-state definition, estimated remaining time/cycles with units, probability/interval semantics, observation cutoff, model validity domain |
| Envelope output | Conditional limits with units, applicable duration, degradation state, margin assumptions, indeterminate regions, source/model version |
| Decision trace | Proposed derating/inspection action, constraint checks, forecast uncertainty, actual observed or simulated outcome |

Use low-order thermal/electrical models first and treat empirical damage laws as conditional on their calibration evidence. Avoid inventing fatigue coefficients or accelerated-aging equivalence. A higher temperature may accelerate a mechanism only within a validated model; changing the mechanism can invalidate extrapolation.

[NASA's PCoE repository](https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/) lists bearing, battery, and simulated turbofan degradation datasets [AER-S09]. Select a dataset only after inspecting its documentation, license, variables, unit identities, and ground-truth construction. C-MAPSS is a simulated turbofan benchmark; success there is algorithmic evidence for that benchmark, not electric-motor service-life validation.

## 4. Baselines and experiment design

Implement fixed sensor thresholds, a simple trend/extrapolation model, a statistical survival or state-space baseline, and a data-driven sequence model. Add the physics-informed candidate only after baseline reproduction. If a survival model is used, state its assumptions and how censored observations enter training and scoring.

Split by complete component unit, not random time windows. Keep later operating regimes or a distinct test campaign held out. All preprocessing, feature selection, normalization, thresholds, and calibration must be fit on training/validation data only. At each prediction point, restrict input to the available past; do not use an eventual failure time in a feature or normalization constant.

Evaluate remaining-life error by prediction horizon, interval coverage and width, early-warning lead time, false-alarm burden, and missed deterioration events. Define which metrics apply to censored units. Report per-unit and per-regime results alongside aggregates. Late predictions close to failure can be easy; they must not overwhelm performance at the early decision horizons the system is intended to support.

Run matched duty-cycle experiments in a calibrated simulator to compare static versus state-dependent derating. Keep total demanded work and initial health distributions matched. Report unmet power, completed mission fraction, heat-limit exceedances, degradation-proxy change, and interventions. Synthetic degradation outcomes remain model-conditional, with a separate sensitivity study over damage laws and parameter ranges.

Failure cases include sensor drift, missing vibration channels, unknown maintenance, a replaced component under a reused asset ID, load distributions absent from training, and a degradation mechanism outside the label taxonomy. The correct response may be abstention and a request for additional measurement. Track that abstention cost.

## 5. Evidence and statistical plan

Preregister the decision horizon, primary endpoint, minimum effect considered meaningful, and evaluation sample size after a pilot. Use independent units as the resampling cluster. Quantify uncertainty from limited unit counts; thousands of sensor samples do not create thousands of independent failures. Report calibration curves by regime and assess interval reliability under distribution shift.

For any real test campaign, the next proposal must define instrumentation, duty-cycle coverage, end conditions, calibration, and the number of independently manufactured units. Bench work is a future evidence source and is not assumed funded or executed. Data from one bearing type or accelerated condition may support mechanism exploration but not universal engine reliability.

The [EASA endurance and durability publication page](https://www.easa.europa.eu/en/document-library/product-certification-consultations/endurance-and-durability-demonstration) provides a current official reference for a future electric/hybrid applicability map [AER-S10]. The research shall preserve the difference between a model-generated conditional envelope and an approved operating envelope.

## 6. Acceptance gates

- **AE-05-R1:** Every training/evaluation trajectory has a unit identity, observation cutoff, event/censoring semantics, and provenance. Unknown labels remain explicit.
- **AE-05-R2:** At least three simple baselines and the proposed advanced model use identical unit-level splits and information cutoffs.
- **AE-05-R3:** Every point or interval estimate is scored by decision horizon and operating regime; missing data, abstentions, and failed fits are counted.
- **AE-05-R4:** The operating-envelope artifact identifies valid, invalid, and indeterminate regions. No unsupported region is silently filled by extrapolation.
- **AE-05-R5:** A proposed research calibration target is 90% interval coverage, assessed with an uncertainty interval rather than a hard point-estimate claim. Failure to attain it is a reportable result and prevents describing those intervals as calibrated.
- **AE-05-R6:** Hypothesis conclusions and policy trade-offs are reproducible from frozen unit-level artifacts. A finding that simple thresholds are preferable, or that evidence is insufficient for prognostics, completes the research successfully.

## 7. Dependencies and delivery plan

Require FND-01 `research-contracts`. Consume optional AE-03 `propulsion-architectures` load/thermal maps and EN-02 `storage-density` battery constraints. Publish conditional health/envelope artifacts to AE-06 `coupled-flight-validation` and AE-07 `reflight-inspection`; AE-01 and AE-02 may consume them only within the documented applicability domain. AI-03 `data-feedback` can curate labels, AI-02 `factuality-uncertainty` can assess report claims, and AI-01 `evaluation-lab` can run prognostics comparisons. No live service dependency is necessary.

Proposed structure: `data_cards/`, `src/health/`, `src/survival/`, `src/thermal/`, `src/envelopes/`, `baselines/`, `splits/`, `experiments/`, `validation/`, and `thesis/`.

1. **AE-05-T1:** Select one subsystem and mechanism; audit data and label/censoring semantics.
2. **AE-05-T2:** Reproduce unit-level classical baselines and define the decision horizon.
3. **AE-05-T3:** Implement the advanced model and held-out uncertainty calibration.
4. **AE-05-T4:** Run regime-transfer, missing-data, and derating-policy experiments.
5. **AE-05-T5:** Publish the conditional envelope, counterexamples, thesis, and measurement plan for closing identified evidence gaps.

The release is an analysis and evidence package. Aircraft installation, changed operating limits, and maintenance decisions require a separately governed engineering process with actual component and operator context.
