# Finite margins inside the recorded switch gaps

The source fit connects adjacent reported load blocks with a continuous
position. Its nonnegative rates are ordered by nominal load and are shared
within the same scopes as before. In each observed gap `[NL,NR]`, this study
requires the switch to lie in `[NL+t*(NR-NL), NR-t*(NR-NL)]` for a common
fraction `0<=t<=1/2`. The clock stays in reported cycle coordinates. The
first/last observed rows and unknown outer durations keep their old roles.

Let `D` be the source gap duration, `vL,vR` its adjacent rates and `Y` the
right fitted position minus the left fitted position. The two closed-gap
slacks are `sL=Y-D*min(vL,vR)` and `sU=D*max(vL,vR)-Y`. Their sum is
`D*abs(vR-vL)`. The restricted bridge is equivalent to

```
(1-t)*sL-t*sU >= 0
(1-t)*sU-t*sL >= 0
```

At equal rates both slacks are zero and the midpoint works. At `t=1/2` the
two slacks must be equal. Nominal-load order fixes the identities of the
lower and upper rates, so the constraints stay linear at each fixed `t`.
The follow-up study checks four positive margins and four record/sharing
scopes. Floating calculations propose bases. Exact feasible witnesses and
dual bounds must agree at each accepted optimum, and every original row is
checked. The independent audit reconstructs both bridge rows and the actual
switch fractions. [Linear programming duality](https://courses.csail.mit.edu/6.854/21/Notes/n12-duality.html)

## A positive allowance penalty for every positive margin

Let `x` be an arbitrary feasible vector for the old closed-gap LP. Denote
its allowance by `E`, the old optimum by `E*` and the exact gap by
`g=E-E*`. Let `y` be the old nonnegative dual and `r=A^T*y-c>=0`, with
objective `c*x=-E`. For old constraint slacks `s=b-A*x`, weak duality gives
the identity

```
g = sum_i y_i*s_i + sum_j r_j*x_j.
```

The accepted open-gap proof reconstructs one opposite slack `s_q` as a
positive constant `delta`, plus a signed combination of old face equalities
and a nonnegative variable term. Off the optimal face, the equality for
`E=E*` has deviation `g`. Every active row satisfies `A_i*x=b_i-s_i` and every
zero variable has deviation `x_j`. Consequently

```
s_q >= delta - k*g,
k = max(0, lambda_E + max(0, max_i(-lambda_i/y_i), max_j(lambda_j/r_j))).
```

The inner maximum is over supported old equality terms. All denominators
are positive where used. This bound follows by charging each negative
contribution against its nonnegative term in the gap identity. The old
nonnegative remainder only helps. The old positive weight `y_i` on the
forced edge also implies `s_i<=g/y_i`.

The trimmed bridge requires `(1-t)*s_i>=t*s_q`. Combining the inequalities
gives a positive lower bound over the entire positive margin domain.

```
E(t)-E* >= t*delta / ((1-t)/y_i+t*k).
```

This is a sufficient obstruction to attaining the old error for all
`t>0`. Its derivation uses both the support multiplier and the difference
of the two local rates. It covers every feasible profile in the declared
model under fixed reported samples, including ones with different rates
from the stored optimum. The bound provides a positive lower slope as
`t` approaches zero and need not be sharp.

## Upper profiles over the whole margin domain

Mix the old closed optimum with its accepted midpoint seed. At a bridge let
`D0` and `Dm` be the respective sums of the old lower and upper slacks. Both
are nonnegative, and `Dm=0` implies `D0=0` for this ranked-rate seed. The
midpoint's two slacks each equal `Dm/2`. The closed profile's slacks are
nonnegative, so each trimmed slack is nonnegative after mixing by at least

```
w(t) = t*D0 / (t*D0+(1/2-t)*Dm).
```

Use weight zero where the numerator is zero, including when both totals are
zero. The maximum weight over all bridge roles gives one common mixture
that preserves both rate order and every observation corridor. Its allowance
is `E*+w*(E_seed-E*)`. The seed is feasible at all margins and the mixture
gives an explicit upper bound approaching the old optimum at zero.
The exact solved margins tighten the continuum enclosure by monotonicity.
Intermediate values can be bounded by adjacent optima and these formulas.
The study does not interpolate the unknown optimal function or assume it
is affine. Reported margins have no physical calibration, load verification,
material life or operating authority.
