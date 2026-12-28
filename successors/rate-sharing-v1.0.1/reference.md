# How much fitted rate variation does sharing require?

Use the [accepted switch-margin model](../switch-margin-v1/reference.md)
at five fixed margins, from the closed reported gaps through midpoint
switches. Each specimen has a nonnegative fitted rate at each of the
eight nominal load levels. Rates retain their within-specimen order.
The source model stores rates in mm per 1,000 reported cycles.

Let `E` be the uniform coordinate allowance in mm. Let `D` be the
largest allowed absolute gap between fitted rates of the two records
at the same nominal load, in mm per 1,000 reported cycles.
For each load `g` the only new rows are

```text
-D <= v_1(g) - v_2(g) <= D .
```

At a fixed switch margin, the existing two linear bridge bounds
still describe each continuous fit across its own gap. The observation
corridors and the within-record load order are linear. Thus the
minimum allowance `E(D)` is convex and nonincreasing. Mixing any two
primal vectors stays feasible at the mixed cap. At each mixed bridge
the two rates and the actual gap increment determine a switch satisfying
the same margin. Equal rates permit the midpoint.

At `D=0`, the identical ordered load grid in both records makes this
the parent shared-rate model. The accepted separate-rate parent gives
the global lower floor when the gap constraints are relaxed. Minimize
`D` with `E` bounded above by that exact floor to find the first cap
that reaches it. This supplies the right endpoint of the changing
frontier and an attained witness for every larger cap.

## Proving every segment

For two feasible frontier coordinates `(D_l,E_l)` and `(D_r,E_r)`,
solve the weighted sum `min E + lambda D` at
`lambda=(E_l-E_r)/(D_r-D_l)>0`. If the weighted optimum equals the
shared value of the two endpoints, its exact dual lower bound proves
the chord everywhere. Convex interpolation of the two primal profiles
attains that lower bound at each cap on the chord. If the optimum is
strictly lower, the new point is between the endpoint caps, since
slopes of the convex frontier are nondecreasing. Split there and repeat.
This parametric search follows the bicriteria approach of
[Aneja and Nair](https://doi.org/10.1287/mnsc.25.1.73).

Proposals use a bounded tableau and are accepted only after rational
primal and dual reconstruction. Independent auditing rebuilds the
support rows from literal source data, checks every retained profile
against all observations, verifies actual trimmed switch positions
and tests that the exact certified segments cover the complete
interval up to the constant tail. The proof of the frontier is the
cover, all feasible endpoints and exact dual supports. It does not
require trusting floating proposals or interval widths.

The inverse half-penalty cap is the smallest `D` bringing `E(D)`
to the midpoint between the two parent endpoint allowances. A positive
value measures the cost of sharing fitted rates at the chosen switch
margin. These are mathematical fit allowances in the reported clock.
The two records and nominal loads do not establish actual rate
variation, a material mechanism, fatigue life or hardware limits.
