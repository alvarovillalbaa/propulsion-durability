# Coupon presentation correction for the GFRP strip study

The [first run](../gfrp-strip-drive-v1/README.md) captured the strip
comparison. Its independent audit stopped on a space after the
trailing semicolon of the publisher's coupon rows. The original
freeze, first result and [audit failure](../gfrp-strip-drive-v1/results/audit-failure.json)
remain available.

The audit now uses the [accepted coupon adapter](../gfrp-coupon-transfer-v1.0.1/README.md).
The adapter drops only this separator space from the text stream.
Every source file, number and scientific comparison retains its
original value. The first result and this revision must match
exactly apart from the study version and its freeze pin.

```sh
python3.12 -B -m unittest discover -s tests
python3.11 -B run_corrected.py replay --freeze-sha256 <pin> --study-sha256 <pin>
python3.12 -B run_corrected.py audit --freeze-sha256 <pin> --study-sha256 <pin>
```
