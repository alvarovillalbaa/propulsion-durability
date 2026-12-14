# Source-reading stress test of the early DEM_02 width exclusion

After the initial affine fit, test the three DEM_02 intervals with
strict width exclusions under ±5 mm independent transverse shifts.
Add a pointwise ±0.025 mm axial reading allowance per frame. The
total absolute weight in each three-position contrast is two, so
the inter-frame contrast decreases in absolute value by at most
four times the reading allowance. Use the inherited complete
rectangle cover with this larger exclusion threshold.

The tolerance is a sensitivity input. A surviving exclusion holds
for any reading errors in that box and any allowed affine calibration.
Leaves that cannot close at the registered depth remain unresolved.

Run `python3.12 -B noise.py seal`, then `capture --freeze-sha256 PIN`
once. Verify with `audit --freeze-sha256 PIN --study-sha256 HASH`.
