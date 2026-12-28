"""Rebuild curvature and trimmed-gap dual rows from literal source records."""
from collections import Counter
from fractions import Fraction as Q

import benchmark_audit
import record

margin_audit = record.module('_load_curvature_margin_audit',record.margin.HERE/'audit.py')
proposal_reader = record.module('_load_curvature_proposal_audit',record.PRIOR_KERNEL/'audit.py')
signs = {'convex':(1,), 'concave':(-1,), 'affine':(1,-1)}


def curvature_row(ref, layout, shape):
    scope,gamma,sgn = ref['scope'],ref['middle_gamma'],ref['sign']
    local = sorted((g for g in layout['groups'] if g['scope'] == scope),key=lambda g:Q(g['gamma']))
    i = next(i for i,g in enumerate(local) if g['gamma'] == gamma)
    record.need(0<i<len(local)-1 and type(sgn) is int and sgn in signs[shape],'interior curvature constraint')
    l,m,r = local[i-1:i+2]
    a,b = Q(gamma)-Q(l['gamma']),Q(r['gamma'])-Q(gamma)
    normalization = sgn/(1/a+1/b)
    coef = {l['variable']:-normalization/a,m['variable']:Q(sgn),r['variable']:-normalization/b}
    return {'row_id':f'C:{scope}:{gamma}:{sgn}','kind':'RATE_CURVATURE','scope':scope,
            'middle_gamma':gamma,'sign':sgn,'coefficients':coef,'bound':Q(0)}


def check_curvature(x, layout, shape):
    scopes = {g['scope'] for g in layout['groups']}
    for scope in scopes:
        knots = sorted((Q(g['gamma']),x[g['variable']]) for g in layout['groups'] if g['scope'] == scope)
        slopes = [(b-a)/(g-f) for (f,a),(g,b) in zip(knots,knots[1:])]
        for left,right in zip(slopes,slopes[1:]):
            record.need(all(s*(left-right)<=0 for s in signs[shape]),'attaining slope restriction')


def verify_role(case, spec, t, shape, layout, blocks, source, profile_audit):
    need = record.need
    x = {n:Q(v) for n,v in case['primal'].items()}
    check_curvature(x,layout,shape)
    fit = profile_audit.evaluate(spec,layout,blocks,x,strict=t>0)
    for bridge in fit['bridges']:
        a,b,s = (bridge[k] for k in ('gap_lower_N','gap_upper_N','chosen_switch_N'))
        need(a+t*(b-a)<=s<=b-t*(b-a),'actual switch within timing scope')
    details = {'source_point_checks':fit['source_point_checks'],'bridge_checks':len(fit['bridges']),
               'witness_sha256':record.digest(fit)}
    need(details == case['profile'],'independent full-source predicted coordinates')
    required = Q(case['minimum_mm'])
    need(required == x['E'] and required >= 0,'matching primal objective')
    totals = dict.fromkeys(layout['variables'],Q(0))
    bound,seen = Q(0),set()
    for item in case['dual']:
        ref = (curvature_row(item,layout,shape) if item['kind'] == 'RATE_CURVATURE' else
               margin_audit.strengthened(item,layout,blocks,t,source))
        w = Q(item['weight'])
        need(record.pack({**ref,'weight':w}) == item and w>0 and ref['row_id'] not in seen,'source-backed positive dual row')
        seen.add(ref['row_id'])
        bound += w*ref['bound']
        for n,c in ref['coefficients'].items():
            totals[n] += w*c
    need(all(v >= -int(n=='E') for n,v in totals.items()) and -bound == required,'stationarity and exact objective equality')
    return details,seen


def verify(value, pin, study_sha, p):
    need = record.need
    specs,previous,manifest,ledger,blocks = record.source(p,lexical=True)
    head = record.header(pin,p,manifest,ledger)
    need(all(value[k] == record.pack(v) for k,v in head.items()) and
         value['unregistered_margins_exact'] is False,'registered scope')
    source, profiles = record.margin.ancestor('audit'),record.margin.open_audit()
    layouts = {name:source.layout_for(c,blocks) for name,c in specs.items()}
    for name, layout in layouts.items():
        need(record.pack(layout) == specs[name]['layout'],'independent source layout')
    settings = [(t,shape,name) for t in p['margins'] for shape in p['shapes'] for name in specs]
    penalties,equalities = Counter(),Counter()
    lookup = {}
    points = bridges = supports = attempts = refusals = discovered = 0
    for case,(t,shape,name) in zip(value['cases'],settings,strict=True):
        need((case['margin'],case['shape'],case['scope']) == (t,shape,name),'registered protocol role')
        lay = layouts[name]
        need(case['layout'] == record.pack(lay),'role layout')
        old = Q(previous[t,name]['minimum_mm'])
        new = Q(case['minimum_mm'])
        need(Q(case['ordered_minimum_mm']) == old and Q(case['penalty_mm']) == new-old >=0,'accepted baseline and penalty')
        (penalties if new>old else equalities)[shape] += 1
        result,seen = verify_role(case,specs[name],Q(t),shape,lay,blocks,source,profiles)
        points += result['source_point_checks']
        bridges += result['bridge_checks']
        supports += len(seen)
        binding = case['basis']
        if name == record.POOLED:
            keys = list(specs)[:2]
            limiting = max(keys,key=lambda key:lookup[t,shape,key])
            need(binding == {'composed_from':keys,'limiting_scope':limiting} and
                 new == lookup[t,shape,limiting],'independent-record composition')
        else:
            a,b = proposal_reader.verify_proposals(case,{'E':Q(-1)},seen,p)
            discovered += 1
            attempts += a
            refusals += b
        lookup[t,shape,name] = new
    for t in p['margins']:
        for name in specs:
            need(lookup[t,'affine',name] >= max(lookup[t,s,name] for s in ('convex','concave')),'shape nesting')
        for shape in p['shapes']:
            need(lookup[t,shape,record.SHARED] >= lookup[t,shape,record.POOLED],'scope nesting')
    for a,b in zip(p['margins'],p['margins'][1:]):
        need(all(lookup[a,s,n]<=lookup[b,s,n] for s in p['shapes'] for n in specs),'timing nesting')
    counts = {'roles':len(settings),'unchanged_optima':dict(equalities),'strict_penalties':dict(penalties),
              'source_prediction_checks':points,'bridge_checks':bridges,'dual_support_rows':supports,
              'discovered_roles':discovered,'basis_attempts':attempts,'basis_refusals':refusals}
    need(counts == value['counts'],'independent role and proof counts')
    comparators = benchmark_audit.verify(value['published_paris_comparison'],p,blocks)
    return {'status':'PASS','freeze_sha256':pin,'study_sha256':study_sha,'counts':counts,
            'benchmark_roles':comparators,'source_numeric_slots_reopened':sum(r['numeric_cells'] for r in manifest),
            'new_primary_or_optimizer_imported':False,'physical_validation':False}
