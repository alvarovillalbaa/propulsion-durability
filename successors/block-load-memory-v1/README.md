# Load-step memory in delamination forecasts

Jensen, Carreras, Bak and Lindgaard report glass/epoxy double
cantilever beam tests with blocks of controlled energy release
rate. Their paper models elevated crack growth after a downward
load step using a transient that decays with cycles. Here an exact
finite taper tests whether the previous nominal load helps predict
reported crack coordinates across the two archived specimens.
[Dataset](https://data.mendeley.com/datasets/gj69dy4pcp/1) ·
[Paper](https://doi.org/10.1016/j.ijfatigue.2023.107595) ·
[Protocol](protocol.json)

One nonnegative steady rate per current load is shared across
all blocks with that load. The current load and elapsed cycles
determine the steady increment. A single additional coefficient
scales an early contribution that declines linearly to zero.
The matched controls use no early contribution, the same early
contribution on every block, or a contribution after an upward
load step. Each fit uses one entire specimen. The other specimen
supplies its first coordinate per block and the recorded loads.

For fixed transient coefficient the best steady rates are
the positive parts of scalar normal-equation solutions. Profiling
those rates leaves a convex quadratic spline. The first zero of
its piecewise-linear derivative gives the exact optimum under
nonnegative rates. An independent reader checks stationarity at
every active coefficient and reconstructs the prediction errors.

```sh
python3.12 -B run.py replay --freeze-sha256 "$(shasum -a 256 freeze.json | cut -d ' ' -f 1)"
```
