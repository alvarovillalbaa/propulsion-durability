# A fixed spatial distortion leaves a GFRP front difference across the load transition

Even after allowing an arbitrary fixed axial distortion across both load phases, the minimum worst mismatch is **0.8295536 mm** on the 50–100 mm strip and **0.8135366 mm** on the 55–95 mm strip. The last paired 40 Nm observations and the first paired 60 Nm observations require these residuals. An equal-phase-fraction clock attains both bounds over the complete interpolated histories. Each matched instant has its own affine axial correction. [Exact certificates](../../../../successors/gfrp-front-stationary-bias-v1.1/results/study.json) · [Earlier shared clock](../12-03/gfrp-front-coupling-findings.md)

| Scope of fixed distortion | 50–100 mm minimum residual | 55–95 mm minimum residual |
| --- | ---: | ---: |
| One distortion for both phases | 0.8295536 mm, exact | 0.8135366 mm, exact |
| One distortion within 40 Nm | 0.30861–0.34764 mm | 0.30861–0.34582 mm |
| One distortion within 60 Nm | 0.4931045 mm, exact | 0.4931045 mm, exact |

The 40 Nm intervals use the fixed endpoints for the lower bound and an equal-phase-fraction witness for the upper bound. The decisive cross-phase pairs are DEM_03/DEM_04 cycles 475,010/475,005 and 490,366/490,578. Subtracting these paired comparisons eliminates any stationary axial profile. Their remaining variation constrains the fit for every continuous increasing clock that pins the phase endpoints. The samples bracket a load transition, so the result does not locate when within the gap the difference arose. [Method](../../../../successors/gfrp-front-stationary-bias-v1/README.md) · [Original study](https://doi.org/10.1016/j.compositesb.2023.110529)

To explain away the joint mismatch with bounded axial errors in the two processed histories would require an error halfwidth of **at least 0.41477679 mm per frame** on the wide strip or **0.40676831 mm** on the interior strip. These are necessary allowances under fixed transverse coordinates. The proof does not estimate actual camera uncertainty or show that an admissible perturbation of the original images attains those allowances. [Processed archive](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

The independent audit reopened all 29,048 archived rows, checked the exact dual supports and reconstructed the equal-phase witnesses at every transverse knot. The first audit stopped because its input roster included files outside DEM_03 and DEM_04. The corrected audit selected the declared specimens and reproduced the captured numerical outcome exactly. The study replayed byte for byte in a network-denied Gitless export. Physical calibration, sampling within the load transition and transfer to an independent fatigue law remain open. [Audit correction](../../../../successors/gfrp-front-stationary-bias-v1.1/README.md) · [Verification](gfrp-front-stationary-bias-verification.json)
