# Planned load histograms, crack thresholds and first fracture

The existing [closed-cycle consumer](../closed-blade-cycles-v1/README.md)
reports cycle exposure, with fatigue damage and life deliberately null. Its
cycle-reduction order is not loading chronology. This separate mathematical
benchmark tests a mechanism by which a planned histogram can omit necessary
information. It does not turn those earlier cycles into a fatigue-law input.

Publisher context was limited to normalized search excerpts of the AFGROW
handbook: [subcritical growth](https://afgrow.net/applications/DTDHandbook/sections/page2_2_5.aspx)
distinguishes intensity range, threshold and fracture regimes;
[damage integration](https://afgrow.net/applications/DTDHandbook/sections/page2_4_5.aspx)
explicitly includes prior-load interaction and retardation. Full-page opens
failed. No complete handbook, empirical coefficient, experiment or AFGROW
implementation is reproduced; the [source review](source-review.json) retains
the access limits. In particular, high-first growth ordering below is not a
physical overload-retardation claim.

## Dimensionless authored mechanism

For an ideal constant geometry factor, write the Paris-form relation
da/dN=C*(DeltaK)^2, with x=a/a_ref,
u=Y*sigma_max*sqrt(pi*a_ref)/Kc, q=(1-R)*u,
eta=DeltaK_threshold/Kc and tau=C*Kc²*N/a_ref. Then choose the benchmark law

```
dx/dtau = q²*x       if q²*x >= eta²
          0         otherwise
first fracture: u²*x >= 1.
```

All variables are dimensionless. The exponent 2, hard activation and sharp
barrier are authored simplifications, not an identified material law. No C,
Kc, a_ref, geometry, dimensional cycle conversion or material is assigned.
The hard cutoff is not a validated near-threshold relation, and a fracture
barrier is not a Paris extrapolation accepted as physical growth near failure.

A block of duration d has untruncated flow F(x)=x*exp(q²*d) when active,
otherwise F(x)=x. An inactive crack cannot activate during that same constant
block because its state does not change. Equality at activation is active.
At every new block, check the current fracture barrier before growth. A crack
may already exceed that block's critical size when a larger maximum load is
applied. From a stable active start, first crossing occurs at
ln((1/u²)/x_start)/q², if it lies in the block. Equality at fracture is an event.
Actual modeled exposure stops there; remaining blocks are explicitly unexecuted.

The untruncated endpoint is kept solely as a composition diagnostic. When
fracture occurs, that continuation is counterfactual, not attained growth,
survival beyond fracture, observed failure time or physical remaining life.

## What a histogram does and does not preserve

Without a threshold, untruncated final x is
x0*exp(sum(q²*d)). Every permutation has the same endpoint. More generally,
an ungated separable growth law dx/dN=b(load)*g(x) becomes an additive dose
under the transform integral(dx/g(x)); reordering alone does not create
closure, residual-stress or overload memory in that law.

For the hard-threshold model at fixed R, a higher u has a lower activation
crack size. Compare adjacent low and high blocks at the same incoming x.
If the high block is inactive, both are inactive. If the low block is active,
both are active and their multiplicative flows commute. If only the high
block is initially active, placing it first can activate the low block;
placing it last cannot recover that missed growth. Thus swapping low-high
to high-low cannot decrease the untruncated endpoint. Repeating swaps proves
ascending u minimizes and descending u maximizes that endpoint. This argument
allows unequal positive block durations. It does not order fracture times,
describe physical retardation, or justify a most-dangerous service sequence.

Every active block multiplies x by its exponential, so its exact active dose
sum(q²*d) determines the untruncated endpoint. Different rational active doses
prove distinct endpoints; identical doses prove equality within this model.
The study checks all six permutations in every group, including no-growth,
immediate fracture, during-block fracture and event-free-by-end results.

Even with eta=0 and an invariant untruncated endpoint, first fracture need not
agree. For example, a high block can finish below its own critical size, then
lower-load growth can end above that size while remaining below the lower-load
critical size. Putting the high block last instead crosses its barrier. The
same planned histogram then has different attained prefixes. This is a
first-passage effect, separate from threshold-induced endpoint ordering.

## Arithmetic and independent verification

The primary uses exact rational 48-term exponential Taylor sums. Its positive
tail is bounded by the first omitted term divided by one minus the largest
subsequent term ratio, on [0,1]. Logarithms use
ln(z)=2*sum(y^(2k+1)/(2k+1)), y=(z-1)/(z+1), with 128 terms and a geometric
absolute tail bound on [1/4,4]. Operations round outward to a 96-bit dyadic
grid. The signed integer endpoints mean endpoint/2^96; they are not decimal
tokens or floating estimates. Width gates are 1e-22 in x and normalized tau.

A separate Decimal110 implementation imports no primary growth or interval
modules. It reconstructs every branch, exponential, logarithmic first event,
attained/unexecuted block and endpoint. It checks every enclosure, all planned
histograms, zero-threshold analytic composition and exact sorted active doses.
The equations and authored inputs are shared. This is numerical verification,
not a formal proof assistant or independently observed material validation.

All prior synthetic predictors, known censoring, coupon stress ambiguities,
NIST tail support and failed replay evidence remain unchanged. No published
6061 stress/lifetime row or AE03 nominal cycle is fitted or relabeled as new
crack evidence. Physical crack metrology, growth/threshold/toughness testing,
load-ratio and environment dependence, finite geometry, plasticity, small-crack
effects, closure/retardation and service history remain necessary before any
dimensional fatigue or inspection-life application. All physical life/damage
fields stay null; no maintenance decision or operating authority follows.
