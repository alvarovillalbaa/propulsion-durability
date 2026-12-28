"""Global uniform count-adjustment bounds with linear feasibility certificates."""
from collections import Counter
from fractions import Fraction as Q
import history_shape as shape

def bounds(ns,error):return [max(Q(0),n-error) for n in ns],[n+error for n in ns]

def domain(ns,error):
    lo,hi=bounds(ns,error);minimum=lo[4]-hi[0];maximum=hi[4]-lo[0];assert maximum>0
    if minimum<=0:return Q(0),Q(1)
    return max(Q(0),max(Q(0),lo[4]-hi[2])/maximum),min(Q(1),(hi[4]-lo[2])/minimum)

def constraints(lo,hi,fs,robust):
    lower_index,upper_index=(0,1) if robust else (1,0)
    result=[]
    for i in [-1,0,1,2,3,4]:
        fi=Q(0) if i==-1 else fs[i][lower_index];li=Q(0) if i==-1 else lo[i]
        for j in range(5):result.append((i,j,fs[j][upper_index]-fi,hi[j]-li))
    return result

def linear_box(lo,hi,fs,robust):
    lower=Q(0);upper=None;lp=None;up=None
    for i,j,a,b in constraints(lo,hi,fs,robust):
        if a==0:
            if b<0:return {'kind':'ZERO_COEFFICIENT','pair':[i,j]}
        elif a>0:
            value=b/a
            if upper is None or value<upper:upper=value;up=[i,j]
        else:
            value=b/a
            if value>lower:lower=value;lp=[i,j]
    assert upper is not None
    if lower>upper:return {'kind':'CROSSED_SPAN_BOUNDS','lower_pair':lp,'upper_pair':up}
    span=(lower+upper)/2;assert span>=0
    index=0 if robust else 1;opposite=1 if robust else 0
    a0=max([Q(0)]+[lo[i]-span*fs[i][index] for i in range(5)]);a1=min(hi[i]-span*fs[i][opposite] for i in range(5))
    assert a0<=a1
    return {'kind':'FEASIBLE','offset_cycles':(a0+a1)/2,'span_cycles':span}

def primal(ns,u,offset,span):
    fs=shape.point(u);pred=[(offset+span*a,offset+span*b) for a,b in fs]
    error=max(abs(v-n) for n,p in zip(ns,pred,strict=True) for v in p)
    return {'u':u,'offset_cycles':offset,'span_cycles':span,'shape':fs,'predicted_cycles':pred,'error_upper_cycles':error}

def finite_witness(ns,closed,budget,slack):
    u=closed['u'];offset=closed['offset_cycles'];span=closed['span_cycles']
    if 0<u<1 and span>0:
        out=primal(ns,u,offset,span);assert out['error_upper_cycles']<=budget;return out
    if span==0:span=min(Q(1),slack/4)
    for exponent in [4,8,16,32,64,128,256]:
        candidate=Q(1,2**exponent) if u==0 else 1-Q(1,2**exponent) if u==1 else u
        out=primal(ns,candidate,offset,span)
        if out['error_upper_cycles']<=budget+slack:return out
    raise ArithmeticError('finite closure approximation cap')

def invariant(ns,error):
    lo,hi=bounds(ns,error);increments=[(max(Q(0),lo[i+1]-hi[i]),hi[i+1]-lo[i]) for i in range(4)]
    assert all(b>=0 for a,b in increments)
    left=(increments[0][0]*increments[3][0],increments[0][1]*increments[3][1]);right=(increments[1][0]*increments[2][0],increments[1][1]*increments[2][1])
    if left[1]<right[0] or right[1]<left[0]:return {'kind':'SCALED_INCREMENT_EXCLUSION','increments':increments,'left_product':left,'right_product':right}
    return None

