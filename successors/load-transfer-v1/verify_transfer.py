"""Check full-source transfer profiles and independently reconstruct their lower bounds."""

from fractions import Fraction as Q

from source import HERE, inputs, parent, sha


def require(c,message):
    if not c:
        raise ValueError(message)


def rates_in(fit):
    return {Q(g['gamma']):Q(fit['primal'][g['variable']]) for g in fit['layout']['groups']}


def shape_ok(rates, family):
    knots = sorted(rates)
    require(all(0<=rates[a]<=rates[b] for a,b in zip(knots,knots[1:])),'nonnegative ordered rates')
    slopes = [(rates[b]-rates[a])/(b-a) for a,b in zip(knots,knots[1:])]
    if family in ('convex','affine'):
        require(all(a<=b for a,b in zip(slopes,slopes[1:])),'convex load response')
    if family in ('concave','affine'):
        require(all(a>=b for a,b in zip(slopes,slopes[1:])),'concave load response')


def transitions(blocks, rates, t):
    pairs = []
    for a,b in zip(blocks,blocks[1:]):
        n0,n1 = a['points'][-1][1], b['points'][0][1]
        start = a['points'][0][1]
        r,s = rates[a['gamma']],rates[b['gamma']]
        left,right = n0+t*(n1-n0),n1-t*(n1-n0)
        values = [((n-start)*r+(n1-n)*s)/1000 for n in (left,right)]
        pairs.append((min(values),max(values)))
    return pairs


def check_profile(blocks,rates,t,starts,error):
    require(len(blocks)==len(starts),'one start per block')
    checked = 0
    for b,p in zip(blocks,starts,strict=True):
        first = b['points'][0][1]
        r = rates[b['gamma']]
        for _,n,y in b['points']:
            require(abs(p+r*Q(n-first,1000)-Q(y,10000))<=error,'literal coordinate corridor')
            checked += 1
    bounds = transitions(blocks,rates,t)
    for (lo,hi),(a,b) in zip(bounds,zip(starts,starts[1:]),strict=True):
        require(lo<=b-a<=hi,'trimmed transition')
    return checked,len(bounds),bounds


def fixed_support(blocks,rates,error,pair,bounds):
    if not pair:
        require(error==0,'missing nonzero fixed-rate support')
        return
    lookup = {b['block_id']:i for i,b in enumerate(blocks)}
    i,j = lookup[pair['left']],lookup[pair['right']]
    require(i<=j and pair['bridge_side'] in ('lower','upper'),'valid support direction')
    upper = pair['bridge_side']=='upper'
    high,low = (blocks[j],blocks[i]) if upper else (blocks[i],blocks[j])

    def ordinate(block,row):
        _,n,y = next(r for r in block['points'] if r[0]==row)
        return Q(y,10000)-rates[block['gamma']]*Q(n-block['points'][0][1],1000)

    sag = ordinate(high,pair['max_residual_row'])-ordinate(low,pair['min_residual_row'])
    sag += (-sum(b for _,b in bounds[i:j])) if upper else sum(a for a,_ in bounds[i:j])
    require(sag==2*error,'fixed-rate lower certificate')


def derived_dual(item, layouts, groups, blocks, training, train_error, margin, family):
    kind = item['kind']
    terms = {}

    def put(key,value):
        terms[key] = terms.get(key,Q(0))+value

    if kind in ('OBS_UPPER','OBS_LOWER'):
        key = item['block_id']
        m,b = layouts[key],blocks[key]
        _,n,y = next(r for r in b['points'] if r[0]==item['source_row'])
        sign = 1 if kind=='OBS_UPPER' else -1
        put(m['variable'],sign)
        put(m['rate_variable'],sign*Q(n-m['origin_N'],1000))
        rhs = sign*(Q(y,10000)-Q(m['first_y_mm']))
        if sign>0:
            if b['record']==training:
                rhs += 2*train_error
            else:
                put('E',Q(-2))
    elif kind in ('BRIDGE_UPPER','BRIDGE_LOWER'):
        l,r = layouts[item['left_block']],layouts[item['right_block']]
        require(l['record']==r['record'] and r['block_number']==l['block_number']+1,'adjacent bridge support')
        last = blocks[l['block_id']]['points'][-1][1]
        gap = Q(r['origin_N']-last,1000)
        sign = 1 if kind=='BRIDGE_UPPER' else -1
        a,b = sorted((l,r),key=lambda v:Q(v['gamma']))
        share = margin if sign>0 else 1-margin
        put(r['variable'],sign)
        put(l['variable'],-sign)
        put(l['rate_variable'],-sign*Q(last-l['origin_N'],1000))
        put(a['rate_variable'],-sign*share*gap)
        put(b['rate_variable'],-sign*(1-share)*gap)
        rhs = sign*(Q(l['first_y_mm'])-Q(r['first_y_mm']))
    elif kind=='RATE_ORDER':
        a,b = (Q(item[k]) for k in ('lower_gamma','upper_gamma'))
        require(a<b,'load order support')
        put(groups[a],1)
        put(groups[b],-1)
        rhs = Q(0)
    elif kind=='RATE_CURVATURE':
        knots = sorted(groups)
        i,sgn = knots.index(Q(item['middle_gamma'])),item['sign']
        require(0<i<len(knots)-1 and sgn in {'ordered':(),'convex':(1,),'concave':(-1,),'affine':(1,-1)}[family],
                'curvature support direction')
        x,y,z = knots[i-1:i+2]
        left,right = y-x,z-y
        scale = sgn/(1/left+1/right)
        put(groups[x],-scale/left)
        put(groups[y],sgn)
        put(groups[z],-scale/right)
        rhs = Q(0)
    else:
        raise ValueError('unexpected dual support kind')
    return {k:v for k,v in terms.items() if v},rhs


