# Forecasting reported coordinates across loading transitions

Version `ae05/delamination-chronology/1.0.0`, 2026-11-20.

This successor keeps every exposed row from the two published repetitions and
changes the future-target policy: the first observation at least 2,000 cycles
later may cross reported block transitions. It compares persistence with the
same past-only slope either resetting or carrying its recent window through
those transitions. No future block persistence is supplied to the predictors.

The [protocol](protocol.json), [derivation](reference.md),
[deviation](deviation.md), [study](results/study.json), [audit](results/audit.json),
[findings](../../docs/results/2026/11-20/delamination-chronology-findings.md) and
[verification](../../docs/results/2026/11-20/delamination-chronology-verification.json)
record the new estimand and exact old-subset parities. Source bytes remain at
their [original owner](../delamination-block-v1/README.md), attributed to
Jensen, Carreras, Bak and Lindgaard (2023), dataset DOI 10.17632/gj69dy4pcp.1,
under CC BY 4.0. New windows,targets and scores are derived changes,without endorsement.

```sh
python3 -B -m unittest discover -s successors/delamination-chronology-v1/tests/unit
python3 -B successors/delamination-chronology-v1/study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3 -B successors/delamination-chronology-v1/audit.py replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
```

Use exact pins from verification. Existing stdlib runtimes suffice. Numerical
checks concern reported-coordinate diagnostics,without material laws,life,
physical validation or native predictor admission. Full article/raw-image,
metrology and prospective gates remain;source export/fresh install stay storage-gated.
