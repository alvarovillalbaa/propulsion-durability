# Transfer of censored fatigue-life bounds across loading programmes

The [pooled comparison](../opole-multiaxial-order-v1/README.md)
finds exact life-discrepancy factors for the Opole coupon tests
with axial and shear cyclic amplitudes, with and without mean
stress. Here a fold holds out an entire loading programme for
one material. Programme membership depends on the loading mode,
the shear fraction for combined loads, and the stress ratio.
The nominal ratios are assigned from stress coordinates alone.
[Publisher workbook](https://data.mendeley.com/datasets/spcvbphfdn/2) ·
[Experimental method](https://www.mdpi.com/1996-1944/13/7/1587#sec4-materials-13-01587)

The training factor `r` is the smallest admissible factor for
its selected observations and coordinate order. An event at
`N` supplies the interval from `N/r` to `rN`. A runout at
`N` supplies only the lower limit. For a held-out load, let
`A` be the largest observed training life at a dominating
load and `B` the smallest observed training event at a dominated
load. The sharp envelope is from `A/r` to `rB`. Missing
comparators give a zero infimum or an unbounded upper limit.
Adding a prospective life inside the envelope leaves all ordered
training-box constraints feasible. Separately, a held-out runout
is compatible only if the upper forecast permits its stop.

The three arms retain training runouts, remove them at the
same trained factor, or remove them and recompute that factor.
The second arm isolates the direct contribution of runouts to
directional bounds. The third also changes how much observation
discrepancy is allowed. All arms score the same held-out runs,
including the runouts. The reported failure coverage separates
two-sided support from one-sided or absent constraints.

For joint compatibility, apply a distinct factor `s` to held-out
observations and keep the training boxes fixed. Cross-boundary
comparisons require `s >= A/(rN)` for a held-out event and
`s >= N/(rB)` for an event or runout. Ordered pairs inside the
held-out programme also supply its own factor requirement. The
strongest of these and the domain floor determines the exact
minimum. This is a scored outcome using withheld observations.
It supplies no input to the forecast.

The audit uses a different workbook parser and explicit pairwise
box conditions. The folds describe transfer between archived
loading programmes at a 20% stiffness-loss endpoint. Survival
probabilities and transfer to an installed component remain open.
