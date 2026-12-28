# Sensitivity of delamination growth to allowed local retreat

At 50 N·m, allowing **0.25 mm of local retreat** reduces the number
of positive lower bounds from **53 to 30 of 70** equal-shift
injections under the shared camera-translation model. All three
translation models certify 30 on those same 70 injections at that
allowance. The 145 mm integration span, ±0.25 mm axial reading
error and ±5 mm translation radius per image are unchanged.
[Prior ordered growth study](crack-front-area-drift-findings.md) ·
[Published GFRP profiles](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Allowed local retreat | Independent shifts, all 350 | Drift up to 2.5 mm, all 182 | Shared shift, all 70 | Same 70, independent / drift / shared |
| ---: | ---: | ---: | ---: | ---: |
| 0 mm | 153 | 108 | 53 | 30 / 42 / 53 |
| 0.05 mm | 150 | 104 | 40 | 30 / 40 / 40 |
| 0.10 mm | 150 | 96 | 40 | 30 / 37 / 40 |
| 0.25 mm | 150 | 78 | 30 | 30 / 30 / 30 |
| 0.50 mm | 150 | 78 | 30 | 30 / 30 / 30 |
| 1.00 mm | 147 | 78 | 30 | 29 / 30 / 30 |
| 2.00 mm | 50 | 41 | 18 | 10 / 16 / 18 |

For the nominal 163-to-452-cycle pair, the shared-translation
lower bound remains positive at **0.14 mm** and turns nonpositive
at 0.15 mm. With bounded drift the corresponding bracket is
**0.10–0.11 mm**. Independent shifts give a zero lower bound even
with no retreat allowed. The interval uses 0.01 mm steps.

The first-to-last change from 163 to 310,002 cycles still has a
positive lower bound in all 50 independent-shift injections when
2 mm of local retreat is allowed. The nominal lower bound in that
arm is 3,617.26 mm². This compares the accumulated projected front
change with the adjacent-pair results on the same material archive.

## Evidence and scope

Adding the retreat allowance to the later front gives the earlier
ordered problem. Subtracting the allowance times the 145 mm span
then gives the exact projected area change in the original
coordinates. The continuous camera-shift extremization is reused
at every allowance. Every registered interval covers the archived
area change, and the zero-allowance cases reproduce their
predecessor exactly. The nominal thresholds are bounded by adjacent
grid values or censored at the 2 mm ceiling.

The independent audit recomputes the fitted results for 2,800
injections and all 24 nominal thresholds. A Python 3.11 replay
matches the Python 3.12 first capture byte for byte with network
and source-tree writes disabled. These are retrospective shape
and placement sensitivities. Actual local retreat, calibrated
metrology and inspection thresholds remain unverified.
[Protocol](../../../../successors/crack-front-area-retreat-v1/protocol.json) ·
[Exact results](../../../../successors/crack-front-area-retreat-v1/results/study.json) ·
[Verification](crack-front-area-retreat-verification.json)
