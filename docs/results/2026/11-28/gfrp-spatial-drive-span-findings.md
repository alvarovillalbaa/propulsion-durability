# The full coupon rate range cannot cover early DEM_02 growth

Allowing each position on the crack front to select a different
supported coupon energy expands the admitted growth-rate range to
**0.770–44.830 mm per 100,000 cycles**. All three early 50 N·m intervals
still exceed that range's width, even with arbitrary axial affine
registration, independent transverse shifts of ±5 mm and a 25 µm
axial reading allowance per frame.
[Published measurements](https://data.mendeley.com/datasets/vbs8kbv9wt/2) ·
[Previous affine alignment study](gfrp-affine-registration-findings.md)

The coupon rate projection is connected. Its lowest rate is attained
at 172.5 J/m² and its highest at 297.5 J/m². The two supported energy
ranges are 167.5–172.5 and 187.5–307.5 J/m². Their rate projections
overlap, so the calculation retains the 15 J/m² gap in energy and
admits the entire rate range.

| DEM_02 cycle interval | Certified minimum rate width after 25 µm reading allowance (mm per 100,000 cycles) | Lower bound on required reading allowance with independent shifts (µm per frame) | Exact minimum reading allowance at nominal alignment (µm per frame) |
| --- | ---: | ---: | ---: |
| 163–452 | 103.719 | 68.103 | 197.240 |
| 452–682 | 44.955 | 25.515 | 111.652 |
| 682–932 | 44.289 | 25.143 | 157.444 |

The lower bounds are rounded down. The nominal values in the last
column are rounded to three decimals and come from exact attaining
fits. The exact nominal allowances also give upper bounds on the
smallest allowance over all independent shifts. The second and
third certificates exceed the 25 µm stress input by less than 1 µm
per image. The first interval retains a larger margin.

The fourth 50 N·m interval and the three 40 N·m pre-edge controls have
a zero minimum reading allowance at nominal alignment. Their corrected
widths fit even a single coupon band at 307.5 J/m² when each pair can
choose its own affine correction. The same frame corrections across
consecutive intervals and the reinforcement edge are further
conditions on a specimen-level fit.

The independent audit rebuilt the projection from 52 original
rate intervals, checked 8,588 nominal knot values and verified all
ten rectangles covering the three independent shift boxes. The
recorded coupon rates and the authored registration ranges delimit
this result. Direct measurements of camera error, local fracture
energy and rotating-component growth remain open.
[Benchmark article](https://vbn.aau.dk/en/publications/benchmark-test-for-mode-i-fatigue-driven-delamination-in-gfrp-com/)

[Method](../../../../successors/gfrp-spatial-drive-span-v1/README.md) ·
[Exact results](../../../../successors/gfrp-spatial-drive-span-v1/results/study.json) ·
[Verification](gfrp-spatial-drive-span-verification.json)
