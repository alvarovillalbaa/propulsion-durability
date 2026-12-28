# Joint front bounds across image prefixes

The [paired export](../crack-front-pair-bounds-v1/README.md) compares
two images at a time. This successor conditions the whole prefix on
one camera trajectory and requires a single sequence of compatible
fronts. It reports the same-placement endpoint hull beside the joint
hull, with exact shift witnesses for both endpoints.

For the registered fixed linear drift rates, the common initial
translation remains continuous. The piecewise-linear spatial
envelopes give moving-window area integrals. The solver checks every
window boundary crossing and stationary point on the allowed interval.

[Protocol](protocol.json) · [Verification](../../docs/results/2026/11-26/crack-front-joint-prefix-verification.json)
