"""Reconstruct exact trim support rows, profiles and continuum bounds."""
from fractions import Fraction as Q

import record


def strengthened(ref,lay,blocks,t,source):
    row=source.constraint(ref,lay,blocks)
    if row['kind'].startswith('BRIDGE_'):
        meta={x['block_id']:x for x in lay['blocks']}
        raw={x['block_id']:x for x in blocks}
        left,right=meta[ref['left_block']],meta[ref['right_block']]
        smaller,larger=sorted((left,right),key=lambda z:Q(z['gamma']))
        increment=t*Q(right['origin_N']-raw[left['block_id']]['points'][-1][1],1000)
        parts=row['coefficients']
        for item,sign in [(larger,1),(smaller,-1)]:
            name=item['rate_variable']
            parts[name]=parts.get(name,0)+sign*increment
        row['coefficients']={n:v for n,v in parts.items() if v}
    return row


def verify_geometry(old,opened,lay,blocks,source,parent):
    proof=opened['nonattainment_certificate']
    delta=parent.certificate(proof,old,lay,blocks,source)
    pair={t['row_id']:Q(t['weight']) for t in old['dual_support']}
    sums=dict.fromkeys(lay['variables'],Q(0))
    sums['E']=Q(1)
    for t in old['dual_support']:
        r=source.constraint(t,lay,blocks)
        for n,c in r['coefficients'].items():
            sums[n]+=pair[r['row_id']]*c
    ratios=[Q(0)]
    m=proof['equality_weights']
    for key in m:
        if key.startswith('zero:'):
            ratios.append(Q(m[key])/sums[key.removeprefix('zero:')])
        elif key!='optimal_E':
            ratios.append(-Q(m[key])/pair[key])
    k=max(Q(0),Q(m.get('optimal_E',0))+max(ratios))
    E=Q(old['minimum_adjustment_mm'])
    y=pair[proof['forced_tight_edge']]
    base={n:Q(v) for n,v in old['primal_vector'].items()}
    seed=parent.expected_seed(old,lay,blocks)
    seed_witness=parent.evaluate(old,lay,blocks,seed,True)
    record.need(record.pack(seed_witness)==opened['profiles'][1]['witness'],'exact accepted seed and full source')
    old_witness=parent.evaluate(old,lay,blocks,base,False)
    record.need(record.pack(old_witness)==old['witness'],'exact accepted closed witness')
    rates={b['block_id']:b['rate_variable'] for b in lay['blocks']}
    jump=[Q(0)]
    for pair in seed_witness['bridges']:
        l,r=(rates[pair[n]] for n in ['left_block','right_block'])
        J=abs(base[l]-base[r])
        M=abs(seed[l]-seed[r])
        record.need(M>0 or J==0,'seed rate-jump support')
        record.need(2*pair['chosen_switch_N']==pair['gap_lower_N']+pair['gap_upper_N'],'literal midpoint seed')
        if M:
            jump.append(J/M)
    R=max(jump)
    record.need(R>0 and seed['E']>E,'finite positive upper shape')
    return {'case_id':old['case_id'],'opposite_margin_mm':delta,'edge_dual_weight':y,'off_face_loss_factor':k,
        'old_allowance_mm':E,'seed_allowance_mm':seed['E'],'largest_jump_ratio':R,
        'excess_right_lower_slope_mm':y*delta,'excess_right_upper_slope_mm':2*R*(seed['E']-E)}


def validate_binding(role,p):
    link=role['proposal_binding']
    name=link['selection_path']
    pth=record.child(record.HERE,name)
    record.need(pth.parent==record.HERE/'results/proposals' and record.sha(pth)==link['selection_sha256'],'confined captured selection')
    data=record.load(pth)
    tries=data['attempts']
    record.need(0<len(tries)==link['attempt_count']<=len(p['discovery_epsilons']) and data['selected_attempt']==link['selected_attempt']==len(tries)-1,'complete proposal attempts')
    for i,(item,tol) in enumerate(zip(tries,p['discovery_epsilons'])):
        path=record.child(record.HERE,item['path'])
        record.need(path.parent==pth.parent and record.sha(path)==item['sha256'],'captured proposal hash')
        entry=record.load(path)
        record.need(entry['epsilon']==tol,'registered proposal order')
        record.need(item['rational_validation']==('PASS' if i==len(tries)-1 else 'REFUSED'),'explicit attempt disposition')
        if 'floating_pivots' in entry:
            record.need(type(entry['floating_pivots']) is int and 0<entry['floating_pivots']<=p['maximum_float_pivots'],'basis discovery cap')
    record.need({r['row_id'] for r in role['dual_support']}<=set(entry['active_row_ids']),'dual rows supported by accepted basis')
    return len(tries)


