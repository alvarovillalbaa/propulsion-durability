# Axial frame offsets that reconcile the DEM_04 coupon comparison

A per-frame axial allowance of **0.874310 mm** is sufficient to
make both pre-edge DEM_04 intervals fit the five-coupon rate
envelope at **227.5 J/m²**, over the full 50–100 mm strip. The exact
minimum lies just below the displayed allowance. The same minimum
applies when the corrected crack fronts must remain strictly before
the reinforcement edge.
[Carreras et al. benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Preceding drive comparison](../11-27/gfrp-strip-drive-findings.md)

| Archived cycle | Witness axial offset (mm) | Minimum corrected edge clearance (mm) |
| ---: | ---: | ---: |
| 10,005 | +0.874310 | 16.103546 |
| 50,005 | −0.874310 | 8.682976 |
| 150,005 | −0.874310 | 0.955744 |

The witness lowers the first interval's growth rate across the strip
by **4.371550 mm per 100,000 cycles** and leaves the second interval
unchanged. The shared middle frame has the same offset in both
calculations. The last frame has only 0.081434 mm of raw clearance
and moves farther from the edge in the witness.

At the preceding study’s minimum constant rate correction and its
307.5 J/m² coordinate, centering that correction across the three
frames requires a 12.328261 mm allowance. That choice places the
last front 12.246827 mm beyond the edge. Keeping all three fronts
strictly before the edge at that inherited rate correction requires
an allowance **strictly greater than 24.575088030752… mm**. The limit
puts the last front exactly on the edge. This comparison uses the
preceding study’s chosen constant rate correction.
[Exact offsets and clearances](../../../../successors/gfrp-axial-frame-drive-v1/results/study.json)

The audit reread 5,493 front rows and 70,519 coupon rows. It checked
1,300 coupon-pair cells per model with a difference-constraint graph,
including both proof of feasibility at the reported minimum and
exclusion of every smaller radius. An isolated replay matched the
first result byte for byte.
[Method](../../../../successors/gfrp-axial-frame-drive-v1/README.md) ·
[Audit](../../../../successors/gfrp-axial-frame-drive-v1/results/audit.json) ·
[Verification](gfrp-axial-frame-drive-verification.json)

The axial allowance is a sensitivity in the processed images with
transverse coordinates held fixed. Measurements of the actual frame
registration are needed to determine whether the witness is plausible.
The fitted energy coordinate describes coupon compatibility. Local
energy release and the causal effect of reinforcement remain open.
