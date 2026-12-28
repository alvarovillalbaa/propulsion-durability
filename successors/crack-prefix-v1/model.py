"""Anonymous two-event inputs, rational linear/log-linear time extrapolation."""
from fractions import Fraction as Q
from functools import lru_cache
import re

TARGETS=['1/2','1','5/2']
ARMS=['constant_surface_rate','constant_log_surface_rate']


def make_prefix(row):
    cells=[row['source_fields'][k] for k in ['N_at_0.1mm','N_at_0.2mm']]
    if any(c['status']!='REPORTED_VALUE' for c in cells):return None
    payload={'schema':'crack-prefix/1','units':{'surface_coordinate':'mm','cycles':'cycle'},
        'events':[{'surface_c_mm_exact':x,'cycles_exact':c['value_exact']} for x,c in zip(['1/10','1/5'],cells,strict=True)]}
    checked_prefix(payload)
    return payload


def checked_prefix(payload):
    if not isinstance(payload,dict) or set(payload)!={'schema','units','events'} or payload['schema']!='crack-prefix/1':raise ValueError('strict anonymous prefix')
    if payload['units']!={'surface_coordinate':'mm','cycles':'cycle'} or not isinstance(payload['events'],list) or len(payload['events'])!=2:raise ValueError('prefix units/events')
    ns=[]
    for event,x in zip(payload['events'],['1/10','1/5'],strict=True):
        if not isinstance(event,dict) or set(event)!={'surface_c_mm_exact','cycles_exact'} or event['surface_c_mm_exact']!=x:raise ValueError('fixed known lengths')
        n=event['cycles_exact']
        if not isinstance(n,str) or not re.fullmatch(r'(?:0|[1-9][0-9]*)',n):raise ValueError('nonnegative integer event cycles')
        ns.append(Q(n))
    if ns[1]<=ns[0]:raise ValueError('strict event chronology')
    return ns


def quantize(pair):
    scale=2**96;l,h=pair
    return [Q(l.numerator*scale//l.denominator,scale),Q(-((-h.numerator*scale)//h.denominator),scale)]


def log_unit(q):
    # q in [1,2]; positive atanh series with an explicit geometric tail.
    if not 1<=q<=2:raise ValueError('unit logarithm domain')
    z=(q-1)/(q+1);s=2*sum((z**(2*k+1)/Q(2*k+1) for k in range(48)),Q(0))
    tail=2*z**97/(97*(1-z*z))
    return [s,s+tail]


def log(q):
    if q<=0:raise ValueError('positive logarithm domain')
    e=0
    while q>2:q/=2;e+=1
    while q<1:q*=2;e-=1
    a=log_unit(q);b=log_unit(Q(2));return [a[0]+min(e*b[0],e*b[1]),a[1]+max(e*b[0],e*b[1])]


@lru_cache(maxsize=6)
def factor(arm,target):
    if arm not in ARMS or target not in TARGETS:raise ValueError('registered arm/target')
    c=Q(target)
    if arm==ARMS[0]:return ((c-Q(1,5))/Q(1,10),)*2
    top=log(c/Q(1,5));bottom=log(Q(2));return tuple(quantize([top[0]/bottom[1],top[1]/bottom[0]]))


def predict(payload,arm,target):
    n1,n2=checked_prefix(payload);delta=n2-n1;f=factor(arm,target)
    elapsed=[delta*x for x in f]
    if elapsed[1]-elapsed[0]>Q(1,10**20):raise ValueError('arithmetic width gate')
    return {'cutoff_cycles_exact':str(n2),'elapsed_cycles':[str(x) for x in elapsed],'reach_cycles':[str(n2+x) for x in elapsed]}


def abs_box(pair):
    l,h=pair
    return [Q(0) if l<=0<=h else min(abs(l),abs(h)),max(abs(l),abs(h))]


def diagnostic(pair):
    if pair[1]<=Q(1,10):return 'WITHIN_10_PERCENT'
    if pair[0]>Q(1,10):return 'OUTSIDE_10_PERCENT'
    return 'UNRESOLVED'


def evaluate(prediction,source_outcome,life):
    out={'status':'MISSING_PREFIX','observed_elapsed_cycles_exact':None,'error_cycles':None,'elapsed_relative_absolute_error':None,
        'total_relative_absolute_error':None,'elapsed_diagnostic':'NOT_SCORED','total_diagnostic':'NOT_SCORED','fracture_order':'NOT_APPLICABLE'}
    if prediction is None:return out
    out['status']={'REPORTED_VALUE':'OBSERVED_REACH_SCORED','FAILED_BEFORE_REACH':'FRACTURE_BEFORE_REACH_UNSCORED',
        'MEASUREMENT_LOST':'MEASUREMENT_LOST_UNSCORED','NOT_REPORTED':'NOT_REPORTED_UNSCORED'}[source_outcome['status']]
    p=list(map(Q,prediction['reach_cycles']));cut=Q(prediction['cutoff_cycles_exact'])
    if source_outcome['status']=='REPORTED_VALUE':
        observed=Q(source_outcome['value_exact']);elapsed=observed-cut
        if elapsed<=0:raise ValueError('future outcome chronology')
        error=[x-observed for x in p];absolute=abs_box(error);rel=[x/elapsed for x in absolute];total=[x/observed for x in absolute]
        out.update(observed_elapsed_cycles_exact=str(elapsed),error_cycles=list(map(str,error)),elapsed_relative_absolute_error=list(map(str,rel)),
            total_relative_absolute_error=list(map(str,total)),elapsed_diagnostic=diagnostic(rel),total_diagnostic=diagnostic(total))
    elif source_outcome['status']=='FAILED_BEFORE_REACH':
        if life['status']!='REPORTED_VALUE':raise ValueError('failure comparison needs observed failure')
        nf=Q(life['value_exact'])
        if p[1]<nf:order='BEFORE_REPORTED_FRACTURE_CONFLICT'
        elif p[0]>nf:order='AFTER_REPORTED_FRACTURE_UNSCORED'
        elif p==[nf,nf]:order='SAME_PRINTED_CYCLE_UNRESOLVED'
        else:order='NUMERIC_ORDER_UNRESOLVED'
        out['fracture_order']=order
    return out
