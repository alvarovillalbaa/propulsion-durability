# GFRP moment-clock forecasts with bounded profile lookup cost

The [original protocol](../crack-front-moment-clock-v1/protocol.json) remains
the scientific design. The [deviation record](deviation.json) accounts for
terminating the original capture and keeping its first-attempt bytes.
The successor resolves each full curve key once per weighted profile
combination. The weights, sum order, support rules and exact area audit
are inherited unchanged.

Run `python3 -B run.py replay --freeze-sha256 SHA256` in this directory
using the external pin in the [verification receipt](../../docs/results/2026/11-25/crack-front-moment-clock-verification.json).
