# Include every frame's individual edge constraint

The first transverse comparison failed audit on a witness with
negative remaining edge clearance. The older radius solver used
paths between distinct frames. The conditions on a frame by itself
are equally necessary when its translated strip already reaches
beyond the reinforcement edge. [First result](../gfrp-transverse-robustness-v1/results/study.json) ·
[Audit failure](../gfrp-transverse-robustness-v1/results/audit-failure.json)

For signed clearance c and allowed axial magnitude R, any
correction x must satisfy both x ≥ −R and x ≤ c in the closed
problem. Their conjunction requires R ≥ −c. Include this
constant plane for every frame alongside the inherited pairwise
path planes. Strict attainment still requires x &lt; c. The
independent difference graph already includes the two-arc
cycle for these bounds.

The correction retains the previous protocol and applies to the
same data, frames, translations, coupon selections and constraints.
Use `python3.12 -B run_edge_corrected.py seal`, then `capture
--freeze-sha256 PIN`. Use `replay --freeze-sha256 PIN
--study-sha256 HASH` and `audit_edge_corrected.py` with both pins.
