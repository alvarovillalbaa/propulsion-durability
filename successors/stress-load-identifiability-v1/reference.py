"""Separate Decimal80 load reconstruction and adjacent-band contact solution."""

from decimal import Decimal as D,localcontext


def force_box(stress,width,thickness,kind,ratio,area_relative_error,stress_half_token):
    with localcontext() as ctx:
        ctx.prec=80;s,w,t,r,e,h=map(D,(stress,width,thickness,ratio,area_relative_error,stress_half_token))
        # Reconstruct max from the two simultaneous equations defining each stress label.
        if kind=='maximum':high=s
        elif kind=='mean':high=s/((1+r)/2)
        elif kind=='amplitude':high=s/((1-r)/2)
        else:raise ValueError('reference stress label')
        multiplier=high/s;lower=w*t*(1-e)*(s-h)*1000*multiplier;upper=w*t*(1+e)*(s+h)*1000*multiplier
        result={}
        for name,factor in [('maximum',D(1)),('minimum',r),('mean',(1+r)/2),('amplitude',(1-r)/2)]:
            result[name+'_lbf']=[str(lower*factor),str(upper*factor)]
            result[name+'_N']=[str(lower*factor*D('4.4482216152605')),str(upper*factor*D('4.4482216152605'))]
        return result


def discrimination(boxes):
    with localcontext() as ctx:
        ctx.prec=80;ordered=sorted(boxes,key=lambda b:sum(map(D,b['bounds']['maximum_N'])));contacts=[]
        for left,right in zip(ordered,ordered[1:]):
            a=D(left['bounds']['maximum_N'][1]);b=D(right['bounds']['maximum_N'][0]);critical=max(D(0),(b-a)/(a+b))
            contacts.append({'left':left['hypothesis_id'],'right':right['hypothesis_id'],'critical_error':critical})
        result=min(contacts,key=lambda v:v['critical_error']);result['all_zero_error_bands_disjoint']=all(D(a['bounds']['maximum_N'][1])<D(b['bounds']['maximum_N'][0]) for a,b in zip(ordered,ordered[1:]));return result
