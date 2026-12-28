"""Audit the fixed-law root brackets and solve the reachable intercept chain."""
from fractions import Fraction as Q

import record


def verify(result,p,blocks):
    need = record.need
    specification = p['paris']
    need(result['parameters'] == specification,'published comparator identity')
    a,power,r = [Q(specification[k]) for k in ('coefficient_mm_per_cycle','exponent','moment_ratio')]
    a *= 1000
    spacing = Q(1,1 << specification['power_grid_bits'])
    levels = sorted({b['gamma'] for b in blocks})
    need(set(result['rate_enclosure_mm_per_1000']) == set(map(str,levels)),'complete root brackets')
    rates = {}
    for g in levels:
        lo,hi = map(Q,result['rate_enclosure_mm_per_1000'][str(g)])
        base = g*(1-r)
        need(0 <= lo < hi and (hi-lo)/a == spacing and (lo/a/spacing).denominator == 1 and
             (lo/a)**power.denominator <= base**power.numerator < (hi/a)**power.denominator,
             'exact rational root bracket')
        rates[g] = (lo+hi)/2
    need(list(rates.values()) == sorted(rates.values()),'increasing published rates')
    groups = {name:[b for b in blocks if b['record'] == name] for name in sorted({b['record'] for b in blocks})}
    expected = [(name,t) for name in groups for t in p['margins']]
    for role,(name,margin) in zip(result['roles'],expected,strict=True):
        need((role['record'],role['margin']) == (name,margin),'benchmark role identity')
        verify_role(role,Q(margin),groups[name],rates,a*spacing/2)
    return len(expected)


def verify_role(role,t,blocks,rates,radius):
    need = record.need
    e = Q(role['midpoint_optimum_mm'])
    corridors,links = {},[]
    previous = None
    for b in blocks:
        v = rates[b['gamma']]/1000
        start = b['points'][0][1]
        end = b['points'][-1][1]
        offsets = {j:Q(y,10000)-v*(n-start) for j,n,y in b['points']}
        current = max(offsets.values())-e,min(offsets.values())+e
        corridors[b['block_id']] = offsets
        if previous is not None:
            end_old,w,finished = previous
            duration,delta = finished,(start-end_old)
            left = delta*(t*w+(1-t)*v)+duration
            right = delta*((1-t)*w+t*v)+duration
            bridge = min(left,right),max(left,right)
            links.append(bridge)
            current = max(current[0],feasible[0]+bridge[0]),min(current[1],feasible[1]+bridge[1])
        need(current[0] <= current[1],'reachable intercept path exists')
        feasible = current
        previous = end,v,v*(end-start)
    pair = role['binding_source_pair']
    need(e > 0 and pair is not None,'positive fixed-law error')
    keys = list(corridors)
    left,right = pair['left'],pair['right']
    i,j = keys.index(left),keys.index(right)
    need(i <= j,'binding observations in source order')
    side = pair['bridge_side']
    need(side in ('lower','upper'),'registered obstruction direction')
    maximum,minimum = (right,left) if side == 'upper' else (left,right)
    offset_max = corridors[maximum][pair['max_residual_row']]
    offset_min = corridors[minimum][pair['min_residual_row']]
    bridge = sum(row[1] for row in links[i:j]) if side == 'upper' else -sum(row[0] for row in links[i:j])
    need(offset_max-offset_min-bridge == 2*e,'binding pair proves least allowance')
    duration = Q(blocks[-1]['points'][-1][1]-blocks[0]['points'][0][1],1000)
    padding = duration*radius
    need(Q(role['rate_enclosure_propagation_mm']) == padding and
         list(map(Q,role['literal_parameter_optimum_enclosure_mm'])) == [max(0,e-padding),e+padding],
         'fixed-rate uncertainty propagation')
