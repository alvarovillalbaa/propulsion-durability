# Published-coordinate criterion audit, version 1

Question: is the reported-coordinate crossing of 34 ksi at 240,000 cycles stable
to regression formulation, orientation and removal of one published row?

This exploratory successor reuses all eighteen rounded coordinates from
[reported-coupon-fatigue-v1](../reported-coupon-fatigue-v1/README.md). It adds no
measurements, material replication, fracture labels or missing coupons. The
[source reconciliation](source-audit.md) and retained canonical PDF distinguish
the report's declared mean-stress context from independently verified machine
loads. The target comes from the report's cryotank comparison; it is not a blade
allowable or a newly approved requirement.

Read [protocol.json](protocol.json) before running. Six descriptive curve
evaluations are made for the full table and each of eighteen leave-one-row-out
tables: pooled log-stress response, shared slope with two orientation offsets,
separate orientation slopes, and pooled log-cycles response inverted for stress.
Leave-one-out variation is influence analysis, not independent validation,
cross-validated prediction error, a confidence interval or a missing-data bound.
Back-transformed fitted logarithms are central coordinates, not expected life.

Freeze source, protocol, implementation, authored controls and independent
checker before the first capture. All prior source knowledge is disclosed;
this is not a prospective physical confirmation. Decimal60 centered sums are
checked by Decimal80 raw normal equations without importing the analysis.

```sh
PYTHONDONTWRITEBYTECODE=1 python3.12 -B -m unittest discover -s tests
python3.12 -B audit.py --capture --freeze-sha256 SHA256
python3.12 -B audit.py --check --freeze-sha256 SHA256
python3.12 -B independent_check.py --check
```

Run from this directory using an existing interpreter. Capture is exclusive;
replay compares exact bytes. No package installation or portfolio package
import is needed. Mechanical stress basis, complete campaign outcomes,
population uncertainty, qualified fatigue curve, Miner damage, component life
and physical transfer remain open. The original synthetic studies and earlier
coupon analysis remain frozen.
