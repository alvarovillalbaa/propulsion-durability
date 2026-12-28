# Continuous reading bounds for CM-200 to CM-100 [a]

The [previous study](../delamination-donor-corners-v1.0.1/README.md) tested
all donor corners and continuous target readings. This successor asks whether
the negative upper contrast for CM-200 to CM-100 [a] holds after refitting
at any point inside the donor box. The earlier positive witnesses for the
other two transfers already refute uniform preference in those cases.
This study retains the five horizons, the 100-cycle grid, the nonnegative
increment regression, and the shortest-horizon tie rule.

## Covering the donor and target boxes

Each donor subdivision has overlapping endpoints at its split. The initial
box is enlarged outward by less than 10⁻⁹ mm per coordinate at each end.
The two ordinary least-squares coefficients are affine in the donor
ordinates. The certificate checks both remain positive for every horizon
through 800 cycles over the enlarged box. The longest horizon has the same
unconstrained span as the 800-cycle horizon. Its constrained fit can never
improve on the feasible 800-cycle least-squares fit, which has priority on a tie.

With the steady column projected out, the remaining explained sum of squares
equals the squared covariance with the transient column divided by its
centered squared norm. Both covariances under comparison are positive. The
certificate compares the normalized covariances using rational enclosures
of the inverse norms. A strictly positive lower bound on a score difference
removes the inferior horizon for the entire subbox. Other candidates remain
eligible even if some ordinates would select a different horizon.

For a given eligible horizon let `e` and `b` be the two forecast increments.
The high-cycle prediction is at least as large as the block prediction here.
Write `D = e - b`, `S = e + b` and `z` for the observed increment. Then
`|e-z| - |b-z| = max(-D, min(D, S-2z))`. Over a donor subbox, bound `D`
between `L` and `U` and bound `S` above by `M`. The paired loss at every
target increment is at most `max(-L, min(U, M-2z))`. This function equals
`(U-L)/2 + |(M+L)/2-z| - |(M-U)/2-z|`. The inherited target recurrence
therefore maximizes the envelope over one coherent target curve. For cells
closed by a marginal bound, evaluating each monotone term at the smallest
allowed increment already suffices.

The target recurrence is exact for each envelope. A score on the envelope
can combine several extreme forecasts inside a donor subbox, so the
result is an upper bound on the continuous maximum. The prior attaining
corner provides a lower bound. Positive witnesses, if found, must use one
feasible donor and target curve and the original selection rule.

## Replay

Run the focused tests and replay from this directory. Obtain the protocol
digest from the [owner receipt](../../docs/results/2026/11-25/delamination-donor-box-verification.json).

```sh
python3.12 -B -m unittest discover -s tests
python3.12 -B run.py replay --freeze-sha256 <recorded-freeze-sha256>
```

The [source](https://www.sciencedirect.com/science/article/pii/S1359836821006703)
is Jensen et al. (2021), Figure 14a, published under CC BY 4.0. The boxes
describe readings of the plotted glass-fibre laminate specimen curves. The
model compares forecasts for these specimens with fixed cycle coordinates.
The result provides a numerical reading sensitivity for this particular
transfer. Population transfer and physical applicability require new evidence.
