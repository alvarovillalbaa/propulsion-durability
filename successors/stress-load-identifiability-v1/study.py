"""Frozen exact nominal-load matrix and independent observation-design audit."""

import argparse
import hashlib
import json
from pathlib import Path
from fractions import Fraction as F
from decimal import Decimal as D,localcontext
from itertools import combinations
import mechanics as model
import reference

HERE=Path(__file__).resolve().parent;OWNER=HERE.parents[1];VERSION='ae05/stress-load-identifiability/1.0.0'
FILES=('README.md','reference.md','protocol.json','source-review.json','source-contract.json','deviation.json','development.json','mechanics.py','reference.py','study.py','tests/unit/test_mechanics.py')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    def pairs(items):
        d={}
        for k,v in items:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    return json.loads(path.read_bytes(),object_pairs_hook=pairs,parse_constant=lambda v:(_ for _ in ()).throw(ValueError(v)))
def encoded(value):return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def exclusive(path,value):
    path.parent.mkdir(exist_ok=True)
    with path.open('xb') as f:f.write(encoded(value))
    return sha(path)
def sources():
    contract=load(HERE/'source-contract.json')
    required={'docs/references/sources/NASA-TP-20260001601.pdf','successors/reported-coupon-fatigue-v1/data.json'}
    if not required<=set(contract['files']):raise ValueError('mandatory source absent')
    for name,meta in contract['files'].items():
        path=(OWNER/name).resolve()
        if Path(name).is_absolute() or '..' in Path(name).parts or not path.is_relative_to(OWNER):raise ValueError('unconfined source')
        if sha(path)!=meta['sha256'] or path.stat().st_size!=meta['bytes']:raise ValueError('source drift:'+name)
    p=load(HERE/'protocol.json');data=load(OWNER/'successors/reported-coupon-fatigue-v1/data.json')
    if p['version']!=VERSION or len(data['rows'])!=18 or p['source_rows']!=18 or p['ratio_R_token']!=data['source']['R_token']:raise ValueError('registered source identity differs')
    if p['stress_hypotheses']!=list(model.KINDS) or [s['scenario_id'] for s in p['scenarios']]!=['nominal_tokens_exact','authored_metrology_and_rounding'] or p['force_reading_error_budgets']!=['0','0.02','0.05','0.10']:raise ValueError('registered matrix differs')
    return p,data
def checked(freeze):
    if sha(HERE/'freeze.json')!=freeze:raise ValueError('external freeze differs')
    frozen=load(HERE/'freeze.json')
    if frozen['version']!=VERSION or set(frozen['files'])!=set(FILES):raise ValueError('freeze closure differs')
    for name,h in frozen['files'].items():
        if sha(HERE/name)!=h:raise ValueError('frozen source changed:'+name)
    return sources()
def header(freeze):return {'version':VERSION,'freeze_sha256':freeze,'source_contract_sha256':sha(HERE/'source-contract.json'),'new_measurements':0,'physical_validation':False,'operating_authority':'none'}


def capture(freeze):
    p,data=checked(freeze);boxes=[];cases=[]
    for row in data['rows']:
        for scenario in p['scenarios']:
            current=[]
            for area,geometry in p['areas'].items():
                for kind in p['stress_hypotheses']:
                    value=model.force_box(row['reported_stress_ksi_token'],geometry['width_in_token'],geometry['thickness_in_token'],kind,p['ratio_R_token'],scenario['area_relative_error'],scenario['stress_half_token_ksi'])
                    current.append({'source_row_locator':row['row_locator'],'orientation':row['orientation'],'published_cycles_token':row['published_cycles_token'],
                                    'reported_stress_ksi_token':row['reported_stress_ksi_token'],'scenario_id':scenario['scenario_id'],'stress_kind':kind,'nominal_section':area,'hypothesis_id':kind+'_'+area,**value})
            boxes.extend(current)
            for family in p['hypothesis_families']:
                selected=[b for b in current if family!='gauge_known' or b['nominal_section']=='gauge']
                cases.append({'source_row_locator':row['row_locator'],'scenario_id':scenario['scenario_id'],'family':family,**model.discrimination(selected,p['force_reading_error_budgets'])})
    if len(boxes)!=216 or len(cases)!=72 or sum(len(c['error_budget_checks']) for c in cases)!=288 or sum(len(c['pair_thresholds']) for c in cases)!=648:raise ValueError('matrix coverage differs')
    checked(freeze)
    return {**header(freeze),'status':'PASS','force_boxes':boxes,'identifiability_cases':cases,'actual_machine_force_observations':None,
            'actual_coupon_stress_semantics_identified':False,'unknown_unreported_specimen_outcomes':2,'qualified_fatigue_curve':None,'blade_damage_or_life':None,
            'interpretation':'Exact conditional nominal mechanics and measurement-design guarantees;no source interpretation selected or new physical data.'}


