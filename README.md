# propulsion-durability

<!-- project-family:start -->
> **Project family:** [Engineering Research](https://github.com/alvarovillalbaa#engineering-research) · **Area:** Aerospace
<!-- project-family:end -->

Last updated: 2026-11-05

AE-05 condition-monitoring and prognostics workbench for **synthetic research**.
Five causal estimators compare remaining proxy lifetime under held-out unit and
duty regimes; conditional envelopes and matched derating simulations expose
completion, thermal and degradation trade-offs. This is not a physical motor
life model, maintenance authorization or certified operating envelope.

Python 3.11+ for the API; reference replay pins Python 3.12.14. Standard library
only. No install, service, database or credentials:

```sh
PYTHONPATH=src python3.12 -m propulsion_durability predict examples/model.json examples/observation.json
PYTHONPATH=src python3.12 -m propulsion_durability envelope examples/model.json examples/observation.json
PYTHONPATH=src python3.12 -m unittest discover -s tests/unit
python3.12 scripts/study.py replay pilot
python3.12 scripts/study.py replay main
python3.12 scripts/policy_v2.py --check
python3.12 scripts/analyze.py pilot --check
python3.12 scripts/analyze.py main --check
python3.12 scripts/analyze_v2.py --check
python3.12 scripts/export.py --check
python3.12 scripts/verify.py
python3.12 scripts/source_export.py --python python3.12
git diff --check
```

Source spec: [AE-05](docs/sources/AE-05-propulsion-durability.md).
Inputs: [data card](data_cards/toy-v1.json), [protocols](experiments/),
[unit splits](splits/). Methods and limitations: [model](docs/references/model.md).
Authoritative conclusions: [thesis](reports/thesis.md),
[acceptance map](docs/references/acceptance.md),
[verification](docs/results/2026/11-05/verification.json),
[release status](docs/release-status.json).

The hybrid candidate failed the primary improvement criterion. Nominal-regime
coverage failed the 90% target; no model calibration claim is established.
The corrected interval policy reduced work completion as well as proxy wear.
Policy v1 is preserved but superseded by [policy v2](experiments/policy-v2-protocol.json).
Python 3.11 strict cross-interpreter replay failed on a small stored-energy
rounding difference; [the receipt](docs/results/2026/11-05/cross-interpreter-failure.json)
is retained. Exact replay/export proof uses 3.12.14.

Data and results are deterministic gzip JSON; use Python gzip/json to inspect.
Existing FND-01 installation is optional for validation:
`EXISTING_PYTHON scripts/check_contracts.py --contracts-repo PATH_TO_RESEARCH_CONTRACTS`.
It checks 15 envelopes, a linked bundle and three tamper rejections. No other
portfolio package is imported by the workbench.
No redistribution license has been assigned to this private release.
