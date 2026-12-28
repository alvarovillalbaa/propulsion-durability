"""Independently reconstruct the dual supports and all scaled profiles."""

from fractions import Fraction as Q

from scale_source import HERE, check_profile, derived_dual, inherited, need, rates_in, reopen, shape_ok


def independent_row(item, layout, rates_by_gamma, blocks, train, error, margin, family, frozen):
    terms,rhs = derived_dual(item,layout,rates_by_gamma,blocks,train,error,margin,family)
    if frozen is not None:
        need(item.get('block_id') or item.get('left_block'),'frozen scale row belongs to the test')
        block = item.get('block_id') or item.get('left_block')
        need(blocks[block]['record']!=train,'no training alignment in frozen case')
        contribution = sum(terms.pop(name,Q(0))*rate for name,rate in frozen.items())
        if contribution:
            terms['scale'] = contribution
    else:
        block = item.get('block_id') or item.get('left_block')
        if block is not None and blocks[block]['record']==train:
            if rhs:
                terms['scale'] = -rhs
            rhs = Q(0)
    return terms,rhs


def dual_witness(card, point, layout, groups, blocks, train, a, t, family, fixed):
    accumulator = dict.fromkeys(point,Q(0))
    bound = Q(0)
    inspected = set()
    for support in card['dual']:
        terms,rhs = independent_row(support,layout,groups,blocks,train,a,t,family,fixed)
        w = Q(support['weight'])
        need(terms=={k:Q(v) for k,v in support['coefficients'].items()} and rhs==Q(support['bound'])
             and w>0 and support['row_id'] not in inspected,'reconstructed raw source supporting row')
        inspected.add(support['row_id'])
        bound -= w*rhs
        for k,c in terms.items():
            accumulator[k] += w*c
    need(bound==point['E'] and all(v>=(-1 if n=='E' else 0) for n,v in accumulator.items()),
         'positive dual lower bound and exact optimality')
    return len(inspected)


def verify(protocol, study):
    accepted,single,manifest,ledger,rows,_ = reopen(protocol,lexical=True)
    record = inherited.parent()
    need(record.pack(manifest)==study['source_manifest'] and ledger==study['slot_ledger'],'full source and censoring')
    shared = accepted['shared_layout']
    groups = {Q(g['gamma']):g['variable'] for g in shared['groups']}
    layout = {m['block_id']:m for m in shared['blocks']}
    blocks = {b['block_id']:b for b in rows}
    for n,b in blocks.items():
        m = layout[n]
        need(m['origin_N']==b['points'][0][1] and Q(m['first_y_mm'])==Q(b['points'][0][2],10000)
             and m['record']==b['record'] and m['rate_variable']==groups[b['gamma']],'raw anchor and load identity')
    checked_points = bridges = dual_rows = 0
    for a,c in zip(accepted['cases'],study['cases'],strict=True):
        fields = ('case_id','margin','shape','train','test')
        need(all(a[k]==c[k] for k in fields),'exact role provenance')
        family,train,test,t = c['shape'],c['train'],c['test'],Q(c['margin'])
        train_fit = single[c['margin'],family,train]
        train_error = Q(train_fit['minimum_mm'])
        own = Q(single[c['margin'],family,test]['minimum_mm'])
        parent_rates = rates_in(train_fit)
        fixed = {name:parent_rates[g] for g,name in groups.items()}
        train_blocks,test_blocks = ([b for b in rows if b['record']==name] for name in (train,test))
        test_values = [Q(y,10000) for b in test_blocks for _,_,y in b['points']]
        zero_error = (max(test_values)-min(test_values))/2
        need(zero_error==Q(c['zero_rate_minimum_mm']) and zero_error>Q(a['frozen']['minimum_mm']),
             'zero multiplier excluded from every optimum')
        e1,e2 = (Q(c[name]['optimum_mm']) for name in protocol['scale_models'])
        need(own<=e2<=e1<=Q(a['frozen']['minimum_mm']) and e2<=Q(a['best_tie_test_mm']) and
             own==Q(c['test_own_optimum_mm']) and train_error==Q(c['training_optimum_mm']),
             'source minima and nested transfer comparisons')
        for j,field in enumerate(protocol['scale_models']):
            card = c[field]
            point = {k:Q(v) for k,v in card['primal'].items()}
            factor = point['scale']
            variables = (['E','scale']+[layout[b['block_id']]['variable'] for b in test_blocks]
                         if j==0 else shared['variables']+['scale'])
            need(set(variables)==point.keys() and min(point.values())>=0 and 0<factor==Q(card['factor'])
                 and point['E']==Q(card['optimum_mm']),'primal domain and positive scale')
            test_rates = {g:(parent_rates[g]*factor if j==0 else point[name]) for g,name in groups.items()}
            shape_ok(test_rates,family)
            test_starts = [point[layout[b['block_id']]['variable']]+Q(b['points'][0][2],10000)-point['E']
                           for b in test_blocks]
            n,m,_ = check_profile(test_blocks,test_rates,t,test_starts,point['E'])
            checked_points += n
            bridges += m
            if j:
                restored = {g:v/factor for g,v in test_rates.items()}
                shape_ok(restored,family)
                starts = [point[layout[b['block_id']]['variable']]/factor+Q(b['points'][0][2],10000)-train_error
                          for b in train_blocks]
                n,m,_ = check_profile(train_blocks,restored,t,starts,train_error)
                checked_points += n
                bridges += m
            dual_rows += dual_witness(card,point,layout,groups,blocks,train,train_error,t,family,fixed if j==0 else None)
            suffix = 'fixed' if j==0 else 'face'
            basis = HERE/'results/bases'/f'{c["case_id"]}-{suffix}.json'
            need(record.sha(basis)==card['basis']['sha256'],'preserved candidate and rational reconstruction')
    return {'status':'PASS','counts':study['counts'],'freeze_sha256':study['freeze_sha256'],
            'coordinate_checks':checked_points,'bridge_checks':bridges,'dual_supports_rebuilt':dual_rows,
            'physical_fatigue_law_identified':False}
