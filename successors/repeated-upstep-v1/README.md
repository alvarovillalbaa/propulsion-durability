# External repeated-upstep check for delamination forecasts

The preceding model uses the previous nominal load, current load and
elapsed block cycles to forecast a crack extension. Every repeated
L-to-H transition in one specimen at the same elapsed cycle must
therefore predict the same extension. Jensen et al. published
cycle-mix tests at two load levels with different numbers of cycles
per block. Their Figures 12a and 16a plot each high-load block from
zero extension at its start. Use the plotted vector polylines to test
the repeated-transition equality on these additional sequences.
[Source paper](https://doi.org/10.1016/j.compositesb.2021.109296) ·
[Protocol](protocol.json) · [Earlier forecast](../block-load-memory-v1/README.md)

At one common query, each plotted curve yields a possible extension
interval under a declared reading allowance. A common prediction
can miss all these intervals by at most d only if all the intervals
expanded by d intersect. Consequently, the minimum worst error
equals half the positive gap between their highest lower endpoint
and lowest upper endpoint. This also gives an attaining common
prediction. Removing block 1 checks the effect in later blocks.
Using the red traces repeated in the second panel tests consistency
between renderings.

Replay with Python 3.11 or 3.12 and the installed Poppler
`pdftocairo` command. The capture records the paper and figure
coordinates with SHA-256. Replay checks the same vector curves and
offers a separate arithmetic audit with no PDF renderer.

```sh
python3 -B study.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
