"""Solve the convex, concave and affine rate restrictions exactly."""
from collections import Counter
from fractions import Fraction as Q
import sys

import benchmark
import record

sys.path.append(str(record.PRIOR_KERNEL))
import linear

parent_math = record.module('_load_curvature_trimmed_rows',record.PRIOR_KERNEL/'study.py')
OBJECTIVE = {'E':Q(-1)}


def curvature_rows(layout, shape):
    signs = {'convex':[1],'concave':[-1],'affine':[1,-1]}[shape]
    groups = layout['groups']
    for left,mid,right in zip(groups,groups[1:],groups[2:]):
        if left['scope'] != right['scope']:
            continue
        a,b,c = (Q(g['gamma']) for g in (left,mid,right))
        record.need(a<b<c,'strict ordered nominal knots')
        factors = [(b-c)/(c-a),Q(1),(a-b)/(c-a)]
        variables = [g['variable'] for g in (left,mid,right)]
        for sign in signs:
            yield {'row_id':f"C:{mid['scope']}:{mid['gamma']}:{sign}",'kind':'RATE_CURVATURE',
                   'scope':mid['scope'],'middle_gamma':mid['gamma'],'sign':sign,
                   'coefficients':dict(zip(variables,[sign*v for v in factors],strict=True)),'bound':Q(0)}


def compose(model, layout, rows, individuals):
    limiting = max(individuals,key=lambda x: x['minimum_mm'])
    e = limiting['minimum_mm']
    primal, rates = {'E':e}, {}
    for case in individuals:
        x,lay = case['primal'],case['layout']
        for block in lay['blocks']:
            v = block['variable']
            primal[v] = x[v]+e-x['E']
        for rate in lay['groups']:
            rates[rate['scope'],rate['gamma']] = x[rate['variable']]
    for rate in layout['groups']:
        primal[rate['variable']] = rates[rate['scope'],rate['gamma']]
    lookup = {r['row_id']:r for r in rows}
    dual = [{**lookup[r['row_id']],'weight':r['weight']} for r in limiting['dual']]
    model.validate(layout,rows,primal,dual)
    binding = {'composed_from':[a['scope'] for a in individuals],'limiting_scope':limiting['scope']}
    return primal,dual,binding


def counts(cases):
    return {'roles':len(cases),'unchanged_optima':dict(Counter(x['shape'] for x in cases if x['penalty_mm'] == 0)),
            'strict_penalties':dict(Counter(x['shape'] for x in cases if x['penalty_mm'] > 0)),
            'source_prediction_checks':sum(x['profile']['source_point_checks'] for x in cases),
            'bridge_checks':sum(x['profile']['bridge_checks'] for x in cases),
            'dual_support_rows':sum(len(x['dual']) for x in cases),
            'discovered_roles':sum('path' in x['basis'] for x in cases),
            'basis_attempts':sum(x['basis'].get('attempts',0) for x in cases),
            'basis_refusals':sum(x['basis'].get('refusals',0) for x in cases)}


def run(pin,p,capture):
    specs,previous,manifest,ledger,blocks = record.source(p)
    model,simplex = [record.margin.ancestor(n) for n in ('model','simplex')]
    with record.margin.open_record.old_modules() as old:
        hulls = old.parent()['block_hulls']
    models = {k:model.row_list(s,blocks,hulls) for k,s in specs.items()}
    cases = []
    for mi, margin in enumerate(p['margins']):
        t = Q(margin)
        for shape in p['shapes']:
            group = []
            for i,(key,spec) in enumerate(specs.items()):
                lay,full = models[key]
                record.need(record.pack(lay) == spec['layout'],'same source model')
                rows = parent_math.trimmed_rows(full,t)+list(curvature_rows(lay,shape))
                if key == record.POOLED:
                    x,dual,basis = compose(model,lay,rows,group)
                else:
                    x,dual,basis = linear.discover(model,simplex,lay['variables'],rows,OBJECTIVE,
                                                   f'm{mi}-{shape}-c{i}',p,capture)
                base = Q(previous[margin,key]['minimum_mm'])
                record.need(x['E'] >= base,'nested shape optimum')
                witness = model.witness(spec,lay,x,blocks)
                for bridge in witness['bridges']:
                    a,b,s = [bridge[k] for k in ('gap_lower_N','gap_upper_N','chosen_switch_N')]
                    record.need(a+t*(b-a)<=s<=b-t*(b-a),'trimmed switch')
                group.append({'scope':key,'margin':margin,'shape':shape,'minimum_mm':x['E'],'ordered_minimum_mm':base,
                    'penalty_mm':x['E']-base,'primal':x,'layout':lay,'dual':dual,'basis':basis,
                    'profile':{'source_point_checks':witness['source_point_checks'],'bridge_checks':len(witness['bridges']),
                               'witness_sha256':record.digest(witness)}})
            cases += group
    return {**record.header(pin,p,manifest,ledger),'cases':cases,'counts':counts(cases),
            'published_paris_comparison':benchmark.run(p,blocks),'unregistered_margins_exact':False}
