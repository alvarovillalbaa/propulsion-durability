# AE-05 acceptance and evidence map

Last updated: 2026-11-05

This completes the declared synthetic computational release, G0–G5 with human
scientific review explicitly deferred by the user. G6 and physical validation
are separate. A failed scientific hypothesis is retained as a completed finding.

| Requirement | Implementation | Authoritative evidence |
|---|---|---|
| R1 unit/cutoff/event/censoring/provenance | data.py validates histories; observe removes future and event labels | data/*/histories.json.gz; splits/*.json; data card; tests for censored stops, clocks, unknown labels and leakage |
| R2 three simple baselines plus advanced, matched splits | threshold, trend, state_space, sequence and hybrid receive identical causal views; fitting/calibration checks whole-unit isolation | study model train/cal IDs; complete forecast keys; unit tests; verify.py |
| R3 all estimates by horizon/regime; failures/missingness | 600/1800/3600 s cutoffs, seven faults, explicit withheld reasons, known/censored/unknown eligibility | 5040 main forecast slots, 1440 predicted and 3600 abstained; full per-unit and grouped analysis-v2.json and metrics.csv; zero failed fits |
| R4 valid/invalid/indeterminate envelope regions | policy.envelope identifies domain, duration, proxy state, assumptions, units and model version | examples/envelopes.json; FND-01 envelope payload/hash; region and unsupported-duration tests |
| R5 90% coverage with uncertainty | one max residual per eligible calibration unit; unit Wilson bounds and widths per regime/horizon | analysis-v2.json: early nominal hybrid coverage 5/9, Wilson95 [0.267,0.811]; target failed; no calibrated-interval claim |
| R6 frozen reproducible conclusions and trade-offs | content-bound pilot/main and policy-v2 protocols; recomputation and independent Decimal audit | freeze manifests; exact 3.12 replays; source-export receipt; retained failed cross-interpreter receipt; thesis |
| T1 subsystem/data audit | toy motor/inverter/bearing/cooling, synthetic proxy-wear taxonomy | data_cards/toy-v1.json; source registry and model reference |
| T2 baseline reproduction/horizons | classical models and sequence baseline run before main | pilot ledgers and analysis; first implementation commit; protocol history |
| T3 advanced model/held-out calibration | stress-informed hybrid and split-unit residual intervals | model library/calibration IDs; main unit disjointness checks; forecast metrics |
| T4 transfer/missing-data/derating experiments | transfer held out from train/calibration; six fault stresses; three policies and nine future-law/scale cases | main forecasts; corrected 1296-policy ledger with 77760 intervals; state-continuity regression |
| T5 conditional envelopes/counterexamples/thesis/measurement plan | offline CLI, health/envelope/model artifacts, negative findings | examples/; reports/thesis.md; measurement-plan.md; contracts and publication receipts |

Protocol deviations are explicit: original policy v1 is superseded by frozen
policy-v2 continuity correction; the correction is descriptive after forecast
analysis. Numerical-audit normalization and strict Python 3.11 replay failure
are retained. No main-driven fitting or outcome tuning occurred. Pilot and
main unit IDs are disjoint; replay is not a new independent sample.

Missing boundaries: real component histories and rights audit, independently
calibrated physical simulator, bench/flight validation, physical-life claims,
certified envelopes, hosted CI, fresh dependency installation and independent
human research review. They are not claimed by this release.
