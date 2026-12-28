# Peak intervals with one unidentified corrupt reading

Use the frozen directional fits and sparse layouts for the measured GFRP
fronts. An unidentified corrupt reading changes which observations can
constrain the true front. Take the union over all compatible explanations
with one omitted reading, and keep any internal gaps.
[Published GFRP benchmark](https://data.mendeley.com/datasets/vbs8kbv9wt/2)

Two explanations always agree on the reported values at the positions
they both trust. Their peaks can differ by at most the known-two-erasure
width on these positions. Conversely, take the shared positions from a
worst two-erasure geometry and construct a low and high compatible front.
Use common flat reports there, and take the two remaining reports from
the opposite explanations. The resulting single report is compatible with
both fronts and attains the known-two-erasure width. The witness records
the piecewise-linear raw and trend values, including the peak between or
beyond shared probes.

Compare the two seven-position layouts and the eleven-position layout
from the predecessor. The archive evaluation compares trusting all
readings, omitting the known faulty location and considering every plausible
location. The independent audit verifies the witness slopes, error bounds,
union endpoints and source peak coverage by direct subset enumeration.

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-pin>
python3.12 -B audit.py
```

[Protocol](protocol.json) · [Findings](../../docs/results/2026/11-25/crack-front-corrupt-findings.md) · [Verification](../../docs/results/2026/11-25/crack-front-corrupt-verification.json)
