# Cross-specimen transfer of delamination rates

AE-05 fits each specimen in turn and carries the nominal-load rate
vector into the other. It also computes the most favorable transfer
among all rate vectors attaining the same training optimum.

- [Model and proof](reference.md)
- [Protocol](protocol.json)
- [Study](results/study.json)
- [Independent audit](results/audit.json)
- [Findings](../../docs/results/2026/11-24/load-transfer-findings.md)

Pass the freeze digest in the
[owner verification](../../docs/results/2026/11-24/load-transfer-verification.json)
as `LOAD_TRANSFER_FREEZE_SHA256`.

```sh
python3 -B run.py replay --freeze-sha256 "$LOAD_TRANSFER_FREEZE_SHA256"
```
