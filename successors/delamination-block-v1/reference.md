# Causal rate reconstruction on reported delamination coordinates

The [versioned dataset](https://data.mendeley.com/datasets/gj69dy4pcp/1),
DOI10.17632/gj69dy4pcp.1, is by Simon Mosbjerg Jensen,Laura Carreras,
Brian Lau Verndal Bak and Esben Lindgaard(2023). Its official snapshot/README
describe two glass/epoxy DCB pure-bending mode-I repetitions with real-time
energy-release-rate control and constant-amplitude loading blocks. Raw registered
files are unchanged and attributed under [CC BY4.0](https://creativecommons.org/licenses/by/4.0/).
All new windows,forecasts and scores are our derived changes,without endorsement.
The [source review](source-review.json) limits what has actually been inspected.

The published derivative uses centred moving linear fits within blocks,with
cycle and length windows. Thus a recorded derivative does not automatically
exist at that row's online observation cutoff. The files do not supply exact
support indices for that dual-window procedure. We neither infer them nor claim
to reproduce its implementation. Instead we define two explicit2000cycle
operators and compare their full support and prospective-coordinate diagnostics.

## Exact operator and information boundary

For observations x=N and y=10000*a,let n be count and Sx,Sy,Sxx,Sxy their
integer sums. For at least three distinct cycle observations,

```
rate_mm_per_cycle = (n*Sxy-Sx*Sy)/(10000*(n*Sxx-Sx*Sx)).
```

The denominator is positive for distinct N. The streaming causal state sees only
N,a,current block;it adds the current row and removes rows earlier than N-2000.
A block change clears the fit state,not the physical coordinate or source N.
Partial support is explicit. Window maturity uses elapsed cycles since the first
reported row of that block;it is not a fit-quality or physical-validity guarantee.
No current/future supplied derivative,ratio or final outcome is an online input.

The offline operator uses the same formula on[N-1000,N+1000]inside the block.
Its support tape records all future rows and largest lookahead. Source-provided
rates and this independently defined centred operator are retrospective
diagnostics. They must not enter an equal-information online model contest.

For a given fit,anchored prediction at a future reported row is
`a_hat=a_current+rate*(N_target-N_current)`. The first same-block observation
at least2000cycles later is the target. Actual horizon and unavailable targets
remain explicit. Source-end and block-end abstentions do not authenticate a
physical stop or failure. No interpolation across gaps is hidden in the target.
Persistence and causal slope are compared on identical eligible rows,with
separate partial/mature strata. Each row error is exact rational. Enclose its
signed/absolute value on a1e-12mmgrid and square on a1e-12mm²grid before summing
integers. Divide those integer sum bounds exactly by the count. Each mean has
an arithmetic gap at most1e-12in its units. This avoids denominator explosion
when adding thousands of different OLS fractions;the earlier whole-history
serialization failure motivates this choice before the new matrix. Interpreter
string guards remain enabled. These are arithmetic enclosures of reported-
coordinate scores,not physical uncertainty/confidence intervals. No normalization
by a noisy/possibly negative coordinate or eventual failure life is used.

The independent implementation uses a separate byte/decimal parser,batch prefix
moments and binary searches. It translates each normal equation about the
current point before applying Cramer's rule;exact residual identities check the
intercept and slope. Both implementations share the written OLS definition,
source manifests,Fraction library and score accumulator/serialization. Numerical
reconstruction is not independent metrology or a formal proof checker.

## Physical interpretation

The coordinate is labelled mean location/length in the admitted files;its
absolute origin and image calibration have not been authenticated. Negative
locations,negative derivatives and decreases remain. They cannot be turned into
physical healing,missing observations or censored failure labels by this study.
Gmax/Gc does not supply R/minimum load,absolute Gc or a complete load trace.
Matching that single column does not isolate load-history causation. We fit no
material law and transfer nothing to metal cracks,propeller blades or motors.

All16777rows are exposed,with only two source repetitions. Overlapping windows
and repeated block observations are not independent specimens. The comparison
is a descriptive benchmark on reported physical coordinates,without protected
holdout,confidence interval,prospective validation or a maintenance decision.
The native synthetic estimators and all earlier NASA/NIST studies remain intact.
