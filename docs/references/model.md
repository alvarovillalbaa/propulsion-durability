# Model, contracts and applicability

Last updated: 2026-11-05

The selected subsystem is a toy electric motor/inverter/bearing/cooling system.
Mechanical demand is 20,000 times load W, loss is 2,400 times load squared W.
Forward Euler integrates C*dT/dt = loss - h*(T-ambient), with 60 s intervals,
C=12,000 J/K and authored h=40 W/K. Time zero is the initial state. Battery
power availability is an explicit external assumption. Cooling h is fitted from
training-unit synthetic temperature histories, separately from evaluation.
The generator retains exact temperatures for this software calibration; it
does not pretend to calibrate a physical simulator from noisy bench sensors.

A dimensionless proxy accumulates dt*r*load^2*(1+(T-300)/120), with independent
authored unit r draws. Proxy 1 is a defined synthetic end condition. No fatigue
law, material coefficient, accelerated-aging equivalence or life in service is
claimed. Law sensitivities use cubic load or squared temperature factor, with
rate multipliers 0.7/1/1.3; these are counterfactual software assumptions.

Histories carry stable unit and component IDs, configuration, SI units, sample
and clock metadata, sensor version, maintenance events, label provenance and
censoring. Planned stops are right-censored. Unknown labels remain unknown.
Observation views remove event labels, latent parameters and all future rows.
Prediction cutoffs are 600/1800/3600 s (early/middle/late observation horizons),
and a deterioration warning predicts a proxy event within the next 1800 s.
No eventual life is used for features or normalization. RUL is seconds conditional
on the recent duty persisting; future load is not supplied to estimators.

Five arms receive the same view. Threshold uses fixed vibration proxy 0.75 or
380 K and a training median lifetime. Trend linearly extrapolates six recent
samples. State-space uses a local three-sample state and pooled training drift;
it is a simple state estimator, not a censored survival estimator. Sequence
uses fixed k=5 nearest training prefix vectors (proxy, slope, mean load and
temperature), with fixed scales and no learned test normalization. Hybrid
combines pooled and local stress-exposure rate estimates equally. This is
physics-informed only in its use of the toy stress covariates. Censored units
contribute to drift, stress and cooling fits but never supply invented remaining
life targets to threshold/sequence. This creates documented selection bias.

Each arm's interval radius is the finite-sample 90% quantile of each eligible
calibration unit's maximum absolute error across three cutoffs. This attempts
simultaneous coverage under exchangeability of **uncensored synthetic units**;
regime transfer and informative censoring invalidate universal coverage claims.
Evaluation reports unit-level Wilson uncertainty and widths. A 90% point
coverage alone does not establish calibration. The method is not a physical
failure-risk probability. Unknown catastrophic modes are unbounded.

Missing vibration, unknown maintenance/mechanism, changed serial, unsupported
load or temperature cause abstention. Unflagged sensor drift remains a stress
case that can degrade forecasts. Abstention has a diagnostic cost of one
inspection escalation and withheld forecast; a mission policy receiving such
a forecast withholds work. Point error and coverage require a known event;
censored units instead report compatibility with their observed lower bound.
Warning metrics use only observed event horizons or a censored horizon known
event-free, with eligible denominators retained.

Conditional envelope v1 provides valid/invalid/indeterminate regions, duration,
proxy state, units, model/source IDs and margins. "Valid" means inside the toy
calculation domain, never an approved envelope. It rejects unsupported regions.
Matched policy studies use identical demand and initial health per unit and
law/scale. Static cap is 0.75; point and interval caps use predicted RUL or its
lower bound and current temperature. Delivered work fraction, 95%-work mission
completion, unmet J, heat exceedances, proxy change and interventions expose
trade-offs. Repeated control steps/law variants remain within unit clusters.

The authoritative policy-v2 simulation continues the exact synthetic state at
the 1800 s observation cutoff, with the true per-unit rate visible only to the
simulator. V1 reset health independently and used a pooled simulator rate; it is
preserved as superseded evidence and cannot establish decision usefulness.
V2 was frozen after forecast analysis and before corrected policy outcomes;
its contrasts are descriptive. See experiments/policy-v2-protocol.json.

Independent Decimal checks use a 1e-10 energy residual gate. Near thermal
equilibrium, policy residuals are normalized by maximum gross heating/cooling
energy (minimum 1 J), with an additional 1e-8 J absolute gate. Net stored energy
alone is a cancellation-sensitive normalizer; the initial failed audit and
clarification are retained. Cross-interpreter stored-energy rounding failed
the stricter all-field 2e-12 replay gate on Python 3.11; authoritative exact
replay pins 3.12.14 without weakening that replay gate.
