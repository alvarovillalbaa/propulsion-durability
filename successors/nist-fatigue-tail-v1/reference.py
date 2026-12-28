"""Independent float MLE/Newton and rational binomial-DP reconstruction."""

from fractions import Fraction as F
import math
from statistics import NormalDist


def fit(values):
    logs=[math.log(x) for x in values];n=len(logs);mean=math.fsum(logs)/n
    sigma=math.sqrt(math.fsum((x-mean)**2 for x in logs)/n)
    ll=-n*(math.log(sigma)+.5*math.log(2*math.pi))-.5*math.fsum(((x-mean)/sigma)**2 for x in logs)-math.fsum(logs)
    lower,upper=.001,1000.;shape=1.;maximum=max(logs)
    for _ in range(100):
        weights=[math.exp(shape*(x-maximum)) for x in logs];den=math.fsum(weights)
        weighted=math.fsum(w*x for w,x in zip(weights,logs))/den
        score=1/shape+mean-weighted
        if abs(score)<1e-14:break
        if score>0:lower=shape
        else:upper=shape
        derivative=-1/shape**2-math.fsum(w*(x-weighted)**2 for w,x in zip(weights,logs))/den
        trial=shape-score/derivative
        shape=trial if lower<trial<upper else (lower+upper)/2
    scale=math.exp(maximum+math.log(math.fsum(math.exp(shape*(x-maximum)) for x in logs)/n)/shape)
    wll=math.fsum(math.log(shape)-shape*math.log(scale)+(shape-1)*x-math.exp(shape*(x-math.log(scale))) for x in logs)
    return {'lognormal':{'mu_ln_cycles':mean,'sigma_ln_cycles':sigma,'log_likelihood_per_cycle_density':ll,'AIC':4-2*ll,'BIC':2*math.log(n)-2*ll},
            'weibull':{'shape':shape,'scale_cycles':scale,'log_likelihood_per_cycle_density':wll,'AIC':4-2*wll,'BIC':2*math.log(n)-2*wll}}


def quantiles(fitted,p):
    ln,wb=fitted['lognormal'],fitted['weibull'];p=float(p)
    return math.exp(ln['mu_ln_cycles']+ln['sigma_ln_cycles']*NormalDist().inv_cdf(p)),wb['scale_cycles']*(-math.log1p(-p))**(1/wb['shape'])


def binomial_probabilities(n,p):
    p=F(p);distribution=[F(1)]
    for _ in range(n):
        next_row=[F(0)]*(len(distribution)+1)
        for k,value in enumerate(distribution):next_row[k]+=value*(1-p);next_row[k+1]+=value*p
        distribution=next_row
    return distribution


def minimum_n(p,c):
    p,c=F(p),F(c);candidate=math.ceil(math.log1p(-float(c))/math.log1p(-float(p)))
    if not (1-p)**candidate<=1-c<(1-p)**(candidate-1):raise ValueError('independent sample-size minimality failed')
    return candidate
