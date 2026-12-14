# Does a common rate offset close the transfer gap?

The study compares two published glass/epoxy delamination records at
the same eight nominal loads. It keeps all 40 combinations of direction,
switch margin and ordered, convex, concave or affine rate shape. It
allows one multiplier and one signed offset across all loads. The target
record selects both coefficients, the alignments and a training-optimal
rate vector. The independently fitted target minimum serves as the
reference. [Glass/epoxy source data](https://data.mendeley.com/datasets/gj69dy4pcp/1) ·
[Formulation](../../../../successors/load-affine-transfer-v1/README.md)

The affine-in-load family supplies an algebraic control. Each accepted
independent vector has a positive slope in nominal load. Given two
such vectors, the ratio of their load slopes gives the multiplier and
their intercept difference after scaling gives the offset. This map
can reproduce the independent target rates exactly. For the other
shapes, the common map preserves the relative size of the rate
differences between loads, a stronger restriction.

## Results

The common offset lowers the optimal maximum coordinate error in all
40 comparisons by **0.026–0.871 mm** relative to a multiplier alone.
All ten affine-in-load cases reach their independent target optimum,
as the algebra predicts. The other 30 retain a positive penalty.

| Rate shape | Cases matching the target-only optimum | Remaining maximum-error penalty (mm) |
| --- | ---: | ---: |
| Ordered | 0 of 10 | 0.402870–1.519713 |
| Convex | 0 of 10 | 0.305813–1.380909 |
| Concave | 0 of 10 | 0.001452–0.005997 |
| Affine in load | 10 of 10 | 0 |

The displayed penalty endpoints are rounded outwards. The concave
penalties are smaller than the **0.05 mm crack-length resolution**
reported by the authors. This compares numerical scales. Calibration
would be needed to interpret those penalties as measurement differences.
[Published measurement method, section 3.4](https://vbn.aau.dk/ws/portalfiles/portal/536328443/1_s2.0_S0142112323000968_main.pdf)

## Verification

The independent audit checks 671,080 coordinate inequalities, 1,760
transitions and 1,775 dual supports across the two records and all roles.
All 40 selected witnesses have strictly positive multipliers. The
111 numerical basis proposals include 71 refusals. The retained
proposals record singular bases, pivot limits and exact feasibility
refusals alongside the 40 successful rational reconstructions.
[Basis receipts](../../../../successors/load-affine-transfer-v1/results/bases/)

The model remains an exposed-data comparison of reported crack position.
It carries the six absent block slots and the DEM02 fixture-wire stop.
Physical timing, calibrated metrology, transfer to further specimens
and fatigue life remain open.
[Exact study](../../../../successors/load-affine-transfer-v1/results/study.json) ·
[Independent audit](../../../../successors/load-affine-transfer-v1/results/audit.json) ·
[Verification](load-affine-transfer-verification.json)
