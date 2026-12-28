# GFRP crack-front forecast transfer at a different moment

This study uses the 40 N·m segments of DEM_03 and DEM_04 to forecast the
50 N·m DEM_02 specimen. It compares the raw cycle clock with a clock scaled
by the moment ratio raised to twice the published coupon fatigue exponent.
Both clocks begin at the donor's interpolated match to the target issue
center. Three issue probes correct the starting shape.
[Frozen protocol](protocol.json) ·
[Original benchmark paper](https://doi.org/10.1016/j.compositesb.2023.110529) ·
[Optical source archive](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

The support ledger keeps every target pair and each rejected donor query.
The forecast uses the scheduled query cycle as an input and the query shape
for scoring. The exponent enclosure concerns the numerical clock factor
only. No target outcome is used to fit or select the exponent.

Run `python3 -B run.py replay --freeze-sha256 SHA256` from this directory
with the digest in the [verification receipt](../../docs/results/2026/11-25/crack-front-moment-clock-verification.json).
