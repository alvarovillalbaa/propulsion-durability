# A fixed high-cycle horizon transfers better on the centre readings

The predictive comparison uses the high-load cumulative crack
extensions of all three Figure 14a curves. It calibrates one
linearly decaying transient on the donor schedule, then transfers
it in accumulated high-cycle units or in nominal high-block
equivalents. Using the centre of each figure reading, high-cycle
transfer lowers the mean absolute error of the 100-cycle increments
in all three targets.
[Jensen et al. (2021), Figure 14a](https://doi.org/10.1016/j.compositesb.2021.109296) ·
[Frozen protocol](../../../../successors/delamination-history-clock-v1/protocol.json)

| Donor schedule | Target specimen | Constant rate MAE (mm) | High-cycle MAE (mm) | Block-equivalent MAE (mm) | High-cycle minus block-equivalent MAE with shared readings (mm) |
| --- | --- | ---: | ---: | ---: | ---: |
| CM-200 | CM-100 [a] | 0.275 | 0.238 | 0.303 | −0.065 to −0.036 |
| CM-200 | CM-100 [b] | 0.224 | 0.130 | 0.195 | −0.065 to −0.049 |
| CM-100 [a] and [b] | CM-200 | 0.204 | 0.171 | 0.383 | −0.219 to −0.009 |

The ranking holds for every simultaneous selection of target
ordinates in the reading boxes when the donor fits are held fixed.
The initial calculation let neighbouring increments use separate
values for their shared ordinate. That bound was −0.219 to +0.048 mm
on CM-200. The subsequent joint calculation assigns one value to
each ordinate and gives an attaining target trajectory for both
ends of the range.
[Joint reading sensitivity](../../../../successors/delamination-history-clock-joint-v1/README.md) ·
[Exact extremal trajectories](../../../../successors/delamination-history-clock-joint-v1/joint-results.json)

Both cross-schedule fits select a horizon of 400 high-load cycles
on the donor. Rescaling by block duration would use 200 cycles in
the CM-100 target and 800 in the CM-200 target. On separate
CM-100-to-CM-100 fits the chosen horizons are 600 and 300 cycles.
Those same-schedule controls give identical forecasts with the two
transfer rules. The signed endpoint errors for the fixed high-cycle
fits are −1.449, −0.838 and +1.143 mm at 700 cycles in the three
cross-schedule targets.
[Fit candidates, individual forecasts and exact bounds](../../../../successors/delamination-history-clock-v1/results/study.json)

## Source and arithmetic

The study digitizes the coloured vector paint from the published
figure at the first seven 100-cycle grid queries shared by all
specimens. The x query spans a 0.26-point strip and its y enclosure
includes 0.02 mm on each side. The CM-200 readings have the wider
paint envelopes. A 360-dpi crop confirms the 21 query enclosures
contain all 83 matching solid-colour pixel centres in their strips.

An independent audit reconstructs the paint envelopes by clipping
chords, checks 24 donor fits and reconstructs 105 increment
predictions. Forward and backward recurrences agree on all ten
joint extrema. The study compares three distinct specimens from one
published programme. High-load cycle count and low-load cycle count
change together with block length, and one specimen represents the
200-cycle schedule. The results apply to the published high-load
curves. The governing mechanism and transfer to other schedules
remain open.
[Source readings](../../../../successors/delamination-history-clock-v1/results/readings.json) ·
[Verification](delamination-history-clock-verification.json)
