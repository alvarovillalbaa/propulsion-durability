# A single crack-extension reading misses the leading front

Across 24 published GFRP crack-front profiles, the leading position
lies up to **13.222 mm** ahead of the center reading and up to
**5.785 mm** ahead of the width-weighted mean. Reusing the previous
profile and translating it to the current center lowers spatial
error in **17 of 21** consecutive snapshots. The 145 mm analysis
span is shared by all files. [Published coordinate data](https://data.mendeley.com/datasets/vbs8kbv9wt/2).

| Scalar description | Median discrepancy (mm) | Largest discrepancy (mm) |
| --- | ---: | ---: |
| Leading position minus center reading | 3.494 | 13.222 |
| Leading position minus width mean | 2.768 | 5.785 |
| Leading position minus highest of three fixed readings | 0.858 | 3.917 |
| Smallest possible maximum error of any constant | 2.840 | 6.652 |

At cycle 475,010 in DEM_03, the leading extension is 37.054 mm and
the center reads 23.832 mm. The best constant for maximum error
is halfway between the leading and trailing extensions. Even with
the complete profile available for selecting that constant, the
maximum error is 6.652 mm.

| Profile comparison | Lower width-MAE with transferred shape | Mean width-MAE, constant (mm) | Mean width-MAE, transferred shape (mm) |
| --- | ---: | ---: | ---: |
| Previous snapshot in the same demonstrator | 17 / 21 | 3.165 | 2.026 |
| Corresponding checkpoint in DEM_03 or DEM_04 | 10 / 16 | 3.144 | 1.626 |

Both reconstruction methods use the target midpoint. The biggest
increase in spatial error occurs in DEM_03 from cycles 490,366 to
550,366, where a flat front scores 1.322 mm and the translated
profile scores 3.916 mm. Between the two nominal repeat schedules,
matched checkpoints differ by at most 1,005 actual cycles.
[All snapshot metrics and paired error bounds](../../../../successors/benchmark-crack-front-v1/results/study.json) ·
[Article and comparison stages](https://www.sciencedirect.com/science/article/pii/S135983682300032X).

Both decoders matched all 43,640 source coordinate rows. The audit
reintegrated 262,648 error segments and retained every snapshot
and comparison. The downloaded files match the publisher hashes.
The results apply to the processed optical fronts along the
registered camera span. Specimen labels refer to the Appendix B
records in dataset 10.17632/vbs8kbv9wt.2. Optical metrology, evolution between
checkpoints and transfer to other laminates remain open.
[Method and replay](../../../../successors/benchmark-crack-front-v1/README.md) ·
[Verification](benchmark-crack-front-verification.json).
