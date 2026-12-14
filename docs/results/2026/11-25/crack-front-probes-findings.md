# Three crack-front readings transfer across load schedules

Keeping a center reading and fitting two transverse positions reduced the
largest held-out miss of peak crack extension in both directions. From one
load step to two, the maximum fell from **3.917 to 0.816 mm**. In the opposite
direction it fell from **3.099 to 0.245 mm**. These are grouped retrospective
comparisons on the 24 previously admitted Appendix B fronts.
[Frozen method](../../../../successors/crack-front-probes-v1/README.md) ·
[Published coordinates](https://doi.org/10.17632/vbs8kbv9wt.2).

| Donor → held-out load schedule | Held-out fronts | Center only, max miss (mm) | Fixed three, max miss (mm) | Fitted three with center, max miss (mm) | Fitted free three, max miss (mm) |
| --- | ---: | ---: | ---: | ---: | ---: |
| One step → two steps | 16 | 13.222 | 3.917 | 0.816 | 4.081 |
| Two steps → one step | 8 | 10.358 | 3.099 | 0.245 | 0.082 |

The fixed layout uses 36.25, 72.5 and 108.75 mm in the 145 mm camera span.
The one-step fit with a required center uses 15, 20 and 72.5 mm, while
the two-step fit uses 20, 65 and 72.5 mm. Against the fixed layout,
the donor-fitted placement with center lowers misses in 21 of 24
snapshots and ties in three. Its donor maximum of 0.082 mm is exceeded
on nine of 16 two-step target fronts, by up to 0.735 mm. The reverse
transfer stays within its donor maximum of 0.410 mm at every snapshot.
The one-step donor without the center constraint picks 15, 20 and 25 mm
and misses the peak by 4.081 mm at 670,366 cycles in DEM_03.

On the full archive, the best grid layout with the center has maximum
miss 0.410 mm, at 20, 65 and 72.5 mm. The best free layout has maximum
miss 0.164 mm, at 15, 25 and 60 mm. Those are retrospective minima. The
coverage audit rules out improvement by any of the 496 center-constrained
layouts or 5,456 free layouts for each of the two donor groups and for
the complete archive. [Exact scores and six coverage certificates](../../../../successors/crack-front-probes-v1/results/study.json).

The study evaluates ideal point readings on processed optical fronts at
recorded checkpoints. The two load schedules also differ by specimen and
checkpoint sequence. Generalization to new specimens, transverse placement
error and measurement uncertainty remain unverified.
[Verification](crack-front-probes-verification.json).
