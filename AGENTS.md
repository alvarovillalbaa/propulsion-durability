# Working in propulsion-durability

Last updated: 2026-11-05

Implement AE-05 only. Read README.md, docs/references/model.md and the selected
experiments/*-protocol.json before editing. Keep execution offline and standard
library only. Synthetic damage indices are software fixtures, not fatigue laws
or electric motor life predictions. Preserve frozen inputs, code and results;
corrections require a new study version. Unit identity and causal observation
cutoffs are mandatory; censored test stops are never failure labels.

Required checks: unit tests under tests/unit (T2 authored fixtures), pilot/main
replay, analysis --check, scripts/verify.py, FND-01 validation, gitless export,
and git diff --check. These numerical checks are explicitly required by the
research spec. Do not install dependencies while Storage Guard fails. No
hardware, operational maintenance decisions, provider calls or physical limits.

For frozen commands, follow the [replay guide](docs/runbooks/frozen-replay.md).
Preserve the [source-layout-v2 freeze](successors/source-layout-v2/freeze.json) and prior evidence.