def audit_payload(study,p,data):
    if study['status']!='PASS' or study['actual_machine_force_observations'] is not None or study['actual_coupon_stress_semantics_identified'] is not False or study['physical_validation'] is not False:raise ValueError('unaccepted or falsely promoted study')
    expected={(r['row_locator'],s['scenario_id'],kind+'_'+area) for r in data['rows'] for s in p['scenarios'] for area in p['areas'] for kind in p['stress_hypotheses']}
    keys=[(b['source_row_locator'],b['scenario_id'],b['hypothesis_id']) for b in study['force_boxes']]
    if len(keys)!=216 or set(keys)!=expected:raise ValueError('force matrix identity incomplete')
    actual=dict(zip(keys,study['force_boxes']));refs={};comparisons=exact=0;maximum=D(0)
    def assert_exact(condition):
        nonlocal exact
        if not condition:raise ValueError('exact certificate predicate failed')
        exact+=1
    with localcontext() as ctx:
        ctx.prec=80
        def compare(a,b):
            nonlocal comparisons,maximum
            q=F(a);value=D(q.numerator)/D(q.denominator);target=D(b);difference=abs(value-target);maximum=max(maximum,difference)
            if difference>D(p['reference_absolute_relative_tolerance'])*(1+abs(target)):raise ValueError('independent Decimal reconstruction differs')
            comparisons+=1
        for row in data['rows']:
            for scenario in p['scenarios']:
                for area,geometry in p['areas'].items():
                    for kind in p['stress_hypotheses']:
                        key=(row['row_locator'],scenario['scenario_id'],kind+'_'+area);box=actual[key]
                        if box['reported_stress_ksi_token']!=row['reported_stress_ksi_token'] or box['published_cycles_token']!=row['published_cycles_token'] or box['orientation']!=row['orientation'] or box['stress_kind']!=kind or box['nominal_section']!=area:raise ValueError('source labels differ')
                        ref=reference.force_box(row['reported_stress_ksi_token'],geometry['width_in_token'],geometry['thickness_in_token'],kind,p['ratio_R_token'],scenario['area_relative_error'],scenario['stress_half_token_ksi']);refs[key]={'hypothesis_id':box['hypothesis_id'],'bounds':ref}
                        if set(box['bounds'])!=set(ref):raise ValueError('force component closure differs')
                        for name,values in ref.items():
                            if len(box['bounds'][name])!=2:raise ValueError('interval shape differs')
                            assert_exact(F(box['bounds'][name][0])<=F(box['bounds'][name][1]))
                            for a,b in zip(box['bounds'][name],values):compare(a,b)
                        for j in (0,1):
                            high,low,mean,amplitude=[F(box['bounds'][name+'_lbf'][j]) for name in ('maximum','minimum','mean','amplitude')]
                            assert_exact(low==F(p['ratio_R_token'])*high);assert_exact(mean==(high+low)/2);assert_exact(amplitude==(high-low)/2)
                            for name in ('maximum','minimum','mean','amplitude'):assert_exact(F(box['bounds'][name+'_N'][j])==F(box['bounds'][name+'_lbf'][j])*F('4.4482216152605'))
        expected_cases={(r['row_locator'],s['scenario_id'],family) for r in data['rows'] for s in p['scenarios'] for family in p['hypothesis_families']}
        case_keys=[(c['source_row_locator'],c['scenario_id'],c['family']) for c in study['identifiability_cases']]
        if len(case_keys)!=72 or set(case_keys)!=expected_cases:raise ValueError('identification matrix incomplete')
        for case in study['identifiability_cases']:
            row,scenario,family=case['source_row_locator'],case['scenario_id'],case['family'];selected={k[2]:b for k,b in actual.items() if k[:2]==(row,scenario) and (family!='gauge_known' or b['nominal_section']=='gauge')}
            independent=[refs[(row,scenario,key)] for key in selected];contact=reference.discrimination(independent)
            assert_exact(contact['all_zero_error_bands_disjoint']);compare(case['critical_relative_force_reading_error'],contact['critical_error'])
            assert_exact((case['closest_pair']['left'],case['closest_pair']['right'])==(contact['left'],contact['right']))
            ordered=sorted(selected,key=lambda key:sum(map(F,selected[key]['bounds']['maximum_N'])));pairs=list(combinations(ordered,2));reported=[(v['left'],v['right']) for v in case['pair_thresholds']]
            if reported!=pairs:raise ValueError('all-pair certificate coverage differs')
            for pair in case['pair_thresholds']:
                a=F(selected[pair['left']]['bounds']['maximum_N'][1]);b=F(selected[pair['right']]['bounds']['maximum_N'][0]);u=F(pair['critical_error'])
                assert_exact(b>a and u>0 and (b-a)-(b+a)*u==0)
            limit=F(case['critical_relative_force_reading_error']);assert_exact(limit==min(F(pair['critical_error']) for pair in case['pair_thresholds']))
            witness=F(case['critical_measurement_witness_N'])
            for side in ('left','right'):
                lo,hi=map(F,selected[case['closest_pair'][side]]['bounds']['maximum_N']);assert_exact(lo*(1-limit)<=witness<=hi*(1+limit))
            if [F(c['relative_force_reading_error']) for c in case['error_budget_checks']]!=list(map(F,p['force_reading_error_budgets'])):raise ValueError('reading-error budgets differ')
            for check in case['error_budget_checks']:
                error=F(check['relative_force_reading_error']);overlapping=[]
                for left,right in pairs:
                    a,b=map(F,selected[left]['bounds']['maximum_N']);c,d=map(F,selected[right]['bounds']['maximum_N']);lo=max(a,c)*(1-error);hi=min(b,d)*(1+error)
                    if lo<=hi:overlapping.append((left,right))
                assert_exact([(a['left'],a['right']) for a in check['ambiguities']]==overlapping)
                assert_exact(check['all_hypotheses_separated']==(not overlapping)==(error<limit))
                for ambiguity in check['ambiguities']:
                    point=F(ambiguity['measurement_witness_N'])
                    for side in ('left','right'):
                        lo,hi=map(F,selected[ambiguity[side]]['bounds']['maximum_N']);assert_exact(lo*(1-error)<=point<=hi*(1+error))
    if comparisons!=3528:raise ValueError('independent numeric coverage differs')
    return {'status':'PASS','force_boxes':216,'identifiability_cases':72,'reading_error_checks':288,'all_pair_contact_certificates':648,'independent_numeric_comparisons':comparisons,
            'exact_certificate_predicates':exact,'maximum_Decimal80_absolute_difference':str(maximum),'primary_numerical_code_imported_by_reference':False,'reference_contacts_use_adjacent_bands':'all-pair primary versus adjacent independent','shared_written_derivation_and_source_rows':True}


