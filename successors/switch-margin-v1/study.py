"""Bounded basis discovery with exact support and full source feasibility."""
from fractions import Fraction as Q

import bounds
import record


def trimmed_rows(rows,t):
    lookup={r['row_id']:r for r in rows}
    result=[]
    for row in rows:
        if row['kind'].startswith('BRIDGE_'):
            name=row['row_id']
            opposite=lookup[name[:-1]+('U' if name.endswith(':L') else 'L')]
            a,b=row['coefficients'],opposite['coefficients']
            coeff={n:(1-t)*a.get(n,0)-t*b.get(n,0) for n in set(a)|set(b)}
            result.append({**row,'coefficients':{n:x for n,x in coeff.items() if x},
                'bound':(1-t)*row['bound']-t*opposite['bound']})
        else:
            result.append(row)
    return result


def discover(model,lay,rows,p,label,mode):
    folder=record.HERE/'results/proposals'
    selection=folder/(label+'-selection.json')
    variables=lay['variables']
    attempts=[]
    if mode=='replay':
        chosen=record.load(selection)
        for r in chosen['attempts']:
            record.need(record.sha(record.child(record.HERE,r['path']))==r['sha256'],'proposal identity')
        record.need(0<=chosen['selected_attempt']==len(chosen['attempts'])-1<len(p['discovery_epsilons']),'bounded selected attempt')
        attempts=chosen['attempts']
        payload=record.load(record.child(record.HERE,attempts[-1]['path']))
        x,dual=model.reconstruct(lay,rows,payload)
    else:
        engine_module=record.ancestor('simplex')
        matrix=[[r['coefficients'].get(n,0) for n in variables] for r in rows]
        rhs=[r['bound'] for r in rows]
        c=[-int(n=='E') for n in variables]
        for j,tolerance in enumerate(p['discovery_epsilons']):
            proposal=folder/(label+f'-a{j}.json')
            try:
                engine=engine_module.Tableau(matrix,rhs,c,float(tolerance),p['maximum_float_pivots'])
                _,active,basic=engine.solve()
                obj={'epsilon':tolerance,'floating_pivots':engine.pivots,'active_row_ids':[rows[i]['row_id'] for i in active],
                    'basic_variable_ids':[variables[i] for i in basic]}
            except (ValueError,OverflowError,ZeroDivisionError) as error:
                obj={'epsilon':tolerance,'floating_error':str(error)}
            record.write(proposal,obj)
            entry={'path':str(proposal.relative_to(record.HERE)),'sha256':record.sha(proposal)}
            try:
                record.need('floating_error' not in obj,'bounded floating discovery refused')
                x,dual=model.reconstruct(lay,rows,obj)
            except (AssertionError,ValueError,KeyError,ZeroDivisionError) as error:
                attempts.append({**entry,'rational_validation':'REFUSED','reason':str(error)})
            else:
                attempts.append({**entry,'rational_validation':'PASS'})
                break
        passed=attempts[-1]['rational_validation']=='PASS'
        chosen={'attempts':attempts,'selected_attempt':len(attempts)-1 if passed else None}
        record.write(selection,chosen)
        record.need(passed,'no exact basis after all registered proposals: '+label)
    return x,dual,{'selection_path':str(selection.relative_to(record.HERE)), 'selection_sha256':record.sha(selection),
        'selected_attempt':chosen['selected_attempt'],'attempt_count':len(attempts)}


def composed(model,lay,rows,individual):
    error=max(Q(case['minimum_mm']) for case in individual)
    combined={'E':error}
    rates={}
    for r in individual:
        primal=r['primal']
        for group in r['layout']['groups']:
            rates[group['scope'],group['gamma']]=primal[group['variable']]
        for block in r['layout']['blocks']:
            name=block['variable']
            combined[name]=Q(primal[name])+error-Q(primal['E'])
    combined.update({g['variable']:rates[g['scope'],g['gamma']] for g in lay['groups']})
    limiting=max(individual,key=lambda v:Q(v['minimum_mm']))
    lookup={r['row_id']:r for r in rows}
    dual=[{**lookup[r['row_id']],'weight':Q(r['weight'])} for r in limiting['dual_support']]
    model.validate(lay,rows,combined,dual)
    return combined,dual,{'composed_from':[r['case_id'] for r in individual], 'limiting_case':limiting['case_id']}


def in_trim(bridge,t):
    low,high,tau=map(Q,[bridge['gap_lower_N'],bridge['gap_upper_N'],bridge['chosen_switch_N']])
    length=high-low
    return length>0 and low+t*length<=tau<=high-t*length


def run(pin,p,mode):
    closed,opened=record.parents()
    manifest,blocks,ledger=record.sources()
    record.need(record.pack(manifest)==closed['source_manifest'] and ledger==closed['slot_ledger'],'whole unchanged source')
    model=record.ancestor('model')
    # The accepted reduced hulls come from the closed study's pinned parent.
    with record.open_record.old_modules() as old:
        hulls=old.parent()['block_hulls']
    geometry=[bounds.geometry(c,o) for c,o in zip(closed['cases'],opened['cases'],strict=True)]
    roles=[]
    for j,margin in enumerate(p['margins']):
        t=Q(margin)
        record.need(Q(0)<t<=Q(1,2),'positive registered margin')
        local=[]
        for i,old in enumerate(closed['cases']):
            lay,full=model.row_list(old,blocks,hulls)
            record.need(record.pack(lay)==old['layout'],'same sharing, rates and source blocks')
            record.need(len(full)<=p['maximum_discovery_rows'] and len(lay['variables'])<=p['maximum_variables'],'registered model dimensions')
            rows=trimmed_rows(full,t)
            if i==2:
                x,dual,binding=composed(model,lay,rows,local)
            else:
                x,dual,binding=discover(model,lay,rows,p,f'm{j}-c{i}',mode)
            witness=model.witness(old,lay,x,blocks)
            record.need(all(in_trim(b,t) for b in witness['bridges']),'all switches in the trimmed closed gap')
            lo,hi=bounds.interval(geometry[i],t)
            record.need(lo<=x['E']<=hi and lo>geometry[i]['old_allowance_mm'],'analytic whole-margin bounds')
            local.append({'case_id':old['case_id'],'margin':margin,'minimum_mm':x['E'],
                'extra_allowance_mm':x['E']-geometry[i]['old_allowance_mm'], 'whole_domain_bound_at_margin_mm':[lo,hi],
                'layout':lay,'primal':x,'dual_support':dual,'proposal_binding':binding,'witness':witness})
        roles+=local
    counts={'roles':len(roles),'margins':len(p['margins']),'sharing_cases':len(geometry),
        'full_source_prediction_checks':sum(r['witness']['source_point_checks'] for r in roles),
        'bridge_checks':sum(len(r['witness']['bridges']) for r in roles),'dual_support_rows':sum(len(r['dual_support']) for r in roles),
        'basis_attempts':sum(r['proposal_binding'].get('attempt_count',0) for r in roles),
        'composed_roles':sum('composed_from' in r['proposal_binding'] for r in roles)}
    return {**record.header(pin,p,closed),'cases':[{'case_id':c['case_id'],**g} for c,g in zip(closed['cases'],geometry,strict=True)],
        'roles':roles,'counts':counts}
