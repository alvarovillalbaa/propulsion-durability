# NIST fatigue-source raw-body reconciliation

The [earlier tail study](../nist-fatigue-tail-v1/README.md) used a normalized
official web-table transcription after direct HTTP requests failed DNS. This
successor attempts two small official-source acquisitions and checks every
printed lifetime occurrence against the old table and frozen result. No model,
tail coordinate, confidence construction or physical-life conclusion is refitted.

Read [requests](requests.json), [protocol](protocol.json),
[source review](source-review.json), [method and limits](reference.md),
[source bindings](source-binding.json),
[findings](../../docs/results/2026/11-19/nist-raw-findings.md) and
[verification](../../docs/results/2026/11-19/nist-raw-verification.json).

All 101 values were already exposed. New raw-body identity is not a new sample,
physical specimen authentication, independent replication or source metrology.
Filename literals and tied-value locator ambiguity remain explicit. Earlier
source cards, HTTP failures, freezes and outcomes stay unchanged.

Use actual external pins from the receipt with existing Python 3.11/3.12:

```sh
python3.11 -B transfer.py prepare --freeze-sha256 FREEZE
# Execute each printed direct curl command once;retain its effective URL and terminal code.
python3.11 -B transfer.py record --freeze-sha256 FREEZE --id SOURCE --returncode CODE --effective-url URL
python3.11 -B transfer.py finish --freeze-sha256 FREEZE
python3.11 -B study.py capture --freeze-sha256 FREEZE --acquisition-sha256 ACQUISITION
python3.11 -B audit.py capture --freeze-sha256 FREEZE --acquisition-sha256 ACQUISITION --study-sha256 STUDY
python3.11 -B study.py replay --freeze-sha256 FREEZE --acquisition-sha256 ACQUISITION --study-sha256 STUDY
python3.11 -B audit.py replay --freeze-sha256 FREEZE --acquisition-sha256 ACQUISITION --study-sha256 STUDY --audit-sha256 AUDIT
```

Normal bounded HTTPS redirects to listed official aliases are recorded, not
silently counted as zero extra requests. No retry, replacement data, article,
environment, archive or source export is acquired. A source/count mismatch is
a retained refusal, not a reason to trim data. Storage-gated larger work stays
pending. No hardware, maintenance decision or operating authority is granted.
