# Crack-sequence mechanism benchmark

Read [inputs](inputs.json), [protocol](protocol.json), [derivation](reference.md),
[source review](source-review.json) and
[findings](../../docs/results/2026/11-19/crack-sequence-findings.md).
This is a dimensionless three-block permutation study, separate from the
native proxy predictors, published fatigue data and closed-cycle consumer.

From this directory, use the actual pins in the
[verification receipt](../../docs/results/2026/11-19/crack-sequence-verification.json):

```sh
python3.11 -B study.py capture --freeze-sha256 FREEZE
python3.11 -B audit.py capture --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.11 -B audit.py replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
python3.11 -B -m unittest discover -s tests
```

Untruncated growth after a model fracture is explicitly counterfactual. No
material coefficient, physical fatigue damage, dimensional life, qualified
curve, overload-retardation law or operating authority is supplied.
