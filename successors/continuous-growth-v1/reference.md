# Enforcing continuity without choosing a measured switch time

The [parent](../load-rate-law-v1/reference.md) fits a nonnegative constant
rate within each reported block,with a free intercept in every block.
This successor retains its raw source,nominal-gamma rate grouping and order,
and connects adjacent blocks by one continuous trajectory. Intercepts and
coordinates may remain signed. Source coordinates have no calibrated physical
origin here. The family is a retrospective mathematical reference,not the
author's growth law or an identified material mechanism.

## Exact bridge equivalence

At the last old-block row NLthe fitted coordinate is YL;at the first new row
NRit is YR. Both rates vL,vRare nonnegative. An unknown single switch tauin
the closed interval[NL,NR] implies

    YR-YL = vL*(tau-NL)+vR*(NR-tau).

The right side is affine in tauand ranges exactly between
(NR-NL)*min(vL,vR) and(NR-NL)*max(vL,vR). These two bounds are necessary and
sufficient. Ordered rates as a function of nominal gamma determine which
variable is the minimum/maximum,so the bridge constraints are linear.
If vL!=vR,the displayed identity uniquely recovers the switch for the chosen
profile. If rates coincide,every switch time works;the witness uses the midpoint.
This is conditional algebra,not physical event-time identification.

The timing class consists of independent closed REAL source gaps. It does not
impose the older integer first-new convention or joint internal duration
departures. An endpoint witness is accepted only for this closed reference
class. No open-gap attainment or compatibility with the old11cycle timing
optimum is inferred. Unknown outer block durations and six unobserved blocks
are not supplied. Raw cycle coordinates and reported block labels are unchanged.

## A nonnegative-variable LP without imposing positive coordinates

Let E>=0be the uniform residual allowance. In block bwrite
prediction=beta_b+v_g*(N-Nfirst_b). Put R_g=1000v_g and
z_b=beta_b+E-yfirst_b. The first source row requires z_b>=0;this is an exact
change of variables,not a physical nonnegative-intercept assumption.
The two residual inequalities become

    z_b+R_g*(N-Nfirst_b)/1000-2E <= y-yfirst_b,
    -z_b-R_g*(N-Nfirst_b)/1000 <= yfirst_b-y.

In a bridge,the common shift -Ecancels between adjacent intercepts. Combine
these constraints with the two bridge inequalities and adjacent sorted
nominal-gamma rate orders. All variables E,z,Rare nonnegative;beta itself
can be negative. Source targets are nominal,not authenticated transient loads.

The primary uses accepted parent hull vertices to find a basis. A linear
residual reaches its block extrema on those vertices. More decisively,every
carried primal is checked at EVERY original source row. Every dual support is
also independently reconstructed from actual source rows,bridges or rate
orders. No hull-only numerical acceptance can establish the final result.

## Exact global certificates and a worked control

For max c*x,maximizing -E,the constraints are Ax<=b,x>=0,c=(-1,0,...).
A feasible dual y>=0,A^T*y>=c satisfies c*x<=b*y,so E>=-b*y.
An exact feasible profile with E=-b*y proves the global minimum. This weak
duality certificate is the standard LP principle described in
[MIT6.854duality notes](https://courses.csail.mit.edu/6.854/21/Notes/n12-duality.html),
read on2026-11-21. Only exact feasibility/equality is used;no tolerance is
allowed in scientific acceptance.

As an authored control,take coordinates0,1in a lower-gamma block at cycles
0,1000and5,7in a higher-gamma block at2000,3000. Free block intercepts fit
exactly. A continuous ordered-rate profile needs E>=1/2mm:the gap and next
block require the second predicted increment to be at least the first.
Since2*5-1-7=2,the residual corridor must satisfy4E>=2. A witness with
predictions1/2,3/2,9/2,15/2uses rates1/1000then3/1000mm/cyc and a switch at
1000. Source-supported primal/dual equality verifies the value,including
the closed-gap endpoint. This is a software control,not a measurement.

Floating two-phase simplex supplies only proposed active constraints/basic
variables. The local implementation was adapted from the existing EN02basis
finder identified by path/hash in the protocol. No cross-repository import or
copied source tree is introduced. Each proposed basis is captured before
exact Gaussian reconstruction;all refused proposals remain. Scientific results
depend on exact primal/dual checks and complete source predictions. Replay
uses captured bases;it does not rerun or claim identical floating discovery.

## Four nested complete-source cases

Each record has its own ordered shared-gamma rates. A pooled record-specific
case combines the two profiles:its optimum equals their maximum E. Increase
the smaller case's transformed zby the difference in E,leaving its actual
beta and rates unchanged. The limiting record's dual embeds with zero weights
on the other record. A pooled shared-gamma case then imposes one common ordered
rate function across both records and is separately optimized/certified.

All57old cases remain as accepted ledger entries. Four matched parent/new
comparisons measure the extra allowance imposed by continuity;the fifth
compares pooled independent and shared rate functions. Null increases remain
null. The four cases reuse two exposed repetitions;they are not independent
specimens or empirical variability estimates. Carry one minimizing profile
per case,not a unique parameter law or an independent parameter box.

All16777rows/100662numeric cells,46observed blocks,52planned slots and six
absences remain. The four complete cases check50331source-row roles,138block
roles and132bridges. Rates/intercepts/dual supports and source identities
reconstruct all predictions. The complete prediction/residual tape is
stream-hashed,counted and independently regenerated rather than copied.

## Scientific boundaries

The separate auditor uses the frozen lexical source parser and new direct
row/bridge/order reconstruction,complete source predictions and exact weak
duality. It imports no primary LP,hull,matrix or basis solver. Source files,
Fraction,record IO and written model are shared. This is not a formal proof
checker or independent source transcription/physical validation.

No coordinate/clock calibration,actual step loads,switch metrology,physical
healing/error attribution,load-history memory mechanism,fatigue law,material
life or causal forecast is identified. The reported0.05mmresolution is not
a hard uncertainty bound. The old DEM02fixture-wire stop remains a censored
fixture event,not specimen failure. All frozen old failures and negative
outcomes stay intact. No new empirical source,measurement,hardware,operation,
publication or recovered-laptop merge. Fresh exports/installations remain
storage-gated;existing compatible stdlib runtimes suffice.
