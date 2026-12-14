# What force observation would identify the reported stress coordinate?

The [frozen successor](../../../../successors/stress-load-identifiability-v1/README.md)
derives nominal machine forces and a sharp finite-hypothesis discrimination
bound from the same 18 exposed 6061 coordinates. For exact nominal gauge geometry,
the three registered stress meanings are uniformly distinguishable when the
relative peak-force reading error is **strictly below 10%**. Adding a hypothetical
grip-area normalization lowers that limit to **1/21 = 4.76190476...%**. At either
limit,the observation bands touch and interpretation is ambiguous.

These are conditional inverse-mechanics results. There are **no actual machine
force observations**,no newly resolved stress label and no new fatigue or blade
life inference. Methods/Table1 explicitly support a mean-stress context;the
maximum/amplitude alternatives are diagnostics for the generic Table2 label,
not equally evidenced descriptions of NASA's processing.

## Source geometry and force predictions

One assessor inspected complete PDF pages 10, 11, 12, 14 and 15 (printed 3, 4, 5, 7 and 8) of
the unchanged canonical [NASA report](../../../references/sources/NASA-TP-20260001601.pdf).
Figure 3 supplies nominal minimum width 0.25 in, grip width 0.50 in and thickness 0.118 in.
The associated areas are 0.0295 and 0.059 in2. These drawing dimensions do not
measure the finished polished coupon section. Force extrema,matched specimen
identities and the Table2 load-to-stress conversion remain absent.

Assume R=Pmin/Pmax=0.1 and a constant nominal axial area. The reported coordinate
S would imply peak stress S, 20S/11 or 20S/9 if it means maximum, mean or amplitude,
respectively. For the first axial 31.8 ksi row and nominal gauge area:

| Assumed coordinate meaning | Predicted peak force,lbf | Predicted peak force,kN |
| --- | ---: | ---: |
| Maximum, diagnostic alternative | 938.100 | 4.172877 |
| Mean, literal methods context | 1705.636 | 7.587049 |
| Amplitude, diagnostic alternative | 2084.667 | 9.273059 |

The hypothetical grip-area values double these forces. This does not claim
NASA used the grip area. Minimum,mean and amplitude force components share the
same underlying stress/area variable;their interval endpoints are correlated.
The [216-box exact rational table](stress-load-force-boxes.csv) and
[raw study](../../../../successors/stress-load-identifiability-v1/results/study.json)
retain all rows,definitions,nominal sections and authored error assumptions.

## Identifiability and its limits

For a predicted positive peak-force band[L,U] and relative error u defined
against the underlying force,the observation band is[(1-u)L,(1+u)U]. Ordered
bands i,j touch at `u=(L_j-U_i)/(L_j+U_i)`. The primary solves all pairs and
stores an exact observation witness for every ambiguous budget. An independent
route orders the bands and solves adjacent contacts. The [derivation](../../../../successors/stress-load-identifiability-v1/reference.md)
states why these contacts give a sharp worst-case guarantee for this finite
family and why equality cannot pass.

| Hypothesis family | Exact nominal tokens | Authored area/token scenario, range across 18 rows |
| --- | ---: | ---: |
| Known nominal gauge, 3 stress labels | u < 10% | critical u: 8.835575–8.912701% |
| Gauge/grip alternative, 6 hypotheses | u < 4.761905% | critical u: 3.589108–3.666744% |

The second scenario uses nominal area ±1% and stress token ±0.05 ksi. These are
authored inversion assumptions,not source calibration uncertainty or verified
rounding provenance. For a guarantee across all rows,use the smallest case
limit strictly. If actual area can vary outside those assumptions,the finite
guarantee does not apply. Force data alone cannot generally separate an unknown
continuous area from the multiplicative stress-label factor.

There are 72 case/family/scenario combinations and 288 budget checks at 0%, 2%, 5% and 10%:
180 have disjoint prediction bands and 108 do not. All negative cases retain
explicit common-force witnesses. These are overlapping calculations on the same
18 published rows, not 288 specimen observations. The [discrimination table](stress-load-discrimination.csv)
and [summary](stress-load-summary.json) preserve the full denominator.

## Source meaning and physical transfer remain open

The source's fatigue-fit coordinates and existing criterion findings are not
changed or refitted. S-N agreement cannot provide the missing force/area
observable:common coordinate scaling leaves the nominal relative separation
algebra invariant. The two unreported specimen identities,outcomes and omission
reasons remain unknown. No physical interpretation is selected from fit quality.

The reviewed residual-stress section concerns Al-Li2195 contour/FEM results,
not a6061 coupon signed axial residual tensor after extraction. Its von Mises
plots do not supply a measured6061 mean-stress offset. No residual number,
Goodman correction,qualified material curve or blade-life law is transferred.

Resolving the inversion requires matched specimen IDs,calibrated Pmin/Pmax,
actual finished gauge dimensions,and the declared stress normalization and
test/temperature context. Those are evidence requirements,not authorization to
conduct a hardware test or a recommendation to apply the derived values as loads.

## Checks and preservation

The first capture and audit pass. The audit performs 3,528 independent Decimal80
numeric comparisons and 6,804 exact certificate predicates, including 648 pair
contacts and their ambiguity witnesses. The maximum Decimal reconstruction
difference is 2e-75 in the compared numerical units. Exact rational arithmetic
supports the written finite model;the derivation/source interpretation still
remain trusted and no independent formal checker is claimed.

Twelve T2 authored controls pass on Python 3.11 and 3.12; four exact capture/audit
replays pass. Five scoped result forgeries are rejected,two FND-01 envelopes
validate and three integrity forgeries are rejected. Native checks use the
original pinned3.12 runtime;the old native3.11 rounding failure is not waived.
The [verification receipt](coupon-stress-semantics-verification.json) binds the
checks and prior-file preservation. Source export/fresh installation remain
storage-gated. No new measurement,physical fatigue qualification,publication,
hardware or operating authority is introduced;the overall research goal stays active.
