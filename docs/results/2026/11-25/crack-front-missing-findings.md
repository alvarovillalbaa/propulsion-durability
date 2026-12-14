# Seven readings tolerate one loss and eleven tolerate two

On the 145 mm observed span of the GFRP fronts, the 40 to 50 N·m
directional fit gives a sharp peak-interval width of **7.848 mm** with
three intact readings. With at least 5 mm between installed positions,
the least counts that recover that width are **seven** for any one missing
reading and **eleven** for any two. Both optimized layouts cover the
archived peak in all eight high-moment profiles under every allowed
omission and ±0.25 mm axial reading error.
[Published fronts](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Frozen protocol](../../../../successors/crack-front-missing-v1/protocol.json)

| Installed positions | Missing readings | Best guaranteed width (mm) | Intact-optimal spacing under the same loss (mm) |
| ---: | ---: | ---: | ---: |
| 3 | 0 | 7.848 | 7.848 |
| 6 | 1 | 8.036 | 11.400 |
| 7 | 1 | 7.848 | 10.112 |
| 8 | 1 | 6.623 | 9.146 |
| 10 | 2 | 8.036 | 11.565 |
| 11 | 2 | 7.848 | 10.730 |
| 12 | 2 | 6.764 | 10.034 |

The seven-position layout covers all **56** high-moment profile and
omission combinations. The eleven-position layout covers all **440**.
The two 40 N·m repeat directions also need seven and eleven positions to
recover their own intact widths. Their winning layouts cover all archived
peaks under the same errors and omissions, while three low-moment complete
profiles still exceed the donor-fitted shape tube. Peak inclusion therefore
does not establish compatibility of the full profile.
[All layouts, loss patterns and profile summaries](../../../../successors/crack-front-missing-v1/results/study.json)

## Why additional positions are needed

Losing a reading can move the first or last surviving position inward or
merge neighboring gaps. The largest such distance in the directed slope
metric controls the guarantee. With six positions and one loss, or ten
positions and two losses, the spacing requirement adds 5 mm to the
effective span in the lower bound. In the high-moment fold this raises
the sharp width by 0.188 mm. The layouts account for that spacing before
any readings are lost.

The solver certifies a radius lower bound from a tight cycle of placement
inequalities and supplies positions that attain it. A separate edge-to-gap
argument gives the same exact minimum in all 42 designs. An independent
cone-intersection calculation reconstructs every reserved frame and
omission score, including the intact baseline. The study uses exact
transverse positions on processed optical curves and enumerates known
missing readings. Actual placement error, failure modes with corrupt
readings, independent specimens and component service remain open.
[Directional predecessor](crack-front-directional-verification.json) ·
[Verification](crack-front-missing-verification.json)
