# Exact uniform consistency and attainable growth intervals

Source context and limits belong to the [source review](../delamination-block-v1/source-review.json)
and [chronology derivation](../delamination-chronology-v1/reference.md). Attribution:
Jensen,Carreras,Bak,Lindgaard(2023),Mendeley Data v1,
[DOI10.17632/gj69dy4pcp.1](https://doi.org/10.17632/gj69dy4pcp.1),
[CCBY4.0](https://creativecommons.org/licenses/by/4.0/). All new paths,bounds
and interpretations are derived modifications without endorsement. Existing
publisher-matched files and README are reused in place. No new public page,
full paper,raw image or experiment was acquired/reviewed in this work.

The README describes image-derived average crack length. Whether a nondecreasing
latent signed coordinate is appropriate requires physical/source review;it is
an additional modeling premise here. It does not identify why values decrease.
No nonnegative absolute crack origin is imposed:the source origin is unreviewed.

## The exact minimum allowance

Let reported a_i be ordered by strictly increasing source cycle count,and
require a nondecreasing latent vector z with |z_i−a_i|<=e. For every i<=j,

```text
a_i-a_j <= |a_i-z_i| + (z_i-z_j) + |z_j-a_j| <= 2e.
```

Hence e>=D/2 for D=max_{i<=j}(a_i−a_j)>=0. Define

```text
L_i=max_{k<=i} a_k-D/2,
U_i=min_{k>=i} a_k+D/2.
```

By the drawdown bound,L_i<=a_i+D/2 and U_i>=a_i−D/2. Both are nondecreasing,
inside all coordinate boxes,and L_i<=U_i. Thus D/2 is attained. Every feasible
z satisfies L_i<=z_i<=U_i,and L,U themselves attain each component bound.
There is no claim that every arbitrary independent selection from these boxes
is jointly monotone. The primary uses running maxima;the auditor instead finds
max_i(a_i−suffix_min_i),with the same lexicographically earliest critical pair.

Use printed1e−4mm integer coordinates A. Then D is an integer number of those
quanta,the minimum allowance is D/20000mm,and the latent extrema are integers
2prefix_max(A)−D and2suffix_min(A)+D in5e−5mm units. This retains half-quantum
optima and imposes no rounding of the latent real path. Negative coordinates
are not clipped. All240 allowance screens are exact comparisons with e*;
the half-reported-digit allowance is conditional representation sensitivity,
not an assertion about printing rules,metrology or physical error coverage.

Whole-record monotonicity includes every reported block transition. Independent
block paths omit those cross-boundary constraints and can jump. Therefore the
whole-record minimum is at least the largest independent-block minimum. Equality
is a meaningful possible result;neither outcome identifies physical resets.

## Exact attainable finite-difference bounds

For anchor i and later j inside the same scope,all feasible paths satisfy

```text
max(0,L_j-U_i) <= z_j-z_i <= U_j-L_i.
```

Both endpoints are attainable over the FULL joint path. For the upper endpoint,
take L before j and max(L_k,U_j)from j onward. Because U is nondecreasing,this
never exceeds U_k;the resulting path has z_i=L_i,z_j=U_j. For the lower endpoint,
put c=min(U_i,L_j),take L before i and max(L_k,c)from i onward. The same order
argument gives a feasible full path with z_i=c,z_j=L_j. Thus its increment is
L_j−min(U_i,L_j)=max(0,L_j−U_i). The bounds concern all feasible real paths,
not merely integer grid candidates;integer extremal witnesses happen to attain
them in the chosen scaled representation.

For each scope row,use the first later observation with N_j>=N_i+2000. Divide
the exact increment bounds by the actual positive N_j−N_i,not a forced2000
or interpolation. Missing record/block-end horizons remain unavailable. The
indices reproduce the old whole-record chronology or its within-block subset.
The interval is for a retrospective finite average,not instantaneous da/dN.
Nonnegative signs follow from the monotonicity assumption and do not validate it.

The auditor independently constructs every suffix minimum,box-intersection
extremum and two-pointer target,checks every pair's attainment inequalities,
and reconstructs complete extremal paths for registered first/middle/last
demonstration anchors when targets exist. Their hashes are retained;unavailable
anchors remain explicit. Exhaustive authored small-grid enumeration checks
minimum allowances,pointwise extrema and every pair's sharp increments without
using source outcomes to set tolerances. Finite demonstrations are not substituted
for the general constructive argument.

All paths use complete future-containing scopes;even L uses a globally selected
allowance. They must not become causal features or be substituted into old
forecast tests. An optimized required adjustment is not calibrated sensor error,
a confidence interval,a physical healing result,a material fatigue law,RUL,
failure time or an operating/inspection decision. Loading,geometry,images,
physical serial identity,calibration and prospective validation remain open.
