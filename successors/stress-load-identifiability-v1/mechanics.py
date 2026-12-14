"""Exact rational nominal-load inversion and robust observation separation."""

from fractions import Fraction as F
from itertools import combinations

LBF_TO_N=F(45359237,100000000)*F(980665,100000)
KINDS=('maximum','mean','amplitude')


def peak_multiplier(kind,ratio):
    ratio=F(ratio)
    if not 0<=ratio<1:raise ValueError('registered positive-cycle ratio domain required')
    if kind=='maximum':return F(1)
    if kind=='mean':return 2/(1+ratio)
    if kind=='amplitude':return 2/(1-ratio)
    raise ValueError('unknown stress-coordinate interpretation')


def force_box(stress,width,thickness,kind,ratio,area_relative_error='0',stress_half_token='0'):
    stress,width,thickness,ratio,error,half=map(F,(stress,width,thickness,ratio,area_relative_error,stress_half_token))
    if min(stress,width,thickness)<=0 or not 0<=error<1 or not 0<=half<stress:raise ValueError('positive nominal geometry and bounded authored errors required')
    area=width*thickness;scale=1000*area*peak_multiplier(kind,ratio)
    lo=scale*(stress-half)*(1-error);hi=scale*(stress+half)*(1+error)
    result={}
    for key,factor in [('maximum',F(1)),('minimum',ratio),('mean',(1+ratio)/2),('amplitude',(1-ratio)/2)]:
        result[key+'_lbf']=[str(lo*factor),str(hi*factor)]
        result[key+'_N']=[str(lo*factor*LBF_TO_N),str(hi*factor*LBF_TO_N)]
    return {'nominal_area_in2':str(area),'peak_multiplier':str(peak_multiplier(kind,ratio)),'bounds':result}


def observation_band(box,error):
    error=F(error)
    if not 0<=error<1:raise ValueError('relative force-reading error must lie in[0,1)')
    lo,hi=map(F,box['bounds']['maximum_N'])
    return lo*(1-error),hi*(1+error)


def overlap(a,b):
    lo,hi=max(a[0],b[0]),min(a[1],b[1])
    return None if lo>hi else (lo,hi)


def discrimination(boxes,errors):
    if len(boxes)<2 or len({b['hypothesis_id'] for b in boxes})!=len(boxes):raise ValueError('distinct hypothesis set required')
    if any(F(b['bounds']['maximum_N'][0])<=0 or F(b['bounds']['maximum_N'][1])<F(b['bounds']['maximum_N'][0]) for b in boxes):raise ValueError('ordered positive force predictions required')
    ordered=sorted(boxes,key=lambda b:sum(map(F,b['bounds']['maximum_N'])))
    pairs=[]
    for left,right in combinations(ordered,2):
        upper=F(left['bounds']['maximum_N'][1]);lower=F(right['bounds']['maximum_N'][0])
        critical=max(F(0),(lower-upper)/(lower+upper))
        pairs.append({'left':left['hypothesis_id'],'right':right['hypothesis_id'],'critical_error':str(critical)})
    closest=min(pairs,key=lambda v:F(v['critical_error']));limit=F(closest['critical_error']);by_id={b['hypothesis_id']:b for b in boxes}
    boundary=overlap(observation_band(by_id[closest['left']],limit),observation_band(by_id[closest['right']],limit))
    if boundary is None:raise ArithmeticError('touching-observation witness absent')
    checks=[]
    for raw_error in errors:
        error=F(raw_error);ambiguities=[]
        for pair in pairs:
            intersection=overlap(observation_band(by_id[pair['left']],error),observation_band(by_id[pair['right']],error))
            if intersection is not None:ambiguities.append({'left':pair['left'],'right':pair['right'],'measurement_witness_N':str(sum(intersection)/2)})
        checks.append({'relative_force_reading_error':str(error),'all_hypotheses_separated':not ambiguities,'ambiguities':ambiguities})
    return {'critical_relative_force_reading_error':str(limit),'strict_requirement':'error<critical;closed interval contact is ambiguous',
            'closest_pair':closest,'critical_measurement_witness_N':str(sum(boundary)/2),'pair_thresholds':pairs,'error_budget_checks':checks}
