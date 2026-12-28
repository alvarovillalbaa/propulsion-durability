# Whole-history timing discrepancy

The [protocol](protocol.json) reuses the same 43 reported NASA Table I rows as
the [parent](../surface-power-prefix-v1/README.md). It deliberately consumes all
five reported event times in each complete history. It supplies no future
prediction, independent source review or new measurement. The five surface
coordinates are not one equally spaced geometric sequence.

Let x=c/(0.1 mm), so x is 1, 2, 5, 10, 25. Define
I(a,b;s)=integral_a^b t^(s-1)dt, with I=log(b/a) at s=0 and
I=(b^s-a^s)/s otherwise. The timing family is
N(x)=A+T*I(1,x;s)/I(1,25;s), A>=0, T>0, all real s.
This is a mathematical surface-coordinate family. Even an exact fit would not
identify a stress-intensity law, Paris exponent, crack depth or blade lifetime.

Use u=5^s/(1+5^s). It covers the open unit interval and gives F_5=1-u.
Every interior F_x decreases strictly with s (and therefore u): differentiating
the ratio compares weighted means of log(t) on the lower and upper coordinate
intervals; every upper t exceeds every lower t. Endpoint limits are
F(0)=(0,1,1,1,1) and F(1)=(0,0,0,0,1). They compactify the search but are not
finite exponents. Scaling each integral interval by five also gives the exact
necessary identity Delta0*Delta3=Delta1*Delta2 for adjacent time increments.

At cycle-error budget e, L_i=max(0,N_i-e), U_i=N_i+e.
If T_min=L_4-U_0>0 and T_max=U_4-L_0, then every feasible u lies between
max(0,(L_4-U_2)/T_max) and min(1,(U_4-L_2)/T_min).
Otherwise use the full unit interval. Monotonic endpoint evaluation bounds
every F_i throughout a parameter interval.

For a box F_i in [f_i,g_i], necessary feasibility implies
A>=L_i-T*g_i and A<=U_j-T*f_j. Eliminate A to obtain
T*(f_j-g_i)<=U_j-L_i for every pair; include A>=0 as a virtual lower constraint.
Every positive coefficient bounds T above; every negative coefficient bounds
it below; T>=0 supplies another lower bound. A negative constant with zero
coefficient or crossed bounds is an exact rational infeasibility certificate.
A gapless interval cover of such certificates excludes the whole closed
parameter domain and hence the finite family. For an upper witness reverse
the shape endpoints, solve the sufficient constraints, and verify all five
predictions for finite u,A,T. The nonnegative closure is only a relaxation;
finite upper witnesses establish the claimed infimum bracket.

The primary and checker share written theory and the Decimal transcendental
library, but use separate code, precision and integral forms. Python documents
correct rounding for ln/exp; adjacent representable values enlarge each result.
We avoid noninteger Decimal power, whose documented guarantee is weaker.
See [official Decimal documentation](https://docs.python.org/3.11/library/decimal.html).
Near the logarithmic limit, fixed monotonic guards avoid cancellation without
claiming the source has numerical or physical uncertainty of that width.

The one-cycle stopping gap is an authored computational target. Reported
integers are coordinate centers, with no authenticated rounding intervals or
measurement uncertainty. A positive lower bound therefore diagnoses this
family's exact-coordinate mismatch only. No source value, final failure life,
partial history or retained first outcome is rewritten.

The [deviation](deviation.md) records the failed original serialization.
Successor trial budgets are rounded down to 1/64 cycle before oracle calls;
this bounds recursive rational-denominator growth without widening the final
one-cycle gap. Bounds are accepted only through the same exclusion/witness
checks. The interpreter's integer-string guard remains enabled.
