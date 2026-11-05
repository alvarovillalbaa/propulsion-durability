# propulsion-durability

Last updated: 2026-11-05

AE-05 condition-monitoring and prognostics workbench for **synthetic research**.
Five causal estimators compare remaining proxy lifetime under held-out unit and
duty regimes; conditional envelopes and matched derating simulations expose
completion, thermal and degradation trade-offs. This is not a physical motor
life model, maintenance authorization or certified operating envelope.

Python 3.11+, standard library only. No install, service, database or credentials:

```sh
PYTHONPATH=src python3 -m propulsion_durability --help
python3 scripts/study.py replay pilot
python3 scripts/analyze.py pilot --check
PYTHONPATH=src python3 -m unittest discover -s tests/unit
git diff --check
```

Source spec: [AE-05](docs/sources/AE-05-propulsion-durability.md).
Inputs: [data card](data_cards/toy-v1.json), [protocols](experiments/),
[unit splits](splits/). Methods and limitations: [model](docs/references/model.md).
Data and results are deterministic gzip JSON; use Python gzip/json to inspect.
No redistribution license has been assigned to this private release.