def check(report,pin,study_sha,p):
    closed,opened=record.parents()
    h=record.header(pin,p,closed)
    record.need(set(report)==set(h)|{'roles','cases','counts'},'typed study fields')
    record.need(all(record.encoded(report[k])==record.encoded(v) for k,v in h.items()),'registered scope')
    manifest,blocks,ledger=record.sources(lexical=True)
    record.need(record.pack(manifest)==closed['source_manifest'] and ledger==closed['slot_ledger'],'literal source cohort')
    record.need(sum(v['rows'] for v in manifest)==p['source_rows'] and sum(v['numeric_cells'] for v in manifest)==p['source_numeric_slots'],'all raw rows and slots')
    record.need(len(blocks)==p['observed_blocks'] and len(ledger)==p['planned_slots'] and sum(v['status']=='NOT_OBSERVED' for v in ledger)==p['absent_slots'],'no missing role replacement')
    source=record.ancestor('audit')
    parent=record.open_audit()
    layout=[source.layout_for(c,blocks) for c in closed['cases']]
    geometry=[verify_geometry(c,o,l,blocks,source,parent) for c,o,l in zip(closed['cases'],opened['cases'],layout,strict=True)]
    record.need(record.encoded(geometry)==record.encoded(report['cases']),'independent whole-margin bounds')
    expected=[(t,i,c,lay,g) for t in p['margins'] for i,(c,lay,g) in enumerate(zip(closed['cases'],layout,geometry,strict=True))]
    prior=[row['old_allowance_mm'] for row in geometry]
    points=bridges=support=attempts=composed=0
    runs=[]
    keys={'case_id','margin','minimum_mm','extra_allowance_mm','whole_domain_bound_at_margin_mm','layout','primal','dual_support','proposal_binding','witness'}
    for role,(margin,i,old,lay,g) in zip(report['roles'],expected,strict=True):
        record.need(set(role)==keys and role['margin']==margin and role['case_id']==old['case_id'] and role['layout']==record.pack(lay),'whole registered margin matrix')
        t=Q(margin)
        E=Q(role['minimum_mm'])
        record.need(E>=prior[i],'nested margin optima')
        prior[i]=E
        record.need(Q(role['extra_allowance_mm'])==E-g['old_allowance_mm'],'literal excess')
        x={n:Q(v) for n,v in role['primal'].items()}
        record.need(x['E']==E,'profile allowance')
        proof=parent.evaluate(old,lay,blocks,x,True)
        record.need(record.encoded(proof)==record.encoded(role['witness']),'complete source and full bridge witness')
        for b in proof['bridges']:
            fraction=(b['chosen_switch_N']-b['gap_lower_N'])/(b['gap_upper_N']-b['gap_lower_N'])
            record.need(t<=fraction<=1-t,'actual switch satisfies margin')
        lo=g['old_allowance_mm']+t*g['opposite_margin_mm']*g['edge_dual_weight']/(1-t+t*g['off_face_loss_factor']*g['edge_dual_weight'])
        rate=g['largest_jump_ratio']
        mix=(2*t*rate)/(1-2*t+2*t*rate)
        hi=g['seed_allowance_mm']*mix+g['old_allowance_mm']*(1-mix)
        record.need(g['old_allowance_mm']<lo<=E<=hi and list(map(Q,role['whole_domain_bound_at_margin_mm']))==[lo,hi],'continuous lower and upper bounds')
        values=dict.fromkeys(lay['variables'],Q(0))
        b=Q(0)
        seen=set()
        for row in role['dual_support']:
            ref=strengthened(row,lay,blocks,t,source)
            weight=Q(row['weight'])
            record.need(record.pack({**ref,'weight':weight})==row and weight>0 and row['row_id'] not in seen,'exact trimmed dual row')
            seen.add(row['row_id'])
            for v,k in ref['coefficients'].items():
                values[v]+=k*weight
            b+=weight*ref['bound']
        record.need(all(v>=-int(n=='E') for n,v in values.items()) and -b==E,'dual lower bound equals attained upper')
        if i==2:
            individual=runs[-2:]
            top=max(individual,key=lambda r:Q(r['minimum_mm']))
            wanted={'composed_from':[r['case_id'] for r in individual], 'limiting_case':top['case_id']}
            record.need(role['proposal_binding']==wanted and E==Q(top['minimum_mm']),'pooled composition limit')
            composed+=1
        else:
            attempts+=validate_binding(role,p)
        runs.append(role)
        points+=proof['source_point_checks']
        bridges+=len(proof['bridges'])
        support+=len(seen)
    counts={'roles':len(expected),'margins':len(p['margins']),'sharing_cases':len(geometry),
        'full_source_prediction_checks':points,'bridge_checks':bridges,'dual_support_rows':support,
        'basis_attempts':attempts,'composed_roles':composed}
    record.need(record.encoded(report['counts'])==record.encoded(counts),'exact cohort counts')
    return {'status':'PASS','version':record.VERSION,'freeze_sha256':pin,'study_sha256':study_sha,'counts':counts,
        'exact_old_primal_and_seed_rechecked':True,'continuum_bounds_rebuilt':len(geometry),
        'new_primary_or_optimizer_imported':False,'physical_validation':False}
