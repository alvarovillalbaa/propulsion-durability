# Coupon drive compatibility across the GFRP reinforcement strip

Keep the [demonstrator geometry guard](../gfrp-coupon-demonstrator-v1/README.md),
the [measured coupon medians](../gfrp-coupon-transfer-v1/README.md)
and the [full-width growth results](../gfrp-spatial-growth-v1/README.md).
Extend the center comparison to the entire nominal 50–100 mm strip.
Only three intervals have both recorded fronts strictly before the
nominal reinforcement edge throughout that strip. The two such
intervals in DEM_04 are also compared jointly.
[Carreras et al.](https://vbn.aau.dk/ws/files/536328951/1_s2.0_S135983682300032X_main.pdf) ·
[Source data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

Interpolate each of the five coupon medians linearly between adjacent
admitted bin centers. At each energy coordinate the lowest and highest
rate form the coupon envelope. The demonstrator rate is continuous
between recorded front knots, so its minimum and maximum give the
range of its secant growth. Whole-strip compatibility requires the
coupon envelope to cover that range at one coordinate. Different
positions may use different rates within the envelope. The comparison
uses all observed strip rates from both intervals in the joint arm.

The sensitivity adds the same correction to every observed rate.
For an observed range `[a,b]` and coupon bounds `[L,U]`,
the allowed correction is the closed interval `[L-a,U-b]`.
If it is empty, any uniform correction at that coordinate fails.
Find the correction nearest zero over the measured bin hull. The
calculation splits at coupon crossings before clipping the resulting
affine envelopes. The independent audit tries every ordered pair of
coupon curves and rebuilds the spatial bounds from literal rows.

Equivalent drive is a coordinate on the coupon curves. The
separately derived coupon comparison at the published 310 J/m²
remains distinct. The interpolation does not recover local stress,
justify extrapolation, quantify actual registration uncertainty
or establish a causal reinforcement effect.

```sh
python3.12 -B -m unittest discover -s tests
python3.11 -B run_drive.py replay --freeze-sha256 <pin> --study-sha256 <pin>
python3.12 -B audit_drive.py --freeze-sha256 <pin> --study-sha256 <pin>
```
