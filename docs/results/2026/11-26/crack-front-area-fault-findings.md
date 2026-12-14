# Seven optical positions preserve the projected-area bound

Seven fixed positions are necessary and sufficient to retain the
three-reading area precision under one unidentified corrupt report in
the frozen GFRP shape model. At 50 N·m, the selected seven positions
give a sharp width of **1,238.75 mm²**, within the intact three-reading
width of **1,339.72 mm²**. The layout covers all 448 injected cases
on eight reserved high-moment profiles. [GFRP archive](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

| Layout | Installed positions | Worst width with known loss (mm²) | Worst width with unidentified fault (mm²) | Archived unknown-fault coverage at 50 N·m |
|:---|---:|---:|---:|---:|
| Optimized for known loss | 5 | 1,247.01 | 2,169.41 | 320/320 |
| Optimized for unidentified fault | 7 | 1,029.32 | 1,238.75 | 448/448 |
| Equal-bin centers | 7 | 939.06 | 1,381.90 | 448/448 |

The selected transverse positions are 11, 32, 44, 72.5, 101, 113
and 134 mm on the 145 mm span, with at least 5 mm spacing. They
minimize the worst area width on the registered symmetric grid.
An exact quadratic lower bound rules out six sites over continuous
positions. Five sites can leave three survivors after two omissions,
and the intact width would require the same unique optimal triple
for every omission. Equal-bin placement reaches the target at eight
positions. If the bad location is already known, five are sufficient
and four cannot attain the intact width.

The sharp width applies to every continuous front in the fitted
shape tube with the stated reading errors, including arbitrary size
of the one unlocated corruption. The archive stress test uses modeled
offsets of ±1 and ±10 mm. Seven equal-bin centers cover every injected
high-moment case and still exceed the universal width. With the
selected seven positions, treating every report as valid covers
230 of the 448 injected high-moment cases.

The two 40 N·m folds retain three full profiles outside the fitted
tube, DEM_04 at cycle 475005 and DEM_03 at cycles 51010 and 150010.
Their archived areas are covered in the modeled fault cases. The
conditional width proof still requires full-front tube membership.
[Parent fit and compatibility records](../../../../successors/crack-front-area-v1/results/study.json)

The calculation concerns projected area over the observed span.
It leaves placement error, physical optical calibration, additional
specimens and component-level transfer unverified. [Experimental campaign](https://vbn.aau.dk/en/publications/benchmark-test-for-mode-i-fatigue-driven-delamination-in-composite/)

[Protocol](../../../../successors/crack-front-area-fault-v1/protocol.json) ·
[Exact results](../../../../successors/crack-front-area-fault-v1/results/study.json) ·
[Verification](crack-front-area-fault-verification.json)