def verify(p, study):
    names,single,manifest,ledger,all_blocks,_ = inputs(p,lexical=True)
    old = parent()
    require(old.pack(manifest)==study['source_manifest'] and ledger==study['slot_ledger'],'source roles and censoring')
    layout = study['shared_layout']
    groups = {Q(g['gamma']):g['variable'] for g in layout['groups']}
    by_key = {m['block_id']:m for m in layout['blocks']}
    blocks = {b['block_id']:b for b in all_blocks}
    require(len(groups)==8 and len(by_key)==len(all_blocks),'shared load and block identities')
    for key,m in by_key.items():
        b = blocks[key]
        require((m['record'],m['origin_N'],Q(m['first_y_mm']),Q(m['gamma']),m['rate_variable'])==
                (b['record'],b['points'][0][1],Q(b['points'][0][2],10000),b['gamma'],groups[b['gamma']]),
                'source layout anchor')
    schedule = [(margin,family,train,names[1-i]) for margin in p['margins'] for family in p['shapes']
                for i,train in enumerate(names)]
    n_points = n_bridges = n_duals = penalties = 0
    for row,(margin,family,train,test) in zip(study['cases'],schedule,strict=True):
        require((row['margin'],row['shape'],row['train'],row['test'])==(margin,family,train,test),'complete role matrix')
        t = Q(margin)
        E = Q(single[margin,family,train]['minimum_mm'])
        baseline = Q(single[margin,family,test]['minimum_mm'])
        fixed = row['frozen']
        with_ties = Q(row['best_tie_test_mm'])
        frozen_error = Q(fixed['minimum_mm'])
        require(E==Q(row['training_optimum_mm']) and baseline==Q(row['test_own_optimum_mm']) and
                baseline<=with_ties<=frozen_error,'certified hierarchy of transfer effects')
        penalties += with_ties>baseline
        x = {n:Q(v) for n,v in row['primal'].items()}
        require(set(x)==set(layout['variables']) and x['E']==with_ties and min(x.values())>=0,'primal variable domain')
        rates = {g:x[v] for g,v in groups.items()}
        shape_ok(rates,family)
        by_record = {n:[b for b in all_blocks if b['record']==n] for n in names}
        for n,err in ((train,E),(test,with_ties)):
            local = by_record[n]
            starts = [x[by_key[b['block_id']]['variable']]+Q(b['points'][0][2],10000)-err for b in local]
            pts,bridges,_ = check_profile(local,rates,t,starts,err)
            n_points += pts
            n_bridges += bridges
        frozen_rates = rates_in(single[margin,family,train])
        require(frozen_rates=={Q(g):Q(v) for g,v in fixed['rates_mm_per_1000'].items()},'unselected training witness')
        pts,bridges,gaps = check_profile(by_record[test],frozen_rates,t,list(map(Q,fixed['block_starts_mm'])),frozen_error)
        n_points += pts
        n_bridges += bridges
        fixed_support(by_record[test],frozen_rates,frozen_error,fixed['binding_pair'],gaps)
        mass = dict.fromkeys(x,Q(0))
        objective = Q(0)
        ids = set()
        for item in row['dual']:
            terms,rhs = derived_dual(item,by_key,groups,blocks,train,E,t,family)
            w = Q(item['weight'])
            require(terms=={k:Q(v) for k,v in item['coefficients'].items()} and rhs==Q(item['bound']) and
                    w>0 and item['row_id'] not in ids,'positive, source-reconstructed dual support')
            ids.add(item['row_id'])
            objective -= w*rhs
            for k,a in terms.items():
                mass[k] += w*a
        require(objective==with_ties and all(v>=-int(k=='E') for k,v in mass.items()),'exact dual optimum')
        n_duals += len(ids)
        binding = HERE/'results/bases'/f'{row["case_id"]}.json'
        require(sha(binding)==row['basis']['basis_sha256'],'preserved numeric proposals')
    require(penalties==study['counts']['positive_best_tie_penalties'],'complete outcome totals')
    return {'status':'PASS','freeze_sha256':study['freeze_sha256'],'counts':study['counts'],
            'literal_source_numeric_fields':sum(m['numeric_cells'] for m in manifest),
            'coordinate_checks':n_points,'bridge_checks':n_bridges,'dual_supports_rebuilt':n_duals,
            'physical_fatigue_law_identified':False}
