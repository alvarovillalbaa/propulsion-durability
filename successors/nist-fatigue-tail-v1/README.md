# AE-05 NIST fixed-stress fatigue-tail study v1

101 printed published life entries at one maximum stress,with explicit missing
unit/load/rounding metadata. This is a descriptive marginal benchmark and an
exact hypothetical sample-support calculation. It is not a causal dataset,
qualified S-N curve,validated physical tail or component life estimate.

Read [source metadata](source-card.json),[acquisition failures](acquisition.json),
[registration](protocol.json) and [method](reference.md). The local data is a
normalized factual web-table transcription,not an authenticated raw download.
All values were exposed before registration;no untouched holdout exists.

Use existing Python3.11/3.12 with bytecode disabled:

```sh
python -B -m unittest discover -s successors/nist-fatigue-tail-v1/tests/unit
python -B successors/nist-fatigue-tail-v1/study.py seal
python -B successors/nist-fatigue-tail-v1/study.py capture --freeze-sha256 HASH
python -B successors/nist-fatigue-tail-v1/study.py audit --freeze-sha256 HASH --study-sha256 HASH
python -B successors/nist-fatigue-tail-v1/study.py replay --freeze-sha256 HASH --study-sha256 HASH
python -B successors/nist-fatigue-tail-v1/study.py audit-replay --freeze-sha256 HASH --study-sha256 HASH --audit-sha256 HASH
```

Frozen/first writes are exclusive. Keep failed fits and unsupported rank cases.
Changes after freezing require a successor. No original corpus or native
predictor is changed;no installation,source export,publication or authority.
