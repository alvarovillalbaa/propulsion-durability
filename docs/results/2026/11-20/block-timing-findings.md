# Conditional timing: 11 cycles are necessary and sufficient

Last updated: 2026-11-20

The [successor](../../../../successors/block-timing-v1/README.md) keeps all
16,777 source rows / 100,662 numeric cells. It derives 44 integer switch boxes
from adjacent recorded labels, then finds the least uniform departure from
the printed durations for 42 fully enclosed blocks. All 52 plan slots remain;
six absent DEM02 blocks acquire no invented timing or attained exposure.

Both records require an **11-cycle** allowance in this declared duration family.
An allowance of 10 is impossible; full boundary paths attain 11. This conclusion
does not require an initial clock origin or a final physical block endpoint.
The [independent audit](../../../../successors/block-timing-v1/results/audit.json)
uses all 942 translated-box pair inequalities and cone envelopes, separately
from the primary interval propagation and binary search.

The decisive T11 pair is after blocks 9/10; the T12 pair is after blocks 18/19.
Their raw switch boxes force the intervening duration to be at least 11 cycles
shorter than its printed value. Consequently, a family that only adds positive
delays to prescribed full-block durations cannot explain this counter convention.
This is a conditional incompatibility, not evidence that the physical controller
shortened a block or that a particular clock error occurred.

At the minimum allowance, [occupancy bounds](block-timing-occupancy.csv) include:

| Record / block | Printed full duration | Conditional duration range |
| --- | ---: | ---: |
| T11 / 10 | 10,000 cycles | 9,989–9,989 cycles |
| T11 / 20 | 50 cycles | 51–60 cycles |
| T11 / 21 | 15,000 cycles | 14,989–14,989 cycles |
| T12 / 19 | 5,000 cycles | 4,989–4,989 cycles |

Eight internal roles are forced shorter and ten longer than their nominal
values in this domain. First and last occupancies are explicitly clipped to
the observed windows, not compared as complete durations. Every marginal
boundary and occupancy endpoint has a complete attaining path: 190 carried
path roles / 4,252 boundary-coordinate roles remain in the
[full report](../../../../successors/block-timing-v1/results/study.json).

The declared piecewise constant gamma=Gmax/Gc target functional over recorded
cycles has sharp bounds both with unconstrained label boxes and with the
11-cycle duration allowance. Dividing by the observed-window cycle count gives:

| Record | All label boxes: mean nominal gamma | Minimum-duration domain: mean nominal gamma |
| --- | --- | --- |
| T11 | [0.403486, 0.404206] | [0.403562, 0.403997] |
| T12 | [0.407549, 0.408177] | [0.407549, 0.407974] |

These displayed intervals round exact rational extrema outward to six decimals.
They bound a nominal target/cycle functional, not measured energy, physical
crack-driving work, damage or life. Actual controller transients and load
metrology remain absent. The [functional table](block-timing-functionals.csv)
retains exact fractions and complete extremizing paths remain in the report.
All four functional domains close with zero unresolved optimum.

The independent audit checks every one of 457 Bellman states, 3,693 prefix
edges, 3,729 reverse edges and all attaining paths. Twenty analytic controls
per runtime, four exact phase replays on Python 3.11/3.12, 14 actual complete-
report corruption refusals, five derived FND artifacts with 15 tamper refusals,
and all 619 CSV rows / 4,307 cells pass. The 13 required native checks preserve
earlier negative results and the historical strict Python 3.11 replay failure.
See the [owner receipt](block-timing-verification.json) and
[workspace receipt](../../../../../docs/results/2026/11-20/block-timing-verification.json).

No source cycle, label, signed coordinate, supplied rate or prior outcome was
changed. All reconstructions use exposed complete histories. Physical timing,
raw-image/load/event provenance, exact fixture-stop cycle, uncertainty, specimen
serial and full outer-block durations remain unknown. Next evidence is a
synchronized source audit before a physical load-history law or predictor
admission. No new acquisition, hardware, publication, operation, installation
or recovered-laptop merge occurred; fresh source export remains storage-gated.
