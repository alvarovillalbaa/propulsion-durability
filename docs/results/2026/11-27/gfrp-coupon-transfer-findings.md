# Whole-specimen transfer of GFRP coupon fatigue rates

Across five held-out coupon folds, the equal-specimen Paris-style
fit predicts **122 of 135** supported rates within a factor of two.
The rate-weighted fit reaches **120 of 135** and the same-bin
donor median reaches **118 of 135**. The rate-weighted fit has lower
mean absolute log error on specimens E 01 and F 17. Its largest
error is a factor of 5.18 on F 11, versus 4.22 for the equal-specimen
fit on that coupon. [Published data](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Donor method | Mean specimen MAE in log10 rate | Predictions within a factor of two |
| --- | ---: | ---: |
| Paris-style fit with equal specimen weight | 0.13971 | 122 / 135 |
| Paris-style fit weighted by rate | 0.14241 | 120 / 135 |
| Same-bin donor median | 0.14601 | 118 / 135 |

The cohort uses 27 common 5 J/m² bins, with centers from
167.5 to 307.5 J/m² and gaps where a specimen lacks sufficient
rows. The exact range of the four donors misses the held-out
median in **54 of 135** comparisons. In four bins a single
predicted rate cannot be within a factor of two of all five
specimen medians. Those energy intervals are 165–170, 170–175,
205–210 and 225–230 J/m². F 11 and F 17 define the observed
extremes in all four. At 170–175 J/m² the narrowest
multiplicative halfwidth is **2.428×**.

The input stage preserves 70,519 published rows, including
1,018 nonpositive rate estimates. All 135 matched specimen-bin
medians are positive. The analysis uses the paper's mode-I
energy conversion as given in the authors' script and a fixed
binning of the reported rates. It evaluates held-out specimens
independently of the paper's smoothed pooled fit.
[Experimental article](https://doi.org/10.1016/j.compositesb.2023.110529)

The first reader stopped on a trailing space after the final
delimiter. Revision 1.0.1 strips that space while reading,
preserves the source bytes and keeps the original capture
marker. The independent audit reconstructed every source bin and
validated the 405 predictions and ten weighted normal equations.
The five coupons form one archival benchmark. The pooled
differences are descriptive. Transfer to the reinforced
demonstrator and independent material batches remains open.
[Method and correction](../../../../successors/gfrp-coupon-transfer-v1.0.1/README.md) ·
[Detailed results](../../../../successors/gfrp-coupon-transfer-v1.0.1/results/study.json)
