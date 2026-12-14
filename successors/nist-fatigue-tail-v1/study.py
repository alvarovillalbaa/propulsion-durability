"""Frozen printed-source lifetime fitting and exact hypothetical tail support."""

import argparse
from collections import Counter
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import tails
import reference

HERE=Path(__file__).resolve().parent;OWNER=HERE.parents[1]
VERSION='ae05/nist-fatigue-tail/1.0.0'
FILES=('README.md','reference.md','protocol.json','source-card.json','source-contract.json','source-audit.json','acquisition.json',
       'sources/nist-background-table.txt','tails.py','reference.py','study.py','development.json','tests/README.md','tests/unit/test_tails.py')


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):
    def pairs(items):
        result={}
        for key,value in items:
            if key in result:raise ValueError('duplicate JSON key')
            result[key]=value
        return result
    return json.loads(path.read_bytes(),object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
def encoded(value):return (json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n').encode()
def exclusive(path,value):
    path.parent.mkdir(exist_ok=True)
    with path.open('xb') as stream:stream.write(encoded(value))
    return sha(path)


def sources():
    contract=load(HERE/'source-contract.json')
    for name,meta in contract['files'].items():
        path=(OWNER/name).resolve()
        if Path(name).is_absolute() or '..' in Path(name).parts or not path.is_relative_to(OWNER):raise ValueError('source escape')
        if sha(path)!=meta['sha256'] or path.stat().st_size!=meta['bytes']:raise ValueError('source drift:'+name)


def checked(freeze):
    if sha(HERE/'freeze.json')!=freeze:raise ValueError('external freeze differs')
    f=load(HERE/'freeze.json')
    if f['version']!=VERSION or set(f['files'])!=set(FILES):raise ValueError('freeze closure differs')
    for name,digest in f['files'].items():
        if sha(HERE/name)!=digest:raise ValueError('frozen file differs:'+name)
    sources();p=load(HERE/'protocol.json');card=load(HERE/'source-card.json')
    if p['version']!=VERSION or p['source_entries']!=101 or p['families']!=['lognormal','two_parameter_weibull']:raise ValueError('registered source/families differ')
    if p['lower_tail_probabilities_exact']!=['1/1000','1/100','1/20','1/10'] or p['confidence_targets_exact']!=['9/10','19/20','99/100']:raise ValueError('tail matrix differs')
    if card['physical_unit_ids'] is not None or card['iid_continuous_sampling_verified'] or card['raw_HTTP_body_acquired']:raise ValueError('source evidence promotion refused')
    return p,card


def data():
    text=(HERE/'sources/nist-background-table.txt').read_text();rows=tails.parse_table(text)
    shape=[len(line.split()) for line in text.splitlines() if line.strip()]
    if shape!=[6]*16+[5] or len(rows)!=101:raise ValueError('source table shape/count differs')
    return rows


def header(freeze):return {'version':VERSION,'freeze_sha256':freeze,'source_contract_sha256':sha(HERE/'source-contract.json'),
    'new_published_source_records':101,'new_physical_tests':0,'new_untouched_holdout':False,
    'physical_model_validation':False,'qualified_material_or_component_life':False,'operating_authority':'none'}


def capture(freeze):
    p,card=checked(freeze);rows=data();values=[x['life_cycles'] for x in rows];fitted=tails.fit(values)
    probabilities=list(map(F,p['lower_tail_probabilities_exact']));confidences=list(map(F,p['confidence_targets_exact']))
    qs=tails.quantiles(fitted,probabilities);orders=tails.order_statistic_rows(values,probabilities,confidences)
    psi=F('0.45359237')*F('9.80665')/F('0.0254')**2
    use=tails.requested_use('descriptive_marginal_reanalysis')
    refused=[]
    for purpose in p['blocked_uses']:
        try:tails.requested_use(purpose)
        except ValueError as exc:refused.append({'purpose':purpose,'status':'REFUSED','reason':str(exc)})
        else:raise ValueError('unsupported source use admitted')
    checked(freeze)
    return {**header(freeze),'status':'PASS','source_record_count':101,'source_records':rows,'source_identity_kind':'row_column_locators_only',
            'summary':{'minimum_cycles':min(values),'maximum_cycles':max(values),'sum_cycles':sum(values),'distinct_printed_lifetimes':len(set(values)),
                       'duplicate_value_multiplicities':{str(k):v for k,v in sorted(Counter(values).items()) if v>1}},
            'reported_maximum_stress_Pa_exact':str(F(card['maximum_stress_as_reported_psi'])*psi),
            'minimum_stress_amplitude_mean_or_R_inferred':False,'fitted_families':fitted,'model_quantiles':qs,'hypothetical_order_support':orders,
            'empirical_model_selected':False,'fit_is_independent_validation':False,'descriptive_use':use,'blocked_use_verdicts':refused,
            'empirical_tail_confidence_claims_admitted':False}


def audit(freeze,study_sha):
    p,card=checked(freeze)
    if sha(HERE/'results/study.json')!=study_sha:raise ValueError('external study differs')
    study=load(HERE/'results/study.json');rows=data();values=[x['life_cycles'] for x in rows]
    if study['status']!='PASS' or study['source_records']!=rows or len(study['model_quantiles'])!=4 or len(study['hypothetical_order_support'])!=12:raise ValueError('source or calculation denominator differs')
    independent=reference.fit(values);numeric=exact=0
    for family,parameters in independent.items():
        for key,value in parameters.items():
            primary=float(study['fitted_families'][family][key]);error=abs(primary-value)
            limit=1e-8 if key in ('log_likelihood_per_cycle_density','AIC','BIC') else 1e-10*max(1,abs(value))
            if error>limit:raise ValueError('independent fitted parameter differs:'+family+'/'+key)
            numeric+=1
    for row in study['model_quantiles']:
        x,y=reference.quantiles(independent,F(row['failure_probability_exact']))
        for field,value in (('lognormal_cycles',x),('weibull_cycles',y)):
            if abs(float(row[field])-value)>1e-10*max(1,abs(value)):raise ValueError('independent quantile differs')
            numeric+=1
    cached={}
    for row in study['hypothetical_order_support']:
        probability=F(row['failure_probability_exact']);confidence=F(row['confidence_target_exact'])
        if probability not in cached:cached[probability]=reference.binomial_probabilities(101,probability)
        distribution=cached[probability];tails_by_rank={k:sum(distribution[k:],F(0)) for k in range(1,102)}
        eligible=[k for k,value in tails_by_rank.items() if value>=confidence];rank=max(eligible) if eligible else None
        if row['largest_supported_rank_under_iid_continuous']!=rank:raise ValueError('independent supported rank differs')
        if F(row['sample_minimum_coverage_exact'])!=tails_by_rank[1] or row['minimum_iid_n_for_sample_minimum']!=reference.minimum_n(probability,confidence):raise ValueError('independent coverage/sample design differs')
        if row['nominal_printed_order_coordinate_cycles']!=(sorted(values)[rank-1] if rank else None):raise ValueError('printed order coordinate differs')
        if row['empirical_confidence_claim_admitted'] is not False:raise ValueError('empirical coverage promoted')
        if rank and F(row['rank_coverage_exact'])!=tails_by_rank[rank]:raise ValueError('rank coverage differs')
        exact+=5+bool(rank)
    # Exact recomputation protects every deterministic status,summary and use gate.
    if capture(freeze)!=study:raise ValueError('complete deterministic readback differs')
    checked(freeze)
    return {**header(freeze),'status':'PASS','study_sha256':study_sha,'independent_fit_and_quantile_comparisons':numeric,
            'independent_rational_rank_support_checks':exact,'separate_binomial_DP_probabilities':4*102,
            'primary_numeric_code_imported_by_reference':False,'shared_standard_library_normal_inverse':True,
            'source_record_readbacks':101,'full_primary_result_recomputed':True,'empirical_validation':False}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('action',choices=('seal','capture','audit','replay','audit-replay'))
    for key in ('freeze','study','audit'):parser.add_argument('--'+key+'-sha256')
    args=parser.parse_args()
    if args.action=='seal':
        if (HERE/'results').exists():raise ValueError('first outcome exists')
        sources();print(exclusive(HERE/'freeze.json',{'version':VERSION,'files':{n:sha(HERE/n) for n in FILES}}));return
    checked(args.freeze_sha256);is_audit=args.action.startswith('audit');replay=args.action.endswith('replay');path=HERE/'results'/('independent.json' if is_audit else 'study.json')
    if replay and sha(path)!=(args.audit_sha256 if is_audit else args.study_sha256):raise ValueError('external replay outcome differs')
    if not replay:exclusive(HERE/'results'/('first-audit-attempt.json' if is_audit else 'first-capture-attempt.json'),vars(args))
    try:result=audit(args.freeze_sha256,args.study_sha256) if is_audit else capture(args.freeze_sha256)
    except Exception as exc:
        if not replay:exclusive(HERE/'results'/('audit-failure.json' if is_audit else 'capture-failure.json'),{'status':'FAIL','reason':type(exc).__name__+':'+str(exc)})
        raise
    if replay:
        if path.read_bytes()!=encoded(result):raise ValueError('exact-byte replay differs')
    else:exclusive(path,result)
    print(json.dumps({'status':result['status'],'file':path.name,'sha256':sha(path)}),flush=True)


if __name__=='__main__':main()
