# Cross-record rate sharing

The rate-gap cap bounds the difference between the two fitted rates at
the same nominal load. The coordinate allowance is the smallest uniform
error in the continuous trajectory on the unchanged source rows.
Each frontier fixes the switch margin and covers every nonnegative
rate-gap cap, including the constant tail.

- [Protocol](protocol.json), [proof](reference.md) and [deviation](deviation.md)
- [First command](../../docs/results/2026/11/24/rate-sharing-v101-first.json)
  reached the 4 MiB serialization limit after computing all five margins.
  [Version 1.0.2](../rate-sharing-v1.0.2/README.md) reconstructs and packages
  the persisted bases for independent audit.
- [Findings](../../docs/results/2026/11-24/rate-sharing-findings.md) and
  [verification](../../docs/results/2026/11-24/rate-sharing-verification.json)

These are retrospective fits at nominal loads and reported cycle
coordinates. Sensor error, actual switch times, physical fatigue laws
and lifetime qualification require separate evidence.
