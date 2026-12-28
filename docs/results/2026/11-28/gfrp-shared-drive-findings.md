# Sharing a coupon energy coordinate across two 40 N·m demonstrators

With all five GFRP coupons, covering the three pre-edge growth
intervals in DEM_03 and DEM_04 at one energy coordinate requires
an axial allowance of **1.617812 mm per frame**. The exact
minimum is attained at **227.5 J/m²**. Giving each demonstrator
its own energy coordinate reduces the common frame allowance to
**0.874310 mm**. Requiring a shared coordinate therefore raises
the minimum allowance by **85.0%**.
[Carreras et al. experimental data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Coupon omitted | Shared energy (J/m²) | Shared-energy radius (mm) | Separate-energy radius (mm) |
|---|---:|---:|---:|
| All five retained | 227.500 | 1.617812 | 0.874310 |
| E 01 | 227.500 | 1.617812 | 0.874310 |
| E 04 | 227.500 | 1.617812 | 0.874310 |
| F 11 | 227.500 | 1.617812 | 1.230367, infimum |
| F 16 | 227.500 | 1.617812 | 0.874310 |
| F 17 | 238.400 | 2.329072, infimum | 1.723668, infimum |

The shared-energy witness with all coupons puts the maximum corrected
rate in the first interval of each demonstrator at **19.37 mm per
100,000 cycles**, the F 17 coupon's median at 227.5 J/m². The second
DEM_04 interval remains at **5.90–8.03 mm per 100,000 cycles**. At
this witness every corrected frame clears the reinforcement edge by
at least **1.699 mm** across the nominal 50–100 mm strip.

Omitting F 17 raises the shared infimum by **44.0%** and moves the
compatible coordinate. The last DEM_04 front touches the edge at
that exact bound. Strictly positive clearance is feasible with any
allowance above it. Each specimen uses its own set of offsets, and
the middle DEM_04 frame contributes the same offset to both of its
intervals. The interpolants keep the same 27 supported centers in
all six comparisons.

The independent audit reconstructed 9,093 rows from five front
files and 70,519 rows from five coupon tapes. It checked 5,460
coupon-pair cells across the six donor selections, including
the exclusion of smaller radii and strict attainment. A separate
replay reproduced the retained result byte for byte.
[Method](../../../../successors/gfrp-shared-drive-v1/README.md) ·
[Exact result](../../../../successors/gfrp-shared-drive-v1/results/study.json) ·
[Independent audit](../../../../successors/gfrp-shared-drive-v1/results/audit.json) ·
[Verification](gfrp-shared-drive-verification.json)

These results quantify how much fitted axial registration is
needed to reconcile archived plates with the coupon envelopes.
The benchmark uses laminates from wind energy. Actual image
registration, local fracture energy and transfer to rotating
components remain open.
[Experimental article](https://doi.org/10.1016/j.compositesb.2023.110529)
