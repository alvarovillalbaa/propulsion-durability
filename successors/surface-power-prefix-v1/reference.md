# A three-event surface-power extrapolator, with matched observation time

The [earlier two-event study](../crack-prefix-v1/reference.md) uses a0.2mmcutoff.
This successor observes reported0.1,0.2,0.5mmreach cycles and forecasts1/2.5mm
from the last event. All three new arms receive this same anonymous payload.
The fixed baselines use only its final interval; the candidate uses the first
interval to fit an extra shape parameter. This is a retrospective family
comparison on exposed data, not evidence that a physical material law improves
or that later information itself is a modeling gain.

## Existence and uniqueness in the written mathematical family

Assume a positive surface-coordinate rate `dc/dN=A c^p` with constantA>0and realp.
Let `s=1-p`, use x=c/(0.1mm), and define

```
I(a,b;s)=integral_a^b x^(s-1) dx
       =(b^s-a^s)/s, s!=0
       =ln(b/a), s=0.
H(s)=I(2,5;s)/I(1,2;s)=(N3-N2)/(N2-N1).
```

For every real s the integrals are positive. The derivative of logI with
respect to s is the weighted mean of logx on its integration interval.
Every interior x in(2,5)exceeds every x in(1,2), so `d logH/ds>0`.
As s tends to negative infinity,H tends to0;as s tends to positive infinity,H
tends to infinity. Every strictly positive observed timing ratio thus admits
one and only one mathematical s. Positive interval durations then determine
the rate scaleA;no A or material coefficient is reported here.

For z=target/(0.1mm)>5,the forecast remaining cycles are

```
(N3-N2) I(5,z;s)/I(2,5;s).
```

The same weighted-mean argument makes this ratio strictly increasing in s.
A root bracket therefore yields a rigorous outward timing bracket when both
endpoint integral ratios are enclosed. At s=1the result is the matched linear
baseline; at s=0it is the matched logarithmic baseline. Integer powers permit
exact rational roots/predictions. The limit at s=0is evaluated explicitly.
When p>1the mathematical law has a finite unbounded-coordinate time, but that
is not fracture, component life or a physical continuation beyond a source stop.

## Arithmetic boundary

The primary uses Decimal100intervals with directed rounding for arithmetic.
For ln/exp,which Python documents as correctly rounded to nearest-even,the
adjacent lower/upper representable values enlarge the endpoint result. See
the official [Decimal reference](https://docs.python.org/3.11/library/decimal.html).
No noninteger Decimal power is used: its C implementation has a weaker
rounding guarantee. Integer powers are rational; other powers use enclosed
`exp(s*ln(base))`. Root bisection has120steps after at most20doublings in each
direction. Root width<=2^-90and timing width<=1e-18cycles are arithmetic gates,
not uncertainty bars for the source measurements or model error.

The separate audit reparses source CSV tokens,checks both fitted endpoint
signs and refines roots with Decimal160and the explicit integral expression.
It checks exact integer roots algebraically and all future timings without
importing the new model,numeric or study. Both paths share Decimal ln/exp
primitives and the written model;this is not independent arithmetic-library
or formal-proof verification. The immutable earlier independent score function
is reused only in the audit to rebuild error/status summaries. The primary
implements its score calculation separately. Primary mutation tests are
inventory-checked,not independently reexecuted by the audit.

## Source, causality and interpretation

The strict predictor input contains only three fixed surface coordinates,
their nonnegative integer reach cycles,units and schema. All43source rows are
retained. Missing any prefix event makes every model abstain;life lower bounds,
equipment loss and fracture are never imputed as target events. Eight future
metadata mutations per row leave the anonymous prefix and six predictions
unchanged. The newly permitted0.5mmevent is not changed as future metadata.
These software checks do not authenticate when source events were observed
or whether an online system could have acquired them.

The growth coordinate is the source-reported surface c,not crack depth or a
stress-intensity factor. The [NASA fracture-mechanics guideline](https://extapps.ksc.nasa.gov/reliability/Documents/Preferred_Practices/2304.pdf)
explicitly distinguishes crack geometry and stress range in a Paris-law
formulation. Only its first two pages/geometry passage were inspected here.
This study has no supported evolving crack geometry,stress-intensity history,
closure/interaction law or material calibration,so p is not identified as a
Paris exponent. No 2024-T3-to-blade or other-material transfer follows.

Later mechanism tags,source fittedB,penetration,stress,R,failure life and row
identity never enter prediction. All source outcomes were already exposed;
no new untouched holdout,physical measurement,independent transcription or
metrology review is claimed. The original one-assessor source transcription
and physical chronology gates remain pending. A positive descriptive result
cannot waive them. Ten-percent error diagnostics are authored and repeated
targets share rows;there are no population confidence or prediction-coverage
claims. Earlier source,failures,models and outcomes remain immutable.