def oracle(ns,error,settings):
    shortcut=invariant(ns,error)
    if shortcut:return 'EXCLUDED',shortcut,0
    lo,hi=bounds(ns,error);a,b=domain(ns,error);leaves=[];nodes=0;unknown=False
    seed=(ns[4]-ns[2])/(ns[4]-ns[0]);probes=sorted({a,b,(a+b)/2}|({seed} if a<=seed<=b else set()))
    def witness(u):
        solved=linear_box(lo,hi,shape.point(u),True)
        if solved['kind']=='FEASIBLE':return {'u':u,'offset_cycles':solved['offset_cycles'],'span_cycles':solved['span_cycles']}
        return None
    for u in probes:
        found=witness(u)
        if found:return 'FINITE' if 0<u<1 and found['span_cycles']>0 else 'CLOSED',found,nodes
    def visit(l,r,depth):
        nonlocal nodes,unknown
        nodes+=1
        if nodes>settings['oracle_node_cap'] or depth>settings['oracle_depth_cap']:unknown=True;return None
        fs=shape.box(l,r);certificate=linear_box(lo,hi,fs,False)
        if certificate['kind']!='FEASIBLE':leaves.append({'left':l,'right':r,'shape':fs,'dual':certificate});return None
        middle=(l+r)/2;found=witness(middle)
        if found:return found
        if l==r:unknown=True;return None
        return visit(l,middle,depth+1) or visit(middle,r,depth+1)
    found=visit(a,b,0)
    if found:return 'FINITE' if 0<found['u']<1 and found['span_cycles']>0 else 'CLOSED',found,nodes
    if unknown:return 'UNKNOWN',{'kind':'RESOURCE_OR_NUMERIC_WIDTH','nodes':nodes},nodes
    return 'EXCLUDED',{'kind':'PARAMETER_COVER','domain':[a,b],'leaves':leaves},nodes

def trial_budget(value,settings):
    quantum=Q(settings['budget_quantum_cycles']);assert 0<quantum<Q(settings['error_gap_cycles'])/4
    scaled=value/quantum;return (scaled.numerator//scaled.denominator)*quantum

def fit(values,settings):
    ns=tuple(map(Q,values));assert len(ns)==5 and 0<=ns[0]<ns[1]<ns[2]<ns[3]<ns[4]
    seed=(ns[4]-ns[2])/(ns[4]-ns[0]);candidates=[primal(ns,u,ns[0],ns[4]-ns[0]) for u in sorted({Q(1,2),Q(5,6),seed})]
    best=min(candidates,key=lambda x:x['error_upper_cycles']);low=Q(0);high=best['error_upper_cycles'];proof=None;calls=Counter();total_nodes=0;iterations=0;tol=Q(settings['error_gap_cycles'])
    while high-low>tol and iterations<settings['fit_iteration_cap']:
        iterations+=1;middle=(low+high)/2;progress=False
        for budget in [trial_budget(v,settings) for v in [middle,max(low,middle-tol/4),min(high,middle+tol/4)]]:
            if budget<=low or budget>=high:continue
            status,obj,nodes=oracle(ns,budget,settings);calls[status]+=1;total_nodes+=nodes
            if status=='EXCLUDED':low=budget;proof={'budget_cycles':budget,**obj};progress=True;break
            if status in ['FINITE','CLOSED']:
                candidate=finite_witness(ns,obj,budget,tol/16)
                if candidate['error_upper_cycles']<high:best=candidate;high=best['error_upper_cycles'];progress=True;break
        if not progress:break
    assert 0<=low<=high and 0<best['u']<1 and best['span_cycles']>0
    status='EXACT_REPORTED_COORDINATE_FIT' if high==0 else 'GLOBAL_DISCREPANCY_ENCLOSED' if high-low<=tol else 'GLOBAL_DISCREPANCY_UNRESOLVED'
    return {'status':status,'minimum_error_interval_cycles':[low,high],'witness':best,'lower_proof':proof,
        'positive_adjustment_lower_bound':low>0,'oracle_calls':dict(calls),'oracle_nodes':total_nodes,'iterations':iterations,'numerical_gap_cycles':high-low}
