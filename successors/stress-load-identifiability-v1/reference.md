# Stress definition,nominal area and the missing force observable

In [NASA/TP-20260001601](../../docs/references/sources/NASA-TP-20260001601.pdf),
methods/Table1 declare R=0.1 and a mean-stress context,while Table2 uses a generic
stress coordinate. Figure3 shows a nominal0.25in minimum width,0.50in grip width
and0.118in thickness: areas0.0295 and0.059in2. The source supplies no specimen
load extrema,finished-gauge metrology or explicit Table2 conversion. Preserve
the literal declared context without authenticating it from curve fitting.

## Nominal mechanics

Assume a constant axial nominal area A and R=Pmin/Pmax with0<=R<1. Mean and
amplitude are `(Pmax+Pmin)/2` and `(Pmax-Pmin)/2`. For a reported coordinate S,
the corresponding peak nominal stress multiplier is

| Assumed meaning of S | Peak stress/S |
| --- | ---: |
| Maximum | 1 |
| Mean | 2/(1+R) |
| Amplitude | 2/(1-R) |

Then `Pmax_lbf=1000*A_in2*S_ksi*multiplier`;all other force components follow
from R. These components share the same area/stress scale;their interval
endpoints cannot be mixed as independent errors. The grip-area alternative
only diagnoses normalization ambiguity and is not evidence NASA used that area.
Actual neck dimensions,load-cell transfer and local stress concentration are
not identified by the drawing.

For SI force,use the exact conventional definitions1lb=0.45359237kg and
standard gravity9.80665m/s2,so1lbf=4.4482216152605N. The primary
[NIST conversion table](https://www.nist.gov/pml/special-publication-811/nist-guide-si-appendix-b-conversion-factors/nist-guide-si-appendix-b8)
lists the rounded conversion. No rounded source MPa labels are substituted for
the retained ksi tokens. The study uses exact rationals for this conversion.

## Robust inverse identification

For a hypothesis' positive peak-force interval[L,U] and authored relative
reading error u,the possible observed force lies in `[(1-u)L,(1+u)U]`.
Two ordered nonoverlapping predictions i,j first touch when

```
u_ij=(L_j-U_i)/(L_j+U_i).
```

Contact is ambiguous: uniform separation requires `u<min(u_ij)`. If bands
already overlap at u=0,no nonnegative reading error guarantees distinction.
An overlap midpoint is an explicit counterexample measurement compatible with
both hypotheses. The primary checks every pair;the independent route solves
adjacent contacts after ordering. Ordered disjoint intervals make adjacent
contacts sufficient;the independent audit verifies that premise on every case.

With exact nominal tokens and a known gauge area,the three peak multipliers
are1,20/11,20/9. The closest pair is mean/amplitude and the sharp relative
reading-error limit is1/10. Adding the hypothetical doubled grip area gives
sorted factors1,20/11,2,20/9,40/11,40/9. Gauge-mean and grip-maximum are now
closest,and the sharp limit becomes1/21. These ratios are independent of S;
more S-N rows do not create the absent force/area information.

The second registered scenario treats area as nominal±1% and the printed stress
token as±0.05ksi. These are authored measurement-design/rounding assumptions,
not calibrated source uncertainties. Each interpretation may explain the
same observation with a different admissible nuisance value. Interval overlap
therefore captures worst-case identifiability rather than assuming a known
common nuisance value. It is not a statistical confidence interval.

## Source and transfer boundary

This nominal equilibrium does not verify machine load control at5Hz,actual R,
material nonlinear response or local notch stress. The report's residual-stress
FEM/contour section concerns Al-Li2195,not a6061 coupon residual tensor. Its
Figures6/7 show von Mises magnitudes,not signed6061 axial means after coupon
extraction. Those values cannot resolve Table2's mechanical label or be inserted
as a measured residual offset here. No residual field is fitted or transferred.

The parent regressed stress coordinate can be coherently rescaled under each
interpretation,but that algebra cannot choose its physical meaning. This
successor does not refit the curves,relabel unknown fractures,impute the two
missing outcomes,apply Goodman correction or estimate blade fatigue damage.
To resolve the inversion,obtain matched specimen IDs,Pmin/Pmax in calibrated
force units,finished gauge cross section,stress normalization/definition and
test/temperature context. No such observation is supplied by this analysis.
