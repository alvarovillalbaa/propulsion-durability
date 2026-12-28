"""Read literal measurements and check both affine profiles and exact duals."""

from fractions import Fraction as Q

from affine_fit import counts
from affine_source import (HERE, Q_LOW, ROLE_KEYS, SCALE, check_profile, derived_dual,
                           inherited, inputs, need, rates_in, shape_ok)


def supporting_row(item,layout,groups,blocks,train,error,margin,shape):
    terms,rhs = derived_dual(item,layout,groups,blocks,train,error,margin,shape)
    block = item.get('block_id') or item.get('left_block')
    if block is None:
        return terms,rhs
    if blocks[block]['record']==train:
        if rhs:
            terms[SCALE] = -rhs
        return terms,Q(0)
    # Independently substitute the lowest-load target rate in every
    # occurrence of a target rate in the reconstructed measurement row.
    first = groups[min(groups)]
    out = {}
    for name,value in terms.items():
        if name in groups.values():
            out[Q_LOW] = out.get(Q_LOW,Q(0))+value
            out[first] = out.get(first,Q(0))-value
        out[name] = out.get(name,Q(0))+value
    return {n:v for n,v in out.items() if v},rhs


def dual_bound(card,point,layout,groups,blocks,train,error,margin,shape):
    totals = dict.fromkeys(point,Q(0))
    rhs = Q(0)
    seen = set()
    for row in card['dual']:
        terms,bound = supporting_row(row,layout,groups,blocks,train,error,margin,shape)
        weight = Q(row['weight'])
        need(terms=={n:Q(v) for n,v in row['coefficients'].items()} and bound==Q(row['bound']) and
             weight>0 and row['row_id'] not in seen,'same literal supporting row')
        seen.add(row['row_id'])
        rhs += weight*bound
        for name,value in terms.items():
            totals[name] += weight*value
    need(rhs==-point['E'] and all(v>=(-1 if n=='E' else 0) for n,v in totals.items()),
         'exact affine-model optimum')
    return len(seen)


def verify(p,study):
    accepted,single,manifest,ledger,rows,_,shared = inputs(p,lexical=True)
    record = inherited.parent()
    need(record.pack(manifest)==study['source_manifest'] and ledger==study['slot_ledger'],
         'literal data and censoring re-opened')
    groups = {Q(g['gamma']):g['variable'] for g in shared['groups']}
    layout = {b['block_id']:b for b in shared['blocks']}
    blocks = {b['block_id']:b for b in rows}
    for key,m in layout.items():
        b = blocks[key]
        need((m['origin_N'],Q(m['first_y_mm']),m['record'],m['rate_variable'])==
             (b['points'][0][1],Q(b['points'][0][2],10000),b['record'],groups[b['gamma']]),'literal layout anchor')
    points = bridges = supports = 0
    for source,row in zip(accepted['cases'],study['cases'],strict=True):
        need(all(row[k]==source[k] for k in ROLE_KEYS),'same original fit role')
        margin,shape,train,test = (row[k] for k in ('margin','shape','train','test'))
        train_fit = single[margin,shape,train]
        error = Q(train_fit['minimum_mm'])
        own = Q(single[margin,shape,test]['minimum_mm'])
        previous = Q(source['any_training_optimal_rates']['optimum_mm'])
        card = row['fit']
        x = {n:Q(v) for n,v in card['primal'].items()}
        factor = x[SCALE]
        need(set(x)==set(shared['variables']+[SCALE,Q_LOW]) and min(x.values())>=0 and
             error==Q(row['training_optimum_mm']) and own==Q(row['test_own_optimum_mm']) and
             previous==Q(row['multiplicative_optimum_mm']) and own<=x['E']==Q(card['optimum_mm'])<=previous and
             factor==Q(card['factor']),'certified error hierarchy and model domain')
        anchor = x[groups[min(groups)]]
        offset = x[Q_LOW]-anchor
        rates_test = {g:x[name]+offset for g,name in groups.items()}
        need(offset==Q(card['offset_mm_per_kcycle']),'same signed rate offset')
        shape_ok(rates_test,shape)
        test_rows = [b for b in rows if b['record']==test]
        train_rows = [b for b in rows if b['record']==train]
        starts = [x[layout[b['block_id']]['variable']]+Q(b['points'][0][2],10000)-x['E'] for b in test_rows]
        n,m,_ = check_profile(test_rows,rates_test,Q(margin),starts,x['E'])
        points += n
        bridges += m
        if factor:
            rates_train = {g:x[name]/factor for g,name in groups.items()}
            starts = [x[layout[b['block_id']]['variable']]/factor+Q(b['points'][0][2],10000)-error for b in train_rows]
        else:
            need(all(x[name]==0 for name in groups.values()) and
                 all(x[layout[b['block_id']]['variable']]==0 for b in train_rows), 'zero-factor lift')
            rates_train = rates_in(train_fit)
            anchors = {b['block_id']:b['variable'] for b in train_fit['layout']['blocks']}
            starts = [Q(train_fit['primal'][anchors[b['block_id']]])+Q(b['points'][0][2],10000)-error for b in train_rows]
        shape_ok(rates_train,shape)
        need(all(rates_test[g]==factor*rate+offset for g,rate in rates_train.items()),'same affine map at all eight loads')
        n,m,_ = check_profile(train_rows,rates_train,Q(margin),starts,error)
        points += n
        bridges += m
        supports += dual_bound(card,x,layout,groups,blocks,train,error,Q(margin),shape)
        need(record.sha(HERE/'results/bases'/f'{row["case_id"]}.json')==card['basis']['sha256'],'archived numerical proposals')
    checked = counts(study['cases'])
    need(checked==study['counts'] and checked['source_roles']==p['source_decisions'],'full exact audit denominator')
    return {'status':'PASS','counts':checked,'freeze_sha256':study['freeze_sha256'],
            'coordinate_checks':points,'bridge_checks':bridges,'dual_supports_rebuilt':supports,'physical_validation':False}
