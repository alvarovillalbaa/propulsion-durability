# Exact blockwise minimax and rate certificates

For a row i in block b, fit a_i by beta_b+v_g*(N_i-Nfirst_b), with v_g>=0.
The intercept beta_b is independent in each block. A group g may contain one
block, all blocks of a record with equal nominal gamma, or such blocks from both
records. Some families also impose v_g<=v_h when nominal gamma_g<=gamma_h.
The complete model hierarchy is in the protocol; no power-law exponent or
material coefficient is assumed.

At uniform allowance E, eliminate the block intercept. For any source pair with
cycle difference d>0 and coordinate difference a, its group's rate satisfies

    (a-2E)/d <= v_g <= (a+2E)/d.

Conversely these pair inequalities imply that all intervals for beta_b overlap.
For any given rate, the interval is

    [max_i(a_i-v_g*(N_i-Nfirst_b))-E,
     min_i(a_i-v_g*(N_i-Nfirst_b))+E].

The carried midpoint is feasible whenever this interval is nonempty. Bounds are
exact for the printed source coordinates; their decimal representation is not a
measurement-error model.

Let L_g(E) be the maximum of zero and all lower pair constraints in group g;
let U_g(E) be its minimum upper pair constraint. For the reflexive transitive
rate order, define

    least_h(E) = max_{g<=h} L_g(E),
    greatest_g(E) = min_{h>=g} U_h(E).

Feasibility is equivalent to least_h<=U_h for every h. The least vector is
ordered and feasible, and the greatest vector is also ordered and feasible.
Every feasible vector is coordinatewise between them. Thus these two joint
witnesses attain every conditional marginal rate bound. They do not create an
independent parameter box.

A comparable lower pair p and upper pair q force

    E >= (a_p*d_q-a_q*d_p)/(2*(d_p+d_q)).

Nonnegative rate also forces E>=-a_q/2; always E>=0. The report carries one such
actual-source lower bound equal to the claimed optimum, plus complete feasible
rate/intercept vectors. This proves the continuous global minimax value without
requiring the independent auditor to reproduce the optimizer.

The primary optimizer first builds exact integer (N,1e-4 mm) convex hulls per
block. Every linear residual extremum lies on a hull vertex. All vertex pairs
therefore suffice for the eliminated-intercept constraints at every rate.
The lower constraints and negative upper constraints have finite piecewise
affine upper envelopes as E varies. An exact breakpoint sweep locates each
predecessor/upper-group crossing; the largest crossing is the optimum. The
auditor checks that each carried convex hull is source-supported, strictly
convex (or an extreme collinear segment) and contains every source point. It
then checks every scientific claim through full primal witnesses and source
dual supports, not through shared optimizer code.

The finite set of observed gamma values supports only a conditional ordered
response at those targets. No physical interpolation, continuity between blocks,
controller transient, latent crack state, calibration, between-sample error or
future response follows. Free intercepts deliberately relax cross-block
chronology: rejection is a necessary-family incompatibility under the declared
constant-target assumptions, while acceptance is only a relaxed fit. Differences
in minimum allowance quantify the cost of assumptions, not physical memory or
specimen variability. Two exposed repetitions are not an empirical population.
