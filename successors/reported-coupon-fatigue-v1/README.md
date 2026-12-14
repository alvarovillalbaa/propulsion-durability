# Reported coupon coordinates, version 1

This additive AE05 study describes the 18 published flow-formed 6061 stress/cycle coordinates from NASA/TP-20260001601. It compares pooling orientation, a common slope with orientation offset, separate slopes and reversed regression response. It leaves the original synthetic prognostics and closed blade-cycle models unchanged.

Read the [source audit](source-audit.md), [rounded source tokens](data.json) and [protocol](protocol.json). Ten axial and eight circumferential rows are reported against twenty listed coupons. Two unreported outcomes and unique mechanical stress semantics remain unresolved. Row locators identify table positions, not independently verified laboratory specimens. Unstarred annotations are not new fracture verification.

This is exploratory reuse of an exposed published campaign, with no held-out confirmation, independent material replication, population interval or qualified allowable. Lower training residuals do not establish a physical orientation effect. Common rescaling checks are conditional on one shared multiplicative stress convention. Regression direction matters: inversion of a stress-response fit is distinct from OLS with log cycles as the response.

The first capture requires frozen source/protocol/code hashes. Standard library only; authored fixtures run before the single 18-row main capture. Replay establishes numerical repeatability. A separate checker uses Decimal80 design-matrix equations, independently of the Decimal60 centered-moment implementation. The long decimal output records arithmetic reproducibility, not measurement precision.

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=successors/reported-coupon-fatigue-v1 python3.12 -B -m unittest discover -s successors/reported-coupon-fatigue-v1/tests
# From this stage directory, with the recorded raw freeze SHA256:
PYTHONDONTWRITEBYTECODE=1 python3.12 -B study.py --capture --freeze-sha256 SHA256
PYTHONDONTWRITEBYTECODE=1 python3.12 -B study.py --check --freeze-sha256 SHA256
```

No curve is transferred to the [closed blade-cycle consumer](../closed-blade-cycles-v1/README.md). Qualified fatigue curve, Miner damage, remaining life, maintenance authorization and physical validation remain absent. A gitless source-export check remains subject to the workspace storage reserve; native replay does not replace that proof.
