# Rate-sharing report packaging

Version 1.0.1 completed the five margins in memory. Its first study
command then reached the 4 MiB limit of the shared JSON writer. No
report or independent audit was committed by that command. All accepted
and refused basis trials were written before the serialization failure.
[First 1.0.1 command receipt](../../docs/results/2026/11-24/rate-sharing-v101-first.json)

Version 1.0.2 replays those persisted selections through the frozen
1.0.1 study code. It stores the full canonical JSON as timestamp-free
gzip and records the size and SHA-256 of both representations. Every
reader bounds the compressed and expanded sizes, checks the two hashes
and confirms that the JSON round-trips byte for byte. The independent
audit reads this verified report and records the canonical payload hash
alongside the package manifest hash.

The five fixed margins, source data, model, certificate criteria,
reported cycle coordinates and scientific producer are identical to
those used by 1.0.1. This stage was defined after the earlier commands
and their basis selections were exposed.
[Scientific protocol and proof](../rate-sharing-v1.0.1/reference.md)
