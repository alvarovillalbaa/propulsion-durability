# Complete bounded-growth consistency frontiers

Last updated: 2026-11-20

This additive successor asks how the minimum uniform adjustment of a signed
coordinate changes when its nondecreasing latent path also has a growth-rate
cap. Both complete records and all46reported blocks remain. Exact critical
pair supports and convexity certify whole cap intervals;the constant high-cap
tail covers every remaining rate. Any query-cap gaps stay explicit.

Read [protocol](protocol.json),[derivation](reference.md),[source review](source-review.json),
[source binding](source-binding.json) and [freeze](freeze.json). The
[complete report](results/study.json),[carried paths](results/witnesses.json.gz)
and [audit](results/audit.json) retain all48scopes/240inverse-budget roles.
See [findings](../../docs/results/2026/11-20/rate-frontier-findings.md).

```sh
python3 -B -m unittest discover -s successors/rate-frontier-v1/tests/unit
python3 -B successors/rate-frontier-v1/study.py replay --freeze-sha256 HASH --study-sha256 HASH
python3 -B successors/rate-frontier-v1/audit.py replay --freeze-sha256 HASH --study-sha256 HASH --audit-sha256 HASH
```

The rate cap and error allowances are mathematical assumptions,not physical
growth rates,calibrated uncertainty or material laws. Paths use complete
future-containing scopes. No source coordinate,forecast,native predictor,
RUL,physical life,hardware or inspection authority is changed or admitted.
