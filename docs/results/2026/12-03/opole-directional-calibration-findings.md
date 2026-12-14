# Separate calibration of fatigue-life endpoints

Using the same calibration failures, separate lower and
upper factors narrow **98 of 105** comparable Opole intervals.
The number of observed lives inside them falls from **93 to
77**. The 16 losses all exceed the new upper endpoint. The
study holds the original three programme roles, axial and
shear fit, and life anchors fixed.
[Symmetric calibration](opole-programme-calibration-findings.md) ·
[Exact outcomes](../../../../successors/opole-directional-calibration-v1.0.1/results/study.json)

| Material | Comparable failures | Contained with symmetric calibration | Contained with separate factors | Narrower intervals | Median inflation of width, symmetric → separate |
|---|---:|---:|---:|---:|---:|
| 7075-T651 | 63 | 58 | 45 | 56 | 3.45× → 2.56× |
| S355 | 42 | 35 | 32 | 42 | 7.02× → 2.65× |

Width is upper life divided by lower life. Inflation
compares that ratio with the original uncalibrated fit.
Separate factors use the smallest expansion supported by
the two calibration programmes at each endpoint. In the
symmetric method, a large required expansion at either
endpoint also widens the other end. The held-out upper
misses show a cost of removing that extra expansion.

Admitting calibration failures with one relevant anchor
increases one-sided evaluation support from **33 to 121**
failures. It adds one finite interval, which contains its
observed life. Among the original 105 finite intervals,
this variant contains 79 lives and widens nine intervals
beyond their symmetric widths. The 14 runouts remain
separate from observed failure lives.
[Registered comparison](../../../../successors/opole-directional-calibration-v1/README.md)

The audit checks 184 calibration certificates and 600
directional predictions across all 23 programme holdouts.
The corrected study reproduced byte for byte in a Gitless
stage with networking disabled. Native AE-05 unit, replay,
analysis, Decimal accounting, FND-01 and source export checks
passed. The first attempt stopped while interpreting the
parent's serialized cycle counts. Version 1.0.1 corrects
their exact decoding and preserves the failed capture.
[Verification](opole-directional-calibration-verification.json) ·
[Decoding correction](../../../../successors/opole-directional-calibration-v1.0.1/README.md)

These are retrospective transfers within one fatigue campaign.
Population coverage and transfer to new material lots still
require independent evidence.
