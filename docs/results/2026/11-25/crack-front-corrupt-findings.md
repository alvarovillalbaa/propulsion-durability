# An unidentified corrupt reading requires eleven probe positions

For the 50 N·m GFRP profiles, **eleven** installed positions recover the
intact three-reading worst-case width of **7.848 mm** when at most one
report can be arbitrarily wrong and its location is unknown. This minimum
uses the frozen directional fit, exact transverse positions, 5 mm minimum
spacing and ±0.25 mm honest axial error. The preceding seven-position
layout achieves 7.848 mm when the missing position is known. Its worst
width rises to **19.117 mm** when the fault can appear at any position.
[Published GFRP fronts](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Frozen protocol](../../../../successors/crack-front-corrupt-v1/protocol.json)

| Layout on the 50 N·m fold | Sharp unknown-location width (mm) | Largest injected-case width (mm) | Injected cases covering the peak |
| --- | ---: | ---: | ---: |
| Seven, optimized for one known loss | 19.117 | 17.812 | 448/448 |
| Seven, optimized for one unknown fault | 10.863 | 10.562 | 448/448 |
| Eleven, optimized for one unknown fault | 7.848 | 7.685 | 704/704 |

With eleven positions, the ±1 mm injections all yielded a feasible
all-trusted interval, and **51 of 352** of those intervals excluded
the archived peak. The union over plausible fault locations covered
all 352. Every ±10 mm injection at eleven positions uniquely identified
the injected location. In the original seven-position layout, 39 of
224 ±10 mm cases had disconnected feasible peak sets. Reporting only
the endpoints of their hull would hide those excluded values.

## Why the unknown location matters

Two competing explanations can discard different reports. Their common
trusted positions then omit two of the installed positions. The largest
peak separation consistent with those shared reports is bounded by the
sharp known-two-erasure width. The study constructs two admissible fronts
that reach that separation with a single report vector. Each explanation
attributes the error to a different position. The witness records both
raw fronts and the piecewise-linear trend used to establish compatibility
with the fitted tube. This makes the two-erasure bound attainable and
transfers the exact continuous-placement minimum from the previous study.
[Exact witnesses and archived comparisons](../../../../successors/crack-front-corrupt-v1/results/study.json) ·
[Known-erasure reference](crack-front-missing-findings.md)

Across all three folds, each tested archived peak was retained under
the authored injections, including three low-moment profiles that exceed
the donor-fitted full-profile tube. The universal width and inclusion
certificate applies within the modeled class. The two injection magnitudes
and error patterns are deterministic tests on previously processed fronts.
Unknown physical fault rates, transverse placement errors, new specimens
and component-service behavior require separate measurements.
[Verification](crack-front-corrupt-verification.json)
