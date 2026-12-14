# Refitting on donor reading limits can reverse the transfer ranking

All 16,512 donor corners were refitted with the original five
horizon candidates. On the centre readings of the target curves,
the clock in accumulated high-load cycles keeps a lower increment
MAE for every fit. When a single coherent set of target ordinates
can also vary inside its reading boxes, there are attaining
counterexamples in two of the three specimen transfers.
[Original Figure 14a readings](../../../../successors/delamination-history-clock-v1/results/readings.json) ·
[Jensen et al. (2021)](https://doi.org/10.1016/j.compositesb.2021.109296) ·
[Protocol](../../../../successors/delamination-donor-corners-v1/protocol.json)

The contrast is high-cycle minus block-equivalent MAE in millimetres
per 100-cycle increment. Positive values favor block equivalents.

| Donor schedule | Target | Donor corners | Target centre range (mm) | Joint target range (mm) |
| --- | --- | ---: | ---: | ---: |
| CM-200 | CM-100 [a] | 128 | −0.2384 to −0.0223 | −0.2410 to −0.0132 |
| CM-200 | CM-100 [b] | 128 | −0.2270 to −0.0042 | −0.2410 to +0.0205 |
| CM-100 [a] and [b] | CM-200 | 16,384 | −0.2262 to −0.0708 | −0.2568 to +0.0146 |

Both positive witnesses choose a 600-cycle donor horizon. The
earlier centre-donor fits chose 400 cycles in both directions.
Recalibrating the horizon can therefore change the result in
concert with the target readings. Every witness uses one value
for each cumulative crack coordinate, and the reading intervals
keep the coordinates strictly increasing.
[Attaining corners, horizons and target trajectories](../../../../successors/delamination-donor-corners-v1.0.1/results/study.json)

The extrema are sharp for the tested donor corners and continuous
target boxes. A positive witness also refutes uniform preference
over the full donor boxes. The negative range for CM-100 [a]
covers all donor corners, with the interiors awaiting a separate
bound. The three curves come from one published programme and
the envelopes represent figure readings. Transfer to new schedules
and the physical source of load memory remain open.

The scan checks 82,560 nonnegative fits. It reproduces the two
centre-donor fits and all three fixed-donor target ranges. The
extremal corners are also refitted with the earlier solver. The
first full rational execution was stopped during the target search.
The execution successor completed all registered combinations with
exact integer scaling and reproduced the same bytes in two Python
runtimes and in an export with networking disabled. The six target
witnesses were independently checked with the rational solver.
[Exact execution successor](../../../../successors/delamination-donor-corners-v1.0.1/README.md) ·
[Interruption](../../../../successors/delamination-donor-corners-v1/results/reference-interruption.json) ·
[Verification](delamination-donor-corners-verification.json)
