# The three-point result survives modeled placement error

At a modeled transverse displacement of up to **±2.5 mm per site**, keeping
the center and using the nominal donor-fitted layout reduced the worst
held-out miss from **4.488 to 0.980 mm** and from **3.752 to 0.489 mm**
in the two transfer directions. Refitting for that displacement radius
selected the same coordinates in both directions. The primary criterion
of strictly improving the nominal fit in both directions was unmet.
[Frozen method](../../../../successors/crack-front-placement-v1/README.md) ·
[Published coordinates](https://doi.org/10.17632/vbs8kbv9wt.2).

| Allowed offset per site (mm) | One step → two, fixed | One step → two, nominal | One step → two, robust | Two steps → one, fixed | Two steps → one, nominal | Two steps → one, robust |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 3.917 | 0.816 | 0.816 | 3.099 | 0.245 | 0.245 |
| ±1 | 4.162 | 0.852 | 0.852 | 3.344 | 0.326 | 0.326 |
| ±2.5 | 4.488 | 0.980 | 0.980 | 3.752 | 0.489 | 0.489 |
| ±5 | 4.978 | 1.224 | 1.224 | 4.323 | 0.734 | 0.571 |

Table values are the largest held-out under-readings of the reference peak
in mm, including all continuous displacements in each interval. Each
checkpoint can choose its worst displacement. The refits used 31 candidate
sites, yielding 435 layouts with a required nominal center. At ±5 mm the
two-step donor fit moved the left site from 20 to 15 mm and retained the
sites at 65 and 72.5 mm. Its held-out worst miss fell from 0.734 to 0.571 mm
and moved to a different checkpoint. The one-step donor retained 15, 20
and 72.5 mm at every radius.

Using one common lateral displacement gave the same group maxima in all
table cells. Independent displacements gave strictly larger misses on five
of 72 matched snapshot/arm rows at ±2.5 mm and 13 of 72 at ±5 mm. The largest
additional miss was 0.191 mm at ±5 mm. If the readings can also under-report
extension by a stated bound of 0.1 mm, the two primary fitted maxima rise
to 1.080 and 0.589 mm against the same reference peaks.
[Exact scores, coordinates and attaining offsets](../../../../successors/crack-front-placement-v1/results/study.json).

The modeled offsets and readout error are sensitivity inputs on 24 optical
profiles from three demonstrators. Actual camera and placement uncertainty,
new specimens and the evolution between checkpoints remain unverified.
[Verification](crack-front-placement-verification.json).
