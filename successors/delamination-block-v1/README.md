# AE-05 delamination block-rate successor

This additive source-specific benchmark separates online past-only rates from
retrospective centred derivatives on two published glass/epoxy delamination
repetitions. It keeps all16777reported rows,46blocks,signed coordinates/rates,
and missing future targets. No native predictor or material life law is admitted.

Read the [protocol](protocol.json),[equations](reference.md),
[source review](source-review.json) and [acquisition receipt](source/acquisition.json).
All numerical source rows are exposed before the scientific freeze. Online
persistence/OLS and retrospective diagnostics have explicit different information
boundaries;the latter cannot claim an online forecast advantage.

The public source is Jensen,Carreras,Bak,Lindgaard(2023),Mendeley Data v1,
DOI10.17632/gj69dy4pcp.1,under CC BY4.0. Raw bytes remain unchanged. Derived
operators/scores are new modifications,without author endorsement.

After capture,use externally pinned hashes from the owner verification receipt:

```sh
python3.12 -B study.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B audit.py replay --freeze-sha256 FREEZE --study-sha256 STUDY --audit-sha256 AUDIT
python3.12 -B -m unittest discover -s tests/unit
```

Scientific execution is offline and stdlib only. Source transport failures remain
beside successful exact bodies. Source export/fresh installation remain storage-
gated;no hardware,operating authority,publication or recovered-data merge.
