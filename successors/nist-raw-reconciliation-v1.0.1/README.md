# Explicit missing-MIME view of the retained NIST source

The [first reconciliation intake](../nist-raw-reconciliation-v1/README.md)
retains both exact official HTTP200 bodies. Its data response has no declared
Content-Type, so the frozen MIME gate refuses that row and the original
scientific source gate remains incomplete. The first receipts and bytes stay
unchanged; no new request, source substitution or body copy is performed.

This successor requires the retained data's exact HTTP/URL/hash/byte conditions
and the original ASCII NIST data grammar. It records an explicit typed view
with `source_MIME_declared=false`; it does not invent a publisher header. A
conflicting declared type is still refused. The source filename discrepancy,
all 101 values, duplicate occurrences, parser/count gates and physical evidence
limits are unchanged. Both reconciliation kernels remain the frozen originals.

Read the [deviation and scope](protocol.json), [new source binding](source-binding.json),
[findings](../../docs/results/2026/11-19/nist-raw-findings.md) and
[verification](../../docs/results/2026/11-19/nist-raw-verification.json).
The shared driver performs metadata/receipt handling; only capture imports the
primary parser, while audit imports the independently written parser/join.

```sh
python3.11 -B run.py admit --freeze-sha256 CORRECTED
python3.11 -B run.py capture --freeze-sha256 CORRECTED --acquisition-sha256 VIEW
python3.11 -B run.py audit --freeze-sha256 CORRECTED --acquisition-sha256 VIEW --study-sha256 STUDY
python3.11 -B run.py replay --freeze-sha256 CORRECTED --acquisition-sha256 VIEW --study-sha256 STUDY
python3.11 -B run.py audit-replay --freeze-sha256 CORRECTED --acquisition-sha256 VIEW --study-sha256 STUDY --audit-sha256 AUDIT
```

First corrected writes are exclusive. Old tail fits/quantiles and source-card
flags are historical and remain immutable. No new sample, specimen identity,
physical confidence, IID evidence, load history, component life or operating
authority follows from matching the published representations.
