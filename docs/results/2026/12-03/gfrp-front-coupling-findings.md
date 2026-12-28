# One shared clock attains the endpoint bound in both GFRP fatigue phases

On the 50–100 mm strip at 60 Nm, a continuous, strictly increasing
pairing between DEM_03 and DEM_04 attains a minimum worst axial residual
of **1.28408 mm**. The first pair in the phase already requires that
residual. Reaching it over both histories requires a minimum reciprocal
clock-rate factor of **1.02864184**. The normalized slope can stay within
0.97215568–1.02864184. With equal phase fractions throughout, the
minimum is 1.31515 mm. The shared clock reduces it by 2.36%.
[Carreras et al.](https://doi.org/10.1016/j.compositesb.2023.110529) · [Data v2](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Load | Transverse strip | Minimum worst axial residual, mm | Minimum reciprocal rate factor |
| --- | --- | ---: | ---: |
| 40 Nm | 50–100 mm | 0.50447 | 1 |
| 40 Nm | 55–95 mm | 0.50447 | 1 |
| 60 Nm | 50–100 mm | 1.28408 | 1.02864184 |
| 60 Nm | 55–95 mm | 1.19102 | 1 |

Each phase clock runs from its first to its last archived observation.
At 60 Nm on the wider strip, the third DEM_03 profile at cycle 600,366
sets the required rate factor. In the attaining pairing it matches
DEM_04 at about cycle 602,527, an offset of about 1,949 cycles after
subtracting the phase start of each specimen. The other three cases
attain their minima at equal fractions of the recorded phase.
[Frozen method](../../../../successors/gfrp-front-coupling-v1/README.md)

This comparison extends the earlier directional fits to every
interpolated instant with a single reversible clock map and continuous
affine registration. It uses the 16 publisher-processed front
profiles. Physical timing between photographs, measurement error in
the optical registration and transfer to an independent fatigue law
remain open.
[Earlier directional fits](gfrp-front-retiming-findings.md)

The audit reopened 29,048 archived rows, checked 48 reused interval
optima, 70 new boundary extrema and 72 independent route decisions.
The result replayed byte for byte with Python 3.11 in a network-denied
Gitless export. The separate synthetic pilot, main and policy outcomes
replayed with Python 3.12. Their older cross-interpreter numeric check
stopped at the first discrepancy on Python 3.11, a pilot stored-energy
value outside the frozen tolerance.
[Exact certificates](../../../../successors/gfrp-front-coupling-v1/results/study.json) · [Verification](gfrp-front-coupling-verification.json)
