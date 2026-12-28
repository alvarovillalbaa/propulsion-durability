"""All-margin excess bounds from the old exact primal and face proof."""
from fractions import Fraction as Q

import record


def geometry(closed,opened):
    proof=opened['nonattainment_certificate']
    terms={r['row_id']:Q(r['weight']) for r in closed['dual_support']}
    reduced={n:sum(Q(r['weight'])*Q(r['coefficients'].get(n,0)) for r in closed['dual_support'])+int(n=='E')
        for n in closed['layout']['variables']}
    ratios=[Q(0)]
    objective=Q(0)
    for name,value in proof['equality_weights'].items():
        q=Q(value)
        if name=='optimal_E':
            objective=q
        elif name.startswith('zero:'):
            ratios.append(q/reduced[name[5:]])
        else:
            ratios.append(-q/terms[name])
    k=max(Q(0),objective+max(ratios))
    delta=Q(proof['opposite_slack_lower_bound_mm'])
    edge=terms[proof['forced_tight_edge']]
    record.need(delta>0 and edge>0,'positive old edge and opposite margin')
    base,seed=opened['profiles'][:2]
    record.need(base['label']=='closed_optimum' and seed['label']=='midpoint_seed','bound source witnesses')
    E,Es=Q(base['allowance_mm']),Q(seed['allowance_mm'])
    record.need(E==Q(closed['minimum_adjustment_mm']) and Es>E,'seed is a finite upper profile')
    def jump(profile,bridge):
        rates={block['block_id']:Q(block['rate_mm_cycle']) for block in profile['witness']['blocks']}
        return (bridge['gap_upper_N']-bridge['gap_lower_N'])*abs(rates[bridge['left_block']]-rates[bridge['right_block']])
    ratios=[]
    for a,b in zip(base['witness']['bridges'],seed['witness']['bridges'],strict=True):
        record.need(all(a[k]==b[k] for k in ['left_block','right_block','gap_lower_N','gap_upper_N']),'same source gap endpoints')
        old,mid=jump(base,a),jump(seed,b)
        record.need(mid>0 or old==0,'seed offers positive mass on every changing gap')
        ratios.append(old/mid if mid else Q(0))
    M=max(ratios)
    record.need(M>0,'old optimum has a changing-rate gap')
    return {'opposite_margin_mm':delta,'edge_dual_weight':edge,'off_face_loss_factor':k,'old_allowance_mm':E,
        'seed_allowance_mm':Es,'largest_jump_ratio':M,'excess_right_lower_slope_mm':edge*delta,
        'excess_right_upper_slope_mm':2*M*(Es-E)}


def interval(g,t):
    t=Q(t)
    record.need(0<=t<=Q(1,2),'margin in closed half interval')
    E,Es,delta,y,k,M=[Q(g[n]) for n in ['old_allowance_mm','seed_allowance_mm','opposite_margin_mm',
        'edge_dual_weight','off_face_loss_factor','largest_jump_ratio']]
    weight=t*M/(t*M+Q(1,2)-t)
    return E+t*delta/((1-t)/y+t*k),E+weight*(Es-E)
