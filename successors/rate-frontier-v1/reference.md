# Exact coordinate-adjustment versus growth-cap tradeoffs

Last updated: 2026-11-20

Reuse the [parent coordinate-order source and retrospective boundary](../coordinate-order-v1/reference.md).
Attribution:Jensen,Carreras,Bak,Lindgaard(2023),Mendeley Data v1,
[DOI10.17632/gj69dy4pcp.1](https://doi.org/10.17632/gj69dy4pcp.1),
[CCBY4.0](https://creativecommons.org/licenses/by/4.0/). New paths and bounds
are derived modifications without endorsement. No paper,raw image,physical
serial,absolute origin,loading/geometry or calibration claim is added.

The model requires a signed latent coordinate z,nondecreasing in printed
cycle count N,with0<=z_j-z_i<=v*(N_j-N_i) and uniform |z_i-y_i|<=e.
Rate cap v>=0 is an authored assumption. It is not a physical material rate,
instantaneous source derivative,a fatigue law or an operating limit.
The general isotonic minimax/violating-pair context was inspected in
[Stout2018,section2](https://web.eecs.umich.edu/~qstout/pap/LinfinityIsoReg.pdf).
The bounded-rate formula and finite-parameter certificates below are derived
directly here;no new general regression theorem or physical growth law is claimed.

## Pair lower bounds and a full attaining path

Every ordered pair gives y_i-y_j<=2e from monotonicity,and
y_j-y_i-v*(N_j-N_i)<=2e from the rate cap. Therefore

```
e*(v)=1/2 max(0,max_i<j(y_i-y_j),max_i<j(y_j-y_i-v*(N_j-N_i))).
```

To prove sufficiency,set

```
z_i=max_j [y_j-e-v*max(N_j-N_i,0)].
```

Each term is nondecreasing and v-Lipschitz in N,so their maximum is also.
At N_i,the j=i term gives z_i>=y_i-e. Every other term is<=y_i+e by one
of the two pair inequalities. Hence this is a feasible full path at e>=e*(v),
and e*(v) is attained. Linear interpolation of its knot values stays
nondecreasing and v-Lipschitz between observations. Signed origins remain
unrestricted. The formula is retrospective and uses future observations.

The primary scans prefix minima of y_i-v*N_i to find the greatest rise
excess and prefix maxima for drawdown. The independent oracle scans suffix
maxima and suffix minima instead. Base drawdown wins ties;other ties use the
lexicographically earliest pair. The new high-cap floor equals the old
nondecreasing minimum;old source coordinates and outcomes stay unchanged.

## Cover every nonnegative cap

e*(v) is a finite maximum of affine functions,so is convex,nonincreasing and
piecewise linear. Let Vmax be the largest nonnegative adjacent source slope.
Every longer forward secant is a weighted average of adjacent slopes,so for
v>=Vmax no rise-excess term is positive. The exact tail is the drawdown
floor. This finite endpoint is sufficient;the plateau may begin earlier.

At a queried cap,the critical pair supplies an affine support active there.
For interval endpoints a<b,intersect their active supports. If one support
is active at both ends,convexity bounds e* above by their common chord while
that support bounds it below,proving equality throughout. If the supports
intersect inside,query the exact rational intersection. Equality there closes
two affine pieces by the same argument. A strictly higher value supplies a
new support and the interval is split. At512unique frontier queries,the
remaining intervals retain endpoint-support lower bounds and convex-chord
uppers,with their exact maximum gap at the support intersection. They are
never called exact. Degenerate Vmax0 has only the constant all-cap tail.

The auditor validates each active pair directly and independently recomputes
both endpoint optima of every claimed affine segment. Convexity and the
same necessary affine lower then prove the entire cap interval,including
rates not queried. This proof does not assume that finitely sampled values
alone establish an arbitrary function. Four additional fixed demonstration
rates0,0.01,0.1,1times Vmax are separate from frontier discovery accounting.

## Invert error budgets without interpreting them as metrology

Reuse the five parent allowance sensitivities. Below the drawdown floor,no
nonnegative rate cap admits a path. Above the zero-cap minimum,cap0 is the
least possible. Otherwise a complete exact frontier gives the least cap by
an affine crossing. Carry a full path at that cap and budget. Its critical
rise support has negative slope and equals the budget at the crossing,so
every smaller cap is impossible. These two pieces prove global minimality.
Open frontiers retain an unresolved inverse unless a simpler exact conclusion
already applies. A minimal required model cap is not a measured growth rate.

All four demonstration paths per scope and all admitted inverse-budget paths
are carried as exact rational signed coordinates. The audit reconstructs
them using a different route:forward reachable intervals
L_i=max(y_i-e,L_(i-1)),U_i=min(y_i+e,U_(i-1)+v*deltaN),then backwards from
the least final reachable value. Set z_i=max(L_i,z_(i+1)-v*deltaN). This
recovers the same componentwise minimal feasible path and checks every
coordinate box and rate constraint. Small authored exhaustive-grid controls
check optimality independently of the pair formula. Fraction,old pinned
parsers and written convexity theory are shared;no formal proof assistant.

Whole-record paths include block transitions. Independent block scopes allow
separate values at boundaries;that is a different mathematical constraint,
not a physical reset. Scopes and budget roles overlap and are not independent
specimens. The optimized adjustment is not noise calibration,rounding error,
physical healing,error attribution,RUL or empirical forecast improvement.
Physical source review,geometry/loading/clock and image metrology remain
prerequisites before material or component inference. No native predictor,
maintenance decision,hardware or operating authority is admitted.
