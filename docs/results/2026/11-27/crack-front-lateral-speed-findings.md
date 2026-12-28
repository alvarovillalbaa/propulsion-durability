# Minimum lateral rate for the archived GFRP contrast history

For the eight DEM_02 images of the 50 N·m wind-energy laminate, the
minimum total lateral variation allowing constant axial bow lies in
**(1.8739345315, 1.8739345326] mm**. The corresponding minimum peak
lateral rate lies in **(0.7495738126, 0.7495738131] mm per 100 fatigue
cycles**. The lower bounds allow arbitrary direction changes. One
decreasing trajectory attains both upper bounds, so the same enclosures
apply to the earlier 2 mm and 10 mm travel budgets. Endpoints are
rounded outward. [Published benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Frozen method](../../../../successors/crack-front-lateral-speed-v1/README.md)

The contrast must rise from cycle 452 to 682 by at least **2.85464 mm²**
over the full independent ±5 mm shift box. The valley pivot must therefore
occur at or before cycle 452. If the displacement between 682 and 932
is at or below the lower endpoint, that pair must fall even with its best
lateral shift. A rise followed by a fall rules out every valley with
constant bow. This provides a lower bound both on the total variation
and on the peak local rate over the 250-cycle gap.

The attaining path holds a +5 mm shift through cycle 682, moves linearly
to approximately +3.1260654675 mm by cycle 932, and remains there through
cycle 310,002. With zero axial bow adjustment, the contrast decreases to
cycle 452 and increases thereafter. The witness refines the earlier
2 mm path whose local rate was 0.8 mm per 100 cycles. The captured
variation enclosure is about 9.31 × 10⁻¹⁰ mm wide.
[Exact pair bounds and complete path](../../../../successors/crack-front-lateral-speed-v1/results/study.json) ·
[Previous variable-rate study](crack-front-monotone-lateral-findings.md)

The audit rebuilt the 14,592 source coordinate rows, verified both
directions for each pair domain and checked all eight witness contrasts.
The calculated threshold concerns the registration model. Measuring
actual lateral movement between the two frames and testing transfer to
another specimen remain open. [Verification](crack-front-lateral-speed-verification.json)
