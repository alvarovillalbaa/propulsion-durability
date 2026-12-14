# Minimum lateral movement to admit zero axial drift

The [preceding variable-rate study](../crack-front-monotone-lateral-v1/README.md)
found that a 2 mm move between cycles 682 and 932 can explain the
contrast history with constant axial bow. This successor bounds the
minimum move and the minimum peak local rate in the same eight images
of the 50 N·m wind-energy GFRP specimen. Keep the ±5 mm lateral shift
and ±4 mm equivalent bow boxes. [Published benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

With constant bow, each contrast difference depends only on the two
image shifts. The contrast strictly increases from cycle 452 to 682
for every pair of shifts in the absolute box. Any valley must therefore
occur at or before cycle 452. A strict fall from 682 to 932 would then
exclude every valley. The maximum change over that pair is computed on
the union of the increasing and decreasing shift polygons. With a small
enough displacement cap, even this maximum is negative.

Use exact rational bisection to enclose the displacement where the
maximum first reaches zero. Every excluded displacement also excludes
the same bound on total variation and the bound obtained by dividing
by the 250-cycle pair spacing. This proof allows arbitrary changes of
direction at other images. At the upper endpoint, extend the maximizing
pair to a full constant, linear, constant lateral path and verify the
entire valley with constant bow. If the proposed extension fails, keep
the earlier 2 mm witness and report the wider global enclosures.

The auditor independently integrates the source fronts, checks the
full pair polygons and verifies all eight contrasts on one full path.
The result is a threshold in the registration model for the archived
images. Actual camera motion and crack kinetics remain unmeasured by
this calculation.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run_speed.py seal
python3.12 -B run_speed.py capture --freeze-sha256 FREEZE
python3.11 -B run_speed.py replay --freeze-sha256 FREEZE --study-sha256 STUDY
python3.12 -B audit_speed.py --freeze-sha256 FREEZE --study-sha256 STUDY
```
