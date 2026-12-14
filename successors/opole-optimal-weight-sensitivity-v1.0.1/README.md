# Exact rational output for the full Opole weight sensitivity

The [frozen study design](../opole-optimal-weight-sensitivity-v1/README.md)
and both geometry implementations are inherited. The first capture failed
at JSON encoding and is preserved alongside its freeze. This successor
records the rational factors and attaining weights as strings that round
trip exactly. See the [deviation](deviation.json).

```sh
python3.12 -B successors/opole-optimal-weight-sensitivity-v1.0.1/rerun_sensitivity.py seal
python3.12 -B successors/opole-optimal-weight-sensitivity-v1.0.1/rerun_sensitivity.py capture --freeze-sha256 FREEZE_PIN
python3.12 -B successors/opole-optimal-weight-sensitivity-v1.0.1/rerun_sensitivity.py audit --freeze-sha256 FREEZE_PIN --study-sha256 STUDY_PIN
```
