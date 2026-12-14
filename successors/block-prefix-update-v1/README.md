# Updating delamination forecasts from early readings

Both glass/epoxy specimens switch between nominal block loads. The
earlier study fits a two-rate response on one specimen and forecasts
the other from each block's first reading. This study freezes those
rates and tests one update after 100 elapsed cycles. It repeats the
same calculation at 50 and 200 cycles as a sensitivity.
[Earlier study](../block-transient-transfer-v1/README.md) ·
[Frozen protocol](protocol.json)

Forecasts are scored only on later recorded coordinates. A reanchored
control keeps the earlier rates and moves its starting coordinate to
the latest permitted reading. Other arms fit a gain to the early
increments, shrink that gain halfway toward one, or fit a local
constant rate. Short blocks and unavailable observations remain in
the ledger. All comparisons at a cutoff use identical scoring rows.
[Measured specimen data](https://data.mendeley.com/datasets/gj69dy4pcp/1)

Replay with Python 3.11 or 3.12 from this directory.

```sh
python3 -B run.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