def audit(freeze,study_sha):
    p,data=checked(freeze);path=HERE/'results/study.json'
    if sha(path)!=study_sha:raise ValueError('external study differs')
    report=load(path)
    if report['freeze_sha256']!=freeze:raise ValueError('study source freeze differs')
    result=audit_payload(report,p,data);checked(freeze);return {**header(freeze),'study_sha256':study_sha,**result}
def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=['seal','capture','audit','replay','audit-replay'])
    for name in ('freeze','study','audit'):parser.add_argument('--'+name+'-sha256')
    args=parser.parse_args()
    if args.action=='seal':
        if (HERE/'results').exists():raise ValueError('first scientific result exists')
        sources();print(exclusive(HERE/'freeze.json',{'version':VERSION,'files':{n:sha(HERE/n) for n in FILES}}));return
    checked(args.freeze_sha256);is_audit=args.action in ('audit','audit-replay');replay=args.action in ('replay','audit-replay');path=HERE/'results'/('independent.json' if is_audit else 'study.json')
    if not replay:exclusive(HERE/'results'/('first-audit-attempt.json' if is_audit else 'first-capture-attempt.json'),{'action':args.action,'freeze_sha256':args.freeze_sha256,'study_sha256':args.study_sha256})
    result=audit(args.freeze_sha256,args.study_sha256) if is_audit else capture(args.freeze_sha256)
    if replay:
        if sha(path)!=(args.audit_sha256 if is_audit else args.study_sha256) or path.read_bytes()!=encoded(result):raise ValueError('exact replay differs')
    else:exclusive(path,result)
    print(json.dumps({'status':result['status'],'file':path.name,'sha256':sha(path)}))


if __name__=='__main__':main()
