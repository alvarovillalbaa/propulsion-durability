# Projected delamination growth with bounded local retreat

The [prior study](../crack-front-area-drift-v1/README.md) assumes
that each transverse coordinate can only advance. Allowing a local
retreat of at most r mm changes that condition to
`later(x) + r >= earlier(x)`. The same directional shape tube,
axial reading errors and transverse registration constraints apply
after adding r to each later report. Subtract r times the fixed span
from the resulting area-change bounds. This is an exact change of
variables under the stated model.

The study repeats the calculation at seven allowances with
continuous transverse registration uncertainty. Every larger
allowance contains the smaller model's feasible pairs. A positive
lower bound can only be lost as the allowance increases. For the
nominal reports the study uses this fact to bracket the last positive
lower bound on a 0.01 mm grid.

The optical profiles come from the published GFRP demonstrator
archive. The retreat allowance measures sensitivity to a relaxed
constraint. It does not measure actual retreat or authorize an
inspection judgment.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_retreat.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit_retreat.py --freeze-sha256 <recorded-pin>
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/crack-front-area-retreat-findings.md) · [Verification](../../docs/results/2026/11-26/crack-front-area-retreat-verification.json)
