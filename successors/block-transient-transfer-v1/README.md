# Transfer of early and late delamination rates between specimens

This comparison predicts later reported crack coordinates in a load block
from its first observed coordinate, with rates fitted in the other specimen.
The constant-rate baseline uses one rate for each nominal load. The
challenger allows the rate to change after 200 cycles, with 100 and 1,000
cycles as fixed sensitivities. Persistence gives a reference with zero
predicted growth. The fits use each source block with equal weight within
its load, and a nonnegative rate in every phase.

For elapsed cycles t and a fixed breakpoint h, predicted growth is
`r1*min(t,h) + r2*max(t-h,0)`. This is continuous at h. The primary
model comparison seeks a reduction in the mean of per-block absolute
errors in both transfer directions. Each scored prediction uses the recorded
load label, elapsed cycles and the single block-start coordinate. A short
training stratum that cannot determine the late rate uses the constant
rate in both phases.

Both source records come from the same published glass/epoxy experiment.
The source was already exposed to earlier analyses. Elapsed cycles start
at the first recorded row, and the method tests a predictive representation
of the recorded coordinate. [Protocol](protocol.json) ·
[Original measurements](https://data.mendeley.com/datasets/gj69dy4pcp/1)

Replay the frozen study with Python 3.11 or 3.12.

```sh
python3 -B run.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
