# Fixed-stress published life dispersion and tail support

The [NIST background](https://itl.nist.gov/div898/handbook/eda/section4/eda4291.htm)
publishes101 life-until-rupture values for rectangular6061-T6 aluminum strips
under periodic loading with a reported21000psi maximum. Its
[linked text](https://itl.nist.gov/div898/handbook/datasets/BIRNSAUN.DAT)
identifies Birnbaum and Saunders(1958) as the original source. The original
article and apparatus records were not acquired. This is a public curated
list,not a new experiment or a qualified fatigue material card.

Local HTTP acquisition failedDNS. The retained numeric table is a factual
transcription of the official web tool's normalized rendering;its SHA binds
these local bytes,not the raw remote file. The17×6-minus-one grid becomes101
row/column entry IDs. Those IDs are not physical unit identities or observation
times. Duplicate printed values stay separate. Curation,missing units,censoring,
rounding and campaign independence are not reconstructed.

Printed lifetime tokens are in thousands of cycles and multiply by1000 exactly
for this numerical benchmark. That arithmetic does not establish measurement
precision. Exact conventional psi conversion uses pound-mass0.45359237kg,
standard gravity9.80665m/s2 and inch0.0254m. Only maximum stress is supplied;
minimum stress,R,mean and amplitude remain unknown. This single condition
cannot identify an S-N slope or resolve the prior NASA coupon stress labels.

## Fixed descriptive likelihood families

Let x_i be printed cycles and y_i=ln(x_i). The lognormal point-input MLE is
mu=mean(y),sigma²=mean[(y-mu)²],with n in the variance denominator. The Weibull
CDF is1-exp[-(x/eta)^k]. For given k,eta^k=mean(x^k). Its profile score is

`s(k)=1/k+mean(y)-sum(exp(k*y)*y)/sum(exp(k*y))`.

Use max-shifted exponentials to avoid overflow. Its derivative is
`-1/k²-weighted_variance(y)<0`,so a bracketed root is unique for nondegenerate
data. Fixed bisection computes the primary fit;an independently written
safeguarded Newton solver supplies a binary64 numerical comparison. The full
likelihood is evaluated rather than forcing the scale-score identity to close.
Numerical residual tolerances are arithmetic checks,not physical confidence.

Both families have two parameters. AIC=4-2logL and BIC=2ln(n)-2logL are
descriptive full-list criteria only. Density is per cycle;changing time units
changes absolute likelihood/criteria by a common shift and leaves their
differences invariant. Model quantile q_p is exp(mu+sigma*z_p) for lognormal
and eta[-ln(1-p)]^(1/k) for Weibull. The standard-library normal inverse is
shared between implementations and checked against its erf-based CDF.
No p-value,model selection as validated physics,causal split or held-out score
is reported. These are fits to printed point tokens,not inferred likelihoods
for the unknown rounding/censoring process.

## Exact hypothetical sampling support

For n IID observations from a continuous F and its p-quantile q_p,the number
of observations below q_p is Binomial(n,p). Thus

`P[X_(k)<=q_p]=sum(j=k..n) choose(n,j)*p^j*(1-p)^(n-j)`.

For a target confidence c,choose the largest k with that exact probability
at least c. If even k=1 fails,there is no positive observed order-statistic
coordinate at that confidence under this model. Do not replace it with a
parametric extrapolation or an invented supported rank.
For the sample minimum,coverage=1-(1-p)^n and the minimum design n is the
smallest integer with (1-p)^n<=1-c. Integer powers verify minimality without
depending on rounded logarithms. The reference instead proposes n from logs
and checks both neighboring exact inequalities;its binomial probabilities
come from a separate rational dynamic-programming recursion.

IID sampling,physical identities and exact continuous values are **not verified
for this curated list**. The printed ties and unspecified rounding further
prevent interpreting these nominal order-statistic coordinates as empirical
confidence bounds. Every such claim remains inadmissible,even where the
hypothetical rank computation is supported. No tail estimate here sets an
inspection or replacement interval,allowable,blade fatigue curve or component life.

Native AE05 causal/prognostic training/evaluation requires identified physical
units and past-only observation histories. This source has neither. Its
permitted purpose is descriptive marginal reanalysis;causal RUL,qualified
fatigue-curve and blade-life uses are explicitly refused. All prior predictor,
coverage,policy,source-stress and replay negatives remain unchanged.
