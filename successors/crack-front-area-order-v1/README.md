# Pointwise order and projected delamination growth

The [placement study](../crack-front-area-placement-v1/README.md) bounded
area change from two three-reading images with uncertain transverse
translation. This study adds a temporal condition at every transverse
coordinate, consistent with the source order of the archived profiles.
It compares the new sharp interval with the earlier interval intersected
with nonnegative total growth.

After subtracting the common tilt, the shape tube has symmetric distance
`k*abs(x-y)+d` at distinct coordinates and zero at coincidence. The
short-distance jump gives the same limiting envelopes as the area
study. Earlier lower reading bounds must lie within this distance of
later upper reading bounds in the appropriate direction. Together with
within-frame feasibility, this implies `L_earlier <= U_later` by the
triangle inequality. Coincident probes use their exact reading bands.

Take the earlier front as `min(U_earlier,U_later)` and the later front
as `max(L_later,earlier)`. Both satisfy the same distance constraints.
Their gap is `max(0,L_later-U_earlier)`, which gives a pointwise minimum
and a sharp integrated infimum. Choosing the earlier lower and later
upper envelopes attains the upper limit in the same sense. Replacing
the extra distance `d` by `min(d,M*abs(x-y))` preserves every finite
probe constraint for sufficiently large `M`, produces continuous
witnesses, and approaches the bounds as `M` grows.

A shared translation moves the limits of an integral over the same
gap profile. On the two edges beyond the probes, the positive part
of the gap falls on the left and rises on the right as translation
increases. The derivative of the integrated lower bound therefore
decreases. Its minimum is at a translation endpoint. The upper
bound keeps the convex endpoint result of the parent.

The calculation uses processed GFRP optical fronts and an assumed
error range. Repeated camera calibration and physical inspection use
remain open.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_order.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit_order.py --freeze-sha256 <recorded-pin>
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-26/crack-front-area-order-findings.md) · [Verification](../../docs/results/2026/11-26/crack-front-area-order-verification.json)
