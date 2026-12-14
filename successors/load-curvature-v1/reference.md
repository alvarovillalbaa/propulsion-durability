# Nominal-load curvature and a published comparator

Keep the [continuous piecewise-rate model](../continuous-growth-v1/reference.md) and the [trimmed switch gaps](../switch-margin-v1/reference.md). The same nonnegative, ordered block rates apply at the same nominal load within each declared sharing scope. Each rate is constant within its assigned block. The objective is the smallest maximum absolute coordinate residual on the reported clock. The two individual cases, the independent-rate pool and the shared-rate pool use the same original observations.

## Curvature on the observed load grid

For adjacent nominal loads g0 < g1 < g2 with rates v0,v1,v2, convexity requires

    (v1−v0)/(g1−g0) ≤ (v2−v1)/(g2−g1).

The normalized row has coefficients −(g2−g1)/(g2−g0), 1 and −(g1−g0)/(g2−g0), with upper bound zero. Reversing the sign gives concavity. Both constraints give an affine law on the load interval. Adjacent slope order is necessary and sufficient for the existence of a convex or concave piecewise-linear interpolant through the fitted knots. Any continuous convex or concave curve through these knots must satisfy the same inequalities. With independent specimen rates, each specimen has its own curve with the same required shape.

The new constraints are linear at each of the five fixed margins. Nonnegative rates, the original corridors and continuity, and load-order constraints are kept. A floating or Decimal tableau proposes a basis. Rational reconstruction checks the entire reduced model. An exact feasible profile and a nonnegative dual support with matching objectives prove the minimum error. The audit verifies the shape from raw secant slopes and every original coordinate using the profile, so the prior hull reduction only accelerates the search. For the independent pool, the optimum is the larger individual error; combining two individually feasible histories at that error attains it.

At fixed moment ratio, a power law K g^p with K>0 and p>0 is a special case of these shape classes. It is convex for p>1, concave for 0<p<1 and affine at p=1. A lower bound for the best shape-constrained model also lower-bounds the achievable fit of its corresponding power-law subfamily. It does not refit or evaluate the publisher's interaction model.

## Published constant-amplitude law

The version-of-record text in Section 3.6 reports A=0.0727 mm/cycle and p=5.13 for its constant-G Paris fit. Sections 3.5 and 4.1 and the caption of Fig. 14 give the moment ratio R=0.2 and the nominal maximum energy release rate normalized by plateau toughness. We substitute the nominal target g into the article's Eq. (11) literally, giving the rate 1000 A [g(1−R)]^p in mm per 1,000 reported cycles. This applies its rounded coefficients to the observed DEM clock with movable but trimmed switches and free record intercepts. The reported stopping wire in DEM02 remains a censoring event. The analysis uses the archived dataset and the publisher text for the formula; it compares a different error metric and timing model from the article's simulation. [Jensen et al., version of record, Sections 3.5–3.6 and 4.1](https://vbn.aau.dk/files/536328443/1_s2.0_S0142112323000968_main.pdf) · [Dataset](https://doi.org/10.17632/GJ69DY4PCP.1)

For fixed rates, subtract the rate times the within-block time from each observation. Let L_i be the maximum and U_i the minimum of these shifted observations in block i. At error E the feasible initial coordinate lies in [L_i−E,U_i+E]. A bridge constrains the increment between successive initial coordinates to an interval [a_i,b_i]. Its bounds include the exact duration within the first block and the two extreme trimmed-gap combinations. Any feasible chain requires the following for all pairs i≤j, including the same-block case.

    2E ≥ L_j−U_i−sum_{k=i..j−1} b_k
    2E ≥ L_i−U_j+sum_{k=i..j−1} a_k.

These inequalities are also sufficient. Propagate reachable intervals by adding the bridge interval, then intersecting with each next observation interval. At each node the lower bounds are earlier L terms plus cumulative lower increments, and the upper bounds are earlier U terms plus cumulative upper increments. Comparing two such terms uses the corresponding pair inequality and a nonnegative width for every remaining increment. The optimum is half the largest nonnegative right side. The study retains a binding source pair. The audit independently propagates the interval chain at the stated optimum and checks that the binding pair excludes any smaller error.

The powers are enclosed on a dyadic grid by comparing a candidate raised to 100 with the rational base raised to 513. At the midpoint rates the error above is exact. Holding the initial coordinate and switch schedule fixed, a uniform rate change of at most d changes every predicted coordinate by at most d times the observed time span in thousands of cycles. This works in both directions because the timing domain is identical. The same bound therefore encloses the error for the literal published coefficients, with no uncertainty allowance for their empirical estimation or rounding.

These are retrospective compatibility comparisons on the registered grid. They retain the six absent blocks, signed coordinates and the original distinction between a fixture stop and a specimen failure. They identify neither true transition times, instantaneous physical rates, a trend beyond the load grid, a new fatigue law nor life in service.
