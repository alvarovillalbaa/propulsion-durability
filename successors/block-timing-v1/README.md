# Conditional block timing and nominal load occupancy

Last updated: 2026-11-20

This successor keeps every source observation and bounds the integer switches
between adjacent recorded load blocks. It asks how far fully enclosed block
durations must depart from the printed plan for compatibility, then bounds
recorded-window occupancy and a cycle-weighted nominal loading functional.
Unknown first/last physical boundaries and absent future blocks remain unknown.

Read [protocol](protocol.json), [derivation and source limits](reference.md),
[source binding](source-binding.json) and [freeze](freeze.json). The
[complete report](results/study.json) carries boundary/occupancy witnesses and
finite optimization tables; the [audit](results/audit.json) checks all pairs,
source cells, graph states and reverse optima. See
[findings](../../docs/results/2026/11-20/block-timing-findings.md).

```sh
python3 -B -m unittest discover -s successors/block-timing-v1/tests/unit
python3 -B successors/block-timing-v1/study.py replay --freeze-sha256 HASH --study-sha256 HASH
python3 -B successors/block-timing-v1/audit.py replay --freeze-sha256 HASH --study-sha256 HASH --audit-sha256 HASH
```

The integer counter convention, duration-budget family and piecewise constant
rounded gamma targets are conditional assumptions. These paths identify no
physical controller delay, clock error, actual transient load, fatigue damage,
material law, specimen failure or life. Complete source histories are exposed;
no causal/native predictor, physical validation or operating authority follows.
