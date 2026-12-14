"""Descriptive lifetime families and exact hypothetical order-statistic support."""

from decimal import Context,Decimal as D,localcontext,ROUND_HALF_EVEN
from fractions import Fraction as F
from math import comb,erf,sqrt
from statistics import NormalDist

CTX=Context(prec=60,rounding=ROUND_HALF_EVEN)


def parse_table(text):
    rows=[]
    for r,line in enumerate(text.splitlines(),1):
        if not line.strip():continue
        tokens=line.split()
        if any(not t.isascii() or not t.isdigit() or int(t)<=0 for t in tokens):raise ValueError('positive printed integer lifetimes required')
        for column,token in enumerate(tokens,1):
            rows.append({'source_entry_id':f'nist-grid-r{r:02d}-c{column:02d}',
                         'physical_unit_id':None,'printed_life_thousand_cycles':int(token),'life_cycles':1000*int(token),
                         'reported_event':'rupture_as_described_by_NIST','raw_censoring_process_verified':False})
    if len(rows)<2:raise ValueError('at least two printed records required')
    return rows


def requested_use(purpose):
    if purpose!='descriptive_marginal_reanalysis':
        raise ValueError('BLOCKED:missing physical unit identities,causal histories,load ratio,rounding and transfer evidence')
    return {'admitted':True,'scope':'Descriptive fit to the reported list;not validated material/component lifetime.'}


def observations(values):
    if len(values)<2:raise ValueError('at least two lifetimes required')
    data=[D(str(x)) for x in values]
    if any(not x.is_finite() or x<=0 for x in data) or min(data)==max(data):raise ValueError('positive nondegenerate finite data required')
    return data


def pi():
    with localcontext(CTX):
        def atan(x):
            return sum(((-1 if j%2 else 1)*x**(2*j+1)/D(2*j+1) for j in range(128)),D(0))
        return 16*atan(D(1)/5)-4*atan(D(1)/239)


def fit(values):
    with localcontext(CTX):
        data=observations(values);logs=[x.ln() for x in data];n=D(len(data));mu=sum(logs,D(0))/n
        variance=sum(((x-mu)**2 for x in logs),D(0))/n;sigma=variance.sqrt()
        log2pi=(2*pi()).ln()
        ln_ll=-n*(sigma.ln()+log2pi/2)-sum(logs,D(0))-sum(((x-mu)**2/(2*variance) for x in logs),D(0))
        maximum=max(logs)
        def score(k):
            weights=[(k*(x-maximum)).exp() for x in logs];total=sum(weights,D(0))
            return 1/k+mu-sum((w*x for w,x in zip(weights,logs)),D(0))/total
        lo,hi=D('.001'),D('1000')
        if not score(lo)>0>score(hi):raise ValueError('Weibull root outside registered positive bracket')
        for _ in range(160):
            middle=(lo+hi)/2
            if score(middle)>0:lo=middle
            else:hi=middle
        shape=(lo+hi)/2
        if score(shape).copy_abs()>D('1e-35'):raise ValueError('Weibull score residual gate failed')
        weights=[(shape*(x-maximum)).exp() for x in logs]
        log_scale=maximum+(sum(weights,D(0))/n).ln()/shape;scale=log_scale.exp()
        exponentials=[(shape*(x-log_scale)).exp() for x in logs]
        if (sum(exponentials,D(0))-n).copy_abs()>D('1e-35'):raise ValueError('Weibull scale-score gate failed')
        wb_ll=n*shape.ln()-n*shape*log_scale+(shape-1)*sum(logs,D(0))-sum(exponentials,D(0))
        return {'lognormal':{'mu_ln_cycles':str(mu),'sigma_ln_cycles':str(sigma),'log_likelihood_per_cycle_density':str(ln_ll),
                             'AIC':str(4-2*ln_ll),'BIC':str(2*n.ln()-2*ln_ll)},
                'weibull':{'shape':str(shape),'scale_cycles':str(scale),'shape_root_bracket':[str(lo),str(hi)],
                           'shape_score_residual':str(score(shape)),'log_likelihood_per_cycle_density':str(wb_ll),
                           'AIC':str(4-2*wb_ll),'BIC':str(2*n.ln()-2*wb_ll)}}


def quantiles(fitted,probabilities):
    with localcontext(CTX):
        result=[]
        for probability in probabilities:
            p=F(probability)
            if not F(1,10000)<=p<=F(1,2):raise ValueError('registered lower-tail probability domain')
            pd=D(p.numerator)/D(p.denominator);z=NormalDist().inv_cdf(float(p))
            if abs((1+erf(z/sqrt(2)))/2-float(p))>1e-12:raise ValueError('normal inverse-CDF residual gate failed')
            ln=fitted['lognormal'];wb=fitted['weibull']
            lq=(D(ln['mu_ln_cycles'])+D(ln['sigma_ln_cycles'])*D.from_float(z)).exp()
            wq=D(wb['scale_cycles'])*((-(1-pd).ln()).ln()/D(wb['shape'])).exp()
            result.append({'failure_probability_exact':str(p),'normal_quantile_binary64':repr(z),
                           'lognormal_cycles':str(lq),'weibull_cycles':str(wq),'empirical_tail_validation':False})
        return result


def binomial_tail(n,k,p):
    p=F(p)
    if type(n) is not int or type(k) is not int or not 1<=n<=256 or not 1<=k<=n or not 0<p<1:raise ValueError('bounded binomial domain')
    return sum((F(comb(n,j))*p**j*(1-p)**(n-j) for j in range(k,n+1)),F(0))


def minimum_n(p,confidence):
    p,c=F(p),F(confidence)
    if not 0<p<1 or not 0<c<1:raise ValueError('interior probability/confidence required')
    def enough(n):return (1-p)**n<=1-c
    lo,hi=0,1
    while not enough(hi):
        lo,hi=hi,2*hi
        if hi>16384:raise ValueError('sample-design integer budget exceeded')
    while hi-lo>1:
        mid=(lo+hi)//2
        if enough(mid):hi=mid
        else:lo=mid
    return hi


def order_statistic_rows(values,probabilities,confidences):
    data=sorted(values);n=len(data);result=[]
    for p in probabilities:
        p=F(p);tails={k:binomial_tail(n,k,p) for k in range(1,n+1)}
        for confidence in confidences:
            c=F(confidence);eligible=[k for k,value in tails.items() if value>=c];rank=max(eligible) if eligible else None
            result.append({'failure_probability_exact':str(p),'confidence_target_exact':str(c),'hypothetical_n':n,
                           'largest_supported_rank_under_iid_continuous':rank,
                           'nominal_printed_order_coordinate_cycles':data[rank-1] if rank else None,
                           'sample_minimum_coverage_exact':str(tails[1]),'rank_coverage_exact':str(tails[rank]) if rank else None,
                           'minimum_iid_n_for_sample_minimum':minimum_n(p,c),
                           'status':'HYPOTHETICAL_RANK_SUPPORTED' if rank else 'NO_POSITIVE_RANK_SUPPORT',
                           'empirical_confidence_claim_admitted':False})
    return result
