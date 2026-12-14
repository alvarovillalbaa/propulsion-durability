# The high-cycle clock keeps its advantage across the full reading boxes

For the transfer from CM-200 to CM-100 [a], the high-cycle clock has
lower increment mean absolute error for every coherent set of calibration
and target readings inside the registered Figure 14a boxes. The
rational certificate bounds high-cycle minus block-clock MAE above
by −0.0001430828 mm
per 100-cycle increment. The worst attainable corner from the previous
study gives an approximately −0.013238 mm lower bound on the continuous maximum.
The enclosure resolves the sign and leaves the exact maximum open.
[Exact bound and certificate](../../../../successors/delamination-donor-box-v1/results/study.json) ·
[Published Figure 14a](https://www.sciencedirect.com/science/article/pii/S1359836821006703).

The cover splits the donor box into 39 closed subboxes and encloses
all refits. It bounds 114 candidate horizons across the subboxes.
For 27 of these bounds, finding a sufficiently tight upper bound
required keeping successive target increments coupled by their shared
crack coordinate. The proof covers the original selection rule and
its ties, including an analytic exclusion for the 1,200-cycle horizon.
[Method and replay](../../../../successors/delamination-donor-box-v1/README.md).

The audit reproduces all 128 original donor corner selections. A second
target recurrence checks every terminal certificate that uses the joint
target solver. The direct nonnegative fitter verifies 5,376 score
comparisons for dropped horizons at terminal vertices and 4,992
comparisons between the 1,200- and 800-cycle fits.
[Verification](delamination-donor-box-verification.json).

The other two registered transfers have feasible reversals within
their reading boxes. These results describe the three published laminate
specimens under the fixed model. Experimental scatter, alternative
loading histories and component lifetime remain open.
[Earlier witnesses](delamination-donor-corners-findings.md).
