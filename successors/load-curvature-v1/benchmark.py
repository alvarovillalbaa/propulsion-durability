"""Enclose the minimax coordinate error of the literal published rate law."""
from fractions import Fraction as Q

import record


def rate_enclosure(gamma, specification):
    p = Q(specification['exponent'])
    amplitude = 1000*Q(specification['coefficient_mm_per_cycle'])
    base = gamma*(1-Q(specification['moment_ratio']))
    bits = specification['power_grid_bits']
    record.need(0 < base < 1 and 0 < p and 1 <= bits <= 80,'positive benchmark domain')
    denominator = 1 << bits
    exact_power = base**p.numerator
    lower,upper = 0,denominator
    while upper-lower > 1:
        m = (lower+upper)//2
        if Q(m,denominator)**p.denominator <= exact_power:
            lower = m
        else:
            upper = m
    return amplitude*Q(lower,denominator),amplitude*Q(upper,denominator)


def original_rows(blocks, rates, t):
    intervals, prefix_lo, prefix_hi = [],[Q(0)],[Q(0)]
    for i,b in enumerate(blocks):
        r = rates[b['gamma']]
        origin = b['points'][0][1]
        residuals = [(Q(y,10000)-r*Q(n-origin,1000),j) for j,n,y in b['points']]
        low,high = max(residuals),min(residuals)
        intervals.append((low,high))
        if i+1 < len(blocks):
            following = blocks[i+1]
            next_rate = rates[following['gamma']]
            end = b['points'][-1][1]
            gap = Q(following['points'][0][1]-end,1000)
            a,z = sorted((r,next_rate))
            duration = r*Q(end-origin,1000)
            prefix_lo.append(prefix_lo[-1]+duration+gap*((1-t)*a+t*z))
            prefix_hi.append(prefix_hi[-1]+duration+gap*(t*a+(1-t)*z))
    return intervals,prefix_lo,prefix_hi


def midpoint_optimum(blocks,rates,t):
    intervals,lo,hi = original_rows(blocks,rates,t)
    best, proof = Q(0),None
    for i,(left_low,left_high) in enumerate(intervals):
        for j in range(i,len(intervals)):
            right_low,right_high = intervals[j]
            candidates = [(right_low[0]-left_high[0]-(hi[j]-hi[i]),right_low[1],left_high[1],'upper'),
                          (left_low[0]-right_high[0]+(lo[j]-lo[i]),left_low[1],right_high[1],'lower')]
            for gap,maximum,minimum,side in candidates:
                if gap > best:
                    best = gap
                    proof = {'left':blocks[i]['block_id'],'right':blocks[j]['block_id'],
                             'max_residual_row':maximum,'min_residual_row':minimum,'bridge_side':side}
    return best/2,proof


def run(p,blocks):
    specification = p['paris']
    names = sorted({b['record'] for b in blocks})
    levels = sorted({b['gamma'] for b in blocks})
    record.need(len(names) == 2 and len(levels) == 8,'registered benchmark records and loads')
    bounds = {g:rate_enclosure(g,specification) for g in levels}
    rates = {g:sum(v)/2 for g,v in bounds.items()}
    radius = max((hi-lo)/2 for lo,hi in bounds.values())
    roles = []
    for name in names:
        local = [b for b in blocks if b['record'] == name]
        elapsed = Q(local[-1]['points'][-1][1]-local[0]['points'][0][1],1000)
        for margin in p['margins']:
            error,pair = midpoint_optimum(local,rates,Q(margin))
            bound = radius*elapsed
            roles.append({'record':name,'margin':margin,'midpoint_optimum_mm':error,'binding_source_pair':pair,
                          'literal_parameter_optimum_enclosure_mm':[max(0,error-bound),error+bound],
                          'rate_enclosure_propagation_mm':bound})
    return {'parameters':specification,'rate_enclosure_mm_per_1000':{str(g):v for g,v in bounds.items()},'roles':roles}
