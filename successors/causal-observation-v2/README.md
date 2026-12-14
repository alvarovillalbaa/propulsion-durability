# Causal observation contract v2

Last updated: 2026-11-16

The five frozen AE-05 estimators assume 60 s samples, a specific toy system and
specific sensor meaning. The v1 observation view drops units/sampling metadata,
and its predictor checks ordering without checking gaps or configuration. A
complete 31-row example at 1,800 s predicts hybrid proxy RUL 11,343.276 s. Keeping
only every other row predicts 7,539.919 s without an error or abstention, despite
its exposure sum still assigning 60 s to every remaining interval. An unrelated
component configuration also receives a prediction. These are software model
admission defects, not evidence about actual motor lifetime.

This isolated successor preserves every estimator equation and frozen outcome.
Use an explicit v2 observation and the checked predictor for new work:

```sh
PYTHONPATH=src:successors/causal-observation-v2 python3.12 -m unittest discover -s successors/causal-observation-v2/tests
python3.12 successors/causal-observation-v2/diagnose.py --check
python3.12 successors/causal-observation-v2/check_source_export.py
```

```python
from causal_observation import observe, predict

view = observe(history, cutoff_s=1800)
result = predict(legacy_model, view, "hybrid")
```

The public `observe` projects only sensor fields at/before the cutoff. It does
not inspect future sensor values or event/latent labels. Known future maintenance
events are excluded; an unknown event time cannot clear a maintenance ambiguity.
An invalid timestamp cannot be classified as past/future and raises `ValueError`.
History metadata must describe the observation at that cutoff; this API cannot
reconstruct historical configuration or serial changes from a single current tag.

The predictor requires exact source SI units, supported system configuration,
sensor calibration, mechanism and serial identity, together with the declared
unit-relative synchronized 60 s clock and synthetic RMS bandwidth. Samples must
cover every timestamp from zero through the cutoff in order, without gaps,
duplicates, interpolation or hidden extra fields. Nonfinite/boolean/negative
sensor values cannot silently enter prediction. Missing vibration, unresolved
maintenance and source model-domain violations still abstain.

Supported cutoffs are 600/1,800/3,600 s, the horizons used by the original
simultaneous interval calibration. Intermediate horizons and different sampling
rates require new fitting/calibration and a declared temporal integration rule.
The successor withholds their RUL rather than relabeling them as supported.
Legacy v1 views need explicit metadata reconstructed from their source history;
this API never guesses missing units or cadence.

Models retain the existing format and receive structural/finite/identity checks.
Complete supported observations produce the unchanged numerical forecasts for
all five arms. Model, observation, clock contract and exact source hashes are
returned. Changed model parameters change the model identity; these unsigned
hashes do not certify training provenance or empirical calibration. An invalid
nonfinite observation is abstained from with a null observation hash rather than
an invented JSON identity. Malformed models and changed baseline code fail.

The [exploratory protocol](protocol.json) and [40-slot diagnostic](results/diagnostic.json)
retain both original and successor behavior for eight cases across five arms.
These reuse previously observed synthetic histories and an already fitted model.
There are no fresh units, physical failure labels or new calibration claims.
No derating study, optimizer or maintenance decision has been reissued.
`physical_validation: false` and `maintenance_authority: none` remain explicit.
The original study, policy-v2, protocols and source export remain unchanged.
The new export checker copies only explicitly listed current source, tests,
model and diagnostic files (at most 2 MiB), runs without Git metadata or network
access, and removes its own temporary copy. This verifies the uncommitted
successor itself; it does not claim installation or a new hosted distribution.
